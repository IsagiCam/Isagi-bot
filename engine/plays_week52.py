"""Week of 21.12.2026 (four posts: Mon, Wed, Thu, Fri 10:00). Built with gen_plays (board first, rewind, POV).

zom11_find_the_space  - topical: inspired by Havertz finding the space for Arsenal's 3-1 vs Man United (20.12.2026)
"""
import math

import cairo

import gen_plays as G
import tactics as T
from gen_plays import AMBER, BLUE_L, RED_L, Z0, BallPath, look_angles, register
from plays_kette import roll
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


if __name__ == "__main__":
    G.main()
