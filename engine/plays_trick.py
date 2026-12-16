"""ZOM-Skills Teil 6: Der Trick-Freistoss.

The 9 stands over the ball as if he were still placing it, the 11 stands right behind him.
The 11 kicks the ball through the 9's legs past the end of the wall, the 9 runs after it and
the wall jumps towards him - the 9 lays it back into the gap the wall has left and the 11 scores.
Legal: the 11 takes the free kick, the 9 touches it next, so the 11's shot is not a double touch.
"""
import math

from plays_zom import arrow_line, target
from tactics import (CLOCK, CYAN, RED, WHITE, P, Play, Track, bez, draw_text, ease_io, ease_out,
                     ease_out_cubic, fade, lerp2, prog, ripple, run_path, sprint, stroke_poly, dotted_trail)

BLUE_L = (0.58, 0.74, 1.0)


def trick_freistoss():
    B0 = (38.5, 22.5)                         # free-kick spot, 22.5 m out
    TAP_T = (3.8, 4.45)                       # 11 kicks through the 9's legs
    T1 = (44.1, 17.6)
    D1 = (44.6, 16.6)                         # 9 carries it a few metres
    PASS_T = (4.97, 5.42)                     # 9 lays it back into the gap
    P2 = (34.6, 16.0)
    SHOT_T = (5.45, 5.75)
    GOAL = (31.0, -0.6)
    RUN9 = ((38.6, 23.6), (39.6, 22.4), (41.9, 20.6), (43.2, 19.0))
    RUN9_T = (3.85, 4.55)
    RUN11 = ((38.3, 26.7), (36.2, 24.4), (35.3, 20.6), (35.0, 17.8))
    RUN11_T = (3.95, 5.4)
    WALL0 = [(34.45, 13.74), (36.49, 13.51), (38.51, 13.29), (40.55, 13.06)]
    WALL1 = [(37.0, 13.7), (39.0, 13.4), (41.0, 13.1), (43.0, 12.9)]

    ST = (Track(RUN11[0]).move(*RUN11_T, RUN11[3], ctrl=(RUN11[1], RUN11[2]), ease=sprint)
          .move(5.45, 6.0, (34.3, 16.4), ease=ease_out))
    NINE = (Track(RUN9[0]).move(*RUN9_T, RUN9[3], ctrl=(RUN9[1], RUN9[2]), ease=sprint)
            .move(4.55, 5.0, (44.2, 18.0))
            .move(5.05, 5.7, (45.2, 16.4), ease=ease_out))
    RW = Track((56.0, 14.5)).move(4.3, 5.9, (51.5, 9.8))
    LW = Track((15.5, 16.5)).move(4.3, 5.9, (21.0, 10.0))
    starts = [(31.0, 17.0), (35.5, 18.5), (41.5, 17.5), (45.0, 15.5)]
    WALL = [Track(s).move(0.5 + 0.05 * i, 1.6 + 0.05 * i, WALL0[i]).move(4.02 + 0.03 * i, 4.72 + 0.03 * i, WALL1[i])
            for i, s in enumerate(starts)]
    D3 = Track((21.5, 10.5)).move(4.4, 5.9, (24.5, 7.0))
    D2 = Track((49.5, 10.5)).move(4.6, 5.9, (47.0, 7.6))
    GK = (Track((34.0, 1.6)).move(0.8, 1.8, (33.2, 1.5))
          .move(4.3, 5.0, (36.2, 2.2))
          .move(5.3, 5.75, (33.6, 1.7), ease=ease_out_cubic))

    def ball(t):
        if t < TAP_T[0]:
            return B0
        if t < TAP_T[1]:
            return lerp2(B0, T1, ease_out(prog(t, *TAP_T), 1.6))
        if t < PASS_T[0]:
            return lerp2(T1, D1, ease_io(prog(t, TAP_T[1], PASS_T[0])))
        if t < PASS_T[1]:
            return lerp2(D1, P2, ease_out(prog(t, *PASS_T), 1.5))
        if t < SHOT_T[0]:
            return P2
        if t < SHOT_T[1]:
            return lerp2(P2, GOAL, ease_out(prog(t, *SHOT_T), 2.0))
        return lerp2(GOAL, (31.2, -1.4), ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))

    def under(ctx, t):
        a = fade(t, 1.2, 1.45, 2.2, 2.45)                    # 9,15 m to the wall
        if a > 0:
            stroke_poly(ctx, [(B0[0] - 0.12, B0[1] - 0.9), (37.62, 15.0)], WHITE, 0.6 * a, 2.5, dash=[8, 8])
            x, y = P(36.4, 18.6)
            draw_text(ctx, "9,15 m", x, y, "semi", 25, WHITE, 0.85 * a, align="right")
        a = fade(t, 3.5, 3.7, 4.3, 4.6)                       # through the 9's legs
        if a > 0:
            stroke_poly(ctx, [(38.3, 25.2), B0, T1], BLUE_L, 0.85 * a, 4.0, dash=[12, 9], offset=-CLOCK[0] * 30)
        run_path(ctx, RUN9, t, (3.55, 3.8), RUN9_T, sprint, fade(t, 3.55, 3.65, 4.45, 4.6), rgb=BLUE_L)
        run_path(ctx, RUN11, t, (3.85, 4.2), RUN11_T, sprint, fade(t, 3.85, 3.95, 5.25, 5.4))
        a = fade(t, 4.0, 4.15, 4.75, 4.95)                    # the wall jumps to the 9
        if a > 0:
            for (x0, y0), (x1, y1) in zip(WALL0, WALL1):
                arrow_line(ctx, (x0 - 0.3, y0 - 1.9), (x1 + 0.4, y1 - 2.0), RED, a, width=3.0)
        ripple(ctx, B0, t, TAP_T[0])
        target(ctx, P2, fade(t, 4.6, 4.8, 5.4, 5.55))
        if t >= PASS_T[0]:
            dotted_trail(ctx, (D1, lerp2(D1, P2, 1 / 3), lerp2(D1, P2, 2 / 3), P2),
                         ease_out(prog(t, *PASS_T), 1.5), 1 - prog(t, 5.6, 6.0), rgb=BLUE_L)

    def over(ctx, t):
        a = fade(t, 2.45, 2.75, 3.55, 3.75)                   # 9 places the ball, 11 waits behind him
        if a > 0:
            x, y = P(41.0, 24.3)
            draw_text(ctx, "setzt den Ball …", x, y, "semi", 25, BLUE_L, a, align="left")
            x, y = P(35.9, 27.4)
            draw_text(ctx, "direkt dahinter", x, y, "semi", 25, CYAN, a, align="right")
        a = fade(t, 2.6, 2.9, 3.75, 3.95)                     # the wall relaxes
        if a > 0:
            for i, (dx, size) in enumerate(((0.0, 26), (1.3, 34), (2.8, 44))):
                ph = (CLOCK[0] * 0.9 + i * 0.33) % 1.0
                x, y = P(40.6 + dx, 11.0 - ph * 2.2)
                draw_text(ctx, "Z" if i == 2 else "z", x, y, "black", size, WHITE,
                          a * (0.35 + 0.65 * math.sin(math.pi * ph)), align="center")
        a = fade(t, 3.6, 3.8, 4.35, 4.6)
        if a > 0:
            x, y = P(36.4, 23.2)
            draw_text(ctx, "durch die Beine", x, y, "semi", 25, CYAN, a, align="right")
        a = fade(t, 4.15, 4.35, 4.85, 5.05)
        if a > 0:
            x, y = P(40.0, 9.6)
            draw_text(ctx, "Mauer springt zur 9", x, y, "semi", 25, WHITE, 0.9 * a, align="center")
        a = fade(t, 4.4, 4.6, 5.3, 5.5)
        if a > 0:
            x, y = P(32.6, 19.6)
            draw_text(ctx, "in die Lücke", x, y, "semi", 25, CYAN, a, align="right")
        a = fade(t, 5.3, 5.45, 5.85, 6.05)
        if a > 0:
            x, y = P(28.8, 3.4)
            draw_text(ctx, "freies Eck", x, y, "semi", 25, CYAN, a, align="right")

    return Play(
        name="zom6_trick_freistoss", kicker="ZOM-SKILLS · TEIL 6", title="DER TRICK-FREISTOSS",
        view=(22.0, 36.0, 600.0, 39.2),
        intro_kicker="ZOM-SKILLS · TEIL 6", intro_title=["DER TRICK-", "FREISTOSS"],
        steps=[(0.4, 2.3, "Mauer steht", "Freistoss aus 22 m – alle warten auf den Schuss"),
               (2.3, 3.7, "Ball setzen", "Die 9 setzt den Ball, die 11 steht direkt dahinter"),
               (3.7, 4.95, "Durch die Beine", "Die 11 spielt durch die Beine – die Mauer springt zur 9"),
               (4.95, 6.9, "Zurück & Tor", "Die 9 legt zurück – die 11 trifft ins freie Eck")],
        end_t=6.9,
        end_lines=("EINER LOCKT.", "EINER TRIFFT.", "Ball setzen · durch die Beine · zurücklegen · Tor"),
        dur=9.3,
        holds=[(1.9, 1.0, 0.2), (3.2, 1.2, 0.2), (4.45, 0.9, 0.12), (5.3, 0.9, 0.12), (8.1, 1.2, 0.0)],
        star=ST, keeper=GK,
        defenders=[(WALL[0], "6"), (WALL[1], "8"), (WALL[2], "10"), (WALL[3], "5"), (D3, "3"), (D2, "2")],
        attackers=[(NINE, "9"), (RW, "7"), (LW, "17")],
        ball=ball, fast_ball=[TAP_T, PASS_T, SHOT_T], goal_t=SHOT_T[0] + 0.81 * (SHOT_T[1] - SHOT_T[0]),
        goal_pos=GOAL, tor_pos=(36.0, 30),
        tags=[(ST, "ZOM", 0.45, 1.75, True), (WALL[1], "MAUER", 1.0, 2.15, False)], under=under, over=over)


TRICK_PLAYS = {"zom6_trick_freistoss": trick_freistoss}
