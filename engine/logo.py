#!/usr/bin/env python3
"""Logo for @11isagiii – jersey-style '11' with a dashed run arrow (Laufweg) leading to the ball.

Writes SVG sources and PNG renders into the given folder (default: logo/).
"""
import math
import os
import sys

import cairosvg

K = 0.18          # italic skew of the numerals
CY = 500
CYAN = "#3DDBFF"


def skew(p):
    x, y = p
    return (x + (CY - y) * K, y)


def numeral_one(dx):
    pts = [(395, 240), (485, 240), (485, 760), (395, 760), (395, 352), (318, 410), (318, 320)]
    return [skew((x + dx - 4, y)) for x, y in pts]


def poly(pts):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"


NUM = poly(numeral_one(0)) + " " + poly(numeral_one(205))
S, C1, C2, E = (200, 795), (290, 985), (815, 935), (808, 335)
BALL = (810, 226)


def arrow_head():
    a = math.atan2(E[1] - C2[1], E[0] - C2[0])
    tip = (E[0] + math.cos(a) * 34, E[1] + math.sin(a) * 34)
    s = 74
    left = (tip[0] - s * math.cos(a - 0.5), tip[1] - s * math.sin(a - 0.5))
    right = (tip[0] - s * math.cos(a + 0.5), tip[1] - s * math.sin(a + 0.5))
    return poly([tip, left, right])


DEFS = f"""
  <defs>
    <linearGradient id="num" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFFFFF"/>
      <stop offset="1" stop-color="#CDEFFF"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.38"/>
      <stop offset="0.6" stop-color="{CYAN}" stop-opacity="0.10"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="bg" cx="0.5" cy="0.46" r="0.72">
      <stop offset="0" stop-color="#12306B"/>
      <stop offset="0.55" stop-color="#0A1631"/>
      <stop offset="1" stop-color="#060A14"/>
    </radialGradient>
  </defs>"""

MARK = f"""
  <g id="mark">
    <circle cx="500" cy="515" r="360" fill="url(#glow)"/>
    <path d="M{S[0]},{S[1]} C{C1[0]},{C1[1]} {C2[0]},{C2[1]} {E[0]},{E[1]}" fill="none"
          stroke="{CYAN}" stroke-width="28" stroke-linecap="round" stroke-dasharray="36 26"/>
    <path d="{arrow_head()}" fill="{CYAN}" stroke="{CYAN}" stroke-width="10" stroke-linejoin="round"/>
    <path d="{NUM}" fill="url(#num)"/>
    <circle cx="{BALL[0]}" cy="{BALL[1]}" r="40" fill="#FFFFFF"/>
    <circle cx="{BALL[0]}" cy="{BALL[1]}" r="40" fill="none" stroke="#0A1631" stroke-opacity="0.35" stroke-width="5"/>
  </g>"""


def mark_svg():
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000">{DEFS}{MARK}\n</svg>\n'


def profile_svg():
    rings = "".join(
        f'<circle cx="540" cy="540" r="{r}" fill="none" stroke="{CYAN}" stroke-opacity="{o}" stroke-width="{w}"/>'
        for r, o, w in ((300, 0.07, 3), (390, 0.07, 3), (470, 0.09, 3), (512, 0.55, 8)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1080" width="1080" height="1080">{DEFS}\n'
            f'  <rect width="1080" height="1080" fill="url(#bg)"/>\n  {rings}\n'
            f'  <g transform="translate(40,32)">{MARK}\n  </g>\n</svg>\n')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "logo"
    os.makedirs(out, exist_ok=True)
    files = {"logo_11_transparent.svg": mark_svg(), "profilbild_11isagiii.svg": profile_svg()}
    for name, svg in files.items():
        with open(os.path.join(out, name), "w") as f:
            f.write(svg)
    cairosvg.svg2png(bytestring=files["profilbild_11isagiii.svg"].encode(),
                     write_to=os.path.join(out, "profilbild_11isagiii.png"), output_width=1080, output_height=1080)
    cairosvg.svg2png(bytestring=files["logo_11_transparent.svg"].encode(),
                     write_to=os.path.join(out, "logo_11_transparent.png"), output_width=1200, output_height=1200)
    cairosvg.svg2png(bytestring=files["logo_11_transparent.svg"].encode(),
                     write_to=os.path.join(out, "mark_640.png"), output_width=640, output_height=640)
    print(sorted(os.listdir(out)))


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- transparent variants that work on any background
NAVY = "#0A1631"


def universal_svg():
    """White 11 + cyan run arrow with a navy outline: readable on light AND dark backgrounds."""
    arrow = f"M{S[0]},{S[1]} C{C1[0]},{C1[1]} {C2[0]},{C2[1]} {E[0]},{E[1]}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000">
  <defs>
    <linearGradient id="num" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFFFFF"/>
      <stop offset="1" stop-color="#E3F6FF"/>
    </linearGradient>
  </defs>
  <path d="{arrow}" fill="none" stroke="{NAVY}" stroke-width="60" stroke-linecap="round" stroke-dasharray="36 26"/>
  <path d="{arrow_head()}" fill="{NAVY}" stroke="{NAVY}" stroke-width="34" stroke-linejoin="round"/>
  <path d="{NUM}" fill="{NAVY}" stroke="{NAVY}" stroke-width="44" stroke-linejoin="round"/>
  <circle cx="{BALL[0]}" cy="{BALL[1]}" r="52" fill="{NAVY}"/>
  <path d="{arrow}" fill="none" stroke="{CYAN}" stroke-width="28" stroke-linecap="round" stroke-dasharray="36 26"/>
  <path d="{arrow_head()}" fill="{CYAN}" stroke="{CYAN}" stroke-width="10" stroke-linejoin="round"/>
  <path d="{NUM}" fill="url(#num)"/>
  <circle cx="{BALL[0]}" cy="{BALL[1]}" r="40" fill="#FFFFFF"/>
</svg>
"""


def dark_svg():
    """Navy 11 + blue arrow, for white or light backgrounds."""
    arrow = f"M{S[0]},{S[1]} C{C1[0]},{C1[1]} {C2[0]},{C2[1]} {E[0]},{E[1]}"
    blue = "#1C6DF2"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000">
  <defs>
    <linearGradient id="num" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#12306B"/>
      <stop offset="1" stop-color="{NAVY}"/>
    </linearGradient>
  </defs>
  <path d="{arrow}" fill="none" stroke="{blue}" stroke-width="28" stroke-linecap="round" stroke-dasharray="36 26"/>
  <path d="{arrow_head()}" fill="{blue}" stroke="{blue}" stroke-width="10" stroke-linejoin="round"/>
  <path d="{NUM}" fill="url(#num)"/>
  <circle cx="{BALL[0]}" cy="{BALL[1]}" r="40" fill="{NAVY}"/>
</svg>
"""


def variants(out):
    for name, svg in (("logo_11_universal.svg", universal_svg()), ("logo_11_dunkel.svg", dark_svg())):
        with open(os.path.join(out, name), "w") as f:
            f.write(svg)
        cairosvg.svg2png(bytestring=svg.encode(), write_to=os.path.join(out, name.replace(".svg", ".png")),
                         output_width=1200, output_height=1200)
