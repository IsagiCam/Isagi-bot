"""Anime puzzle insert: jigsaw pieces rain down and assemble the picture of the decisive pass.

Everything here is drawn in screen space (1080 x 1920). The figure is our own stick-figure 11.
"""
import math
import random

import cairo

import pov as V
import tactics as T
from tactics import CYAN, H, W, WHITE, clamp, draw_text, ease_in, ease_io, ease_out, ease_out_back, fade, lerp, prog

INKC = V.INKC


# ------------------------------------------------------------------ jigsaw geometry
def tab_edge(ctx, a, b, s):
    """Edge from a to b with a classic jigsaw knob (s=+1 out, -1 in, 0 straight).
    Pieces are traced clockwise, so (dy, -dx) points outwards."""
    if s == 0:
        ctx.line_to(*b)
        return
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    nx, ny = dy, -dx

    def q(t, k):
        return (ax + dx * t + nx * k * s, ay + dy * t + ny * k * s)

    ctx.line_to(*q(0.36, 0.0))
    ctx.curve_to(*q(0.40, 0.0), *q(0.43, 0.06), *q(0.38, 0.13))
    ctx.curve_to(*q(0.31, 0.27), *q(0.69, 0.27), *q(0.62, 0.13))
    ctx.curve_to(*q(0.57, 0.06), *q(0.60, 0.0), *q(0.64, 0.0))
    ctx.line_to(*b)


class Puzzle:
    def __init__(self, rect, cols, rows, seed=7):
        self.x0, self.y0, self.w, self.h = rect
        self.cols, self.rows = cols, rows
        self.cw, self.ch = self.w / cols, self.h / rows
        rng = random.Random(seed)
        self.v = [[rng.choice((-1, 1)) for _ in range(cols - 1)] for _ in range(rows)]
        self.hz = [[rng.choice((-1, 1)) for _ in range(cols)] for _ in range(rows - 1)]

    def cells(self):
        return [(r, c) for r in range(self.rows) for c in range(self.cols)]

    def center(self, r, c):
        return (self.x0 + (c + 0.5) * self.cw, self.y0 + (r + 0.5) * self.ch)

    def cell_at(self, x, y):
        c = int(clamp((x - self.x0) / self.cw, 0, self.cols - 1e-6))
        r = int(clamp((y - self.y0) / self.ch, 0, self.rows - 1e-6))
        return r, c

    def path(self, ctx, r, c):
        x, y = self.x0 + c * self.cw, self.y0 + r * self.ch
        tl, tr, br, bl = (x, y), (x + self.cw, y), (x + self.cw, y + self.ch), (x, y + self.ch)
        top = 0 if r == 0 else -self.hz[r - 1][c]
        right = 0 if c == self.cols - 1 else self.v[r][c]
        bottom = 0 if r == self.rows - 1 else self.hz[r][c]
        left = 0 if c == 0 else -self.v[r][c - 1]
        ctx.new_path()
        ctx.move_to(*tl)
        tab_edge(ctx, tl, tr, top)
        tab_edge(ctx, tr, br, right)
        tab_edge(ctx, br, bl, bottom)
        tab_edge(ctx, bl, tl, left)
        ctx.close_path()


def draw_piece(ctx, puz, picture, r, c, off=(0.0, 0.0), rot=0.0, scale=1.0, alpha=1.0, edge=0.8, glow=0.0,
               shadow=0.0):
    cx, cy = puz.center(r, c)
    ctx.save()
    ctx.translate(cx + off[0], cy + off[1])
    ctx.rotate(rot)
    ctx.scale(scale, scale)
    ctx.translate(-cx, -cy)
    if shadow > 0:
        ctx.save()
        ctx.translate(10, 16)
        puz.path(ctx, r, c)
        ctx.set_source_rgba(0, 0, 0, 0.45 * shadow * alpha)
        ctx.fill()
        ctx.restore()
    puz.path(ctx, r, c)
    path = ctx.copy_path()
    ctx.save()
    ctx.clip()
    ctx.set_source_surface(picture, 0, 0)
    ctx.paint_with_alpha(alpha)
    if glow > 0:
        ctx.set_source_rgba(*CYAN, 0.35 * glow * alpha)
        ctx.paint()
    ctx.restore()
    if edge > 0:
        ctx.new_path()
        ctx.append_path(path)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(7 + 6 * glow)
        ctx.set_source_rgba(*CYAN, (0.25 + 0.5 * glow) * edge * alpha)
        ctx.stroke_preserve()
        ctx.set_line_width(2.5)
        ctx.set_source_rgba(1, 1, 1, (0.55 + 0.45 * glow) * edge * alpha)
        ctx.stroke()
    ctx.restore()


def slot(ctx, puz, r, c, a, dashed=True):
    """Empty place of a piece."""
    if a <= 0:
        return
    puz.path(ctx, r, c)
    ctx.set_source_rgba(0.02, 0.05, 0.12, 0.65 * a)
    ctx.fill_preserve()
    if dashed:
        ctx.set_dash([12, 9], -T.CLOCK[0] * 40)
    ctx.set_line_width(3)
    ctx.set_source_rgba(*CYAN, 0.75 * a)
    ctx.stroke()
    ctx.set_dash([])


# ------------------------------------------------------------------ backgrounds and the 11
def backdrop(ctx, focus, k=1.0):
    ctx.set_source_rgb(0.012, 0.02, 0.05)
    ctx.paint()
    g = cairo.RadialGradient(focus[0], focus[1], 30, focus[0], focus[1], 1300)
    g.add_color_stop_rgba(0, 0.08, 0.2, 0.45, 0.9)
    g.add_color_stop_rgba(0.5, 0.04, 0.09, 0.22, 0.6)
    g.add_color_stop_rgba(1, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(g)
    ctx.paint()
    ctx.set_source(V.halftone((0.4, 0.65, 1.0, 0.14), 14, 2.2))
    ctx.paint()
    V.speed_lines(ctx, focus, 0.55 * k, seed=77, rgb=(0.6, 0.85, 1.0), n=120)


def draw_bust(ctx, cx, cy, s, eyes=1.0, rim=1.0):
    """Our own 11 (same stick-figure style as on the pitch), seen from the front, chest up."""
    ink = max(6.0, s * 0.06)
    # shoulders / shirt
    ctx.new_path()
    ctx.move_to(cx - 2.9 * s, H + 60)
    ctx.curve_to(cx - 2.7 * s, cy + 2.2 * s, cx - 2.2 * s, cy + 1.45 * s, cx - 0.55 * s, cy + 1.3 * s)
    ctx.line_to(cx + 0.55 * s, cy + 1.3 * s)
    ctx.curve_to(cx + 2.2 * s, cy + 1.45 * s, cx + 2.7 * s, cy + 2.2 * s, cx + 2.9 * s, H + 60)
    ctx.close_path()
    shirt = ctx.copy_path()
    ctx.set_line_width(2 * ink)
    ctx.set_source_rgb(*INKC)
    ctx.stroke_preserve()
    g = cairo.LinearGradient(cx - 2.5 * s, 0, cx + 2.5 * s, 0)
    g.add_color_stop_rgb(0, 0.10, 0.25, 0.62)
    g.add_color_stop_rgb(0.65, 0.18, 0.42, 1.0)
    g.add_color_stop_rgb(1, 0.30, 0.62, 1.0)
    ctx.set_source(g)
    ctx.fill()
    # collar
    ctx.new_path()
    ctx.move_to(cx - 0.62 * s, cy + 1.3 * s)
    ctx.line_to(cx, cy + 1.95 * s)
    ctx.line_to(cx + 0.62 * s, cy + 1.3 * s)
    ctx.set_line_width(ink * 1.6)
    ctx.set_source_rgb(*CYAN)
    ctx.stroke()
    # number on the chest
    T.set_font(ctx, "black", 1.25 * s)
    w = ctx.text_extents("11").x_advance
    ctx.new_path()
    ctx.move_to(cx - w / 2 - 0.6 * s, cy + 3.45 * s)
    ctx.text_path("11")
    ctx.set_line_width(ink * 1.3)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(*INKC)
    ctx.stroke_preserve()
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    # neck
    ctx.rectangle(cx - 0.36 * s, cy + 0.75 * s, 0.72 * s, 0.62 * s)
    ctx.set_source_rgb(*V.SKIN)
    ctx.fill_preserve()
    ctx.set_line_width(ink)
    ctx.set_source_rgb(*INKC)
    ctx.stroke()
    # head with the same spiky hair as all figures
    V.draw_head(ctx, cx, cy, s, ink, False)
    # eyes: the zone look
    if eyes > 0:
        for side in (-1, 1):
            ex, ey = cx + side * 0.42 * s, cy + 0.18 * s
            gr = cairo.RadialGradient(ex, ey, 2, ex, ey, 0.9 * s)
            gr.add_color_stop_rgba(0, *CYAN, 0.75 * eyes)
            gr.add_color_stop_rgba(1, *CYAN, 0.0)
            ctx.set_source(gr)
            ctx.new_path()
            ctx.arc(ex, ey, 0.9 * s, 0, 2 * math.pi)
            ctx.fill()
            ctx.new_path()
            ctx.move_to(ex - side * 0.24 * s, ey - 0.05 * s)
            ctx.line_to(ex + side * 0.26 * s, ey - 0.16 * s)
            ctx.line_to(ex + side * 0.2 * s, ey + 0.07 * s)
            ctx.line_to(ex - side * 0.2 * s, ey + 0.1 * s)
            ctx.close_path()
            ctx.set_source_rgb(*INKC)
            ctx.set_line_width(ink * 0.7)
            ctx.stroke_preserve()
            ctx.set_source_rgb(1, 1, 1)
            ctx.fill()
            ctx.new_path()
            ctx.arc(ex + side * 0.02 * s, ey - 0.02 * s, 0.075 * s, 0, 2 * math.pi)
            ctx.set_source_rgba(*CYAN, 0.6 + 0.4 * eyes)
            ctx.fill()
    if rim > 0:                                       # cyan rim light
        ctx.save()
        ctx.new_path()
        ctx.append_path(shirt)
        ctx.clip()
        ctx.new_path()
        ctx.arc(cx + 0.2 * s, H + 300, 2.95 * s + 380, math.radians(-75), math.radians(-35))
        ctx.set_line_width(0.22 * s)
        ctx.set_source_rgba(*CYAN, 0.55 * rim)
        ctx.stroke()
        ctx.restore()
        ctx.new_path()
        ctx.arc(cx, cy, s + ink * 0.5, math.radians(-60), math.radians(20))
        ctx.set_line_width(ink * 0.9)
        ctx.set_source_rgba(*CYAN, 0.7 * rim)
        ctx.stroke()


# ------------------------------------------------------------------ the two sequences
class PuzzleShow:
    """Holds the picture (the pass as the 11 sees it) and renders the insert and the finale."""

    def __init__(self, picture, rect, missing_xy, cols=5, rows=4, seed=7):
        self.pic = picture
        self.puz = Puzzle(rect, cols, rows, seed)
        self.missing = self.puz.cell_at(*missing_xy)
        rng = random.Random(seed + 3)
        others = [rc for rc in self.puz.cells() if rc != self.missing]
        rng.shuffle(others)
        n = len(others)
        self.fall = {}
        for i, rc in enumerate(others):                 # landing order and a little chaos per piece
            land = lerp(0.2, 0.78, i / (n - 1))
            self.fall[rc] = (land, rng.uniform(-0.75, 0.75), rng.uniform(-140, 140))

    # insert before the decisive pass
    def insert(self, before, p, t_out):
        T.CLOCK[0] = t_out
        surf, ctx = T.new_surface()
        bust_c = (W / 2, 1585)
        backdrop(ctx, (bust_c[0], bust_c[1] + 20), 0.6 + 0.4 * ease_io(prog(p, 0.0, 0.8)))
        dur = 3.0
        k_slots = fade(p, 0.05, 0.15)
        for rc in self.puz.cells():
            slot(ctx, self.puz, *rc, k_slots * (1.0 if rc == self.missing else 0.55), dashed=rc == self.missing)
        for rc, (land, rot0, dx0) in self.fall.items():
            t0 = land - 0.42 / dur                          # each piece falls for 0.42 s
            u = prog(p, t0, land)
            if u <= 0:
                continue
            fall = ease_in(u) if u < 1 else 1.0
            bounce = math.sin(math.pi * prog(p, land, land + 0.12 / dur)) * 14 if p > land else 0.0
            off = (dx0 * (1 - fall), -1500 * (1 - fall) + bounce)
            glow = 1 - prog(p, land, land + 0.25 / dur)
            draw_piece(ctx, self.puz, self.pic, *rc, off=off, rot=rot0 * (1 - fall), scale=1 + 0.18 * (1 - fall),
                       edge=1.0, glow=glow if p > land else 0.3, shadow=1 - fall)
        eyes = 0.4 + 0.6 * ease_io(prog(p, 0.2, 0.85)) + 0.8 * math.sin(math.pi * prog(p, 0.82, 0.95))
        draw_bust(ctx, bust_c[0], bust_c[1], 150, eyes=min(1.6, eyes))
        V.sfx_text(ctx, "ゴゴゴ", 70, 1420, 96, fade(p, 0.15, 0.25, 0.75, 0.85) * 0.85, rot=-0.08, fill=(0.75, 0.85, 1.0))
        V.sfx_text(ctx, "見えた", 735, 1460, 104, fade(p, 0.82, 0.86, 0.96, 1.0), rot=-0.06, fill=CYAN)
        a = fade(p, 0.0, 0.0, 0.0, 0.1)                     # in: the frozen POV dissolves
        if a > 0 and before is not None:
            ctx.set_source_surface(before, 0, 0)
            ctx.paint_with_alpha(a)
            ctx.set_source_rgba(1, 1, 1, 0.8 * math.sin(math.pi * prog(p, 0.0, 0.1)))
            ctx.paint()
        a = math.sin(math.pi * prog(p, 0.92, 1.0))          # out: white flash back to the pitch
        if a > 0:
            ctx.set_source_rgba(1, 1, 1, a)
            ctx.paint()
        return surf

    # finale: the last piece drops in, DEADLY CREATION
    def finale(self, before, p, t_out):
        T.CLOCK[0] = t_out
        surf, ctx = T.new_surface()
        c = self.puz.center(*self.missing)
        backdrop(ctx, c, 0.5 + 0.5 * prog(p, 0.2, 0.3))
        dur = 3.6
        lock = 0.24
        done = prog(p, lock, lock + 0.12)                   # outlines fade once the picture is whole
        for rc in self.puz.cells():
            if rc != self.missing:
                draw_piece(ctx, self.puz, self.pic, *rc, edge=1 - done)
        if p < lock:
            slot(ctx, self.puz, *self.missing, 1.0)
            u = prog(p, 0.06, lock)
            if u > 0:
                fall = ease_in(u)
                draw_piece(ctx, self.puz, self.pic, *self.missing, off=(0, -1300 * (1 - fall)),
                           rot=0.9 * (1 - fall), scale=1 + 0.25 * (1 - fall), glow=0.8, shadow=1 - fall)
        else:
            draw_piece(ctx, self.puz, self.pic, *self.missing, glow=1 - done, edge=1 - done)
        x0, y0, w, h = self.puz.x0, self.puz.y0, self.puz.w, self.puz.h
        frame_a = done
        if frame_a > 0:                                     # the finished picture gets a clean frame
            ctx.rectangle(x0, y0, w, h)
            ctx.set_line_width(6)
            ctx.set_source_rgba(*CYAN, 0.85 * frame_a)
            ctx.stroke()
        if p >= lock:                                       # click!
            u = prog(p, lock, lock + 0.35 / dur * 3)
            if u < 1:
                ctx.new_path()
                ctx.arc(c[0], c[1], 60 + 900 * ease_out(u), 0, 2 * math.pi)
                ctx.set_line_width(18 * (1 - u))
                ctx.set_source_rgba(*CYAN, 0.9 * (1 - u))
                ctx.stroke()
            V.sfx_text(ctx, "カチッ", c[0] + 60, c[1] - 120, 120 * (0.8 + 0.2 * ease_out_back(prog(p, lock, lock + 0.05))),
                       fade(p, lock, lock + 0.02, lock + 0.16, lock + 0.22), rot=-0.1, fill=WHITE)
            a = 1 - prog(p, lock, lock + 0.07)
            if a > 0:
                ctx.set_source_rgba(1, 1, 1, 0.7 * a)
                ctx.paint()
        V.speed_lines(ctx, (W / 2, 1520), 0.9 * fade(p, 0.33, 0.36, 0.42, 0.55), seed=88, n=140)
        for word, y, t0, col in (("DEADLY", 1505, 0.34, WHITE), ("CREATION", 1680, 0.40, CYAN)):
            a = fade(p, t0, t0 + 0.02)
            if a <= 0:
                continue
            s = 1.0 + 0.8 * (1 - ease_out(prog(p, t0, t0 + 0.06), 3))
            ctx.save()
            ctx.translate(W / 2, y)
            ctx.scale(s, s)
            ctx.transform(cairo.Matrix(1, 0, -0.16, 1, 0, 0))
            draw_text(ctx, word, 0, 0, "black", 168, col, a, align="center", glow=(CYAN, 40, 0.55), max_w=980)
            ctx.restore()
        a = 1 - prog(p, 0.0, 0.06)                          # in: from the frozen POV
        if a > 0 and before is not None:
            ctx.set_source_surface(before, 0, 0)
            ctx.paint_with_alpha(a)
            ctx.set_source_rgba(1, 1, 1, 0.9 * math.sin(math.pi * prog(p, 0.0, 0.06)))
            ctx.paint()
        return surf
