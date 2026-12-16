"""Render candidate vision pictures with the puzzle grid on top (test only)."""
import sys, json
import cairo
import pov_plays as PP
import puzzle as PZ

v = PP.VIDEOS[sys.argv[3] if len(sys.argv) > 3 else "zom7_tikitaka"]()
cands = json.loads(sys.argv[1])
out = sys.argv[2]
from PIL import Image
ims = []
for i, kw in enumerate(cands):
    if "pos" in kw: kw["pos"] = tuple(kw["pos"])
    if "shift" in kw: kw["shift"] = tuple(kw["shift"])
    pic, miss = v.vision(**kw)
    ctx = cairo.Context(pic)
    puz = PZ.Puzzle(v.rect, 5, 4, 7)
    for rc in puz.cells():
        puz.path(ctx, *rc)
        ctx.set_source_rgba(1, 1, 1, 0.5)
        ctx.set_line_width(2)
        ctx.stroke()
    r, c = puz.cell_at(*miss)
    puz.path(ctx, r, c)
    ctx.set_source_rgba(1, 0.2, 0.2, 0.9)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.arc(miss[0], miss[1], 8, 0, 6.3)
    ctx.set_source_rgb(1, 0, 0)
    ctx.fill()
    fn = f"/tmp/vis_{i}.png"
    pic.write_to_png(fn)
    im = Image.open(fn).convert("RGB").crop((60, 560, 1020, 1380)).resize((480, 410))
    ims.append(im)
    print(i, kw, "missing at", [round(q) for q in miss], "cell", (r, c))
sheet = Image.new("RGB", (480 * len(ims), 410))
for i, im in enumerate(ims):
    sheet.paste(im, (480 * i, 0))
sheet.save(out)
