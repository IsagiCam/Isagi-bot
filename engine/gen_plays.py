"""Generic builder for Joni's format (15.12.2026): the whole play from above until the goal, rewind, then the
11's POV as a replay with metavision stop, puzzle and DEADLY CREATION.

A video is described by a spec (dict). build(spec) returns a pov_plays.PovVideo, rendered by pov_plays.frame.
CLI: python3 plays_week52.py <name> info|check|at <dir> <t...>|frames <dir> [workers]
"""
import itertools
import math
import os
import sys

import cairo

import pov as V
import pov_plays as PP
import puzzle as PZ
import tactics as T
from plays_kette import arc3, roll
from replay import Warp, WarpTrack
from tactics import (CLOCK, CYAN, FPS, MUTED, W, WHITE, P, Play, bez_pts, clamp, draw_text, ease_io,
                     ease_out, ease_out_back, fade, lerp, lerp2, prog, pulse, ripple, run_path, sprint, stroke_poly)

BLUE_L = (0.58, 0.74, 1.0)
RED_L = (1.0, 0.62, 0.64)
AMBER = T.AMBER
Z0 = 0.11


def feet(tr, t, toward, lead=0.7):
    p = tr.pos(t)
    d = (toward[0] - p[0], toward[1] - p[1])
    n = math.hypot(*d) or 1.0
    return (p[0] + d[0] * lead / n, p[1] + d[1] * lead / n)


def unit(a, b):
    d = (b[0] - a[0], b[1] - a[1])
    n = math.hypot(*d) or 1.0
    return (d[0] / n, d[1] / n)


# ------------------------------------------------------------------ ball
class BallPath:
    """segs: dicts with t=(t0, t1) and kind
    carry: track, toward (point or f(t)), lead   - ball at the feet of a player
    pass:  a, b (x, y[, z]), apex (m, 0 = on the ground), ease (default roll(0.6))
    shot:  a, b (goal point x, 0, z), net (x, y<0, z), apex"""

    def __init__(self, segs):
        self.segs = sorted(segs, key=lambda s: s["t"][0])

    @staticmethod
    def p3(p):
        return p if len(p) == 3 else (p[0], p[1], Z0)

    def at(self, s, t):
        t0, t1 = s["t"]
        k = s["kind"]
        if k == "carry":
            tow = s["toward"](t) if callable(s["toward"]) else s["toward"]
            x, y = feet(s["track"], t, tow, s.get("lead", 0.7))
            return (x, y, Z0)
        a, b = self.p3(s["a"]), self.p3(s["b"])
        if k == "pass":
            u = s.get("ease", roll(0.6))(prog(t, t0, t1))
            return arc3(a, b, s.get("apex", 0.0), u)
        if t <= t1:                                             # shot
            return arc3(a, b, s.get("apex", 0.0), ease_out(prog(t, t0, t1), 1.4))
        n = s.get("net", (b[0], -1.5, max(0.3, b[2] - 0.4)))
        u = ease_out(prog(t, t1, t1 + 0.35))
        return (lerp(b[0], n[0], u), lerp(b[1], n[1], u), lerp(b[2], n[2], u))

    def __call__(self, t):
        prev = None
        for s in self.segs:
            t0, t1 = s["t"]
            if t < t0:
                return self.at(prev, prev["t"][1]) if prev else self.at(s, t0)
            if t <= t1 or s is self.segs[-1]:
                return self.at(s, t)
            prev = s
        return self.at(self.segs[-1], t)

    def goal_time(self):
        s = self.segs[-1]
        t = s["t"][0]
        while t < s["t"][1] + 0.4:
            if self(t)[1] <= 0:
                return round(t, 3)
            t += 0.002
        return s["t"][1]


def board_pt(p3, lift=0.6):
    x, y = P(p3[0], p3[1])
    return (x, y - lift * (p3[2] - Z0) * 11 * T.S / 14.0)


def polyline(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)


def pass_trail(ctx, ball, t0, t1, t, alpha, rgb=WHITE, width=4.0, style="line"):
    """The ball's path on the board, drawn behind it (style: line, laser, dots)."""
    if t <= t0 or alpha <= 0:
        return
    te = min(t, t1)
    n = max(2, int((te - t0) / 0.015))
    pts = [board_pt(ball(t0 + (te - t0) * i / n)) for i in range(n + 1)]
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if style == "dots":
        for i, p in enumerate(pts[::3]):
            ctx.arc(p[0], p[1], 3.2, 0, 2 * math.pi)
            ctx.set_source_rgba(*rgb, 0.85 * alpha)
            ctx.fill()
        return
    if style == "laser":
        for w_, a_ in ((18, 0.10), (9, 0.25), (3.2, 1.0)):
            polyline(ctx, pts)
            ctx.set_line_width(w_)
            ctx.set_source_rgba(*rgb, a_ * alpha)
            ctx.stroke()
        polyline(ctx, pts)
        ctx.set_line_width(1.2)
        ctx.set_source_rgba(1, 1, 1, 0.9 * alpha)
        ctx.stroke()
        return
    polyline(ctx, pts)
    ctx.set_line_width(width * 2.6)
    ctx.set_source_rgba(*rgb, 0.16 * alpha)
    ctx.stroke()
    polyline(ctx, pts)
    ctx.set_line_width(width)
    ctx.set_source_rgba(*rgb, 0.85 * alpha)
    ctx.stroke()


def dashed_arc(ctx, a3, b3, apex, alpha, rgb=WHITE):
    if alpha <= 0:
        return
    pts = [board_pt(arc3(BallPath.p3(a3), BallPath.p3(b3), apex, i / 30)) for i in range(31)]
    polyline(ctx, pts)
    ctx.set_dash([12, 10], -CLOCK[0] * 30)
    ctx.set_line_width(3.5)
    ctx.set_source_rgba(*rgb, 0.75 * alpha)
    ctx.stroke()
    ctx.set_dash([])
    T.arrow_head(ctx, b3[:2], lerp2(a3[:2], b3[:2], 0.9), rgb, 0.75 * alpha, size=16)


def win(t, w):
    """Fade for a label/overlay window (t_in, t_out) or (in0, in1, out0, out1)."""
    if len(w) == 2:
        return fade(t, w[0], w[0] + 0.18, w[1] - 0.18, w[1])
    return fade(t, *w)


# ------------------------------------------------------------------ board play
def build_base(sp):
    tr = sp["tracks"]
    ball = sp["ball"]
    goal_t = ball.goal_time()
    sp["goal_t"] = goal_t

    def under(ctx, t):
        keep = 1 - prog(t, goal_t + 0.6, goal_t + 0.9)
        for s in ball.segs:
            if s["kind"] in ("pass", "shot"):
                ripple(ctx, s["a"][:2], t, s["t"][0])
                pass_trail(ctx, ball, s["t"][0], s["t"][1], t, keep, sp.get("trail_rgb", WHITE),
                           style=sp.get("trail_style", "line"))
        for r in sp.get("runs", []):
            run_path(ctx, list(r["pts"]), t, r["reveal"], r["run"], r.get("ease", sprint), win(t, r["show"]),
                     rgb=r.get("rgb", CYAN))
        for a in sp.get("arcs", []):                             # announced passes
            dashed_arc(ctx, a["a"], a["b"], a.get("apex", 0.0), win(t, a["show"]), a.get("rgb", WHITE))
        for m in sp.get("marks", []):                            # short dashed hints (defenders moving)
            from plays_zom import arrow_line
            arrow_line(ctx, m["a"], m["b"], m.get("rgb", T.RED), win(t, m["show"]))
        if sp.get("under"):
            sp["under"](ctx, t)

    def over(ctx, t):
        for lab in sp.get("labels", []):
            a = win(t, lab["show"])
            if a > 0:
                x, y = P(*lab["at"])
                draw_text(ctx, lab["text"], x, y, "semi", lab.get("size", 24), lab.get("rgb", WHITE), a,
                          align=lab.get("align", "left"))
        if sp.get("over"):
            sp["over"](ctx, t)

    def cam_y(t):
        return V.keys(t, sp["cam_y"])

    play = Play(
        name=sp["name"], kicker=sp["kicker"], title=sp["title"], intro_kicker=sp["kicker"] + " · POV",
        intro_title=sp["intro_title"], intro_jp=sp.get("intro_jp", "空間"), view=sp["view"],
        steps=sp["steps"], end_t=99.0, end_lines=("", "", ""), dur=goal_t + 1.2,
        holds=[(0.3, 0.8, 0.1)], star=tr["star"], keeper=tr["gk"],
        defenders=[(tr[k], n) for k, n in sp["defenders"]], attackers=[(tr[k], n) for k, n in sp["attackers"]],
        ball=lambda t: ball(t)[:2], ball_h=lambda t: 0.6 * (ball(t)[2] - Z0),
        fast_ball=sp.get("fast", []), goal_t=goal_t, goal_pos=ball.segs[-1]["b"][:2], tor_pos=sp["tor_pos"],
        tags=[(tr["star"], "CAM", 0.0, 1.0, True)], under=under, over=over, cam_y=cam_y, hud=sp.get("hud"))
    play.goal_word = "GOAL!"
    play.intro_sub = "CAM with a striker's hunger"
    play.tracks = tr
    return play


def build_replay(sp):
    base = build_base(sp)
    goal_t = sp["goal_t"]
    w = Warp(t_end=round(goal_t + 1.02, 3), t_replay=sp["t_replay"], rewind=0.9)
    tr = {k: WarpTrack(v, w) for k, v in base.tracks.items()}
    fin = round(w.scene(goal_t) + 0.3, 3)

    def under(ctx, t):
        base.under(ctx, w(t))

    def over(ctx, t):
        r = w.rewinding(t)
        if r < 1:
            ctx.push_group()
            base.over(ctx, w(t))
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(1 - r)
        if r > 0:                                               # the board rewinds like a tape
            ctx.rectangle(0, 580, W, 882)
            ctx.set_source_rgba(0.02, 0.05, 0.12, 0.35 * r)
            ctx.fill()
            for i in range(14):
                y = 600 + ((i * 67 + CLOCK[0] * 900) % 860)
                ctx.rectangle(0, y, W, 3)
                ctx.set_source_rgba(1, 1, 1, 0.07 * r)
                ctx.fill()
            T.set_font(ctx, "black", 64)
            x_word = W / 2 + 30 - T.text_width(ctx, "REWIND", 3) / 2
            for dx in (0, 30):
                x0 = x_word - 88 + dx
                ctx.move_to(x0, 1018)
                ctx.line_to(x0 + 30, 1000)
                ctx.line_to(x0 + 30, 1036)
                ctx.close_path()
                ctx.set_source_rgba(*CYAN, r)
                ctx.fill()
            draw_text(ctx, "REWIND", W / 2 + 30, 1040, "black", 64, WHITE, r, align="center", spacing=3)
            draw_text(ctx, "now through the 11's eyes", W / 2, 1100, "semi", 32, CYAN, r, align="center")

    hud = sp.get("hud")
    steps = [(a, min(b, w.t_end) if i == len(sp["steps"]) - 1 else b, ti, su)
             for i, (a, b, ti, su) in enumerate(sp["steps"])]
    steps[-1] = (steps[-1][0], w.t_end, steps[-1][2], steps[-1][3])
    steps.append((w.t_end - 0.05, fin + 9.0, "The 11's view", sp.get("pov_sub", "How Isagi saw it – before the goal")))
    holds = [tuple(x) for x in sp["board_holds"]] + [
        (round(goal_t + 0.08, 3), 0.5, 0.0), (w.jump, 1.0, 0.0), (w.scene(sp["t_stop"]), 0.9, 0.08),
        (w.scene(sp["t_ins"]), 3.0, 0.0), (fin, 3.6, 0.0)]
    if sp.get("orbit"):                                         # bullet time: frozen moment, camera orbits the 11
        holds.append((w.scene(sp["orbit"]["t"]), sp["orbit"]["dur"], 0.0))
    for h in sp.get("pov_holds", []):                           # slow motion inside the POV replay (play time -> scene)
        holds.append((round(w.scene(h[0]), 3),) + tuple(h[1:]))
    if sp.get("drone"):                                         # drone flight first, then into the 11's eyes
        holds.append((w.scene(sp["drone"]["t_end"]), sp["drone"].get("wipe", 0.8), 0.0))
    play = Play(
        name=sp["name"], kicker=base.kicker, title=base.title, intro_kicker=base.intro_kicker,
        intro_title=base.intro_title, intro_jp=base.intro_jp, view=base.view, steps=steps,
        end_t=99.0, end_lines=("", "", ""), dur=fin + 0.02, holds=holds,
        star=tr["star"], keeper=tr["gk"], defenders=[(tr[k], n) for k, n in sp["defenders"]],
        attackers=[(tr[k], n) for k, n in sp["attackers"]],
        ball=lambda t: base.ball(w(t)), ball_h=lambda t: base.ball_h(w(t)), fast_ball=sp.get("fast", []),
        goal_t=goal_t, goal_pos=base.goal_pos, tor_pos=sp["tor_pos"], tags=[(tr["star"], "CAM", 0.0, 1.0, True)],
        under=under, over=over, cam_y=lambda t: base.cam_y(w(t)),
        hud=(lambda ctx, t: hud(ctx, w(t))) if hud else None)
    play.goal_word = "GOAL!"
    play.intro_sub = "CAM with a striker's hunger"
    play.tracks, play.base_tracks, play.warp, play.fin_t = tr, base.tracks, w, fin
    return play


# ------------------------------------------------------------------ POV
def look_angles(eye, tgt):
    dx, dy, dz = tgt[0] - eye[0], tgt[1] - eye[1], tgt[2] - eye[2]
    return math.degrees(math.atan2(dx, -dy)), math.degrees(math.atan2(dz, math.hypot(dx, dy)))


def build(sp):
    play = build_replay(sp)
    Wp, base, wtr = play.warp, play.base_tracks, play.tracks
    J, FIN = Wp.jump, play.fin_t
    ball = sp["ball"]
    star = base["star"]
    goal_t = sp["goal_t"]
    pv = sp["pov"]
    RECT = (90.0, 610.0, 900.0, 720.0)
    STOP = Wp.scene(sp["t_stop"])
    S1 = play.hold_window(STOP)[0]

    def seen(start, t, out_t):
        return prog(CLOCK[0], start - 0.15, start + 0.3) * (1 - prog(t, out_t, out_t + 0.2))

    def target3(tg, t):
        if isinstance(tg, str):
            if tg == "ball":
                return ball(t)
            p = base[tg].pos(t)
            return (p[0], p[1], 0.9)
        if callable(tg):
            return tg(t)
        return tg if len(tg) == 3 else (tg[0], tg[1], 0.0)

    LOOK = pv["look"]                                          # (t, target, pitch offset)

    def aim(t, eye):
        if t <= LOOK[0][0]:
            y, p = look_angles(eye, target3(LOOK[0][1], t))
            return y, p + LOOK[0][2]
        for (t0, g0, o0), (t1, g1, o1) in zip(LOOK, LOOK[1:]):
            if t < t1:
                y0, p0 = look_angles(eye, target3(g0, t))
                y1, p1 = look_angles(eye, target3(g1, t))
                y1 = y0 + ((y1 - y0 + 180) % 360 - 180)
                u = ease_io(prog(t, t0, t1))
                return lerp(y0, y1, u), lerp(p0 + o0, p1 + o1, u)
        y, p = look_angles(eye, target3(LOOK[-1][1], t))
        return y, p + LOOK[-1][2]

    FOVK = pv.get("fov", [(0.0, 54.0)])
    SHAKES = pv.get("shakes", [])

    def cam(t, t_out, env):
        t = Wp(t)
        x, y = star.pos(t)
        bob, roll_ = V.head_motion(star, t, 0.04)
        eye = (x, y, V.EYE + bob)
        yaw, pitch = aim(t, eye)
        pitch = clamp(pitch, -38.0, 45.0)
        fov = V.keys(t, FOVK) * (1 - 0.04 * env)
        sh = [V.shake(t, *s) for s in SHAKES]
        return V.Cam.angles(eye, yaw, pitch, fov, roll_, (sum(q[0] for q in sh), sum(q[1] for q in sh)))

    def ground(ctx, cam, t, k):
        t = Wp(t)
        for g in pv.get("rings", []):                          # where the ball / a run will arrive
            a = k * (seen(S1, t, g["out"]) if g.get("stop") else win(t, g["show"]))
            if a > 0:
                V.ground_ring(ctx, cam, g["at"], 0.9 + 0.2 * pulse(2.0), 0.06, (*g.get("rgb", CYAN), 0.9 * a),
                              flat=False)
                V.ground_disc(ctx, cam, g["at"], 0.2, (*g.get("rgb", CYAN), 0.9 * a))
        for r in pv.get("runs", []):
            a = k * (seen(S1, t, r["out"]) if r.get("stop") else win(t, r["show"]))
            if a > 0:
                pts = bez_pts(r["pts"], 0.0, 1.0, 30)
                V.ground_path(ctx, cam, pts, 0.13, (*r.get("rgb", BLUE_L), 0.95 * a), dash=(0.9, 0.6),
                              offset=-CLOCK[0] * 4, flat=False, min_px=4)
                V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.0, (*r.get("rgb", BLUE_L), 0.95 * a))
        for ln in pv.get("lines", []):                         # pass lines on the grass
            a = k * (seen(S1, t, ln["out"]) if ln.get("stop") else win(t, ln["show"]))
            if a > 0:
                fr = ln["a"](t) if callable(ln["a"]) else ln["a"]
                V.ground_path(ctx, cam, [fr, ln["b"]], 0.1, (*ln.get("rgb", CYAN), 0.9 * a), dash=(0.7, 0.45),
                              offset=-CLOCK[0] * 3, flat=False, min_px=4)
        for z in pv.get("zones", []):
            a = k * (seen(S1, t, z["out"]) if z.get("stop") else win(t, z["show"]))
            if a > 0:
                quad = z["quad"](t) if callable(z["quad"]) else z["quad"]
                V.ground_zone(ctx, cam, quad, a)
        if pv.get("ground"):
            pv["ground"](ctx, cam, t, k, S1, seen)

    def air(ctx, cam, t, k):
        t = Wp(t)
        for lab in pv.get("labels", []):
            a = k * (seen(S1, t, lab["out"]) if lab.get("stop") else win(t, lab["show"]))
            if a > 0:
                p = target3(lab["at"], t)
                V.label3(ctx, cam, (p[0], p[1], lab.get("z", 2.7)), lab["text"], lab.get("rgb", BLUE_L), a,
                         size=lab.get("size", 34), spacing=lab.get("spacing", 4))
        if pv.get("air"):
            pv["air"](ctx, cam, t, k, S1, seen)

    def screen(ctx, cam, t, t_out):
        t = Wp(t)
        for im in pv.get("impacts", []):
            c = cam.proj(target3(im["at"], im["t"]))
            if c:
                V.impact(ctx, c[:2], t, im["t"], im.get("sfx"), sfx_pos=im.get("sfx_pos"), size=im.get("size", 0.7),
                         life=im.get("life", 0.5))
        for lg in pv.get("legs", []):
            c = cam.proj(target3(lg["at"], lg["t"]))
            if c:
                tc = lg["t"]
                sw = V.keys(t, [(tc - 0.1, -1.0), (tc, 0.0), (tc + 0.12, 1.0)], ease=V.linear)
                V.pov_leg(ctx, c[:2], sw, side=lg.get("side", 1), follow=lg.get("follow", (-130, -340)))
        pos, vel, _ = V.body_state(star, t)
        s = 0.34 * clamp((math.hypot(*vel) - 5.0) / 3.5)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=71)
        if pv.get("screen"):
            pv["screen"](ctx, cam, t, t_out)

    # poses: every head turns to the ball; kickers swing; the keeper dives at the shot
    watch = lambda t: {"face_ball": True}             # noqa: E731
    poses = {wtr[k]: watch for k in wtr if k not in ("star",)}
    for kk in sp.get("kicks", []):
        trk, tc, face = kk

        def kick_pose(t, tc=tc, face=face, trk=trk, prev=poses.get(wtr[trk])):
            t = Wp(t)
            if tc - 0.16 <= t <= tc + 0.25:
                p = base[trk].pos(t)
                ex = {"face": unit(p, face)}
                k = V.keys(t, [(tc - 0.12, 0.0), (tc - 0.05, 0.6), (tc, 1.0), (tc + 0.2, 0.0)], ease=V.linear)
                if k > 0:
                    ex["kick"] = k
                return ex
            return {"face_ball": True}
        poses[wtr[trk]] = kick_pose
    shot = ball.segs[-1]
    dive = sp.get("dive", -1.0)

    def gk_pose(t):
        t = Wp(t)
        if t < shot["t"][0] + 0.06:
            return {"face_ball": True}
        return {"face": (0.0, 1.0), "dive": 0.9 * ease_out(prog(t, shot["t"][0] + 0.06, shot["t"][0] + 0.34), 2.0),
                "dive_dir": dive}
    poses[wtr["gk"]] = gk_pose

    hl = [wtr[k] for k in pv.get("highlight", [])] + ["ball"]
    fk = pv.get("focus")
    seg = PP.Seg(wtr["star"], "POV · 11", cam, ground, air, screen, highlight=hl,
                 focus=(lambda t: target3(fk, Wp(t))) if fk else None)

    cache = {}
    vis = pv["vision"]

    def vision(**kw):
        a = dict(vis, **kw)
        vc = V.Cam.angles(a["pos"], a["yaw"], a["pitch"], a["fov"], 0.0, a.get("shift", (0.0, -30.0)))
        vg = pv.get("vision_ground")

        def g(ctx, cam_, t, k):
            if vg:
                vg(ctx, cam_, Wp(t), k)
        vseg = PP.Seg(wtr["star"], None, lambda t, t_out, env: vc, g)
        gt, vid.goal_t = vid.goal_t, None
        pic = V.render_pov(vid, vseg, Wp.scene(a["t"]), 0.0)
        vid.goal_t = gt
        m = vc.proj(target3(a["miss"], a["t"]))
        return pic, (m[0], m[1])

    def show():
        if "show" not in cache:
            pic, miss = vision()
            cache["show"] = PZ.PuzzleShow(pic, RECT, miss)
        return cache["show"]

    T_INS = Wp.scene(sp["t_ins"])

    def insert_fn(v, tau, t_out, p):
        before = v.scene(seg, T_INS, t_out) if p < 0.1 else None
        return show().insert(before, p, t_out)

    def finale_fn(v, tau, t_out, p):
        before = v.scene(seg, FIN, t_out) if p < 0.06 else None
        return show().finale(before, p, t_out)

    fast = [(Wp.scene(a), Wp.scene(b)) for a, b in sp.get("fast", [])]
    trans = [dict(th=J, kind="zoom", l1="POV", l2="THE 11"), dict(th=T_INS, kind="custom", fn=insert_fn),
             dict(th=FIN, kind="custom", fn=finale_fn)]
    segs = [(0.0, PP.BOARD), (J, seg)]
    dr = sp.get("drone")
    drone_seg = None
    if dr:
        nobody_d = object()

        def drone_cam(t, t_out, env):
            t = Wp(t)
            b = ball(t)
            fx = lerp(b[0], 34.0, dr.get("centre", 0.35))
            pos = (fx, b[1] + dr.get("back", 17.0), dr.get("height", 22.0))
            yaw, pitch = look_angles(pos, (lerp(b[0], 34.0, 0.2), b[1] - dr.get("ahead", 10.0), 0.0))
            return V.Cam.angles(pos, yaw, pitch, dr.get("fov", 62.0))

        def drone_air(ctx, cam_, t, k):
            if dr.get("air"):
                dr["air"](ctx, cam_, Wp(t), k)
        drone_seg = PP.Seg(nobody_d, dr.get("tag", "DRONE CAM"), drone_cam, None, drone_air)
        T_DR = Wp.scene(dr["t_end"])
        segs = [(0.0, PP.BOARD), (J, drone_seg), (T_DR, seg)]
        def board_to_drone(v, tau, t_out, p):
            sa, sb = v.scene(PP.BOARD, tau, t_out), v.scene(drone_seg, tau, t_out)
            CLOCK[0] = t_out
            return V.wipe_transition(sa, sb, p, dr.get("l1", "DRONE"), dr.get("l2"))
        trans[0] = dict(th=J, kind="custom", fn=board_to_drone, mark_y=1508)
        trans.append(dict(th=T_DR, kind="wipe", l1="POV", l2="THE 11"))
    orb = sp.get("orbit")
    if orb:
        T_ORB = Wp.scene(orb["t"])
        nobody = object()

        def orbit_seg(p):
            sx, sy = star.pos(orb["t"])
            u = ease_io(p)
            ang = math.radians(lerp(orb["a0"], orb["a1"], u))
            rad = orb.get("radius", 6.0) * (1 - 0.12 * math.sin(math.pi * u))
            cpos = (sx + rad * math.sin(ang), sy - rad * math.cos(ang), orb.get("height", 2.2))
            yaw, pitch = look_angles(cpos, (sx, sy, orb.get("look_z", 1.0)))
            oc = V.Cam.angles(cpos, yaw, pitch, orb.get("fov", 52.0))

            def og(ctx, cam_, t, k):
                if orb.get("ground"):
                    orb["ground"](ctx, cam_, orb["t"], k)
            return PP.Seg(nobody, None, lambda t, t_out_, env: oc, og)

        def orbit_fn(v, tau, t_out, p):
            surf = V.render_pov(v, orbit_seg(p), T_ORB, t_out)
            ctx = PP.context(surf)
            a = fade(p, 0.0, 0.08, 0.9, 1.0)
            V.outlined_text(ctx, orb.get("label", "BULLET TIME"), W / 2, 1390, "black", 64, WHITE, a, spacing=4)
            V.outlined_text(ctx, orb.get("sub", ""), W / 2, 1450, "semi", 32, CYAN, a)
            return surf
        trans.append(dict(th=T_ORB, kind="custom", fn=orbit_fn, mark_y=1508))
    vid = PP.PovVideo(play, lambda t: ball(Wp(t)), segs, trans,
                      stops=[STOP], poses=poses, goal_t=Wp.scene(goal_t), fast=fast)
    vid.goal_text = False
    vid.show, vid.vision, vid.rect = show, vision, RECT
    hk = sp.get("hook")
    if hk and "drone_t" in hk and drone_seg is not None:
        vid.hook = dict(seg=drone_seg, t=Wp.scene(hk["drone_t"]), lines=hk["lines"])
    elif hk and "orbit_p" in hk:
        vid.hook = dict(seg=orbit_seg(hk["orbit_p"]), t=T_ORB, lines=hk["lines"])
    elif hk:
        vid.hook = dict(seg=seg, t=Wp.scene(hk["t"]), lines=hk["lines"])
    return vid


# ------------------------------------------------------------------ CLI
VIDEOS = {}


def register(name):
    def deco(fn):
        VIDEOS[name] = lambda: build(fn())
        return fn
    return deco


def check(v):
    play = v.play
    tracks = [(play.star, "CAM"), (play.keeper, "GK")] + [(tr, "A" + n) for tr, n in play.attackers] + \
             [(tr, "D" + n) for tr, n in play.defenders]
    pp = []
    t = 0.0
    while t < play.dur:
        pos = [(n, tr.pos(t)) for tr, n in tracks]
        for (na, pa), (nb, pb) in itertools.combinations(pos, 2):
            pp.append((round(math.dist(pa, pb), 2), round(t, 2), na, nb))
        t += 0.02
    print("closest players (need >= 2.9 m):", sorted(pp)[:6])


def _render_range(args):
    name, outdir, idx = args
    v = VIDEOS[name]()
    for i in idx:
        PP.frame(v, i / FPS).write_to_png(os.path.join(outdir, f"{i:04d}.png"))
    return len(idx)


def main():
    """Called from a spec module (e.g. plays_week52.py) after its videos are registered."""
    name, mode = sys.argv[1], sys.argv[2]
    v = VIDEOS[name]()
    if mode == "info":
        PP.info(v)
        print("goal (scene)", v.play.goal_t, "replay jump", v.play.warp.jump)
    elif mode == "check":
        check(v)
    elif mode == "at":
        out = sys.argv[3]
        os.makedirs(out, exist_ok=True)
        for st in sys.argv[4:]:
            PP.frame(v, float(st)).write_to_png(os.path.join(out, f"{name}_at_{float(st):05.2f}.png"))
    elif mode == "frames":
        out = sys.argv[3]
        workers = int(sys.argv[4]) if len(sys.argv) > 4 else 2
        os.makedirs(out, exist_ok=True)
        n = int(round(v.play.dur_total * FPS))
        chunks = [list(range(k, n, workers)) for k in range(workers)]
        from multiprocessing import Pool
        with Pool(workers) as pool:
            pool.map(_render_range, [(name, out, c) for c in chunks])
        print(f"{name}: {n} frames")

