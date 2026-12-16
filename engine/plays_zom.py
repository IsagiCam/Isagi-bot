"""ZOM-Skills series: the 11 plays as central attacking midfielder (ZOM) with a striker's hunger.
Coordinates in metres: x 0..68 across, y from the goal line (0) downwards."""
import math

from tactics import (CLOCK, CYAN, P, RED, WHITE, YELLOW, Play, Track, angle_to, arrow_head, bez,
                     dashed_circle, dotted_trail, draw_cone, draw_text, ease_io, ease_out,
                     ease_out_cubic, fade, lerp, lerp2, prog, pulse, ripple, run_path, sprint,
                     stroke_poly, S)

BLUE_L = (0.58, 0.74, 1.0)    # runs of team-mates (lighter than the star's cyan)


def corridor(ctx, a, b, half_w, alpha, label=None, label_pos=None):
    """Translucent passing lane from a to b."""
    if alpha <= 0:
        return
    ang = angle_to(a, b)
    nx, ny = -math.sin(ang) * half_w, math.cos(ang) * half_w
    pts = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    ctx.new_path()
    ctx.move_to(*P(*pts[0]))
    for p in pts[1:]:
        ctx.line_to(*P(*p))
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgba(*CYAN, alpha * (0.13 + 0.06 * pulse()))
    ctx.fill()
    ctx.append_path(path)
    ctx.set_source_rgba(*CYAN, 0.8 * alpha)
    ctx.set_line_width(2.5)
    ctx.set_dash([12, 9], -CLOCK[0] * 40)
    ctx.stroke()
    ctx.set_dash([])
    if label:
        x, y = P(*label_pos)
        draw_text(ctx, label, x, y, "semi", 25, CYAN, alpha)


def zone(ctx, quad, alpha, label=None, label_alpha=None):
    if alpha <= 0:
        return
    ctx.new_path()
    ctx.move_to(*P(*quad[0]))
    for p in quad[1:]:
        ctx.line_to(*P(*p))
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgba(*CYAN, alpha * (0.14 + 0.08 * pulse()))
    ctx.fill()
    ctx.append_path(path)
    ctx.set_source_rgba(*CYAN, alpha * 0.85)
    ctx.set_line_width(3)
    ctx.set_dash([14, 10], -CLOCK[0] * 40)
    ctx.stroke()
    ctx.set_dash([])
    if label:
        x, y = P(sum(p[0] for p in quad) / 4, sum(p[1] for p in quad) / 4 + 1.0)
        draw_text(ctx, label, x, y, "black", 27, CYAN, alpha if label_alpha is None else label_alpha,
                  align="center", spacing=4)


def target(ctx, pos, alpha):
    if alpha <= 0:
        return
    x, y = P(*pos)
    ctx.new_path()
    ctx.arc(x, y, 13 + 6 * pulse(2.0), 0, 2 * math.pi)
    ctx.set_source_rgba(*CYAN, 0.9 * alpha)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.arc(x, y, 3.5, 0, 2 * math.pi)
    ctx.fill()


def offside(ctx, t, defenders, alpha):
    if alpha <= 0:
        return
    y = min(tr.pos(t)[1] for tr in defenders)
    stroke_poly(ctx, [(0.3, y), (67.7, y)], YELLOW, 0.85 * alpha, 3, dash=[18, 12], offset=-CLOCK[0] * 30)
    x, py = P(67.2, y - 0.75)
    draw_text(ctx, "Abseitslinie", x, py, "semi", 23, YELLOW, alpha, align="right")


def arrow_line(ctx, a, b, rgb, alpha, width=3.5):
    """Short dashed movement hint (e.g. defenders dropping)."""
    if alpha <= 0:
        return
    stroke_poly(ctx, [a, b], rgb, 0.8 * alpha, width, dash=[10, 8], offset=-CLOCK[0] * 30)
    arrow_head(ctx, b, lerp2(a, b, 0.9), rgb, 0.8 * alpha, size=15)


# ====================================================================== 1  Zwischen den Linien
def zwischen_den_linien():
    PASS = ((33.0, 42.2), (33.6, 36.0), (34.6, 29.2), (35.2, 24.75))
    PASS_T = (4.25, 4.95)
    TURN = ((35.2, 24.75), (38.4, 24.6), (39.2, 21.8), (37.4, 19.7))
    TURN_T = (4.95, 5.4)
    SHOT = ((37.4, 19.7), (35.8, 13.0), (33.0, 5.0), (30.8, -0.6))
    SHOT_T = (5.75, 6.2)
    DECOY = ((32.0, 15.5), (34.5, 14.4), (38.5, 11.5), (41.5, 9.5))
    DECOY_T = (4.6, 5.8)
    STEP = ((34.5, 21.5), (35.6, 22.8))

    ST = (Track(STEP[0]).move(2.7, 3.4, STEP[1])
          .move(5.0, 5.5, (36.5, 21.6))
          .move(5.75, 6.3, (36.9, 20.8), ease=ease_out))
    CM = Track((33.0, 44.0)).move(4.4, 5.6, (34.0, 38.0))
    NINE = Track(DECOY[0]).move(*DECOY_T, DECOY[3], ctrl=(DECOY[1], DECOY[2]))
    RW = Track((58.0, 21.0)).move(4.8, 6.2, (55.0, 12.5))
    LW = Track((9.0, 21.0)).move(4.8, 6.2, (14.5, 12.0))
    D3 = Track((16.0, 14.5)).move(4.8, 6.0, (18.5, 11.0))
    D4 = Track((28.5, 14.5)).move(5.3, 5.9, (31.2, 15.2))
    D5 = Track((39.5, 14.5)).move(4.8, 5.9, (43.6, 12.6))
    D2 = Track((52.0, 14.5)).move(4.8, 6.0, (50.0, 12.5))
    M6 = Track((28.5, 27.5)).move(4.7, 5.6, (32.0, 24.4))
    M8 = Track((40.0, 27.5)).move(4.8, 5.6, (38.9, 24.9))
    M7 = Track((15.5, 28.0))
    M10 = Track((53.0, 28.0))
    GK = (Track((34.0, 2.5)).move(5.0, 5.7, (34.8, 3.0))
          .move(6.0, 6.35, (33.6, 2.2), ease=ease_out_cubic))

    def ball(t):
        if t < PASS_T[0]:
            x, y = CM.pos(t)
            return (x, y - 1.8)
        if t < PASS_T[1]:
            return bez(*PASS, ease_out(prog(t, *PASS_T), 1.6))
        if t < TURN_T[1]:
            return bez(*TURN, ease_io(prog(t, *TURN_T)))
        if t < SHOT_T[0]:
            return TURN[3]
        if t < SHOT_T[1]:
            return bez(*SHOT, ease_out(prog(t, *SHOT_T), 2.0))
        return lerp2(SHOT[3], (31.0, -1.3), ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))

    def under(ctx, t):
        a = fade(t, 0.6, 1.0, 4.55, 4.95)            # the two lines of the opponent
        if a > 0:
            mid = sorted((tr.pos(t) for tr in (M7, M6, M8, M10)), key=lambda p: p[0])
            back = sorted((tr.pos(t) for tr in (D3, D4, D5, D2)), key=lambda p: p[0])
            ab = fade(t, 1.2, 1.6, 4.45, 4.85)
            if ab > 0:
                ctx.new_path()
                ctx.move_to(*P(*mid[0]))
                for p in mid[1:] + list(reversed(back)):
                    ctx.line_to(*P(*p))
                ctx.close_path()
                ctx.set_source_rgba(*CYAN, ab * (0.10 + 0.06 * pulse()))
                ctx.fill()
                x, y = P(46.0, 22.2)
                draw_text(ctx, "ZWISCHENRAUM", x, y, "black", 24, CYAN, ab * fade(t, 1.3, 1.7, 3.0, 3.3),
                          align="center", spacing=3)
            for pts in (mid, back):
                stroke_poly(ctx, pts, RED, 0.75 * a, 3, dash=[14, 10], offset=-CLOCK[0] * 30)
            la = a * fade(t, 0.9, 1.2, 2.9, 3.2)
            x, y = P(2.0, 26.4)
            draw_text(ctx, "Mittelfeldkette", x, y, "semi", 22, RED, la)
            x, y = P(2.0, 12.9)
            draw_text(ctx, "Abwehrkette", x, y, "semi", 22, RED, la)
        a = fade(t, 0.85, 1.05, 2.0, 2.3)            # shoulder check
        if a > 0:
            a0, a1, a2 = math.radians(94), math.radians(-60), math.radians(-120)
            ang = (lerp(a0, a1, ease_io(prog(t, 0.9, 1.45))) if t < 1.5
                   else lerp(a1, a2, ease_io(prog(t, 1.55, 2.0))))
            draw_cone(ctx, ST.pos(t), ang, math.radians(21), 16, CYAN, a)
        for t0 in (0.9, 1.6):
            ripple(ctx, ST.pos(t), t, t0)
        run_path(ctx, STEP, t, (2.6, 2.75), (2.7, 3.4), ease_io, fade(t, 2.6, 2.7, 3.3, 3.45))
        corridor(ctx, PASS[0], ST.pos(min(t, 4.2)), 1.6, fade(t, 3.3, 3.6, 4.6, 4.9),
                 "Passweg", (37.2, 36.5))
        if t >= PASS_T[0]:
            dotted_trail(ctx, PASS, ease_out(prog(t, *PASS_T), 1.6), 1 - prog(t, 5.0, 5.4))
        ta = fade(t, 4.85, 5.0, 5.5, 5.65)           # turn
        if ta > 0:
            x, y = P(*ST.pos(t))
            r = 2.7 * S
            a_from, a_to = math.radians(100), math.radians(-40)
            ctx.new_path()
            ctx.arc_negative(x, y, r, a_from, a_to)
            ctx.set_source_rgba(*CYAN, 0.95 * ta)
            ctx.set_line_width(4.5)
            ctx.set_dash([12, 9], -CLOCK[0] * 36)
            ctx.stroke()
            ctx.set_dash([])
            tip = ((x + r * math.cos(a_to)) , (y + r * math.sin(a_to)))
            prev = ((x + r * math.cos(a_to + 0.25)), (y + r * math.sin(a_to + 0.25)))
            from tactics import PX0, PY0
            arrow_head(ctx, ((tip[0] - PX0) / S, (tip[1] - PY0) / S),
                       ((prev[0] - PX0) / S, (prev[1] - PY0) / S), CYAN, 0.95 * ta, size=18)
        run_path(ctx, DECOY, t, (4.45, 4.6), DECOY_T, ease_io, fade(t, 4.45, 4.55, 5.75, 5.95), rgb=BLUE_L)
        x, y = P(42.8, 8.2)
        draw_text(ctx, "Köderlauf", x, y, "semi", 24, BLUE_L, fade(t, 4.6, 4.8, 5.6, 5.9))
        la = fade(t, 5.3, 5.45, 5.8, 5.95)           # shooting lane
        if la > 0:
            stroke_poly(ctx, [bez(*SHOT, i / 40) for i in range(41)], CYAN, 0.7 * la, 3, dash=[8, 8],
                        offset=-CLOCK[0] * 30)

    return Play(
        name="zom1_zwischen_den_linien", kicker="ZOM-SKILLS · TEIL 1", title="ZWISCHEN DEN LINIEN",
        intro_title=["ZWISCHEN DEN LINIEN", "AUFDREHEN"],
        steps=[(0.4, 2.6, "Zwischenraum finden", "Zwischen Mittelfeld- und Abwehrkette – mit Schulterblick"),
               (2.6, 4.2, "Passweg öffnen", "Ein Schritt zur Seite – frei zwischen zwei Gegnern"),
               (4.2, 5.7, "Offen aufdrehen", "Mit dem hinteren Fuss annehmen und Richtung Tor drehen"),
               (5.7, 7.0, "Abschluss", "Die 9 zieht den Verteidiger weg – Schuss ins lange Eck")],
        end_t=7.0,
        end_lines=("DIE LÜCKE FINDEN,", "AUFDREHEN, ABZIEHEN.", "Zwischenraum · offene Stellung · Abschluss"),
        dur=9.7,
        holds=[(2.45, 1.4, 0.0), (3.9, 1.2, 0.0), (5.5, 1.0, 0.12), (8.3, 1.2, 0.0)],
        star=ST, keeper=GK,
        defenders=[(D3, "3"), (D4, "4"), (D5, "5"), (D2, "2"), (M6, "6"), (M8, "8"), (M7, "7"), (M10, "10")],
        attackers=[(CM, "8"), (NINE, "9"), (RW, "7"), (LW, "17")],
        ball=ball, fast_ball=[SHOT_T], goal_t=SHOT_T[1], goal_pos=SHOT[3], tor_pos=(34, 30),
        tags=[(ST, "ZOM", 0.45, 2.2, True)], under=under)


# ====================================================================== 2  Der tödliche Pass
def toedlicher_pass():
    PASS = ((34.2, 31.1), (34.0, 24.0), (33.7, 17.0), (33.4, 10.6))
    PASS_T = (3.75, 4.95)
    SHOT = ((33.4, 10.6), (32.6, 6.5), (31.6, 2.5), (30.9, -0.6))
    SHOT_T = (5.05, 5.35)
    ARC = ((38.5, 22.4), (37.5, 18.5), (34.5, 14.5), (33.0, 12.5))
    ARC_T = (3.75, 5.0)
    FOLLOW = ((34.0, 33.0), (34.6, 28.0), (35.6, 23.0), (36.5, 19.0))
    FOLLOW_T = (4.0, 5.6)

    ST = Track(FOLLOW[0]).move(*FOLLOW_T, FOLLOW[3], ctrl=(FOLLOW[1], FOLLOW[2]), ease=sprint)
    NINE = (Track((35.0, 22.6)).move(2.6, 3.7, ARC[0])
            .move(*ARC_T, ARC[3], ctrl=(ARC[1], ARC[2]), ease=sprint)
            .move(5.05, 5.6, (32.6, 10.9), ease=ease_out))
    RW = Track((58.0, 25.0)).move(3.8, 5.6, (54.0, 15.5))
    LW = Track((9.0, 25.0)).move(3.8, 5.6, (14.0, 15.0))
    D3 = Track((15.5, 21.0)).move(4.0, 5.6, (19.0, 15.5))
    D4 = Track((27.5, 21.0)).move(3.9, 5.2, (30.0, 15.0))
    D5 = Track((42.5, 21.0)).move(3.85, 5.1, (37.6, 15.2))
    D2 = Track((54.5, 21.0)).move(4.0, 5.6, (50.5, 15.5))
    M6 = Track((40.5, 31.0)).move(1.0, 3.0, (37.8, 31.8)).move(3.9, 5.5, (38.5, 24.5))
    M8 = Track((25.0, 37.0)).move(2.0, 4.0, (29.5, 35.5)).move(4.2, 5.8, (31.5, 27.0))
    GK = Track((34.0, 2.6)).move(5.2, 5.6, (32.8, 1.9), ease=ease_out_cubic)
    LINE = (D3, D4, D5, D2)

    def ball(t):
        if t < PASS_T[0]:
            x, y = ST.pos(t)
            return (x + 0.2, y - 1.9)
        if t < PASS_T[1]:
            return bez(*PASS, ease_out(prog(t, *PASS_T), 2.4))
        if t < SHOT_T[0]:
            return PASS[3]
        if t < SHOT_T[1]:
            return bez(*SHOT, ease_out(prog(t, *SHOT_T), 2.0))
        return lerp2(SHOT[3], (31.1, -1.3), ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))

    def under(ctx, t):
        a = fade(t, 0.8, 1.0, 1.9, 2.15)             # reading the back four
        if a > 0:
            p = ST.pos(t)
            ang = lerp(angle_to(p, (15.5, 21.0)), angle_to(p, (54.5, 21.0)), ease_io(prog(t, 0.9, 1.8)))
            draw_cone(ctx, p, ang, math.radians(20), 17, CYAN, a)
        for t0 in (0.85, 1.5):
            ripple(ctx, ST.pos(t), t, t0)
        tz = min(t, 3.8)
        l4, l5 = D4.pos(tz), D5.pos(tz)
        zone(ctx, [(l4[0] + 1.8, l4[1] - 1.7), (l5[0] - 1.8, l5[1] - 1.7), (l5[0] - 4.5, 8.0), (l4[0] + 4.5, 8.0)],
             fade(t, 1.6, 2.0, 5.0, 5.4), "LÜCKE", fade(t, 1.7, 2.0, 3.5, 3.8))
        offside(ctx, t, LINE, fade(t, 2.6, 2.9, 4.1, 4.4))
        run_path(ctx, ARC, t, (3.3, 3.7), ARC_T, sprint, fade(t, 3.3, 3.4, 4.9, 5.05), rgb=BLUE_L)
        x, y = P(39.2, 13.0)
        draw_text(ctx, "Bogenlauf", x, y, "semi", 24, BLUE_L, fade(t, 3.4, 3.6, 4.2, 4.4))
        target(ctx, PASS[3], fade(t, 3.6, 3.75, 4.9, 5.05))
        if t >= PASS_T[0]:
            dotted_trail(ctx, PASS, ease_out(prog(t, *PASS_T), 2.4), 1 - prog(t, 5.1, 5.4))
            x, y = P(31.5, 26.0)
            draw_text(ctx, "Steilpass", x, y, "semi", 25, WHITE, 0.95 * fade(t, 3.85, 4.05, 4.8, 5.0),
                      align="right")
        run_path(ctx, FOLLOW, t, (3.85, 4.0), FOLLOW_T, sprint, fade(t, 3.85, 3.95, 5.45, 5.65))
        x, y = P(38.8, 21.0)
        draw_text(ctx, "nachsetzen", x, y, "semi", 25, CYAN, fade(t, 4.1, 4.3, 5.3, 5.6))

    return Play(
        name="zom2_toedlicher_pass", kicker="ZOM-SKILLS · TEIL 2", title="DER TÖDLICHE PASS",
        intro_title=["DER TÖDLICHE", "PASS"],
        steps=[(0.4, 2.4, "Kopf hoch", "Erst schauen: Wo steht die Abwehr, wo ist die Lücke?"),
               (2.4, 3.9, "Lauf lesen", "Die 9 startet im Bogen – so bleibt sie im Spiel"),
               (3.9, 5.0, "Pass timen", "Genau jetzt durch die Schnittstelle – in den Lauf"),
               (5.0, 6.4, "Tor & nachsetzen", "Die 9 trifft – der ZOM geht trotzdem mit")],
        end_t=6.4,
        end_lines=("DER LETZTE PASS", "IST DAS HALBE TOR.", "Kopf hoch · Lauf lesen · Timing · nachsetzen"),
        dur=9.1,
        holds=[(2.25, 1.3, 0.0), (3.7, 1.2, 0.08), (4.6, 0.9, 0.12), (7.7, 1.2, 0.0)],
        star=ST, keeper=GK,
        defenders=[(D3, "3"), (D4, "4"), (D5, "5"), (D2, "2"), (M6, "6"), (M8, "8")],
        attackers=[(NINE, "9"), (RW, "7"), (LW, "17")],
        ball=ball, fast_ball=[SHOT_T], goal_t=SHOT_T[1], goal_pos=SHOT[3], tor_pos=(34, 30),
        tags=[(ST, "ZOM", 0.45, 2.2, True)], under=under)


# ====================================================================== 3  Doppelpass und durch
def doppelpass():
    P1 = ((31.9, 27.7), (33.5, 26.6), (34.6, 25.4), (35.75, 24.43))
    P1_T = (2.4, 2.85)
    P2 = ((35.75, 24.43), (35.0, 20.5), (33.9, 16.6), (32.9, 13.2))
    P2_T = (2.95, 3.75)
    SHOT = ((32.9, 13.2), (34.0, 9.0), (35.6, 4.0), (37.0, -0.6))
    SHOT_T = (3.85, 4.15)
    RUN = ((31.8, 29.6), (33.8, 26.0), (33.0, 19.5), (32.4, 15.0))
    RUN_T = (2.5, 3.8)
    DROP = ((37.5, 20.5), (37.2, 23.2))

    ST = (Track((31.5, 31.5)).move(0.6, 2.0, RUN[0])
          .move(*RUN_T, RUN[3], ctrl=(RUN[1], RUN[2]), ease=sprint)
          .move(3.85, 4.4, (33.4, 13.0), ease=ease_out))
    NINE = Track(DROP[0]).move(0.8, 1.8, DROP[1]).move(3.0, 3.9, (37.6, 20.8))
    RW = Track((57.0, 22.0)).move(3.0, 4.5, (55.0, 13.0))
    LW = Track((10.0, 22.0)).move(3.0, 4.5, (14.0, 12.0))
    D3 = Track((17.0, 17.0)).move(3.3, 4.5, (20.0, 13.0))
    D4 = Track((26.5, 17.0)).move(3.3, 4.2, (28.8, 14.3))
    D5 = Track((40.0, 17.0)).move(0.9, 1.9, (39.6, 19.8)).move(3.2, 4.1, (36.8, 14.6))
    D2 = Track((51.0, 17.0)).move(3.3, 4.5, (49.0, 13.5))
    M6 = Track((29.4, 25.8)).move(2.5, 3.2, (28.9, 25.2))
    M8 = Track((41.5, 30.5)).move(3.0, 4.5, (39.5, 25.5))
    GK = (Track((34.0, 2.8)).move(3.2, 3.8, (33.0, 5.0))
          .move(3.95, 4.35, (34.6, 3.8), ease=ease_out_cubic))

    def ball(t):
        if t < P1_T[0]:
            x, y = ST.pos(t)
            return (x + 0.1, y - 1.9)
        if t < P1_T[1]:
            return bez(*P1, ease_out(prog(t, *P1_T), 1.6))
        if t < P2_T[0]:
            return P1[3]
        if t < P2_T[1]:
            return bez(*P2, ease_out(prog(t, *P2_T), 2.0))
        if t < SHOT_T[0]:
            return P2[3]
        if t < SHOT_T[1]:
            return bez(*SHOT, ease_out(prog(t, *SHOT_T), 2.0))
        return lerp2(SHOT[3], (36.6, -1.3), ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))

    def under(ctx, t):
        run_path(ctx, DROP, t, (0.6, 0.8), (0.8, 1.8), ease_io, fade(t, 0.6, 0.7, 1.7, 1.85), rgb=BLUE_L)
        corridor(ctx, P1[0], P1[3], 1.4, fade(t, 1.2, 1.5, 2.45, 2.7), "Anspiel", (36.2, 28.6))
        if t >= P1_T[0]:
            dotted_trail(ctx, P1, ease_out(prog(t, *P1_T), 1.6), 1 - prog(t, 3.6, 4.0))
        run_path(ctx, RUN, t, (2.3, 2.5), RUN_T, sprint, fade(t, 2.3, 2.4, 3.7, 3.85))
        x, y = P(27.5, 21.5)
        draw_text(ctx, "sofort starten", x, y, "semi", 25, CYAN, fade(t, 2.35, 2.55, 3.3, 3.55), align="right")
        target(ctx, P2[3], fade(t, 2.85, 3.0, 3.7, 3.85))
        if t >= P2_T[0]:
            dotted_trail(ctx, P2, ease_out(prog(t, *P2_T), 2.0), 1 - prog(t, 3.9, 4.3))

    return Play(
        name="zom3_doppelpass", kicker="ZOM-SKILLS · TEIL 3", title="DOPPELPASS UND DURCH",
        intro_title=["DOPPELPASS", "UND DURCH"],
        steps=[(0.4, 2.2, "Anspielen", "Die 9 kommt entgegen – kurzer Pass in den Fuss"),
               (2.2, 2.95, "Sofort starten", "Nach dem Pass nicht stehen bleiben – vorbei am Sechser"),
               (2.95, 3.8, "Direkt zurück", "Die 9 legt mit einem Kontakt in den Lauf"),
               (3.8, 5.2, "Selbst vollenden", "Erster Kontakt – ab ins lange Eck")],
        end_t=5.2,
        end_lines=("SPIELEN. LAUFEN.", "SELBER VOLLENDEN.", "Anspielen · sofort starten · abschliessen"),
        dur=7.9,
        holds=[(1.85, 1.2, 0.2), (2.55, 1.0, 0.1), (3.45, 0.9, 0.12), (6.5, 1.2, 0.0)],
        star=ST, keeper=GK,
        defenders=[(D3, "3"), (D4, "4"), (D5, "5"), (D2, "2"), (M6, "6"), (M8, "8")],
        attackers=[(NINE, "9"), (RW, "7"), (LW, "17")],
        ball=ball, fast_ball=[SHOT_T], goal_t=SHOT_T[1], goal_pos=SHOT[3], tor_pos=(34, 28),
        tags=[(ST, "ZOM", 0.45, 1.7, True)], under=under)


# ====================================================================== 4  Spät in den Rückraum
def rueckraum():
    CUT = ((58.3, 6.6), (50.0, 8.6), (38.0, 11.0), (29.6, 12.3))
    CUT_T = (3.3, 4.0)
    SHOT = ((29.6, 12.3), (29.9, 8.0), (30.4, 3.5), (30.9, -0.6))
    SHOT_T = (4.05, 4.35)
    LATE = ((32.5, 27.5), (32.0, 22.0), (30.2, 17.5), (29.4, 14.2))
    LATE_T = (2.6, 4.0)
    NEAR = ((34.0, 17.0), (35.6, 6.0))
    FAR = ((10.0, 20.0), (18.5, 7.5))

    ST = (Track(LATE[0]).move(*LATE_T, LATE[3], ctrl=(LATE[1], LATE[2]), ease=sprint)
          .move(4.05, 4.6, (29.9, 12.6), ease=ease_out))
    RW = Track((56.0, 24.0)).move(0.5, 2.8, (58.5, 8.5)).move(3.4, 4.2, (57.5, 7.8), ease=ease_out)
    NINE = Track(NEAR[0]).move(1.6, 3.2, NEAR[1])
    LW = Track(FAR[0]).move(1.6, 3.4, FAR[1])
    D2 = Track((53.0, 24.5)).move(0.8, 2.9, (55.6, 12.2))
    D5 = Track((40.5, 15.0)).move(1.0, 3.0, (40.5, 6.8))
    D4 = Track((29.5, 15.0)).move(1.2, 3.1, (32.6, 8.0))
    D3 = Track((17.5, 15.0)).move(1.2, 3.2, (23.5, 7.0))
    M6 = Track((33.5, 24.0)).move(1.5, 3.4, (42.0, 14.8))
    GK = (Track((34.0, 2.8)).move(1.0, 2.8, (37.6, 2.0))
          .move(4.15, 4.6, (35.5, 1.6), ease=ease_out_cubic))
    DROPS = [(D2, (53.0, 24.5), (55.6, 12.2)), (D5, (40.5, 15.0), (40.5, 6.8)), (D4, (29.5, 15.0), (32.6, 8.0)),
             (D3, (17.5, 15.0), (23.5, 7.0)), (M6, (33.5, 24.0), (42.0, 14.8))]

    def ball(t):
        if t < CUT_T[0]:
            x, y = RW.pos(t)
            return (x - 0.2, y - 1.9)
        if t < CUT_T[1]:
            return bez(*CUT, ease_out(prog(t, *CUT_T), 1.4))
        if t < SHOT_T[0]:
            return CUT[3]
        if t < SHOT_T[1]:
            return bez(*SHOT, ease_out(prog(t, *SHOT_T), 2.0))
        return lerp2(SHOT[3], (31.4, -1.3), ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35)))

    def under(ctx, t):
        a = fade(t, 0.9, 1.2, 2.6, 2.9)              # everybody drops towards the goal
        for _, s, e in DROPS:
            arrow_line(ctx, lerp2(s, e, 0.15), lerp2(s, e, 0.85), RED, a)
        run_path(ctx, NEAR, t, (1.4, 1.6), (1.6, 3.2), ease_io, fade(t, 1.4, 1.5, 3.1, 3.3), rgb=BLUE_L)
        run_path(ctx, FAR, t, (1.4, 1.6), (1.6, 3.4), ease_io, fade(t, 1.4, 1.5, 3.3, 3.5), rgb=BLUE_L)
        dashed_circle(ctx, (30.0, 13.8), 3.3, fade(t, 2.0, 2.35, 4.0, 4.3), "RÜCKRAUM", (25.8, 17.6), "right")
        run_path(ctx, LATE, t, (2.45, 2.6), LATE_T, sprint, fade(t, 2.45, 2.55, 3.9, 4.05))
        x, y = P(34.2, 23.5)
        draw_text(ctx, "spät starten", x, y, "semi", 25, CYAN, fade(t, 2.55, 2.75, 3.6, 3.85))
        if t >= CUT_T[0]:
            dotted_trail(ctx, CUT, ease_out(prog(t, *CUT_T), 1.4), 1 - prog(t, 4.1, 4.5))
            x, y = P(46.0, 12.6)
            draw_text(ctx, "Rückpass", x, y, "semi", 25, WHITE, 0.95 * fade(t, 3.35, 3.55, 3.9, 4.1),
                      align="center")

    return Play(
        name="zom4_rueckraum", kicker="ZOM-SKILLS · TEIL 4", title="SPÄT IN DEN RÜCKRAUM",
        intro_title=["SPÄT IN DEN", "RÜCKRAUM"],
        steps=[(0.4, 2.1, "Geduld", "Der Flügel geht zur Grundlinie – die Abwehr fällt zurück"),
               (2.1, 2.85, "Rückraum erkennen", "Alle laufen aufs Tor – davor wird es frei"),
               (2.85, 4.0, "Spät starten", "Erst jetzt in den Rückraum – die Abwehr sieht dich nicht"),
               (4.0, 5.4, "Direkt abschliessen", "Rückpass, ein Kontakt, Tor")],
        end_t=5.4,
        end_lines=("WER SPÄT KOMMT,", "STEHT FREI.", "Geduld · Rückraum · Timing"),
        dur=8.1,
        holds=[(1.7, 1.0, 0.25), (2.45, 1.2, 0.1), (3.7, 1.0, 0.12), (6.7, 1.2, 0.0)],
        star=ST, keeper=GK,
        defenders=[(D3, "3"), (D4, "4"), (D5, "5"), (D2, "2"), (M6, "6")],
        attackers=[(RW, "7"), (NINE, "9"), (LW, "17")],
        ball=ball, fast_ball=[SHOT_T], goal_t=SHOT_T[1], goal_pos=SHOT[3], tor_pos=(34, 28),
        tags=[(ST, "ZOM", 0.45, 2.0, True)], under=under)


ZOM_PLAYS = {"zom1_zwischen_den_linien": zwischen_den_linien, "zom2_toedlicher_pass": toedlicher_pass,
             "zom3_doppelpass": doppelpass, "zom4_rueckraum": rueckraum}
