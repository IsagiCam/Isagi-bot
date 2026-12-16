import sys, glob
from PIL import Image, ImageDraw
pattern, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
names = sorted(glob.glob(pattern))
w, h = 360, 640
ims = [Image.open(n).convert("RGB").resize((w, h), Image.LANCZOS) for n in names]
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, (h + 24) * rows), (40, 40, 40))
d = ImageDraw.Draw(sheet)
for i, (im, n) in enumerate(zip(ims, names)):
    x, y = (i % cols) * w, (i // cols) * (h + 24)
    sheet.paste(im, (x, y + 24))
    d.text((x + 6, y + 6), n.split("/")[-1], fill=(255, 255, 0))
sheet.save(out)
print(len(ims))
