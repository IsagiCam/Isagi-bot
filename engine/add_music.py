"""Lay one of our own music tracks under a finished video, without vidIQ credits.

Usage: python3 add_music.py <video.mp4> <track.mp3> <out.mp4> [start_seconds]

The track loops to the video's length, fades in and out, and is levelled to
-14 LUFS (the level YouTube and Instagram play at). The picture is copied as is.
"""
import subprocess
import sys


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def add_music(video, track, out, start=0.0):
    dur = duration(video)
    fade_out = max(dur - 1.2, 0.0)
    audio = (f"[1:a]atrim=start={start},asetpts=PTS-STARTPTS,atrim=0:{dur:.3f},"
             f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out:.3f}:d=1.2,"
             f"loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-stream_loop", "-1", "-i", track,
                    "-filter_complex", audio, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{dur:.3f}",
                    "-movflags", "+faststart", out], check=True)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    add_music(a[0], a[1], a[2], float(a[3]) if len(a) > 3 else 0.0)
    print(a[2], round(duration(a[2]), 2), "s")
