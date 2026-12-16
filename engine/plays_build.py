"""Tiki-taka: patient build-up from our goalkeeper to the ZOM between the lines.

The board scrolls with the ball (play.cam_y). Our team attacks towards y = 0.
After the line-breaking pass the video switches to the 11's POV (see pov_plays.pov_tikitaka).
"""
import math

from plays_zom import offside, zone
from tactics import (CLOCK, CYAN, RED, WHITE, YELLOW, P, Play, Track, arrow_head, draw_text, ease_io,
                     ease_out, ease_out_cubic, fade, lerp, lerp2, prog, pulse, ripple, sprint, stroke_poly)

BLUE_L = (0.58, 0.74, 1.0)

# curved pass of the 11 (POV part) - shared with the POV spec
CURVE = ((37.75, 29.81), (41.6, 23.4), (39.6, 16.0), (33.4, 13.4))
CURVE_T = (7.45, 8.45)
RUN9 = ((27.5, 26.5), (29.4, 21.0), (31.4, 16.6), (33.0, 14.1))
RUN9_T = (7.35, 8.5)


def norm2(v):
    n = math.hypot(*v) or 1.0
    return (v[0] / n, v[1] / n)


def tikitaka():
    # ------------------------------------------------------------------ our team (blue)
    GK1 = Track((34.0, 100.5))
    CB4 = Track((21.0, 93.0)).move(0.3, 1.0, (20.0, 91.5)).move(2.2, 3.6, (22.0, 85.0))
    CB5 = Track((47.0, 93.0)).move(1.4, 2.1, (48.0, 90.0)).move(3.6, 4.8, (46.0, 83.0))
    DM6 = (Track((34.0, 82.0)).move(0.7, 1.5, (30.0, 85.0))
           .move(2.7, 4.4, (36.0, 70.5))
           .move(5.5, 6.6, (37.0, 64.0)))
    DM8 = Track((44.0, 70.0)).move(3.2, 3.8, (46.0, 66.0)).move(4.9, 6.4, (49.5, 58.0))
    RB2 = Track((60.5, 72.0)).move(2.4, 2.95, (60.0, 70.0)).move(4.4, 6.0, (61.0, 56.0))
    LB3 = Track((7.5, 72.0)).move(3.0, 5.5, (8.5, 58.0))
    ZOM = (Track((31.0, 40.0)).move(4.6, 5.9, (35.0, 37.5))
           .move(6.6, 7.3, (37.9, 31.4))
           .move(7.55, 8.6, (37.2, 27.8), ease=ease_out))
    RW7 = Track((60.0, 32.0)).move(5.2, 6.45, (44.5, 34.0)).move(7.3, 8.6, (47.5, 24.5))
    LW17 = Track((8.0, 32.0)).move(5.5, 7.6, (15.0, 23.0))
    ST9 = Track(RUN9[0]).move(*RUN9_T, RUN9[3], ctrl=(RUN9[1], RUN9[2]), ease=sprint)

    # ------------------------------------------------------------------ opponents (red), 4-4-2 mid-block
    R9 = Track((28.0, 74.0)).move(0.9, 1.9, (23.0, 85.5)).move(2.2, 3.0, (26.0, 83.5))
    R10 = Track((40.0, 74.0)).move(1.65, 2.4, (34.5, 80.5)).move(2.55, 3.4, (42.5, 85.0))
    R7 = Track((13.0, 50.0)).move(3.4, 5.0, (15.0, 54.0))
    R6 = Track((27.0, 48.0)).move(4.6, 5.4, (31.5, 53.0)).move(6.2, 7.6, (32.5, 40.5))
    R8 = Track((41.0, 48.0)).move(3.9, 4.7, (44.5, 57.0)).move(6.2, 7.6, (41.5, 43.5))
    R11 = Track((55.0, 50.0)).move(3.2, 4.0, (58.5, 62.5)).move(4.6, 6.2, (55.0, 51.0))
    R3 = Track((19.0, 26.0)).move(7.4, 8.5, (21.0, 22.0))
    R4 = (Track((31.0, 25.0)).move(6.6, 7.4, (35.6, 22.8))
          .move(7.62, 7.98, (37.3, 22.2), ease=ease_out))
    R5 = Track((44.5, 25.5)).move(6.6, 7.4, (45.5, 25.0)).move(7.6, 8.5, (43.5, 20.0))
    R2 = Track((55.0, 26.5)).move(7.3, 8.5, (53.0, 22.0))
    GK = Track((34.0, 3.0)).move(7.6, 8.4, (33.4, 6.0))

    # ------------------------------------------------------------------ the ball: (holder, receive, pass out)
    seq = [(GK1, 0.0, 0.6), (CB4, 1.15, 1.55), (DM6, 2.0, 2.1), (CB5, 2.6, 2.95), (RB2, 3.55, 3.85),
           (DM8, 4.3, 4.55), (DM6, 5.0, 5.3), (ZOM, 6.1, 6.55), (RW7, 6.8, 6.95), (ZOM, 7.25, CURVE_T[0])]
    GOALWARD = (35.0, 0.0)

    def feet(tr, t, toward, lead=1.6):
        x, y = tr.pos(t)
        d = norm2((toward[0] - x, toward[1] - y))
        return (x + d[0] * lead, y + d[1] * lead)

    def target_of(i):
        """Where holder i is facing: the next receiver (at its receive time) or the goal."""
        if i + 1 < len(seq):
            nxt, rt, _ = seq[i + 1]
            return nxt.pos(rt)
        return GOALWARD

    def ball(t):
        if t >= CURVE_T[0]:
            u = ease_out(prog(t, *CURVE_T), 1.25)
            if t <= CURVE_T[1]:
                v = 1 - u
                return (v ** 3 * CURVE[0][0] + 3 * v * v * u * CURVE[1][0] + 3 * v * u * u * CURVE[2][0] + u ** 3 * CURVE[3][0],
                        v ** 3 * CURVE[0][1] + 3 * v * v * u * CURVE[1][1] + 3 * v * u * u * CURVE[2][1] + u ** 3 * CURVE[3][1])
            return CURVE[3]
        for i, (tr, rt, ot) in enumerate(seq):
            if t < rt:                                   # travelling from the previous holder
                ptr, prt, pot = seq[i - 1]
                a = feet(ptr, pot, tr.pos(rt))
                b = feet(tr, rt, target_of(i))
                return lerp2(a, b, ease_out(prog(t, pot, rt), 1.35))
            if ot is None or t < ot:
                return feet(tr, t, target_of(i))
        tr, rt, ot = seq[-1]
        return feet(tr, t, GOALWARD)

    def tri(ctx, pts, a, rgb=CYAN):
        """Passing triangle between three team-mates."""
        if a <= 0:
            return
        q = [P(*p) for p in pts]
        ctx.new_path()
        ctx.move_to(*q[0])
        for p in q[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_source_rgba(*rgb, 0.12 * a)
        ctx.fill_preserve()
        ctx.set_source_rgba(*rgb, 0.75 * a)
        ctx.set_line_width(2.5)
        ctx.set_dash([10, 8], -CLOCK[0] * 30)
        ctx.stroke()
        ctx.set_dash([])

    def press(ctx, tr, t0, t1, a):
        """Red pressing arrow in front of a pressing opponent."""
        if a <= 0:
            return
        p0, p1 = tr.pos(t0), tr.pos(t1)
        d = norm2((p1[0] - p0[0], p1[1] - p0[1]))
        x, y = tr.pos(min(max(CLOCK_T[0], t0), t1))
        s, e = (x + d[0] * 1.8, y + d[1] * 1.8), (x + d[0] * 4.2, y + d[1] * 4.2)
        stroke_poly(ctx, [s, e], RED, 0.9 * a, 3.5)
        arrow_head(ctx, (e[0] + d[0] * 0.4, e[1] + d[1] * 0.4), s, RED, 0.9 * a, size=14)

    CLOCK_T = [0.0]

    def under(ctx, t):
        CLOCK_T[0] = t
        # step 1: short from the back - triangles around the ball
        tri(ctx, [GK1.pos(t), CB4.pos(t), DM6.pos(t)], fade(t, 0.45, 0.75, 1.5, 1.75))
        tri(ctx, [CB4.pos(t), DM6.pos(t), CB5.pos(t)], fade(t, 1.6, 1.85, 2.5, 2.75))
        press(ctx, R9, 0.9, 1.9, fade(t, 0.95, 1.15, 1.9, 2.1))
        press(ctx, R10, 1.65, 2.4, fade(t, 1.7, 1.9, 2.35, 2.55))
        # step 2: triangles on the right
        tri(ctx, [CB5.pos(t), RB2.pos(t), DM8.pos(t)], fade(t, 2.75, 3.0, 3.75, 4.0))
        tri(ctx, [RB2.pos(t), DM8.pos(t), DM6.pos(t)], fade(t, 3.85, 4.1, 4.9, 5.1))
        press(ctx, R11, 3.2, 4.0, fade(t, 3.25, 3.45, 4.0, 4.2))
        press(ctx, R8, 3.9, 4.7, fade(t, 3.95, 4.15, 4.7, 4.9))
        # step 3: between the lines
        a = fade(t, 4.95, 5.2, 6.1, 6.3)
        if a > 0:
            mids = [R7.pos(t), R6.pos(t), R8.pos(t), R11.pos(t)]
            stroke_poly(ctx, [(m[0], m[1]) for m in mids], RED, 0.7 * a, 3.0, dash=[12, 10])
            zone(ctx, [(28.5, 46.0), (42.5, 46.0), (42.5, 31.5), (28.5, 31.5)], a,
                 label="ZWISCHEN DEN LINIEN", label_alpha=fade(t, 5.05, 5.3, 5.9, 6.1))
            p0 = feet(DM6, 5.3, ZOM.pos(6.1))
            p1 = feet(ZOM, 6.1, GOALWARD)
            reveal = ease_io(prog(t, 5.05, 5.3))
            if reveal > 0.02:
                end = lerp2(p0, p1, reveal)
                stroke_poly(ctx, [p0, end], CYAN, 0.95 * a, 4.5, dash=[14, 10], offset=-CLOCK[0] * 36)
                if reveal > 0.95:
                    arrow_head(ctx, end, lerp2(p0, p1, 0.9), CYAN, 0.95 * a)
        ripple(ctx, ZOM.pos(t), t, 6.1)

    def over(ctx, t):
        a = fade(t, 2.85, 3.1, 4.0, 4.2)
        if a > 0:
            c = [(CB5.pos(t)[i] + RB2.pos(t)[i] + DM8.pos(t)[i]) / 3 for i in (0, 1)]
            x, y = P(*c)
            draw_text(ctx, "Dreieck", x, y + 8, "semi", 25, CYAN, a, align="center")
        a = fade(t, 1.0, 1.25, 2.3, 2.5)
        if a > 0:
            x, y = P(36.5, 78.0)
            draw_text(ctx, "Pressing", x, y, "semi", 25, (1.0, 0.62, 0.64), a, align="left")

    def cam_y(t):
        ks = [(0.0, 47.0), (2.6, 46.0), (3.7, 37.0), (4.9, 32.0), (5.35, 30.0), (6.1, 12.0)]
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t < t1:
                return lerp(v0, v1, ease_io(prog(t, t0, t1)))
        return ks[-1][1]

    play = Play(
        name="zom7_tikitaka", kicker="ZOM-SKILLS · SPEZIAL", title="TIKI-TAKA",
        intro_kicker="ZOM-SKILLS · SPEZIAL · POV", intro_title=["TIKI-TAKA"], intro_jp="最後のピース",
        steps=[(0.4, 2.55, "Aufbau von hinten", "Der Goalie spielt kurz – die 6 lässt sich fallen"),
               (2.55, 4.95, "Dreiecke bilden", "Immer zwei Anspielstationen – das Pressing läuft ins Leere"),
               (4.95, 6.3, "Linie brechen", "Die 6 findet die 11 zwischen den Linien"),
               (6.25, 7.1, "Doppelpass", "Sicht der 11: kurz zur 7 und direkt zurück"),
               (7.05, 9.6, "Der Kurvenpass", "Um den Verteidiger herum – direkt in den Lauf der 9")],
        end_t=99.0,
        end_lines=("", "", ""),
        dur=8.47,
        holds=[(2.02, 0.9, 0.15), (4.32, 0.9, 0.15), (5.25, 1.0, 0.15), (6.15, 1.0, 0.0), (6.5, 0.7, 0.08),
               (7.35, 3.0, 0.0), (8.45, 3.6, 0.0)],
        star=ZOM, keeper=GK,
        defenders=[(R9, "9"), (R10, "10"), (R7, "7"), (R6, "6"), (R8, "8"), (R11, "11"), (R3, "3"), (R4, "4"),
                   (R5, "5"), (R2, "2")],
        attackers=[(GK1, "1"), (CB4, "4"), (CB5, "5"), (DM6, "6"), (DM8, "8"), (RB2, "2"), (LB3, "3"),
                   (RW7, "7"), (LW17, "17"), (ST9, "9")],
        ball=ball, fast_ball=[(0.6, 1.15), (1.55, 2.0), (2.1, 2.6), (2.95, 3.55), (3.85, 4.3), (4.55, 5.0),
                              (5.3, 6.1), (6.55, 6.8), (6.95, 7.25), CURVE_T],
        goal_t=99.0, goal_pos=(34, -1), tor_pos=(34, 30),
        tags=[(ZOM, "ZOM", 4.95, 6.0, True)], under=under, over=over, cam_y=cam_y)
    play.tracks = dict(GK1=GK1, CB4=CB4, CB5=CB5, DM6=DM6, DM8=DM8, RB2=RB2, LB3=LB3, ZOM=ZOM, RW7=RW7,
                       LW17=LW17, ST9=ST9, R4=R4, R5=R5, R3=R3, R2=R2, R6=R6, R8=R8, GK=GK)
    return play


BUILD_PLAYS = {"zom7_tikitaka": tikitaka}
