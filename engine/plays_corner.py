"""Die kurze Ecke: short corner, one-two, flat ball across the box - the 11 arrives from behind.

Corner from our left (x = 0). The 17 plays it short along the goal line to the 7, who lays it straight back.
Every defender watches the ball; the 11 starts from behind the crowd at the penalty spot, runs across
behind the defenders and finishes first time into the far corner.
After the one-two the video switches to the 11's POV (see pov_plays.pov_ecke).
"""
import math

from plays_zom import arrow_line, target
from tactics import (CLOCK, CYAN, RED, WHITE, P, Play, Track, arrow_head, dashed_circle, draw_text, ease_io,
                     ease_out, fade, lerp2, prog, ripple, run_path, sprint, stroke_poly, dotted_trail)

BLUE_L = (0.58, 0.74, 1.0)
RED_L = (1.0, 0.62, 0.64)

CORNER_BALL = (0.75, 0.65)
SHORT_T = (0.6, 1.38)                     # 17 -> 7 along the goal line
SHORT_TO = (15.9, 2.3)
BACK_T = (1.42, 1.85)                     # 7 -> 17, first time
BACK_TO = (8.15, 3.55)
SET_TO = (8.65, 3.85)                     # the 17 sets it with one touch
CROSS_T = (2.15, 3.15)                    # flat ball across the box
STRIKE = (27.7, 10.5)
SHOT_T = (3.15, 3.6)
GOAL_PT = (36.9, -0.45)                   # inside the far post
NET_PT = (37.0, -1.55)
RUN11 = ((39.4, 15.0), (35.8, 14.6), (31.0, 13.0), (27.15, 12.0))
RUN11_T = (1.75, 3.15)


def shot_u(t):
    return ease_out(prog(t, *SHOT_T), 1.5)


def goal_time():
    """Scene time at which the shot crosses the goal line."""
    t = SHOT_T[0]
    while t < SHOT_T[1]:
        y = lerp2(STRIKE, GOAL_PT, shot_u(t))[1]
        if y <= 0:
            return t
        t += 0.002
    return SHOT_T[1]


GOAL_T = goal_time()
FIN_T = round(GOAL_T + 0.3, 3)            # puzzle finale freeze


def kurze_ecke():
    # ------------------------------------------------------------------ our team (blue)
    K17 = (Track((-0.05, -0.3)).move(0.66, 1.84, (7.6, 3.6), ease=ease_io)
           .move(1.86, 2.12, (8.1, 3.9)).move(2.3, 3.6, (11.0, 5.6)))
    S7 = (Track((21.6, 3.4)).move(0.42, 1.3, (16.8, 2.7), ease=ease_out)
          .move(1.6, 2.7, (19.6, 6.4)))
    N9 = Track((32.6, 11.8)).move(0.75, 1.95, (34.4, 8.4), ctrl=((33.0, 10.8), (33.9, 9.2)))
    C4 = Track((37.0, 11.4)).move(0.8, 2.0, (38.3, 8.0), ctrl=((37.4, 10.4), (38.0, 9.0)))
    C5 = Track((37.2, 2.0))
    ZOM = (Track((38.6, 14.2)).move(0.5, 1.6, RUN11[0])                    # drifts away, unnoticed
           .move(*RUN11_T, RUN11[3], ctrl=(RUN11[1], RUN11[2]), ease=sprint)
           .move(3.2, 3.9, (28.4, 10.9), ease=ease_out))
    D6 = Track((29.6, 23.6)).move(1.0, 2.6, (28.6, 21.0))
    D8 = Track((41.5, 27.0)).move(1.2, 2.8, (39.0, 24.5))
    LB3 = Track((13.0, 34.0)).move(1.5, 3.0, (15.5, 30.0))

    # ------------------------------------------------------------------ opponents (red)
    GK = (Track((33.5, 1.25)).move(0.8, 1.7, (32.2, 1.3)).move(2.2, 3.0, (32.4, 1.45))   # drawn to the near post
          .move(SHOT_T[0] + 0.06, SHOT_T[0] + 0.34, (33.0, 1.15), ease=ease_out))
    NP = Track((30.2, 0.5))
    Z1 = Track((25.4, 4.6)).move(0.9, 2.0, (24.8, 4.5))
    Z2 = Track((29.6, 4.4)).move(1.0, 2.0, (29.3, 4.2))
    Z3 = Track((34.2, 4.4)).move(1.0, 2.1, (35.5, 4.4))
    Z4 = Track((38.6, 4.4)).move(1.1, 2.1, (39.6, 3.9))
    M9 = Track((31.8, 9.0)).move(0.85, 2.05, (33.9, 6.3))
    M4 = Track((36.2, 8.6)).move(0.9, 2.1, (37.9, 5.8))
    R7 = Track((23.8, 2.0)).move(0.5, 1.4, (19.4, 2.3), ease=ease_out).move(1.5, 2.6, (20.6, 3.8))
    RP = Track((14.4, 10.2)).move(1.3, 2.35, (10.4, 6.5)).move(2.4, 3.2, (12.0, 6.9))
    RD = Track((33.6, 18.4)).move(1.2, 2.4, (31.4, 17.6))

    # ------------------------------------------------------------------ the ball
    def ball(t):
        if t < SHORT_T[0]:
            return CORNER_BALL
        if t < SHORT_T[1]:
            return lerp2(CORNER_BALL, SHORT_TO, ease_out(prog(t, *SHORT_T), 1.4))
        if t < BACK_T[0]:
            return SHORT_TO
        if t < BACK_T[1]:
            return lerp2(SHORT_TO, BACK_TO, ease_out(prog(t, *BACK_T), 1.5))
        if t < CROSS_T[0]:
            return lerp2(BACK_TO, SET_TO, ease_io(prog(t, BACK_T[1] + 0.05, CROSS_T[0] - 0.04)))
        if t < CROSS_T[1]:
            return lerp2(SET_TO, STRIKE, ease_out(prog(t, *CROSS_T), 1.3))
        if t < SHOT_T[0]:
            return STRIKE
        if t < SHOT_T[1]:
            return lerp2(STRIKE, GOAL_PT, shot_u(t))
        return lerp2(GOAL_PT, NET_PT, ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))

    REDS = [GK, NP, Z1, Z2, Z3, Z4, M9, M4, R7, RP, RD]

    def eyes(ctx, t, a):
        """Thin red sight lines: every defender is watching the ball."""
        if a <= 0:
            return
        b = ball(t)
        for tr in (Z1, Z2, Z3, Z4, M9, M4, RD):
            p = tr.pos(t)
            d = math.hypot(b[0] - p[0], b[1] - p[1]) or 1.0
            q = (p[0] + (b[0] - p[0]) * 1.6 / d, p[1] + (b[1] - p[1]) * 1.6 / d)
            e = (p[0] + (b[0] - p[0]) * 5.2 / d, p[1] + (b[1] - p[1]) * 5.2 / d)
            stroke_poly(ctx, [q, e], RED_L, 0.75 * a, 2.5, dash=[6, 7], offset=-CLOCK[0] * 24)
            arrow_head(ctx, e, lerp2(q, e, 0.85), RED_L, 0.75 * a, size=12)

    def under(ctx, t):
        # the red zonal line at the six-yard box
        a = fade(t, 0.15, 0.45, 1.25, 1.5)
        if a > 0:
            stroke_poly(ctx, [tr.pos(t) for tr in (Z1, Z2, Z3, Z4)], RED, 0.6 * a, 3.0, dash=[12, 10])
        # the crowd at the penalty spot, the 11 hides behind it
        dashed_circle(ctx, (35.9, 12.7), 3.7, fade(t, 0.2, 0.5, 1.05, 1.3), "PULK", (40.2, 9.4), "left")
        # short corner and the runs it triggers
        run_path(ctx, [(21.6, 3.4), (16.8, 2.7)], t, (0.3, 0.42), (0.42, 1.3), ease_out,
                 fade(t, 0.3, 0.38, 1.2, 1.35), rgb=BLUE_L)
        run_path(ctx, [(32.6, 11.8), (33.0, 10.8), (33.9, 9.2), (34.4, 8.4)], t, (0.62, 0.75), (0.75, 1.95),
                 ease_io, fade(t, 0.62, 0.7, 1.85, 2.0), rgb=BLUE_L)
        run_path(ctx, [(37.0, 11.4), (37.4, 10.4), (38.0, 9.0), (38.3, 8.0)], t, (0.66, 0.8), (0.8, 2.0),
                 ease_io, fade(t, 0.66, 0.74, 1.9, 2.05), rgb=BLUE_L)
        run_path(ctx, [(-0.05, -0.3), (7.6, 3.6)], t, (0.6, 0.68), (0.66, 1.84), ease_io,
                 fade(t, 0.6, 0.66, 1.7, 1.85), rgb=BLUE_L)
        if t >= SHORT_T[0]:
            dotted_trail(ctx, (CORNER_BALL, SHORT_TO), ease_out(prog(t, *SHORT_T), 1.4), 1 - prog(t, 1.5, 1.9))
        ripple(ctx, CORNER_BALL, t, SHORT_T[0])
        # the one-two
        a = fade(t, 1.3, 1.42, 1.75, 1.95)
        if a > 0:
            stroke_poly(ctx, [SHORT_TO, BACK_TO], CYAN, 0.9 * a, 4.0, dash=[12, 9], offset=-CLOCK[0] * 30)
            arrow_head(ctx, BACK_TO, lerp2(SHORT_TO, BACK_TO, 0.85), CYAN, 0.9 * a, size=16)
        ripple(ctx, SHORT_TO, t, BACK_T[0])
        eyes(ctx, t, fade(t, 1.28, 1.4, 2.05, 2.25))
        a = fade(t, 1.28, 1.4, 2.1, 2.3)                       # one of them steps out to the 17
        if a > 0:
            arrow_line(ctx, (13.6, 9.3), (11.2, 7.3), RED, a)
        # the 11 starts from behind
        run_path(ctx, RUN11, t, (1.55, 1.75), RUN11_T, sprint, fade(t, 1.55, 1.65, 3.0, 3.15))
        target(ctx, STRIKE, fade(t, 1.65, 1.8, 3.05, 3.2))
        if t >= CROSS_T[0]:
            dotted_trail(ctx, (SET_TO, STRIKE), ease_out(prog(t, *CROSS_T), 1.3), 1 - prog(t, 3.2, 3.5))

    def over(ctx, t):
        a = fade(t, 0.35, 0.6, 1.05, 1.3)
        if a > 0:
            x, y = P(36.0, 16.1)
            draw_text(ctx, "versteckt", x, y, "semi", 25, CYAN, a, align="right")
        a = fade(t, 0.62, 0.8, 1.3, 1.5)
        if a > 0:
            x, y = P(8.6, -1.55)
            draw_text(ctx, "kurz!", x, y, "semi", 25, WHITE, 0.95 * a, align="center")
        a = fade(t, 1.28, 1.4, 2.05, 2.25)
        if a > 0:
            x, y = P(20.5, 14.6)
            draw_text(ctx, "alle schauen zum Ball", x, y, "semi", 25, RED_L, a, align="center")
        a = fade(t, 1.6, 1.78, 2.6, 2.9)
        if a > 0:
            x, y = P(40.2, 17.8)
            draw_text(ctx, "von hinten", x, y, "semi", 25, CYAN, a, align="center")

    play = Play(
        name="zom8_kurze_ecke", kicker="ZOM-SKILLS · SPEZIAL", title="DIE KURZE ECKE",
        intro_kicker="ZOM-SKILLS · SPEZIAL · POV", intro_title=["DIE KURZE", "ECKE"], intro_jp="死角から",
        view=(21.0, 22.4, 600.0, 41.0),
        steps=[(0.0, 0.62, "Aufstellung", "Drei im Pulk am Elfmeterpunkt – die 11 versteckt sich dahinter"),
               (0.58, 1.15, "Kurze Ecke", "Die 17 spielt flach an der Grundlinie auf die 7"),
               (1.1, 1.85, "Doppelpass", "Die 7 legt direkt zurück – alle schauen zum Ball"),
               (1.7, 2.85, "Von hinten", "Sicht der 11: Start im Rücken der Abwehr"),
               (2.75, 4.6, "Direktabnahme", "Erster Kontakt – flach ins lange Eck")],
        end_t=99.0,
        end_lines=("", "", ""),
        dur=FIN_T + 0.02,
        holds=[(0.3, 1.5, 0.15), (1.42, 1.0, 0.12), (2.0, 1.0, 0.0), (2.45, 0.8, 0.08), (3.1, 3.0, 0.0),
               (FIN_T, 3.6, 0.0)],
        star=ZOM, keeper=GK,
        defenders=[(NP, "3"), (Z1, "2"), (Z2, "5"), (Z3, "4"), (Z4, "6"), (M9, "8"), (M4, "10"), (R7, "11"),
                   (RP, "7"), (RD, "9")],
        attackers=[(K17, "17"), (S7, "7"), (N9, "9"), (C4, "4"), (C5, "5"), (D6, "6"), (D8, "8"), (LB3, "3")],
        ball=ball, fast_ball=[SHORT_T, BACK_T, CROSS_T, SHOT_T],
        goal_t=99.0, goal_pos=GOAL_PT, tor_pos=(34, 30),
        tags=[(ZOM, "ZOM", 0.0, 1.6, True)], under=under, over=over)
    play.tracks = dict(K17=K17, S7=S7, N9=N9, C4=C4, C5=C5, ZOM=ZOM, D6=D6, D8=D8, LB3=LB3, GK=GK, NP=NP,
                       Z1=Z1, Z2=Z2, Z3=Z3, Z4=Z4, M9=M9, M4=M4, R7=R7, RP=RP, RD=RD)
    play.reds = REDS
    return play


CORNER_PLAYS = {"zom8_kurze_ecke": kurze_ecke}
