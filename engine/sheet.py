import sys, glob
from PIL import Image
prefix, out = sys.argv[1], sys.argv[2]
names = sorted(glob.glob(f"preview/{prefix}_*.png"))
ims = [Image.open(n).convert("RGB").crop((0, 205, 1080, 1555)).resize((540, 675), Image.LANCZOS) for n in names]
cols = 3
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (540 * cols, 675 * rows))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * 540, (i // cols) * 675))
sheet.save(out)
print(names)
