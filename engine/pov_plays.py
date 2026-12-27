#!/usr/bin/env python3
"""POV videos: the tactics board dives into a player's eyes.

python3 pov_plays.py <video> info
python3 pov_plays.py <video> check
python3 pov_plays.py <video> scenes <outdir> <scene_time> ...   (first output frame reaching that scene time)
python3 pov_plays.py <video> at <outdir> <output_time> ...
python3 pov_plays.py <video> frames <outdir> [workers]
"""
import itertools
import math
import os
import sys

import cairo

import pov as V
import tactics as T
from plays import raumdeuter
from plays_zom import offside, zone
from tactics import (BLUE, CLOCK, CYAN, FPS, INTRO, W, WHITE, YELLOW, Play, Track, angle_to, arrow_head, bez_pts,
                     clamp, draw_cone, ease_io, ease_out, ease_out_cubic, fade, lerp, lerp2, prog, pulse,
                     ripple, sprint, stroke_poly)

BOARD = "board"


class Seg:
    def __init__(self, eye, tag, cam, ground=None, air=None, screen=None, highlight=(), focus=None):
        self.eye, self.tag, self.cam = eye, tag, cam
        self.ground, self.air, self.screen = ground, air, screen
        self.highlight = highlight if callable(highlight) else list(highlight)
        self.focus = focus


class PovVideo:
    def __init__(self, play, ball3, segs, transitions, stops=(), poses=None, goal_t=None, fast=()):
        self.play, self.ball3 = play, ball3
        self.segs = sorted(segs, key=lambda s: s[0])
        self.transitions = transitions
        self.stops = list(stops)
        self.poses = poses or {}
        self.goal_t = goal_t
        self.fast = list(fast)
        self.windows = [play.hold_window(th) for th in self.stops]

    def seg_at(self, tau):
        cur = self.segs[0][1]
        for t0, s in self.segs:
            if tau >= t0 - 1e-9:
                cur = s
        return cur

    def stop_env(self, t_out):
        e = 0.0
        for s, en in self.windows:
            e = max(e, fade(t_out, s - 0.22, s + 0.12, en - 0.08, en + 0.22))
        return e

    def trail(self, t):
        for t0, t1 in self.fast:
            if t0 <= t <= t1 + 0.08:
                return [self.ball3(max(t0, t - k * 0.022)) for k in range(1, 8)]
        return None

    def scene(self, seg, tau, t_out):
        if seg is BOARD:
            return board_scene(self.play, tau, t_out)
        return V.render_pov(self, seg, tau, t_out)


def context(surf):
    ctx = cairo.Context(surf)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(fo)
    return ctx


def board_scene(play, t, t_out):
    CLOCK[0] = t_out
    T.apply_view(play, t)
    surf, ctx = T.new_surface()
    T.draw_board(ctx, play, t)
    return surf


def frame(v, t_out):
    play = v.play
    tau = play.scene_time(max(0.0, t_out - INTRO))
    pov, tag, tag_a = 1.0, None, 0.0
    mark_y = 1508
    for x in v.transitions:
        s, e = play.hold_window(x["th"])
        if s <= t_out < e:
            p = (t_out - s) / (e - s)
            if x["kind"] == "custom":
                base = x["fn"](v, tau, t_out, p)
                pov, tag, tag_a = 0.0, None, 0.0
                mark_y = x.get("mark_y", 568)
                break
            A, B = v.seg_at(x["th"] - 1e-4), v.seg_at(x["th"])
            sa, sb = v.scene(A, tau, t_out), v.scene(B, tau, t_out)
            CLOCK[0] = t_out
            if x["kind"] == "zoom":
                focus = T.P(*B.eye.pos(tau))
                base = V.zoom_transition(sa, sb, p, focus, x.get("l1", "POV"), x.get("l2"))
                pov = 1.0 if p >= 0.5 else 0.0
                tag, tag_a = B.tag, fade(p, 0.6, 0.8)
            else:
                base = V.wipe_transition(sa, sb, p, x.get("l1"), x.get("l2"))
                tag, tag_a = (A.tag if p < 0.5 else B.tag), clamp(abs(p - 0.5) * 4)
            break
    else:
        seg = v.seg_at(tau)
        base = v.scene(seg, tau, t_out)
        if seg is BOARD:
            pov = 0.0
        else:
            tag, tag_a = seg.tag, 1.0
    CLOCK[0] = t_out
    ctx = context(base)
    V.top_shade(ctx, pov)
    T.draw_header(ctx, play, tau)
    hud = getattr(play, "hud", None)
    if hud:
        hud(ctx, tau)
    if tag:
        V.pov_tag(ctx, tag, tag_a)
    if pov > 0:
        V.pov_endcard(ctx, play, tau)
    else:
        T.draw_endcard(ctx, play, tau)
    T.draw_watermark(ctx, mark_y)
    hook = getattr(v, "hook", None)               # vid.hook = dict(seg=..., t=scene time, lines=[...])
    if hook and getattr(play, "hook_pic", None) is None:
        g, v.goal_t = v.goal_t, (v.goal_t if hook.get("goal_fx") else None)
        play.hook_pic = V.render_pov(v, hook["seg"], hook["t"], hook.get("t_out", 0.0))
        v.goal_t = g
        play.hook_lines = hook.get("lines")
    T.intro_outro(ctx, play, t_out)
    return base


# ====================================================================== Video 1: Der Raumdeuter (POV 8 -> POV 11)
def pov_raumdeuter():
    play = raumdeuter()
    play.name = "pov1_raumdeuter"
    play.intro_kicker = "STÜRMER-SKILLS · POV"
    play.intro_title = ["DER RAUMDEUTER"]
    play.intro_jp = "空間を読む"
    play.steps = [(0.4, 3.0, "Raum erkennen", "Schulterblick – wo ist die Lücke?"),
                  (3.0, 4.15, "Gegner locken", "Kurz entgegenkommen – der Verteidiger rückt mit"),
                  (4.15, 4.9, "Steilpass", "Sicht der 8: in den Lauf spielen, nicht in den Fuss"),
                  (4.9, 8.3, "Abschluss", "Sicht der 11: mitnehmen – ab ins lange Eck")]
    play.dur = 10.8
    play.set_holds([(2.75, 1.3, 0.0), (3.85, 0.7, 0.1), (4.45, 1.0, 0.0), (4.62, 0.9, 0.08),
                    (5.2, 0.7, 0.0), (6.85, 0.6, 0.12), (9.6, 1.2, 0.0)])

    ST, GK = play.star, play.keeper
    LB, LCB, RCB, RB, DM = [tr for tr, _ in play.defenders]
    CM, AM, LW = [tr for tr, _ in play.attackers]
    RUN = ((31.5, 30.5), (25.0, 32.0), (22.0, 20.0), (21.0, 14.2))
    RUN_T = (4.45, 6.45)
    PASS_END = (21.2, 12.3)
    SHOT_T = (6.9, 7.3)
    CONTACT = (24.0, 9.9)
    KICK8 = (22.4, 43.1)
    AIM = (36.3, 0.0, 0.6)

    def ball3(t):
        x, y = play.ball(t)
        if t < SHOT_T[0]:
            z = 0.11
        elif t < SHOT_T[1]:
            z = 0.11 + 0.72 * ease_out(prog(t, *SHOT_T), 1.6)
        else:
            z = lerp(0.83, 0.11, ease_io(prog(t, SHOT_T[1], SHOT_T[1] + 0.4)))
        return (x, y, z)

    def gk_pose(t):
        if t < 7.0:
            return {"face_ball": True}
        return {"face": (-0.63, 0.78), "dive": ease_out(prog(t, 7.0, 7.28), 2.0), "dive_dir": -1.0}

    def zone_quad(t):
        tz = min(t, 4.5)
        l1, l2 = LB.pos(tz), LCB.pos(tz)
        return [(l1[0] + 1.8, l1[1] - 1.7), (l2[0] - 1.8, l2[1] - 1.7), (l2[0] - 3.4, 8.5), (l1[0] + 3.8, 8.5)]

    # --------------------------------------------------------------- POV of the 8 (the passer)
    def cam8(t, t_out, env):
        x, y = CM.pos(t)
        bob, roll = V.head_motion(CM, t, 0.03)
        yaw = V.keys(t, [(4.45, 13.0), (4.63, 13.0), (4.71, 3.0), (4.8, 3.0), (5.1, 9.0)]) - 3.0 * env
        pitch = V.keys(t, [(4.45, -5.0), (4.63, -5.0), (4.71, -12.0), (4.8, -12.0), (5.1, -4.0)])
        fov = V.FOV * (1 - 0.04 * env)
        return V.Cam.angles((x, y, V.EYE + bob), yaw, pitch, fov, roll, V.shake(t, 4.75, 12.0))

    def ground8(ctx, cam, t, k):
        V.ground_zone(ctx, cam, zone_quad(t), k * fade(t, 2.05, 2.45, 5.0, 5.4))
        a = k * fade(t, 3.25, 3.6, 4.95, 5.3)
        if a > 0:
            y = min(LB.pos(t)[1], LCB.pos(t)[1], RCB.pos(t)[1], RB.pos(t)[1])
            V.ground_path(ctx, cam, [(0.5, y), (67.5, y)], 0.08, (*YELLOW, 0.9 * a), dash=(1.4, 0.9),
                          offset=CLOCK[0] * 2, flat=False)
        a = k * fade(t, 3.95, 4.15, 5.0, 5.25)
        if a > 0:
            u0 = sprint(prog(t, *RUN_T)) if t > RUN_T[0] else 0.0
            if u0 < 0.93:
                pts = bez_pts(RUN, u0, 1.0, 40)
                V.ground_path(ctx, cam, pts, 0.14, (*CYAN, 0.95 * a), dash=(1.0, 0.6), offset=-CLOCK[0] * 4,
                              flat=False, min_px=4)
                V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.3, (*CYAN, 0.95 * a))
        a = k * fade(t, 4.45, 4.65, 5.6, 6.0)
        if a > 0:
            V.ground_ring(ctx, cam, PASS_END, 1.0 + 0.25 * pulse(2.0), 0.07, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, PASS_END, 0.22, (*CYAN, 0.9 * a))

    def air8(ctx, cam, t, k):
        q = zone_quad(t)
        c = (sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4, 1.2)
        V.label3(ctx, cam, c, "RAUM", CYAN, k * fade(t, 2.15, 2.5, 4.7, 4.88), size=36, spacing=5)

    def screen8(ctx, cam, t, t_out):
        foot = cam.proj((KICK8[0], KICK8[1], 0.11))
        if foot:
            sw = V.keys(t, [(4.63, -1.0), (4.75, 0.0), (4.9, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1)
            V.impact(ctx, foot[:2], t, 4.75, "ドンッ", sfx_pos=(foot[0] + 170, foot[1] - 330))

    seg8 = Seg(CM, "POV · 8", cam8, ground8, air8, screen8, highlight=[ST],
               focus=lambda t: (*ST.pos(t), 1.0))

    # --------------------------------------------------------------- POV of the 11 (the striker)
    def cam11(t, t_out, env):
        x, y = ST.pos(t)
        bob, roll = V.head_motion(ST, t, 0.04)
        yaw = V.keys(t, [(5.2, -36.0), (5.6, -2.0), (6.0, 8.0), (6.3, 15.0), (6.45, 20.0), (6.8, 40.0),
                         (7.0, 43.0), (7.35, 46.0)])
        pitch = V.keys(t, [(5.2, -5.0), (5.6, -4.0), (6.2, -8.0), (6.45, -13.0), (6.75, -11.0),
                           (6.92, -11.0), (7.2, -3.0)])
        fov = V.keys(t, [(6.9, V.FOV), (7.3, 40.0)]) * (1 - 0.06 * env)
        s1, s2 = V.shake(t, 6.9, 16.0), V.shake(t, 7.3, 24.0, 0.45)
        return V.Cam.angles((x, y, V.EYE + bob), yaw, pitch, fov, roll, (s1[0] + s2[0], s1[1] + s2[1]))

    def ground11(ctx, cam, t, k):
        a = k * fade(t, 5.2, 5.4, 6.3, 6.5)
        if a > 0:
            V.ground_ring(ctx, cam, PASS_END, 1.0 + 0.25 * pulse(2.0), 0.07, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, PASS_END, 0.22, (*CYAN, 0.9 * a))

    def air11(ctx, cam, t, k):
        a = k * fade(t, 6.6, 6.75, 6.93, 7.08)
        if a > 0:
            b = ball3(min(t, 6.9))
            V.air_dots(ctx, cam, [V.vlerp(b, AIM, i / 26) for i in range(2, 26)], (*CYAN, 0.9 * a), 0.06)
            V.goal_target(ctx, cam, AIM, 0.45, a)
            V.label3(ctx, cam, (AIM[0], 0.0, 1.6), "LANGES ECK", CYAN, a, size=32)

    def screen11(ctx, cam, t, t_out):
        pos, vel, _ = V.body_state(ST, t)
        sp = math.hypot(*vel)
        s = 0.42 * clamp((sp - 6.0) / 5.0) * fade(t, 5.2, 5.3, 6.35, 6.5)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=21)
        touch = cam.proj(ball3(6.45))
        if touch and 6.37 < t < 6.53:
            sw = V.keys(t, [(6.37, -1.0), (6.45, 0.0), (6.53, 0.35)], ease=V.linear)
            V.pov_leg(ctx, touch[:2], sw, side=1, follow=(-60, -130), alpha=fade(t, 6.37, 6.4, 6.49, 6.53))
        foot = cam.proj((CONTACT[0], CONTACT[1], 0.11))
        if foot:
            sw = V.keys(t, [(6.76, -1.0), (6.9, 0.0), (7.04, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1)
            V.impact(ctx, foot[:2], t, 6.9, "ドンッ", sfx_pos=(foot[0] + 170, foot[1] - 330))

    seg11 = Seg(ST, "POV · 11", cam11, ground11, air11, screen11, highlight=[GK, "ball"],
                focus=lambda t: AIM)

    return PovVideo(play, ball3, [(0.0, BOARD), (4.45, seg8), (5.2, seg11)],
                    [dict(th=4.45, kind="zoom", l1="POV", l2="DIE 8"),
                     dict(th=5.2, kind="wipe", l1="POV", l2="DIE 11")],
                    stops=[4.62, 6.85], poses={GK: gk_pose}, goal_t=SHOT_T[1],
                    fast=[(4.75, 5.35), SHOT_T])


# ====================================================================== Video 2: Der geniale Pass (POV 11)
def pov_genialer_pass():
    ST = Track((36.0, 36.0)).move(4.8, 6.6, (35.2, 31.2))
    NINE_RUN = ((32.0, 22.6), (32.1, 18.5), (32.8, 14.0), (33.2, 10.6))
    NINE_T = (4.5, 5.92)
    NINE = (Track((33.0, 24.0)).move(3.4, 4.4, NINE_RUN[0])
            .move(*NINE_T, NINE_RUN[3], ctrl=(NINE_RUN[1], NINE_RUN[2]), ease=sprint)
            .move(6.0, 6.6, (32.7, 8.4), ease=ease_out))
    D3 = Track((17.0, 18.5)).move(0.6, 1.6, (17.0, 21.0)).move(4.9, 6.3, (19.5, 13.0))
    D4 = Track((28.5, 19.0)).move(0.6, 1.6, (28.5, 21.5)).move(4.8, 6.0, (30.0, 12.6))
    D5 = Track((39.5, 19.0)).move(0.6, 1.6, (39.5, 21.5)).move(4.85, 6.0, (36.6, 12.2))
    D2 = Track((51.0, 18.5)).move(0.6, 1.6, (51.0, 21.0)).move(4.9, 6.3, (48.0, 13.5))
    M6 = Track((41.5, 30.5)).move(2.6, 4.5, (38.8, 33.4)).move(4.9, 6.6, (38.4, 28.6))
    M8 = Track((27.0, 33.5)).move(3.0, 4.5, (30.6, 32.2)).move(4.9, 6.6, (30.8, 27.2))
    RW = Track((57.0, 27.0)).move(4.6, 6.2, (53.5, 15.5))
    LW = Track((11.0, 27.0)).move(4.6, 6.2, (17.0, 15.0))
    GK = Track((34.0, 3.2)).move(4.7, 5.6, (34.5, 3.6)).move(6.0, 6.35, (32.9, 2.7), ease=ease_out_cubic)
    LINE = (D3, D4, D5, D2)

    B0, B1 = (35.9, 34.1), (33.25, 10.0)
    CHIP_T, VOL_T = (4.6, 5.95), (5.95, 6.2)
    V_END, REST = (31.3, -0.6, 1.0), (31.0, -1.5, 0.11)
    GOAL_T = 6.17
    ZONE = [(29.0, 20.0), (38.5, 20.0), (37.5, 8.5), (30.0, 8.5)]

    def chip(u):
        x, y = lerp2(B0, B1, u)
        return (x, y, lerp(0.11, 0.95, u) + 4 * 4.7 * u * (1 - u))

    def ball3(t):
        if t < CHIP_T[0]:
            x, y = ST.pos(t)
            return (x - 0.1, y - 1.9, 0.11)
        if t < CHIP_T[1]:
            return chip(prog(t, *CHIP_T))
        if t < VOL_T[1]:
            return V.vlerp((B1[0], B1[1], 0.95), V_END, ease_out(prog(t, *VOL_T), 1.4))
        return V.vlerp(V_END, REST, ease_out(prog(t, VOL_T[1], VOL_T[1] + 0.45), 2.0))

    def under(ctx, t):
        a = fade(t, 0.5, 0.7, 1.55, 1.85)              # the line steps up
        if a > 0:
            for tr in LINE:
                x, y = tr.pos(t)
                stroke_poly(ctx, [(x, y + 1.9), (x, y + 3.5)], YELLOW, 0.9 * a, 3.5)
                arrow_head(ctx, (x, y + 3.9), (x, y + 2.2), YELLOW, 0.9 * a, size=14)
        offside(ctx, t, LINE, fade(t, 1.1, 1.4, 4.7, 5.0))
        zone(ctx, ZONE, fade(t, 0.9, 1.3, 5.7, 6.1), label="PLATZ", label_alpha=fade(t, 1.0, 1.3, 2.05, 2.3))
        a = fade(t, 1.75, 2.0, 2.6, 2.8)               # where the 11 is looking
        if a > 0:
            p = ST.pos(t)
            draw_cone(ctx, p, angle_to(p, (33.5, 12.0)), math.radians(22), 25, CYAN, a)
        ripple(ctx, ST.pos(t), t, 1.8)

    play = Play(
        name="zom5_genialer_pass", kicker="ZOM-SKILLS · TEIL 5", title="DER GENIALE PASS",
        intro_kicker="ZOM-SKILLS · TEIL 5 · POV", intro_title=["DER GENIALE", "PASS"], intro_jp="天才のパス",
        steps=[(0.4, 2.05, "Überblick", "Die Kette rückt raus – dahinter ist Platz"),
               (2.05, 4.4, "Kette lesen", "Kopf hoch: Wo ist die Lücke? Wann startet die 9?"),
               (4.4, 5.75, "Der Lupfer", "Über die Kette – genau in den Lauf der 9"),
               (5.75, 7.4, "Tor", "Die 9 nimmt ihn direkt – Volley ins Eck")],
        end_t=7.4,
        end_lines=("SEHEN, WAS ANDERE", "NICHT SEHEN.", "Kette lesen · Lupfer · Timing"),
        dur=9.8,
        holds=[(1.6, 0.9, 0.2), (2.4, 1.0, 0.0), (3.6, 1.0, 0.1), (5.2, 0.7, 0.15), (8.6, 1.2, 0.0)],
        star=ST, keeper=GK,
        defenders=[(D3, "3"), (D4, "4"), (D5, "5"), (D2, "2"), (M6, "6"), (M8, "8")],
        attackers=[(NINE, "9"), (RW, "7"), (LW, "10")],
        ball=lambda t: ball3(t)[:2], fast_ball=[VOL_T], goal_t=GOAL_T, goal_pos=V_END[:2], tor_pos=(34, 30),
        tags=[(ST, "ZOM", 0.45, 1.85, True), (NINE, "STÜRMER", 0.75, 1.85, True)], under=under)

    def nine_pose(t):
        return {"kick": V.keys(t, [(5.78, 0.0), (5.95, 0.55), (6.08, 1.0), (6.35, 0.0)], ease=V.linear),
                "arms_up": V.keys(t, [(6.35, 0.0), (6.7, 1.0)])}

    def gk_pose(t):
        if t < 6.0:
            return {"face_ball": True}
        return {"face": (-0.18, 0.98), "dive": ease_out(prog(t, 6.0, 6.3), 2.0), "dive_dir": 1.0}

    def cam(t, t_out, env):
        x, y = ST.pos(t)
        bob, roll = V.head_motion(ST, t, 0.03)
        yaw = V.keys(t, [(2.4, -3.0), (2.55, -3.0), (2.85, -24.0), (2.95, -24.0), (3.25, 20.0), (3.32, 20.0),
                         (3.58, -3.0), (4.2, -3.0), (4.45, -2.0), (5.0, -3.5), (6.0, -4.5)])
        pitch = V.keys(t, [(2.4, -5.0), (4.15, -5.0), (4.45, -12.0), (4.6, -12.0), (5.0, 4.0), (5.3, 5.0),
                           (5.75, 0.0), (6.1, -1.5)])
        fov = V.keys(t, [(5.5, V.FOV), (6.05, 36.0)]) * (1 - 0.06 * env)
        sh = [V.shake(t, 4.6, 8.0), V.shake(t, 5.95, 10.0), V.shake(t, GOAL_T, 22.0, 0.45)]
        return V.Cam.angles((x, y, V.EYE + bob), yaw, pitch, fov, roll,
                            (sum(s[0] for s in sh), sum(s[1] for s in sh)))

    def ground(ctx, cam, t, k):
        V.ground_zone(ctx, cam, ZONE, k * fade(t, 0.9, 1.3, 5.7, 6.1))
        a = k * fade(t, 2.6, 2.9, 4.75, 5.05)
        if a > 0:
            y = min(tr.pos(t)[1] for tr in LINE)
            V.ground_path(ctx, cam, [(0.5, y), (67.5, y)], 0.08, (*YELLOW, 0.9 * a), dash=(1.4, 0.9),
                          offset=CLOCK[0] * 2, flat=False)
        a = k * fade(t, 3.3, 3.55, 5.6, 5.9)
        if a > 0:
            u0 = sprint(prog(t, *NINE_T)) if t > NINE_T[0] else 0.0
            if u0 < 0.92:
                pts = bez_pts(NINE_RUN, u0, 1.0, 40)
                V.ground_path(ctx, cam, pts, 0.14, (*V.BLUE_L, 0.95 * a), dash=(0.9, 0.6), offset=-CLOCK[0] * 4,
                              flat=False, min_px=4)
                V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.2, (*V.BLUE_L, 0.95 * a))
        a = k * max(seen(t, 5.95), fade(t, 4.0, 4.2, 5.95, 6.15))
        if a > 0:
            V.ground_ring(ctx, cam, B1, 1.05 + 0.25 * pulse(2.0), 0.07, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, B1, 0.22, (*CYAN, 0.9 * a))

    STOP_A = play.hold_window(3.6)[0]

    def seen(t, out_t):
        """Metavision overlays: switch on with the time-stop, fade out in scene time."""
        return prog(CLOCK[0], STOP_A - 0.15, STOP_A + 0.3) * (1 - prog(t, out_t, out_t + 0.2))

    def air(ctx, cam, t, k):
        a = k * seen(t, 4.55)                              # predicted chip, drawn in during the time-stop
        if a > 0:
            n = int(40 * ease_io(prog(CLOCK[0], STOP_A, STOP_A + 0.7)))
            V.air_dots(ctx, cam, [chip(i / 40) for i in range(1, n + 1)], (*CYAN, 0.95 * a), 0.075)
        if CHIP_T[0] < t < CHIP_T[1] + 0.25:              # the real flight: trail behind, dotted rest ahead
            u = prog(t, *CHIP_T)
            a = k * fade(t, CHIP_T[0], CHIP_T[0] + 0.05, CHIP_T[1] - 0.1, CHIP_T[1] + 0.2)
            V.air_trail(ctx, cam, [chip(max(0.0, u - 0.3) + i * min(u, 0.3) / 16) for i in range(17)],
                        CYAN, 0.8 * a, 0.07)
            m = int((1 - u) * 30)
            V.air_dots(ctx, cam, [chip(u + (1 - u) * i / max(m, 1)) for i in range(1, m + 1)],
                       (*CYAN, 0.45 * a), 0.05)
        V.label3(ctx, cam, (33.8, 14.5, 1.5), "PLATZ", CYAN, k * seen(t, 4.5), size=36, spacing=5)

    def screen(ctx, cam, t, t_out):
        foot = cam.proj((B0[0], B0[1], 0.11))
        if foot:
            sw = V.keys(t, [(4.47, -1.0), (4.6, 0.0), (4.78, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1, follow=(-40, -470))
            V.impact(ctx, foot[:2], t, 4.6, "フワッ", sfx_pos=(foot[0] + 140, foot[1] - 330), size=0.7)
        vb = cam.proj((B1[0], B1[1], 0.95))
        if vb:
            V.impact(ctx, vb[:2], t, 5.95, "ドンッ", sfx_pos=(vb[0] - 330, vb[1] - 170), size=0.45, life=0.3)

    seg = Seg(ST, "POV · 11", cam, ground, air, screen, highlight=[NINE, "ball"],
              focus=lambda t: (B1[0], B1[1], 0.6) if t < 4.0 else ball3(t))

    return PovVideo(play, ball3, [(0.0, BOARD), (2.4, seg)],
                    [dict(th=2.4, kind="zoom", l1="POV", l2="DIE 11")],
                    stops=[3.6, 5.2], poses={NINE: nine_pose, GK: gk_pose}, goal_t=GOAL_T,
                    fast=[(4.6, 4.9), VOL_T])


# ====================================================================== Video 3: Der Trick-Freistoss (POV 9 -> POV 11)
def pov_trick():
    from plays_trick import trick_freistoss
    play = trick_freistoss()
    play.name = "pov2_trick_freistoss"
    play.intro_kicker = "ZOM-SKILLS · TEIL 6 · POV"
    play.intro_title = ["DER TRICK-", "FREISTOSS"]
    play.intro_jp = "壁を騙せ"
    play.steps = [(0.4, 2.35, "Mauer steht", "Sicht der 9: Freistoss aus 22 m, die Mauer wartet"),
                  (2.35, 3.75, "Ball setzen", "Die 9 setzt den Ball – die 11 steht direkt dahinter"),
                  (3.75, 4.85, "Durch die Beine", "Die 11 spielt durch die Beine – die Mauer springt zur 9"),
                  (4.85, 6.9, "Zurück & Tor", "Sicht der 11: zurückgelegt – ab ins freie Eck")]
    play.dur = 9.3
    play.set_holds([(1.9, 0.8, 0.2), (2.7, 0.8, 0.12), (4.6, 1.1, 0.1), (5.15, 0.7, 0.0), (5.38, 0.6, 0.06),
                    (8.1, 1.2, 0.0)])

    ST, GK = play.star, play.keeper
    NINE = play.attackers[0][0]
    WALL = [tr for tr, _ in play.defenders[:4]]
    B0, D1, P2 = (38.5, 22.5), (44.6, 16.6), (34.6, 16.0)
    TAP_T, PASS_T, SHOT_T = (3.8, 4.45), (4.97, 5.42), (5.45, 5.75)
    RUN11 = ((38.3, 26.7), (36.2, 24.4), (35.3, 20.6), (35.0, 17.8))
    RUN11_T = (3.95, 5.4)
    CORNER = (31.3, 0.0, 0.55)
    GOAL_T = play.goal_t
    LOOK = play.hold_window(4.6)

    def ball3(t):
        x, y = play.ball(t)
        if t < SHOT_T[0]:
            z = 0.11
        elif t < SHOT_T[1]:
            z = 0.11 + 0.45 * ease_out(prog(t, *SHOT_T), 1.5)
        else:
            z = 0.56 + (0.11 - 0.56) * ease_io(prog(t, SHOT_T[1], SHOT_T[1] + 0.35))
        return (x, y, z)

    def gk_pose(t):
        if t < 5.45:
            return {"face_ball": True}
        return {"face": (0.0, 1.0), "dive": ease_out(prog(t, 5.47, 5.72), 2.0), "dive_dir": 1.0}

    # --------------------------------------------------------------- POV of the 9 (sets the ball, lures the wall)
    YAW9 = [(0.0, -8.0), (2.4, -8.0), (2.62, -160.0), (2.82, -160.0), (3.02, -8.0), (3.35, -3.0), (3.84, -3.0),
            (4.15, 18.0), (4.45, 20.0), (4.6, 16.0), (4.75, 8.0), (4.9, 10.0), (5.0, 5.0), (5.15, -55.0)]

    def look(t_out):
        return V.keys(prog(t_out, *LOOK), [(0.0, 0.0), (0.3, 1.0), (0.72, 1.0), (1.0, 0.0)])

    def cam9(t, t_out, env):
        x, y = NINE.pos(t)
        bob, roll = V.head_motion(NINE, t, 0.035)
        bend = V.keys(t, [(3.05, 0.0), (3.35, 1.0), (3.82, 1.0), (4.05, 0.0)])
        lk = look(t_out)
        yaw = V.keys(t, YAW9) - 114.0 * lk
        pitch = V.keys(t, [(0.0, -6.0), (3.05, -6.0), (3.35, -16.0), (3.84, -16.0), (4.1, -5.0), (4.7, -6.0),
                           (4.88, -18.0), (5.0, -16.0), (5.15, -8.0)])
        fov = V.keys(t, [(3.05, V.FOV), (3.35, 62.0), (3.84, 62.0), (4.15, V.FOV)]) + 20.0 * lk
        return V.Cam.angles((x, y, V.EYE - 0.27 * bend + bob), yaw, pitch, fov * (1 - 0.04 * env), roll,
                            V.shake(t, TAP_T[0], 14.0))

    def ground9(ctx, cam, t, k):
        a = k * fade(t, 1.15, 1.4, 2.2, 2.4)
        if a > 0:
            V.ground_path(ctx, cam, [(38.45, 21.4), (37.62, 15.0)], 0.06, (1, 1, 1, 0.85 * a), dash=(0.5, 0.35),
                          flat=False, min_px=3)
        a = k * fade(t, 4.25, 4.45, 5.1, 5.3)
        if a > 0:
            V.ground_ring(ctx, cam, P2, 1.05 + 0.25 * pulse(2.0), 0.07, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, P2, 0.22, (*CYAN, 0.9 * a))
            u0 = sprint(prog(t, *RUN11_T)) if t > RUN11_T[0] else 0.0
            if u0 < 0.92:
                pts = bez_pts(RUN11, u0, 1.0, 30)
                V.ground_path(ctx, cam, pts, 0.14, (*CYAN, 0.95 * a), dash=(0.9, 0.6), offset=-CLOCK[0] * 4,
                              flat=False, min_px=4)
                V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.1, (*CYAN, 0.95 * a))

    def air9(ctx, cam, t, k):
        V.label3(ctx, cam, (38.0, 18.2, 0.45), "9,15 M", WHITE, k * fade(t, 1.2, 1.45, 2.2, 2.4), size=32)
        V.label3(ctx, cam, (37.5, 13.4, 2.6), "MAUER", CYAN, k * fade(t, 0.9, 1.2, 2.2, 2.4), size=36,
                 spacing=5)
        V.label3(ctx, cam, (36.9, 26.2, 1.25), "DIREKT DAHINTER", CYAN, k * fade(t, 2.5, 2.62, 2.84, 2.98),
                 size=32)
        wc = [tr.pos(t) for tr in WALL]
        c = (sum(p[0] for p in wc) / 4, sum(p[1] for p in wc) / 4, 2.6)
        V.label3(ctx, cam, c, "MAUER SPRINGT", WHITE, k * fade(t, 4.12, 4.28, 4.72, 4.88), size=32)
        V.label3(ctx, cam, (P2[0], P2[1], 1.3), "LÜCKE", CYAN, k * fade(t, 4.3, 4.45, 5.1, 5.25), size=36,
                 spacing=5)

    def screen9(ctx, cam, t, t_out):
        V.big_label(ctx, "POV", "DIE 9", fade(t, 0.25, 0.45, 0.95, 1.25),
                    0.85 + 0.15 * ease_out(prog(t, 0.25, 0.55)))
        V.zzz(ctx, cam.proj((39.4, 13.3, 2.15)), fade(t, 3.1, 3.3, 3.75, 3.9))
        yv = abs(V.keys(t + 0.02, YAW9) - V.keys(t - 0.02, YAW9)) / 0.04
        V.whip_lines(ctx, clamp((yv - 250.0) / 500.0))
        pos, vel, _ = V.body_state(NINE, t)
        s = 0.4 * clamp((math.hypot(*vel) - 5.0) / 5.0) * fade(t, 3.9, 4.0, 4.5, 4.62)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=31)
        bc = cam.proj((B0[0], B0[1], 0.11))
        V.pov_own_legs(ctx, fade(t, 3.15, 3.35, 3.86, 3.98))
        if bc:
            V.pov_arms(ctx, bc[:2], fade(t, 3.12, 3.3, 3.62, 3.74))
            sw = V.keys(t, [(3.68, -1.0), (3.8, 0.0), (3.94, 1.0)], ease=V.linear)
            V.pov_leg(ctx, bc[:2], sw, side=1, hip_x=W / 2 + 40, back=(30, 260), follow=(-20, -300))
            V.impact(ctx, bc[:2], t, TAP_T[0], "ドンッ", sfx_pos=(bc[0] + 150, bc[1] - 330), life=0.45)
        foot = cam.proj((D1[0], D1[1], 0.11))
        if foot:
            sw = V.keys(t, [(4.86, -1.0), (4.97, 0.0), (5.08, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1, follow=(-330, -60))
            V.impact(ctx, foot[:2], t, PASS_T[0], size=0.6)

    seg9 = Seg(NINE, "POV · 9", cam9, ground9, air9, screen9, highlight=[ST],
               focus=lambda t: (*ST.pos(t), 1.0))

    # --------------------------------------------------------------- POV of the 11 (finishes)
    def cam11(t, t_out, env):
        x, y = ST.pos(t)
        bob, roll = V.head_motion(ST, t, 0.04)
        yaw = V.keys(t, [(5.15, 38.0), (5.3, 18.0), (5.38, -6.0), (5.45, -9.0), (5.75, -11.0)])
        pitch = V.keys(t, [(5.15, -9.0), (5.3, -12.0), (5.38, -14.0), (5.47, -14.0), (5.7, -5.0)])
        fov = V.keys(t, [(5.45, V.FOV), (5.75, 40.0)]) * (1 - 0.05 * env)
        s1, s2 = V.shake(t, SHOT_T[0], 16.0), V.shake(t, GOAL_T, 24.0, 0.45)
        return V.Cam.angles((x, y, V.EYE + bob), yaw, pitch, fov, roll, (s1[0] + s2[0], s1[1] + s2[1]))

    def ground11(ctx, cam, t, k):
        a = k * fade(t, 5.1, 5.2, 5.38, 5.46)
        if a > 0:
            V.ground_ring(ctx, cam, P2, 1.0 + 0.2 * pulse(2.0), 0.07, (*CYAN, 0.9 * a), flat=False)

    def air11(ctx, cam, t, k):
        a = k * fade(t, 5.28, 5.36, 5.46, 5.56)
        if a > 0:
            b = ball3(min(t, SHOT_T[0]))
            V.air_dots(ctx, cam, [V.vlerp(b, CORNER, i / 26) for i in range(2, 26)], (*CYAN, 0.9 * a), 0.06)
            V.goal_target(ctx, cam, CORNER, 0.45, a)
            V.label3(ctx, cam, (CORNER[0], 0.0, 1.6), "FREIES ECK", CYAN, a, size=32)

    def screen11(ctx, cam, t, t_out):
        pos, vel, _ = V.body_state(ST, t)
        s = 0.35 * clamp((math.hypot(*vel) - 5.0) / 5.0) * fade(t, 5.15, 5.2, 5.3, 5.36)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=41)
        foot = cam.proj((P2[0], P2[1], 0.11))
        if foot:
            sw = V.keys(t, [(5.33, -1.0), (5.45, 0.0), (5.58, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1)
            V.impact(ctx, foot[:2], t, SHOT_T[0], "ドンッ", sfx_pos=(foot[0] + 170, foot[1] - 330))

    seg11 = Seg(ST, "POV · 11", cam11, ground11, air11, screen11, highlight=[GK, "ball"],
                focus=lambda t: CORNER)

    return PovVideo(play, ball3, [(0.0, seg9), (5.15, seg11)],
                    [dict(th=5.15, kind="wipe", l1="POV", l2="DIE 11")],
                    stops=[2.7, 4.6, 5.38], poses={GK: gk_pose}, goal_t=GOAL_T,
                    fast=[TAP_T, PASS_T, SHOT_T])


# ====================================================================== Video 3b: Der Trick-Freistoss, nur Sicht der 11
def pov_trick11():
    from plays_trick import trick_freistoss
    play = trick_freistoss()
    play.name = "pov2_trick_freistoss_11"
    play.intro_kicker = "ZOM-SKILLS · TEIL 6 · POV"
    play.intro_title = ["DER TRICK-", "FREISTOSS"]
    play.intro_jp = "壁を騙せ"
    play.steps = [(0.4, 2.35, "Mauer steht", "Sicht der 11: Freistoss aus 22 m, die Mauer wartet"),
                  (2.35, 3.75, "Ball setzen", "Die 9 setzt den Ball – die 11 steht direkt dahinter"),
                  (3.75, 4.85, "Durch die Beine", "Die 11 spielt durch die Beine – die Mauer springt zur 9"),
                  (4.85, 6.9, "Zurück & Tor", "Die 9 legt zurück – die 11 trifft ins freie Eck")]
    play.dur = 9.3
    play.set_holds([(1.9, 0.8, 0.2), (3.3, 1.0, 0.12), (4.6, 1.1, 0.1), (5.38, 0.6, 0.06), (8.1, 1.2, 0.0)])

    # the 11 steps right up behind the 9 before kicking through his legs
    RUN11 = ((38.25, 25.9), (36.2, 23.9), (35.3, 20.6), (35.0, 17.8))
    RUN11_T = (3.95, 5.4)
    ST = (Track((38.3, 26.7)).move(3.45, 3.75, RUN11[0])
          .move(*RUN11_T, RUN11[3], ctrl=(RUN11[1], RUN11[2]), ease=sprint)
          .move(5.45, 6.0, (34.3, 16.4), ease=ease_out))
    play.star = ST
    GK = play.keeper
    NINE = play.attackers[0][0]
    WALL = [tr for tr, _ in play.defenders[:4]]
    B0, T1, D1, P2 = (38.5, 22.5), (44.1, 17.6), (44.6, 16.6), (34.6, 16.0)
    TAP_T, PASS_T, SHOT_T = (3.8, 4.45), (4.97, 5.42), (5.45, 5.75)
    CORNER = (31.3, 0.0, 0.55)
    GOAL_T = play.goal_t
    S1, S2 = play.hold_window(3.3)[0], play.hold_window(4.6)[0]
    LOOK = play.hold_window(4.6)

    def ball3(t):
        x, y = play.ball(t)
        if t < SHOT_T[0]:
            z = 0.11
        elif t < SHOT_T[1]:
            z = 0.11 + 0.45 * ease_out(prog(t, *SHOT_T), 1.5)
        else:
            z = 0.56 + (0.11 - 0.56) * ease_io(prog(t, SHOT_T[1], SHOT_T[1] + 0.35))
        return (x, y, z)

    def seen(start, t, out_t):
        """Metavision overlays: switch on with a time-stop, fade out in scene time."""
        return prog(CLOCK[0], start - 0.15, start + 0.3) * (1 - prog(t, out_t, out_t + 0.2))

    def nine_pose(t):
        ex = {}
        b = V.keys(t, [(2.5, 0.0), (2.9, 1.0), (3.84, 1.0), (4.02, 0.0)])
        if b > 0:
            ex["bend"] = b
        if t < 3.85:
            ex["face"] = (0.0, -1.0)
        k = V.keys(t, [(4.86, 0.0), (4.97, 0.6), (5.05, 1.0), (5.25, 0.0)], ease=V.linear)
        if k > 0:
            ex["kick"] = k
            ex["face"] = (-1.0, 0.1)
        return ex

    def gk_pose(t):
        if t < 5.45:
            return {"face_ball": True}
        return {"face": (0.0, 1.0), "dive": ease_out(prog(t, 5.47, 5.72), 2.0), "dive_dir": 1.0}

    YAW = [(0.0, -5.0), (2.4, -5.0), (2.9, -2.0), (3.8, -3.0), (4.1, 18.0), (4.45, 36.0), (4.6, 36.0),
           (4.8, 40.0), (4.97, 46.0), (5.15, 34.0), (5.3, 18.0), (5.38, -6.0), (5.45, -9.0), (5.75, -11.0)]

    def look(t_out):
        return V.keys(prog(t_out, *LOOK), [(0.0, 0.0), (0.3, 1.0), (0.72, 1.0), (1.0, 0.0)])

    def cam(t, t_out, env):
        x, y = ST.pos(t)
        bob, roll = V.head_motion(ST, t, 0.04)
        lk = look(t_out)
        yaw = V.keys(t, YAW) - 48.0 * lk
        pitch = V.keys(t, [(0.0, -6.0), (2.5, -6.0), (2.9, -10.0), (3.8, -10.0), (4.1, -5.0), (4.9, -6.0),
                           (5.2, -9.0), (5.3, -12.0), (5.38, -14.0), (5.47, -14.0), (5.7, -5.0)])
        fov = V.keys(t, [(3.8, V.FOV), (4.1, 56.0), (5.15, 56.0), (5.3, V.FOV), (5.45, V.FOV), (5.75, 40.0)])
        fov = (fov + 6.0 * lk) * (1 - 0.04 * env)
        sh = [V.shake(t, TAP_T[0], 12.0), V.shake(t, SHOT_T[0], 16.0), V.shake(t, GOAL_T, 24.0, 0.45)]
        return V.Cam.angles((x, y, V.EYE + bob), yaw, pitch, fov, roll,
                            (sum(q[0] for q in sh), sum(q[1] for q in sh)))

    def ground(ctx, cam, t, k):
        a = k * fade(t, 1.15, 1.4, 2.2, 2.4)
        if a > 0:
            V.ground_path(ctx, cam, [(38.45, 21.4), (37.62, 15.0)], 0.06, (1, 1, 1, 0.85 * a), dash=(0.5, 0.35),
                          flat=False, min_px=3)
        a = k * seen(S1, t, 3.9)                           # the plan: through the legs, past the wall
        if a > 0:
            V.ground_path(ctx, cam, [B0, T1], 0.12, (*CYAN, 0.95 * a), dash=(0.7, 0.45), offset=-CLOCK[0] * 3,
                          flat=False, min_px=4)
            V.ground_arrow(ctx, cam, T1, B0, 1.1, (*CYAN, 0.95 * a))
        a = k * max(seen(S2, t, 5.2), fade(t, 4.9, 5.0, 5.2, 5.4))
        if a > 0:
            V.ground_ring(ctx, cam, P2, 1.05 + 0.25 * pulse(2.0), 0.07, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, P2, 0.22, (*CYAN, 0.9 * a))
            u0 = sprint(prog(t, *RUN11_T)) if t > RUN11_T[0] else 0.0
            if u0 < 0.9:
                pts = bez_pts(RUN11, u0, 1.0, 30)
                V.ground_path(ctx, cam, pts, 0.14, (*CYAN, 0.95 * a), dash=(0.9, 0.6), offset=-CLOCK[0] * 4,
                              flat=False, min_px=4)
                V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.1, (*CYAN, 0.95 * a))

    def air(ctx, cam, t, k):
        V.label3(ctx, cam, (38.0, 18.2, 0.45), "9,15 M", WHITE, k * fade(t, 1.2, 1.45, 2.2, 2.4), size=32)
        V.label3(ctx, cam, (37.5, 13.4, 2.6), "MAUER", CYAN, k * fade(t, 0.9, 1.2, 2.2, 2.4), size=36,
                 spacing=5)
        wc = [tr.pos(t) for tr in WALL[2:]]
        c = (sum(p[0] for p in wc) / 2, sum(p[1] for p in wc) / 2, 2.6)
        V.label3(ctx, cam, c, "MAUER SPRINGT", WHITE, k * fade(t, 4.12, 4.28, 4.72, 4.88), size=32)
        V.label3(ctx, cam, (P2[0], P2[1], 1.3), "LÜCKE", CYAN, k * seen(S2, t, 5.05), size=36, spacing=5)
        a = k * fade(t, 5.28, 5.36, 5.46, 5.56)
        if a > 0:
            b = ball3(min(t, SHOT_T[0]))
            V.air_dots(ctx, cam, [V.vlerp(b, CORNER, i / 26) for i in range(2, 26)], (*CYAN, 0.9 * a), 0.06)
            V.goal_target(ctx, cam, CORNER, 0.45, a)
            V.label3(ctx, cam, (CORNER[0], 0.0, 1.6), "FREIES ECK", CYAN, a, size=32)

    def screen(ctx, cam, t, t_out):
        V.big_label(ctx, "POV", "DIE 11", fade(t, 0.25, 0.45, 0.95, 1.25),
                    0.85 + 0.15 * ease_out(prog(t, 0.25, 0.55)))
        V.zzz(ctx, cam.proj((39.4, 13.3, 2.15)), fade(t, 2.95, 3.15, 3.75, 3.9))
        V.outlined_text(ctx, "DURCH DIE BEINE", W / 2, 1668, "black", 42, CYAN, seen(S1, t, 3.72), spacing=4)
        pos, vel, _ = V.body_state(ST, t)
        s = 0.38 * clamp((math.hypot(*vel) - 5.0) / 5.0) * fade(t, 4.0, 4.1, 5.25, 5.36)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=51)
        bc = cam.proj((B0[0], B0[1], 0.11))
        if bc:
            sw = V.keys(t, [(3.68, -1.0), (3.8, 0.0), (3.94, 1.0)], ease=V.linear)
            V.pov_leg(ctx, bc[:2], sw, side=1, hip_x=W / 2 + 140, hip_dy=560, back=(60, 260), follow=(-10, -300))
            V.impact(ctx, bc[:2], t, TAP_T[0], "ドンッ", sfx_pos=(bc[0] + 140, bc[1] - 300), size=0.8, life=0.45)
        foot = cam.proj((P2[0], P2[1], 0.11))
        if foot:
            sw = V.keys(t, [(5.33, -1.0), (5.45, 0.0), (5.58, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1)
            V.impact(ctx, foot[:2], t, SHOT_T[0], "ドンッ", sfx_pos=(foot[0] + 170, foot[1] - 330))

    def highlight(t):
        if t < 4.0:
            return [NINE, "ball"]
        if t < 5.0:
            return [NINE]
        return [GK, "ball"]

    def focus(t):
        if t < 4.0:
            return (B0[0], B0[1], 0.3)
        if t < 5.0:
            return (P2[0], P2[1], 0.8)
        return CORNER

    seg = Seg(ST, "POV · 11", cam, ground, air, screen, highlight=highlight, focus=focus)
    return PovVideo(play, ball3, [(0.0, seg)], [], stops=[3.3, 4.6, 5.38],
                    poses={NINE: nine_pose, GK: gk_pose}, goal_t=GOAL_T, fast=[TAP_T, PASS_T, SHOT_T])


# ====================================================================== Video 4: Tiki-Taka -> POV 11 -> Kurvenpass
def pov_tikitaka():
    import puzzle as PZ
    from plays_build import CURVE, CURVE_T, RUN9, RUN9_T, tikitaka
    play = tikitaka()
    tr = play.tracks
    ZOM, RW7, R4, GK, ST9 = tr["ZOM"], tr["RW7"], tr["R4"], tr["GK"], tr["ST9"]
    RECT = (90.0, 610.0, 900.0, 720.0)

    def ball3(t):
        x, y = play.ball(t)
        return (x, y, 0.11)

    def curve_pt(u):
        v = 1 - u
        return (v ** 3 * CURVE[0][0] + 3 * v * v * u * CURVE[1][0] + 3 * v * u * u * CURVE[2][0] + u ** 3 * CURVE[3][0],
                v ** 3 * CURVE[0][1] + 3 * v * v * u * CURVE[1][1] + 3 * v * u * u * CURVE[2][1] + u ** 3 * CURVE[3][1])

    def rw7_pose(t):
        k = V.keys(t, [(6.86, 0.0), (6.95, 0.6), (7.03, 1.0), (7.2, 0.0)], ease=V.linear)
        return {"kick": k, "face": (-1.0, -0.35)} if k > 0 else {}

    def r4_pose(t):
        k = V.keys(t, [(7.6, 0.0), (7.8, 0.85), (8.05, 0.35)], ease=V.linear)
        ex = {"face_ball": True}
        if k > 0:
            ex["kick"] = k
        return ex

    YAW = [(6.15, 6.0), (6.32, 30.0), (6.45, 52.0), (6.62, 58.0), (6.8, 70.0), (6.95, 80.0), (7.05, 76.0),
           (7.12, 56.0), (7.2, 22.0), (7.27, 4.0), (7.35, 1.0), (7.45, 0.0), (7.6, 2.0), (7.75, 0.0),
           (7.95, -7.0), (8.15, -12.0), (8.35, -15.0), (8.45, -15.5)]
    PITCH = [(6.15, -9.0), (6.45, -10.0), (6.62, -11.0), (6.8, -9.0), (6.95, -9.0), (7.05, -13.0), (7.12, -19.0),
             (7.2, -22.0), (7.27, -17.0), (7.35, -12.0), (7.45, -13.0), (7.62, -6.0), (8.45, -4.0)]
    FOVK = [(6.15, V.FOV), (6.3, 56.0), (6.95, 56.0), (7.2, V.FOV), (7.45, V.FOV), (8.45, 46.0)]

    def cam(t, t_out, env):
        x, y = ZOM.pos(t)
        bob, roll = V.head_motion(ZOM, t, 0.035)
        fov = V.keys(t, FOVK) * (1 - 0.04 * env)
        sh = [V.shake(t, 6.55, 6.0), V.shake(t, CURVE_T[0], 12.0)]
        return V.Cam.angles((x, y, V.EYE + bob), V.keys(t, YAW), V.keys(t, PITCH), fov, roll,
                            (sum(q[0] for q in sh), sum(q[1] for q in sh)))

    def curve_ahead(ctx, cam, t, k, full=False):
        u0 = 0.0 if full or t <= CURVE_T[0] else ease_out(prog(t, *CURVE_T), 1.25)
        if u0 < 0.95:
            pts = [curve_pt(u0 + (1 - u0) * i / 36) for i in range(37)]
            V.ground_path(ctx, cam, pts, 0.1, (*CYAN, 0.95 * k), dash=(0.6, 0.45), offset=-CLOCK[0] * 3,
                          flat=False, min_px=4)
        V.ground_ring(ctx, cam, CURVE[3], 1.0 + 0.2 * pulse(2.0), 0.06, (*CYAN, 0.95 * k), flat=False)
        V.ground_disc(ctx, cam, CURVE[3], 0.22, (*CYAN, 0.95 * k))

    def run9(ctx, cam, t, k, full=False):
        s0 = 0.0 if full or t <= RUN9_T[0] else sprint(prog(t, *RUN9_T))
        if s0 < 0.9:
            pts = bez_pts(RUN9, s0, 1.0, 30)
            V.ground_path(ctx, cam, pts, 0.12, (*V.BLUE_L, 0.95 * k), dash=(0.9, 0.6), offset=-CLOCK[0] * 4,
                          flat=False, min_px=4)
            V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.0, (*V.BLUE_L, 0.95 * k))

    def ground(ctx, cam, t, k):
        a = k * fade(t, 6.38, 6.46, 6.58, 6.72)
        if a > 0:
            r = RW7.pos(6.8)
            V.ground_path(ctx, cam, [ball3(t)[:2], r], 0.1, (*CYAN, 0.9 * a), dash=(0.7, 0.45),
                          offset=-CLOCK[0] * 3, flat=False, min_px=4)
            V.ground_ring(ctx, cam, r, 0.9 + 0.2 * pulse(2.0), 0.06, (*CYAN, 0.9 * a), flat=False)
        a = k * fade(t, 7.36, 7.42, 8.3, 8.45)
        if a > 0:
            curve_ahead(ctx, cam, t, a)
            run9(ctx, cam, t, a)

    def ground_vision(ctx, cam, t, k):
        curve_ahead(ctx, cam, t, k, full=True)
        run9(ctx, cam, t, k, full=True)

    def air(ctx, cam, t, k):
        V.label3(ctx, cam, (*RW7.pos(6.8), 2.5), "DOPPELPASS", CYAN, k * fade(t, 6.4, 6.48, 6.6, 6.72), size=32)

    def screen(ctx, cam, t, t_out):
        V.whip_lines(ctx, 0.8 * fade(t, 7.1, 7.15, 7.22, 7.28), seed=11)
        recv = cam.proj(ball3(7.21))
        if recv:
            V.impact(ctx, recv[:2], t, 7.21, size=0.35)
        foot = cam.proj(ball3(6.549))
        if foot:
            sw = V.keys(t, [(6.43, -1.0), (6.55, 0.0), (6.68, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1, follow=(-60, -200))
            V.impact(ctx, foot[:2], t, 6.55, size=0.5)
        foot = cam.proj((CURVE[0][0], CURVE[0][1], 0.11))
        if foot:
            sw = V.keys(t, [(7.36, -1.0), (7.45, 0.0), (7.6, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1, follow=(-240, -260))
            V.impact(ctx, foot[:2], t, CURVE_T[0], "ギュンッ", sfx_pos=(foot[0] + 150, foot[1] - 330), size=0.8)

    seg = Seg(ZOM, "POV · 11", cam, ground, air, screen, highlight=[RW7], focus=lambda t: (*RW7.pos(t), 1.0))
    cache = {}
    # the picture the 11 "sees": a little above and behind his own eyes, the moment the ball reaches the 9
    VIS = dict(pos=(38.5, 32.0, 6.0), yaw=-8.0, pitch=-19.0, fov=46.0, shift=(0.0, -30.0), t=8.42)

    def vision(**kw):
        a = dict(VIS, **kw)
        vc = V.Cam.angles(a["pos"], a["yaw"], a["pitch"], a["fov"], 0.0, a["shift"])
        vis = Seg(ZOM, None, lambda t, t_out, env: vc, ground_vision)
        pic = V.render_pov(vid, vis, a["t"], 0.0)
        b = vc.proj(ball3(a["t"]))                         # the last piece: ball arriving at the 9
        n = vc.proj((*ST9.pos(a["t"]), 0.9))
        return pic, ((b[0] + n[0]) / 2, (b[1] + n[1]) / 2)

    def show():
        if "show" not in cache:
            pic, miss = vision()
            cache["show"] = PZ.PuzzleShow(pic, RECT, miss)
        return cache["show"]

    def insert_fn(v, tau, t_out, p):
        before = v.scene(seg, 7.35, t_out) if p < 0.1 else None
        return show().insert(before, p, t_out)

    def finale_fn(v, tau, t_out, p):
        before = v.scene(seg, 8.45, t_out) if p < 0.06 else None
        return show().finale(before, p, t_out)

    vid = PovVideo(play, ball3, [(0.0, BOARD), (6.15, seg)],
                   [dict(th=6.15, kind="zoom", l1="POV", l2="DIE 11"),
                    dict(th=7.35, kind="custom", fn=insert_fn),
                    dict(th=8.45, kind="custom", fn=finale_fn)],
                   stops=[6.5], poses={RW7: rw7_pose, R4: r4_pose, GK: lambda t: {"face_ball": True}},
                   goal_t=None, fast=[(6.55, 6.8), (6.95, 7.25), CURVE_T])
    vid.show = show
    vid.vision = vision
    vid.rect = RECT
    return vid


# ====================================================================== Video 5: Die kurze Ecke -> POV 11 -> Direktabnahme
def pov_ecke():
    import puzzle as PZ
    from plays_corner import (CROSS_T, FIN_T, GOAL_PT, GOAL_T, RUN11, RUN11_T, SET_TO, SHOT_T, STRIKE,
                              kurze_ecke, shot_u)
    play = kurze_ecke()
    tr = play.tracks
    ZOM, K17, GK = tr["ZOM"], tr["K17"], tr["GK"]
    RECT = (90.0, 610.0, 900.0, 720.0)
    GOAL3 = (GOAL_PT[0], 0.0, 0.4)                    # where the shot crosses the line
    STOP = 2.45
    S1 = play.hold_window(STOP)[0]

    def ball3(t):
        x, y = play.ball(t)
        if t < SHOT_T[0]:
            z = 0.11
        elif t < SHOT_T[1]:
            z = 0.11 + 0.31 * shot_u(t)                # driven and low into the far corner
        else:
            z = 0.42 + (0.11 - 0.42) * ease_io(prog(t, SHOT_T[1], SHOT_T[1] + 0.3))
        return (x, y, z)

    def seen(start, t, out_t):
        """Metavision overlays: switch on with the time-stop, fade out in scene time."""
        return prog(CLOCK[0], start - 0.15, start + 0.3) * (1 - prog(t, out_t, out_t + 0.2))

    def k17_pose(t):
        d = (STRIKE[0] - SET_TO[0], STRIKE[1] - SET_TO[1])
        n = math.hypot(*d)
        ex = {"face": (d[0] / n, d[1] / n)}
        k = V.keys(t, [(2.07, 0.0), (2.15, 0.6), (2.22, 1.0), (2.4, 0.0)], ease=V.linear)
        if k > 0:
            ex["kick"] = k
        return ex

    def gk_pose(t):
        if t < SHOT_T[0] + 0.03:
            return {"face_ball": True}
        return {"face": (0.0, 1.0), "dive": ease_out(prog(t, SHOT_T[0] + 0.03, SHOT_T[0] + 0.3), 2.0),
                "dive_dir": -1.0}

    watch = lambda t: {"face_ball": True}             # noqa: E731  every head turns to the ball
    poses = {tr[k]: watch for k in ("NP", "Z1", "Z2", "Z3", "Z4", "M9", "M4", "R7", "RP", "RD", "S7", "N9", "C4",
                                    "C5", "D6")}
    poses[K17] = k17_pose
    poses[GK] = gk_pose

    YAW = [(2.0, -66.0), (2.45, -64.0), (2.75, -59.0), (2.9, -50.0), (3.0, -32.0), (3.05, -12.0), (3.1, 8.0),
           (3.15, 22.0), (3.3, 30.0), (3.55, 33.0)]
    PITCH = [(2.0, -6.0), (2.45, -7.0), (2.75, -9.0), (2.9, -12.0), (3.0, -17.0), (3.1, -19.0), (3.15, -16.0),
             (3.3, -8.0), (3.55, -4.0)]
    FOVK = [(2.0, V.FOV), (2.2, 56.0), (3.15, 56.0), (3.3, 50.0), (3.55, 44.0)]

    def cam(t, t_out, env):
        x, y = ZOM.pos(t)
        bob, roll = V.head_motion(ZOM, t, 0.04)
        fov = V.keys(t, FOVK) * (1 - 0.04 * env)
        sh = [V.shake(t, SHOT_T[0], 16.0), V.shake(t, GOAL_T, 22.0, 0.45)]
        return V.Cam.angles((x, y, V.EYE + bob), V.keys(t, YAW), V.keys(t, PITCH), fov, roll,
                            (sum(q[0] for q in sh), sum(q[1] for q in sh)))

    def ground(ctx, cam, t, k):
        a = k * fade(t, 2.0, 2.1, 2.9, 2.98)           # where the ball and the 11 will meet
        if a > 0:
            b = ball3(t)[:2] if t >= CROSS_T[0] else SET_TO
            V.ground_path(ctx, cam, [b, STRIKE], 0.1, (*CYAN, 0.85 * a), dash=(0.7, 0.45), offset=-CLOCK[0] * 3,
                          flat=False, min_px=4)
            V.ground_ring(ctx, cam, STRIKE, 0.9 + 0.2 * pulse(2.0), 0.06, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, STRIKE, 0.2, (*CYAN, 0.9 * a))
        a = k * seen(S1, t, 2.6)                       # the stop: his own run, behind their backs
        if a > 0:
            u0 = sprint(prog(t, *RUN11_T)) if t > RUN11_T[0] else 0.0
            pts = bez_pts(RUN11, min(0.9, u0 + 0.05), 1.0, 30)
            V.ground_path(ctx, cam, pts, 0.14, (*CYAN, 0.95 * a), dash=(0.9, 0.6), offset=-CLOCK[0] * 4,
                          flat=False, min_px=4)
            V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.1, (*CYAN, 0.95 * a))

    def shot_line(ctx, cam, a):
        V.air_dots(ctx, cam, [V.vlerp((STRIKE[0], STRIKE[1], 0.11), GOAL3, i / 26) for i in range(2, 26)],
                   (*CYAN, 0.9 * a), 0.06)
        V.goal_target(ctx, cam, GOAL3, 0.45, a)

    def air(ctx, cam, t, k):
        V.label3(ctx, cam, (STRIKE[0], STRIKE[1], 1.25), "TOTER WINKEL", CYAN, k * seen(S1, t, 2.6), size=36,
                 spacing=5)
        a = k * fade(t, 3.03, 3.09, 3.16, 3.24)
        if a > 0:
            shot_line(ctx, cam, a)
            V.label3(ctx, cam, (GOAL3[0], 0.0, 3.0), "LANGES ECK", CYAN, a, size=32)

    def screen(ctx, cam, t, t_out):
        pos, vel, _ = V.body_state(ZOM, t)
        s = 0.38 * clamp((math.hypot(*vel) - 5.0) / 5.0) * fade(t, 2.0, 2.1, 3.04, 3.12)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=61)
        V.whip_lines(ctx, 0.6 * fade(t, 2.97, 3.01, 3.08, 3.12), seed=13)
        foot = cam.proj((STRIKE[0], STRIKE[1], 0.11))
        if foot:
            sw = V.keys(t, [(3.04, -1.0), (3.15, 0.0), (3.27, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1, follow=(-120, -320))
            V.impact(ctx, foot[:2], t, SHOT_T[0], "ズドンッ", sfx_pos=(foot[0] + 130, foot[1] - 330), size=0.9)

    seg = Seg(ZOM, "POV · 11", cam, ground, air, screen, highlight=[K17, "ball"],
              focus=lambda t: ball3(t))
    cache = {}
    # the picture the 11 "sees" before he shoots: a little above and behind him, the ball already in the net
    VIS = dict(pos=(25.5, 17.5, 5.0), yaw=24.0, pitch=-16.0, fov=46.0, shift=(0.0, -30.0), t=GOAL_T + 0.03)

    def vision(**kw):
        a = dict(VIS, **kw)
        vc = V.Cam.angles(a["pos"], a["yaw"], a["pitch"], a["fov"], 0.0, a["shift"])
        vis = Seg(ZOM, None, lambda t, t_out, env: vc, None, lambda ctx, c, t, k: shot_line(ctx, c, k))
        g, vid.goal_t = vid.goal_t, None               # no goal flash in the vision
        pic = V.render_pov(vid, vis, a["t"], 0.0)
        vid.goal_t = g
        b = vc.proj(ball3(a["t"]))                     # the last piece: the ball in the net
        return pic, b[:2]

    def show():
        if "show" not in cache:
            pic, miss = vision()
            cache["show"] = PZ.PuzzleShow(pic, RECT, miss)
        return cache["show"]

    def insert_fn(v, tau, t_out, p):
        before = v.scene(seg, 3.1, t_out) if p < 0.1 else None
        return show().insert(before, p, t_out)

    def finale_fn(v, tau, t_out, p):
        before = v.scene(seg, FIN_T, t_out) if p < 0.06 else None
        return show().finale(before, p, t_out)

    vid = PovVideo(play, ball3, [(0.0, BOARD), (2.0, seg)],
                   [dict(th=2.0, kind="zoom", l1="POV", l2="DIE 11"),
                    dict(th=3.1, kind="custom", fn=insert_fn),
                    dict(th=FIN_T, kind="custom", fn=finale_fn)],
                   stops=[STOP], poses=poses, goal_t=GOAL_T,
                   fast=[(0.6, 1.38), (1.42, 1.85), CROSS_T, SHOT_T])
    vid.goal_text = False
    vid.show = show
    vid.vision = vision
    vid.rect = RECT
    return vid


# ====================================================================== Video 6: Der Dritte Mann -> POV 11 -> Abschluss
def pov_dritter():
    import puzzle as PZ
    from plays_third import (B9, FIN_T, GOAL_PT, GOAL_T, PASS1_T, PASS2_T, RECV_B, RUN11, RUN11_T, SHOT_FROM,
                             SHOT_T, TOUCH_T, dritter_mann, roll, shot_u)
    play = dritter_mann()
    tr = play.tracks
    ZOM, ST9, D6, GK = tr["ZOM"], tr["ST9"], tr["D6"], tr["GK"]
    RECT = (90.0, 610.0, 900.0, 720.0)
    GOAL3 = (GOAL_PT[0], 0.0, 0.35)                   # where the shot crosses the line
    STOP = 2.42
    S1 = play.hold_window(STOP)[0]

    def ball3(t):
        x, y = play.ball(t)
        if t < SHOT_T[0]:
            z = 0.11
        elif t < SHOT_T[1]:
            z = 0.11 + 0.26 * shot_u(t)                # low and hard into the far corner
        else:
            z = 0.37 + (0.11 - 0.37) * ease_io(prog(t, SHOT_T[1], SHOT_T[1] + 0.3))
        return (x, y, z)

    def seen(start, t, out_t):
        """Metavision overlays: switch on with the time-stop, fade out in scene time."""
        return prog(CLOCK[0], start - 0.15, start + 0.3) * (1 - prog(t, out_t, out_t + 0.2))

    def unit(a, b):
        d = (b[0] - a[0], b[1] - a[1])
        n = math.hypot(*d) or 1.0
        return (d[0] / n, d[1] / n)

    def d6_pose(t):
        ex = {"face": unit(D6.pos(t), B9)}
        k = V.keys(t, [(1.12, 0.0), (1.17, 0.6), (1.21, 1.0), (1.4, 0.0)], ease=V.linear)
        if k > 0:
            ex["kick"] = k
        return ex

    def st9_pose(t):
        if t < 1.9 or t > 2.3:
            return {"face_ball": True}
        ex = {"face": (0.55, -0.83)}                   # open body: first time into the run
        k = V.keys(t, [(1.93, 0.0), (1.98, 0.6), (2.02, 1.0), (2.2, 0.0)], ease=V.linear)
        if k > 0:
            ex["kick"] = k
        return ex

    def gk_pose(t):
        if t < SHOT_T[0] + 0.08:
            return {"face_ball": True}
        return {"face": (0.0, 1.0), "dive": 0.85 * ease_out(prog(t, SHOT_T[0] + 0.08, SHOT_T[0] + 0.34), 2.0),
                "dive_dir": 1.0}

    watch = lambda t: {"face_ball": True}             # noqa: E731  every head turns to the ball
    poses = {tr[k]: watch for k in ("R5", "R4", "R2", "R3", "R7", "R6", "R8", "R11", "D8", "RW7", "LW17", "RB2",
                                    "LB3")}
    poses[D6] = d6_pose
    poses[ST9] = st9_pose
    poses[GK] = gk_pose

    YAW = [(1.95, -122.0), (2.12, -124.0), (2.2, -95.0), (2.28, -52.0), (2.36, -33.0), (2.5, -32.0),
           (2.62, -44.0), (2.76, -58.0), (2.88, -48.0), (2.97, -30.0), (3.05, -25.0), (3.2, -22.0),
           (3.38, -23.0), (3.48, -27.0), (3.62, -30.0), (3.8, -30.5)]
    PITCH = [(1.95, -8.0), (2.12, -9.0), (2.3, -10.0), (2.5, -10.0), (2.65, -16.0), (2.85, -24.0),
             (3.0, -26.0), (3.12, -21.0), (3.25, -19.0), (3.38, -20.0), (3.46, -12.0), (3.6, -5.0),
             (3.8, -4.0)]
    FOVK = [(1.95, V.FOV), (2.1, 56.0), (3.38, 56.0), (3.55, 50.0), (3.8, 44.0)]

    def cam(t, t_out, env):
        x, y = ZOM.pos(t)
        bob, roll_ = V.head_motion(ZOM, t, 0.04)
        fov = V.keys(t, FOVK) * (1 - 0.04 * env)
        sh = [V.shake(t, TOUCH_T[0], 6.0, 0.2), V.shake(t, SHOT_T[0], 16.0), V.shake(t, GOAL_T, 22.0, 0.45)]
        return V.Cam.angles((x, y, V.EYE + bob), V.keys(t, YAW), V.keys(t, PITCH), fov, roll_,
                            (sum(q[0] for q in sh), sum(q[1] for q in sh)))

    def ground(ctx, cam, t, k):
        a = k * fade(t, 2.2, 2.32, 2.92, 3.0)          # where the ball and the 11 will meet
        if a > 0:
            b = ball3(t)[:2] if t >= PASS2_T[0] else B9
            V.ground_path(ctx, cam, [b, RECV_B], 0.1, (*CYAN, 0.85 * a), dash=(0.7, 0.45), offset=-CLOCK[0] * 3,
                          flat=False, min_px=4)
            V.ground_ring(ctx, cam, RECV_B, 0.9 + 0.2 * pulse(2.0), 0.06, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, RECV_B, 0.2, (*CYAN, 0.9 * a))
        a = k * seen(S1, t, 2.6)                       # the stop: his own run, into the hole
        if a > 0:
            u0 = sprint(prog(t, *RUN11_T)) if t > RUN11_T[0] else 0.0
            pts = bez_pts(RUN11, min(0.9, u0 + 0.05), 1.0, 30)
            V.ground_path(ctx, cam, pts, 0.14, (*CYAN, 0.95 * a), dash=(0.9, 0.6), offset=-CLOCK[0] * 4,
                          flat=False, min_px=4)
            V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.1, (*CYAN, 0.95 * a))

    def shot_line(ctx, cam, a):
        V.air_dots(ctx, cam, [V.vlerp((SHOT_FROM[0], SHOT_FROM[1], 0.11), GOAL3, i / 26) for i in range(2, 26)],
                   (*CYAN, 0.9 * a), 0.06)
        V.goal_target(ctx, cam, GOAL3, 0.45, a)

    def air(ctx, cam, t, k):
        V.label3(ctx, cam, (RECV_B[0], RECV_B[1], 1.3), "LOCH", CYAN, k * seen(S1, t, 2.6), size=40, spacing=6)
        a = k * fade(t, 3.26, 3.32, 3.41, 3.48)
        if a > 0:
            shot_line(ctx, cam, a)
            V.label3(ctx, cam, (GOAL3[0], 0.0, 3.0), "LANGES ECK", CYAN, a, size=32)

    def screen(ctx, cam, t, t_out):
        pos, vel, _ = V.body_state(ZOM, t)
        s = 0.38 * clamp((math.hypot(*vel) - 5.0) / 5.0) * fade(t, 1.95, 2.05, 2.95, 3.05)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=67)
        V.whip_lines(ctx, 0.7 * fade(t, 2.14, 2.18, 2.28, 2.34), seed=17)
        touch = cam.proj((RECV_B[0], RECV_B[1], 0.11))
        if touch:
            sw = V.keys(t, [(2.93, -1.0), (3.0, 0.0), (3.1, 1.0)], ease=V.linear)
            V.pov_leg(ctx, touch[:2], sw, side=-1, follow=(-40, -110))
            V.impact(ctx, touch[:2], t, TOUCH_T[0], "トンッ", sfx_pos=(430, 1420), size=0.5, life=0.4)
        foot = cam.proj((SHOT_FROM[0], SHOT_FROM[1], 0.11))
        if foot:
            sw = V.keys(t, [(3.3, -1.0), (3.4, 0.0), (3.52, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1, follow=(-140, -320))
            V.impact(ctx, foot[:2], t, SHOT_T[0], "バシュッ", sfx_pos=(720, 1250), size=0.9)

    seg = Seg(ZOM, "POV · 11", cam, ground, air, screen, highlight=[ST9, "ball"],
              focus=lambda t: ball3(t))
    cache = {}
    # the picture the 11 "sees" before he shoots: a little above and behind him, the ball already in the net
    VIS = dict(pos=(36.5, 17.5, 5.2), yaw=-10.0, pitch=-18.0, fov=40.0, shift=(0.0, -30.0), t=GOAL_T + 0.03)

    def vision(**kw):
        a = dict(VIS, **kw)
        vc = V.Cam.angles(a["pos"], a["yaw"], a["pitch"], a["fov"], 0.0, a["shift"])
        vis = Seg(ZOM, None, lambda t, t_out, env: vc, None, lambda ctx, c, t, k: shot_line(ctx, c, k))
        g, vid.goal_t = vid.goal_t, None               # no goal flash in the vision
        pic = V.render_pov(vid, vis, a["t"], 0.0)
        vid.goal_t = g
        b = vc.proj(ball3(a["t"]))                     # the last piece: the ball in the net
        return pic, b[:2]

    def show():
        if "show" not in cache:
            pic, miss = vision()
            cache["show"] = PZ.PuzzleShow(pic, RECT, miss)
        return cache["show"]

    def insert_fn(v, tau, t_out, p):
        before = v.scene(seg, 3.38, t_out) if p < 0.1 else None
        return show().insert(before, p, t_out)

    def finale_fn(v, tau, t_out, p):
        before = v.scene(seg, FIN_T, t_out) if p < 0.06 else None
        return show().finale(before, p, t_out)

    vid = PovVideo(play, ball3, [(0.0, BOARD), (1.95, seg)],
                   [dict(th=1.95, kind="zoom", l1="POV", l2="DIE 11"),
                    dict(th=3.38, kind="custom", fn=insert_fn),
                    dict(th=FIN_T, kind="custom", fn=finale_fn)],
                   stops=[STOP], poses=poses, goal_t=GOAL_T,
                   fast=[PASS1_T, PASS2_T, SHOT_T])
    vid.goal_text = False
    vid.show = show
    vid.vision = vision
    vid.rect = RECT
    return vid

# ====================================================================== Video 10: Die Direkt-Kette (Jonis Reel)
def pov_kette(replay=False, lang="de", hook=None):
    """Die Direkt-Kette. replay=True: Jonis neuer Ablauf (ganzer Spielzug von oben, zurückspulen, dann POV)."""
    import puzzle as PZ
    from plays_kette import (CROSS_FROM, CROSS_T, FIN_T, FLICK_T, GOAL3, GOAL_T, HEAD, MEET, RECV, RUN8B,
                             SHOT_T, TOUCH_T, VOL, VOLLEY_T, arc3, ball3, direkt_kette, direkt_kette_replay,
                             draw_link, say)

    class _Same:
        def __call__(self, t):
            return t

        def scene(self, t):
            return t

    if replay:
        play = direkt_kette_replay(lang)
        Wp, base, wtr = play.warp, play.base_tracks, play.tracks
        J, FIN = Wp.jump, play.fin_t
    else:
        play = direkt_kette(lang)
        Wp, base = _Same(), play.tracks
        wtr = base
        J, FIN = 1.8, FIN_T
    ZOM, D8, GK = base["ZOM"], base["D8"], base["GK"]
    RECT = (90.0, 610.0, 900.0, 720.0)
    STOP = Wp.scene(4.4)
    S1 = play.hold_window(STOP)[0]

    def seen(start, t, out_t):
        """Metavision overlays: switch on with the time-stop, fade out in play time."""
        return prog(CLOCK[0], start - 0.15, start + 0.3) * (1 - prog(t, out_t, out_t + 0.2))

    def unit(a, b):
        d = (b[0] - a[0], b[1] - a[1])
        n = math.hypot(*d) or 1.0
        return (d[0] / n, d[1] / n)

    def d8_pose(t):
        if 2.55 <= t <= 3.0:                               # contact 2: the volley into the 11's run
            ex = {"face": unit(VOL[:2], RECV[:2])}
            k = V.keys(t, [(2.6, 0.0), (2.68, 0.6), (2.74, 1.0), (2.95, 0.0)], ease=V.linear)
            if k > 0:
                ex["kick"] = k
            return ex
        if 5.3 <= t <= 5.8:                                # contact 5: first time into the far corner
            ex = {"face": unit(MEET, GOAL3[:2])}
            k = V.keys(t, [(5.38, 0.0), (5.45, 0.6), (5.5, 1.0), (5.7, 0.0)], ease=V.linear)
            if k > 0:
                ex["kick"] = k
            return ex
        return {}

    def gk_pose(t):
        if t < SHOT_T[0] + 0.06:
            return {"face_ball": True}
        return {"face": (0.0, 1.0), "dive": 0.9 * ease_out(prog(t, SHOT_T[0] + 0.06, SHOT_T[0] + 0.34), 2.0),
                "dive_dir": 1.0}

    watch = lambda t: {"face_ball": True}             # noqa: E731  every head turns to the ball
    poses = {wtr[k]: watch for k in ("R6", "R3", "R4", "R5", "R2", "R8", "R10", "R7", "R11", "IV4", "IV5", "D6",
                                     "ST9", "RW7", "LW17", "LB3", "RB2")}
    poses[wtr["D8"]] = lambda t: d8_pose(Wp(t))
    poses[wtr["GK"]] = lambda t: gk_pose(Wp(t))

    YAW = [(1.8, 194.0), (1.97, 193.0), (2.04, 190.0), (2.1, 178.0), (2.18, 140.0), (2.26, 92.0), (2.34, 45.0),
           (2.42, 12.0), (2.52, -12.0), (2.62, -26.0), (2.75, -32.0), (3.1, -33.0), (3.5, -31.0), (3.85, -21.0),
           (3.98, 2.0), (4.05, 12.0), (4.14, 6.0), (4.27, -26.0), (4.4, -56.0), (4.86, -56.0), (4.98, -40.0),
           (5.02, -36.0), (5.12, -47.0), (5.3, -50.0), (5.5, -46.0), (5.7, -40.0), (5.92, -38.0), (6.25, -38.0)]
    PITCH = [(1.8, 30.0), (1.9, 37.0), (1.97, 41.0), (2.02, 43.0), (2.08, 36.0), (2.16, 18.0), (2.3, 0.0),
             (2.45, -6.0), (2.62, -3.0), (2.75, -6.0), (3.1, -3.0), (3.5, 1.0), (3.85, -12.0), (3.98, -28.0),
             (4.05, -34.0), (4.15, -26.0), (4.28, -14.0), (4.4, -13.0), (4.86, -14.0), (4.98, -28.0),
             (5.02, -30.0), (5.12, -16.0), (5.3, -11.0), (5.5, -8.0), (5.7, -6.0), (5.92, -5.0), (6.25, -5.0)]
    FOVK = [(1.8, V.FOV), (2.0, 52.0), (2.3, 56.0), (3.9, 56.0), (4.05, 54.0), (4.4, 62.0), (4.9, 62.0),
            (5.0, 56.0), (5.5, 54.0), (5.92, 46.0)]

    def cam(t, t_out, env):
        t = Wp(t)
        x, y = ZOM.pos(t)
        bob, roll_ = V.head_motion(ZOM, t, 0.04)
        fov = V.keys(t, FOVK) * (1 - 0.04 * env)
        sh = [V.shake(t, FLICK_T[0], 14.0, 0.3), V.shake(t, TOUCH_T[0], 6.0, 0.2), V.shake(t, CROSS_T[0], 10.0),
              V.shake(t, GOAL_T, 20.0, 0.45)]
        return V.Cam.angles((x, y, V.EYE + bob), V.keys(t, YAW), V.keys(t, PITCH), fov, roll_,
                            (sum(q[0] for q in sh), sum(q[1] for q in sh)))

    def chain3(ctx, cam, t0, t1, t, alpha, rgb=CYAN):
        """The ball's path as a chain of links, in perspective."""
        if t <= t0 or alpha <= 0:
            return
        te = min(t, t1)
        n = max(2, int((te - t0) / 0.01))
        pts = [ball3(t0 + (te - t0) * i / n) for i in range(n + 1)]
        acc, nxt, k = 0.0, 0.0, 0
        for a, b in zip(pts, pts[1:]):
            seg_ = math.dist(a, b)
            while seg_ > 0 and nxt <= acc + seg_:
                u = (nxt - acc) / seg_
                c = V.vlerp(a, b, u)
                pc, pd = cam.proj(c), cam.proj(b)
                if pc and pd and (abs(pd[0] - pc[0]) + abs(pd[1] - pc[1])) > 0.01:
                    size = clamp(cam.f * 0.3 / pc[2] / 19.0, 0.18, 1.4)
                    draw_link(ctx, pc[0], pc[1], math.atan2(pd[1] - pc[1], pd[0] - pc[0]), k, size, alpha, rgb)
                k += 1
                nxt += 0.62
            acc += seg_

    def runner(ctx, cam, t, k, full=False):
        s0 = 0.0 if full or t <= 2.85 else sprint(prog(t, 2.85, CROSS_T[1] + 0.02))
        if s0 < 0.92:
            pts = bez_pts(RUN8B, s0, 1.0, 30)
            V.ground_path(ctx, cam, pts, 0.13, (*V.BLUE_L, 0.95 * k), dash=(0.9, 0.6), offset=-CLOCK[0] * 4,
                          flat=False, min_px=4)
            V.ground_arrow(ctx, cam, pts[-1], pts[-4], 1.0, (*V.BLUE_L, 0.95 * k))

    def cross_line(ctx, cam, t, k, full=False):
        b = CROSS_FROM if full or t < CROSS_T[0] else ball3(t)[:2]
        V.ground_path(ctx, cam, [b, MEET], 0.1, (*CYAN, 0.9 * k), dash=(0.7, 0.45), offset=-CLOCK[0] * 3,
                      flat=False, min_px=4)
        V.ground_ring(ctx, cam, MEET, 0.9 + 0.2 * pulse(2.0), 0.06, (*CYAN, 0.9 * k), flat=False)
        V.ground_disc(ctx, cam, MEET, 0.2, (*CYAN, 0.9 * k))

    def ground(ctx, cam, t, k):
        t = Wp(t)
        a = k * fade(t, 2.12, 2.22, 2.62, 2.74)            # where the flick drops: the 8 arrives
        if a > 0:
            V.ground_ring(ctx, cam, VOL[:2], 0.85 + 0.15 * pulse(2.0), 0.06, (*V.BLUE_L, 0.9 * a), flat=False)
        a = k * fade(t, 2.85, 2.95, 3.95, 4.06)            # where the volley comes down: in his stride
        if a > 0:
            V.ground_ring(ctx, cam, RECV[:2], 0.9 + 0.2 * pulse(2.0), 0.06, (*CYAN, 0.9 * a), flat=False)
            V.ground_disc(ctx, cam, RECV[:2], 0.2, (*CYAN, 0.9 * a))
        a = k * seen(S1, t, 4.9)                           # the stop: nobody goes with the 8
        if a > 0:
            runner(ctx, cam, t, a)
            cross_line(ctx, cam, t, a)
        a = k * fade(t, 4.98, 5.0, 5.3, 5.45)
        if a > 0:
            cross_line(ctx, cam, t, a)

    def ground_vision(ctx, cam, t, k):
        runner(ctx, cam, Wp(t), k, full=True)
        cross_line(ctx, cam, Wp(t), k, full=True)

    def air(ctx, cam, t, k):
        t = Wp(t)
        V.label3(ctx, cam, (*D8.pos(t), 2.7), say("DIE 8"), V.BLUE_L, k * fade(t, 2.46, 2.53, 2.64, 2.75), size=34)
        V.label3(ctx, cam, (*D8.pos(t), 2.7), say("UNGEDECKT"), V.BLUE_L, k * seen(S1, t, 4.9), size=38, spacing=5)
        chain3(ctx, cam, VOLLEY_T[0], VOLLEY_T[1], t, k * (1 - prog(t, VOLLEY_T[1] + 0.1, VOLLEY_T[1] + 0.45)))
        chain3(ctx, cam, CROSS_T[0], CROSS_T[1], t, k * (1 - prog(t, CROSS_T[1] + 0.1, CROSS_T[1] + 0.45)))
        a = k * fade(t, 2.86, 2.95, 3.9, 4.0)              # the rest of the volley's flight
        if a > 0:
            u0 = prog(t, *VOLLEY_T)
            V.air_dots(ctx, cam, [arc3(VOL, RECV, 1.8, u0 + (1 - u0) * i / 22) for i in range(1, 23)],
                       (*CYAN, 0.8 * a), 0.05)

    def screen(ctx, cam, t, t_out):
        t = Wp(t)
        head = cam.proj(HEAD)
        if head:                                           # contact 1: the glancing header
            V.impact(ctx, head[:2], t, FLICK_T[0], "ポンッ", sfx_pos=(690, 760), size=0.85, life=0.5)
        V.whip_lines(ctx, 0.85 * fade(t, 2.12, 2.16, 2.34, 2.42), seed=23)
        pos, vel, _ = V.body_state(ZOM, t)
        s = 0.34 * clamp((math.hypot(*vel) - 5.0) / 4.0) * fade(t, 2.4, 2.5, 3.85, 3.95)
        if s > 0:
            fp = cam.proj((pos[0] + vel[0] * 10, pos[1] + vel[1] * 10, V.EYE))
            V.speed_lines(ctx, fp[:2] if fp else (W / 2, V.CY), s, seed=71)
        recv = cam.proj((RECV[0], RECV[1], 0.11))
        if recv:                                           # contact 3: in his stride
            sw = V.keys(t, [(3.98, -1.0), (4.05, 0.0), (4.15, 1.0)], ease=V.linear)
            V.pov_leg(ctx, recv[:2], sw, side=1, follow=(-60, -170))
            V.impact(ctx, recv[:2], t, TOUCH_T[0], "トンッ", sfx_pos=(380, 1500), size=0.5, life=0.4)
        foot = cam.proj((CROSS_FROM[0], CROSS_FROM[1], 0.11))
        if foot:                                           # contact 4: low and hard across
            sw = V.keys(t, [(4.9, -1.0), (5.0, 0.0), (5.12, 1.0)], ease=V.linear)
            V.pov_leg(ctx, foot[:2], sw, side=1, follow=(-280, -200))
            V.impact(ctx, foot[:2], t, CROSS_T[0], "スパッ", sfx_pos=(640, 1330), size=0.8)
        shot = cam.proj((MEET[0], MEET[1], 0.11))
        if shot:                                           # contact 5: the 8 hits it first time
            V.impact(ctx, shot[:2], t, SHOT_T[0], "ドンッ", sfx_pos=(shot[0] - 40, shot[1] - 190), size=0.6,
                     life=0.45)

    D8w = wtr["D8"]
    seg = Seg(wtr["ZOM"], "POV · 11", cam, ground, air, screen, highlight=[D8w, "ball"],
              focus=lambda t: (*D8w.pos(t), 1.0))
    cache = {}
    # the picture the 11 "sees" before he crosses: above and behind him, the ball reaching the 8
    T_VIS = CROSS_T[1] - 0.02
    VIS = dict(pos=(49.5, 25.0, 6.8), yaw=-44.0, pitch=-19.0, fov=46.0, shift=(0.0, -30.0), t=Wp.scene(T_VIS))

    def vision(**kw):
        a = dict(VIS, **kw)
        vc = V.Cam.angles(a["pos"], a["yaw"], a["pitch"], a["fov"], 0.0, a["shift"])
        vis = Seg(wtr["ZOM"], None, lambda t, t_out, env: vc, ground_vision)
        g, vid.goal_t = vid.goal_t, None
        pic = V.render_pov(vid, vis, a["t"], 0.0)
        vid.goal_t = g
        b = vc.proj(ball3(T_VIS))                          # the last piece: the ball reaching the 8
        n = vc.proj((*D8.pos(T_VIS), 0.9))
        return pic, ((b[0] + n[0]) / 2, (b[1] + n[1]) / 2)

    def show():
        if "show" not in cache:
            pic, miss = vision()
            cache["show"] = PZ.PuzzleShow(pic, RECT, miss)
        return cache["show"]

    T_INS = Wp.scene(4.98)

    def insert_fn(v, tau, t_out, p):
        before = v.scene(seg, T_INS, t_out) if p < 0.1 else None
        return show().insert(before, p, t_out)

    def finale_fn(v, tau, t_out, p):
        before = v.scene(seg, FIN, t_out) if p < 0.06 else None
        return show().finale(before, p, t_out)

    sh = lambda a, b: (Wp.scene(a), Wp.scene(b))          # noqa: E731
    vid = PovVideo(play, lambda t: ball3(Wp(t)), [(0.0, BOARD), (J, seg)],
                   [dict(th=J, kind="zoom", l1="POV", l2=say("DIE 11")),
                    dict(th=T_INS, kind="custom", fn=insert_fn),
                    dict(th=FIN, kind="custom", fn=finale_fn)],
                   stops=[STOP], poses=poses, goal_t=Wp.scene(GOAL_T),
                   fast=[sh(FLICK_T[0] + 0.02, FLICK_T[1]), sh(*VOLLEY_T), sh(*CROSS_T), sh(*SHOT_T)])
    vid.goal_text = False
    vid.show = show
    vid.vision = vision
    vid.rect = RECT
    if hook:                                       # hook card: frozen POV frame + question in the first second
        vid.hook = dict(seg=seg, t=Wp.scene(hook.get("t", 5.04)), lines=hook["lines"])
    return vid

VIDEOS = {"pov1_raumdeuter": pov_raumdeuter, "zom5_genialer_pass": pov_genialer_pass,
          "pov2_trick_freistoss": pov_trick, "pov2_trick_freistoss_11": pov_trick11,
          "zom7_tikitaka": pov_tikitaka, "zom8_kurze_ecke": pov_ecke, "zom9_dritter_mann": pov_dritter,
          "zom10_direkt_kette": pov_kette,
          "zom10b_direkt_kette": lambda: pov_kette(replay=True),
          "zom10c_one_touch_chain": lambda: pov_kette(replay=True, lang="en",
                                                     hook=dict(lines=["WOULD YOU", "SEE THIS PASS?"]))}


# ====================================================================== CLI
def check(v):
    play = v.play
    tracks = [(play.star, play.star_num), (play.keeper, "1")] + list(play.attackers) + list(play.defenders)
    pp = []
    t = 0.0
    while t < play.dur:
        pos = [(n, tr.pos(t)) for tr, n in tracks]
        for (na, pa), (nb, pb) in itertools.combinations(pos, 2):
            pp.append((round(math.dist(pa, pb), 2), round(t, 2), na, nb))
        t += 0.02
    print("closest players (need >= 2.9 m):", sorted(pp)[:5])


def info(v):
    play = v.play
    print(f"{play.name}: {play.dur_total:.2f}s total, {int(round(play.dur_total * FPS))} frames")
    for i, (t0, _, title, _) in enumerate(play.steps):
        print(f"  step {i + 1} '{title}' at {play.out_time(t0):.2f}s")
    for hh in play.holds:
        th = hh[0]
        s, e = play.hold_window(th)
        print(f"  hold @{th}: {s:.2f}-{e:.2f}s")
    if v.goal_t:
        print(f"  goal at {play.out_time(v.goal_t):.2f}s, end card at {play.out_time(play.end_t):.2f}s")


def _render_range(args):
    name, outdir, idx = args
    v = VIDEOS[name]()
    for i in idx:
        frame(v, i / FPS).write_to_png(os.path.join(outdir, f"{i:04d}.png"))
    return len(idx)


def main():
    name, mode = sys.argv[1], sys.argv[2]
    v = VIDEOS[name]()
    if mode == "info":
        info(v)
    elif mode == "check":
        check(v)
    elif mode in ("scenes", "at"):
        out = sys.argv[3]
        os.makedirs(out, exist_ok=True)
        for st in sys.argv[4:]:
            ts = v.play.out_time(float(st)) if mode == "scenes" else float(st)
            frame(v, ts).write_to_png(os.path.join(out, f"{name}_{mode}_{float(st):05.2f}.png"))
    elif mode == "frames":
        out = sys.argv[3]
        workers = int(sys.argv[4]) if len(sys.argv) > 4 else 2
        os.makedirs(out, exist_ok=True)
        n = int(round(v.play.dur_total * FPS))
        chunks = [list(range(k, n, workers)) for k in range(workers)]
        if workers == 1:
            _render_range((name, out, chunks[0]))
        else:
            from multiprocessing import Pool
            with Pool(workers) as pool:
                pool.map(_render_range, [(name, out, c) for c in chunks])
        print(f"{name}: {n} frames")


if __name__ == "__main__":
    main()
