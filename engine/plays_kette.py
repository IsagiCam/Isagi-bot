"""Die Direkt-Kette (nach Jonis Reel): langer Ball, die 11 verlängert per Kopf, dreht ab und sprintet nach rechts,
die 8 spielt den fallenden Ball direkt per Volley in ihren Lauf, die 11 nimmt mit und legt flach quer,
die 8 kommt im toten Winkel der Abwehr und trifft direkt ins lange Eck.

Isagi (die 11) hat den ersten Kontakt der Kette (die Verlängerung) und gibt die letzte Vorlage.
Neu in diesem Video: der Kontakt-Zähler oben rechts und Pässe, die als Kettenglieder erscheinen.
The board scrolls with the long ball (play.cam_y); the video dives into the 11's eyes just before the header
(see pov_plays.pov_kette).
"""
import math

import cairo

import tactics as T
from tactics import (BLUE, CLOCK, CYAN, MARGIN, MUTED, RED, W, WHITE, P, Play, Track, draw_text, ease_in, ease_io,
                     ease_out, ease_out_back, ease_out_cubic, fade, lerp, lerp2, prog, ripple, run_path, sprint)
from plays_zom import arrow_line, target

BLUE_L = (0.58, 0.74, 1.0)
RED_L = (1.0, 0.62, 0.64)

# ------------------------------------------------------------------ the sequence (scene time, metres)
IV_BALL = (26.6, 57.3)                    # the centre-back's foot
LONG_T = (0.75, 2.0)                      # long ball onto the 11's head
HEAD = (33.0, 37.1, 2.1)                  # where the header meets it (just in front of his face)
FLICK_T = (2.0, 2.75)                     # contact 1: the 11 glances it on, over his marker
VOL = (29.6, 27.8, 0.55)                  # contact 2: the 8's volley
VOLLEY_T = (2.75, 4.05)
RECV = (43.0, 23.5, 0.35)                 # contact 3: the 11 takes it in his stride
TOUCH_T = (4.05, 5.0)
CROSS_FROM = (45.2, 18.4)                 # contact 4: low cross
CROSS_T = (5.0, 5.5)
MEET = (35.6, 10.7)                       # contact 5: the 8 first time
SHOT_T = (5.5, 5.92)
GOAL3 = (31.3, 0.0, 1.95)                 # top far corner
NET3 = (31.1, -1.5, 1.45)
RUN8A = ((26.0, 45.0), (26.6, 38.5), (28.4, 32.0), (29.0, 28.4))   # the 8 arrives for the volley
RUN8B = ((29.0, 28.4), (30.4, 22.5), (33.0, 15.6), (35.0, 11.3))   # ... and keeps running, blind side
RUN11 = ((33.0, 36.8), (36.6, 35.6), (40.4, 29.0), (42.5, 24.0))   # spin off the marker, sprint right
RUN11_T = (2.15, 4.05)
CONTACTS = [(FLICK_T[0], "11"), (VOLLEY_T[0], "8"), (TOUCH_T[0], "11"), (CROSS_T[0], "11"), (SHOT_T[0], "8")]


def roll(r):
    """Rolling ball: constant deceleration, ends at r times its starting speed."""
    return lambda u: (2 * u + (r - 1) * u * u) / (1 + r)


def arc3(a, b, apex, u):
    """Ball in flight from a to b (x, y, z), apex metres above the straight line."""
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u) + 4 * apex * u * (1 - u))


def shot_u(t):
    return ease_out(prog(t, *SHOT_T), 1.4)


def ball3(t):
    if t < LONG_T[0]:
        return (IV_BALL[0], IV_BALL[1], 0.11)
    if t < LONG_T[1]:
        return arc3((*IV_BALL, 0.11), HEAD, 7.0, prog(t, *LONG_T))
    if t < FLICK_T[1]:
        return arc3(HEAD, VOL, 2.2, prog(t, *FLICK_T))
    if t < VOLLEY_T[1]:
        return arc3(VOL, RECV, 1.8, prog(t, *VOLLEY_T))
    if t < TOUCH_T[1]:
        u = roll(0.3)(prog(t, *TOUCH_T))
        x, y = lerp2(RECV[:2], CROSS_FROM, u)
        return (x, y, lerp(RECV[2], 0.11, ease_out(prog(t, TOUCH_T[0], TOUCH_T[0] + 0.25))))
    if t < CROSS_T[1]:
        x, y = lerp2(CROSS_FROM, MEET, roll(0.7)(prog(t, *CROSS_T)))
        return (x, y, 0.11)
    if t < SHOT_T[1]:
        u = shot_u(t)
        return (lerp(MEET[0], GOAL3[0], u), lerp(MEET[1], GOAL3[1], u), lerp(0.11, GOAL3[2], u))
    u = ease_out(prog(t, SHOT_T[1], SHOT_T[1] + 0.35))
    return (lerp(GOAL3[0], NET3[0], u), lerp(GOAL3[1], NET3[1], u), lerp(GOAL3[2], NET3[2], u))


def goal_time():
    t = SHOT_T[0]
    while t < SHOT_T[1]:
        if ball3(t)[1] <= 0:
            return t
        t += 0.002
    return SHOT_T[1]


GOAL_T = goal_time()
FIN_T = round(GOAL_T + 0.3, 3)            # puzzle finale freeze


# ------------------------------------------------------------------ new look 1: passes as chain links
def draw_link(ctx, x, y, ang, k, size, alpha, rgb=CYAN, fresh=0.0):
    """One chain link: even links lie flat (oval ring), odd links are seen edge-on (short bar)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    if k % 2 == 0:
        ctx.save()
        ctx.scale(19 * size, 10 * size)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_line_width(9 * size)
        ctx.set_source_rgba(*rgb, 0.18 * alpha * (1 + fresh))
        ctx.stroke_preserve()
        ctx.set_line_width(3.6 * size)
        ctx.set_source_rgba(*rgb, 0.9 * alpha)
        ctx.stroke()
    else:
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-13 * size, 0)
        ctx.line_to(13 * size, 0)
        ctx.set_line_width(6.5 * size)
        ctx.set_source_rgba(*rgb, 0.9 * alpha)
        ctx.stroke()
        ctx.move_to(-11 * size, 0)
        ctx.line_to(11 * size, 0)
        ctx.set_line_width(2.0 * size)
        ctx.set_source_rgba(1, 1, 1, 0.55 * alpha)
        ctx.stroke()
    ctx.restore()


def chain_links(ctx, pts, alpha, rgb=CYAN, size=1.0, spacing=31.0):
    """Screen-space chain along a polyline."""
    if alpha <= 0 or len(pts) < 2:
        return
    seglen = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(seglen)
    if total < 4:
        return
    i, acc = 0, 0.0
    for k in range(int(total / spacing) + 1):
        s = k * spacing
        while i < len(seglen) - 1 and acc + seglen[i] < s:
            acc += seglen[i]
            i += 1
        u = (s - acc) / seglen[i] if seglen[i] else 0.0
        a, b = pts[i], pts[i + 1]
        draw_link(ctx, lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.atan2(b[1] - a[1], b[0] - a[0]), k, size,
                  alpha, rgb, fresh=1 - prog(total - s, 0, spacing * 3))


def board_pt(p3, lift=0.6):
    """Screen point of a ball position on the board, lifted by its height like the board ball."""
    x, y = P(p3[0], p3[1])
    return (x, y - lift * (p3[2] - 0.11) * 11 * T.S / 14.0)


def board_chain(ctx, t0, t1, t, alpha, rgb=CYAN):
    if t <= t0 or alpha <= 0:
        return
    te = min(t, t1)
    n = max(2, int((te - t0) / 0.02))
    pts = [board_pt(ball3(t0 + (te - t0) * i / n)) for i in range(n + 1)]
    chain_links(ctx, pts, alpha, rgb, size=T.S / 19.0, spacing=31.0 * T.S / 19.0)


# ------------------------------------------------------------------ language (Joni 15.12.2026: English from now on)
LANG = "de"
EN = {
    "DIREKT-KETTE": "ONE-TOUCH", "langer Ball": "long ball", "Gegenspieler im Rücken": "defender on his back",
    "Kontakt 1: verlängern": "touch 1: flick it on", "die 8 startet": "the 8 starts his run",
    "abdrehen!": "spin!", "Kontakt 2: Volley": "touch 2: volley", "keiner geht mit": "nobody tracks him",
    "mitnehmen – flach quer": "take it – low cross", "Kontakt 5: direkt!": "touch 5: first time!",
    "ZURÜCKSPULEN": "REWIND", "jetzt aus der Sicht der 11": "now through the 11's eyes",
    "ZOM-SKILLS · SPEZIAL": "CAM SKILLS · SPECIAL", "DIE DIREKT-KETTE": "THE ONE-TOUCH CHAIN",
    "ZOM-SKILLS · SPEZIAL · POV": "CAM SKILLS · SPECIAL · POV", "DIE DIREKT-": "THE ONE-TOUCH", "KETTE": "CHAIN",
    "Langer Ball": "Long ball", "Der IV schlägt ihn lang – die 11 lässt sich fallen":
        "The centre-back goes long – the 11 drops deep",
    "Verlängerung": "Flick-on", "Kontakt 1: die 11 verlängert per Kopf – und dreht ab":
        "Touch 1: the 11 flicks it on with his head – and spins",
    "Volley": "Volley", "Kontakt 2: die 8 spielt direkt in den Lauf der 11":
        "Touch 2: the 8 volleys it first time into the 11's run",
    "Metavision": "Metavision", "Sicht der 11: die 8 kommt – keiner geht mit":
        "The 11's view: the 8 is coming – nobody tracks him",
    "Vorlage": "Assist", "Flach quer – die 8 trifft direkt ins lange Eck":
        "Low cross – the 8 finishes first time at the far post",
    "Ungedeckt": "Unmarked", "Die 11 nimmt mit – die 8 läuft weiter, keiner geht mit":
        "The 11 takes it in stride – the 8 keeps running, nobody tracks him",
    "Sicht der 11": "The 11's view", "So hat Isagi es gesehen – bevor das Tor fällt":
        "How Isagi saw it – before the goal",
    "DIE 8": "THE 8", "DIE 11": "THE 11", "UNGEDECKT": "UNMARKED", "ZOM": "CAM", "TOR!": "GOAL!",
    "ZOM mit Stürmer-Hunger": "CAM with a striker's hunger",
}


def say(s):
    return EN.get(s, s) if LANG == "en" else s


# ------------------------------------------------------------------ new look 2: the touch counter
def hud(ctx, t):
    """Kontakt-Zähler: five chain links top right, each lights up with its touch."""
    a = fade(t, 0.2, 0.55)
    if a <= 0:
        return
    rx, ry, gap, cy = 34.0, 21.0, 82.0, 425.0
    x_last = W - MARGIN - rx
    xs = [x_last - (4 - i) * gap for i in range(5)]
    lit_n = sum(1 for tc, _ in CONTACTS if t >= tc)
    draw_text(ctx, say("DIREKT-KETTE"), xs[0] - rx, cy - ry - 13, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
    draw_text(ctx, f"{lit_n}/5", xs[-1] + rx, cy - ry - 13, "bold", 17, CYAN if lit_n else MUTED, 0.9 * a,
              align="right", spacing=1.5)
    for i in range(4):                                          # links seen edge-on between the rings
        x = (xs[i] + xs[i + 1]) / 2
        on = t >= CONTACTS[i + 1][0]
        ctx.move_to(x - 17, cy)
        ctx.line_to(x + 17, cy)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(8)
        ctx.set_source_rgba(*(CYAN if on else (1, 1, 1)), (0.95 if on else 0.22) * a)
        ctx.stroke()
    for i, (tc, who) in enumerate(CONTACTS):
        on = t >= tc
        pop = 1.0 + 0.4 * (1 - ease_out_back(prog(t, tc, tc + 0.22), 2.2)) if on else 1.0
        x = xs[i]
        ctx.save()
        ctx.translate(x, cy)
        ctx.scale(pop, pop)
        ctx.save()
        ctx.scale(rx, ry)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        if on:
            ctx.set_source_rgba(*CYAN, 0.92 * a)
            ctx.fill_preserve()
            ctx.set_line_width(4)
            ctx.set_source_rgba(1, 1, 1, 0.9 * a)
            ctx.stroke()
        else:
            ctx.set_line_width(4)
            ctx.set_source_rgba(1, 1, 1, 0.28 * a)
            ctx.stroke()
        draw_text(ctx, who, 0, 10, "black", 27, T.INK if on else MUTED, (1.0 if on else 0.45) * a, align="center")
        ctx.restore()
        if on:                                                  # a ring bursts out when the touch happens
            u = prog(t, tc, tc + 0.45)
            if u < 1:
                ctx.save()
                ctx.translate(x, cy)
                ctx.scale(rx + 60 * ease_out(u), ry + 40 * ease_out(u))
                ctx.arc(0, 0, 1, 0, 2 * math.pi)
                ctx.restore()
                ctx.set_line_width(5 * (1 - u))
                ctx.set_source_rgba(*CYAN, 0.9 * (1 - u) * a)
                ctx.stroke()


# ------------------------------------------------------------------ the play
def feet(tr, t, toward, lead=0.7):
    p = tr.pos(t)
    d = (toward[0] - p[0], toward[1] - p[1])
    n = math.hypot(*d) or 1.0
    return (p[0] + d[0] * lead / n, p[1] + d[1] * lead / n)


def direkt_kette(lang="de"):
    global LANG
    LANG = lang
    # ------------------------------------------------------------------ our team (blue)
    ZOM = (Track((34.6, 33.8)).move(0.8, 1.95, (33.0, 36.8), ease=ease_io)            # drops off to meet it
           .move(*RUN11_T, RUN11[3], ctrl=(RUN11[1], RUN11[2]), ease=sprint)          # spins off, sprints right
           .move(TOUCH_T[0], TOUCH_T[1], (45.6, 19.0), ease=roll(0.6))                # carries it, head up
           .move(TOUCH_T[1] + 0.05, 5.9, (44.4, 18.0), ease=ease_out))
    D8 = (Track(RUN8A[0]).move(0.6, VOLLEY_T[0], RUN8A[3], ctrl=(RUN8A[1], RUN8A[2]), ease=sprint)
          .move(2.85, CROSS_T[1] + 0.02, RUN8B[3], ctrl=(RUN8B[1], RUN8B[2]), ease=sprint)
          .move(SHOT_T[0] + 0.05, 6.2, (34.4, 9.6), ease=ease_out))
    IV4 = Track((26.0, 58.0))
    IV5 = Track((41.0, 61.0)).move(0.8, 2.0, (40.4, 57.0))
    D6 = Track((33.0, 51.0)).move(0.8, 2.0, (34.0, 47.0))
    ST9 = Track((33.4, 19.0)).move(0.4, 1.4, (33.6, 17.6)).move(3.5, 5.1, (37.8, 6.8), ctrl=((35.0, 14.0), (37.0, 9.6)))
    RW7 = Track((57.5, 25.0)).move(1.2, 4.6, (58.0, 15.0))
    LW17 = Track((12.5, 26.0)).move(1.2, 4.6, (15.0, 18.0))
    LB3 = Track((11.5, 52.0)).move(0.8, 2.6, (12.5, 46.0))
    RB2 = Track((57.0, 50.0)).move(0.8, 2.6, (56.5, 44.0))

    # ------------------------------------------------------------------ opponents (red)
    GK = (Track((34.8, 2.0)).move(3.6, 5.0, (36.4, 2.8))                               # towards the near post
          .move(5.0, 5.52, (35.6, 2.6))
          .move(SHOT_T[0] + 0.06, SHOT_T[0] + 0.34, (34.6, 2.4), ease=ease_out))
    R6 = (Track((34.0, 30.8)).move(0.8, 1.95, (33.4, 33.9))                            # in the 11's back
          .move(2.05, 2.75, (35.0, 30.4), ease=ease_out)                               # turns, loses him
          .move(2.9, 4.6, (39.6, 25.0), ease=ease_in))                                 # chases too late
    R3 = Track((17.5, 20.5)).move(0.6, 1.8, (19.0, 19.6)).move(4.0, 5.3, (25.0, 13.8))
    R4 = Track((27.5, 21.0)).move(0.6, 1.8, (28.0, 20.4)).move(3.0, 5.3, (32.4, 7.4))     # drops to the far post
    R5 = Track((37.6, 21.0)).move(0.6, 1.8, (37.8, 20.2)).move(3.6, 5.3, (40.8, 8.8))
    R2 = Track((47.0, 20.0)).move(0.6, 1.8, (47.4, 19.6)).move(3.4, 5.0, (46.6, 15.4))
    R8 = Track((24.0, 30.0)).move(1.2, 2.8, (25.8, 30.2))
    R10 = Track((44.0, 29.6)).move(2.0, 3.6, (46.0, 27.6))
    R7 = Track((13.5, 34.0)).move(1.0, 2.6, (15.0, 33.0))
    R11 = Track((56.0, 34.0)).move(1.0, 2.6, (54.5, 33.0))

    def ball(t):
        if t < LONG_T[0]:
            return feet(IV4, t, (33.0, 36.8))
        return ball3(t)[:2]

    def ball_h(t):
        return 0.6 * (ball3(t)[2] - 0.11) if t >= LONG_T[0] else 0.0

    def cam_y(t):
        ks = [(0.0, 24.0), (0.85, 24.0), (2.0, 1.0)]
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t < t1:
                return lerp(v0, v1, ease_io(prog(t, t0, t1)))
        return ks[-1][1]

    def under(ctx, t):
        # the long ball, announced: a dashed arc from the centre-back to the 11's head
        a = fade(t, 0.15, 0.35, 0.72, 0.9)
        if a > 0:
            pts = [board_pt(arc3((*IV_BALL, 0.11), HEAD, 7.0, i / 30)) for i in range(31)]
            ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            ctx.set_dash([12, 10], -CLOCK[0] * 30)
            ctx.set_line_width(3.5)
            ctx.set_source_rgba(1, 1, 1, 0.7 * a)
            ctx.stroke()
            ctx.set_dash([])
            T.arrow_head(ctx, (33.0, 36.8), (32.6, 38.3), WHITE, 0.7 * a, size=16)
        ripple(ctx, IV_BALL, t, LONG_T[0])
        # passes as chain links (new): the long ball
        keep = 1 - prog(t, GOAL_T + 0.6, GOAL_T + 0.9)          # the whole chain stays until the goal
        board_chain(ctx, LONG_T[0], LONG_T[1], t, keep)
        for t0, t1 in (FLICK_T, VOLLEY_T, TOUCH_T, CROSS_T, SHOT_T):
            board_chain(ctx, t0, t1, t, keep)
        # (only seen in the board-first version) the 8 keeps running, nobody goes with him
        run_path(ctx, list(RUN8B), t, (2.85, 3.0), (2.85, CROSS_T[1] + 0.02), sprint,
                 fade(t, 2.85, 3.0, 5.4, 5.6), rgb=BLUE_L)
        # the marker in his back
        a = fade(t, 0.35, 0.55, 1.0, 1.2)
        if a > 0:
            arrow_line(ctx, (34.0, 31.4), (34.4, 32.6), RED, a)
        # the plan, shown while the ball is in the air
        a = fade(t, 1.05, 1.25, 1.75, 1.95)
        if a > 0:                                               # contact 1: glanced on, over the marker
            pts = [board_pt(arc3(HEAD, VOL, 2.2, i / 24)) for i in range(25)]
            ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            ctx.set_dash([10, 9], -CLOCK[0] * 30)
            ctx.set_line_width(3.5)
            ctx.set_source_rgba(1, 1, 1, 0.8 * a)
            ctx.stroke()
            ctx.set_dash([])
        run_path(ctx, list(RUN8A), t, (0.5, 0.6), (0.6, VOLLEY_T[0]), sprint, fade(t, 0.5, 0.6, 1.85, 1.98),
                 rgb=BLUE_L)
        run_path(ctx, list(RUN11), t, (1.15, 1.3), (5.0, 6.0), sprint, fade(t, 1.15, 1.3, 1.85, 1.98))
        target(ctx, RECV[:2], fade(t, 1.3, 1.45, 1.85, 1.98))

    def over(ctx, t):
        a = fade(t, 0.2, 0.4, 0.75, 0.95)
        if a > 0:
            x, y = P(24.6, 58.6)
            draw_text(ctx, say("langer Ball"), x, y, "semi", 25, WHITE, a, align="right")
        a = fade(t, 0.4, 0.6, 1.0, 1.2)
        if a > 0:
            x, y = P(36.8, 33.2)
            draw_text(ctx, say("Gegenspieler im Rücken"), x, y, "semi", 23, RED_L, a, align="left")
        a = fade(t, 1.1, 1.3, 1.75, 1.95)
        if a > 0:
            x, y = P(29.6, 33.6)
            draw_text(ctx, say("Kontakt 1: verlängern"), x, y, "semi", 23, WHITE, a, align="right")
        a = fade(t, 0.65, 0.85, 1.75, 1.95)
        if a > 0:
            x, y = P(24.8, 41.0)
            draw_text(ctx, say("die 8 startet"), x, y, "semi", 24, BLUE_L, a, align="right")
        a = fade(t, 1.25, 1.4, 1.75, 1.95)
        if a > 0:
            x, y = P(44.9, 25.6)
            draw_text(ctx, say("abdrehen!"), x, y, "semi", 25, CYAN, a, align="left")
        # the rest of the play, for the board-first version
        a = fade(t, 2.6, 2.75, 3.3, 3.5)
        if a > 0:
            x, y = P(27.4, 26.6)
            draw_text(ctx, say("Kontakt 2: Volley"), x, y, "semi", 24, WHITE, a, align="right")
        a = fade(t, 3.7, 3.9, 4.85, 5.0)
        if a > 0:
            x, y = P(29.6, 20.2)
            draw_text(ctx, say("keiner geht mit"), x, y, "semi", 24, BLUE_L, a, align="right")
        a = fade(t, 4.2, 4.4, 5.05, 5.25)
        if a > 0:
            x, y = P(47.6, 22.4)
            draw_text(ctx, say("mitnehmen – flach quer"), x, y, "semi", 24, CYAN, a, align="left")
        a = fade(t, 5.45, 5.6, GOAL_T + 0.55, GOAL_T + 0.7)
        if a > 0:
            x, y = P(33.2, 13.6)
            draw_text(ctx, say("Kontakt 5: direkt!"), x, y, "semi", 24, WHITE, a, align="right")

    play = Play(
        name="zom10_direkt_kette", kicker=say("ZOM-SKILLS · SPEZIAL"), title=say("DIE DIREKT-KETTE"),
        intro_kicker=say("ZOM-SKILLS · SPEZIAL · POV"), intro_title=[say("DIE DIREKT-"), say("KETTE")], intro_jp="連鎖",
        view=(19.0, 35.0, 595.2, 45.6),
        steps=[(0.0, 0.62, say("Langer Ball"), say("Der IV schlägt ihn lang – die 11 lässt sich fallen")),
               (0.58, 2.05, say("Verlängerung"), say("Kontakt 1: die 11 verlängert per Kopf – und dreht ab")),
               (2.0, 4.1, say("Volley"), say("Kontakt 2: die 8 spielt direkt in den Lauf der 11")),
               (4.05, 4.7, say("Metavision"), say("Sicht der 11: die 8 kommt – keiner geht mit")),
               (4.66, 6.4, say("Vorlage"), say("Flach quer – die 8 trifft direkt ins lange Eck"))],
        end_t=99.0,
        end_lines=("", "", ""),
        dur=FIN_T + 0.02,
        holds=[(0.3, 1.2, 0.15), (1.3, 1.1, 0.12), (1.8, 1.0, 0.0), (4.4, 0.9, 0.08), (4.98, 3.0, 0.0),
               (FIN_T, 3.6, 0.0)],
        star=ZOM, keeper=GK,
        defenders=[(R6, "6"), (R3, "3"), (R4, "4"), (R5, "5"), (R2, "2"), (R8, "8"), (R10, "10"), (R7, "7"),
                   (R11, "11")],
        attackers=[(D8, "8"), (IV4, "4"), (IV5, "5"), (D6, "6"), (ST9, "9"), (RW7, "7"), (LW17, "17"),
                   (LB3, "3"), (RB2, "2")],
        ball=ball, ball_h=ball_h, fast_ball=[(FLICK_T[0], CROSS_T[1]), SHOT_T],
        goal_t=99.0, goal_pos=GOAL3[:2], tor_pos=(34, 30),
        tags=[(ZOM, say("ZOM"), 0.0, 1.0, True)], under=under, over=over, cam_y=cam_y, hud=hud)
    play.goal_word = say("TOR!")
    play.intro_sub = say("ZOM mit Stürmer-Hunger")
    play.tracks = dict(ZOM=ZOM, D8=D8, IV4=IV4, IV5=IV5, D6=D6, ST9=ST9, RW7=RW7, LW17=LW17, LB3=LB3, RB2=RB2,
                       GK=GK, R6=R6, R3=R3, R4=R4, R5=R5, R2=R2, R8=R8, R10=R10, R7=R7, R11=R11)
    return play


KETTE_PLAYS = {"zom10_direkt_kette": direkt_kette}


# ------------------------------------------------------------------ board first, then the 11's POV as a replay
def direkt_kette_replay(lang="de"):
    """Jonis neuer Ablauf (15.12.2026): ganzer Spielzug von oben bis zum Tor, zurückspulen, dann die POV der 11."""
    from replay import Warp, WarpTrack
    base = direkt_kette(lang)
    w = Warp(t_end=round(GOAL_T + 1.02, 3), t_replay=1.8, rewind=0.9)   # after the TOR! text
    tr = {k: WarpTrack(v, w) for k, v in base.tracks.items()}
    J = w.jump
    REPLAY_GOAL = w.scene(GOAL_T)
    fin = round(REPLAY_GOAL + 0.3, 3)

    def under(ctx, t):
        base.under(ctx, w(t))

    def over(ctx, t):
        r = w.rewinding(t)
        if r < 1:
            ctx.push_group()
            base.over(ctx, w(t))
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(1 - r)
        if r > 0:                                               # new: the board rewinds like a tape
            ctx.rectangle(0, T.BOARD_Y0 if hasattr(T, "BOARD_Y0") else 580, W, 882)
            ctx.set_source_rgba(0.02, 0.05, 0.12, 0.35 * r)
            ctx.fill()
            for i in range(14):
                y = 600 + ((i * 67 + CLOCK[0] * 900) % 860)
                ctx.rectangle(0, y, W, 3)
                ctx.set_source_rgba(1, 1, 1, 0.07 * r)
                ctx.fill()
            T.set_font(ctx, "black", 64)                        # rewind symbol left of the word, drawn
            x_word = W / 2 + 30 - T.text_width(ctx, say("ZURÜCKSPULEN"), 3) / 2
            for dx in (0, 30):
                x0 = x_word - 88 + dx
                ctx.move_to(x0, 1018)
                ctx.line_to(x0 + 30, 1000)
                ctx.line_to(x0 + 30, 1036)
                ctx.close_path()
                ctx.set_source_rgba(*CYAN, r)
                ctx.fill()
            draw_text(ctx, say("ZURÜCKSPULEN"), W / 2 + 30, 1040, "black", 64, WHITE, r, align="center", spacing=3)
            draw_text(ctx, say("jetzt aus der Sicht der 11"), W / 2, 1100, "semi", 32, CYAN, r, align="center")

    def hud_w(ctx, t):
        hud(ctx, w(t))

    play = Play(
        name="zom10c_one_touch_chain" if LANG == "en" else "zom10b_direkt_kette", kicker=base.kicker, title=base.title,
        intro_kicker=base.intro_kicker, intro_title=base.intro_title, intro_jp=base.intro_jp,
        view=base.view,
        steps=[(0.0, 0.62, say("Langer Ball"), say("Der IV schlägt ihn lang – die 11 lässt sich fallen")),
               (0.58, 2.6, say("Verlängerung"), say("Kontakt 1: die 11 verlängert per Kopf – und dreht ab")),
               (2.5, 4.05, say("Volley"), say("Kontakt 2: die 8 spielt direkt in den Lauf der 11")),
               (4.0, 5.0, say("Ungedeckt"), say("Die 11 nimmt mit – die 8 läuft weiter, keiner geht mit")),
               (4.95, w.t_end, say("Vorlage"), say("Flach quer – die 8 trifft direkt ins lange Eck")),
               (w.t_end - 0.05, fin + 9.0, say("Sicht der 11"), say("So hat Isagi es gesehen – bevor das Tor fällt"))],
        end_t=99.0, end_lines=("", "", ""),
        dur=fin + 0.02,
        holds=[(0.3, 1.0, 0.15), (1.3, 0.9, 0.12), (2.8, 0.6, 0.1), (4.4, 0.7, 0.1),
               (round(GOAL_T + 0.08, 3), 0.5, 0.0),
               (J, 1.0, 0.0), (w.scene(4.4), 0.9, 0.08), (w.scene(4.98), 3.0, 0.0), (fin, 3.6, 0.0)],
        star=tr["ZOM"], keeper=tr["GK"],
        defenders=[(tr[k], n) for k, n in (("R6", "6"), ("R3", "3"), ("R4", "4"), ("R5", "5"), ("R2", "2"),
                                           ("R8", "8"), ("R10", "10"), ("R7", "7"), ("R11", "11"))],
        attackers=[(tr[k], n) for k, n in (("D8", "8"), ("IV4", "4"), ("IV5", "5"), ("D6", "6"), ("ST9", "9"),
                                           ("RW7", "7"), ("LW17", "17"), ("LB3", "3"), ("RB2", "2"))],
        ball=lambda t: base.ball(w(t)), ball_h=lambda t: base.ball_h(w(t)),
        fast_ball=[(FLICK_T[0], CROSS_T[1]), SHOT_T],
        goal_t=GOAL_T, goal_pos=GOAL3[:2], tor_pos=(34, 27),
        tags=[(tr["ZOM"], say("ZOM"), 0.0, 1.0, True)], under=under, over=over,
        cam_y=lambda t: base.cam_y(w(t)), hud=hud_w)
    play.goal_word = say("TOR!")
    play.intro_sub = say("ZOM mit Stürmer-Hunger")
    play.tracks = tr
    play.base_tracks = base.tracks
    play.warp = w
    play.fin_t = fin
    return play


KETTE_PLAYS["zom10b_direkt_kette"] = direkt_kette_replay
KETTE_PLAYS["zom10c_one_touch_chain"] = lambda: direkt_kette_replay("en")
