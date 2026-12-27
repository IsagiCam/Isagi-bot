"""Week of 28.12.2026 (four posts: Mon, Wed, Thu, Fri 10:00). Joni 25.12.: more complex plays – Raumdeuter runs,
space created by decoys, set pieces. Every play: >= 4 ball actions and >= 2 runs without the ball that drag a
defender away and open the space.

zom15_the_dummy        - topical: inspired by Hinshelwood's opener at Fulham (De Cuyper's dummy, 26.12.2026)
"""
import math

import cairo

import gen_plays as G
import tactics as T
from gen_plays import BLUE_L, RED_L, Z0, BallPath, register
from plays_kette import roll
from plays_week52 import vision_cam
from tactics import (CYAN, MARGIN, MUTED, W, WHITE, P, Track, draw_text, ease_in, ease_io, ease_out, ease_out_back,
                     fade, lerp, prog, pulse, sprint)


# ---------------------------------------------------------------------------------------------- shared new looks
def nearest(tracks, keys, p, t):
    best, who = 1e9, None
    for k in keys:
        q = tracks[k].pos(t)
        d = math.dist(p, q)
        if d < best:
            best, who = d, k
    return best, who


def radar_ring(ctx, c, d, a, lim=4.0):
    """New look: radar around the 11 - the ring reaches to the nearest defender, cyan once he is free."""
    if a <= 0:
        return
    x, y = P(*c)
    free = d >= lim
    rgb = CYAN if free else RED_L
    rp = max(1.2, min(d, 9.0)) * T.S
    ctx.new_path()
    ctx.arc(x, y, rp, 0, 2 * math.pi)
    ctx.set_source_rgba(*rgb, 0.10 * a)
    ctx.fill()
    for k in range(3):                                           # sweeping radar arcs
        ang = T.CLOCK[0] * 3.2 + k * 2 * math.pi / 3
        ctx.new_path()
        ctx.arc(x, y, rp, ang, ang + 0.7)
        ctx.set_line_width(4)
        ctx.set_source_rgba(*rgb, 0.9 * a)
        ctx.stroke()
    ctx.new_path()
    ctx.arc(x, y, rp, 0, 2 * math.pi)
    ctx.set_dash([6, 8], T.CLOCK[0] * 20)
    ctx.set_line_width(2)
    ctx.set_source_rgba(*rgb, 0.6 * a)
    ctx.stroke()
    ctx.set_dash([])
    draw_text(ctx, f"{d:.1f} m", x, y - rp - 12, "black", 24, rgb, a, align="center")


def make_radar_hud(star, opp_tracks, opp_keys, t0=2.6, lim=4.0):
    """HUD top right: distance from the 11 to the nearest defender, live."""
    def hud(ctx, t):
        a = fade(t, t0, t0 + 0.25)
        if a <= 0:
            return
        x1, cy = W - MARGIN, 425.0
        d, _ = nearest(opp_tracks, opp_keys, star.pos(t), t)
        free = d >= lim
        draw_text(ctx, "NEAREST DEFENDER", x1 - 300, cy - 20, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
        draw_text(ctx, f"{d:.1f} m", x1 - 300, cy + 22, "black", 40, CYAN if free else RED_L, a)
        tag = "UNMARKED" if free else "MARKED"
        T.set_font(ctx, "black", 18)
        tw = T.text_width(ctx, tag, 2.0)
        T.rr(ctx, x1 - tw - 22, cy - 8, tw + 22, 34, 17)
        ctx.set_source_rgba(*(CYAN if free else RED_L), (0.95 if free else 0.75) * a)
        ctx.fill()
        draw_text(ctx, tag, x1 - 11, cy + 15, "black", 18, T.BG, a, align="right", spacing=2.0)
    return hud


def slowmo_badge(ctx, a, speed=0.25, y=560.0):
    """New look: SLOW-MO badge while the board / POV runs slowed down."""
    if a <= 0:
        return
    txt = f"SLOW-MO  ×{speed:g}"
    T.set_font(ctx, "black", 22)
    tw = T.text_width(ctx, txt, 3.0)
    x = W / 2
    T.rr(ctx, x - tw / 2 - 22, y - 26, tw + 44, 44, 22)
    ctx.set_source_rgba(0.02, 0.05, 0.12, 0.8 * a)
    ctx.fill_preserve()
    ctx.set_line_width(2.5)
    ctx.set_source_rgba(*CYAN, 0.9 * a)
    ctx.stroke()
    ctx.new_path()
    ctx.arc(x - tw / 2 - 4, y - 4, 6, 0, 2 * math.pi)
    ctx.set_source_rgba(*RED_L, a * (0.5 + 0.5 * pulse(4.0)))
    ctx.fill()
    draw_text(ctx, txt, x + 8, y + 4, "black", 22, WHITE, a, align="center", spacing=3.0)


def ripple(ctx, c, t, t0, a=1.0, n=3):
    """Expanding rings on the board (the moment of the dummy)."""
    x, y = P(*c)
    for k in range(n):
        u = prog(t, t0 + 0.05 * k, t0 + 0.05 * k + 0.35)
        if 0 < u < 1:
            ctx.new_path()
            ctx.arc(x, y, (0.6 + 3.4 * u) * T.S, 0, 2 * math.pi)
            ctx.set_line_width(4 * (1 - u) + 1)
            ctx.set_source_rgba(*WHITE, 0.9 * (1 - u) * a)
            ctx.stroke()


# ====================================================================== 1  THE DUMMY (Monday)
@register("zom15_the_dummy")
def the_dummy():
    SCAN = (32.8, 35.8)
    ARRIVE = (35.9, 11.6)
    star = (Track((31.5, 45.0)).move(0.6, 2.6, SCAN, ease=ease_io)
            .move(2.8, 5.45, ARRIVE, ctrl=((33.6, 28.0), (35.2, 18.0)), ease=sprint)
            .move(5.55, 6.4, (35.0, 9.0), ease=ease_out))
    DUMMY_AT = (41.7, 15.5)
    tr = dict(
        star=star,
        GK1=Track((34.0, 99.6)).move(0.0, 0.38, (34.0, 98.9), ease=ease_out),
        CB4=Track((25.0, 86.0)).move(0.6, 2.4, (26.0, 80.0)),
        CB5=Track((43.0, 86.0)).move(0.6, 2.4, (42.0, 80.0)),
        RB2=Track((60.0, 72.0)).move(0.8, 4.0, (60.0, 58.0)),
        D6=Track((35.0, 72.0)).move(0.8, 4.0, (36.0, 60.0)),
        D8=Track((21.5, 61.0)).move(0.8, 4.0, (23.5, 48.0)),
        ST9=Track((36.0, 52.6)).move(1.7, 2.35, (36.8, 51.0)).move(2.6, 5.6, (40.0, 28.0), ease=ease_io),
        RW7=(Track((53.0, 50.0)).move(1.4, 3.4, (50.4, 33.4), ctrl=((52.5, 44.0), (51.0, 38.0)), ease=sprint)
             .move(3.4, 4.85, (50.8, 22.2), ease=lambda u: u).move(4.9, 5.8, (51.6, 20.8), ease=ease_out)),
        LB3=(Track((17.0, 33.0)).move(1.2, 5.1, DUMMY_AT, ctrl=((25.0, 27.0), (35.0, 20.0)), ease=ease_io)
             .move(5.3, 6.2, (43.6, 15.2), ease=ease_out)),
        LW17=Track((11.5, 36.0)).move(1.5, 5.5, (25.6, 6.4), ease=ease_io),
        R9=Track((37.0, 82.0)).move(0.4, 2.0, (36.0, 84.0)),
        R7=Track((12.0, 62.0)).move(1.0, 4.0, (14.0, 50.0)),
        R11=Track((57.0, 62.0)).move(1.0, 4.0, (56.0, 54.0)),
        R8=Track((27.5, 57.0)).move(2.2, 5.2, (28.5, 40.0)),
        R10=Track((44.0, 58.0)).move(2.2, 5.2, (45.0, 38.0)),
        R6=Track((33.5, 60.0)).move(2.5, 5.6, (30.8, 19.0), ease=ease_io),
        R5=Track((36.6, 48.4)).move(1.7, 2.35, (37.6, 47.9)).move(2.6, 5.6, (37.0, 24.5), ease=ease_io),
        R4=(Track((42.0, 40.0)).move(1.6, 3.6, (43.0, 26.0), ease=ease_io).move(3.6, 4.2, (40.2, 11.4), ease=ease_io)
            .move(4.7, 5.15, (40.9, 12.2)).move(5.2, 6.0, (41.0, 11.2))),
        R2=Track((55.5, 44.0)).move(1.6, 3.4, (54.8, 37.2), ease=ease_io).move(3.4, 4.85, (53.6, 25.4), ease=ease_io),
        R3=Track((13.0, 40.0)).move(1.5, 5.5, (22.6, 9.8), ease=ease_io),
        gk=Track((34.0, 2.6)).move(4.0, 5.0, (37.2, 3.3), ease=ease_io).move(5.0, 5.5, (36.4, 3.2)),
    )
    gk1, st9, rw7 = tr["GK1"], tr["ST9"], tr["RW7"]
    HEAD = (37.0, 50.6, 2.25)
    FLICK_TO = G.feet(rw7, 3.4, (50.8, 22.0), lead=0.6)
    A1 = G.feet(gk1, 0.4, HEAD[:2])
    CROSS_A = G.feet(rw7, 4.85, (35.7, 11.2), lead=0.6)
    MEET = G.feet(star, 5.5, CROSS_A, lead=0.55)
    FAR = (30.9, 0.0, 0.35)
    ball = BallPath([
        dict(t=(0.0, 0.4), kind="carry", track=gk1, toward=HEAD[:2]),
        dict(t=(0.4, 2.4), kind="pass", a=A1, b=HEAD, apex=15.0, ease=lambda u: u),
        dict(t=(2.4, 3.4), kind="pass", a=HEAD, b=FLICK_TO, apex=4.2, ease=lambda u: u),
        dict(t=(3.4, 4.85), kind="carry", track=rw7, toward=lambda t: rw7.pos(t + 0.3), lead=0.6),
        dict(t=(4.85, 5.5), kind="pass", a=CROSS_A, b=MEET, ease=roll(0.35)),
        dict(t=(5.5, 5.78), kind="shot", a=MEET, b=FAR, net=(30.7, -1.5, 0.3)),
    ])
    t_dummy = 4.85
    while ball(t_dummy)[0] > DUMMY_AT[0] and t_dummy < 5.5:      # when the cross passes the 3
        t_dummy += 0.005
    t_dummy = round(t_dummy, 3)
    OPP = ["R9", "R7", "R11", "R8", "R10", "R6", "R5", "R4", "R2", "R3", "gk"]

    def space_zone_a(t):
        return fade(t, 4.55, 4.75, 5.45, 5.6)

    def under(ctx, t):
        a = space_zone_a(t)
        if a > 0:                                                # the space the decoy opens at the penalty spot
            c = P(35.4, 12.4)
            rp = (2.0 + 1.6 * ease_io(prog(t, 4.55, 5.0))) * T.S
            g = cairo.RadialGradient(c[0], c[1], rp * 0.15, c[0], c[1], rp)
            g.add_color_stop_rgba(0, *CYAN, 0.32 * a)
            g.add_color_stop_rgba(1, *CYAN, 0.05 * a)
            ctx.new_path()
            ctx.arc(c[0], c[1], rp, 0, 2 * math.pi)
            ctx.set_source(g)
            ctx.fill()

    def over(ctx, t):
        a = fade(t, 2.75, 3.0, 5.6, 5.8)
        if a > 0:
            d, _ = nearest(tr, OPP, star.pos(t), t)
            radar_ring(ctx, star.pos(t), d, a)
        ripple(ctx, DUMMY_AT, t, t_dummy)
        slowmo_badge(ctx, fade(t, 5.1, 5.14, 5.36, 5.42))

    sp = dict(
        name="zom15_the_dummy", kicker="CAM SKILLS · SPECIAL", title="THE DUMMY",
        intro_title=["THE", "DUMMY"], intro_jp="囮", view=(19.0, 35.0, 595.2, 45.6),
        cam_y=[(0.0, 58.0), (0.5, 58.0), (2.3, 31.0), (3.4, 14.0), (4.7, 0.5)],
        tracks=tr, ball=ball,
        attackers=[("GK1", "1"), ("CB4", "4"), ("CB5", "5"), ("RB2", "2"), ("D6", "6"), ("D8", "8"), ("ST9", "9"),
                   ("RW7", "7"), ("LB3", "3"), ("LW17", "17")],
        defenders=[("R9", "9"), ("R7", "7"), ("R11", "11"), ("R8", "8"), ("R10", "10"), ("R6", "6"), ("R5", "5"),
                   ("R4", "4"), ("R2", "2"), ("R3", "3")],
        steps=[(0.0, 2.4, "Long ball", "The keeper goes long – the 9 attacks it"),
               (2.35, 3.45, "Flick-on", "The 9 heads it into the 7's run"),
               (3.4, 4.9, "Decoy", "The 3 runs at the near post and drags the 4"),
               (4.85, 5.55, "Dummy", "The 3 lets the cross run through his legs"),
               (5.5, 8.0, "Finish", "The 11 arrives unmarked – first time, far corner")],
        board_holds=[(0.38, 0.6, 0.1), (2.38, 0.7, 0.1), (4.8, 0.8, 0.1), (5.12, 1.0, 0.1, 0.25)],
        pov_holds=[(5.12, 1.0, 0.1, 0.25)],
        t_replay=2.3, t_stop=4.78, t_ins=4.82, tor_pos=(34, 27),
        fast=[(0.4, 2.4), (4.85, 5.5), (5.5, 5.78)],
        labels=[dict(text="long ball", at=(37.4, 97.6), show=(0.2, 0.38, 0.95, 1.1)),
                dict(text="flick-on", at=(39.6, 52.8), show=(2.2, 2.38, 3.0, 3.15)),
                dict(text="in behind", at=(55.6, 40.5), show=(2.6, 2.8, 3.5, 3.65), rgb=BLUE_L),
                dict(text="DECOY – drags the 4", at=(44.6, 18.4), show=(4.3, 4.45, 5.3, 5.45), rgb=BLUE_L),
                dict(text="SPACE OPENS", at=(31.0, 14.4), show=(4.6, 4.75, 5.4, 5.55), rgb=CYAN, align="right"),
                dict(text="DUMMY!", at=(44.4, 14.2), show=(t_dummy - 0.02, t_dummy + 0.04, 5.9, 6.0), size=34),
                dict(text="unmarked", at=(31.4, 9.8), show=(5.45, 5.55, 6.2, 6.35), rgb=CYAN, align="right")],
        runs=[dict(pts=((53.0, 50.0), (52.5, 44.0), (51.0, 38.0), (50.4, 33.4)), reveal=(1.3, 1.45), run=(1.4, 3.4),
                   show=(1.3, 1.45, 3.4, 3.55), rgb=BLUE_L),
              dict(pts=((17.0, 33.0), (25.0, 27.0), (35.0, 20.0), DUMMY_AT), reveal=(1.1, 1.25), run=(1.2, 5.1),
                   show=(1.1, 1.25, 5.1, 5.25), rgb=BLUE_L),
              dict(pts=(SCAN, (33.6, 28.0), (35.2, 18.0), ARRIVE), reveal=(2.65, 2.8), run=(2.8, 5.45),
                   show=(2.65, 2.8, 5.45, 5.6))],
        marks=[dict(a=(43.0, 26.0), b=(41.4, 13.4), show=(3.5, 3.65, 5.1, 5.25))],
        under=under, over=over, hud=make_radar_hud(star, tr, OPP),
        kicks=[("GK1", 0.4, HEAD[:2]), ("RW7", 4.85, MEET)],
        dive=1.0,
        hook=dict(t=5.08, lines=["THE BEST TOUCH", "WAS NO TOUCH."]),
        pov_sub="How Isagi read the dummy",
    )

    def pov_air(ctx, cam, t, k, S1, seen):
        for j in range(3):                                       # ripple on the grass at the 3's feet
            u = prog(t, t_dummy + 0.04 * j, t_dummy + 0.04 * j + 0.3)
            if 0 < u < 1:
                G.V.ground_ring(ctx, cam, tr["LB3"].pos(t), 0.4 + 2.2 * u, 0.08, (1, 1, 1, 0.9 * (1 - u) * k),
                                flat=False)

    def pov_screen(ctx, cam, t, t_out):
        slowmo_badge(ctx, fade(t, 5.1, 5.14, 5.36, 5.42), y=600.0)

    sp["pov"] = dict(
        look=[(2.3, "ball", 2.0), (2.55, "ball", 1.0), (2.8, (36.0, 12.0, 0.0), -2.0), (3.3, (36.0, 12.0, 0.0), -2.0),
              (3.6, "RW7", -3.0), (4.6, "RW7", -4.0), (4.74, (42.0, 13.0, 0.0), -5.0), (4.84, (42.0, 13.0, 0.0), -5.0),
              (5.0, "ball", -1.0), (5.3, "ball", -3.0), (5.48, "ball", -11.0), (5.6, (30.9, 0.0, 0.8), -3.0),
              (6.4, (30.9, 0.0, 0.8), -3.0)],
        fov=[(2.3, 56.0), (2.8, 60.0), (4.7, 62.0), (4.78, 70.0), (4.86, 62.0), (5.2, 54.0), (5.5, 50.0),
             (5.8, 48.0)],
        shakes=[(2.4, 6.0, 0.2), (5.5, 16.0, 0.3), (5.7, 20.0, 0.45)],
        labels=[dict(at="ST9", text="THE 9", show=(2.3, 2.4, 2.65, 2.8)),
                dict(at="LB3", text="DECOY", stop=True, out=4.95, rgb=BLUE_L, size=34, spacing=4),
                dict(at="R4", z=2.2, text="DRAGGED", stop=True, out=4.95, rgb=RED_L, size=28),
                dict(at=(35.4, 12.4), z=0.9, text="SPACE", stop=True, out=4.95, rgb=CYAN, size=44, spacing=6),
                dict(at="LB3", z=1.25, text="DUMMY!", show=(t_dummy - 0.02, t_dummy + 0.03, 5.45, 5.55), size=40,
                     spacing=4)],
        zones=[dict(quad=[(32.6, 9.6), (38.4, 9.6), (38.6, 15.2), (32.4, 15.2)], stop=True, out=4.97)],
        lines=[dict(a=lambda t: ball(t)[:2], b=MEET, stop=True, out=4.97),
               dict(a=lambda t: ball(t)[:2], b=MEET, show=(4.86, 4.9, 5.4, 5.5))],
        rings=[dict(at=MEET, stop=True, out=4.97), dict(at=MEET, show=(4.86, 4.9, 5.45, 5.55))],
        impacts=[dict(t=2.4, at=HEAD, sfx="ゴンッ", size=0.45, sfx_pos=(320, 1380)),
                 dict(t=4.85, at=(*CROSS_A, Z0), sfx="シュッ", size=0.45, sfx_pos=(700, 990)),
                 dict(t=t_dummy, at=(*DUMMY_AT, Z0), sfx="スッ", size=0.55, sfx_pos=(250, 1120)),
                 dict(t=5.5, at=(*MEET, Z0), sfx="ドンッ", sfx_pos=(600, 1320), size=0.9)],
        legs=[dict(t=5.5, at=(*MEET, Z0), side=1, follow=(-160, -300))],
        highlight=["LB3", "R4"], focus=(35.4, 12.0, 0.3),
        air=pov_air, screen=pov_screen,
        vision=vision_cam((33.6, 31.0, 8.0), (38.4, 10.0, 0.0), fov=54.0, t=4.82, miss=(*MEET, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_zone(ctx, cam, [(32.6, 9.6), (38.4, 9.6), (38.6, 15.2), (32.4, 15.2)], 1.0),
            G.V.ground_path(ctx, cam, [CROSS_A, MEET], 0.12, (*CYAN, 0.95), dash=(0.7, 0.45), flat=False,
                            min_px=4)),
    )
    return sp



# ====================================================================== 2  THE FALSE NINE (Wednesday)
CONE_HALF = math.radians(27.0)


def cone_dir(tracks, k, ball, t):
    d = tracks[k].pos(t)
    b = ball(t)
    return math.atan2(b[0] - d[0], -(b[1] - d[1]))             # 0 = looking at their own goal side (-y)


def sees(tracks, k, ball, t, p, rng=26.0):
    d = tracks[k].pos(t)
    v = (p[0] - d[0], p[1] - d[1])
    if math.hypot(*v) > rng:
        return False
    ang = math.atan2(v[0], -v[1])
    diff = (ang - cone_dir(tracks, k, ball, t) + math.pi) % (2 * math.pi) - math.pi
    return abs(diff) < CONE_HALF


def vision_cone(ctx, tracks, k, ball, t, a, rgb=RED_L, length=17.0):
    """New look: what each defender can see - a cone toward the ball. Outside it is his blind side."""
    if a <= 0:
        return
    d = tracks[k].pos(t)
    yaw = cone_dir(tracks, k, ball, t)
    c = P(*d)
    L = length * T.S
    g = cairo.RadialGradient(c[0], c[1], 0, c[0], c[1], L)
    g.add_color_stop_rgba(0, *rgb, 0.30 * a)
    g.add_color_stop_rgba(1, *rgb, 0.0)
    ctx.new_path()
    ctx.move_to(*c)
    for i in range(13):
        ang = yaw - CONE_HALF + 2 * CONE_HALF * i / 12
        ctx.line_to(c[0] + L * math.sin(ang), c[1] - L * math.cos(ang))
    ctx.close_path()
    ctx.set_source(g)
    ctx.fill()
    for s_ in (-1, 1):
        ang = yaw + s_ * CONE_HALF
        ctx.move_to(*c)
        ctx.line_to(c[0] + L * 0.8 * math.sin(ang), c[1] - L * 0.8 * math.cos(ang))
    ctx.set_line_width(1.6)
    ctx.set_source_rgba(*rgb, 0.45 * a)
    ctx.stroke()


def gap_meter(ctx, left, right, y, a, label="GAP"):
    """New look: the gap in the back line, measured live."""
    if a <= 0:
        return
    x0, py = P(left[0] + 1.2, y)
    x1, _ = P(right[0] - 1.2, y)
    if x1 - x0 < 20:
        return
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x0, py)
    ctx.line_to(x1, py)
    ctx.set_line_width(4)
    ctx.set_source_rgba(*CYAN, 0.95 * a)
    ctx.stroke()
    for x in (x0, x1):
        ctx.move_to(x, py - 14)
        ctx.line_to(x, py + 14)
    ctx.set_line_width(4)
    ctx.stroke()
    w_m = abs(right[0] - left[0])
    T.set_font(ctx, "black", 24)
    txt = f"{label}  {w_m:.0f} m"
    tw = T.text_width(ctx, txt, 2.0)
    cx = (x0 + x1) / 2
    T.rr(ctx, cx - tw / 2 - 14, py - 46, tw + 28, 36, 18)
    ctx.set_source_rgba(0.02, 0.05, 0.12, 0.85 * a)
    ctx.fill()
    draw_text(ctx, txt, cx, py - 20, "black", 24, CYAN, a, align="center", spacing=2.0)


def make_eyes_hud(star, tracks, keys, ball, t0=0.4):
    """HUD top right: how many defenders can see the 11 right now."""
    def hud(ctx, t):
        a = fade(t, t0, t0 + 0.25)
        if a <= 0:
            return
        x1, cy = W - MARGIN, 425.0
        n = sum(1 for k in keys if sees(tracks, k, ball, t, star.pos(t)))
        draw_text(ctx, "EYES ON THE 11", x1 - 300, cy - 20, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
        draw_text(ctx, f"{n}", x1 - 300, cy + 22, "black", 40, RED_L if n else CYAN, a)
        tag = "INVISIBLE" if n == 0 else "SEEN"
        T.set_font(ctx, "black", 18)
        tw = T.text_width(ctx, tag, 2.0)
        T.rr(ctx, x1 - tw - 22, cy - 8, tw + 22, 34, 17)
        ctx.set_source_rgba(*(CYAN if n == 0 else RED_L), 0.9 * a)
        ctx.fill()
        draw_text(ctx, tag, x1 - 11, cy + 15, "black", 18, T.BG, a, align="right", spacing=2.0)
    return hud


@register("zom16_false_nine")
def false_nine():
    START11 = (46.5, 33.0)
    SHOULDER = (45.2, 31.8)
    RUN_TO = (37.4, 20.8)
    star = (Track(START11).move(1.0, 2.2, SHOULDER, ease=ease_io)
            .move(2.2, 3.65, RUN_TO, ctrl=((42.6, 28.4), (39.6, 24.6)), ease=sprint)
            .move(3.65, 4.4, (36.2, 14.4), ease=lambda u: u)
            .move(4.45, 5.2, (35.4, 12.2), ease=ease_out))
    tr = dict(
        star=star,
        D6=Track((30.0, 56.0)).move(0.6, 2.2, (31.0, 47.2), ease=ease_io).move(2.4, 4.4, (32.0, 41.0)),
        D8=Track((40.4, 51.6)).move(0.5, 1.4, (39.4, 49.8)).move(1.6, 3.6, (40.0, 44.0)),
        ST9=Track((35.0, 31.0)).move(0.3, 1.5, (36.2, 42.0), ease=ease_io).move(1.6, 1.85, (36.4, 42.6))
                               .move(2.6, 4.4, (32.4, 31.0), ease=ease_io),
        RW7=Track((59.5, 33.5)).move(0.5, 2.5, (59.8, 31.5)).move(3.0, 4.4, (57.5, 22.0)),
        LW17=Track((9.0, 33.0)).move(0.5, 2.5, (9.2, 31.0)).move(3.0, 4.4, (14.0, 18.0)),
        LB3=Track((12.0, 58.0)).move(0.5, 3.5, (13.0, 50.0)),
        RB2=Track((57.0, 60.0)).move(0.5, 3.5, (58.0, 50.0)),
        CB4=Track((25.0, 72.0)).move(0.5, 3.5, (26.0, 66.0)),
        CB5=Track((43.0, 72.0)).move(0.5, 3.5, (42.0, 66.0)),
        R3=Track((14.5, 31.0)).move(0.5, 2.5, (14.0, 30.0)).move(3.0, 4.4, (18.0, 19.0)),
        R4=Track((27.0, 31.0)).move(0.5, 2.0, (27.6, 30.4)).move(2.6, 4.4, (32.4, 18.0), ease=ease_in),
        R5=(Track((39.0, 31.0)).move(0.35, 1.6, (37.8, 38.8), ease=ease_io).move(1.6, 2.35, (37.6, 39.0))
            .move(2.4, 4.4, (40.2, 24.0), ease=ease_in)),
        R2=Track((53.5, 31.5)).move(0.5, 2.6, (54.2, 31.0)).move(2.8, 4.4, (49.6, 24.0), ease=ease_in),
        R6=Track((29.5, 41.5)).move(0.8, 2.3, (29.6, 43.0)).move(2.5, 4.4, (27.6, 36.0)),
        R8=Track((43.5, 42.5)).move(0.4, 1.6, (42.6, 45.2)).move(2.2, 4.4, (42.0, 34.0)),
        R10=Track((21.0, 45.0)).move(0.5, 3.0, (23.0, 44.0)),
        R7=Track((14.0, 50.0)).move(0.5, 3.0, (15.0, 47.0)),
        R11=Track((55.0, 52.0)).move(0.5, 3.0, (54.0, 48.0)),
        R9=Track((34.0, 62.0)).move(0.5, 3.0, (35.0, 60.0)),
        gk=Track((34.0, 2.8)).move(3.6, 4.4, (35.4, 7.0), ease=ease_io),
    )
    d6, d8, st9 = tr["D6"], tr["D8"], tr["ST9"]
    A1 = G.feet(d6, 0.0, d8.pos(0.5))
    B1 = G.feet(d8, 0.5, d6.pos(0.0))
    A2 = G.feet(d8, 1.4, st9.pos(1.85))
    B2 = G.feet(st9, 1.85, d8.pos(1.4))
    A3 = B2
    B3 = G.feet(d6, 2.25, st9.pos(1.85))
    A4 = B3
    B4 = G.feet(star, 3.65, (36.2, 14.4), lead=0.7)
    SHOT_FROM = G.feet(star, 4.4, (31.0, 0.0), lead=0.6)
    FAR = (31.0, 0.0, 0.5)
    ball = BallPath([
        dict(t=(0.0, 0.5), kind="pass", a=A1, b=B1),
        dict(t=(0.5, 1.4), kind="carry", track=d8, toward=lambda t: st9.pos(t), lead=0.6),
        dict(t=(1.4, 1.85), kind="pass", a=A2, b=B2),
        dict(t=(1.85, 2.25), kind="pass", a=A3, b=B3, ease=roll(0.4)),
        dict(t=(2.25, 3.65), kind="pass", a=A4, b=B4, ease=roll(0.5)),
        dict(t=(3.65, 4.4), kind="carry", track=star, toward=lambda t: star.pos(t + 0.3), lead=0.7),
        dict(t=(4.4, 4.66), kind="shot", a=SHOT_FROM, b=FAR, net=(30.8, -1.5, 0.45)),
    ])
    LINE = ["R4", "R5", "R2"]
    DEF_ALL = ["R3", "R4", "R5", "R2", "R6", "R8", "R10", "R7", "R11", "R9"]

    def under(ctx, t):
        a = fade(t, 0.4, 0.7, 3.4, 3.7)
        for k in ("R3", "R4", "R5", "R2"):
            vision_cone(ctx, tr, k, ball, t, a * (1.25 if k == "R5" else 0.85))

    def over(ctx, t):
        a = fade(t, 0.5, 0.8, 3.3, 3.55)
        if a > 0:
            r4, r5, r2 = tr["R4"].pos(t), tr["R5"].pos(t), tr["R2"].pos(t)
            line_y = (r4[1] + r2[1]) / 2
            out = min(1.0, max(0.0, (abs(r5[1] - line_y) - 1.5) / 3.5))
            left = (lerp(r5[0], r4[0], out), line_y)
            gap_meter(ctx, left, (r2[0], line_y), line_y + 0.4, a)

    sp = dict(
        name="zom16_false_nine", kicker="CAM SKILLS · SPECIAL", title="THE FALSE NINE",
        intro_title=["THE FALSE", "NINE"], intro_jp="偽9", view=(19.0, 35.0, 595.2, 45.6),
        cam_y=[(0.0, 17.0), (1.6, 17.0), (2.8, 6.0), (3.6, 0.5)],
        tracks=tr, ball=ball,
        attackers=[("D6", "6"), ("D8", "8"), ("ST9", "9"), ("RW7", "7"), ("LW17", "17"), ("LB3", "3"), ("RB2", "2"),
                   ("CB4", "4"), ("CB5", "5")],
        defenders=[("R3", "3"), ("R4", "4"), ("R5", "5"), ("R2", "2"), ("R6", "6"), ("R8", "8"), ("R10", "10"),
                   ("R7", "7"), ("R11", "11"), ("R9", "9")],
        steps=[(0.0, 1.45, "Drop", "The 9 drops deep – the 5 follows him"),
               (1.4, 2.3, "Bounce", "The 8 plays into the 9, the 9 lays it off"),
               (2.25, 3.7, "Blind side", "The 11 runs behind the 5 into the hole"),
               (3.65, 6.0, "Finish", "First touch – far corner")],
        board_holds=[(0.9, 0.8, 0.1), (1.86, 0.8, 0.1), (2.3, 0.7, 0.1)],
        t_replay=1.4, t_stop=2.05, t_ins=2.1, tor_pos=(34, 27),
        fast=[(2.25, 3.65), (4.4, 4.66)],
        labels=[dict(text="the 9 drops", at=(33.2, 40.6), show=(0.6, 0.75, 1.6, 1.75), rgb=BLUE_L, align="right"),
                dict(text="DRAGS THE 5", at=(41.2, 37.6), show=(1.0, 1.15, 2.1, 2.25), rgb=RED_L),
                dict(text="BLIND SIDE", at=(49.8, 36.0), show=(0.75, 0.88, 2.0, 2.15), rgb=CYAN),
                dict(text="the 7 pins the 2", at=(57.6, 27.8), show=(1.2, 1.35, 2.6, 2.75), rgb=BLUE_L,
                     align="right"),
                dict(text="third man", at=(28.4, 48.6), show=(1.95, 2.05, 2.8, 2.95), align="right"),
                dict(text="first touch", at=(39.6, 14.2), show=(3.65, 3.75, 4.4, 4.55), rgb=CYAN)],
        runs=[dict(pts=((35.0, 31.0), (35.4, 35.0), (35.9, 39.0), (36.2, 42.0)), reveal=(0.25, 0.4), run=(0.3, 1.5),
                   show=(0.25, 0.4, 1.5, 1.65), rgb=BLUE_L),
              dict(pts=(SHOULDER, (42.6, 28.4), (39.6, 24.6), RUN_TO), reveal=(2.05, 2.2), run=(2.2, 3.65),
                   show=(2.05, 2.2, 3.65, 3.8))],
        marks=[dict(a=(39.0, 31.6), b=(37.9, 38.2), show=(0.5, 0.65, 1.5, 1.65))],
        under=under, over=over, hud=make_eyes_hud(star, tr, ["R3", "R4", "R5", "R2"], ball),
        kicks=[("D6", 0.0, B1), ("D8", 1.4, B2), ("ST9", 1.85, B3), ("D6", 2.25, B4)],
        dive=1.0,
        hook=dict(t=3.95, lines=["THE 9 LEFT.", "THE 11 ARRIVED."]),
        pov_sub="How Isagi used the hole",
    )
    sp["pov"] = dict(
        look=[(1.4, "ball", 0.0), (1.8, "ST9", -2.0), (1.92, (38.6, 25.0, 0.0), -2.0), (2.15, (38.6, 25.0, 0.0), -2.0),
              (2.3, "ball", -2.0), (2.7, "ball", -4.0), (3.1, (37.0, 14.0, 0.0), -3.0), (3.5, "ball", -10.0),
              (3.7, "ball", -12.0), (3.9, "gk", -5.0), (4.35, "gk", -6.0), (4.5, FAR, -3.0), (5.2, FAR, -3.0)],
        fov=[(1.4, 56.0), (1.9, 62.0), (2.05, 72.0), (2.15, 62.0), (3.6, 56.0), (4.3, 52.0), (4.6, 48.0)],
        shakes=[(3.65, 7.0, 0.22), (4.4, 15.0, 0.3), (4.6, 20.0, 0.45)],
        labels=[dict(at="ST9", text="THE 9", show=(1.4, 1.5, 1.8, 1.9)),
                dict(at=(38.4, 24.0), z=1.1, text="THE HOLE", stop=True, out=2.25, rgb=CYAN, size=42, spacing=5),
                dict(at=(38.4, 24.0), z=0.2, text="26 m WIDE", stop=True, out=2.25, rgb=WHITE, size=24)],
        zones=[dict(quad=[(33.0, 29.0), (46.0, 29.0), (43.0, 19.0), (34.4, 19.0)], stop=True, out=2.27)],
        runs=[dict(pts=(SHOULDER, (42.6, 28.4), (39.6, 24.6), RUN_TO), stop=True, out=2.27)],
        rings=[dict(at=RUN_TO, stop=True, out=2.27), dict(at=B4, show=(2.3, 2.4, 3.6, 3.7))],
        lines=[dict(a=lambda t: ball(t)[:2], b=B4, show=(2.3, 2.4, 3.55, 3.65))],
        impacts=[dict(t=1.85, at=(*B2, Z0), sfx="トンッ", size=0.4, sfx_pos=(300, 1380)),
                 dict(t=3.65, at=(*B4, Z0), sfx="ピタッ", size=0.45, sfx_pos=(760, 1380)),
                 dict(t=4.4, at=(*SHOT_FROM, Z0), sfx="ドンッ", sfx_pos=(600, 1320), size=0.9)],
        legs=[dict(t=4.4, at=(*SHOT_FROM, Z0), side=1, follow=(-160, -320))],
        highlight=["ST9", "R5"], focus=(38.4, 24.0, 0.3),
        vision=vision_cam((45.0, 41.0, 8.0), (36.6, 18.0, 0.0), fov=54.0, t=2.1, miss=(*RUN_TO, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_zone(ctx, cam, [(33.0, 29.0), (46.0, 29.0), (43.0, 19.0), (34.4, 19.0)], 1.0),
            G.V.ground_path(ctx, cam, G.bez_pts((SHOULDER, (42.6, 28.4), (39.6, 24.6), RUN_TO), 0.0, 1.0, 24),
                            0.14, (*CYAN, 0.95), dash=(0.9, 0.6), flat=False, min_px=4)),
    )
    return sp



# ====================================================================== 3  THE SHORT CORNER (Thursday)
def block_mark(ctx, a_pos, b_pos, t, t_hit, a=1.0):
    """New look: a block / screen - a bar between the blocker and the defender, with an impact flash."""
    if a <= 0:
        return
    pa, pb = P(*a_pos), P(*b_pos)
    mx, my = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
    ang = math.atan2(pb[1] - pa[1], pb[0] - pa[0]) + math.pi / 2
    L = 34.0
    dx, dy = L * math.cos(ang), L * math.sin(ang)
    hit = prog(t, t_hit, t_hit + 0.25)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(mx - dx, my - dy)
    ctx.line_to(mx + dx, my + dy)
    ctx.set_line_width(14)
    ctx.set_source_rgba(*T.BG, 0.7 * a)
    ctx.stroke_preserve()
    ctx.set_line_width(9)
    ctx.set_source_rgba(*BLUE_L, a)
    ctx.stroke()
    if 0 < hit < 1:
        for k in range(8):
            ang2 = k * math.pi / 4
            r0, r1 = 10 + 30 * hit, 22 + 46 * hit
            ctx.move_to(mx + r0 * math.cos(ang2), my + r0 * math.sin(ang2))
            ctx.line_to(mx + r1 * math.cos(ang2), my + r1 * math.sin(ang2))
        ctx.set_line_width(4)
        ctx.set_source_rgba(1, 1, 1, (1 - hit) * a)
        ctx.stroke()
    draw_text(ctx, "BLOCK", mx, my - 26, "black", 22, WHITE, a, align="center", spacing=3.0)


def zone_box(ctx, cx, a, label, w=5.6, y0=0.0, y1=5.5, rgb=RED_L):
    """New look: zonal marking - the strip each zonal defender guards in the six-yard box."""
    if a <= 0:
        return
    x0, py0 = P(cx - w / 2, y0)
    x1, py1 = P(cx + w / 2, y1)
    ctx.rectangle(x0, py0, x1 - x0, py1 - py0)
    ctx.set_source_rgba(*rgb, 0.16 * a)
    ctx.fill_preserve()
    ctx.set_dash([7, 6])
    ctx.set_line_width(2)
    ctx.set_source_rgba(*rgb, 0.7 * a)
    ctx.stroke()
    ctx.set_dash([])
    draw_text(ctx, label, (x0 + x1) / 2, py1 + 22, "bold", 16, RED_L, 0.9 * a, align="center", spacing=2.0)


def signal_icon(ctx, p, t, t0, a=1.0):
    """The corner taker's start signal: raised arm + SIGNAL pill."""
    if a <= 0:
        return
    x, y = P(*p)
    up = ease_out_back(prog(t, t0, t0 + 0.25))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x - 4, y - 24)
    ctx.line_to(x - 4 - 6 * up, y - 24 - 34 * up)
    ctx.set_line_width(7)
    ctx.set_source_rgba(*WHITE, a)
    ctx.stroke()
    ctx.new_path()
    ctx.arc(x - 4 - 6 * up, y - 28 - 36 * up, 6, 0, 2 * math.pi)
    ctx.fill()
    T.set_font(ctx, "black", 18)
    tw = T.text_width(ctx, "SIGNAL", 2.5)
    bx, by = x - 30 - tw, y + 58
    T.rr(ctx, bx - 12, by - 22, tw + 24, 32, 16)
    ctx.set_source_rgba(*CYAN, 0.95 * a)
    ctx.fill()
    draw_text(ctx, "SIGNAL", bx, by + 1, "black", 18, T.BG, a, spacing=2.5)


def make_routine_hud(t_count=(0.3, 1.5), name="SHORT CORNER"):
    """HUD top right: the routine call - countdown 3-2-1-GO, then the routine's name."""
    c0, c1 = t_count

    def hud(ctx, t):
        a = fade(t, 0.1, 0.3)
        if a <= 0:
            return
        x1, cy = W - MARGIN, 425.0
        draw_text(ctx, "ROUTINE", x1 - 300, cy - 20, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
        if t < c1:
            k = int((t - c0) / ((c1 - c0) / 3)) if t >= c0 else -1
            word = ["3", "2", "1"][k] if 0 <= k <= 2 else ""
            if word:
                tk = c0 + k * (c1 - c0) / 3
                pop = 1 - prog(t, tk, tk + 0.18)
                draw_text(ctx, word, x1 - 300, cy + 22, "black", 40 + 16 * pop, WHITE, a)
        else:
            pop = 1 - prog(t, c1, c1 + 0.2)
            draw_text(ctx, "GO", x1 - 300, cy + 22, "black", 40 + 16 * pop, CYAN, a)
            draw_text(ctx, name, x1, cy + 22, "black", 24, CYAN, a * prog(t, c1, c1 + 0.25), align="right",
                      spacing=2.0)
    return hud


@register("zom17_short_corner")
def short_corner():
    EDGE = (37.4, 22.4)
    HEAD_AT = (35.0, 12.0)
    star = (Track(EDGE).move(0.3, 2.4, (37.8, 22.8))
            .move(2.6, 3.85, HEAD_AT, ctrl=((37.0, 19.0), (35.8, 15.0)), ease=sprint)
            .move(3.9, 4.8, (34.4, 9.8), ease=ease_out))
    BLOCK_AT = (39.6, 15.6)
    tr = dict(
        star=star,
        RW7=(Track((67.4, 0.7)).move(1.85, 2.85, (62.8, 10.2), ctrl=((67.4, 4.6), (66.0, 8.6)), ease=ease_io)
             .move(2.95, 3.6, (62.0, 11.0))),
        D8=Track((61.6, 9.8)).move(1.5, 2.0, (63.4, 5.0), ease=ease_io).move(2.05, 2.5, (62.8, 5.4)),
        ST9=Track((35.6, 10.4)).move(1.5, 2.4, (40.8, 5.2), ease=ease_io),
        CB5=Track((41.6, 12.6)).move(1.6, 2.5, (44.2, 7.6), ease=ease_io),
        CB4=Track((29.6, 11.4)).move(1.6, 2.6, (29.0, 10.6)),
        LW17=Track((23.6, 9.6)).move(1.6, 3.0, (22.8, 7.4)),
        D6=Track((44.8, 15.2)).move(2.2, 2.9, BLOCK_AT, ease=ease_io),
        RB2=Track((58.0, 30.0)).move(1.5, 3.5, (57.0, 27.0)),
        LB3=Track((14.0, 32.0)).move(1.5, 3.5, (16.0, 30.0)),
        D4=Track((34.0, 44.0)).move(1.5, 3.5, (34.0, 42.0)),
        Z1=Track((38.4, 2.6)).move(1.8, 2.6, (39.6, 2.6)),
        Z2=Track((33.6, 4.4)).move(1.8, 2.7, (36.6, 4.0), ease=ease_io),
        Z3=Track((29.8, 2.8)).move(1.8, 2.8, (30.4, 2.6)),
        R5=Track((33.0, 9.0)).move(1.6, 2.5, (37.4, 7.2), ease=ease_io),
        R6=Track((42.8, 9.2)).move(1.65, 2.55, (46.2, 4.8), ease=ease_io),
        R4=Track((29.4, 8.4)).move(1.6, 2.6, (28.6, 7.6)),
        R3=Track((25.6, 5.6)).move(1.6, 3.0, (25.4, 4.2)),
        R8=Track((40.4, 19.0)).move(2.9, 3.1, (40.3, 18.6), ease=ease_out).move(3.15, 3.5, (40.6, 18.8)),
        R2=Track((58.6, 9.0)).move(2.0, 2.6, (60.0, 7.2), ease=ease_io).move(2.7, 3.4, (59.4, 9.0)),
        R10=Track((48.0, 17.0)).move(2.0, 3.2, (53.4, 14.6), ease=ease_io),
        gk=Track((34.0, 1.2)).move(1.8, 3.0, (35.2, 0.9), ease=ease_io),
    )
    rw7, d8 = tr["RW7"], tr["D8"]
    CORNER = (67.2, 1.0)
    SHORT_B = G.feet(d8, 2.05, CORNER, lead=0.55)
    BACK_A = G.feet(d8, 2.5, rw7.pos(2.85), lead=0.6)
    BACK_B = G.feet(rw7, 2.85, d8.pos(2.5), lead=0.6)
    CROSS_A = G.feet(rw7, 2.95, HEAD_AT, lead=0.6)
    HEAD = (*HEAD_AT, 2.0)
    TARGET = (32.6, 0.0, 1.6)
    ball = BallPath([
        dict(t=(0.0, 1.8), kind="carry", track=rw7, toward=(60.0, 6.0), lead=0.45),
        dict(t=(1.8, 2.05), kind="pass", a=CORNER, b=SHORT_B, ease=roll(0.4)),
        dict(t=(2.05, 2.5), kind="carry", track=d8, toward=lambda t: rw7.pos(t), lead=0.55),
        dict(t=(2.5, 2.85), kind="pass", a=BACK_A, b=BACK_B, ease=roll(0.4)),
        dict(t=(2.85, 2.95), kind="carry", track=rw7, toward=HEAD_AT, lead=0.6),
        dict(t=(2.95, 3.85), kind="pass", a=CROSS_A, b=HEAD, apex=4.2, ease=lambda u: u),
        dict(t=(3.85, 4.15), kind="shot", a=HEAD, b=TARGET, net=(32.4, -1.5, 1.3)),
    ])
    ZONES = [("Z1", "NEAR"), ("Z2", "MIDDLE"), ("Z3", "FAR")]

    def under(ctx, t):
        a = fade(t, 0.2, 0.45, 3.9, 4.1)
        for k, lab in ZONES:
            zone_box(ctx, tr[k].pos(t)[0], a, lab)
        sa = fade(t, 2.45, 2.65, 3.85, 4.0)
        if sa > 0:                                               # the space at the penalty spot the decoys empty
            c = P(*HEAD_AT)
            rp = (1.8 + 1.4 * ease_io(prog(t, 2.45, 3.0))) * T.S
            g = cairo.RadialGradient(c[0], c[1], rp * 0.15, c[0], c[1], rp)
            g.add_color_stop_rgba(0, *CYAN, 0.34 * sa)
            g.add_color_stop_rgba(1, *CYAN, 0.05 * sa)
            ctx.new_path()
            ctx.arc(c[0], c[1], rp, 0, 2 * math.pi)
            ctx.set_source(g)
            ctx.fill()

    def over(ctx, t):
        signal_icon(ctx, tr["RW7"].pos(t), t, 0.3, fade(t, 0.3, 0.4, 1.6, 1.8))
        block_mark(ctx, tr["D6"].pos(t), tr["R8"].pos(t), t, 3.05, fade(t, 2.95, 3.05, 3.9, 4.05))

    sp = dict(
        name="zom17_short_corner", kicker="CAM SKILLS · SET PIECE", title="THE SHORT CORNER",
        intro_title=["SHORT", "CORNER"], intro_jp="角", view=(22.0, 44.0, 613.0, 39.4),
        cam_y=[(0.0, -1.5), (5.0, -1.5)],
        tracks=tr, ball=ball,
        attackers=[("RW7", "7"), ("D8", "8"), ("ST9", "9"), ("CB5", "5"), ("CB4", "4"), ("LW17", "17"), ("D6", "6"),
                   ("RB2", "2"), ("LB3", "3"), ("D4", "14")],
        defenders=[("Z1", "7"), ("Z2", "11"), ("Z3", "9"), ("R5", "5"), ("R6", "6"), ("R4", "4"), ("R3", "3"),
                   ("R8", "8"), ("R2", "2"), ("R10", "10")],
        steps=[(0.0, 1.55, "Signal", "The 7 raises his arm – everyone knows the routine"),
               (1.5, 2.5, "Decoys", "The 9 and the 5 attack the near post – the zone follows"),
               (2.45, 3.0, "Short", "Short corner, give-and-go – a new angle for the 7"),
               (2.95, 3.9, "Block", "The 6 blocks the 11's marker – the 11 arrives late"),
               (3.85, 6.0, "Header", "Into the space at the penalty spot – far side")],
        board_holds=[(1.0, 0.7, 0.1), (2.48, 0.8, 0.1), (3.06, 0.8, 0.1), (3.72, 0.8, 0.1, 0.3)],
        pov_holds=[(3.72, 0.8, 0.1, 0.3)],
        t_replay=1.7, t_stop=3.08, t_ins=3.12, tor_pos=(34, 27),
        fast=[(2.95, 3.85), (3.85, 4.15)],
        labels=[dict(text="near post – decoy", at=(43.6, 4.2), show=(1.8, 1.95, 2.9, 3.05), rgb=BLUE_L),
                dict(text="DRAGS THE ZONE", at=(43.0, 9.4), show=(2.1, 2.25, 3.0, 3.15), rgb=RED_L),
                dict(text="short", at=(64.4, 2.4), show=(1.8, 1.9, 2.4, 2.55), align="right"),
                dict(text="SPACE", at=(31.4, 13.2), show=(2.5, 2.65, 3.8, 3.95), rgb=CYAN, align="right", size=30),
                dict(text="late run", at=(33.4, 21.4), show=(2.6, 2.75, 3.4, 3.55), rgb=CYAN, align="right"),
                dict(text="header!", at=(31.6, 10.2), show=(3.85, 3.95, 4.6, 4.75), size=30, align="right")],
        runs=[dict(pts=((35.6, 10.4), (37.4, 8.6), (39.2, 6.8), (40.8, 5.2)), reveal=(1.4, 1.5), run=(1.5, 2.4),
                   show=(1.4, 1.5, 2.4, 2.55), rgb=BLUE_L),
              dict(pts=((41.6, 12.6), (42.6, 10.8), (43.4, 9.2), (44.2, 7.6)), reveal=(1.5, 1.6), run=(1.6, 2.5),
                   show=(1.5, 1.6, 2.5, 2.65), rgb=BLUE_L),
              dict(pts=((67.4, 0.7), (67.4, 4.6), (66.0, 8.6), (62.8, 10.2)), reveal=(1.8, 1.9), run=(1.85, 2.85),
                   show=(1.8, 1.9, 2.85, 3.0), rgb=BLUE_L),
              dict(pts=((37.8, 22.8), (37.0, 19.0), (35.8, 15.0), HEAD_AT), reveal=(2.5, 2.6), run=(2.6, 3.85),
                   show=(2.5, 2.6, 3.85, 4.0))],
        marks=[dict(a=(33.0, 9.0), b=(37.2, 7.3), show=(1.6, 1.75, 2.6, 2.75)),
               dict(a=(34.0, 3.0), b=(36.2, 3.5), show=(1.8, 1.95, 2.7, 2.85))],
        arcs=[dict(a=CROSS_A, b=HEAD_AT, apex=4.2, show=(2.95, 3.05, 3.8, 3.9))],
        under=under, over=over, hud=make_routine_hud(),
        kicks=[("RW7", 1.8, SHORT_B), ("D8", 2.5, BACK_B), ("RW7", 2.95, HEAD_AT)],
        dive=1.0,
        hook=dict(t=3.83, lines=["3 DECOYS.", "1 HEADER."]),
        pov_sub="How Isagi found the space at the corner",
    )

    def pov_screen(ctx, cam, t, t_out):
        slowmo_badge(ctx, fade(t, 3.71, 3.75, 3.96, 4.02) * (t_out > 2.0), speed=0.3, y=600.0)

    sp["pov"] = dict(
        look=[(1.7, "ball", 3.0), (2.4, "ball", 2.0), (2.6, (36.0, 6.0, 0.0), -2.0), (2.85, (36.0, 6.0, 0.0), -2.0),
              (3.0, "ball", 2.0), (3.12, (38.0, 7.0, 0.0), -3.0), (3.3, "ball", 6.0), (3.6, "ball", 8.0),
              (3.8, "ball", 4.0), (3.92, TARGET, 0.0), (4.6, TARGET, -1.0)],
        fov=[(1.7, 56.0), (2.6, 60.0), (3.08, 70.0), (3.16, 62.0), (3.6, 56.0), (3.9, 50.0), (4.2, 48.0)],
        shakes=[(3.85, 18.0, 0.35), (4.05, 20.0, 0.45)],
        labels=[dict(at="RW7", text="SIGNAL", show=(1.7, 1.75, 1.85, 1.95), size=26),
                dict(at="ST9", text="DECOY", stop=True, out=3.25, rgb=BLUE_L, size=30, spacing=4),
                dict(at="Z2", z=2.3, text="ZONE PULLED", stop=True, out=3.25, rgb=RED_L, size=26),
                dict(at=HEAD_AT, z=1.0, text="SPACE", stop=True, out=3.25, rgb=CYAN, size=44, spacing=6)],
        zones=[dict(quad=[(32.4, 9.6), (37.6, 9.6), (37.8, 14.6), (32.2, 14.6)], stop=True, out=3.27)],
        rings=[dict(at=HEAD_AT, stop=True, out=3.27)],
        lines=[dict(a=CROSS_A, b=HEAD_AT, stop=True, out=3.27)],
        impacts=[dict(t=1.8, at=(*CORNER, Z0), size=0.35),
                 dict(t=2.95, at=(*CROSS_A, Z0), sfx="シュッ", size=0.45, sfx_pos=(760, 1000)),
                 dict(t=3.85, at=HEAD, sfx="ゴンッ", size=1.0, sfx_pos=(600, 1240))],
        highlight=["ST9", "D6"], focus=(35.0, 12.0, 0.5),
        screen=pov_screen,
        vision=vision_cam((37.6, 26.0, 7.5), (35.0, 3.0, 0.0), fov=54.0, t=3.12, miss=(*HEAD_AT, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_zone(ctx, cam, [(32.4, 9.6), (37.6, 9.6), (37.8, 14.6), (32.2, 14.6)], 1.0),
            G.V.ground_path(ctx, cam, [CROSS_A, HEAD_AT], 0.12, (*CYAN, 0.95), dash=(0.7, 0.45), flat=False,
                            min_px=4)),
    )
    return sp



# ====================================================================== 4  THE THROW-IN TRICK (Friday)
def tether(ctx, a_pos, b_pos, t, snap_d=6.5, a=1.0, snap_t=None):
    """New look: marking tethers - each defender tied to his man; decoys stretch them, the 11's one snaps."""
    if a <= 0:
        return
    d = math.dist(a_pos, b_pos)
    pa, pb = P(*a_pos), P(*b_pos)
    if d < snap_d:
        k = min(1.0, max(0.0, (d - 3.0) / (snap_d - 3.0)))       # 0 tight .. 1 about to snap
        w = 5.0 - 3.2 * k
        rgb = (RED_L[0], RED_L[1] + 0.35 * k * (1 - RED_L[1]), RED_L[2])
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(*pa)
        ctx.line_to(*pb)
        ctx.set_dash([10, 6 + 10 * k], -T.CLOCK[0] * 30)
        ctx.set_line_width(w)
        ctx.set_source_rgba(*rgb, (0.9 - 0.3 * k) * a)
        ctx.stroke()
        ctx.set_dash([])
    elif snap_t is not None:                                     # snapped: two loose ends fly apart
        u = prog(t, snap_t, snap_t + 0.35)
        if u < 1:
            mx, my = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
            for p in (pa, pb):
                ex, ey = lerp(mx, p[0], 0.5 + 0.5 * u), lerp(my, p[1], 0.5 + 0.5 * u)
                ctx.move_to(*p)
                ctx.line_to(ex, ey)
            ctx.set_line_width(3)
            ctx.set_source_rgba(*RED_L, (1 - u) * a)
            ctx.stroke()
            for k_ in range(6):
                ang = k_ * math.pi / 3
                ctx.move_to(mx + 8 * math.cos(ang), my + 8 * math.sin(ang))
                ctx.line_to(mx + (14 + 30 * u) * math.cos(ang), my + (14 + 30 * u) * math.sin(ang))
            ctx.set_source_rgba(1, 1, 1, (1 - u) * a)
            ctx.stroke()
            draw_text(ctx, "SNAP!", mx, my - 18, "black", 22, WHITE, (1 - u) * a, align="center", spacing=2.0)


def zone_outline(ctx, x0, y0, x1, y1, a, label, rgb=CYAN):
    if a <= 0:
        return
    p0, p1 = P(x0, y0), P(x1, y1)
    T.rr(ctx, p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], 12)
    ctx.set_source_rgba(*rgb, 0.10 * a)
    ctx.fill_preserve()
    ctx.set_dash([10, 7], -T.CLOCK[0] * 20)
    ctx.set_line_width(2.5)
    ctx.set_source_rgba(*rgb, 0.85 * a)
    ctx.stroke()
    ctx.set_dash([])
    draw_text(ctx, label, (p0[0] + p1[0]) / 2, p1[1] + 24, "black", 18, rgb, a, align="center", spacing=2.5)


def make_overload_hud(tracks, att, dfn, box, t0=0.3):
    """New look: overload counter top right - attackers v defenders at the back post, live."""
    x0, y0, x1, y1 = box

    def inside(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1

    def hud(ctx, t):
        a = fade(t, t0, t0 + 0.25)
        if a <= 0:
            return
        xr, cy = W - MARGIN, 425.0
        na = sum(1 for k in att if inside(tracks[k].pos(t)))
        nd = sum(1 for k in dfn if inside(tracks[k].pos(t)))
        draw_text(ctx, "BACK POST", xr - 300, cy - 20, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
        draw_text(ctx, f"{na}", xr - 300, cy + 22, "black", 40, CYAN if na > nd else WHITE, a)
        T.set_font(ctx, "black", 40)
        w1 = T.text_width(ctx, f"{na}")
        draw_text(ctx, "v", xr - 300 + w1 + 14, cy + 22, "bold", 26, MUTED, a)
        draw_text(ctx, f"{nd}", xr - 300 + w1 + 44, cy + 22, "black", 40, RED_L if nd else MUTED, a)
        if na > nd:
            T.set_font(ctx, "black", 18)
            tw = T.text_width(ctx, "OVERLOAD", 2.0)
            T.rr(ctx, xr - tw - 22, cy - 8, tw + 22, 34, 17)
            ctx.set_source_rgba(*CYAN, 0.95 * a)
            ctx.fill()
            draw_text(ctx, "OVERLOAD", xr - 11, cy + 15, "black", 18, T.BG, a, align="right", spacing=2.0)
    return hud


@register("zom18_throw_in_trick")
def throw_in_trick():
    EDGE = (40.0, 21.0)
    BACK_POST = (29.8, 7.8)
    star = (Track(EDGE).move(0.5, 1.5, (40.6, 21.4))
            .move(1.6, 3.6, BACK_POST, ctrl=((37.4, 17.0), (32.4, 11.6)), ease=sprint)
            .move(3.65, 4.4, (30.6, 6.2), ease=ease_out))
    tr = dict(
        star=star,
        RB2=Track((67.2, 24.0)).move(1.75, 2.2, (66.4, 22.6), ease=ease_io).move(2.4, 3.4, (65.6, 21.0)),
        D8=Track((62.4, 27.6)).move(1.1, 1.55, (64.6, 26.0), ease=ease_io).move(1.95, 2.8, (63.0, 25.0)),
        ST9=Track((45.5, 13.5)).move(1.5, 2.6, (39.6, 5.6), ease=ease_io),
        RW7=Track((52.0, 14.0)).move(1.6, 2.8, (45.0, 9.0), ease=ease_io),
        LW17=Track((28.0, 9.4)).move(1.4, 2.8, (16.5, 14.0), ease=ease_io),
        D6=Track((40.0, 38.0)).move(1.0, 3.0, (41.0, 34.0)),
        LB3=Track((13.0, 36.0)).move(1.0, 3.0, (14.0, 32.0)),
        CB4=Track((26.0, 50.0)).move(1.0, 3.0, (27.0, 47.0)),
        CB5=Track((44.0, 50.0)).move(1.0, 3.0, (45.0, 47.0)),
        R10=Track((60.0, 29.4)).move(1.15, 1.7, (61.8, 28.4), ease=ease_io).move(2.0, 2.8, (60.6, 27.0)),
        R5=Track((47.6, 11.4)).move(1.7, 2.8, (42.6, 5.8), ease=ease_io),
        R3=Track((50.6, 10.6)).move(1.6, 2.8, (45.8, 5.6), ease=ease_io),
        R2=Track((26.6, 6.4)).move(1.5, 2.9, (18.6, 11.2), ease=ease_io),
        R4=Track((33.6, 6.6)).move(1.8, 2.8, (36.4, 6.0), ease=ease_io),
        R8=Track((40.6, 17.8)).move(1.6, 2.6, (43.4, 16.2), ease=ease_io).move(2.8, 3.7, (35.0, 10.6), ease=ease_in),
        R6=Track((46.0, 21.0)).move(1.5, 3.0, (47.0, 19.0)),
        R7=Track((20.0, 28.0)).move(1.0, 3.0, (21.0, 25.0)),
        R11=Track((52.0, 36.0)).move(1.0, 3.0, (54.0, 33.0)),
        R9=Track((36.0, 46.0)).move(1.0, 3.0, (36.0, 44.0)),
        gk=Track((34.0, 1.8)).move(2.4, 3.1, (36.2, 1.6), ease=ease_io).move(3.15, 3.6, (34.2, 2.0), ease=ease_io),
    )
    rb2, d8 = tr["RB2"], tr["D8"]
    THROW_A = (67.2, 24.0, 2.2)
    THROW_B = G.feet(d8, 1.85, (68.0, 24.0), lead=0.55)
    BACK_A = THROW_B
    BACK_B = G.feet(rb2, 2.2, d8.pos(1.9), lead=0.55)
    CROSS_A = BACK_B
    MEET = (*G.feet(star, 3.6, (66.0, 22.0), lead=0.5), 0.9)
    NEAR = (31.0, 0.0, 0.45)
    ball = BallPath([
        dict(t=(0.0, 1.5), kind="carry", track=rb2, toward=(64.0, 24.0), lead=0.0),
        dict(t=(1.5, 1.85), kind="pass", a=THROW_A, b=THROW_B, apex=0.6, ease=lambda u: u),
        dict(t=(1.85, 2.2), kind="pass", a=BACK_A, b=BACK_B, ease=roll(0.4)),
        dict(t=(2.3, 3.6), kind="pass", a=CROSS_A, b=MEET, apex=5.6, ease=lambda u: u),
        dict(t=(3.6, 3.85), kind="shot", a=MEET, b=NEAR, net=(31.2, -1.5, 0.4)),
    ])
    PAIRS = [("R5", "ST9"), ("R3", "RW7"), ("R10", "D8"), ("R2", "LW17"), ("R8", "star")]
    t_snap = 1.6
    while t_snap < 3.6 and math.dist(tr["R8"].pos(t_snap), star.pos(t_snap)) < 6.5:
        t_snap += 0.01
    t_snap = round(t_snap, 2)
    BOX = (23.0, 2.0, 31.6, 12.6)
    ATT = ["star", "ST9", "RW7", "LW17", "D8"]
    DFN = ["R5", "R3", "R2", "R4", "R8", "R10"]

    def under(ctx, t):
        zone_outline(ctx, *BOX, fade(t, 0.3, 0.55, 3.75, 3.95), "BACK POST")

    def over(ctx, t):
        a = fade(t, 0.3, 0.55, 3.6, 3.8)
        for dk, ak in PAIRS:
            tether(ctx, tr[dk].pos(t), tr[ak].pos(t), t, a=a, snap_t=t_snap if ak == "star" else None)
        if 0.0 < t < 1.6:                                        # the thrower: ball over his head
            x, y = P(*rb2.pos(t))
            draw_text(ctx, "THROW-IN", x + 12, y - 44, "black", 18, CYAN, fade(t, 0.3, 0.45, 1.4, 1.6),
                      align="right", spacing=2.5)

    sp = dict(
        name="zom18_throw_in_trick", kicker="CAM SKILLS · SET PIECE", title="THE THROW-IN TRICK",
        intro_title=["THROW-IN", "TRICK"], intro_jp="投", view=(18.0, 42.5, 607.0, 48.1),
        cam_y=[(0.0, -1.5), (5.0, -1.5)],
        tracks=tr, ball=ball,
        attackers=[("RB2", "2"), ("D8", "8"), ("ST9", "9"), ("RW7", "7"), ("LW17", "17"), ("D6", "6"), ("LB3", "3"),
                   ("CB4", "4"), ("CB5", "5")],
        defenders=[("R10", "10"), ("R5", "5"), ("R3", "3"), ("R2", "2"), ("R4", "4"), ("R8", "8"), ("R6", "6"),
                   ("R7", "7"), ("R11", "11"), ("R9", "9")],
        steps=[(0.0, 1.55, "Set-up", "Throw-in – every one of us is marked"),
               (1.5, 2.3, "Bounce", "Throw to the 8, straight back to the 2"),
               (2.25, 3.0, "Decoys", "The 9 and the 7 crowd the near post – the 17 goes wide"),
               (2.95, 3.65, "Back post", "The 11 loses his marker and arrives late"),
               (3.6, 6.0, "Volley", "First-time volley – near post")],
        board_holds=[(1.45, 0.7, 0.1), (round(t_snap + 0.12, 2), 0.8, 0.1), (3.02, 0.8, 0.1), (3.5, 0.8, 0.1, 0.3)],
        pov_holds=[(3.5, 0.8, 0.1, 0.3)],
        t_replay=1.45, t_stop=2.4, t_ins=2.45, tor_pos=(34, 27),
        fast=[(2.3, 3.6), (3.6, 3.85)],
        labels=[dict(text="decoy", at=(36.4, 4.8), show=(2.2, 2.35, 3.2, 3.35), rgb=BLUE_L, align="right"),
                dict(text="decoy", at=(48.0, 10.4), show=(2.3, 2.45, 3.2, 3.35), rgb=BLUE_L),
                dict(text="drags the 2 out", at=(15.4, 17.6), show=(2.4, 2.55, 3.4, 3.55), rgb=BLUE_L),
                dict(text="EMPTY", at=(27.3, 7.8), show=(2.7, 2.85, 3.4, 3.55), rgb=CYAN, align="center", size=28),
                dict(text="volley!", at=(26.8, 5.0), show=(3.6, 3.7, 4.4, 4.55), size=30, align="right")],
        runs=[dict(pts=((45.5, 13.5), (43.6, 10.6), (41.6, 8.0), (39.6, 5.6)), reveal=(1.4, 1.5), run=(1.5, 2.6),
                   show=(1.4, 1.5, 2.6, 2.75), rgb=BLUE_L),
              dict(pts=((52.0, 14.0), (49.8, 12.4), (47.4, 10.6), (45.0, 9.0)), reveal=(1.5, 1.6), run=(1.6, 2.8),
                   show=(1.5, 1.6, 2.8, 2.95), rgb=BLUE_L),
              dict(pts=((28.0, 9.4), (24.4, 10.8), (20.4, 12.4), (16.5, 14.0)), reveal=(1.3, 1.4), run=(1.4, 2.8),
                   show=(1.3, 1.4, 2.8, 2.95), rgb=BLUE_L),
              dict(pts=((40.6, 21.4), (37.4, 17.0), (32.4, 11.6), BACK_POST), reveal=(1.5, 1.6), run=(1.6, 3.6),
                   show=(1.5, 1.6, 3.6, 3.75))],
        arcs=[dict(a=CROSS_A, b=MEET[:2], apex=5.6, show=(2.2, 2.3, 3.5, 3.6))],
        under=under, over=over, hud=make_overload_hud(tr, ATT, DFN, BOX),
        kicks=[("D8", 1.85, BACK_B), ("RB2", 2.3, MEET[:2])],
        dive=1.0,
        hook=dict(t=3.56, lines=["EVERYONE WENT NEAR.", "THE 11 WENT FAR."]),
        pov_sub="How Isagi found the back post",
    )

    def pov_screen(ctx, cam, t, t_out):
        slowmo_badge(ctx, fade(t, 3.49, 3.53, 3.72, 3.78) * (t_out > 2.0), speed=0.3, y=600.0)

    sp["pov"] = dict(
        look=[(1.45, "ball", 2.0), (2.1, "ball", 2.0), (2.3, (30.0, 6.0, 0.0), -2.0), (2.5, (30.0, 6.0, 0.0), -2.0),
              (2.7, "ball", 4.0), (3.1, "ball", 6.0), (3.4, "ball", 2.0), (3.56, "ball", -6.0),
              (3.68, NEAR, -2.0), (4.4, NEAR, -2.0)],
        fov=[(1.45, 56.0), (2.3, 62.0), (2.4, 72.0), (2.5, 62.0), (3.3, 56.0), (3.6, 50.0), (3.9, 48.0)],
        shakes=[(3.6, 16.0, 0.3), (3.8, 20.0, 0.45)],
        labels=[dict(at="RB2", text="THROW-IN", show=(1.45, 1.5, 1.7, 1.8), size=24),
                dict(at=(28.0, 7.6), z=1.0, text="EMPTY", stop=True, out=2.6, rgb=CYAN, size=46, spacing=6),
                dict(at="R8", z=2.3, text="LOST YOU", stop=True, out=2.6, rgb=RED_L, size=26)],
        zones=[dict(quad=[(24.0, 3.0), (31.4, 3.0), (31.4, 12.0), (24.0, 12.0)], stop=True, out=2.62)],
        runs=[dict(pts=(star.pos(2.4), (34.8, 14.6), (31.8, 11.0), BACK_POST), stop=True, out=2.62)],
        rings=[dict(at=BACK_POST, stop=True, out=2.62)],
        impacts=[dict(t=1.85, at=(*THROW_B, Z0), size=0.35),
                 dict(t=2.3, at=(*CROSS_A, Z0), sfx="シュッ", size=0.45, sfx_pos=(760, 1000)),
                 dict(t=3.6, at=MEET, sfx="ドンッ", size=1.0, sfx_pos=(600, 1260))],
        legs=[dict(t=3.6, at=(MEET[0], MEET[1], Z0), side=-1, follow=(140, -300))],
        highlight=["ST9", "RW7"], focus=(29.8, 7.8, 0.5),
        screen=pov_screen,
        vision=vision_cam((37.0, 22.0, 7.5), (29.6, 6.0, 0.0), fov=54.0, t=2.45, miss=(*BACK_POST, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_zone(ctx, cam, [(24.0, 3.0), (31.4, 3.0), (31.4, 12.0), (24.0, 12.0)], 1.0),
            G.V.ground_path(ctx, cam, G.bez_pts((EDGE, (37.4, 17.0), (32.4, 11.6), BACK_POST), 0.0, 1.0, 24),
                            0.14, (*CYAN, 0.95), dash=(0.9, 0.6), flat=False, min_px=4)),
    )
    return sp


if __name__ == "__main__":
    G.main()
