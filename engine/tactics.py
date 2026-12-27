"""Shared drawing engine for animated tactics plays in Instagram-Reel format (1080x1920)."""
import math
import os

import cairo

W, H = 1080, 1920
FPS = 30
S = 14.0                    # px per metre
PX0 = (W - 68 * S) / 2      # left touchline (px)
MARGIN = PX0                # layout margin of header texts (fixed, independent of the board zoom)
TEXT_W = W - 2 * MARGIN     # width of the header column
PY0 = 580.0                 # goal line (px)
VIEW = 63.0                 # metres visible below the goal line
R = 1.45 * S                # player radius (px)
DEFAULT_VIEW = (14.0, 34.0, 580.0, 63.0)    # px per metre, centre x (m), goal-line y (px), metres visible


TOP = 0.0                   # first metre (from the opponent's goal line) visible at the top of the board


def apply_view(play=None, t=None):
    """Board camera: plays may zoom in with play.view = (px_per_m, centre_x, goal_line_px, metres)
    and scroll along the pitch with play.cam_y(t) = metres hidden above the board's top edge."""
    global S, PX0, PY0, VIEW, R, TOP
    s, xm, py0, view = getattr(play, "view", None) or DEFAULT_VIEW
    cam_y = getattr(play, "cam_y", None)
    TOP = 0.0
    if cam_y is not None and t is not None:
        TOP = cam_y(t)
        py0 = 580.0 - TOP * s
        view = TOP + (1462.0 - 580.0) / s
    S, PX0, PY0, VIEW, R = s, W / 2 - xm * s, py0, view, 1.45 * s

BG = (0.027, 0.043, 0.082)
GRASS_A = (0.067, 0.243, 0.172)
GRASS_B = (0.058, 0.216, 0.153)
BLUE = (0.18, 0.42, 1.0)
CYAN = (0.24, 0.86, 1.0)
RED = (0.96, 0.27, 0.30)
AMBER = (1.0, 0.70, 0.16)
YELLOW = (1.0, 0.86, 0.32)
WHITE = (1.0, 1.0, 1.0)
MUTED = (0.74, 0.79, 0.88)
INK = (0.08, 0.09, 0.13)

INTRO = 1.35        # logo card at the start: the first frame is the cover
INTRO_FADE = 0.45   # crossfade from the card into the play
OUTRO = 0.6         # crossfade back to the card at the end -> seamless loop
MARK_PNG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo", "mark_640.png")
_MARK = []

CLOCK = [0.0]   # output (real) time – drives pulses so they keep moving during freeze-frames


def P(x, y):
    return PX0 + x * S, PY0 + y * S


# ------------------------------------------------------------------ easing
def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def prog(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


def ease_in(u, k=2.2):
    return clamp(u) ** k


def ease_io(u):
    return 0.5 - 0.5 * math.cos(math.pi * u)


def ease_out(u, k=2.0):
    return 1 - (1 - u) ** k


def ease_out_cubic(u):
    return 1 - (1 - u) ** 3


def ease_out_back(u, s=1.6):
    u -= 1
    return u * u * ((s + 1) * u + s) + 1


def sprint(u, a=0.3):
    """Accelerate, then keep top speed."""
    f = u * u / (2 * a) if u <= a else u - a / 2
    return f / (1 - a / 2)


def fade(t, i0, i1, o0=None, o1=None):
    a = prog(t, i0, i1)
    if o0 is not None:
        a *= 1 - prog(t, o0, o1)
    return a


def lerp(a, b, u):
    return a + (b - a) * u


def lerp2(p, q, u):
    return (lerp(p[0], q[0], u), lerp(p[1], q[1], u))


def bez(p0, p1, p2, p3, u):
    v = 1 - u
    a, b, c, d = v * v * v, 3 * v * v * u, 3 * v * u * u, u * u * u
    return (a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
            a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1])


def angle_to(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


def pulse(freq=1.1):
    return 0.5 + 0.5 * math.sin(CLOCK[0] * 2 * math.pi * freq)


class Track:
    def __init__(self, start):
        self.start = start
        self.end = start
        self.segs = []

    def move(self, t0, t1, to, ctrl=None, ease=ease_io):
        pts = (self.end, ctrl[0], ctrl[1], to) if ctrl else (self.end, to)
        self.segs.append((t0, t1, pts, ease))
        self.end = to
        return self

    def pos(self, t):
        p = self.start
        for t0, t1, pts, ease in self.segs:
            if t < t0:
                return p
            u = ease(prog(t, t0, t1))
            p = bez(*pts, u) if len(pts) == 4 else lerp2(pts[0], pts[1], u)
            if t < t1:
                return p
        return p


# ------------------------------------------------------------------ time warp (freeze-frames)
def make_scene_time(holds):
    """holds: (scene_time, freeze_seconds, ramp) – ramp > 0 slows down smoothly into the freeze."""
    holds = sorted(holds)

    def scene_time(t):
        shift = 0.0
        for h in holds:
            th, d, r = h[:3]
            k = h[3] if len(h) > 3 else 0.0                  # k > 0: slow motion at speed k instead of a freeze
            a = th - r + shift
            if t < a:
                return t - shift
            tr = 2 * r
            s = t - a
            if tr > 0 and s < tr:
                u = s / tr
                return th - r + s - (1 - k) * s * u / 2
            s -= tr
            if s < d:
                return th + k * r + k * s
            s -= d
            if tr > 0 and s < tr:
                u = s / tr
                return th + k * r + k * d + k * s + (1 - k) * s * u / 2
            shift += (d + 2 * r) * (1 - k)
        return t - shift
    return scene_time


def out_duration(dur, holds):
    return dur + sum((h[1] + 2 * h[2]) * (1 - (h[3] if len(h) > 3 else 0.0)) for h in holds)


# ------------------------------------------------------------------ text & shapes
def set_font(ctx, key, size):
    fam = {"black": "Inter Display Black", "xbold": "Inter Display ExtraBold",
           "semi": "Inter Display SemiBold", "med": "Inter Display Medium"}
    if key == "jp":
        ctx.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    elif key == "bold":
        ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    else:
        ctx.select_font_face(fam[key], cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text_width(ctx, s, spacing=0.0):
    if not spacing:
        return ctx.text_extents(s).x_advance
    return sum(ctx.text_extents(ch).x_advance for ch in s) + spacing * (len(s) - 1)


def draw_text(ctx, s, x, y, key, size, rgb, alpha=1.0, align="left", spacing=0.0,
              glow=None, max_w=None):
    if alpha <= 0:
        return 0
    set_font(ctx, key, size)
    w = text_width(ctx, s, spacing)
    if max_w and w > max_w:
        size *= max_w / w
        set_font(ctx, key, size)
        w = text_width(ctx, s, spacing)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    ctx.new_path()
    if not spacing:
        ctx.move_to(x, y)
        ctx.text_path(s)
    else:
        cx = x
        for ch in s:
            ctx.move_to(cx, y)
            ctx.text_path(ch)
            cx += ctx.text_extents(ch).x_advance + spacing
    path = ctx.copy_path()
    if glow:
        grgb, gw, ga = glow
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for k, a in ((1.0, 0.25), (0.65, 0.45), (0.35, 0.8)):
            ctx.new_path()
            ctx.append_path(path)
            ctx.set_source_rgba(*grgb, ga * a * alpha)
            ctx.set_line_width(gw * k)
            ctx.stroke()
        ctx.new_path()
        ctx.append_path(path)
    ctx.set_source_rgba(*rgb, alpha)
    ctx.fill()
    return w


def rr(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def stroke_poly(ctx, pts, rgb, alpha, width, dash=None, offset=0.0):
    if len(pts) < 2 or alpha <= 0:
        return
    ctx.new_path()
    ctx.move_to(*P(*pts[0]))
    for p in pts[1:]:
        ctx.line_to(*P(*p))
    ctx.set_source_rgba(*rgb, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if dash:
        ctx.set_dash(dash, offset)
    ctx.stroke()
    ctx.set_dash([])


def bez_pts(pts, u0, u1, n=60):
    if len(pts) == 2:
        return [lerp2(pts[0], pts[1], u0 + (u1 - u0) * i / n) for i in range(n + 1)]
    return [bez(*pts, u0 + (u1 - u0) * i / n) for i in range(n + 1)]


def curve_at(pts, u):
    return lerp2(pts[0], pts[1], u) if len(pts) == 2 else bez(*pts, u)


def arrow_head(ctx, tip, prev, rgb, alpha, size=20):
    if alpha <= 0:
        return
    x1, y1 = P(*tip)
    x0, y0 = P(*prev)
    ang = math.atan2(y1 - y0, x1 - x0)
    ctx.new_path()
    ctx.move_to(x1 + math.cos(ang) * 6, y1 + math.sin(ang) * 6)
    ctx.line_to(x1 - size * math.cos(ang - 0.45), y1 - size * math.sin(ang - 0.45))
    ctx.line_to(x1 - size * math.cos(ang + 0.45), y1 - size * math.sin(ang + 0.45))
    ctx.close_path()
    ctx.set_source_rgba(*rgb, alpha)
    ctx.fill()


def run_path(ctx, pts, t, reveal, run, ease, alpha, rgb=CYAN, arrow=True):
    """Dashed movement arrow: drawn in during `reveal`, eaten up while the player runs during `run`."""
    if alpha <= 0:
        return
    if t < run[0]:
        u0, u1 = 0.0, ease_io(prog(t, *reveal))
    else:
        u0, u1 = ease(prog(t, *run)), 1.0
    if u1 - u0 > 0.02:
        stroke_poly(ctx, bez_pts(pts, u0, u1), rgb, 0.95 * alpha, 4.5, dash=[14, 11],
                    offset=-CLOCK[0] * 36)
        if arrow and u1 > 0.97:
            arrow_head(ctx, pts[-1], curve_at(pts, 0.94), rgb, 0.95 * alpha)


def dotted_trail(ctx, pts, u, alpha, rgb=WHITE):
    if alpha > 0 and u > 0.01:
        stroke_poly(ctx, bez_pts(pts, 0, u), rgb, 0.85 * alpha, 4.5, dash=[0.1, 11])


def draw_cone(ctx, origin, ang, half, length_m, rgb, alpha, strength=0.45):
    if alpha <= 0:
        return
    x, y = P(*origin)
    rc = length_m * S
    ctx.new_path()
    ctx.move_to(x, y)
    ctx.arc(x, y, rc, ang - half, ang + half)
    ctx.close_path()
    g = cairo.RadialGradient(x, y, R, x, y, rc)
    g.add_color_stop_rgba(0, *rgb, strength * alpha)
    g.add_color_stop_rgba(1, *rgb, 0.0)
    ctx.set_source(g)
    ctx.fill()


def ripple(ctx, pos, t, t0, rgb=CYAN, dur=0.6, grow=46):
    u = prog(t, t0, t0 + dur)
    if 0 < u < 1:
        x, y = P(*pos)
        ctx.new_path()
        ctx.arc(x, y, R + 6 + grow * ease_out(u), 0, 2 * math.pi)
        ctx.set_source_rgba(*rgb, 0.7 * (1 - u))
        ctx.set_line_width(3)
        ctx.stroke()


def dashed_circle(ctx, pos, radius_m, alpha, label=None, label_pos=None, label_align="center"):
    if alpha <= 0:
        return
    x, y = P(*pos)
    ctx.new_path()
    ctx.arc(x, y, radius_m * S, 0, 2 * math.pi)
    ctx.set_source_rgba(*CYAN, alpha * (0.14 + 0.08 * pulse()))
    ctx.fill_preserve()
    ctx.set_source_rgba(*CYAN, 0.9 * alpha)
    ctx.set_line_width(3)
    ctx.set_dash([12, 9], -CLOCK[0] * 40)
    ctx.stroke()
    ctx.set_dash([])
    if label:
        lx, ly = P(*label_pos)
        draw_text(ctx, label, lx, ly, "black", 24, CYAN, alpha, align=label_align, spacing=3)


def draw_tag(ctx, pos, label, alpha, below=True, bg=CYAN, fg=INK, rise=0.0):
    if alpha <= 0:
        return
    x, y = P(*pos)
    set_font(ctx, "bold", 19)
    w = text_width(ctx, label, 2.5) + 26
    top = (y + R + 14 - rise) if below else (y - R - 46 + rise)
    rr(ctx, x - w / 2, top, w, 32, 16)
    ctx.set_source_rgba(*bg, 0.95 * alpha)
    ctx.fill()
    draw_text(ctx, label, x, top + 23, "bold", 19, fg, alpha, align="center", spacing=2.5)


def pitch_rect(ctx):
    x0, y0 = P(0, -3.6)
    x1, y1 = P(68, VIEW)
    x0, x1 = max(x0 - 12, 52.0), min(x1 + 12, W - 52.0)
    y0 = max(y0, 530.0)
    rr(ctx, x0, y0, x1 - x0, y1 - y0, 28)


# ------------------------------------------------------------------ static layers
def draw_background(ctx):
    ctx.set_source_rgb(*BG)
    ctx.paint()
    g = cairo.RadialGradient(W * 0.5, 260, 40, W * 0.5, 260, 1100)
    g.add_color_stop_rgba(0, 0.09, 0.16, 0.36, 0.55)
    g.add_color_stop_rgba(1, 0.09, 0.16, 0.36, 0.0)
    ctx.set_source(g)
    ctx.paint()


def draw_pitch(ctx):
    ctx.save()
    pitch_rect(ctx)
    ctx.clip()
    x0, _ = P(-1, 0)
    for i in range(-1, 21):
        _, ya = P(0, i * 5.25)
        _, yb = P(0, (i + 1) * 5.25)
        ctx.rectangle(x0 - 20, ya, 68 * S + 60, yb - ya)
        ctx.set_source_rgb(*(GRASS_A if i % 2 == 0 else GRASS_B))
        ctx.fill()

    ctx.set_source_rgba(1, 1, 1, 0.72)
    ctx.set_line_width(3)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)

    def line(a, b):
        ctx.move_to(*P(*a))
        ctx.line_to(*P(*b))

    def rect_m(xa, ya, xb, yb):
        line((xa, ya), (xa, yb))
        line((xa, yb), (xb, yb))
        line((xb, yb), (xb, ya))

    line((0, 0), (68, 0))
    line((0, 0), (0, VIEW + 2))
    line((68, 0), (68, VIEW + 2))
    line((0, 52.5), (68, 52.5))
    rect_m(13.84, 0, 54.16, 16.5)
    rect_m(24.84, 0, 43.16, 5.5)
    if VIEW > 70:                                # our own half when the board scrolls back
        line((0, 105), (68, 105))
        line((13.84, 105), (13.84, 88.5))
        line((13.84, 88.5), (54.16, 88.5))
        line((54.16, 88.5), (54.16, 105))
        line((24.84, 105), (24.84, 99.5))
        line((24.84, 99.5), (43.16, 99.5))
        line((43.16, 99.5), (43.16, 105))
    ctx.stroke()
    arcs = [((34, 11), 9.15, 36.87, 143.13), ((34, 52.5), 9.15, 0, 360), ((0, 0), 1.0, 0, 90),
            ((68, 0), 1.0, 90, 180)]
    if VIEW > 70:
        arcs += [((34, 94), 9.15, 216.87, 323.13), ((0, 105), 1.0, 270, 360), ((68, 105), 1.0, 180, 270)]
    for (cx, cy), r, a0, a1 in arcs:
        px, py = P(cx, cy)
        ctx.new_sub_path()
        ctx.arc(px, py, r * S, math.radians(a0), math.radians(a1))
        ctx.stroke()
    for c in [(34, 11), (34, 52.5)] + ([(34, 94)] if VIEW > 70 else []):
        px, py = P(*c)
        ctx.arc(px, py, 4, 0, 2 * math.pi)
        ctx.fill()

    gx0, gy0 = P(30.34, -2.0)
    gx1, gy1 = P(37.66, 0)
    ctx.rectangle(gx0, gy0, gx1 - gx0, gy1 - gy0)
    ctx.set_source_rgba(1, 1, 1, 0.07)
    ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.16)
    ctx.set_line_width(1)
    x = 30.34
    while x <= 37.67:
        line((x, -2.0), (x, 0))
        x += 0.6
    for y in (-0.5, -1.0, -1.5):
        line((30.34, y), (37.66, y))
    ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.6)
    ctx.set_line_width(2.5)
    line((30.34, 0), (30.34, -2.0))
    line((30.34, -2.0), (37.66, -2.0))
    line((37.66, -2.0), (37.66, 0))
    ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.97)
    ctx.set_line_width(6)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    line((30.34, 0), (37.66, 0))
    ctx.stroke()
    if VIEW > 100:                               # our goal
        gx0, gy0 = P(30.34, 105)
        gx1, gy1 = P(37.66, 107)
        ctx.rectangle(gx0, gy0, gx1 - gx0, gy1 - gy0)
        ctx.set_source_rgba(1, 1, 1, 0.07)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.97)
        ctx.set_line_width(6)
        line((30.34, 105), (37.66, 105))
        ctx.stroke()
    ctx.restore()


def draw_pitch_topfade(ctx):
    """Soft top edge while the board is scrolled away from the goal line."""
    a = clamp(TOP / 4.0)
    if a <= 0:
        return
    g = cairo.LinearGradient(0, 530, 0, 640)
    g.add_color_stop_rgba(0, *BG, a)
    g.add_color_stop_rgba(1, *BG, 0.0)
    ctx.rectangle(0, 528, W, 112)
    ctx.set_source(g)
    ctx.fill()


def draw_board(ctx, play, t):
    """Background, pitch and everything on it (players, ball, overlays) - no header."""
    draw_background(ctx)
    draw_pitch(ctx)
    scroll = getattr(play, "cam_y", None) is not None
    if scroll:
        ctx.save()
        pitch_rect(ctx)
        ctx.clip()
    play.under(ctx, t)
    draw_players(ctx, play, t)
    if play.over:
        play.over(ctx, t)
    draw_ball(ctx, play, t)
    draw_goal_fx(ctx, play, t)
    if scroll:
        ctx.restore()
    draw_pitch_fade(ctx)
    draw_pitch_topfade(ctx)


def draw_pitch_fade(ctx):
    _, ya = P(0, VIEW - 8.5)
    _, yb = P(0, VIEW)
    g = cairo.LinearGradient(0, ya, 0, yb)
    g.add_color_stop_rgba(0, *BG, 0.0)
    g.add_color_stop_rgba(1, *BG, 1.0)
    ctx.rectangle(0, ya, W, yb - ya + 2)
    ctx.set_source(g)
    ctx.fill()


# ------------------------------------------------------------------ players & ball
def draw_trail(ctx, track, t, rgb, alpha=0.3, n=12, dt=0.035):
    pts = [track.pos(t - k * dt) for k in range(n + 1)]
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.4:
        return
    for k in range(n):
        stroke_poly(ctx, [pts[k], pts[k + 1]], rgb, alpha * (1 - k / n),
                    2 * R * (0.55 - 0.35 * k / n))


def draw_player(ctx, pos, color, num, glow=0.0, num_rgb=WHITE):
    x, y = P(*pos)
    ctx.save()
    ctx.translate(x + 2, y + 7)
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, R * 1.05, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.fill()
    if glow > 0:
        pl = pulse()
        rg_r = R * (2.3 + 0.4 * pl)
        g = cairo.RadialGradient(x, y, R * 0.8, x, y, rg_r)
        g.add_color_stop_rgba(0, *CYAN, 0.55 * glow)
        g.add_color_stop_rgba(1, *CYAN, 0.0)
        ctx.new_path()
        ctx.arc(x, y, rg_r, 0, 2 * math.pi)
        ctx.set_source(g)
        ctx.fill()
        ctx.arc(x, y, R + 5.5, 0, 2 * math.pi)
        ctx.set_source_rgba(*CYAN, 0.95 * glow)
        ctx.set_line_width(3)
        ctx.stroke()
    g = cairo.RadialGradient(x - R * 0.35, y - R * 0.4, R * 0.1, x, y, R)
    g.add_color_stop_rgba(0, *[min(1.0, c + 0.22) for c in color], 1)
    g.add_color_stop_rgba(1, *color, 1)
    ctx.new_path()
    ctx.arc(x, y, R, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.92)
    ctx.set_line_width(2.5)
    ctx.stroke()
    size = (21 if len(num) == 1 else 18) * (0.6 + 0.4 * S / 14.0)
    draw_text(ctx, num, x, y + size * 0.36, "xbold", size, num_rgb, 1.0, align="center")


def draw_players(ctx, play, t):
    for tr, _ in play.defenders:
        draw_trail(ctx, tr, t, RED)
    for tr, _ in play.attackers:
        draw_trail(ctx, tr, t, BLUE)
    draw_trail(ctx, play.star, t, CYAN, alpha=0.35)
    draw_trail(ctx, play.keeper, t, AMBER)
    for tr, num in play.defenders:
        draw_player(ctx, tr.pos(t), RED, num)
    draw_player(ctx, play.keeper.pos(t), AMBER, "1", num_rgb=INK)
    for tr, num in play.attackers:
        draw_player(ctx, tr.pos(t), BLUE, num)
    draw_player(ctx, play.star.pos(t), BLUE, play.star_num, glow=1.0)
    for tr, label, a_in, a_out, below in play.tags:
        a = fade(t, a_in, a_in + 0.3, a_out, a_out + 0.3)
        rise = (1 - ease_out_cubic(prog(t, a_in, a_in + 0.35))) * 10
        draw_tag(ctx, tr.pos(t), label, a, below=below, rise=rise)


def draw_ball(ctx, play, t):
    for t0, t1 in play.fast_ball:
        if t0 <= t <= t1 + 0.15:
            pts = [play.ball(max(t0, t - k * 0.02)) for k in range(8)]
            for k in range(7):
                stroke_poly(ctx, [pts[k], pts[k + 1]], WHITE, 0.55 * (1 - k / 7), 14 * (1 - k / 8))
    x, y = P(*play.ball(t))
    hgt = play.ball_h(t) if getattr(play, "ball_h", None) else 0.0   # lob: ball lifts off its shadow
    k = 1.0 / (1.0 + 0.3 * hgt)
    ctx.save()
    ctx.translate(x + 1.5, y + 4.5)
    ctx.scale(k, 0.55 * k)
    ctx.arc(0, 0, 9, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.45 * k)
    ctx.fill()
    y -= hgt * 11 * S / 14.0
    r = 9 * (0.5 + 0.5 * S / 14.0) * (1 + 0.1 * hgt)
    g = cairo.RadialGradient(x - 3, y - 3, 1, x, y, r + 0.5)
    g.add_color_stop_rgba(0, 1, 1, 1, 1)
    g.add_color_stop_rgba(1, 0.80, 0.85, 0.92, 1)
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.05, 0.08, 0.12, 0.6)
    ctx.set_line_width(1.5)
    ctx.stroke()


def draw_goal_fx(ctx, play, t):
    g0 = play.goal_t
    if t >= g0:
        u = prog(t, g0, g0 + 0.7)
        if u < 1:
            gx0, gy0 = P(30.34, -2.0)
            gx1, gy1 = P(37.66, 0)
            ctx.rectangle(gx0, gy0, gx1 - gx0, gy1 - gy0)
            ctx.set_source_rgba(1, 1, 1, 0.55 * (1 - u))
            ctx.fill()
            bx, by = P(*play.goal_pos)
            ctx.new_path()
            ctx.arc(bx, by, 12 + 110 * ease_out(u), 0, 2 * math.pi)
            ctx.set_source_rgba(*CYAN, 0.85 * (1 - u))
            ctx.set_line_width(4)
            ctx.stroke()
    t0 = g0 + 0.02
    if t0 <= t <= t0 + 1.05:
        s = max(0.02, ease_out_back(prog(t, t0, t0 + 0.3)))
        a = fade(t, t0, t0 + 0.1, t0 + 0.65, t0 + 1.0)
        x, y = P(*play.tor_pos)
        g = cairo.RadialGradient(x, y, 30, x, y, 360)
        g.add_color_stop_rgba(0, *BG, 0.72 * a)
        g.add_color_stop_rgba(1, *BG, 0.0)
        ctx.new_path()
        ctx.arc(x, y, 360, 0, 2 * math.pi)
        ctx.set_source(g)
        ctx.fill()
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(s, s)
        draw_text(ctx, getattr(play, "goal_word", "GOAL!"), 0, 58, "black", 170, WHITE, a, align="center",
                  glow=(CYAN, 34, 0.55))
        ctx.restore()


# ------------------------------------------------------------------ header / end card
def draw_header(ctx, play, t):
    left = MARGIN
    draw_text(ctx, play.kicker, left, 262, "bold", 25, CYAN, 1.0, spacing=3)
    draw_text(ctx, play.title, left, 334, "black", 74, WHITE, 1.0, max_w=TEXT_W)
    gap = 10
    n = len(play.steps)
    seg = (TEXT_W - (n - 1) * gap) / n
    for i, (t0, t1, _, _) in enumerate(play.steps):
        x = left + i * (seg + gap)
        rr(ctx, x, 360, seg, 7, 3.5)
        ctx.set_source_rgba(1, 1, 1, 0.16)
        ctx.fill()
        f = 1.0 if t >= play.end_t else prog(t, t0, t1)
        if f > 0:
            rr(ctx, x, 360, max(7, seg * f), 7, 3.5)
            ctx.set_source_rgba(*CYAN, 0.95)
            ctx.fill()
    for i, (t0, t1, title, sub) in enumerate(play.steps):
        a = prog(t, t0, t0 + 0.3) * (1 - prog(t, t1 - 0.15, t1 + 0.02))
        if a <= 0:
            continue
        dy = (1 - ease_out_cubic(prog(t, t0, t0 + 0.35))) * 16
        w = draw_text(ctx, f"0{i + 1}", left, 446 + dy, "xbold", 52, CYAN, a)
        draw_text(ctx, title, left + w + 20, 446 + dy, "xbold", 52, WHITE, a)
        draw_text(ctx, sub, left, 492 + dy, "med", 31, MUTED, a, max_w=TEXT_W)


def draw_endcard(ctx, play, t):
    e = play.end_t
    a = fade(t, e, e + 0.45)
    if a <= 0:
        return
    pitch_rect(ctx)
    ctx.set_source_rgba(*BG, 0.86 * a)
    ctx.fill()
    rise = (1 - ease_out_cubic(prog(t, e + 0.05, e + 0.6))) * 30
    l1, l2, sub = play.end_lines
    draw_text(ctx, l1, W / 2, 968 + rise, "black", 78, WHITE, fade(t, e + 0.05, e + 0.45),
              align="center", max_w=930)
    draw_text(ctx, l2, W / 2, 1056 + rise, "black", 78, CYAN, fade(t, e + 0.25, e + 0.65),
              align="center", max_w=930)
    draw_text(ctx, sub, W / 2, 1130 + rise, "med", 31, MUTED, fade(t, e + 0.5, e + 0.9),
              align="center", max_w=930)


def draw_watermark(ctx, y=1508):
    draw_text(ctx, "@11isagiii", W / 2, y, "semi", 26, WHITE, 0.55, align="center", spacing=1)


# ------------------------------------------------------------------ intro card (logo)
def draw_hook(ctx, play, alpha, zoom=1.0):
    """Hook card (Joni 15.12.2026): the first frame is the strongest moment of the video, frozen, with a question
    and the logo small on top. play.hook_pic is a full-size frame, play.hook_lines the question (1-3 lines)."""
    if not _MARK:
        _MARK.append(cairo.ImageSurface.create_from_png(MARK_PNG))
    mark = _MARK[0]
    ctx.push_group()
    ctx.set_source_rgb(*BG)
    ctx.paint()
    ctx.save()
    ctx.translate(W / 2, 960)
    ctx.scale(1.04 * zoom, 1.04 * zoom)
    ctx.translate(-W / 2, -960)
    ctx.set_source_surface(play.hook_pic, 0, 0)
    ctx.paint()
    ctx.restore()
    g = cairo.LinearGradient(0, 0, 0, 1920)                    # dark top for the logo, dark bottom for the text
    g.add_color_stop_rgba(0.0, *BG, 0.96)
    g.add_color_stop_rgba(0.2, *BG, 0.78)
    g.add_color_stop_rgba(0.34, *BG, 0.2)
    g.add_color_stop_rgba(0.55, *BG, 0.1)
    g.add_color_stop_rgba(0.78, *BG, 0.78)
    g.add_color_stop_rgba(1.0, *BG, 0.95)
    ctx.rectangle(0, 0, W, 1920)
    ctx.set_source(g)
    ctx.fill()
    s = 0.42                                                   # the logo, small but right at the start
    ctx.save()
    ctx.translate(W / 2 - mark.get_width() * s / 2, 120)
    ctx.scale(s, s)
    ctx.set_source_surface(mark, 0, 0)
    ctx.paint()
    ctx.restore()
    ky = 120 + mark.get_height() * s + 52
    set_font(ctx, "bold", 26)
    kw = text_width(ctx, play.intro_kicker, 6) + 56          # dark pill so the kicker reads over the players
    ctx.new_path()
    ctx.arc(W / 2 - kw / 2 + 24, ky - 9, 24, math.pi / 2, 3 * math.pi / 2)
    ctx.arc(W / 2 + kw / 2 - 24, ky - 9, 24, -math.pi / 2, math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgba(*BG, 0.82)
    ctx.fill()
    draw_text(ctx, play.intro_kicker, W / 2, ky, "bold", 26, CYAN, 1.0, align="center", spacing=6)
    lines = getattr(play, "hook_lines", None) or play.intro_title
    y = 1500 - 104 * (len(lines) - 1)
    for line in lines:
        draw_text(ctx, line, W / 2, y, "black", 96, WHITE, 1.0, align="center", max_w=960,
                  glow=(CYAN, 26, 0.45))
        y += 104
    draw_text(ctx, " ".join(play.intro_title), W / 2, y + 10, "bold", 34, CYAN, 0.95, align="center",
              spacing=3, max_w=960)
    draw_watermark(ctx, 1850)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


def draw_intro(ctx, play, alpha, zoom=1.0):
    if alpha <= 0:
        return
    if getattr(play, "hook_pic", None) is not None:
        return draw_hook(ctx, play, alpha, zoom)
    if not _MARK:
        _MARK.append(cairo.ImageSurface.create_from_png(MARK_PNG))
    mark = _MARK[0]
    ctx.push_group()
    ctx.set_source_rgb(*BG)
    ctx.paint()
    g = cairo.RadialGradient(W / 2, 691, 0, W / 2, 691, 1342)
    g.add_color_stop_rgb(0.0, 0.071, 0.188, 0.420)
    g.add_color_stop_rgb(0.38, 0.039, 0.086, 0.192)
    g.add_color_stop_rgb(0.72, 0.024, 0.039, 0.078)
    g.add_color_stop_rgb(1.0, *BG)
    ctx.set_source(g)
    ctx.paint()
    ctx.save()
    ctx.translate(W / 2, 960)
    ctx.scale(zoom, zoom)
    ctx.translate(-W / 2, -960)
    ctx.set_source_surface(mark, (W - mark.get_width()) / 2, 300)
    ctx.paint()
    draw_text(ctx, play.intro_kicker, W / 2, 1004, "bold", 30, CYAN, 1.0, align="center", spacing=6)
    y = 1100
    for line in play.intro_title:
        draw_text(ctx, line, W / 2, y, "black", 86, WHITE, 1.0, align="center", max_w=940)
        y += 88
    draw_text(ctx, getattr(play, "intro_sub", "CAM with a striker's hunger"), W / 2, y - 10, "med", 32,
              (0.75, 0.79, 0.87), 1.0, align="center")
    jp = getattr(play, "intro_jp", None)
    if jp:
        draw_text(ctx, jp, W / 2, y + 62, "jp", 40, CYAN, 0.9, align="center", spacing=10)
    ctx.restore()
    draw_watermark(ctx)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


# ------------------------------------------------------------------ render
class Play:
    def __init__(self, **kw):
        self.over = None
        self.tags = []
        self.fast_ball = []
        self.star_num = "11"
        self.__dict__.update(kw)
        if not hasattr(self, "intro_kicker"):
            self.intro_kicker = self.kicker
        if not hasattr(self, "intro_title"):
            self.intro_title = [self.title]
        self.set_holds(self.holds)

    def set_holds(self, holds):
        self.holds = sorted(holds)
        self.scene_time = make_scene_time(self.holds)
        self.dur_out = out_duration(self.dur, self.holds)
        self.dur_total = INTRO + self.dur_out

    def hold_window(self, th):
        """Output-time window [start, end) of the freeze-frame at scene time th."""
        shift = 0.0
        for hh in self.holds:
            h, d, r = hh[:3]
            k = hh[3] if len(hh) > 3 else 0.0
            if abs(h - th) < 1e-9:
                start = INTRO + h + shift + r
                return start, start + d
            shift += (d + 2 * r) * (1 - k)
        raise KeyError(th)

    def out_time(self, scene_t):
        """First output time at which the scene reaches scene_t (for writing voice-over cues)."""
        t = 0.0
        while self.scene_time(t) < scene_t and t < self.dur_out:
            t += 0.01
        return INTRO + t


def new_surface():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(fo)
    return surf, ctx


def intro_outro(ctx, play, t_out):
    a_in = 1 - ease_io(prog(t_out, INTRO - INTRO_FADE, INTRO))
    if a_in > 0:
        draw_intro(ctx, play, a_in, zoom=1 + 0.06 * (1 - a_in))
    a_out = ease_io(prog(t_out, play.dur_total - OUTRO, play.dur_total))
    if a_out > 0:
        draw_intro(ctx, play, a_out)


def render(play, t_out):
    surf = render_scene(play, t_out)
    intro_outro(cairo.Context(surf), play, t_out)
    return surf


def render_scene(play, t_out, t=None):
    """The tactics board at output time t_out (scene time t), without the logo intro/outro."""
    CLOCK[0] = t_out
    if t is None:
        t = play.scene_time(max(0.0, t_out - INTRO))
    apply_view(play, t)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(fo)

    draw_board(ctx, play, t)
    draw_header(ctx, play, t)
    draw_endcard(ctx, play, t)
    draw_watermark(ctx)
    return surf


def render_all(play, outdir):
    os.makedirs(outdir, exist_ok=True)
    n = int(round(play.dur_total * FPS))
    for i in range(n):
        render(play, i / FPS).write_to_png(os.path.join(outdir, f"{i:04d}.png"))
    return n
