"""Board first, then the 11's POV as a replay (Jonis Wunsch vom 15.12.2026).

The whole play runs on the tactics board up to the goal, rewinds quickly, and the video then dives into the 11's
eyes and replays the decisive part from his point of view.

The engine only knows one scene clock, so the play is "time-warped": every track, the ball and every pose is read
at warp(t) instead of t.

    scene time  0 ............ t_end ...... t_end + rewind ..................>
    play time   0 ............ t_end  <<<<  t_replay ........................>
                 board, whole play    rewind    POV replay of the same play

Usage (see plays_kette.direkt_kette_replay and pov_plays.pov_kette(replay=True)):
    w = Warp(t_end=GOAL_T + 0.5, t_replay=1.8, rewind=0.9)
    tracks = {name: WarpTrack(tr, w) for name, tr in base_tracks.items()}   # build the Play with these
    ball = lambda t: base_ball(w(t))
    holds / steps / stops / transitions: in SCENE time; w.scene(t_play) converts a replay moment to scene time.
    POV closures: convert once with t0 = w(t) and keep using the plain (unwarped) tracks and times inside.
"""
from tactics import ease_io, lerp, prog


class Warp:
    def __init__(self, t_end, t_replay, rewind=0.9):
        self.t_end = t_end              # play time where the board part stops (a beat after the goal)
        self.t_replay = t_replay        # play time where the POV replay starts
        self.rewind = rewind            # scene seconds the board needs to rewind
        self.jump = t_end + rewind      # scene time where the POV replay starts

    def __call__(self, t):
        if t < self.t_end:
            return t
        if t < self.jump:
            return lerp(self.t_end, self.t_replay, ease_io(prog(t, self.t_end, self.jump)))
        return self.t_replay + (t - self.jump)

    def scene(self, t_play):
        """Scene time of a replay moment (play time >= t_replay)."""
        return self.jump + (t_play - self.t_replay)

    def rewinding(self, t):
        """0..1 while the board rewinds (with soft edges), else 0."""
        return prog(t, self.t_end - 0.05, self.t_end + 0.12) * (1 - prog(t, self.jump - 0.12, self.jump))


class WarpTrack:
    """A Track read through the warp. The engine only calls .pos(t)."""

    def __init__(self, track, warp):
        self.track = track
        self.warp = warp

    def pos(self, t):
        return self.track.pos(self.warp(t))
