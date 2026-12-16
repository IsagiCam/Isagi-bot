"""Der Dritte Mann: the 6 plays into the dropping 9, the 9 lays it first time into the run of the 11.

The 9 drops between the lines and his centre-back follows him, so a hole opens behind the back four.
The 11 starts his run the moment the 6 plays the ball (not when the 9 has it), stays onside behind the line,
gets the lay-off in stride, takes one touch and finishes low into the far corner.
After the 9 has the ball the video switches to the 11's POV (see pov_plays.pov_dritter).
"""
import math

from tactics import (CLOCK, CYAN, RED, WHITE, YELLOW, P, Play, Track, arrow_head, dashed_circle, draw_text,
                     ease_in, ease_io, ease_out, fade, lerp2, prog, ripple, run_path, sprint, stroke_poly,
                     dotted_trail)
from plays_zom import arrow_line, target

BLUE_L = (0.58, 0.74, 1.0)
RED_L = (1.0, 0.62, 0.64)


def roll(r):
    """Rolling ball: constant deceleration, ends at r times its starting speed."""
    return lambda u: (2 * u + (r - 1) * u * u) / (1 + r)


PASS1_T = (1.2, 1.92)                     # 6 -> 9, flat through the midfield line
B9 = (35.4, 28.6)                         # the 9's receiving foot
PASS2_T = (2.0, 3.0)                      # 9 -> into the run of the 11, first time
RECV_B = (38.1, 13.0)                     # where the 11 meets it
TOUCH_T = (3.0, 3.4)                      # one touch towards goal
SHOT_FROM = (36.95, 10.15)
SHOT_T = (3.4, 3.82)
GOAL_PT = (30.95, -0.45)                  # inside the far post
NET_PT = (30.75, -1.6)
RUN11 = ((44.3, 28.0), (42.9, 23.4), (40.3, 17.4), (38.45, 13.75))
RUN11_T = (1.2, 3.0)
HOLE = (38.2, 15.4)                       # the space the centre-back leaves


def shot_u(t):
    return ease_out(prog(t, *SHOT_T), 1.5)


def goal_time():
    """Scene time at which the shot crosses the goal line."""
    t = SHOT_T[0]
    while t < SHOT_T[1]:
        if lerp2(SHOT_FROM, GOAL_PT, shot_u(t))[1] <= 0:
            return t
        t += 0.002
    return SHOT_T[1]


GOAL_T = goal_time()
FIN_T = round(GOAL_T + 0.3, 3)            # puzzle finale freeze


def feet(tr, t, toward, lead=0.7):
    p = tr.pos(t)
    d = (toward[0] - p[0], toward[1] - p[1])
    n = math.hypot(*d) or 1.0
    return (p[0] + d[0] * lead / n, p[1] + d[1] * lead / n)


def dritter_mann():
    # ------------------------------------------------------------------ our team (blue)
    D6 = Track((31.0, 39.8)).move(0.1, 0.85, (31.5, 38.3)).move(1.45, 2.8, (32.4, 35.6))
    ST9 = (Track((37.4, 19.8)).move(0.2, 1.15, (35.6, 28.0), ctrl=((37.1, 22.8), (36.0, 25.8)))
           .move(2.15, 3.5, (34.2, 23.4)))
    ZOM = (Track((44.0, 27.6)).move(0.2, 1.0, RUN11[0])                     # in the blind side of their 8
           .move(*RUN11_T, RUN11[3], ctrl=(RUN11[1], RUN11[2]), ease=sprint)
           .move(TOUCH_T[0], 3.38, (37.42, 11.35), ease=roll(0.4))
           .move(3.42, 3.95, (36.9, 10.2), ease=ease_out))
    D8 = Track((44.4, 37.8)).move(1.0, 2.6, (41.6, 34.4))
    RW7 = Track((57.4, 21.4)).move(1.3, 3.0, (55.2, 15.8))
    LW17 = Track((11.8, 21.8)).move(1.3, 3.0, (15.8, 14.6))
    RB2 = Track((57.8, 39.4)).move(1.0, 3.0, (56.4, 33.8))
    LB3 = Track((12.6, 39.8)).move(1.0, 3.0, (13.4, 34.6))

    # ------------------------------------------------------------------ opponents (red)
    GK = (Track((34.0, 1.4)).move(1.9, 2.6, (34.9, 2.4))
          .move(2.6, 3.38, (36.3, 4.1))                                      # rushes out, closes the near post
          .move(SHOT_T[0] + 0.08, SHOT_T[0] + 0.34, (36.0, 4.0), ease=ease_out))
    R5 = (Track((34.6, 19.0)).move(0.32, 1.25, (34.4, 26.1), ctrl=((34.8, 21.6), (34.5, 24.2)))   # follows the 9
          .move(2.18, 3.45, (35.8, 15.6), ease=ease_in))
    R4 = Track((27.4, 20.2)).move(0.8, 1.8, (28.6, 21.2)).move(2.25, 3.4, (32.2, 15.6))
    R2 = Track((16.6, 20.4)).move(1.0, 2.4, (19.4, 19.9))
    R3 = Track((46.6, 20.5)).move(0.9, 1.9, (45.4, 20.2)).move(2.15, 3.4, (41.6, 14.6))
    R7 = Track((15.2, 31.8)).move(0.8, 2.0, (17.6, 32.2))
    R6 = Track((27.2, 32.4)).move(0.5, 1.4, (29.6, 34.6))
    R8 = Track((40.2, 32.6)).move(0.6, 1.45, (38.2, 34.0))
    R11 = Track((52.6, 32.0)).move(0.8, 2.0, (50.4, 32.6))

    # ------------------------------------------------------------------ the ball
    def ball(t):
        if t < PASS1_T[0]:
            return feet(D6, t, B9)
        if t < PASS1_T[1]:
            return lerp2(feet(D6, PASS1_T[0], B9), B9, roll(0.55)(prog(t, *PASS1_T)))
        if t < PASS2_T[0]:
            return B9
        if t < PASS2_T[1]:
            return lerp2(B9, RECV_B, roll(0.4)(prog(t, *PASS2_T)))
        if t < TOUCH_T[1]:
            return lerp2(RECV_B, SHOT_FROM, roll(0.25)(prog(t, *TOUCH_T)))
        if t < SHOT_T[1]:
            return lerp2(SHOT_FROM, GOAL_PT, shot_u(t))
        return lerp2(GOAL_PT, NET_PT, ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))

    LINE = [R2, R4, R5, R3]

    def under(ctx, t):
        # their back four, until the centre-back leaves it
        a = fade(t, 0.1, 0.35, 0.75, 1.05)
        if a > 0:
            stroke_poly(ctx, [tr.pos(t) for tr in LINE], RED, 0.6 * a, 3.0, dash=[12, 10])
        # the 9 drops, his centre-back goes with him
        run_path(ctx, [(37.4, 19.8), (37.1, 22.8), (36.0, 25.8), (35.6, 28.0)], t, (0.12, 0.22), (0.2, 1.15),
                 ease_io, fade(t, 0.12, 0.2, 1.1, 1.3), rgb=BLUE_L)
        a = fade(t, 0.4, 0.55, 1.15, 1.4)
        if a > 0:
            arrow_line(ctx, (33.6, 20.6), (33.2, 25.0), RED, a)
        # the hole behind him
        dashed_circle(ctx, HOLE, 4.0, fade(t, 0.85, 1.05, 2.05, 2.3), "LOCH", (43.0, 11.6), "left")
        # the offside line: the 11 starts behind it
        a = fade(t, 1.2, 1.35, 1.85, 1.95)
        if a > 0:
            y = min(tr.pos(t)[1] for tr in (R2, R4, R3))
            stroke_poly(ctx, [(12.0, y), (59.5, y)], YELLOW, 0.8 * a, 3, dash=[18, 12], offset=-CLOCK[0] * 30)
            x, py = P(53.8, y - 0.9)
            draw_text(ctx, "Abseitslinie", x, py, "semi", 22, YELLOW, a, align="right")
        # the pass into the 9
        if t >= PASS1_T[0]:
            dotted_trail(ctx, (feet(D6, PASS1_T[0], B9), B9), roll(0.55)(prog(t, *PASS1_T)), 1 - prog(t, 2.0, 2.3))
        ripple(ctx, feet(D6, PASS1_T[0], B9), t, PASS1_T[0])
        # the third man goes
        run_path(ctx, RUN11, t, (1.08, 1.2), RUN11_T, sprint, fade(t, 1.08, 1.16, 2.9, 3.05))
        target(ctx, RECV_B, fade(t, 1.25, 1.4, 2.95, 3.1))
        a = fade(t, 1.28, 1.42, 1.98, 2.15)                    # where the 9 will put it: first time
        if a > 0:
            stroke_poly(ctx, [B9, RECV_B], CYAN, 0.75 * a, 3.5, dash=[12, 9], offset=-CLOCK[0] * 30)
            arrow_head(ctx, RECV_B, lerp2(B9, RECV_B, 0.85), CYAN, 0.75 * a, size=15)
        ripple(ctx, B9, t, PASS1_T[1])

    def over(ctx, t):
        a = fade(t, 0.3, 0.5, 1.05, 1.3)
        if a > 0:
            x, y = P(37.8, 24.8)
            draw_text(ctx, "9 lässt sich fallen", x, y, "semi", 24, BLUE_L, a, align="left")
        a = fade(t, 0.5, 0.7, 1.2, 1.45)
        if a > 0:
            x, y = P(32.4, 23.4)
            draw_text(ctx, "IV geht mit", x, y, "semi", 24, RED_L, a, align="right")
        a = fade(t, 1.2, 1.35, 1.9, 2.1)
        if a > 0:
            x, y = P(46.2, 28.9)
            draw_text(ctx, "jetzt starten!", x, y, "semi", 25, CYAN, a, align="left")
        a = fade(t, 1.35, 1.5, 1.95, 2.15)
        if a > 0:
            x, y = P(35.6, 21.0)
            draw_text(ctx, "direkt", x, y, "semi", 24, WHITE, 0.9 * a, align="right")

    play = Play(
        name="zom9_dritter_mann", kicker="ZOM-SKILLS · SPEZIAL", title="DER DRITTE MANN",
        intro_kicker="ZOM-SKILLS · SPEZIAL · POV", intro_title=["DER DRITTE", "MANN"], intro_jp="第三の男",
        view=(19.0, 35.0, 595.2, 45.6),
        steps=[(0.0, 0.48, "Aufbau", "Die 6 hat den Ball – die 9 lässt sich fallen"),
               (0.44, 1.15, "Der IV geht mit", "Der Verteidiger folgt der 9 – dahinter entsteht ein Loch"),
               (1.1, 1.92, "Pass in die 9", "Die 6 spielt flach in die 9 – genau jetzt startet die 11"),
               (1.88, 3.0, "Dritter Mann", "Sicht der 11: die 9 legt direkt in den Lauf"),
               (2.95, 4.8, "Abschluss", "Allein vor dem Goalie – flach ins lange Eck")],
        end_t=99.0,
        end_lines=("", "", ""),
        dur=FIN_T + 0.02,
        holds=[(0.25, 1.4, 0.15), (0.95, 1.0, 0.12), (1.25, 1.0, 0.12), (1.95, 1.0, 0.0), (2.42, 0.8, 0.08),
               (3.38, 3.0, 0.0), (FIN_T, 3.6, 0.0)],
        star=ZOM, keeper=GK,
        defenders=[(R5, "5"), (R4, "4"), (R2, "2"), (R3, "3"), (R7, "7"), (R6, "6"), (R8, "8"), (R11, "11"),
                   ],
        attackers=[(D6, "6"), (ST9, "9"), (D8, "8"), (RW7, "7"), (LW17, "17"), (RB2, "2"), (LB3, "3")],
        ball=ball, fast_ball=[PASS1_T, PASS2_T, SHOT_T],
        goal_t=99.0, goal_pos=GOAL_PT, tor_pos=(34, 30),
        tags=[(ZOM, "ZOM", 0.0, 1.15, True)], under=under, over=over)
    play.tracks = dict(D6=D6, ST9=ST9, ZOM=ZOM, D8=D8, RW7=RW7, LW17=LW17, RB2=RB2, LB3=LB3, GK=GK, R5=R5,
                       R4=R4, R2=R2, R3=R3, R7=R7, R6=R6, R8=R8, R11=R11)
    return play


THIRD_PLAYS = {"zom9_dritter_mann": dritter_mann}
