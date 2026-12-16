#!/usr/bin/env python3
"""Raumdeuter – animierter Spielzug im Reel-Format (1080x1920).

Usage:
  python3 anim.py frames/            -> renders all frames as PNG
  python3 anim.py preview/ 1.9 5.3   -> renders only the given timestamps (seconds)
"""
import math
import os
import sys

import cairo

W, H = 1080, 1920
FPS = 30
DUR = 11.0

# ---------------------------------------------------------------- geometry
S = 14.0                    # px per metre
PX0 = (W - 68 * S) / 2      # left touchline in px
PY0 = 580.0                 # goal line in px
VIEW = 63.0                 # metres visible below the goal line
R = 1.45 * S                # player radius in px


def P(x, y):
    return PX0 + x * S, PY0 + y * S


# ---------------------------------------------------------------- colours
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


# ---------------------------------------------------------------- easing / helpers
def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def prog(t, t0, t1):
    return clamp((t - t0) / (t1 - t0))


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
    """Accelerate, then keep top speed (arrives at full pace)."""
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


# ---------------------------------------------------------------- the play
RUN = ((31.5, 30.5), (25.0, 32.0), (22.0, 20.0), (21.0, 14.2))      # striker's run
RUN_T = (4.45, 6.45)
PASS = ((22.4, 43.1), (23.4, 32.5), (22.4, 21.5), (21.2, 12.3))     # through ball
PASS_T = (4.75, 6.45)
TOUCH_T = (6.45, 6.9)
SHOT = ((24.0, 9.9), (29.5, 8.2), (34.5, 3.0), (36.6, -0.8))        # far-post finish
SHOT_T = (6.9, 7.3)

ST = (Track((30.0, 26.3))                       # striker – #11
      .move(3.0, 3.9, RUN[0])                   # comes short, drags the centre-back
      .move(*RUN_T, RUN[3], ctrl=(RUN[1], RUN[2]), ease=sprint)
      .move(*TOUCH_T, (23.0, 11.6))             # first touch
      .move(6.9, 7.5, (23.9, 10.5), ease=ease_out))
CM = Track((22.5, 45.0)).move(4.95, 6.3, (23.6, 40.2))                      # #8 passer
AM = Track((41.0, 38.0)).move(5.0, 7.0, (38.5, 19.0))                       # #10
LW = Track((7.0, 32.0)).move(3.0, 3.9, (5.5, 27.0)).move(5.0, 7.0, (9.5, 16.5))  # #7 winger

LB = Track((14.0, 24.5)).move(3.1, 3.9, (11.5, 24.8)).move(5.1, 6.8, (15.8, 17.0))
LCB = (Track((27.0, 24.5)).move(3.15, 4.0, (29.6, 26.6))
       .move(5.15, 6.8, (25.0, 15.8), ctrl=((29.0, 24.5), (26.8, 19.5))))
RCB = Track((39.0, 24.5)).move(3.2, 4.0, (37.5, 24.6)).move(5.0, 6.9, (31.0, 12.0))
RB = Track((53.0, 24.5)).move(5.0, 6.9, (45.0, 17.5))
DM = Track((29.0, 37.0)).move(2.6, 4.5, (25.6, 41.6)).move(5.0, 6.9, (27.0, 31.0))
GK = (Track((34.0, 3.0)).move(5.8, 6.7, (29.4, 3.7))
      .move(7.0, 7.45, (32.9, 2.3), ease=ease_out_cubic))

DEFENDERS = [(LB, "3"), (LCB, "4"), (RCB, "5"), (RB, "2"), (DM, "6")]
ATTACKERS = [(CM, "8"), (AM, "10"), (LW, "7")]


def ball_pos(t):
    if t < PASS_T[0]:
        x, y = CM.pos(t)
        return (x - 0.1, y - 1.9)
    if t < PASS_T[1]:
        return bez(*PASS, ease_out(prog(t, *PASS_T), 2.6))
    if t < TOUCH_T[1]:
        return lerp2(PASS[3], SHOT[0], ease_io(prog(t, *TOUCH_T)))
    if t < SHOT_T[1]:
        return bez(*SHOT, ease_out(prog(t, *SHOT_T), 2.0))
    return lerp2(SHOT[3], (36.2, -1.3), ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))


STEPS = [
    (0.4, 3.0, "Raum erkennen", "Schulterblick – wo ist die Lücke?"),
    (3.0, 4.5, "Gegner locken", "Kurz entgegenkommen – der Verteidiger rückt mit"),
    (4.5, 6.45, "Steilpass", "Im richtigen Moment starten – kein Abseits"),
    (6.45, 8.3, "Abschluss", "Mitnehmen und ab ins lange Eck"),
]
END_T = 8.3

# Short pauses so viewers can read: (scene time, pause length)
HOLDS = [(2.75, 0.6), (4.45, 0.45)]
DUR_OUT = DUR + sum(d for _, d in HOLDS)
CLOCK = [0.0]   # real (output) time, used for pulses so they keep moving during pauses


def scene_time(t):
    acc = 0.0
    for th, d in HOLDS:
        if t < th + acc:
            return t - acc
        if t < th + acc + d:
            return th
        acc += d
    return t - acc


# ---------------------------------------------------------------- drawing primitives
def set_font(ctx, key, size):
    fam = {"black": "Inter Display Black", "xbold": "Inter Display ExtraBold",
           "semi": "Inter Display SemiBold", "med": "Inter Display Medium"}
    if key == "bold":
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
    return [bez(*pts, u0 + (u1 - u0) * i / n) for i in range(n + 1)]


def arrow_head(ctx, tip, prev, rgb, alpha, size=20):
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


def pitch_rect(ctx):
    x0, y0 = P(0, -3.6)
    x1, y1 = P(68, VIEW)
    rr(ctx, x0 - 12, y0, (x1 - x0) + 24, y1 - y0, 28)


# ---------------------------------------------------------------- layers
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
    for i in range(-1, 13):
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
    ctx.stroke()
    for (cx, cy), r, a0, a1 in [((34, 11), 9.15, 36.87, 143.13), ((34, 52.5), 9.15, 0, 360),
                                ((0, 0), 1.0, 0, 90), ((68, 0), 1.0, 90, 180)]:
        px, py = P(cx, cy)
        ctx.new_sub_path()
        ctx.arc(px, py, r * S, math.radians(a0), math.radians(a1))
        ctx.stroke()
    for c in [(34, 11), (34, 52.5)]:
        px, py = P(*c)
        ctx.arc(px, py, 4, 0, 2 * math.pi)
        ctx.fill()

    # goal (top-down): net box behind the line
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
    ctx.restore()


def draw_pitch_fade(ctx):
    _, ya = P(0, 54.5)
    _, yb = P(0, VIEW)
    g = cairo.LinearGradient(0, ya, 0, yb)
    g.add_color_stop_rgba(0, *BG, 0.0)
    g.add_color_stop_rgba(1, *BG, 1.0)
    ctx.rectangle(0, ya, W, yb - ya + 2)
    ctx.set_source(g)
    ctx.fill()


def zone_quad(t):
    tz = min(t, 4.5)
    l1 = LB.pos(tz)
    l2 = LCB.pos(tz)
    return [(l1[0] + 1.8, l1[1] - 1.7), (l2[0] - 1.8, l2[1] - 1.7),
            (l2[0] - 3.4, 8.5), (l1[0] + 3.8, 8.5)]


def draw_zone(ctx, t):
    a = fade(t, 2.05, 2.45, 6.15, 6.55)
    if a <= 0:
        return
    q = zone_quad(t)
    pulse = 0.5 + 0.5 * math.sin(CLOCK[0] * 2 * math.pi * 1.1)
    ctx.new_path()
    ctx.move_to(*P(*q[0]))
    for p in q[1:]:
        ctx.line_to(*P(*p))
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgba(*CYAN, a * (0.15 + 0.08 * pulse))
    ctx.fill()
    ctx.append_path(path)
    ctx.set_source_rgba(*CYAN, a * 0.85)
    ctx.set_line_width(3)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_dash([14, 10], -CLOCK[0] * 40)
    ctx.stroke()
    ctx.set_dash([])
    cx = sum(p[0] for p in q) / 4
    cy = sum(p[1] for p in q) / 4 + 1.2
    x, y = P(cx, cy)
    draw_text(ctx, "RAUM", x, y, "black", 29, CYAN, fade(t, 2.15, 2.5, 3.85, 4.1),
              align="center", spacing=4)


def offside_y(t):
    return min(LB.pos(t)[1], LCB.pos(t)[1], RCB.pos(t)[1], RB.pos(t)[1])


def draw_offside(ctx, t):
    a = fade(t, 3.25, 3.6, 5.05, 5.4)
    if a <= 0:
        return
    y = offside_y(t)
    stroke_poly(ctx, [(0.3, y), (67.7, y)], YELLOW, 0.85 * a, 3, dash=[18, 12], offset=-CLOCK[0] * 30)
    x, py = P(67.2, y - 0.75)
    draw_text(ctx, "Abseitslinie", x, py, "semi", 23, YELLOW, a, align="right")


def draw_cone(ctx, t):
    a = fade(t, 0.75, 0.95, 2.3, 2.7)
    if a > 0:
        a0, a1, a2 = math.radians(110), math.radians(-40), math.radians(-132)
        if t < 1.5:
            ang = lerp(a0, a1, ease_io(prog(t, 0.8, 1.45)))
        else:
            ang = lerp(a1, a2, ease_io(prog(t, 1.6, 2.2)))
        x, y = P(*ST.pos(t))
        rc = 19 * S
        half = math.radians(21)
        ctx.new_path()
        ctx.move_to(x, y)
        ctx.arc(x, y, rc, ang - half, ang + half)
        ctx.close_path()
        g = cairo.RadialGradient(x, y, R, x, y, rc)
        g.add_color_stop_rgba(0, *CYAN, 0.45 * a)
        g.add_color_stop_rgba(1, *CYAN, 0.0)
        ctx.set_source(g)
        ctx.fill()
    # shoulder-check ripples
    for t0 in (0.85, 1.62):
        u = prog(t, t0, t0 + 0.6)
        if 0 < u < 1:
            x, y = P(*ST.pos(t))
            ctx.new_path()
            ctx.arc(x, y, R + 6 + 46 * ease_out(u), 0, 2 * math.pi)
            ctx.set_source_rgba(*CYAN, 0.7 * (1 - u))
            ctx.set_line_width(3)
            ctx.stroke()


def draw_paths(ctx, t):
    # planned run (revealed), then consumed while running
    a = fade(t, 3.95, 4.1, 6.25, 6.5)
    if a > 0:
        if t < RUN_T[0]:
            u0, u1 = 0.0, ease_io(prog(t, 3.95, 4.45))
        else:
            u0, u1 = sprint(prog(t, *RUN_T)), 1.0
        if u1 - u0 > 0.02:
            pts = bez_pts(RUN, u0, u1)
            stroke_poly(ctx, pts, CYAN, 0.95 * a, 4.5, dash=[14, 11], offset=-CLOCK[0] * 36)
            if u1 > 0.97:
                arrow_head(ctx, RUN[3], bez(*RUN, 0.95), CYAN, 0.95 * a)
        la = fade(t, 4.05, 4.35, 5.6, 5.9)
        x, y = P(24.8, 21.4)
        draw_text(ctx, "Laufweg", x, y, "semi", 25, CYAN, la)

    # through ball: target marker + dotted trail
    am = fade(t, 4.5, 4.7, 6.35, 6.5)
    if am > 0:
        x, y = P(*PASS[3])
        pulse = 0.5 + 0.5 * math.sin(CLOCK[0] * 2 * math.pi * 2.0)
        ctx.new_path()
        ctx.arc(x, y, 13 + 6 * pulse, 0, 2 * math.pi)
        ctx.set_source_rgba(*CYAN, 0.9 * am)
        ctx.set_line_width(3)
        ctx.stroke()
        ctx.arc(x, y, 3.5, 0, 2 * math.pi)
        ctx.fill()
    if t >= PASS_T[0]:
        ta = 1 - prog(t, 6.6, 7.0)
        if ta > 0:
            u = ease_out(prog(t, *PASS_T), 2.6)
            stroke_poly(ctx, bez_pts(PASS, 0, u), WHITE, 0.85 * ta, 4.5, dash=[0.1, 11])
        la = fade(t, 4.85, 5.1, 6.2, 6.5)
        x, y = P(21.0, 29.4)
        draw_text(ctx, "Steilpass", x, y, "semi", 25, WHITE, 0.95 * la, align="right")


def draw_trail(ctx, track, t, rgb, alpha=0.3, n=12, dt=0.035):
    pts = [track.pos(t - k * dt) for k in range(n + 1)]
    span = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])
    if span < 0.4:
        return
    for k in range(n):
        a = alpha * (1 - k / n)
        stroke_poly(ctx, [pts[k], pts[k + 1]], rgb, a, 2 * R * (0.55 - 0.35 * k / n))


def draw_player(ctx, pos, color, num, t, glow=0.0, num_rgb=WHITE):
    x, y = P(*pos)
    ctx.save()
    ctx.translate(x + 2, y + 7)
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, R * 1.05, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.fill()
    if glow > 0:
        pulse = 0.5 + 0.5 * math.sin(CLOCK[0] * 2 * math.pi * 1.1)
        rg_r = R * (2.3 + 0.4 * pulse)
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
    size = 21 if len(num) == 1 else 18
    draw_text(ctx, num, x, y + size * 0.36, "xbold", size, num_rgb, 1.0, align="center")


def draw_tag(ctx, t):
    a = fade(t, 0.45, 0.75, 2.2, 2.5)
    if a <= 0:
        return
    x, y = P(*ST.pos(t))
    set_font(ctx, "bold", 19)
    label = "STÜRMER"
    w = text_width(ctx, label, 2.5) + 26
    rise = (1 - ease_out_cubic(prog(t, 0.45, 0.8))) * 10
    top = y + R + 14 - rise
    rr(ctx, x - w / 2, top, w, 32, 16)
    ctx.set_source_rgba(*CYAN, 0.95 * a)
    ctx.fill()
    draw_text(ctx, label, x, top + 23, "bold", 19, INK, a, align="center", spacing=2.5)


def draw_players(ctx, t):
    for tr, _ in DEFENDERS:
        draw_trail(ctx, tr, t, RED)
    for tr, _ in ATTACKERS:
        draw_trail(ctx, tr, t, BLUE)
    draw_trail(ctx, ST, t, CYAN, alpha=0.35)
    draw_trail(ctx, GK, t, AMBER)
    for tr, num in DEFENDERS:
        draw_player(ctx, tr.pos(t), RED, num, t)
    draw_player(ctx, GK.pos(t), AMBER, "1", t, num_rgb=INK)
    for tr, num in ATTACKERS:
        draw_player(ctx, tr.pos(t), BLUE, num, t)
    draw_player(ctx, ST.pos(t), BLUE, "11", t, glow=1.0)
    draw_tag(ctx, t)


def draw_ball(ctx, t):
    if SHOT_T[0] <= t <= SHOT_T[1] + 0.15:
        pts = [ball_pos(max(SHOT_T[0], t - k * 0.02)) for k in range(8)]
        for k in range(7):
            stroke_poly(ctx, [pts[k], pts[k + 1]], WHITE, 0.55 * (1 - k / 7), 14 * (1 - k / 8))
    x, y = P(*ball_pos(t))
    ctx.save()
    ctx.translate(x + 1.5, y + 4.5)
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, 9, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.45)
    ctx.fill()
    g = cairo.RadialGradient(x - 3, y - 3, 1, x, y, 9.5)
    g.add_color_stop_rgba(0, 1, 1, 1, 1)
    g.add_color_stop_rgba(1, 0.80, 0.85, 0.92, 1)
    ctx.arc(x, y, 9, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.05, 0.08, 0.12, 0.6)
    ctx.set_line_width(1.5)
    ctx.stroke()


def draw_goal_fx(ctx, t):
    if t >= SHOT_T[1]:
        u = prog(t, SHOT_T[1], SHOT_T[1] + 0.7)
        if u < 1:
            gx0, gy0 = P(30.34, -2.0)
            gx1, gy1 = P(37.66, 0)
            ctx.rectangle(gx0, gy0, gx1 - gx0, gy1 - gy0)
            ctx.set_source_rgba(1, 1, 1, 0.55 * (1 - u))
            ctx.fill()
            bx, by = P(*SHOT[3])
            ctx.new_path()
            ctx.arc(bx, by, 12 + 110 * ease_out(u), 0, 2 * math.pi)
            ctx.set_source_rgba(*CYAN, 0.85 * (1 - u))
            ctx.set_line_width(4)
            ctx.stroke()
    if 7.32 <= t <= 8.35:
        s = max(0.02, ease_out_back(prog(t, 7.32, 7.62)))
        a = fade(t, 7.32, 7.42, 7.95, 8.3)
        x, y = P(34, 30)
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
        draw_text(ctx, "TOR!", 0, 58, "black", 170, WHITE, a, align="center", glow=(CYAN, 34, 0.55))
        ctx.restore()


def draw_header(ctx, t):
    left = PX0
    draw_text(ctx, "STÜRMER · LAUFWEG-ERKENNER", left, 262, "bold", 25, CYAN, 1.0, spacing=3)
    draw_text(ctx, "DER RAUMDEUTER", left, 334, "black", 74, WHITE, 1.0)
    # progress bar
    gap = 10
    seg = (68 * S - 3 * gap) / 4
    for i, (t0, t1, _, _) in enumerate(STEPS):
        x = left + i * (seg + gap)
        rr(ctx, x, 360, seg, 7, 3.5)
        ctx.set_source_rgba(1, 1, 1, 0.16)
        ctx.fill()
        f = 1.0 if t >= END_T else prog(t, t0, t1)
        if f > 0:
            rr(ctx, x, 360, max(7, seg * f), 7, 3.5)
            ctx.set_source_rgba(*CYAN, 0.95)
            ctx.fill()
    # step label
    for i, (t0, t1, title, sub) in enumerate(STEPS):
        a_in = prog(t, t0, t0 + 0.3)
        a_out = 1 - prog(t, t1 - 0.15, t1 + 0.02)
        a = a_in * a_out
        if a <= 0:
            continue
        dy = (1 - ease_out_cubic(prog(t, t0, t0 + 0.35))) * 16
        w = draw_text(ctx, f"0{i + 1}", left, 446 + dy, "xbold", 52, CYAN, a)
        draw_text(ctx, title, left + w + 20, 446 + dy, "xbold", 52, WHITE, a)
        draw_text(ctx, sub, left, 492 + dy, "med", 31, MUTED, a, max_w=68 * S)


def draw_endcard(ctx, t):
    a = fade(t, END_T, END_T + 0.45)
    if a <= 0:
        return
    pitch_rect(ctx)
    ctx.set_source_rgba(*BG, 0.86 * a)
    ctx.fill()
    rise = (1 - ease_out_cubic(prog(t, END_T + 0.05, END_T + 0.6))) * 30
    draw_text(ctx, "DEN RAUM SEHEN,", W / 2, 968 + rise, "black", 78, WHITE,
              fade(t, END_T + 0.05, END_T + 0.45), align="center", max_w=930)
    draw_text(ctx, "BEVOR ER ENTSTEHT.", W / 2, 1056 + rise, "black", 78, CYAN,
              fade(t, END_T + 0.25, END_T + 0.65), align="center", max_w=930)
    draw_text(ctx, "Raum lesen · Laufweg timen · abschliessen", W / 2, 1130 + rise, "med", 31,
              MUTED, fade(t, END_T + 0.5, END_T + 0.9), align="center")


def draw_watermark(ctx):
    draw_text(ctx, "@11isagiii", W / 2, 1508, "semi", 26, WHITE, 0.55, align="center", spacing=1)


def render(t_out):
    CLOCK[0] = t_out
    t = scene_time(t_out)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(fo)

    draw_background(ctx)
    draw_pitch(ctx)
    draw_zone(ctx, t)
    draw_offside(ctx, t)
    draw_cone(ctx, t)
    draw_paths(ctx, t)
    draw_players(ctx, t)
    draw_ball(ctx, t)
    draw_goal_fx(ctx, t)
    draw_pitch_fade(ctx)
    draw_header(ctx, t)
    draw_endcard(ctx, t)
    draw_watermark(ctx)
    g = max(1 - prog(t_out, 0.0, 0.35), prog(t_out, DUR_OUT - 0.4, DUR_OUT))
    if g > 0:
        ctx.rectangle(0, 0, W, H)
        ctx.set_source_rgba(*BG, g)
        ctx.fill()
    return surf


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "frames"
    os.makedirs(out, exist_ok=True)
    stamps = [float(a) for a in sys.argv[2:]]
    if stamps:
        for ts in stamps:
            render(ts).write_to_png(os.path.join(out, f"t_{ts:05.2f}.png"))
        return
    n = int(round(DUR_OUT * FPS))
    for i in range(n):
        render(i / FPS).write_to_png(os.path.join(out, f"{i:04d}.png"))


if __name__ == "__main__":
    main()
