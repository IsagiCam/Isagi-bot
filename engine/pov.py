"""First-person (POV) renderer: a 3D view of pitch, stadium and goal with anime-style stick figures.

World coordinates in metres: x across the pitch (0..68), y from the goal line (0) towards our half, z up.
Yaw 0 looks at the goal (-y), positive yaw turns right (+x).
"""
import math
import random

import cairo

import tactics as T
from tactics import (AMBER, BLUE, CLOCK, CYAN, H, RED, W, WHITE, YELLOW, bez, clamp, draw_text,
                     ease_io, ease_out, ease_out_back, ease_out_cubic, fade, lerp, lerp2, prog, pulse, rr)

NEAR = 0.15
INKC = (0.035, 0.045, 0.08)
SKIN = (0.98, 0.90, 0.82)
HAIR = (0.09, 0.10, 0.16)
GRASS = [(0.125, 0.43, 0.255), (0.11, 0.395, 0.232)]
GRASS_OUT = (0.075, 0.27, 0.16)
BLUE_L = (0.58, 0.74, 1.0)
EYE = 1.72
CY = 1000.0         # optical centre sits a bit below the frame centre: the action lands mid-frame
FOV = 50.0


# ------------------------------------------------------------------ small vector helpers
def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vmul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def vlerp(a, b, u):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))


def shade(c, k):
    return tuple(clamp(x * k) for x in c)


def yaw_to(frm, to):
    return math.degrees(math.atan2(to[0] - frm[0], frm[1] - to[1]))


def keys(t, ks, ease=ease_io):
    """Eased interpolation through (time, value) keyframes."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t < t1:
            return lerp(v0, v1, ease(prog(t, t0, t1)))
    return ks[-1][1]


def linear(u):
    return u


# ------------------------------------------------------------------ camera
class Cam:
    def __init__(self, pos, fwd, fov=FOV, roll=0.0, shift=(0.0, 0.0)):
        self.c = pos
        F = norm(fwd)
        R = norm(cross((0.0, 0.0, 1.0), F))
        U = cross(F, R)
        if roll:
            cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            R, U = vadd(vmul(R, cr), vmul(U, sr)), vsub(vmul(U, cr), vmul(R, sr))
        self.F, self.R, self.U = F, R, U
        self.f = (W / 2) / math.tan(math.radians(fov) / 2)
        self.cx, self.cy = W / 2 + shift[0], CY + shift[1]

    @staticmethod
    def angles(pos, yaw, pitch, fov=FOV, roll=0.0, shift=(0.0, 0.0)):
        y, p = math.radians(yaw), math.radians(pitch)
        return Cam(pos, (math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)), fov, roll, shift)

    def cam(self, p):
        d = vsub(p, self.c)
        return (dot(d, self.R), dot(d, self.U), dot(d, self.F))

    def scr(self, q):
        return (self.cx + self.f * q[0] / q[2], self.cy - self.f * q[1] / q[2])

    def proj(self, p):
        q = self.cam(p)
        if q[2] < NEAR:
            return None
        x, y = self.scr(q)
        return (x, y, q[2])

    def horizon(self):
        fl = norm((self.F[0], self.F[1], 0.0))
        p = self.proj(vadd(self.c, vmul(fl, 5000.0)))
        return p[1] if p else -1e4


def head_motion(track, t, amp=0.035):
    """Vertical bob and slight roll of a running player's eyes."""
    _, v, dist = body_state(track, t)
    run = clamp(math.hypot(*v) / 8.0)
    bob = amp * run * (0.5 - 0.5 * math.cos(2 * math.pi * dist / 1.15))
    roll = 0.9 * run * math.sin(math.pi * dist / 1.15)
    return bob, roll


def shake(t, t0, amp=16.0, dur=0.32):
    u = prog(t, t0, t0 + dur)
    if u <= 0 or u >= 1:
        return (0.0, 0.0)
    k = (1 - u) ** 2 * amp
    return (k * math.sin(t * 97.0 + t0 * 13), k * math.cos(t * 83.0 + t0 * 7))


# ------------------------------------------------------------------ clipping & ground drawing
def clip_poly(cam, pts):
    qs = [cam.cam(p) for p in pts]
    out = []
    n = len(qs)
    for i in range(n):
        a, b = qs[i], qs[(i + 1) % n]
        ain, bin_ = a[2] >= NEAR, b[2] >= NEAR
        if ain:
            out.append(a)
        if ain != bin_:
            u = (NEAR - a[2]) / (b[2] - a[2])
            out.append((lerp(a[0], b[0], u), lerp(a[1], b[1], u), NEAR))
    return [cam.scr(q) for q in out]


def poly_path(ctx, pts2):
    ctx.new_path()
    ctx.move_to(*pts2[0])
    for p in pts2[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def fill_poly(ctx, cam, pts, rgba):
    p2 = clip_poly(cam, pts)
    if len(p2) >= 3:
        poly_path(ctx, p2)
        ctx.set_source_rgba(*rgba)
        ctx.fill()
        return p2
    return None


def ground_seg(ctx, cam, a, b, w, rgba, z=0.0):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * w / 2, dx / n * w / 2
    fill_poly(ctx, cam, [(a[0] + nx, a[1] + ny, z), (b[0] + nx, b[1] + ny, z),
                         (b[0] - nx, b[1] - ny, z), (a[0] - nx, a[1] - ny, z)], rgba)


def ground_path(ctx, cam, pts, w, rgba, dash=None, offset=0.0, flat=True, min_px=2.5):
    """Polyline on the grass, optionally dashed (dash lengths in metres).
    flat=True: painted on the ground (foreshortened like pitch lines);
    flat=False: drawn as a screen stroke whose width only follows depth (stays readable far away)."""
    def piece(a, b):
        if flat:
            ground_seg(ctx, cam, a, b, w, rgba)
        else:
            seg3(ctx, cam, (a[0], a[1], 0.02), (b[0], b[1], 0.02), w, rgba, min_px)

    if not dash:
        for a, b in zip(pts, pts[1:]):
            piece(a, b)
        return
    on, off = dash
    period = on + off
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = cum[-1]

    def at(s):
        for i in range(len(pts) - 1):
            if s <= cum[i + 1] or i == len(pts) - 2:
                L = cum[i + 1] - cum[i]
                return lerp2(pts[i], pts[i + 1], (s - cum[i]) / L if L > 1e-9 else 0.0)

    k = -(offset % period)
    while k < total:
        s0, s1 = max(k, 0.0), min(k + on, total)
        if s1 - s0 > 1e-3:
            sub = [at(s0)] + [pts[i] for i in range(1, len(pts) - 1) if s0 < cum[i] < s1] + [at(s1)]
            for a, b in zip(sub, sub[1:]):
                piece(a, b)
        k += period


def ground_arrow(ctx, cam, tip, prev, size, rgba):
    dx, dy = tip[0] - prev[0], tip[1] - prev[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    left = (tip[0] - ux * size - uy * size * 0.62, tip[1] - uy * size + ux * size * 0.62, 0.0)
    right = (tip[0] - ux * size + uy * size * 0.62, tip[1] - uy * size - ux * size * 0.62, 0.0)
    fill_poly(ctx, cam, [(tip[0] + ux * 0.35, tip[1] + uy * 0.35, 0.0), left, right], rgba)


def ground_ring(ctx, cam, c, r, w, rgba, a0=0.0, a1=2 * math.pi, n=48, flat=True):
    pts = [(c[0] + r * math.cos(lerp(a0, a1, i / n)), c[1] + r * math.sin(lerp(a0, a1, i / n)))
           for i in range(n + 1)]
    ground_path(ctx, cam, pts, w, rgba, flat=flat)


def ground_disc(ctx, cam, c, r, rgba, n=24, z=0.0):
    fill_poly(ctx, cam, [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z)
                         for i in range(n)], rgba)


def ground_zone(ctx, cam, quad, a, label=None):
    """Highlighted area on the grass (same look as the zones on the tactics board)."""
    if a <= 0:
        return
    fill_poly(ctx, cam, [(x, y, 0.0) for x, y in quad], (*CYAN, a * (0.17 + 0.08 * pulse())))
    ground_path(ctx, cam, list(quad) + [quad[0]], 0.09, (*CYAN, 0.9 * a), dash=(1.1, 0.75),
                offset=CLOCK[0] * 2.5, flat=False)


def seg3(ctx, cam, a, b, w_m, rgba, min_px=1.0):
    """3D segment drawn as a screen line whose width follows depth."""
    qa, qb = cam.cam(a), cam.cam(b)
    if qa[2] < NEAR and qb[2] < NEAR:
        return
    if qa[2] < NEAR:
        u = (NEAR - qa[2]) / (qb[2] - qa[2])
        qa = (lerp(qa[0], qb[0], u), lerp(qa[1], qb[1], u), NEAR)
    if qb[2] < NEAR:
        u = (NEAR - qb[2]) / (qa[2] - qb[2])
        qb = (lerp(qb[0], qa[0], u), lerp(qb[1], qa[1], u), NEAR)
    pa, pb = cam.scr(qa), cam.scr(qb)
    z = (qa[2] + qb[2]) / 2
    ctx.new_path()
    ctx.move_to(*pa)
    ctx.line_to(*pb)
    ctx.set_line_width(max(min_px, w_m * cam.f / z))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*rgba)
    ctx.stroke()


def air_dots(ctx, cam, pts, rgba, r_m=0.07, min_r=2.0):
    for p in pts:
        c = cam.proj(p)
        if c:
            ctx.new_path()
            ctx.arc(c[0], c[1], max(min_r, r_m * cam.f / c[2]), 0, 2 * math.pi)
            ctx.set_source_rgba(*rgba)
            ctx.fill()


def goal_target(ctx, cam, c, r, a):
    """Crosshair standing in the goal mouth (plane y = const)."""
    if a <= 0:
        return
    pts = [cam.proj((c[0] + r * math.cos(2 * math.pi * i / 40), c[1], c[2] + r * math.sin(2 * math.pi * i / 40)))
           for i in range(41)]
    if any(p is None for p in pts):
        return
    k = 1 + 0.12 * pulse(2.2)
    cx = sum(p[0] for p in pts[:-1]) / 40
    cy = sum(p[1] for p in pts[:-1]) / 40
    ctx.new_path()
    for i, p in enumerate(pts):
        x, y = cx + (p[0] - cx) * k, cy + (p[1] - cy) * k
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    ctx.set_line_width(5)
    ctx.set_source_rgba(*INKC, 0.6 * a)
    ctx.stroke_preserve()
    ctx.set_line_width(3)
    ctx.set_source_rgba(*CYAN, a)
    ctx.stroke()
    rad = max(abs(p[0] - cx) for p in pts)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ctx.new_path()
        ctx.move_to(cx + dx * rad * 0.45, cy + dy * rad * 0.45)
        ctx.line_to(cx + dx * rad * 1.35, cy + dy * rad * 1.35)
        ctx.set_line_width(3)
        ctx.stroke()
    ctx.arc(cx, cy, 4, 0, 2 * math.pi)
    ctx.fill()


def outlined_text(ctx, s, x, y, key, size, rgb, alpha, align="center", spacing=0.0):
    if alpha <= 0:
        return
    T.set_font(ctx, key, size)
    w = T.text_width(ctx, s, spacing)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    ctx.new_path()
    cx = x
    for ch in (s if spacing else [s]):
        ctx.move_to(cx, y)
        ctx.text_path(ch)
        cx += ctx.text_extents(ch).x_advance + spacing
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(size * 0.2)
    ctx.set_source_rgba(*INKC, 0.85 * alpha)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*rgb, alpha)
    ctx.fill()


def label3(ctx, cam, p, s, rgb, alpha, size=30, spacing=3.0, margin=30):
    c = cam.proj(p)
    if c and alpha > 0:
        T.set_font(ctx, "black", size)
        hw = T.text_width(ctx, s, spacing) / 2 + size * 0.1
        x = clamp(c[0], margin + hw, W - margin - hw)       # never cut by the screen edge
        outlined_text(ctx, s, x, c[1], "black", size, rgb, alpha, spacing=spacing)


# ------------------------------------------------------------------ stadium, pitch, goal
_PAT = {}


def halftone(rgba=(0.55, 0.72, 1.0, 0.20), step=16, rad=2.6):
    key = (rgba, step, rad)
    if key not in _PAT:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, step, step)
        c = cairo.Context(s)
        c.arc(step / 2, step / 2, rad, 0, 2 * math.pi)
        c.set_source_rgba(*rgba)
        c.fill()
        p = cairo.SurfacePattern(s)
        p.set_extend(cairo.EXTEND_REPEAT)
        _PAT[key] = p
    return _PAT[key]


STANDS = [   # bottom-left, bottom-right, top-right, top-left
    [(-12, -7, 1.3), (80, -7, 1.3), (80, -42, 27), (-12, -42, 27)],
    [(-8, 125, 1.3), (-8, -42, 1.3), (-44, -42, 27), (-44, 125, 27)],
    [(76, -42, 1.3), (76, 125, 1.3), (112, 125, 27), (112, -42, 27)],
    [(80, 112, 1.3), (-12, 112, 1.3), (-12, 147, 27), (80, 147, 27)],
]
BOARDS = [
    [(-8, -4.5, 0), (76, -4.5, 0), (76, -4.5, 1.0), (-8, -4.5, 1.0)],
    [(-5, -4.5, 0), (-5, 109, 0), (-5, 109, 1.0), (-5, -4.5, 1.0)],
    [(73, -4.5, 0), (73, 109, 0), (73, 109, 1.0), (73, -4.5, 1.0)],
    [(-8, 109.5, 0), (76, 109.5, 0), (76, 109.5, 1.0), (-8, 109.5, 1.0)],
]
TOWERS = [(-30, -40, 38), (98, -40, 38), (-30, 134, 38), (98, 134, 38)]
TIERS = 7
_CROWD = []


def crowd_tile():
    """Repeatable tile of crowd dots (heads, shirts, scarves) for the stands."""
    if "crowd" not in _PAT:
        ts = 96
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, ts, ts)
        c = cairo.Context(s)
        rng = random.Random(5)
        cols = [(0.30, 0.48, 0.95), (0.85, 0.90, 1.0), (0.24, 0.86, 1.0), (0.17, 0.27, 0.58), (0.55, 0.62, 0.82),
                (0.95, 0.35, 0.40)]
        weights = [5, 3, 2, 5, 3, 1]
        for _ in range(230):
            x, y = rng.uniform(0, ts), rng.uniform(0, ts)
            r = rng.uniform(2.2, 3.8)
            col = rng.choices(cols, weights)[0]
            a = rng.uniform(0.22, 0.55)
            for dx in (-ts, 0, ts):
                for dy in (-ts, 0, ts):
                    c.new_path()
                    c.arc(x + dx, y + dy, r, 0, 2 * math.pi)
                    c.set_source_rgba(*col, a)
                    c.fill()
        p = cairo.SurfacePattern(s)
        p.set_extend(cairo.EXTEND_REPEAT)
        p.set_filter(cairo.FILTER_GOOD)
        _PAT["crowd"] = (p, ts)
    return _PAT["crowd"]


def crowd_lights():
    """Phone lights / camera flashes: fixed points on the stands that twinkle."""
    if not _CROWD:
        rng = random.Random(11)
        for quad in STANDS:
            for _ in range(260):
                u, v = rng.random(), rng.uniform(0.05, 0.95)
                a, b = vlerp(quad[0], quad[1], u), vlerp(quad[3], quad[2], u)
                _CROWD.append((vlerp(a, b, v), rng.uniform(0, 6.3), rng.uniform(0.6, 2.4)))
    return _CROWD


def draw_sky(ctx, cam):
    hz = cam.horizon()
    g = cairo.LinearGradient(0, hz - 1500, 0, hz + 40)
    g.add_color_stop_rgb(0.0, 0.008, 0.012, 0.035)
    g.add_color_stop_rgb(0.6, 0.025, 0.05, 0.13)
    g.add_color_stop_rgb(1.0, 0.07, 0.15, 0.33)
    ctx.set_source(g)
    ctx.paint()


def glow(ctx, x, y, r, a=1.0):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.95 * a)
    g.add_color_stop_rgba(0.14, 0.80, 0.94, 1.0, 0.5 * a)
    g.add_color_stop_rgba(1, 0.4, 0.6, 1.0, 0.0)
    ctx.set_source(g)
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def draw_stand(ctx, cam, quad):
    bl, br, tr_, tl = quad
    pat, ts = crowd_tile()
    for k in range(TIERS):
        u0, u1 = k / TIERS, (k + 1) / TIERS
        a0, b0 = vlerp(bl, tl, u0), vlerp(br, tr_, u0)
        a1, b1 = vlerp(bl, tl, u1), vlerp(br, tr_, u1)
        base = (0.055, 0.085, 0.18) if k % 2 == 0 else (0.045, 0.07, 0.155)
        p2 = fill_poly(ctx, cam, [a0, b0, b1, a1], (*base, 1.0))
        if not p2:
            continue
        P0, P1, P3 = cam.proj(a0), cam.proj(b0), cam.proj(a1)
        if P0 and P1 and P3 and cam.proj(b1):
            L = math.dist(a0, b0)
            Hb = math.dist(a0, a1)
            wps, hps = ts * L / 3.0, ts * Hb / 2.6      # one tile = 3 m x 2.6 m of crowd
            M = cairo.Matrix((P1[0] - P0[0]) / wps, (P1[1] - P0[1]) / wps, (P3[0] - P0[0]) / hps,
                             (P3[1] - P0[1]) / hps, P0[0], P0[1])
            try:
                M.invert()
                pat.set_matrix(M)
                poly_path(ctx, p2)
                ctx.set_source(pat)
                ctx.fill()
            except cairo.Error:
                pass
        seg3(ctx, cam, a1, b1, 0.18, (0.35, 0.5, 0.9, 0.35), 1.0)   # step edge
    # roof with a light strip and a row of floodlights along its edge
    up = (0.0, 0.0, 4.0)
    fill_poly(ctx, cam, [tl, tr_, vadd(tr_, up), vadd(tl, up)], (0.02, 0.03, 0.07, 1.0))
    seg3(ctx, cam, tl, tr_, 0.5, (*CYAN, 0.55), 1.5)
    n = max(2, int(math.dist(tl, tr_) / 9))
    for i in range(n + 1):
        p = cam.proj(vadd(vlerp(tl, tr_, i / n), (0.0, 0.0, 0.6)))
        if p and -60 < p[0] < W + 60 and -60 < p[1] < H:
            glow(ctx, p[0], p[1], max(8.0, 1400.0 / p[2]), 0.85)


def draw_stadium(ctx, cam, t_out):
    polys = []
    for pts in STANDS:
        polys.append((sum(cam.cam(p)[2] for p in pts) / 4, pts, "stand"))
    for pts in BOARDS:
        polys.append((sum(cam.cam(p)[2] for p in pts) / 4, pts, "board"))
    for _, pts, kind in sorted(polys, key=lambda x: -x[0]):
        if kind == "stand":
            draw_stand(ctx, cam, pts)
        else:
            p2 = fill_poly(ctx, cam, pts, (0.025, 0.09, 0.19, 1.0))
            if p2:
                ctx.set_line_width(2.5)
                poly_path(ctx, p2)
                ctx.set_source_rgba(*CYAN, 0.6)
                ctx.stroke()
    for p, ph, fr in crowd_lights():
        a = max(0.0, math.sin(t_out * fr + ph)) ** 6
        if a < 0.05:
            continue
        c = cam.proj(p)
        if c and 0 <= c[0] <= W and 0 <= c[1] <= H:
            ctx.new_path()
            ctx.arc(c[0], c[1], max(1.3, 0.25 * cam.f / c[2]), 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.8 * a)
            ctx.fill()
    for L in TOWERS:
        p = cam.proj(L)
        if p and -400 < p[0] < W + 400 and -400 < p[1] < H:
            glow(ctx, p[0], p[1], max(50.0, 11000.0 / p[2]))
    hz = cam.horizon()                         # haze over the lower stands
    g = cairo.LinearGradient(0, hz - 240, 0, hz + 30)
    g.add_color_stop_rgba(0, 0.3, 0.5, 0.9, 0.0)
    g.add_color_stop_rgba(0.85, 0.3, 0.5, 0.9, 0.16)
    g.add_color_stop_rgba(1, 0.3, 0.5, 0.9, 0.0)
    ctx.rectangle(0, hz - 240, W, 270)
    ctx.set_source(g)
    ctx.fill()


def draw_grass(ctx, cam, radius=15.0, step=0.85):
    """World-fixed grass tufts close to the camera (they stream past when running)."""
    cx, cy = cam.c[0], cam.c[1]
    fx, fy = cam.F[0], cam.F[1]
    fn = math.hypot(fx, fy) or 1.0
    fx, fy = fx / fn, fy / fn
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(int((cx - radius) / step) - 1, int((cx + radius) / step) + 2):
        for j in range(int((cy - radius) / step) - 1, int((cy + radius) / step) + 2):
            r = ((i * 73856093) ^ (j * 19349663)) & 0xFFFFFF
            x = (i + (r % 997) / 997) * step
            y = (j + ((r >> 10) % 991) / 991) * step
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if d > radius or dx * fx + dy * fy < 0.6 or not (-2 < x < 70 and -2 < y < 108):
                continue
            p, q = cam.proj((x, y, 0.0)), cam.proj((x, y, 0.07))
            if not (p and q) or not (-20 < p[0] < W + 20 and 0 < p[1] < H + 20):
                continue
            a = 0.32 * (1 - d / radius)
            light = (r >> 4) % 3 == 0
            h = q[1] - p[1]
            ctx.new_path()
            ctx.move_to(p[0] + h * 0.25, q[1])
            ctx.line_to(p[0], p[1])
            ctx.line_to(p[0] - h * 0.25, q[1] + h * 0.15)
            ctx.set_line_width(max(1.0, 0.014 * cam.f / p[2]))
            ctx.set_source_rgba(*((0.36, 0.7, 0.42) if light else (0.04, 0.22, 0.12)), a)
            ctx.stroke()


def draw_pitch(ctx, cam):
    fill_poly(ctx, cam, [(-8, -6.5, 0), (76, -6.5, 0), (76, 112, 0), (-8, 112, 0)], (*GRASS_OUT, 1.0))
    for i in range(-1, 21):
        y0, y1 = max(i * 5.25, -3.0), (i + 1) * 5.25
        fill_poly(ctx, cam, [(-3, y0, 0), (71, y0, 0), (71, y1, 0), (-3, y1, 0)], (*GRASS[i % 2], 1.0))
    lw, lc = 0.13, (1, 1, 1, 0.82)
    for a, b in [((0, 0), (68, 0)), ((0, 0), (0, 105)), ((68, 0), (68, 105)), ((0, 52.5), (68, 52.5)),
                 ((0, 105), (68, 105)),
                 ((13.84, 0), (13.84, 16.5)), ((13.84, 16.5), (54.16, 16.5)), ((54.16, 16.5), (54.16, 0)),
                 ((24.84, 0), (24.84, 5.5)), ((24.84, 5.5), (43.16, 5.5)), ((43.16, 5.5), (43.16, 0))]:
        ground_seg(ctx, cam, a, b, lw, lc)
    ground_ring(ctx, cam, (34, 11), 9.15, lw, lc, math.radians(36.87), math.radians(143.13), 24)
    ground_ring(ctx, cam, (34, 52.5), 9.15, lw, lc)
    ground_disc(ctx, cam, (34, 11), 0.18, lc)
    ground_disc(ctx, cam, (34, 52.5), 0.18, lc)


def draw_goal(ctx, cam, flash=0.0):
    x0, x1, hb, back, bh = 30.34, 37.66, 2.44, -2.0, 2.0
    if flash > 0:
        fill_poly(ctx, cam, [(x0, back, 0), (x1, back, 0), (x1, back + 0.4, bh), (x0, back + 0.4, bh)],
                  (1, 1, 1, 0.55 * flash))
    net = (1, 1, 1, 0.28 + 0.5 * flash)
    x = x0
    while x <= x1 + 1e-6:
        seg3(ctx, cam, (x, back, 0), (x, back + 0.4, bh), 0.02, net, 0.8)
        seg3(ctx, cam, (x, back + 0.4, bh), (x, 0, hb), 0.02, net, 0.8)
        x += 0.5
    for k in range(1, 5):
        z = bh * k / 5
        seg3(ctx, cam, (x0, back + 0.4 * k / 5, z), (x1, back + 0.4 * k / 5, z), 0.02, net, 0.8)
    for xs in (x0, x1):
        for k in range(1, 5):
            u = k / 5
            seg3(ctx, cam, (xs, 0, hb * (1 - u)), (xs, back + 0.4 * (1 - u), bh * (1 - u)), 0.02, net, 0.8)
        seg3(ctx, cam, (xs, back, 0), (xs, back + 0.4, bh), 0.05, (1, 1, 1, 0.7), 1.0)
        seg3(ctx, cam, (xs, back + 0.4, bh), (xs, 0, hb), 0.05, (1, 1, 1, 0.7), 1.0)
        seg3(ctx, cam, (xs, 0, 0), (xs, back, 0), 0.04, (1, 1, 1, 0.6), 1.0)
    seg3(ctx, cam, (x0, back + 0.4, bh), (x1, back + 0.4, bh), 0.05, (1, 1, 1, 0.7), 1.0)
    for xs in (x0, x1):
        seg3(ctx, cam, (xs, 0, 0), (xs, 0, hb), 0.17, (*INKC, 0.9), 2.5)
    seg3(ctx, cam, (x0, 0, hb), (x1, 0, hb), 0.17, (*INKC, 0.9), 2.5)
    for xs in (x0, x1):
        seg3(ctx, cam, (xs, 0, 0), (xs, 0, hb), 0.12, (1, 1, 1, 1), 1.8)
    seg3(ctx, cam, (x0, 0, hb), (x1, 0, hb), 0.12, (1, 1, 1, 1), 1.8)


# ------------------------------------------------------------------ stick figures
_BODY = {}


def body_state(track, t):
    """Position, velocity and distance run so far (drives the running cycle)."""
    if track not in _BODY:
        ts = [i * 0.02 - 1.0 for i in range(900)]
        ps = [track.pos(s) for s in ts]
        cum = [0.0]
        for a, b in zip(ps, ps[1:]):
            cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        _BODY[track] = (ts, cum)
    ts, cum = _BODY[track]
    i = int(clamp((t + 1.0) / 0.02, 0, len(ts) - 2))
    u = clamp((t - ts[i]) / 0.02)
    dist = lerp(cum[i], cum[i + 1], u)
    a, b = track.pos(t - 0.04), track.pos(t + 0.04)
    v = ((b[0] - a[0]) / 0.08, (b[1] - a[1]) / 0.08)
    return track.pos(t), v, dist


def pose(pos, facing, phase, speed, kick=0.0, dive=0.0, dive_dir=1.0, arms_up=0.0, bend=0.0):
    """3D joints of a stick figure. Local frame: f forward, s to the side, z up."""
    fx, fy = facing
    sx, sy = -fy, fx
    run = clamp(speed / 7.5)
    A = 0.10 + 0.62 * run
    lean = 0.04 + 0.24 * run + 0.10 * kick
    if bend > 0:                                    # bent over the ball, legs apart
        lean = lerp(lean, 1.05, bend)
    legs = {}
    for side, ph in ((-1, phase), (1, phase + math.pi)):
        at = A * math.sin(ph)
        kb = 0.20 + (0.1 + 1.15 * run) * max(0.0, math.cos(ph))
        if kick > 0:
            if side == 1:
                at = lerp(-0.85, 1.4, kick)
                kb = lerp(1.45, 0.12, kick)
            else:
                at, kb = lerp(at, 0.12, min(1.0, kick * 3)), lerp(kb, 0.2, min(1.0, kick * 3))
        if bend > 0:
            at, kb = lerp(at, 0.05, bend), lerp(kb, 0.32, bend)
        knee = (0.47 * math.sin(at), -0.47 * math.cos(at))
        foot = (knee[0] + 0.48 * math.sin(at - kb), knee[1] - 0.48 * math.cos(at - kb))
        legs[side] = (knee, foot)
    hip = max(-legs[-1][1][1], -legs[1][1][1])
    loc = {"hipc": (0.0, 0.0, hip)}
    for side in (-1, 1):
        knee, foot = legs[side]
        loc[f"hip{side}"] = (0.0, side * lerp(0.11, 0.15, bend), hip)
        loc[f"knee{side}"] = (knee[0], side * lerp(0.12, 0.30, bend), hip + knee[1])
        loc[f"foot{side}"] = (foot[0], side * lerp(0.13, 0.42, bend), hip + foot[1])
    lf = 0.55 * math.sin(lean)
    nz = 0.55 * lerp(1.0, math.cos(lean), bend)
    loc["neck"] = (lf, 0.0, hip + nz)
    loc["head"] = (lerp(lf * 1.3, lf + 0.17 * math.sin(0.7), bend), 0.0,
                   lerp(hip + 0.74, hip + nz + 0.17 * math.cos(0.7), bend))
    for side, ph in ((-1, phase + math.pi), (1, phase)):
        sh = (lf * 0.95, side * 0.20, hip + lerp(0.50, nz * 0.9, bend))
        au = -(0.18 + 0.65 * run) * math.sin(ph)
        fa = au + 0.35 + 1.1 * run
        out = 0.06 + 0.35 * kick
        if bend > 0:
            au, fa, out = lerp(au, 0.2, bend), lerp(fa, 0.3, bend), lerp(out, 0.1, bend)
        if arms_up > 0:
            au = lerp(au, math.pi * 0.92, arms_up)
            fa = lerp(fa, math.pi * 0.97, arms_up)
            out = lerp(out, 0.22, arms_up)
        el = (sh[0] + 0.29 * math.sin(au), sh[1] + side * out, sh[2] - 0.29 * math.cos(au))
        hd = (el[0] + 0.27 * math.sin(fa), el[1] + side * out * 0.6, el[2] - 0.27 * math.cos(fa))
        loc[f"sh{side}"], loc[f"el{side}"], loc[f"hand{side}"] = sh, el, hd
    if dive > 0:                                    # keeper dive: roll the whole body sideways
        ang = dive * 1.2 * dive_dir
        cr, sr = math.cos(ang), math.sin(ang)
        for k, (f, s, z) in list(loc.items()):
            s2, z2 = s * cr + z * sr, -s * sr + z * cr
            loc[k] = (f, s2 + dive * 0.4 * dive_dir, max(0.05, z2 + dive * 0.25))
        for side in (-1, 1):
            sh = loc[f"sh{side}"]
            reach = (sh[0] + 0.05, sh[1] + dive_dir * 0.32, sh[2] + 0.1)
            loc[f"el{side}"] = vlerp(loc[f"el{side}"], reach, dive)
            loc[f"hand{side}"] = vlerp(loc[f"hand{side}"], (reach[0] + 0.05, reach[1] + dive_dir * 0.3, reach[2]), dive)
    J = {}
    for k, (f, s, z) in loc.items():
        J[k] = (pos[0] + f * fx + s * sx, pos[1] + f * fy + s * sy, z)
    return J


def figure(track, t, ball_pos, ex):
    ex = dict(ex)
    pos, v, dist = body_state(track, t)
    speed = math.hypot(*v)
    face = ex.pop("face", None)
    face_ball = ex.pop("face_ball", False)
    bx, by = ball_pos[0] - pos[0], ball_pos[1] - pos[1]
    bn = math.hypot(bx, by) or 1.0
    to_ball = (bx / bn, by / bn)
    if face is not None:
        n = math.hypot(*face) or 1.0
        facing = (face[0] / n, face[1] / n)
    elif face_ball or speed < 0.3:
        facing = to_ball
    else:
        w = clamp((speed - 0.5) / 1.6)
        fx = lerp(to_ball[0], v[0] / speed, w)
        fy = lerp(to_ball[1], v[1] / speed, w)
        n = math.hypot(fx, fy)
        facing = (fx / n, fy / n) if n > 0.2 else (v[0] / speed, v[1] / speed)
    phase = dist / 2.3 * 2 * math.pi
    return pose(pos, facing, phase, speed, **ex), facing, pos, v


def collect_figures(v, t, bp, eye):
    play = v.play
    groups = ([(tr, n, RED) for tr, n in play.defenders] + [(play.keeper, "1", AMBER)] +
              [(tr, n, BLUE) for tr, n in play.attackers] + [(play.star, play.star_num, BLUE)])
    out = []
    for tr, num, col in groups:
        if tr is eye:
            continue
        ex = v.poses[tr](t) if tr in v.poses else {}
        J, facing, pos, vel = figure(tr, t, bp, ex)
        out.append(dict(track=tr, J=J, facing=facing, pos=pos, vel=vel, color=col, num=num,
                        star=tr is play.star))
    return out


def _spikes(ctx, x, y, r, back):
    """Spiky anime hair around the top of the head."""
    angs = [-168, -140, -112, -88, -62, -36, -10] if back else [-160, -128, -100, -74, -46, -18]
    ctx.new_path()
    for a in angs:
        ar = math.radians(a)
        l = r * (1.62 if -130 < a < -50 else 1.38)
        bw = math.radians(17)
        ctx.move_to(x + r * 0.92 * math.cos(ar - bw), y + r * 0.92 * math.sin(ar - bw))
        ctx.line_to(x + l * math.cos(ar + 0.12), y + l * math.sin(ar + 0.12))
        ctx.line_to(x + r * 0.92 * math.cos(ar + bw), y + r * 0.92 * math.sin(ar + bw))
        ctx.close_path()


def draw_head(ctx, x, y, r, ink, back):
    _spikes(ctx, x, y, r, back)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(2 * ink)
    ctx.set_source_rgb(*INKC)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*HAIR)
    ctx.fill()
    ctx.new_path()
    ctx.arc(x, y, r + ink, 0, 2 * math.pi)
    ctx.set_source_rgb(*INKC)
    ctx.fill()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgb(*SKIN)
    ctx.fill()
    ctx.new_path()
    if back:                                    # back of the head: mostly hair
        ctx.arc(x, y, r, math.radians(-200), math.radians(20))
        ctx.line_to(x + r * 0.55, y + r * 0.62)
        ctx.line_to(x - r * 0.55, y + r * 0.62)
    else:                                       # fringe over the forehead
        ctx.arc(x, y, r, math.radians(-190), math.radians(10))
        ctx.line_to(x + r * 0.6, y - r * 0.05)
        ctx.line_to(x + r * 0.25, y - r * 0.32)
        ctx.line_to(x - r * 0.05, y - r * 0.02)
        ctx.line_to(x - r * 0.35, y - r * 0.3)
        ctx.line_to(x - r * 0.7, y + r * 0.05)
    ctx.close_path()
    ctx.set_source_rgb(*HAIR)
    ctx.fill()


def draw_figure(ctx, cam, f, glow=None):
    J = f["J"]
    P = {k: cam.proj(v) for k, v in J.items()}
    if any(p is None for p in P.values()):
        return
    z = P["hipc"][2]
    k = cam.f / z
    color = f["color"]
    limb, arm = max(2.2, 0.125 * k), max(2.0, 0.10 * k)
    torso, head_r = max(3.6, 0.34 * k), max(3.0, 0.16 * k)
    ink = max(1.3, 0.035 * k)
    g = (1.0 if f["star"] else 0.0) if glow is None else glow
    if g > 0:
        x, y = P["hipc"][0], lerp(P["hipc"][1], P["head"][1], 0.5)
        r = 1.6 * k
        gr = cairo.RadialGradient(x, y, 0, x, y, r)
        gr.add_color_stop_rgba(0, *CYAN, 0.5 * g)
        gr.add_color_stop_rgba(1, *CYAN, 0.0)
        ctx.set_source(gr)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
    vx, vy = f["vel"]
    sp = math.hypot(vx, vy)
    if sp > 5.0:                                 # anime motion streaks behind fast runners
        a = clamp((sp - 5.0) / 3.0) * 0.55
        mid = vlerp(J["hipc"], J["neck"], 0.5)
        pa, pb = cam.proj(mid), cam.proj((mid[0] - vx * 0.12, mid[1] - vy * 0.12, mid[2]))
        if pa and pb:
            dx, dy = pb[0] - pa[0], pb[1] - pa[1]
            n = math.hypot(dx, dy)
            if n > 1:
                ux, uy = dx / n, dy / n
                for i, off in enumerate((-0.32, 0.0, 0.3)):
                    sx, sy = pa[0] - uy * off * k + ux * 0.25 * k, pa[1] + ux * off * k + uy * 0.25 * k
                    L = (0.9 - 0.2 * i) * k
                    ctx.new_path()
                    ctx.move_to(sx, sy)
                    ctx.line_to(sx + ux * L, sy + uy * L)
                    ctx.set_line_width(max(1.5, 0.035 * k))
                    ctx.set_source_rgba(1, 1, 1, a)
                    ctx.stroke()
    near = 1 if P["sh1"][2] < P["sh-1"][2] else -1
    far = -near

    def line(pts, w, rgb):
        ctx.new_path()
        ctx.move_to(P[pts[0]][0], P[pts[0]][1])
        for q in pts[1:]:
            ctx.line_to(P[q][0], P[q][1])
        ctx.set_line_width(w)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgb(*rgb)
        ctx.stroke()

    legs = {s: [f"hip{s}", f"knee{s}", f"foot{s}"] for s in (-1, 1)}
    arms = {s: [f"sh{s}", f"el{s}", f"hand{s}"] for s in (-1, 1)}
    for s in (-1, 1):                            # ink outline pass
        line(legs[s], limb + 2 * ink, INKC)
        line(arms[s], arm + 2 * ink, INKC)
    line(["hipc", "neck"], torso + 2 * ink, INKC)
    line(["sh-1", "sh1"], arm * 1.2 + 2 * ink, INKC)
    dark, mid = shade(color, 0.6), shade(color, 0.86)
    line(legs[far], limb, dark)
    line(arms[far], arm, dark)
    line(["hipc", "neck"], torso, color)
    line(["sh-1", "sh1"], arm * 1.2, color)
    hp = P["hipc"]
    ctx.new_path()
    ctx.arc(hp[0], hp[1], torso * 0.5, 0, 2 * math.pi)
    ctx.set_source_rgb(*shade(color, 0.42))
    ctx.fill()
    line(legs[near], limb, mid)
    line(arms[near], arm, color)
    for s in (-1, 1):                            # boots
        fp = P[f"foot{s}"]
        ctx.new_path()
        ctx.arc(fp[0], fp[1], limb * 0.72, 0, 2 * math.pi)
        ctx.set_source_rgb(*INKC)
        ctx.fill()
    away = f["facing"][0] * cam.F[0] + f["facing"][1] * cam.F[1] > 0.15
    hx, hy = P["head"][0], P["head"][1]
    draw_head(ctx, hx, hy, head_r, ink, away)
    num = f["num"]
    if away and k > 26:                          # shirt number on the back
        n = P["neck"]
        cx, cy = lerp(n[0], hp[0], 0.42), lerp(n[1], hp[1], 0.42)
        size = 0.26 * k
        T.set_font(ctx, "xbold", size)
        w = ctx.text_extents(num).x_advance
        ctx.new_path()
        ctx.move_to(cx - w / 2, cy + size * 0.36)
        ctx.text_path(num)
        ctx.set_line_width(max(1.5, size * 0.16))
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgb(*INKC)
        ctx.stroke_preserve()
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
    if color == BLUE:                            # team-mates: number badge above the head
        size = clamp(0.36 * k, 17, 36)
        T.set_font(ctx, "xbold", size)
        w = ctx.text_extents(num).x_advance
        bw, bh = w + size * 0.75, size * 1.25
        bx, by = hx - bw / 2, hy - head_r * 1.7 - bh - 6
        rr(ctx, bx, by, bw, bh, bh / 2)
        ctx.set_source_rgba(*INKC, 0.85)
        ctx.set_line_width(3)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*(CYAN if f["star"] else BLUE))
        ctx.fill()
        ctx.move_to(hx - w / 2, by + bh / 2 + size * 0.36)
        ctx.set_source_rgb(*(T.INK if f["star"] else WHITE))
        ctx.show_text(num)


# ------------------------------------------------------------------ ball
def draw_ball3(ctx, cam, p, trail=None, glow_k=1.0):
    sh = [(p[0] + 0.12 * math.cos(2 * math.pi * i / 16), p[1] + 0.12 * math.sin(2 * math.pi * i / 16), 0.0)
          for i in range(16)]
    fill_poly(ctx, cam, sh, (0, 0, 0, clamp(0.32 - p[2] * 0.05, 0.06, 0.32)))
    c = cam.proj(p)
    if not c:
        return
    r = max(4.0, 0.11 * cam.f / c[2])
    if trail:
        pts = [q for q in (cam.proj(x) for x in trail) if q]
        prev = c
        for i, q in enumerate(pts):
            ctx.new_path()
            ctx.move_to(prev[0], prev[1])
            ctx.line_to(q[0], q[1])
            ctx.set_line_width(r * 1.7 * (1 - i / (len(pts) + 1)))
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_source_rgba(1, 1, 1, 0.5 * (1 - i / (len(pts) + 1)))
            ctx.stroke()
            prev = q
    air = clamp((p[2] - 0.5) / 2.0)
    gr = max(r * (2.6 + 1.6 * air), 16.0 + 14.0 * air)
    g = cairo.RadialGradient(c[0], c[1], r, c[0], c[1], gr)
    g.add_color_stop_rgba(0, 1, 1, 1, (0.38 + 0.25 * air) * glow_k)
    g.add_color_stop_rgba(1, 1, 1, 1, 0.0)
    ctx.set_source(g)
    ctx.new_path()
    ctx.arc(c[0], c[1], gr, 0, 2 * math.pi)
    ctx.fill()
    ctx.new_path()
    ctx.arc(c[0], c[1], r + max(1.3, r * 0.16), 0, 2 * math.pi)
    ctx.set_source_rgb(*INKC)
    ctx.fill()
    g = cairo.RadialGradient(c[0] - r * 0.35, c[1] - r * 0.35, r * 0.1, c[0], c[1], r)
    g.add_color_stop_rgb(0, 1, 1, 1)
    g.add_color_stop_rgb(1, 0.80, 0.86, 0.93)
    ctx.arc(c[0], c[1], r, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill()
    if r > 5.5:                                   # classic panels, rotating as the ball travels
        spin = (p[0] * 2.3 + p[1] * 3.1 + p[2] * 2.0)
        ctx.save()
        ctx.arc(c[0], c[1], r, 0, 2 * math.pi)
        ctx.clip()

        def pent(cx, cy, rad, rot):
            ctx.new_path()
            for i in range(5):
                a = rot + i * 2 * math.pi / 5 - math.pi / 2
                (ctx.move_to if i == 0 else ctx.line_to)(cx + rad * math.cos(a), cy + rad * math.sin(a))
            ctx.close_path()
            ctx.set_source_rgba(*INKC, 0.82)
            ctx.fill()

        pent(c[0] + r * 0.12 * math.cos(spin), c[1] + r * 0.12 * math.sin(spin), r * 0.36, spin)
        for i in range(5):
            a = spin + i * 2 * math.pi / 5 + math.pi / 5
            pent(c[0] + r * 0.92 * math.cos(a), c[1] + r * 0.92 * math.sin(a), r * 0.3, a)
        ctx.restore()
        ctx.new_path()
        ctx.arc(c[0], c[1], r, 0, 2 * math.pi)
        ctx.set_line_width(max(1.2, r * 0.08))
        ctx.set_source_rgb(*INKC)
        ctx.stroke()


def air_trail(ctx, cam, pts, rgb, a, w_m=0.06):
    """Fading flight line through 3D points (oldest first)."""
    n = len(pts)
    for i in range(n - 1):
        seg3(ctx, cam, pts[i], pts[i + 1], w_m, (*rgb, a * (i + 1) / n), 1.5)


# ------------------------------------------------------------------ manga effects
def speed_lines(ctx, focus, strength, seed=1, rgb=(1, 1, 1), n=110):
    if strength <= 0:
        return
    rng = random.Random(seed * 1000 + int(CLOCK[0] * 15))
    fx, fy = focus
    diag = math.hypot(W, H)
    for _ in range(int(n * min(1.0, strength + 0.2))):
        a = rng.uniform(0, 2 * math.pi)
        r1 = rng.uniform(0.40, 0.72) * diag * (1.2 - 0.4 * min(1.0, strength))
        r2 = diag * 1.3
        wd = rng.uniform(0.003, 0.011)
        ctx.new_path()
        ctx.move_to(fx + math.cos(a) * r1, fy + math.sin(a) * r1)
        ctx.line_to(fx + math.cos(a - wd) * r2, fy + math.sin(a - wd) * r2)
        ctx.line_to(fx + math.cos(a + wd) * r2, fy + math.sin(a + wd) * r2)
        ctx.close_path()
        ctx.set_source_rgba(*rgb, 0.45 * min(1.0, strength))
        ctx.fill()


def sfx_text(ctx, s, x, y, size, alpha, rot=0.0, fill=(1, 1, 1)):
    """Katakana sound effect, slanted like a manga panel."""
    if alpha <= 0:
        return
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.transform(cairo.Matrix(1, 0, -0.2, 1, 0, 0))
    T.set_font(ctx, "jp", size)
    ctx.new_path()
    ctx.move_to(0, 0)
    ctx.text_path(s)
    path = ctx.copy_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(size * 0.26)
    ctx.set_source_rgba(1, 1, 1, alpha)
    ctx.stroke()
    ctx.append_path(path)
    ctx.set_line_width(size * 0.14)
    ctx.set_source_rgba(*INKC, alpha)
    ctx.stroke()
    ctx.append_path(path)
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill()
    ctx.restore()


def impact(ctx, c, t, t0, sfx=None, sfx_pos=None, size=1.0, sfx_fill=(1, 1, 1), life=0.6):
    """Star-shaped impact burst + optional katakana sound effect."""
    u = prog(t, t0, t0 + 0.16)
    if 0 < u < 1:
        x, y = c
        rng = random.Random(int(t0 * 100))
        ctx.new_path()
        n = 14
        for i in range(2 * n):
            a = math.pi * i / n + rng.uniform(-0.08, 0.08)
            rad = (40 + 120 * ease_out(u)) * size * (1.0 if i % 2 == 0 else 0.42)
            (ctx.move_to if i == 0 else ctx.line_to)(x + math.cos(a) * rad, y + math.sin(a) * rad)
        ctx.close_path()
        ctx.set_line_join(cairo.LINE_JOIN_MITER)
        ctx.set_line_width(4)
        ctx.set_source_rgba(*INKC, 0.6 * (1 - u))
        ctx.stroke_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.95 * (1 - u))
        ctx.fill()
    if sfx:
        a = fade(t, t0, t0 + 0.05, t0 + life, t0 + life + 0.22)
        s = 0.7 + 0.3 * ease_out_back(prog(t, t0, t0 + 0.22))
        sx, sy = sfx_pos or (c[0] + 60, c[1] - 120)
        sfx_text(ctx, sfx, sx, sy, 118 * s, a, rot=-0.12, fill=sfx_fill)


def vignette(ctx, k=0.55):
    g = cairo.RadialGradient(W / 2, H * 0.52, H * 0.28, W / 2, H * 0.52, H * 0.82)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, *INKC, k)
    ctx.set_source(g)
    ctx.paint()


def metavision(ctx, env):
    """Time-stop look: desaturated, ink-blue, screentone."""
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)
    ctx.set_source_rgba(0.5, 0.5, 0.5, 0.7 * env)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.set_source_rgba(0.02, 0.06, 0.2, 0.42 * env)
    ctx.paint()
    ctx.set_source(halftone((0.5, 0.75, 1.0, 0.16), 12, 1.8))
    ctx.paint_with_alpha(env)
    ctx.restore()


def pov_leg(ctx, foot, swing, side=1, color=BLUE, back=(420, 300), follow=(-130, -340), alpha=1.0,
            hip_x=None, hip_dy=700):
    """The viewer's own kicking leg entering from the bottom of the screen.
    swing: -1 wound back (off-screen), 0 contact at `foot`, +1 follow-through."""
    if swing <= -1 or swing >= 1 or alpha <= 0:
        return
    hip = (W / 2 + side * 250 if hip_x is None else hip_x, H + hip_dy)
    back_p = (W / 2 + side * back[0], H + back[1])
    follow_p = (foot[0] + side * follow[0], foot[1] + follow[1])
    p = lerp2(back_p, foot, ease_out(swing + 1)) if swing <= 0 else lerp2(foot, follow_p, ease_io(swing))
    a = b = 640.0
    dx, dy = p[0] - hip[0], p[1] - hip[1]
    d = math.hypot(dx, dy)
    if d > a + b - 2:
        p = (hip[0] + dx / d * (a + b - 2), hip[1] + dy / d * (a + b - 2))
        d = a + b - 2
    ang = math.atan2(dy, dx)
    knee_ang = ang + side * math.acos(clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1))
    knee = (hip[0] + a * math.cos(knee_ang), hip[1] + a * math.sin(knee_ang))
    sdir = math.atan2(p[1] - knee[1], p[0] - knee[0])
    ux, uy = math.cos(sdir), math.sin(sdir)
    nx, ny = -uy, ux
    ctx.push_group()

    def limb(p0, p1, w0, w1, rgb, outline=True):
        ang2 = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        mx, my = -math.sin(ang2), math.cos(ang2)
        ctx.new_path()
        ctx.move_to(p0[0] + mx * w0 / 2, p0[1] + my * w0 / 2)
        ctx.line_to(p1[0] + mx * w1 / 2, p1[1] + my * w1 / 2)
        ctx.line_to(p1[0] - mx * w1 / 2, p1[1] - my * w1 / 2)
        ctx.line_to(p0[0] - mx * w0 / 2, p0[1] - my * w0 / 2)
        ctx.close_path()
        if outline:
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(14)
            ctx.set_source_rgb(*INKC)
            ctx.stroke_preserve()
        ctx.set_source_rgb(*rgb)
        ctx.fill()

    shorts = (0.07, 0.13, 0.30)
    limb(hip, knee, 250, 182, shorts)                          # thigh in shorts
    ctx.new_path()
    ctx.arc(knee[0], knee[1], 92, 0, 2 * math.pi)              # knee (skin)
    ctx.set_source_rgb(*INKC)
    ctx.fill()
    sock0 = lerp2(knee, p, 0.24)
    limb(knee, sock0, 170, 152, SKIN)
    limb(sock0, p, 152, 112, color)                            # sock in team colour
    for k, wcol in ((0.04, WHITE), (0.13, CYAN)):              # sock stripes
        m = lerp2(sock0, p, k)
        wd = lerp(152, 112, k) / 2 - 4
        ctx.new_path()
        ctx.move_to(m[0] + nx * wd, m[1] + ny * wd)
        ctx.line_to(m[0] - nx * wd, m[1] - ny * wd)
        ctx.set_line_width(16 if wcol == WHITE else 9)
        ctx.set_source_rgb(*wcol)
        ctx.stroke()
    # boot: rounded capsule continuing past the ankle, toe pointing along the shin
    h0 = (p[0] - ux * 40, p[1] - uy * 40)
    h1 = (p[0] + ux * 120, p[1] + uy * 120)
    for wd, col in ((134, INKC), (110, (0.07, 0.085, 0.14))):
        ctx.new_path()
        ctx.move_to(h0[0], h0[1])
        ctx.line_to(h1[0], h1[1])
        ctx.set_line_width(wd)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(*col)
        ctx.stroke()
    s0 = (p[0] - ux * 20 + nx * side * 26, p[1] - uy * 20 + ny * side * 26)
    s1 = (p[0] + ux * 120 - nx * side * 6, p[1] + uy * 120 - ny * side * 6)
    ctx.new_path()                                             # side stripe
    ctx.move_to(*s0)
    ctx.line_to(*s1)
    ctx.set_line_width(14)
    ctx.set_source_rgb(*CYAN)
    ctx.stroke()
    ctx.new_path()                                             # laces
    for i in range(4):
        m = (p[0] + ux * (10 + 26 * i), p[1] + uy * (10 + 26 * i))
        ctx.move_to(m[0] + nx * 20, m[1] + ny * 20)
        ctx.line_to(m[0] - nx * 20, m[1] - ny * 20)
    ctx.set_line_width(6)
    ctx.set_source_rgba(1, 1, 1, 0.85)
    ctx.stroke()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


def _limb2d(ctx, p0, p1, w0, w1, rgb, ink=12):
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    mx, my = -math.sin(ang), math.cos(ang)
    ctx.new_path()
    ctx.move_to(p0[0] + mx * w0 / 2, p0[1] + my * w0 / 2)
    ctx.line_to(p1[0] + mx * w1 / 2, p1[1] + my * w1 / 2)
    ctx.line_to(p1[0] - mx * w1 / 2, p1[1] - my * w1 / 2)
    ctx.line_to(p0[0] - mx * w0 / 2, p0[1] - my * w0 / 2)
    ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(ink)
    ctx.set_source_rgb(*INKC)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*rgb)
    ctx.fill()


def pov_arms(ctx, target, alpha, color=BLUE):
    """Both of the viewer's arms reaching down to the ball (placing it)."""
    if alpha <= 0:
        return
    ctx.push_group()
    for side in (-1, 1):
        sh = (W / 2 + side * 470, H + 260)
        hand = (target[0] + side * 95, target[1] + 10)
        el = lerp2(sh, hand, 0.45)
        el = (el[0] + side * 60, el[1] + 40)
        _limb2d(ctx, sh, el, 190, 150, color)
        _limb2d(ctx, el, hand, 120, 96, SKIN)
        ctx.new_path()
        ctx.arc(hand[0], hand[1], 64, 0, 2 * math.pi)
        ctx.set_source_rgb(*INKC)
        ctx.fill()
        ctx.arc(hand[0], hand[1], 54, 0, 2 * math.pi)
        ctx.set_source_rgb(*SKIN)
        ctx.fill()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


def pov_own_legs(ctx, alpha, color=BLUE):
    """The viewer's own legs in a wide stance at the bottom edge (bent over the ball)."""
    if alpha <= 0:
        return
    ctx.push_group()
    for side in (-1, 1):
        top = (W / 2 + side * 330, H - 170)
        bot = (W / 2 + side * 470, H + 120)
        _limb2d(ctx, bot, top, 170, 150, color)
        for wd, col in ((150, INKC), (128, (0.07, 0.085, 0.14))):
            ctx.new_path()
            ctx.move_to(top[0], top[1] + 30)
            ctx.line_to(top[0] - side * 10, top[1] - 70)
            ctx.set_line_width(wd)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_source_rgb(*col)
            ctx.stroke()
        ctx.new_path()
        ctx.move_to(top[0] - side * 52, top[1] + 10)
        ctx.line_to(top[0] - side * 44, top[1] - 80)
        ctx.set_line_width(12)
        ctx.set_source_rgb(*CYAN)
        ctx.stroke()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


def whip_lines(ctx, strength, seed=4):
    """Horizontal streaks for a fast head turn."""
    if strength <= 0.02:
        return
    rng = random.Random(seed * 100 + int(CLOCK[0] * 30))
    for _ in range(int(60 * min(1.0, strength))):
        y = rng.uniform(560, H)
        x0 = rng.uniform(-200, W)
        L = rng.uniform(200, 700)
        ctx.new_path()
        ctx.move_to(x0, y)
        ctx.line_to(x0 + L, y)
        ctx.set_line_width(rng.uniform(1.5, 5.0))
        ctx.set_source_rgba(1, 1, 1, 0.45 * min(1.0, strength))
        ctx.stroke()


def zzz(ctx, c, a):
    """Sleeping wall: little Z's rising from a screen point."""
    if a <= 0 or c is None:
        return
    for i, (dx, size) in enumerate(((0, 30), (34, 40), (76, 54))):
        ph = (CLOCK[0] * 0.9 + i * 0.33) % 1.0
        outlined_text(ctx, "Z" if i == 2 else "z", c[0] + dx, c[1] - ph * 70, "black", size, WHITE,
                      a * (0.35 + 0.65 * math.sin(math.pi * ph)))


# ------------------------------------------------------------------ HUD pieces
def pov_tag(ctx, label, alpha):
    if alpha <= 0:
        return
    T.set_font(ctx, "bold", 25)
    w = T.text_width(ctx, label, 3) + 38
    x = W - T.MARGIN - w
    rr(ctx, x, 230, w, 44, 22)
    ctx.set_source_rgba(*CYAN, 0.96 * alpha)
    ctx.fill()
    draw_text(ctx, label, x + w / 2, 261, "bold", 25, T.INK, alpha, align="center", spacing=3)


def top_shade(ctx, a=1.0):
    if a <= 0:
        return
    g = cairo.LinearGradient(0, 0, 0, 700)
    g.add_color_stop_rgba(0, *T.BG, 0.95 * a)
    g.add_color_stop_rgba(0.74, *T.BG, 0.78 * a)
    g.add_color_stop_rgba(1, *T.BG, 0.0)
    ctx.rectangle(0, 0, W, 700)
    ctx.set_source(g)
    ctx.fill()
    g = cairo.LinearGradient(0, 1560, 0, H)
    g.add_color_stop_rgba(0, *T.BG, 0.0)
    g.add_color_stop_rgba(1, *T.BG, 0.45 * a)
    ctx.rectangle(0, 1560, W, H - 1560)
    ctx.set_source(g)
    ctx.fill()


def pov_endcard(ctx, play, t):
    e = play.end_t
    a = fade(t, e, e + 0.45)
    if a <= 0:
        return
    g = cairo.LinearGradient(0, 560, 0, 720)
    g.add_color_stop_rgba(0, *T.BG, 0.0)
    g.add_color_stop_rgba(1, *T.BG, 0.86 * a)
    ctx.rectangle(0, 560, W, H - 560)
    ctx.set_source(g)
    ctx.fill()
    rise = (1 - ease_out_cubic(prog(t, e + 0.05, e + 0.6))) * 30
    l1, l2, sub = play.end_lines
    draw_text(ctx, l1, W / 2, 968 + rise, "black", 78, WHITE, fade(t, e + 0.05, e + 0.45), align="center", max_w=930)
    draw_text(ctx, l2, W / 2, 1056 + rise, "black", 78, CYAN, fade(t, e + 0.25, e + 0.65), align="center", max_w=930)
    draw_text(ctx, sub, W / 2, 1130 + rise, "med", 31, T.MUTED, fade(t, e + 0.5, e + 0.9), align="center", max_w=930)


def pov_goal_fx(ctx, cam, t, g, text=True, word="GOAL!"):
    if t < g:
        return
    u = prog(t, g, g + 0.28)
    if u < 1:
        ctx.set_source_rgba(1, 1, 1, 0.6 * (1 - u))
        ctx.paint()
    c = cam.proj((34.0, -0.6, 1.2))
    focus = c[:2] if c else (W / 2, 900)
    speed_lines(ctx, focus, 0.9 * (1 - prog(t, g, g + 0.75)), seed=5)
    if not text:                                    # the video goes on with its own finale
        return
    t0 = g + 0.02
    if t0 <= t <= t0 + 1.1:
        s = max(0.02, ease_out_back(prog(t, t0, t0 + 0.3)))
        a = fade(t, t0, t0 + 0.1, t0 + 0.75, t0 + 1.05)
        x, y = W / 2, 930
        gr = cairo.RadialGradient(x, y, 30, x, y, 420)
        gr.add_color_stop_rgba(0, *T.BG, 0.7 * a)
        gr.add_color_stop_rgba(1, *T.BG, 0.0)
        ctx.new_path()
        ctx.arc(x, y, 420, 0, 2 * math.pi)
        ctx.set_source(gr)
        ctx.fill()
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(s, s)
        draw_text(ctx, word, 0, 66, "black", 200, WHITE, a, align="center", glow=(CYAN, 38, 0.6))
        ctx.restore()
    sfx_text(ctx, "ゴール", 600, 1175, 112 * (0.8 + 0.2 * ease_out_back(prog(t, g + 0.08, g + 0.3))),
             fade(t, g + 0.08, g + 0.16, g + 0.8, g + 1.05), rot=-0.1, fill=CYAN)


# ------------------------------------------------------------------ one POV frame
def render_pov(v, seg, t, t_out):
    """Everything the eyes of seg.eye see at scene time t (no header, no intro)."""
    CLOCK[0] = t_out
    env = v.stop_env(t_out)
    cam = seg.cam(t, t_out, env)
    surf, ctx = T.new_surface()
    draw_sky(ctx, cam)
    draw_stadium(ctx, cam, t_out)
    draw_pitch(ctx, cam)
    draw_grass(ctx, cam)
    if seg.ground:
        seg.ground(ctx, cam, t, 1.0)
    flash = 0.0
    if v.goal_t is not None and t >= v.goal_t:
        flash = 1 - prog(t, v.goal_t, v.goal_t + 0.8)
    draw_goal(ctx, cam, flash)
    bp = v.ball3(t)
    figs = collect_figures(v, t, bp, seg.eye)
    for f in figs:
        ground_disc(ctx, cam, f["pos"], 0.45, (0, 0, 0, 0.28), n=16)
    items = [(cam.cam(f["J"]["hipc"])[2], 0, f) for f in figs] + [(cam.cam(bp)[2], 1, bp)]
    trail = v.trail(t)
    for d, kind, data in sorted(items, key=lambda x: -x[0]):
        if d < NEAR:
            continue
        if kind == 0:
            draw_figure(ctx, cam, data)
        else:
            draw_ball3(ctx, cam, data, trail)
    if seg.air:
        seg.air(ctx, cam, t, 1.0)
    vignette(ctx, 0.5)
    if env > 0:
        metavision(ctx, env)
        if seg.ground:
            seg.ground(ctx, cam, t, 0.8 * env)
        hl = seg.highlight(t) if callable(seg.highlight) else seg.highlight
        for f in figs:
            if f["track"] in hl:
                draw_figure(ctx, cam, f, glow=env)
        if "ball" in hl:
            draw_ball3(ctx, cam, bp)
        if seg.air:
            seg.air(ctx, cam, t, env)
        if seg.focus:
            fp = cam.proj(seg.focus(t))
            if fp:
                speed_lines(ctx, fp[:2], 0.5 * env, seed=3, n=90)
    if seg.screen:
        seg.screen(ctx, cam, t, t_out)
    if v.goal_t is not None:
        pov_goal_fx(ctx, cam, t, v.goal_t, getattr(v, "goal_text", True), getattr(v.play, "goal_word", "GOAL!"))
    return surf


# ------------------------------------------------------------------ transitions
def paint_surface(ctx, surf, alpha=1.0, scale=1.0, focus=(W / 2, H / 2)):
    ctx.save()
    ctx.translate(focus[0], focus[1])
    ctx.scale(scale, scale)
    ctx.translate(-focus[0], -focus[1])
    ctx.set_source_surface(surf, 0, 0)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


def big_label(ctx, l1, l2, a, s):
    if a <= 0:
        return
    ctx.save()
    ctx.translate(W / 2, H * 0.47)
    ctx.scale(s, s)
    draw_text(ctx, l1, 0, 40, "black", 190, WHITE, a, align="center", glow=(CYAN, 34, 0.6))
    if l2:
        outlined_text(ctx, l2, 0, 140, "xbold", 72, CYAN, a, spacing=4)
    ctx.restore()


def zoom_transition(a_surf, b_surf, p, focus, l1="POV", l2=None):
    """Board dives into the player's eyes: zoom + speed lines + white flash, then the POV view."""
    surf, ctx = T.new_surface()
    if p < 0.5:
        u = p / 0.5
        paint_surface(ctx, a_surf, 1.0, 1 + 3.4 * u ** 2.2, focus)
        speed_lines(ctx, focus, 0.25 + 0.75 * u, seed=7)
    else:
        u = (p - 0.5) / 0.5
        paint_surface(ctx, b_surf, 1.0, 1.2 - 0.2 * ease_out(u), (W / 2, CY))
        speed_lines(ctx, (W / 2, CY), 1.0 - u, seed=9)
    flash = max(0.0, 1 - abs(p - 0.5) / 0.12)
    if flash > 0:
        ctx.set_source_rgba(1, 1, 1, flash)
        ctx.paint()
    a = fade(p, 0.44, 0.54, 0.82, 0.98)
    big_label(ctx, l1, l2, a, 0.6 + 0.4 * ease_out_back(prog(p, 0.44, 0.62)))
    return surf


def wipe_transition(a_surf, b_surf, p, l1=None, l2=None):
    """Manga panel cut: the new view slides in along a slanted edge."""
    surf, ctx = T.new_surface()
    paint_surface(ctx, a_surf)
    u = ease_io(p)
    edge = lerp(W + 520, -40, u)
    slope = 0.42
    ctx.save()
    ctx.new_path()
    ctx.move_to(edge, 0)
    ctx.line_to(W + 900, 0)
    ctx.line_to(W + 900, H)
    ctx.line_to(edge - H * slope, H)
    ctx.close_path()
    ctx.clip()
    paint_surface(ctx, b_surf, 1.0, 1.08 - 0.08 * u)
    ctx.restore()
    if u < 0.999:
        ctx.new_path()
        ctx.move_to(edge, 0)
        ctx.line_to(edge - H * slope, H)
        ctx.set_line_width(30)
        ctx.set_source_rgb(*INKC)
        ctx.stroke()
        ctx.move_to(edge + 20, 0)
        ctx.line_to(edge + 20 - H * slope, H)
        ctx.set_line_width(9)
        ctx.set_source_rgb(1, 1, 1)
        ctx.stroke()
    speed_lines(ctx, (W / 2, CY), 0.6 * (1 - abs(p - 0.5) * 2), seed=11)
    if l1:
        a = fade(p, 0.3, 0.45, 0.8, 0.97)
        big_label(ctx, l1, l2, a, 0.7 + 0.3 * ease_out_back(prog(p, 0.3, 0.5)))
    return surf
