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


if __name__ == "__main__":
    G.main()
