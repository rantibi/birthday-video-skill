"""sheet.py <list.tsv> <image_dir> <out_prefix> [cols rows cell]

Contact sheets: numbered thumbnails so a person can answer "use 12, 31, 40; drop 17".
list.tsv: first column = image name without .jpg inside image_dir (e.g. prep/meta.tsv with image_dir=prep).
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "fonts", "VarelaRound-Regular.ttf")
if len(sys.argv) < 4:
    sys.exit(__doc__)
mp, td, out = sys.argv[1:4]
cols, rows, cell = (int(x) for x in (sys.argv[4:7] or (8, 5, 260)))
names = [l.split("\t")[0].strip() for l in open(mp) if l.strip()]
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
font = ImageFont.truetype(FONT, 22)
per = cols * rows
for s in range(0, len(names), per):
    sheet = Image.new("RGB", (cols * cell, rows * cell), "black")
    d = ImageDraw.Draw(sheet)
    for k, n in enumerate(names[s:s + per]):
        try:
            im = ImageOps.exif_transpose(Image.open(os.path.join(td, n + ".jpg"))).convert("RGB")
        except Exception:
            continue
        im.thumbnail((cell - 4, cell - 4))
        x, y = (k % cols) * cell, (k // cols) * cell
        sheet.paste(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2))
        tw = d.textlength(n, font=font)
        d.rectangle([x, y, x + tw + 8, y + 28], fill="black")
        d.text((x + 4, y + 1), n, font=font, fill="yellow")
    p = f"{out}_{s // per + 1:02d}.jpg"
    sheet.save(p, quality=80)
    print(p)
