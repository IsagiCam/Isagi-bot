"""The individual plays. Coordinates in metres: x 0..68 across, y from the goal line (0) downwards."""
import math

import cairo

from tactics import (CLOCK, CYAN, P, RED, S, WHITE, YELLOW, Play, Track, angle_to, bez, dashed_circle,
                     dotted_trail, draw_cone, draw_text, ease_io, ease_out, ease_out_back,
                     ease_out_cubic, fade, lerp, lerp2, prog, pulse, ripple, run_path, sprint,
                     stroke_poly, R)


# ====================================================================== 1  Der Raumdeuter
def raumdeuter():
    RUN = ((31.5, 30.5), (25.0, 32.0), (22.0, 20.0), (21.0, 14.2))
    RUN_T = (4.45, 6.45)
    PASS = ((22.4, 43.1), (23.4, 32.5), (22.4, 21.5), (21.2, 12.3))
    PASS_T = (4.75, 6.45)
    TOUCH_T = (6.45, 6.9)
    SHOT = ((24.0, 9.9), (29.5, 8.2), (34.5, 3.0), (36.6, -0.8))
    SHOT_T = (6.9, 7.3)

    ST = (Track((30.0, 26.3)).move(3.0, 3.9, RUN[0])
          .move(*RUN_T, RUN[3], ctrl=(RUN[1], RUN[2]), ease=sprint)
          .move(*TOUCH_T, (23.0, 11.6))
          .move(6.9, 7.5, (23.9, 10.5), ease=ease_out))
    CM = Track((22.5, 45.0)).move(4.95, 6.3, (23.6, 40.2))
    AM = Track((41.0, 38.0)).move(5.0, 7.0, (38.5, 19.0))
    LW = Track((7.0, 32.0)).move(3.0, 3.9, (5.5, 27.0)).move(5.0, 7.0, (9.5, 16.5))
    LB = Track((14.0, 24.5)).move(3.1, 3.9, (11.5, 24.8)).move(5.1, 6.8, (15.8, 17.0))
    LCB = (Track((27.0, 24.5)).move(3.15, 4.0, (29.6, 26.6))
           .move(5.15, 6.8, (25.0, 15.8), ctrl=((29.0, 24.5), (26.8, 19.5))))
    RCB = Track((39.0, 24.5)).move(3.2, 4.0, (37.5, 24.6)).move(5.0, 6.9, (31.0, 12.0))
    RB = Track((53.0, 24.5)).move(5.0, 6.9, (45.0, 17.5))
    DM = Track((29.0, 37.0)).move(2.6, 4.5, (25.6, 41.6)).move(5.0, 6.9, (27.0, 31.0))
    GK = (Track((34.0, 3.0)).move(5.8, 6.7, (29.4, 3.7))
          .move(7.0, 7.45, (32.9, 2.3), ease=ease_out_cubic))

    def ball(t):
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

    def under(ctx, t):
        a = fade(t, 2.05, 2.45, 6.15, 6.55)          # the space
        if a > 0:
            tz = min(t, 4.5)
            l1, l2 = LB.pos(tz), LCB.pos(tz)
            q = [(l1[0] + 1.8, l1[1] - 1.7), (l2[0] - 1.8, l2[1] - 1.7), (l2[0] - 3.4, 8.5),
                 (l1[0] + 3.8, 8.5)]
            ctx.new_path()
            ctx.move_to(*P(*q[0]))
            for p in q[1:]:
                ctx.line_to(*P(*p))
            ctx.close_path()
            path = ctx.copy_path()
            ctx.set_source_rgba(*CYAN, a * (0.15 + 0.08 * pulse()))
            ctx.fill()
            ctx.append_path(path)
            ctx.set_source_rgba(*CYAN, a * 0.85)
            ctx.set_line_width(3)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_dash([14, 10], -CLOCK[0] * 40)
            ctx.stroke()
            ctx.set_dash([])
            x, y = P(sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4 + 1.2)
            draw_text(ctx, "RAUM", x, y, "black", 29, CYAN, fade(t, 2.15, 2.5, 3.85, 4.1),
                      align="center", spacing=4)
        a = fade(t, 3.25, 3.6, 5.05, 5.4)            # offside line
        if a > 0:
            y = min(LB.pos(t)[1], LCB.pos(t)[1], RCB.pos(t)[1], RB.pos(t)[1])
            stroke_poly(ctx, [(0.3, y), (67.7, y)], YELLOW, 0.85 * a, 3, dash=[18, 12],
                        offset=-CLOCK[0] * 30)
            x, py = P(67.2, y - 0.75)
            draw_text(ctx, "Abseitslinie", x, py, "semi", 23, YELLOW, a, align="right")
        a = fade(t, 0.75, 0.95, 2.3, 2.7)            # shoulder check
        if a > 0:
            a0, a1, a2 = math.radians(110), math.radians(-40), math.radians(-132)
            ang = (lerp(a0, a1, ease_io(prog(t, 0.8, 1.45))) if t < 1.5
                   else lerp(a1, a2, ease_io(prog(t, 1.6, 2.2))))
            draw_cone(ctx, ST.pos(t), ang, math.radians(21), 19, CYAN, a)
        for t0 in (0.85, 1.62):
            ripple(ctx, ST.pos(t), t, t0)
        run_path(ctx, RUN, t, (3.95, 4.45), RUN_T, sprint, fade(t, 3.95, 4.1, 6.25, 6.5))
        x, y = P(24.8, 21.4)
        draw_text(ctx, "Laufweg", x, y, "semi", 25, CYAN, fade(t, 4.05, 4.35, 5.6, 5.9))
        am = fade(t, 4.5, 4.7, 6.35, 6.5)            # target of the through ball
        if am > 0:
            x, y = P(*PASS[3])
            ctx.new_path()
            ctx.arc(x, y, 13 + 6 * pulse(2.0), 0, 2 * math.pi)
            ctx.set_source_rgba(*CYAN, 0.9 * am)
            ctx.set_line_width(3)
            ctx.stroke()
            ctx.arc(x, y, 3.5, 0, 2 * math.pi)
            ctx.fill()
        if t >= PASS_T[0]:
            dotted_trail(ctx, PASS, ease_out(prog(t, *PASS_T), 2.6), 1 - prog(t, 6.6, 7.0))
            x, y = P(21.0, 29.4)
            draw_text(ctx, "Steilpass", x, y, "semi", 25, WHITE, 0.95 * fade(t, 4.85, 5.1, 6.2, 6.5),
                      align="right")

    return Play(
        name="raumdeuter", kicker="STÜRMER · LAUFWEG-ERKENNER", title="DER RAUMDEUTER",
        intro_kicker="STÜRMER-SKILLS · TEIL 1",
        steps=[(0.4, 3.0, "Raum erkennen", "Schulterblick – wo ist die Lücke?"),
               (3.0, 4.62, "Gegner locken", "Kurz entgegenkommen – der Verteidiger rückt mit"),
               (4.62, 6.45, "Steilpass", "Im richtigen Moment starten – kein Abseits"),
               (6.45, 8.3, "Abschluss", "Mitnehmen und ab ins lange Eck")],
        end_t=8.3,
        end_lines=("DEN RAUM SEHEN,", "BEVOR ER ENTSTEHT.", "Raum lesen · Laufweg timen · abschliessen"),
        dur=11.0,
        holds=[(2.75, 1.8, 0.0), (4.45, 1.6, 0.0), (6.25, 1.0, 0.2), (6.85, 0.5, 0.1), (9.6, 1.2, 0.0)],
        star=ST, keeper=GK,
        defenders=[(LB, "3"), (LCB, "4"), (RCB, "5"), (RB, "2"), (DM, "6")],
        attackers=[(CM, "8"), (AM, "10"), (LW, "7")],
        ball=ball, fast_ball=[SHOT_T], goal_t=SHOT_T[1], goal_pos=SHOT[3], tor_pos=(34, 30),
        tags=[(ST, "STÜRMER", 0.45, 2.2, True)], under=under)


# ====================================================================== 2  Der zweite Ball
def zweiter_ball():
    SHOT = ((37.1, 18.4), (36.9, 13.0), (36.4, 7.0), (35.9, 2.2))
    SHOT_T = (3.0, 3.3)
    PARRY = ((35.9, 2.2), (33.5, 3.6), (30.0, 6.0), (27.7, 7.0))
    PARRY_T = (3.3, 3.85)
    FIN = ((27.7, 7.0), (28.6, 4.4), (29.9, 1.6), (31.0, -0.9))
    FIN_T = (4.0, 4.28)
    RUN = ((28.0, 15.2), (26.0, 13.8), (25.8, 10.6), (26.9, 8.7))
    RUN_T = (2.8, 3.9)

    ST = Track(RUN[0]).move(*RUN_T, RUN[3], ctrl=(RUN[1], RUN[2])).move(4.0, 4.6, (27.4, 7.6), ease=ease_out)
    AM = Track((41.0, 25.5)).move(0.5, 2.6, (37.6, 20.2)).move(3.0, 3.6, (36.8, 18.9), ease=ease_out)
    LW = Track((9.0, 20.0)).move(1.2, 3.6, (14.0, 13.5))
    CM = Track((29.0, 33.0)).move(0.8, 3.4, (31.5, 26.0))
    LCB = Track((30.2, 12.6)).move(3.55, 4.3, (28.9, 10.6))
    RCB = Track((42.0, 15.0)).move(1.0, 2.6, (40.0, 17.4)).move(3.3, 4.4, (37.5, 11.5))
    LB = Track((18.0, 11.5)).move(3.4, 4.4, (22.5, 8.8))
    RB = Track((50.5, 14.5)).move(2.0, 3.6, (46.0, 12.0))
    DM = Track((35.0, 28.5)).move(0.8, 2.8, (37.0, 24.6))
    GK = (Track((34.3, 2.7)).move(3.02, 3.32, (36.0, 1.6), ease=ease_out_cubic)
          .move(4.05, 4.6, (35.0, 2.1)))

    def ball(t):
        if t < SHOT_T[0]:
            x, y = AM.pos(t)
            return (x - 0.5, y - 1.8)
        if t < SHOT_T[1]:
            return bez(*SHOT, ease_out(prog(t, *SHOT_T), 1.4))
        if t < PARRY_T[1]:
            return bez(*PARRY, ease_out(prog(t, *PARRY_T), 2.2))
        if t < FIN_T[0]:
            return PARRY[3]
        if t < FIN_T[1]:
            return bez(*FIN, ease_out(prog(t, *FIN_T), 2.0))
        return lerp2(FIN[3], (30.8, -1.3), ease_out(prog(t, FIN_T[1], FIN_T[1] + 0.35)))

    def under(ctx, t):
        a = fade(t, 1.1, 1.4, 3.35, 3.6)             # defender only watches the ball
        if a > 0:
            p4 = LCB.pos(t)
            draw_cone(ctx, p4, angle_to(p4, ball(t)), math.radians(15), 13, RED, a, strength=0.5)
        a = fade(t, 0.9, 1.2, 2.3, 2.6)              # striker reads the keeper
        if a > 0:
            p = ST.pos(t)
            draw_cone(ctx, p, angle_to(p, (34.3, 2.7)), math.radians(20), 13, CYAN, a)
        ripple(ctx, ST.pos(t), t, 1.0)
        dotted_trail(ctx, PARRY, ease_io(prog(t, 2.45, 2.75)), fade(t, 2.45, 2.6, 3.3, 3.45), CYAN)
        dashed_circle(ctx, PARRY[3], 2.5, fade(t, 2.4, 2.7, 3.95, 4.25), "ABPRALLER", (24.5, 7.9), "right")
        run_path(ctx, RUN, t, (2.5, 2.78), RUN_T, ease_io, fade(t, 2.5, 2.6, 3.8, 3.95))
        if t >= SHOT_T[0]:
            a = 1 - prog(t, 3.9, 4.2)
            dotted_trail(ctx, SHOT, ease_out(prog(t, *SHOT_T), 1.4), a)
            if t >= PARRY_T[0]:
                dotted_trail(ctx, PARRY, ease_out(prog(t, *PARRY_T), 2.2), a)

    return Play(
        name="zweiter_ball", kicker="STÜRMER · INSTINKT", title="DER ZWEITE BALL",
        intro_kicker="STÜRMER-SKILLS · TEIL 2",
        steps=[(0.4, 2.45, "Mitdenken", "Die 10 zieht ab – der Verteidiger schaut nur auf den Ball"),
               (2.45, 3.3, "Abpraller lesen", "Wohin pariert der Torwart? Jetzt schon starten"),
               (3.3, 4.0, "Erster am Ball", "Der Verteidiger reagiert – aber zu spät"),
               (4.0, 5.4, "Abstauben", "Ein Kontakt – ab ins leere Eck")],
        end_t=5.4,
        end_lines=("SEI DORT,", "WO DER BALL HINKOMMT.", "Mitdenken · Abpraller lesen · abstauben"),
        dur=8.1,
        holds=[(1.7, 0.9, 0.25), (2.75, 1.5, 0.1), (3.75, 1.0, 0.12), (6.7, 1.1, 0.0)],
        star=ST, keeper=GK,
        defenders=[(LB, "3"), (LCB, "4"), (RCB, "5"), (RB, "2"), (DM, "6")],
        attackers=[(CM, "8"), (AM, "10"), (LW, "7")],
        ball=ball, fast_ball=[SHOT_T, FIN_T], goal_t=FIN_T[1], goal_pos=FIN[3], tor_pos=(34, 26),
        tags=[(ST, "STÜRMER", 0.45, 2.1, True)], under=under)


# ====================================================================== 3  Im toten Winkel
def toter_winkel():
    CROSS = ((61.0, 9.6), (52.0, 6.0), (40.0, 4.6), (32.0, 5.4))
    CROSS_T = (3.6, 4.35)
    FIN = ((32.0, 5.4), (31.8, 3.4), (31.4, 1.2), (31.0, -0.9))
    FIN_T = (4.42, 4.66)
    DRIFT = ((36.0, 13.6), (34.5, 14.8), (29.8, 12.8), (29.4, 9.4))
    DRIFT_T = (2.1, 3.3)
    DART = ((29.4, 9.4), (31.3, 7.2))
    DART_T = (3.85, 4.35)

    RW = Track((56.5, 25.0)).move(0.5, 3.2, (61.2, 11.5)).move(3.7, 4.6, (60.0, 9.8), ease=ease_out)
    ST = (Track(DRIFT[0]).move(*DRIFT_T, DRIFT[3], ctrl=(DRIFT[1], DRIFT[2]))
          .move(*DART_T, DART[1], ease=sprint).move(4.45, 5.0, (31.0, 6.0), ease=ease_out))
    AM = Track((28.5, 21.5)).move(2.5, 4.5, (27.0, 16.0))
    CM = Track((44.0, 27.0)).move(1.5, 4.5, (43.0, 19.0))
    LCB = Track((34.5, 10.0)).move(4.2, 4.9, (34.0, 8.6))
    LB = Track((21.5, 12.0)).move(3.9, 4.8, (27.0, 7.8))
    RCB = Track((40.5, 12.0)).move(3.7, 4.6, (37.5, 8.5))
    RB = Track((54.0, 20.0)).move(0.6, 3.3, (57.6, 14.2))
    DM = Track((37.0, 23.0)).move(1.0, 4.0, (38.5, 18.5))
    GK = (Track((35.4, 2.8)).move(3.6, 4.2, (35.9, 2.3))
          .move(4.45, 4.85, (33.6, 1.6), ease=ease_out_cubic))

    def ball(t):
        if t < CROSS_T[0]:
            x, y = RW.pos(t)
            return (x - 0.2, y - 1.9)
        if t < CROSS_T[1]:
            return bez(*CROSS, ease_out(prog(t, *CROSS_T), 1.3))
        if t < FIN_T[0]:
            return CROSS[3]
        if t < FIN_T[1]:
            return bez(*FIN, ease_out(prog(t, *FIN_T), 2.0))
        return lerp2(FIN[3], (31.2, -1.3), ease_out(prog(t, FIN_T[1], FIN_T[1] + 0.35)))

    def under(ctx, t):
        p4 = LCB.pos(t)
        look = angle_to(p4, ball(t))
        draw_cone(ctx, p4, look, math.radians(38), 15, RED, fade(t, 0.8, 1.2, 4.3, 4.6), strength=0.42)
        la = fade(t, 1.0, 1.3, 3.4, 3.7)
        if la > 0:
            x, y = P(p4[0] + 11.5 * math.cos(look), p4[1] + 11.5 * math.sin(look) + 0.5)
            draw_text(ctx, "Blickfeld", x, y, "semi", 23, RED, la, align="center")
        a = fade(t, 1.9, 2.2, 3.85, 4.1)             # blind side (direction frozen once he is hidden)
        if a > 0:
            tw = min(t, 3.4)
            back, half = angle_to(LCB.pos(tw), ball(tw)) + math.pi, math.radians(52)
            x, y = P(*p4)
            ctx.new_path()
            ctx.move_to(x, y)
            ctx.arc(x, y, 8.5 * S, back - half, back + half)
            ctx.close_path()
            path = ctx.copy_path()
            ctx.set_source_rgba(*CYAN, a * (0.10 + 0.06 * pulse()))
            ctx.fill()
            ctx.append_path(path)
            ctx.set_source_rgba(*CYAN, 0.8 * a)
            ctx.set_line_width(3)
            ctx.set_dash([12, 9], -CLOCK[0] * 40)
            ctx.stroke()
            ctx.set_dash([])
        ripple(ctx, ST.pos(t), t, 0.9)
        run_path(ctx, DRIFT, t, (1.85, 2.1), DRIFT_T, ease_io, fade(t, 1.85, 1.95, 3.2, 3.35))
        run_path(ctx, DART, t, (3.55, 3.85), DART_T, sprint, fade(t, 3.55, 3.65, 4.3, 4.45))
        if t >= CROSS_T[0]:
            dotted_trail(ctx, CROSS, ease_out(prog(t, *CROSS_T), 1.3), 1 - prog(t, 4.4, 4.8))
            x, y = P(46.0, 3.3)
            draw_text(ctx, "Flanke", x, y, "semi", 25, WHITE, 0.95 * fade(t, 3.7, 3.9, 4.3, 4.55),
                      align="center")

    def over(ctx, t):
        a = fade(t, 3.0, 3.15, 4.05, 4.25)           # defender has lost him
        if a > 0:
            s = max(0.02, ease_out_back(prog(t, 3.0, 3.25)))
            x, y = P(*LCB.pos(t))
            ctx.save()
            ctx.translate(x, y - R - 28)
            ctx.scale(s, s)
            ctx.new_path()
            ctx.arc(0, 0, 18, 0, 2 * math.pi)
            ctx.set_source_rgba(*RED, a)
            ctx.fill()
            draw_text(ctx, "?", 0, 9, "black", 26, WHITE, a, align="center")
            ctx.restore()

    return Play(
        name="toter_winkel", kicker="STÜRMER · BLINDSIDE-LAUF", title="IM TOTEN WINKEL",
        intro_kicker="STÜRMER-SKILLS · TEIL 3",
        steps=[(0.4, 2.0, "Blickfeld lesen", "Der Verteidiger schaut auf den Ball – nicht auf dich"),
               (2.0, 3.45, "Toter Winkel", "Hinter seinen Rücken – raus aus seinem Blickfeld"),
               (3.45, 4.45, "Flanke kommt", "Jetzt vor ihn starten – er sieht dich zu spät"),
               (4.45, 5.6, "Abschluss", "Direkt nehmen – bevor er reagieren kann")],
        end_t=5.6,
        end_lines=("UNSICHTBAR SEIN,", "DANN ZUSCHLAGEN.", "Blickfeld lesen · toter Winkel · Timing"),
        dur=8.3,
        holds=[(1.5, 0.9, 0.25), (3.3, 1.3, 0.12), (4.28, 0.7, 0.1), (6.9, 1.1, 0.0)],
        star=ST, keeper=GK,
        defenders=[(LB, "3"), (LCB, "4"), (RCB, "5"), (RB, "2"), (DM, "6")],
        attackers=[(CM, "8"), (AM, "10"), (RW, "7")],
        ball=ball, fast_ball=[FIN_T], goal_t=FIN_T[1], goal_pos=FIN[3], tor_pos=(34, 26),
        tags=[(ST, "STÜRMER", 0.45, 1.8, True), (ST, "UNSICHTBAR", 2.95, 3.75, True)],
        under=under, over=over)


PLAYS = {"raumdeuter": raumdeuter, "zweiter_ball": zweiter_ball, "toter_winkel": toter_winkel}

from plays_zom import ZOM_PLAYS  # noqa: E402  (the ZOM series)
PLAYS.update(ZOM_PLAYS)

from plays_trick import TRICK_PLAYS  # noqa: E402  (set pieces)
PLAYS.update(TRICK_PLAYS)

from plays_build import BUILD_PLAYS  # noqa: E402  (build-up)
PLAYS.update(BUILD_PLAYS)

from plays_corner import CORNER_PLAYS  # noqa: E402  (corners)
PLAYS.update(CORNER_PLAYS)

from plays_third import THIRD_PLAYS  # noqa: E402  (third-man run)
PLAYS.update(THIRD_PLAYS)

from plays_kette import KETTE_PLAYS  # noqa: E402  (Jonis Reel: die Direkt-Kette)
PLAYS.update(KETTE_PLAYS)
