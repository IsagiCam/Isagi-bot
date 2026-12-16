#!/usr/bin/env python3
"""python3 render.py <play> check
   python3 render.py <play> preview <outdir> <scene_time> ...
   python3 render.py <play> frames <outdir>"""
import itertools
import math
import os
import sys

import tactics as T
from plays import PLAYS


def check(play):
    tracks = [(play.star, play.star_num), (play.keeper, "1")] + list(play.attackers) + list(play.defenders)
    pp, bp = [], []
    t = 0.0
    while t < play.dur:
        pos = [(n, tr.pos(t)) for tr, n in tracks]
        for (na, pa), (nb, pb) in itertools.combinations(pos, 2):
            pp.append((round(math.dist(pa, pb), 2), round(t, 2), na, nb))
        b = play.ball(t)
        for n, p in pos:
            bp.append((round(math.dist(b, p), 2), round(t, 2), n))
        t += 0.02
    print("closest players (need >= 2.9 m):", sorted(pp)[:4])
    print("closest ball-player (m):", sorted(bp)[:6])
    print(f"output duration: {play.dur_out:.2f}s")
    for i, (t0, _, title, _) in enumerate(play.steps):
        print(f"  step {i + 1} '{title}' starts at {play.out_time(t0):.2f}s")
    print(f"  end card at {play.out_time(play.end_t):.2f}s, goal at {play.out_time(play.goal_t):.2f}s")


def main():
    play = PLAYS[sys.argv[1]]()
    mode = sys.argv[2]
    if mode == "check":
        check(play)
    elif mode == "preview":
        out = sys.argv[3]
        os.makedirs(out, exist_ok=True)
        for st in sys.argv[4:]:
            ts = play.out_time(float(st))
            T.render(play, ts).write_to_png(os.path.join(out, f"{play.name}_{float(st):05.2f}.png"))
    elif mode == "frames":
        n = T.render_all(play, sys.argv[3])
        print(f"{play.name}: {n} frames")


if __name__ == "__main__":
    main()
