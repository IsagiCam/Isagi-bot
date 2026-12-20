"""Week of 21.12.2026 (four posts: Mon, Wed, Thu, Fri 10:00). Built with gen_plays (board first, rewind, POV).

zom11_find_the_space  - topical: inspired by Havertz finding the space for Arsenal's 3-1 vs Man United (20.12.2026)
"""
import math

import cairo

import gen_plays as G
import tactics as T
from gen_plays import AMBER, BLUE_L, RED_L, Z0, BallPath, look_angles, register
from plays_kette import roll
from tactics import lerp2
from tactics import (CYAN, MARGIN, MUTED, W, WHITE, P, Track, draw_text, ease_in, ease_io, ease_out, ease_out_back,
                     fade, lerp, prog, pulse, sprint)


def vision_cam(pos, look_at, fov=50.0, t=0.0, miss=None):
    yaw, pitch = look_angles(pos, look_at)
    return dict(pos=pos, yaw=yaw, pitch=pitch, fov=fov, t=t, miss=miss or look_at)


# ====================================================================== 1  FINDING THE SPACE (Monday)
def space_bubble(ctx, t, c, r, a):
    """New look: the space itself, a breathing bubble with its size in square metres."""
    if a <= 0 or r <= 0.2:
        return
    x, y = P(*c)
    rp = r * T.S
    g = cairo.RadialGradient(x, y, rp * 0.2, x, y, rp)
    g.add_color_stop_rgba(0, *CYAN, 0.30 * a)
    g.add_color_stop_rgba(1, *CYAN, 0.06 * a)
    ctx.new_path()
    ctx.arc(x, y, rp, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill()
    ctx.new_path()
    ctx.arc(x, y, rp * (1.0 + 0.04 * pulse(1.6)), 0, 2 * math.pi)
    ctx.set_dash([10, 8], -T.CLOCK[0] * 24)
    ctx.set_line_width(3.5)
    ctx.set_source_rgba(*CYAN, 0.95 * a)
    ctx.stroke()
    ctx.set_dash([])
    draw_text(ctx, "SPACE", x, y - 2, "black", 30, WHITE, a, align="center", spacing=4)
    draw_text(ctx, f"{int(math.pi * r * r)} m²", x, y + 30, "bold", 22, CYAN, a, align="center")


def timing_hud(ctx, t, wait=(1.45, 2.45)):
    """New look: the timing meter top right - fills while the 11 waits, flashes GO! when he runs."""
    a = fade(t, 0.2, 0.55)
    if a <= 0:
        return
    w_, h_, cy = 300.0, 18.0, 425.0
    x1 = W - MARGIN
    x0 = x1 - w_
    f = ease_io(prog(t, *wait))
    go = t >= wait[1]
    draw_text(ctx, "TIMING", x0, cy - 20, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
    word = "GO!" if go else ("WAIT" if t >= wait[0] else "")
    if word:
        draw_text(ctx, word, x1, cy - 20, "black", 20, CYAN if go else AMBER, a, align="right", spacing=2)
    T.rr(ctx, x0, cy - h_ / 2, w_, h_, h_ / 2)
    ctx.set_source_rgba(1, 1, 1, 0.14 * a)
    ctx.fill()
    if f > 0:
        T.rr(ctx, x0, cy - h_ / 2, max(h_, w_ * f), h_, h_ / 2)
        ctx.set_source_rgba(*(CYAN if go else AMBER), 0.95 * a)
        ctx.fill()
    for i in range(1, 4):                                        # ticks
        xx = x0 + w_ * i / 4
        ctx.rectangle(xx - 1, cy - h_ / 2 - 3, 2, h_ + 6)
        ctx.set_source_rgba(*T.BG, 0.8 * a)
        ctx.fill()
    if go:                                                       # burst when he goes
        u = prog(t, wait[1], wait[1] + 0.5)
        if u < 1:
            T.rr(ctx, x0 - 14 * ease_out(u), cy - h_ / 2 - 10 * ease_out(u), w_ + 28 * ease_out(u),
                 h_ + 20 * ease_out(u), h_)
            ctx.set_line_width(4 * (1 - u))
            ctx.set_source_rgba(*CYAN, 0.9 * (1 - u) * a)
            ctx.stroke()


@register("zom11_find_the_space")
def find_the_space():
    STAR_HOLD = (33.0, 15.8)
    MEET = (32.0, 6.6)
    star = (Track((32.4, 25.4)).move(0.3, 1.4, STAR_HOLD, ease=ease_io)
            .move(2.45, 3.7, MEET, ctrl=((33.4, 12.4), (32.4, 9.0)), ease=sprint)
            .move(3.72, 4.6, (31.6, 5.0), ease=ease_out))
    tr = dict(
        star=star,
        D6=Track((30.0, 40.0)).move(0.4, 1.6, (31.5, 37.5)),
        D8=Track((44.5, 33.5)).move(0.2, 0.95, (43.8, 32.2)).move(1.3, 2.6, (40.5, 25.0)),
        RW7=(Track((57.0, 24.0)).move(0.6, 1.85, (54.5, 13.5), ctrl=((57.0, 21.0), (55.8, 16.5)), ease=sprint)
             .move(1.85, 3.05, (50.4, 6.4), ease=ease_io).move(3.12, 4.2, (51.4, 6.2), ease=ease_out)),
        ST9=Track((37.5, 13.0)).move(2.1, 3.2, (38.6, 5.2), ctrl=((38.0, 10.4), (38.3, 7.6)), ease=sprint),
        LW17=Track((14.0, 21.0)).move(1.8, 3.6, (21.6, 9.6), ease=ease_io),
        RB2=Track((55.0, 42.0)).move(1.0, 3.2, (60.0, 22.0), ease=ease_io),
        LB3=Track((12.0, 42.0)).move(1.0, 3.0, (13.0, 36.0)),
        IV4=Track((25.0, 56.0)).move(0.5, 2.5, (26.0, 52.0)),
        IV5=Track((41.0, 56.0)).move(0.5, 2.5, (40.0, 52.0)),
        gk=Track((34.0, 2.2)).move(1.9, 3.1, (36.4, 2.4)).move(3.15, 3.65, (35.4, 2.2)),
        R4=Track((29.6, 13.0)).move(1.9, 3.3, (35.4, 8.6), ease=ease_io),
        R5=Track((41.0, 12.6)).move(2.1, 3.3, (41.8, 7.6), ease=ease_io),
        R2=Track((51.5, 17.5)).move(1.0, 1.6, (51.8, 16.2)).move(1.85, 3.1, (49.0, 10.2), ease=ease_io),
        R3=Track((18.6, 13.8)).move(1.8, 3.5, (25.2, 10.8), ease=ease_io),
        R6=Track((36.0, 23.0)).move(0.5, 2.0, (38.6, 21.6)).move(2.5, 3.6, (35.6, 14.6), ease=ease_in),
        R8=Track((25.0, 25.0)).move(0.6, 2.2, (27.4, 23.4)),
        R10=Track((45.8, 27.0)).move(0.2, 1.0, (45.4, 29.0)).move(1.6, 3.0, (48.8, 22.0)),
        R7=Track((14.0, 30.0)).move(1.0, 2.6, (16.0, 27.0)),
        R11=Track((55.6, 31.0)).move(1.0, 3.0, (54.2, 26.5)),
        R9=Track((33.5, 35.5)).move(0.6, 2.0, (34.4, 33.0)),
    )
    CUT_A, CUT_B = (50.0, 6.1), (32.2, 6.4)
    ball = BallPath([
        dict(t=(0.0, 0.3), kind="carry", track=tr["D6"], toward=(43.8, 32.2)),
        dict(t=(0.3, 0.95), kind="pass", a=(30.6, 39.5), b=(43.3, 32.5)),
        dict(t=(0.95, 1.15), kind="carry", track=tr["D8"], toward=(54.0, 14.0)),
        dict(t=(1.15, 1.85), kind="pass", a=(44.2, 31.6), b=(54.2, 14.1)),
        dict(t=(1.85, 3.05), kind="carry", track=tr["RW7"], toward=(49.0, 3.0)),
        dict(t=(3.05, 3.7), kind="pass", a=CUT_A, b=CUT_B, ease=roll(0.75)),
        dict(t=(3.7, 3.96), kind="shot", a=(32.0, 6.3), b=(33.4, 0.0, 1.85), net=(33.2, -1.5, 1.35)),
    ])

    def bubble_r(t):
        return lerp(0.9, 3.4, ease_io(prog(t, 2.0, 3.0)))

    def under(ctx, t):
        a = fade(t, 1.95, 2.15, 3.7, 3.9)
        space_bubble(ctx, t, (31.0, 7.4), bubble_r(t), a)

    def pov_air(ctx, cam, t, k, S1, seen):
        pass

    sp = dict(
        name="zom11_find_the_space", kicker="CAM SKILLS · SPECIAL", title="FINDING THE SPACE",
        intro_title=["FINDING", "THE SPACE"], intro_jp="空間", view=(19.0, 35.0, 595.2, 45.6),
        cam_y=[(0.0, 9.0), (0.9, 9.0), (1.95, 0.5)],
        tracks=tr, ball=ball,
        attackers=[("D6", "6"), ("D8", "8"), ("RW7", "7"), ("ST9", "9"), ("LW17", "17"), ("RB2", "2"), ("LB3", "3"),
                   ("IV4", "4"), ("IV5", "5")],
        defenders=[("R4", "4"), ("R5", "5"), ("R2", "2"), ("R3", "3"), ("R6", "6"), ("R8", "8"), ("R10", "10"),
                   ("R7", "7"), ("R11", "11"), ("R9", "9")],
        steps=[(0.0, 0.95, "Switch", "The 6 finds the 8 – the 11 waits between the lines"),
               (0.9, 1.9, "In behind", "The 8 slips the 7 in behind the full-back"),
               (1.85, 2.5, "Wait…", "The 9 drags the centre-back to the near post"),
               (2.45, 9.0, "GO!", "Late run into the space – cut-back – left foot from 5 m")],
        board_holds=[(0.3, 0.9, 0.12), (1.3, 0.8, 0.1), (2.45, 0.7, 0.1)],
        t_replay=1.85, t_stop=3.0, t_ins=3.04, tor_pos=(34, 27),
        fast=[(3.05, 3.7), (3.7, 3.96)],
        labels=[dict(text="between the lines", at=(35.4, 16.6), show=(0.6, 0.8, 1.9, 2.1), rgb=CYAN),
                dict(text="in behind", at=(53.0, 19.6), show=(1.15, 1.3, 1.9, 2.05), align="right"),
                dict(text="the 9 drags the centre-back", at=(40.8, 12.2), show=(2.1, 2.25, 2.9, 3.05), rgb=BLUE_L),
                dict(text="GO!", at=(30.4, 14.4), show=(2.45, 2.55, 3.1, 3.25), rgb=CYAN, align="right", size=34),
                dict(text="left foot – 5 m", at=(29.4, 6.4), show=(3.65, 3.75, 4.4, 4.55), align="right")],
        runs=[dict(pts=((57.0, 24.0), (57.0, 21.0), (55.8, 16.5), (54.5, 13.5)), reveal=(0.5, 0.62),
                   run=(0.6, 1.85), show=(0.5, 0.62, 1.85, 2.0), rgb=BLUE_L),
              dict(pts=((37.5, 13.0), (38.0, 10.4), (38.3, 7.6), (38.6, 5.2)), reveal=(1.95, 2.1), run=(2.1, 3.2),
                   show=(1.95, 2.1, 3.2, 3.4), rgb=BLUE_L),
              dict(pts=(STAR_HOLD, (33.4, 12.4), (32.4, 9.0), MEET), reveal=(2.45, 2.6), run=(2.45, 3.7),
                   show=(2.45, 2.6, 3.7, 3.9))],
        marks=[dict(a=(30.4, 12.6), b=(34.2, 9.6), show=(2.2, 2.35, 3.0, 3.2))],
        arcs=[dict(a=CUT_A, b=CUT_B, show=(2.8, 2.95, 3.05, 3.2))],
        under=under, hud=timing_hud,
        kicks=[("D6", 0.3, (43.3, 32.5)), ("D8", 1.15, (54.2, 14.1)), ("RW7", 3.05, CUT_B)],
        dive=1.0,
        hook=dict(t=3.58, lines=["HE WAITED.", "THEN THIS."]),
        pov_sub="How Isagi found the space – before the goal",
    )
    sp["pov"] = dict(
        look=[(1.85, "ball", -5.0), (2.15, "ball", -5.0), (2.3, (31.0, 6.5, 0.0), -2.0), (2.42, (31.0, 6.5, 0.0), -2.0),
              (2.6, "ball", -6.0), (2.9, (36.0, 4.5, 0.0), -6.0), (3.1, (36.0, 4.5, 0.0), -6.0),
              (3.4, "ball", -12.0), (3.52, "ball", -12.0), (3.66, (33.4, 0.0, 1.2), -3.0),
              (4.4, (33.4, 0.0, 1.2), -3.0)],
        fov=[(1.85, 54.0), (2.9, 60.0), (3.0, 70.0), (3.1, 62.0), (3.6, 52.0), (3.9, 48.0)],
        shakes=[(3.7, 14.0, 0.3), (3.88, 20.0, 0.45)],
        labels=[dict(at="RW7", text="THE 7", show=(1.85, 2.0, 2.2, 2.35)),
                dict(at=(31.2, 6.8), z=0.9, text="SPACE", stop=True, out=3.1, rgb=CYAN, size=46, spacing=6),
                dict(at="R4", z=2.15, text="DRAGGED", stop=True, out=3.1, rgb=RED_L, size=28)],
        zones=[dict(quad=[(28.6, 4.6), (33.6, 4.6), (34.2, 9.2), (28.0, 9.2)], stop=True, out=3.12)],
        lines=[dict(a=lambda t: ball(t)[:2], b=CUT_B, stop=True, out=3.12),
               dict(a=lambda t: ball(t)[:2], b=CUT_B, show=(3.05, 3.1, 3.5, 3.62))],
        rings=[dict(at=CUT_B, stop=True, out=3.12), dict(at=CUT_B, show=(3.05, 3.1, 3.6, 3.72))],
        impacts=[dict(t=3.05, at=(50.0, 6.1, Z0), sfx="スパッ", size=0.55),
                 dict(t=3.7, at=(32.0, 6.3, Z0), sfx="ドンッ", sfx_pos=(620, 1330), size=0.9)],
        legs=[dict(t=3.7, at=(32.0, 6.3, Z0), side=-1, follow=(-120, -330))],
        highlight=["RW7", "ST9"], focus=(31.0, 6.6, 0.3),
        vision=vision_cam((30.0, 20.0, 7.5), (40.0, 4.5, 0.0), fov=52.0, t=3.04, miss=(41.1, 6.25, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_zone(ctx, cam, [(28.6, 4.6), (33.6, 4.6), (34.2, 9.2), (28.0, 9.2)], 1.0),
            G.V.ground_path(ctx, cam, [CUT_A, CUT_B], 0.12, (*CYAN, 0.95), dash=(0.7, 0.45), flat=False, min_px=4)),
    )
    return sp



# ====================================================================== 2  OUT OF THE CAGE (Wednesday)
def cage(ctx, pts, a, shrink=0.0, broken=0.0):
    """New look: the pressing cage - three pressers joined by glowing bars; it shatters when the 11 escapes."""
    if a <= 0:
        return
    sp_ = [P(*p) for p in pts]
    cx = sum(p[0] for p in sp_) / 3
    cy = sum(p[1] for p in sp_) / 3
    if broken > 0:                                               # the bars fly apart
        sp_ = [(x + (x - cx) * 0.8 * broken, y + (y - cy) * 0.8 * broken) for x, y in sp_]
        a *= 1 - broken
    ctx.new_path()
    ctx.move_to(*sp_[0])
    for p in sp_[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.set_source_rgba(*T.RED, 0.12 * a)
    ctx.fill()
    for i in range(3):
        p0, p1 = sp_[i], sp_[(i + 1) % 3]
        ctx.move_to(*p0)
        ctx.line_to(*p1)
        ctx.set_line_width(12)
        ctx.set_source_rgba(*T.RED, 0.18 * a)
        ctx.stroke()
        ctx.move_to(*p0)
        ctx.line_to(*p1)
        ctx.set_line_width(4)
        ctx.set_source_rgba(*RED_L, 0.95 * a)
        ctx.stroke()
        n = max(2, int(math.dist(p0, p1) / 18))
        ux, uy = (p1[0] - p0[0]), (p1[1] - p0[1])
        ln = math.hypot(ux, uy) or 1.0
        nx, ny = -uy / ln, ux / ln
        for k in range(1, n):                                    # the bars
            x = p0[0] + ux * k / n
            y = p0[1] + uy * k / n
            ctx.move_to(x - nx * 9, y - ny * 9)
            ctx.line_to(x + nx * 9, y + ny * 9)
            ctx.set_line_width(3)
            ctx.set_source_rgba(*RED_L, 0.85 * a)
            ctx.stroke()
    if broken <= 0:
        draw_text(ctx, "CAGE", cx, cy - 34, "black", 26, RED_L, a, align="center", spacing=4)


@register("zom12_out_of_the_cage")
def out_of_the_cage():
    HOLD = (33.0, 58.6)
    TURN_TO = (37.4, 55.0)
    star = (Track((34.5, 50.0)).move(0.0, 1.0, HOLD, ease=ease_io)
            .move(1.7, 2.5, TURN_TO, ctrl=((35.0, 58.9), (36.6, 57.2)), ease=ease_io)
            .move(2.5, 4.6, (40.0, 37.0), ease=ease_io)
            .move(4.62, 5.95, (40.4, 24.6), ease=ease_io)
            .move(5.97, 6.8, (39.6, 22.2), ease=ease_out))
    tr = dict(
        star=star,
        CB4=Track((27.0, 72.0)).move(1.2, 3.0, (25.5, 66.0)),
        CB5=Track((41.0, 73.0)).move(1.2, 3.0, (41.5, 66.0)),
        D6=Track((41.5, 65.0)).move(1.0, 3.0, (44.5, 56.0)),
        D8=Track((22.0, 54.0)).move(1.0, 4.0, (24.0, 40.0)),
        ST9=Track((35.0, 19.5)).move(3.2, 4.95, (37.0, 29.4), ease=ease_io).move(5.1, 6.4, (36.0, 25.0)),
        RW7=Track((56.0, 32.0)).move(3.0, 5.6, (55.0, 16.0), ease=ease_io),
        LW17=Track((13.0, 32.0)).move(3.0, 5.6, (16.0, 18.0), ease=ease_io),
        LB3=Track((10.0, 62.0)).move(1.0, 4.0, (12.0, 50.0)),
        RB2=Track((58.0, 62.0)).move(1.0, 4.0, (56.0, 48.0)),
        gk=Track((34.0, 3.0)).move(5.6, 6.0, (35.2, 3.4)),
        R9=Track((29.4, 64.0)).move(0.0, 0.6, (28.6, 68.6), ease=ease_io).move(1.2, 3.0, (31.0, 63.0)),
        R6=(Track((31.0, 49.0)).move(0.8, 1.7, (33.4, 55.0), ease=ease_io)
            .move(1.7, 2.1, (32.0, 56.9), ease=ease_in).move(2.4, 4.2, (37.0, 45.0))),
        R8=Track((25.0, 56.0)).move(0.9, 1.7, (29.6, 58.4), ease=ease_io).move(1.7, 2.1, (29.8, 59.2)),
        R10=Track((39.0, 60.0)).move(0.9, 1.7, (36.4, 61.6), ease=ease_io).move(1.7, 2.1, (34.6, 61.2), ease=ease_in),
        R7=Track((16.0, 58.0)).move(1.0, 3.0, (17.0, 54.0)),
        R11=Track((53.0, 60.0)).move(1.0, 3.0, (52.5, 55.5)),
        R4=Track((29.0, 33.5)).move(3.4, 4.9, (33.0, 31.6), ease=ease_io),
        R5=Track((44.0, 35.0)).move(3.6, 4.8, (43.6, 31.6), ease=ease_io).move(5.0, 6.2, (43.8, 27.2), ease=ease_in),
        R3=Track((18.0, 35.0)).move(3.0, 5.0, (21.0, 30.0)),
        R2=Track((52.0, 36.0)).move(3.0, 5.0, (53.0, 28.0)),
    )

    def ahead(t):
        return star.pos(t + 0.2)

    WALL, BACK = (36.9, 30.0), (40.4, 24.9)
    ball = BallPath([
        dict(t=(0.0, 0.35), kind="carry", track=tr["CB4"], toward=HOLD),
        dict(t=(0.35, 1.0), kind="pass", a=(27.6, 71.4), b=(32.8, 59.3)),
        dict(t=(1.0, 1.7), kind="carry", track=star, toward=(33.0, 62.0), lead=0.6),
        dict(t=(1.7, 4.6), kind="carry", track=star, toward=ahead),
        dict(t=(4.6, 5.05), kind="pass", a=(39.9, 36.4), b=WALL),
        dict(t=(5.05, 5.95), kind="pass", a=WALL, b=BACK, ease=roll(0.5)),
        dict(t=(5.95, 6.75), kind="shot", a=BACK, b=(31.2, 0.0, 2.05), net=(31.0, -1.5, 1.6), apex=0.6),
    ])
    pressers = ("R6", "R8", "R10")

    def cage_pts(t):
        return [tr[k].pos(min(t, 2.0)) for k in pressers]

    def under(ctx, t):
        a = fade(t, 0.95, 1.15, 2.1, 2.35)
        cage(ctx, cage_pts(t), a, broken=ease_out(prog(t, 2.0, 2.35)))

    def pov_ground(ctx, cam, t, k, S1, seen):
        a = k * fade(t, 1.15, 1.3, 1.95, 2.05)
        if a > 0:
            pts = cage_pts(t)
            G.V.ground_path(ctx, cam, pts + [pts[0]], 0.12, (*RED_L, 0.9 * a), flat=False, min_px=3)

    def orbit_ground(ctx, cam, t, k):
        pts = cage_pts(t)
        G.V.ground_path(ctx, cam, pts + [pts[0]], 0.12, (*RED_L, 0.95), flat=False, min_px=3)
        G.V.ground_path(ctx, cam, [HOLD, (35.0, 58.9), (36.6, 57.2), TURN_TO], 0.14, (*CYAN, 0.95),
                        dash=(0.8, 0.5), flat=False, min_px=4)

    sp = dict(
        name="zom12_out_of_the_cage", kicker="CAM SKILLS · SPECIAL", title="OUT OF THE CAGE",
        intro_title=["OUT OF", "THE CAGE"], intro_jp="脱出", view=(19.0, 34.0, 595.2, 45.6),
        cam_y=[(0.0, 44.0), (1.0, 44.0), (2.5, 38.0), (4.4, 16.0), (5.6, 0.5)],
        tracks=tr, ball=ball,
        attackers=[("CB4", "4"), ("CB5", "5"), ("D6", "6"), ("D8", "8"), ("ST9", "9"), ("RW7", "7"), ("LW17", "17"),
                   ("LB3", "3"), ("RB2", "2")],
        defenders=[("R9", "9"), ("R6", "6"), ("R8", "8"), ("R10", "10"), ("R7", "7"), ("R11", "11"), ("R4", "4"),
                   ("R5", "5"), ("R3", "3"), ("R2", "2")],
        steps=[(0.0, 1.0, "Drop", "The 11 drops into his own half for the ball"),
               (0.95, 1.75, "Cage", "Three players close him down – back to goal"),
               (1.7, 2.55, "Turn", "Half-turn out of the cage – into the space"),
               (2.5, 4.65, "Drive", "He drives at the back four"),
               (4.6, 9.0, "One-two", "Wall pass with the 9 – first-time strike from 24 m")],
        board_holds=[(0.3, 0.8, 0.1), (1.55, 0.8, 0.12), (2.5, 0.6, 0.1), (4.55, 0.6, 0.1)],
        t_replay=1.3, t_stop=4.45, t_ins=4.5, tor_pos=(34, 27),
        fast=[(4.6, 5.05), (5.95, 6.75)],
        labels=[dict(text="drops deep", at=(35.8, 57.2), show=(0.3, 0.45, 0.95, 1.1), rgb=CYAN),
                dict(text="3 vs 1", at=(27.2, 54.6), show=(1.0, 1.15, 1.85, 2.0), rgb=RED_L, align="right", size=30),
                dict(text="half-turn", at=(39.6, 57.6), show=(1.75, 1.9, 2.5, 2.65), rgb=CYAN),
                dict(text="one-two", at=(33.6, 27.6), show=(4.6, 4.75, 5.4, 5.55), rgb=BLUE_L, align="right"),
                dict(text="first time – 24 m", at=(42.8, 23.4), show=(5.9, 6.0, 7.1, 7.25))],
        runs=[dict(pts=(HOLD, (35.0, 58.9), (36.6, 57.2), TURN_TO), reveal=(1.45, 1.6), run=(1.7, 2.5),
                   show=(1.45, 1.6, 2.5, 2.65)),
              dict(pts=((35.0, 19.5), (35.6, 23.0), (36.4, 26.6), (37.0, 29.4)), reveal=(3.1, 3.25), run=(3.2, 4.95),
                   show=(3.1, 3.25, 4.95, 5.1), rgb=BLUE_L),
              dict(pts=((40.0, 37.0), (40.2, 32.0), (40.3, 28.0), (40.4, 24.6)), reveal=(4.5, 4.65),
                   run=(4.62, 5.95), show=(4.5, 4.65, 5.95, 6.1))],
        marks=[dict(a=(29.6, 33.0), b=(32.4, 31.8), show=(3.5, 3.65, 4.6, 4.8))],
        under=under,
        kicks=[("CB4", 0.35, (32.8, 59.3)), ("ST9", 5.05, BACK)],
        dive=1.0,
        hook=dict(orbit_p=0.12, lines=["3 PRESSING.", "1 WAY OUT."]),
        pov_sub="How Isagi escaped – and finished",
        orbit=dict(t=2.0, dur=1.8, radius=7.5, height=4.2, a0=150.0, a1=330.0, look_z=1.0, fov=54.0,
                   label="BULLET TIME", sub="the half-turn", ground=orbit_ground),
    )
    sp["pov"] = dict(
        look=[(1.3, (28.0, 70.0, 0.8), -6.0), (1.4, (28.0, 70.0, 0.8), -6.0), (1.55, "R10", -4.0),
              (1.7, "R6", -4.0), (2.0, (40.0, 40.0, 0.0), -8.0), (2.6, (40.0, 40.0, 0.0), -8.0),
              (3.6, "ST9", -6.0), (4.45, "ST9", -8.0), (4.6, "ST9", -6.0), (5.2, "ball", -10.0),
              (5.7, "ball", -14.0), (5.85, (31.2, 0.0, 1.6), -2.0), (6.9, (31.2, 0.0, 1.6), -2.0)],
        fov=[(1.3, 54.0), (2.0, 56.0), (4.4, 58.0), (4.45, 66.0), (4.5, 60.0), (5.8, 52.0), (6.4, 48.0)],
        shakes=[(4.6, 8.0, 0.25), (5.95, 16.0, 0.3), (6.6, 20.0, 0.45)],
        labels=[dict(at="R10", text="PRESS", rgb=RED_L, show=(1.45, 1.55, 1.85, 1.95), size=30),
                dict(at="R6", text="PRESS", rgb=RED_L, show=(1.6, 1.7, 1.95, 2.05), size=30),
                dict(at="ST9", text="WALL", stop=True, out=4.6, size=40, spacing=5),
                dict(at=BACK, z=0.9, text="YOUR SPACE", stop=True, out=4.6, rgb=CYAN, size=34),
                dict(at="R4", z=2.2, text="FOLLOWS", stop=True, out=4.6, rgb=RED_L, size=26)],
        lines=[dict(a=lambda t: ball(t)[:2], b=WALL, stop=True, out=4.62),
               dict(a=WALL, b=BACK, stop=True, out=4.62),
               dict(a=WALL, b=BACK, show=(5.05, 5.1, 5.85, 5.95))],
        rings=[dict(at=WALL, stop=True, out=4.62, rgb=BLUE_L), dict(at=BACK, stop=True, out=4.62),
               dict(at=BACK, show=(5.05, 5.1, 5.88, 5.97))],
        impacts=[dict(t=4.6, at=(39.9, 36.4, Z0), sfx="トンッ", size=0.5, sfx_pos=(330, 1420)),
                 dict(t=5.05, at=WALL, sfx="ポンッ", size=0.5),
                 dict(t=5.95, at=(40.4, 24.9, Z0), sfx="ドンッ", sfx_pos=(600, 1300), size=0.95)],
        legs=[dict(t=4.6, at=(39.9, 36.4, Z0), side=1, follow=(-160, -260)),
              dict(t=5.95, at=(40.4, 24.9, Z0), side=1, follow=(-140, -360))],
        ground=pov_ground,
        highlight=["ST9"], focus="ST9",
        vision=vision_cam((41.5, 47.0, 7.5), (38.5, 26.0, 0.0), fov=52.0, t=4.5, miss=(38.6, 27.4, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_path(ctx, cam, [(39.9, 36.4), WALL, BACK], 0.12, (*CYAN, 0.95), dash=(0.7, 0.45),
                            flat=False, min_px=4),
            G.V.ground_ring(ctx, cam, BACK, 1.0, 0.07, (*CYAN, 0.95), flat=False)),
    )
    return sp



# ====================================================================== 3  THE 6-SECOND COUNTER (Thursday)
def make_sprint_hud(track, t0, t1):
    """New look: the sprint counter top right - metres run since the ball was won, and his speed."""
    samples = []
    d, prev, t = 0.0, track.pos(t0), t0
    while t <= t1 + 1e-9:
        p = track.pos(t)
        d += math.dist(p, prev)
        samples.append((t, d))
        prev, t = p, t + 0.02

    def dist_at(t):
        if t <= t0:
            return 0.0
        i = min(len(samples) - 1, int((t - t0) / 0.02))
        return samples[i][1]

    def hud(ctx, t):
        a = fade(t, 0.35, 0.6)
        if a <= 0:
            return
        x1, cy = W - MARGIN, 425.0
        dist = dist_at(t)
        p0, p1 = track.pos(t - 0.05), track.pos(t + 0.05)
        kmh = math.dist(p0, p1) / 0.1 * 3.6 if t0 <= t <= t1 else 0.0
        draw_text(ctx, "SPRINT", x1 - 250, cy - 20, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
        draw_text(ctx, f"{int(dist)} m", x1 - 250, cy + 22, "black", 40, CYAN if dist > 0 else MUTED, a)
        draw_text(ctx, f"{int(round(kmh))} km/h", x1, cy + 22, "bold", 26, WHITE if kmh > 1 else MUTED, 0.9 * a,
                  align="right")
        T.rr(ctx, x1 - 250, cy + 34, 250, 6, 3)                      # speed bar
        ctx.set_source_rgba(1, 1, 1, 0.14 * a)
        ctx.fill()
        f = min(1.0, kmh / 36.0)
        if f > 0:
            T.rr(ctx, x1 - 250, cy + 34, max(6, 250 * f), 6, 3)
            ctx.set_source_rgba(*CYAN, 0.95 * a)
            ctx.fill()
    return hud


@register("zom13_six_second_counter")
def six_second_counter():
    START = (37.5, 60.0)
    FIRST = (42.0, 37.6)
    SHOT_AT = (38.6, 15.4)
    star = (Track(START).move(0.45, 3.45, FIRST, ctrl=((38.2, 53.0), (40.6, 44.0)), ease=sprint)
            .move(3.45, 5.85, SHOT_AT, ctrl=((41.6, 30.0), (40.0, 21.0)), ease=lambda u: u)
            .move(5.87, 6.6, (37.4, 12.6), ease=ease_out))
    tr = dict(
        star=star,
        D4=Track((31.0, 89.4)).move(0.1, 0.45, (32.2, 87.0)).move(1.2, 3.0, (31.0, 80.0)),
        D5=Track((41.0, 90.0)).move(1.0, 3.0, (41.0, 82.0)),
        D6=Track((30.0, 76.0)).move(0.6, 3.0, (32.6, 62.0)),
        D8=Track((22.0, 70.0)).move(0.6, 3.6, (24.0, 50.0)),
        ST9=Track((28.0, 54.0)).move(1.0, 5.0, (26.5, 22.0), ease=ease_io),
        RW7=Track((54.0, 62.0)).move(1.0, 5.0, (52.0, 32.0), ease=ease_io),
        LW17=Track((10.0, 64.0)).move(1.0, 4.0, (13.0, 42.0)),
        LB3=Track((12.0, 84.0)).move(1.0, 3.0, (14.0, 72.0)),
        RB2=Track((56.0, 84.0)).move(1.0, 3.0, (55.0, 72.0)),
        gk=Track((34.0, 3.0)).move(4.6, 5.8, (36.2, 8.6), ease=ease_io),
        R9=Track((39.0, 79.5)).move(0.0, 0.45, (35.4, 83.6), ease=ease_io).move(0.5, 1.2, (35.6, 84.6)),
        R10=Track((44.0, 78.0)).move(0.3, 1.5, (44.6, 79.0)),
        R11=Track((52.0, 83.0)).move(0.5, 2.0, (50.0, 80.0)),
        R7=Track((22.0, 82.0)).move(0.5, 2.0, (24.0, 79.0)),
        R8=Track((27.0, 71.0)).move(0.5, 2.5, (28.0, 65.0)),
        R6=Track((41.0, 66.0)).move(0.5, 2.6, (43.0, 55.0)),
        R4=Track((31.5, 49.0)).move(1.0, 3.4, (35.0, 38.0), ease=ease_in),
        R5=Track((46.0, 49.0)).move(1.2, 4.8, (43.8, 22.0), ease=ease_in),
        R3=Track((20.0, 50.0)).move(1.2, 4.0, (22.0, 36.0)),
        R2=Track((52.0, 50.0)).move(1.2, 4.0, (49.0, 39.0)),
    )

    def ahead(t):
        return star.pos(t + 0.2)

    LONG_A, LONG_B = (32.6, 85.6), (42.2, 37.4)
    SHOT_FROM = (38.6, 14.8)
    FAR = (31.6, 0.0, 0.35)
    ball = BallPath([
        dict(t=(0.0, 0.4), kind="carry", track=tr["R9"], toward=(33.0, 88.0)),
        dict(t=(0.4, 0.6), kind="pass", a=(35.0, 84.6), b=(32.4, 86.2)),
        dict(t=(0.6, 1.0), kind="carry", track=tr["D4"], toward=(40.0, 50.0)),
        dict(t=(1.0, 3.45), kind="pass", a=LONG_A, b=(*LONG_B, 0.4), apex=13.0, ease=lambda u: u),
        dict(t=(3.45, 5.85), kind="carry", track=star, toward=ahead, lead=0.8),
        dict(t=(5.85, 6.3), kind="shot", a=SHOT_FROM, b=FAR, net=(31.4, -1.5, 0.3)),
    ])

    def under(ctx, t):
        a = fade(t, 0.9, 1.05, 2.2, 2.4)                         # their high line
        if a > 0:
            y = min(tr["R4"].pos(t)[1], tr["R5"].pos(t)[1])
            T.stroke_poly(ctx, [(0.3, y), (67.7, y)], RED_L, 0.85 * a, 3, dash=[18, 12], offset=-T.CLOCK[0] * 30)
            x, py = P(66.8, y - 0.8)
            draw_text(ctx, "high line", x, py, "semi", 23, RED_L, a, align="right")

    def drone_air(ctx, cam, t, k):
        a = fade(t, 1.0, 1.15, 2.95, 3.05)
        if a > 0:                                                # where the long ball will land: in his run
            G.V.ground_ring(ctx, cam, LONG_B, 1.4 + 0.3 * pulse(2.0), 0.15, (*CYAN, 0.95 * a), flat=False)
            G.V.label3(ctx, cam, (*LONG_B, 0.4), "HIS RUN", CYAN, a, size=34)
            p = star.pos(t)
            G.V.label3(ctx, cam, (p[0], p[1], 2.8), "THE 11", WHITE, a, size=30)

    sp = dict(
        name="zom13_six_second_counter", kicker="CAM SKILLS · SPECIAL", title="6-SECOND COUNTER",
        intro_title=["6-SECOND", "COUNTER"], intro_jp="速攻", view=(19.0, 35.0, 595.2, 45.6),
        cam_y=[(0.0, 55.0), (1.0, 55.0), (3.4, 14.0), (5.0, 0.5)],
        tracks=tr, ball=ball,
        attackers=[("D4", "4"), ("D5", "5"), ("D6", "6"), ("D8", "8"), ("ST9", "9"), ("RW7", "7"), ("LW17", "17"),
                   ("LB3", "3"), ("RB2", "2")],
        defenders=[("R9", "9"), ("R10", "10"), ("R11", "11"), ("R7", "7"), ("R8", "8"), ("R6", "6"), ("R4", "4"),
                   ("R5", "5"), ("R3", "3"), ("R2", "2")],
        steps=[(0.0, 0.6, "Win it", "The 4 wins the ball at the edge of his own box"),
               (0.55, 1.05, "Gone", "The 11 has already turned – he's off"),
               (1.0, 3.5, "Long ball", "49 m over the high line into his run"),
               (3.45, 5.9, "Sprint", "First touch, sprint, one-on-one"),
               (5.85, 9.0, "Finish", "Low into the far corner")],
        board_holds=[(0.42, 0.8, 0.1), (0.95, 0.7, 0.1), (3.45, 0.6, 0.1)],
        t_replay=0.55, t_stop=5.4, t_ins=5.45, tor_pos=(34, 27),
        fast=[(5.85, 6.3)],
        labels=[dict(text="ball won!", at=(28.6, 86.2), show=(0.4, 0.5, 1.0, 1.15), rgb=CYAN, align="right"),
                dict(text="he's already gone", at=(40.6, 58.6), show=(0.55, 0.7, 1.4, 1.55), rgb=CYAN),
                dict(text="49 m", at=(29.6, 62.0), show=(1.2, 1.35, 2.6, 2.8), size=32, align="right"),
                dict(text="1 v 1", at=(41.6, 13.4), show=(5.2, 5.35, 6.1, 6.25), rgb=CYAN, size=30)],
        runs=[dict(pts=(START, (38.2, 53.0), (40.6, 44.0), FIRST), reveal=(0.45, 0.6), run=(0.45, 3.45),
                   show=(0.45, 0.6, 3.45, 3.6)),
              dict(pts=(FIRST, (41.6, 30.0), (40.0, 21.0), SHOT_AT), reveal=(3.3, 3.45), run=(3.45, 5.85),
                   show=(3.3, 3.45, 5.85, 6.0), ease=lambda u: u)],
        arcs=[dict(a=LONG_A, b=LONG_B, apex=13.0, show=(0.75, 0.9, 1.0, 1.15))],
        under=under, hud=make_sprint_hud(star, 0.45, 5.85),
        kicks=[("D4", 1.0, LONG_B)],
        dive=1.0,
        hook=dict(drone_t=2.2, lines=["BOX TO GOAL.", "6 SECONDS."]),
        pov_sub="How Isagi finished the counter",
        drone=dict(t_end=3.0, height=24.0, back=18.0, ahead=12.0, fov=64.0, l1="DRONE", l2="the 6-second counter",
                   air=drone_air),
    )
    sp["pov"] = dict(
        look=[(3.0, "ball", 6.0), (3.3, "ball", -10.0), (3.45, "ball", -20.0), (3.65, (37.0, 8.0, 0.5), -6.0),
              (5.2, "gk", -5.0), (5.4, "gk", -6.0), (5.75, FAR, -6.0), (6.6, FAR, -4.0)],
        fov=[(3.0, 58.0), (3.45, 56.0), (5.35, 58.0), (5.4, 64.0), (5.45, 58.0), (5.8, 52.0), (6.3, 48.0)],
        shakes=[(3.45, 8.0, 0.25), (5.85, 16.0, 0.3), (6.15, 20.0, 0.45)],
        labels=[dict(at="gk", z=2.6, text="COMES OUT", stop=True, out=5.85, rgb=RED_L, size=32),
                dict(at=(31.8, 0.4), z=1.1, text="FAR POST", stop=True, out=5.85, rgb=CYAN, size=36),
                dict(at="R5", z=2.4, text="TOO LATE", stop=True, out=5.85, rgb=RED_L, size=26)],
        lines=[dict(a=lambda t: ball(t)[:2], b=FAR[:2], stop=True, out=5.85)],
        rings=[dict(at=(31.8, 0.6), stop=True, out=5.85)],
        impacts=[dict(t=3.45, at=(42.1, 37.4, Z0), sfx="トンッ", size=0.5, sfx_pos=(330, 1420)),
                 dict(t=5.85, at=(*SHOT_FROM, Z0), sfx="ドンッ", sfx_pos=(600, 1300), size=0.95)],
        legs=[dict(t=3.45, at=(42.1, 37.4, Z0), side=1, follow=(-120, -240)),
              dict(t=5.85, at=(*SHOT_FROM, Z0), side=1, follow=(-160, -330))],
        highlight=["gk"], focus=(31.8, 0.6, 0.4),
        vision=vision_cam((41.2, 24.0, 7.0), (35.0, 3.0, 0.0), fov=52.0, t=5.45, miss=(35.1, 7.4, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_path(ctx, cam, [SHOT_FROM, FAR[:2]], 0.12, (*CYAN, 0.95), dash=(0.7, 0.45), flat=False,
                            min_px=4),
            G.V.ground_ring(ctx, cam, (31.8, 0.6), 0.9, 0.07, (*CYAN, 0.95), flat=False)),
    )
    return sp



# ====================================================================== 4  BEAT THE PRESS (Friday)
import numpy as np                                               # noqa: E402

_HX = np.arange(0.0, 68.0, 0.5) + 0.25
_HY = np.arange(0.0, 105.0, 0.5) + 0.25
_GX, _GY = np.meshgrid(_HX, _HY)


def heatmap(ctx, opps, a, focus=(38.0, 62.5), spread=(17.0, 10.0)):
    """New look: heatmap of the free space - the further from every opponent, the hotter (cyan -> white)."""
    if a <= 0:
        return
    d2 = np.full(_GX.shape, 1e9)
    for ox, oy in opps:
        d2 = np.minimum(d2, (_GX - ox) ** 2 + (_GY - oy) ** 2)
    v = np.clip((np.sqrt(d2) - 5.5) / 7.5, 0.0, 1.0)
    v = v * v * (3 - 2 * v)
    v *= np.exp(-((_GY - focus[1]) / spread[1]) ** 2)                         # between the lines counts most
    v *= np.exp(-((_GX - focus[0]) / spread[0]) ** 2)
    v = np.clip(v * 1.25, 0.0, 1.0)
    al = 0.6 * a * v ** 1.1
    hot = v ** 3
    h, w = v.shape
    arr = np.empty((h, w, 4), np.uint8)
    arr[..., 0] = (255 * al).astype(np.uint8)                                  # B (premultiplied)
    arr[..., 1] = (255 * al * (0.85 + 0.15 * hot)).astype(np.uint8)           # G
    arr[..., 2] = (255 * al * 0.85 * hot).astype(np.uint8)                    # R
    arr[..., 3] = (255 * al).astype(np.uint8)
    surf = cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, w, h,
                                              cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w))
    x0, y0 = P(0.0, 0.0)
    ctx.save()
    ctx.translate(x0, y0)
    ctx.scale(T.S * 0.5, T.S * 0.5)
    ctx.set_source_surface(surf, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
    ctx.paint()
    ctx.restore()
    surf.finish()


def laser(ctx, a, b, rgb, alpha, width=3.0, scan=True):
    """Pass line drawn as a laser: glow, bright core, a light pulse running along it."""
    if alpha <= 0:
        return
    pa, pb = P(*a), P(*b)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w_, a_ in ((width * 6, 0.10), (width * 3, 0.24), (width, 1.0)):
        ctx.move_to(*pa)
        ctx.line_to(*pb)
        ctx.set_line_width(w_)
        ctx.set_source_rgba(*rgb, a_ * alpha)
        ctx.stroke()
    ctx.move_to(*pa)
    ctx.line_to(*pb)
    ctx.set_line_width(max(1.0, width * 0.35))
    ctx.set_source_rgba(1, 1, 1, 0.85 * alpha)
    ctx.stroke()
    if scan:
        u = (T.CLOCK[0] * 1.3) % 1.0
        x, y = pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u
        g = cairo.RadialGradient(x, y, 0, x, y, width * 7)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.95 * alpha)
        g.add_color_stop_rgba(0.35, *rgb, 0.6 * alpha)
        g.add_color_stop_rgba(1, *rgb, 0.0)
        ctx.arc(x, y, width * 7, 0, 2 * math.pi)
        ctx.set_source(g)
        ctx.fill()


def cross_mark(ctx, c, alpha, rgb=RED_L, r=13.0):
    if alpha <= 0:
        return
    x, y = P(*c)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for dx, dy in ((1, 1), (1, -1)):
        ctx.move_to(x - r * dx, y - r * dy)
        ctx.line_to(x + r * dx, y + r * dy)
    ctx.set_line_width(7)
    ctx.set_source_rgba(*T.BG, 0.8 * alpha)
    ctx.stroke_preserve()
    ctx.set_line_width(4)
    ctx.set_source_rgba(*rgb, alpha)
    ctx.stroke()


def minimap(ctx, cam, t, tracks, ball, attackers, defenders, star_key="star", gk_key="gk", a=1.0,
            box=(W - T.MARGIN - 168.0, 548.0, 168.0)):
    """New look: live minimap in the POV - every player, the ball and the 11's field of view."""
    if a <= 0:
        return
    x0, y0, w_ = box
    s = w_ / 68.0
    h_ = 105.0 * s
    pad = 10.0
    T.rr(ctx, x0 - pad, y0 - pad, w_ + 2 * pad, h_ + 2 * pad, 14)
    ctx.set_source_rgba(0.02, 0.05, 0.12, 0.74 * a)
    ctx.fill_preserve()
    ctx.set_line_width(2)
    ctx.set_source_rgba(*CYAN, 0.45 * a)
    ctx.stroke()

    def m(p):
        return x0 + p[0] * s, y0 + p[1] * s
    ctx.set_line_width(1.4)
    ctx.set_source_rgba(1, 1, 1, 0.32 * a)
    ctx.rectangle(x0, y0, w_, h_)
    ctx.move_to(x0, y0 + 52.5 * s)
    ctx.line_to(x0 + w_, y0 + 52.5 * s)
    ctx.stroke()
    ctx.arc(*m((34.0, 52.5)), 9.15 * s, 0, 2 * math.pi)
    ctx.stroke()
    for yb, sg in ((0.0, 1), (105.0, -1)):
        ctx.rectangle(x0 + 13.85 * s, y0 + (yb if sg > 0 else yb - 16.5) * s, 40.3 * s, 16.5 * s)
        ctx.rectangle(x0 + 24.85 * s, y0 + (yb if sg > 0 else yb - 5.5) * s, 18.3 * s, 5.5 * s)
    ctx.stroke()
    sp_ = tracks[star_key].pos(t)                                 # field of view
    yaw = math.atan2(cam.F[0], -cam.F[1])
    half = math.atan((W / 2) / cam.f)
    c = m(sp_)
    L = 34.0 * s
    g = cairo.RadialGradient(c[0], c[1], 0, c[0], c[1], L)
    g.add_color_stop_rgba(0, *CYAN, 0.42 * a)
    g.add_color_stop_rgba(1, *CYAN, 0.0)
    ctx.move_to(*c)
    for k in range(13):
        ang = yaw - half + 2 * half * k / 12
        ctx.line_to(c[0] + L * math.sin(ang), c[1] - L * math.cos(ang))
    ctx.close_path()
    ctx.set_source(g)
    ctx.save()
    ctx.rectangle(x0, y0, w_, h_)
    ctx.clip()
    ctx.fill()
    ctx.restore()
    for k_, _n in defenders:
        ctx.arc(*m(tracks[k_].pos(t)), 4.2, 0, 2 * math.pi)
        ctx.set_source_rgba(*T.RED, 0.95 * a)
        ctx.fill()
    ctx.arc(*m(tracks[gk_key].pos(t)), 4.2, 0, 2 * math.pi)
    ctx.set_source_rgba(*AMBER, 0.95 * a)
    ctx.fill()
    for k_, _n in attackers:
        ctx.arc(*m(tracks[k_].pos(t)), 4.2, 0, 2 * math.pi)
        ctx.set_source_rgba(*T.BLUE, a)
        ctx.fill()
    ctx.arc(*c, 6.5 + 1.2 * pulse(2.0), 0, 2 * math.pi)
    ctx.set_source_rgba(*CYAN, a)
    ctx.fill()
    b = ball(t)
    ctx.arc(*m(b), 3.0, 0, 2 * math.pi)
    ctx.set_source_rgba(1, 1, 1, a)
    ctx.fill_preserve()
    ctx.set_line_width(1.2)
    ctx.set_source_rgba(*T.BG, a)
    ctx.stroke()
    draw_text(ctx, "LIVE MAP", x0 + w_ / 2, y0 + h_ + pad + 24, "bold", 15, MUTED, 0.85 * a, align="center",
              spacing=2.5)


def pov_laser_trail(ctx, cam, ball, segs, t, k=1.0, rgb=CYAN, tail=0.45):
    """The ball's flight drawn as a laser in the POV."""
    for sg in segs:
        if sg["kind"] != "pass":
            continue
        t0, t1 = sg["t"]
        if not (t0 < t < t1 + 0.3):
            continue
        a = k * (1 - prog(t, t1, t1 + 0.3))
        te = min(t, t1)
        ts = max(t0, te - tail)
        pts = []
        for i in range(16):
            q = cam.proj(ball(ts + (te - ts) * i / 15))
            if q:
                pts.append((q[0], q[1], i / 15))
        if len(pts) < 2:
            continue
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for (xa, ya, ua), (xb, yb, ub) in zip(pts, pts[1:]):
            f = 0.25 + 0.75 * ub
            for w_, a_ in ((20, 0.10), (9, 0.26), (3.2, 1.0)):
                ctx.move_to(xa, ya)
                ctx.line_to(xb, yb)
                ctx.set_line_width(w_ * (0.5 + 0.5 * f))
                ctx.set_source_rgba(*rgb, a_ * a * f)
                ctx.stroke()


def make_out_hud(out_t):
    """Counter top right: pressers taken out of the game by the pass."""
    n_all = len(out_t)

    def hud(ctx, t):
        a = fade(t, 0.35, 0.6)
        if a <= 0:
            return
        x1, cy = W - MARGIN, 425.0
        times = sorted(out_t.values())
        n = sum(1 for v in times if t >= v)
        draw_text(ctx, "PRESSERS OUT", x1 - 250, cy - 20, "bold", 17, MUTED, 0.9 * a, spacing=2.5)
        pop = 0.0
        if n:
            pop = 1 - prog(t, times[n - 1], times[n - 1] + 0.25)
        size = 40 + 14 * pop
        draw_text(ctx, f"{n}", x1 - 250, cy + 22, "black", size, CYAN if n else MUTED, a)
        T.set_font(ctx, "black", size)
        wx = T.text_width(ctx, f"{n}")
        draw_text(ctx, f"/ {n_all}", x1 - 250 + wx + 10, cy + 22, "bold", 26, MUTED, 0.9 * a)
        for i in range(n_all):                                   # one pip per presser
            cx = x1 - 8 - (n_all - 1 - i) * 22
            ctx.new_path()
            if i < n:
                ctx.arc(cx, cy + 6, 7, 0, 2 * math.pi)
                ctx.set_source_rgba(*CYAN, a)
                ctx.fill()
            else:
                ctx.arc(cx, cy + 6, 6, 0, 2 * math.pi)
                ctx.set_source_rgba(*RED_L, 0.85 * a)
                ctx.fill()
    return hud


@register("zom14_beat_the_press")
def beat_the_press():
    POCKET = (40.8, 57.8)
    TURN_TO = (39.6, 50.8)
    RUN_END = (37.9, 27.6)
    CHIP_AT = (36.8, 18.8)
    star = (Track((37.6, 65.0)).move(1.0, 2.2, POCKET, ease=ease_io)
            .move(3.5, 4.5, TURN_TO, ease=lambda u: u)
            .move(4.55, 6.9, RUN_END, ctrl=((36.8, 47.6), (37.0, 38.0)), ease=sprint)
            .move(6.9, 7.9, CHIP_AT, ease=lambda u: u)
            .move(7.95, 8.9, (36.0, 15.4), ease=ease_out))
    GK0 = (34.3, 97.9)
    tr = dict(
        star=star,
        GK1=Track((34.0, 100.6)).move(0.0, 0.4, GK0, ease=ease_out).move(1.45, 1.75, (34.6, 97.9))
                                 .move(1.75, 2.05, (34.5, 97.4)),
        CB4=Track((19.5, 95.0)).move(0.3, 1.5, (18.0, 94.0)),
        CB5=Track((49.5, 95.0)).move(0.3, 0.9, (48.6, 95.9)).move(0.95, 1.25, (48.2, 96.0)),
        RB2=Track((62.5, 83.0)).move(0.8, 2.6, (61.0, 74.0)).move(3.5, 7.5, (60.0, 52.0)),
        LB3=Track((5.5, 83.0)).move(0.8, 2.6, (7.0, 74.0)).move(3.5, 7.5, (9.0, 54.0)),
        D6=Track((33.0, 87.5)).move(0.4, 1.4, (33.2, 86.0)).move(3.0, 6.5, (34.0, 74.0)),
        D8=Track((22.5, 75.0)).move(1.0, 2.0, (23.0, 72.0)).move(3.5, 7.5, (27.5, 48.0)),
        ST9=Track((33.0, 50.0)).move(3.0, 4.6, (34.0, 48.2)).move(5.45, 8.6, (32.5, 36.0), ease=ease_io),
        RW7=Track((57.5, 53.0)).move(3.6, 7.5, (57.0, 31.0), ease=ease_io),
        LW17=Track((10.5, 53.0)).move(3.6, 7.5, (11.5, 30.0), ease=ease_io),
        R9=Track((33.5, 91.5)).move(0.45, 1.2, (33.8, 90.6)).move(1.85, 2.45, (34.1, 94.2), ease=ease_in)
                              .move(2.45, 3.2, (34.8, 93.2), ease=ease_out),
        R11=Track((49.0, 88.0)).move(0.5, 1.25, (48.4, 92.6), ease=ease_io),
        R7=Track((20.0, 88.0)).move(0.5, 1.5, (19.4, 90.8)),
        R10=Track((36.0, 82.0)).move(0.4, 1.4, (35.4, 82.6)).move(3.0, 5.0, (37.0, 76.0)),
        R8=Track((25.5, 79.0)).move(0.5, 2.0, (24.6, 77.2)).move(3.2, 5.5, (26.5, 70.0)),
        R6=Track((40.5, 71.0)).move(1.0, 2.0, (38.8, 78.0), ease=ease_io).move(3.0, 5.0, (40.0, 67.0)),
        R4=Track((30.5, 46.0)).move(3.0, 4.6, (31.4, 45.0)).move(5.3, 7.6, (34.6, 25.0), ease=ease_in),
        R5=Track((41.2, 46.2)).move(3.6, 4.5, (41.6, 47.4)).move(4.75, 7.2, (40.2, 31.5), ease=ease_in)
                               .move(7.2, 8.2, (39.6, 25.5)),
        R3=Track((12.5, 47.0)).move(3.6, 7.5, (20.0, 34.0), ease=ease_io),
        R2=Track((55.5, 47.0)).move(3.6, 7.5, (50.5, 35.0), ease=ease_io),
        gk=Track((34.0, 2.6)).move(6.0, 6.9, (34.8, 4.6)).move(6.95, 7.9, (35.7, 10.2), ease=ease_in),
    )
    gk1, cb5, st9 = tr["GK1"], tr["CB5"], tr["ST9"]
    A1 = G.feet(gk1, 0.4, cb5.pos(0.95))
    B1 = G.feet(cb5, 0.95, gk1.pos(0.4))
    A2 = G.feet(cb5, 1.25, gk1.pos(1.75))
    B2 = G.feet(gk1, 1.75, cb5.pos(1.25))
    A3 = G.feet(gk1, 2.05, POCKET)
    B3 = G.feet(star, 3.45, gk1.pos(2.05), lead=0.6)
    TOUCH = G.feet(star, 3.62, TURN_TO, lead=0.8)
    A4 = G.feet(star, 4.5, st9.pos(4.85))
    B4 = G.feet(st9, 4.85, star.pos(4.5))
    A5 = G.feet(st9, 5.3, RUN_END)
    CHIP_FROM = G.feet(star, 7.9, (34.0, 0.0), lead=0.6)
    GOAL_PT = (33.4, 0.0, 1.55)
    ball = BallPath([
        dict(t=(0.0, 0.4), kind="carry", track=gk1, toward=cb5.pos(0.95)),
        dict(t=(0.4, 0.95), kind="pass", a=A1, b=B1),
        dict(t=(0.95, 1.25), kind="carry", track=cb5, toward=lambda t: gk1.pos(t)),
        dict(t=(1.25, 1.75), kind="pass", a=A2, b=B2),
        dict(t=(1.75, 2.05), kind="carry", track=gk1, toward=POCKET),
        dict(t=(2.05, 3.45), kind="pass", a=A3, b=B3, apex=3.6, ease=roll(0.55)),
        dict(t=(3.45, 3.62), kind="pass", a=B3, b=TOUCH, ease=lambda u: u),
        dict(t=(3.62, 4.5), kind="carry", track=star, toward=lambda t: star.pos(t + 0.3), lead=0.8),
        dict(t=(4.5, 4.85), kind="pass", a=A4, b=B4),
        dict(t=(4.85, 5.3), kind="carry", track=st9, toward=RUN_END, lead=0.6),
        dict(t=(5.3, 6.9), kind="pass", a=A5, b=G.feet(star, 6.9, CHIP_AT, lead=0.5), ease=roll(0.5)),
        dict(t=(6.9, 7.9), kind="carry", track=star, toward=lambda t: star.pos(t + 0.3), lead=0.8),
        dict(t=(7.9, 8.55), kind="shot", a=CHIP_FROM, b=GOAL_PT, apex=3.4, net=(33.2, -1.5, 1.1)),
    ])
    PRESSERS = ("R9", "R11", "R7", "R10", "R6", "R8")
    out_t = {}
    for k_ in PRESSERS:                                          # when the laser pass leaves each presser behind
        t_ = 2.05
        while t_ < 3.45 and ball(t_)[1] > tr[k_].pos(t_)[1] - 0.3:
            t_ += 0.01
        out_t[k_] = round(t_, 2)

    def under(ctx, t):
        hm = fade(t, 1.3, 1.55, 2.1, 2.35)
        if hm > 0:
            opps = [tr[k_].pos(t) for k_ in ("R9", "R11", "R7", "R10", "R8", "R6", "R4", "R5", "R3", "R2", "gk")]
            heatmap(ctx, opps, hm)
        bt = fade(t, 0.3, 0.45, 1.35, 1.55)                       # the keeper makes it a back three
        if bt > 0:
            pts = [P(*tr[k_].pos(t)) for k_ in ("CB4", "GK1", "CB5")]
            for w_, a_ in ((16, 0.16), (4, 0.85)):
                ctx.move_to(*pts[0])
                for p in pts[1:]:
                    ctx.line_to(*p)
                ctx.set_line_width(w_)
                ctx.set_source_rgba(*CYAN, a_ * bt)
                if w_ == 4:
                    ctx.set_dash([12, 9], -T.CLOCK[0] * 30)
                ctx.stroke()
                ctx.set_dash([])
        op = fade(t, 1.86, 1.93, 2.05, 2.12)                      # the options, as lasers
        if op > 0:
            g = gk1.pos(t)
            laser(ctx, g, tr["D6"].pos(t), RED_L, 0.8 * op, width=2.6, scan=False)
            cross_mark(ctx, lerp2(g, tr["D6"].pos(t), 0.76), op)
            laser(ctx, g, tr["CB4"].pos(t), WHITE, 0.45 * op, width=2.2, scan=False)
            laser(ctx, g, star.pos(t), CYAN, op * (0.85 + 0.15 * pulse(3.0)), width=3.4)

    def over(ctx, t):
        for k_ in PRESSERS:                                      # OUT badges on the pressers the pass beat
            u = prog(t, out_t[k_], out_t[k_] + 0.22)
            a = u * (1 - prog(t, 4.1, 4.4))
            if a <= 0:
                continue
            x, y = P(*tr[k_].pos(t))
            sc = 0.6 + 0.4 * ease_out_back(u)
            T.set_font(ctx, "black", 17)
            tw = T.text_width(ctx, "OUT", 1.5)
            bw, bh = (tw + 18) * sc, 26 * sc
            T.rr(ctx, x - bw / 2, y - 44 - bh / 2, bw, bh, bh / 2)
            ctx.set_source_rgba(*T.RED, 0.95 * a)
            ctx.fill()
            draw_text(ctx, "OUT", x, y - 44 + 6 * sc, "black", 17 * sc, WHITE, a, align="center", spacing=1.5)

    sp = dict(
        name="zom14_beat_the_press", kicker="CAM SKILLS · SPECIAL", title="BEAT THE PRESS",
        intro_title=["BEAT", "THE PRESS"], intro_jp="突破", view=(17.0, 34.0, 593.6, 50.9),
        cam_y=[(0.0, 51.0), (2.15, 51.0), (3.5, 33.0), (4.6, 26.0), (6.6, 6.0), (7.6, 0.5)],
        tracks=tr, ball=ball, trail_style="laser", trail_rgb=CYAN,
        attackers=[("GK1", "1"), ("CB4", "4"), ("CB5", "5"), ("D6", "6"), ("D8", "8"), ("ST9", "9"),
                   ("RW7", "7"), ("LW17", "17"), ("LB3", "3"), ("RB2", "2")],
        defenders=[("R9", "9"), ("R11", "11"), ("R7", "7"), ("R10", "10"), ("R8", "8"), ("R6", "6"),
                   ("R4", "4"), ("R5", "5"), ("R3", "3"), ("R2", "2")],
        steps=[(0.0, 1.0, "Step up", "The keeper joins the back line – 3 vs 2"),
               (0.95, 2.05, "Bait", "Pass and pass back – the press jumps"),
               (2.0, 3.5, "Laser", "The keeper's pass through the lines – 6 pressers out"),
               (3.45, 6.95, "One-two", "Half-turn, drive, wall pass with the 9"),
               (6.9, 9.6, "Chip", "Through on goal – over the keeper")],
        board_holds=[(0.42, 0.6, 0.1), (1.95, 1.25, 0.1), (3.47, 0.5, 0.1)],
        t_replay=1.8, t_stop=2.72, t_ins=2.77, tor_pos=(34, 27),
        fast=[(2.05, 3.45)],
        labels=[dict(text="keeper steps up", at=(36.2, 95.4), show=(0.1, 0.25, 1.0, 1.15), rgb=CYAN),
                dict(text="3 vs 2", at=(24.0, 99.6), show=(0.3, 0.42, 1.35, 1.5), rgb=CYAN, size=30,
                     align="right"),
                dict(text="the press jumps", at=(31.2, 92.6), show=(1.6, 1.75, 2.15, 2.3), rgb=RED_L, align="right"),
                dict(text="FREE SPACE", at=(44.2, 62.4), show=(1.45, 1.65, 2.15, 2.35), rgb=CYAN, size=30),
                dict(text="half-turn", at=(43.2, 56.2), show=(3.45, 3.6, 4.25, 4.4), rgb=CYAN),
                dict(text="one-two", at=(30.4, 50.2), show=(4.5, 4.65, 5.6, 5.75), rgb=BLUE_L, align="right"),
                dict(text="chip!", at=(39.8, 17.4), show=(7.85, 7.95, 8.7, 8.85), size=30)],
        runs=[dict(pts=((37.6, 65.0), (38.8, 62.0), (40.2, 59.8), POCKET), reveal=(0.85, 1.0), run=(1.0, 2.2),
                   show=(0.85, 1.0, 2.2, 2.35)),
              dict(pts=(TURN_TO, (36.8, 47.6), (37.0, 38.0), RUN_END), reveal=(4.4, 4.55), run=(4.55, 6.9),
                   show=(4.4, 4.55, 6.9, 7.05))],
        marks=[dict(a=(40.5, 71.0), b=(38.9, 77.4), show=(0.95, 1.05, 1.95, 2.05)),
               dict(a=(33.8, 90.6), b=(34.1, 93.6), show=(1.75, 1.85, 2.3, 2.4))],
        under=under, over=over, hud=make_out_hud(out_t),
        kicks=[("GK1", 0.4, B1), ("CB5", 1.25, B2), ("GK1", 2.05, POCKET), ("ST9", 4.85, A4),
               ("ST9", 5.3, RUN_END)],
        dive=1.0,
        hook=dict(t=3.35, lines=["1 PASS.", "6 PRESSERS OUT."]),
        pov_sub="How Isagi beat the press",
    )
    ATT, DEF = sp["attackers"], sp["defenders"]
    sp["pov"] = dict(
        look=[(1.8, "ball", 3.0), (2.3, "ball", 2.0), (2.5, "ball", 2.0), (2.62, (33.0, 32.0, 0.0), -1.0),
              (2.82, (33.0, 32.0, 0.0), -1.0), (3.0, "ball", 0.0), (3.4, "ball", -10.0),
              (3.62, (38.5, 40.0, 0.0), -6.0), (4.3, "ST9", -6.0), (4.6, "ST9", -6.0),
              (5.0, (37.6, 30.0, 0.0), -4.0), (6.5, "ball", -8.0), (6.95, "gk", -5.0), (7.75, "gk", -6.0),
              (8.1, (33.4, 0.5, 1.5), 0.0), (8.9, (33.4, 0.5, 1.0), -2.0)],
        fov=[(1.8, 34.0), (2.2, 36.0), (2.5, 44.0), (2.62, 64.0), (2.72, 72.0), (2.8, 64.0), (3.0, 52.0), (3.4, 56.0),
             (6.9, 54.0), (7.9, 50.0), (8.4, 48.0)],
        shakes=[(3.45, 8.0, 0.25), (6.9, 8.0, 0.25), (7.9, 12.0, 0.3)],
        labels=[dict(at="R5", z=2.5, text="HIGH LINE", stop=True, out=2.95, rgb=RED_L, size=28),
                dict(at="ST9", text="ONE-TWO", stop=True, out=2.95, size=34, spacing=4),
                dict(at=(37.8, 34.0), z=0.9, text="SPACE", stop=True, out=2.95, rgb=CYAN, size=40)],
        lines=[dict(a=(12.0, 46.2), b=(56.0, 46.2), stop=True, out=2.95, rgb=RED_L)],
        zones=[dict(quad=[(34.4, 43.8), (41.4, 43.8), (41.0, 29.0), (34.8, 29.0)], stop=True, out=2.95)],
        runs=[dict(pts=(TURN_TO, (36.8, 47.6), (37.0, 38.0), RUN_END), stop=True, out=2.95, rgb=CYAN)],
        rings=[dict(at=RUN_END, stop=True, out=2.95)],
        impacts=[dict(t=3.45, at=(*B3, Z0), sfx="トンッ", size=0.45, sfx_pos=(320, 1420)),
                 dict(t=4.5, at=(*A4, Z0), size=0.35),
                 dict(t=6.9, at=(*RUN_END, Z0), size=0.4),
                 dict(t=7.9, at=(*CHIP_FROM, Z0), sfx="フワッ", size=0.8, sfx_pos=(640, 1280))],
        legs=[dict(t=4.5, at=(*A4, Z0), side=1, follow=(-200, -160)),
              dict(t=7.9, at=(*CHIP_FROM, Z0), side=1, follow=(-120, -300))],
        highlight=["ST9", "R5"], focus=(37.9, 27.6, 0.4),
        air=lambda ctx, cam, t, k, S1, seen: pov_laser_trail(ctx, cam, ball, ball.segs, t, k),
        screen=lambda ctx, cam, t, t_out: minimap(ctx, cam, t, tr, ball, ATT, DEF, a=fade(t, 1.85, 2.1)),
        vision=vision_cam((42.6, 66.0, 8.0), (37.6, 30.0, 0.0), fov=56.0, t=2.77, miss=(*RUN_END, Z0)),
        vision_ground=lambda ctx, cam, t, k: (
            G.V.ground_path(ctx, cam, G.bez_pts((TURN_TO, (36.8, 47.6), (37.0, 38.0), RUN_END), 0.0, 1.0, 24),
                            0.14, (*CYAN, 0.95), dash=(0.9, 0.6), flat=False, min_px=4),
            G.V.ground_ring(ctx, cam, RUN_END, 1.0, 0.08, (*CYAN, 0.95), flat=False)),
    )
    return sp


if __name__ == "__main__":
    G.main()
