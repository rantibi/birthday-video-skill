"""Contact sheets: numbered thumbnails so a person can answer "use 12, 31, 40; drop 17".

sheet.py <list.tsv> <image_dir> <out_prefix> [cols rows cell]
    list.tsv: first column = image name without .jpg inside image_dir (e.g. prep/meta.tsv with image_dir=prep).
sheet.py --folder <raw_folder> <out_prefix> [cols rows cell]
    Walks a raw source folder (sub-folders, HEIC, any file names), numbers every photo 1, 2, 3... and writes
    <out_prefix>_list.tsv (number \t path) next to the sheets, so "12" can be found again.
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageOps
import pillow_heif

pillow_heif.register_heif_opener()
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "fonts", "VarelaRound-Regular.ttf")
IMG = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp")
a = sys.argv[1:]
if a[:1] == ["--folder"] and len(a) >= 3:
    src, out, extra = a[1], a[2], a[3:]
    files = sorted(os.path.join(r, f) for r, _, fs in os.walk(src, followlinks=True) for f in fs
                   if f.lower().endswith(IMG) and not f.startswith("."))
    entries = [(str(i + 1), p) for i, p in enumerate(files)]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out + "_list.tsv", "w") as L:
        L.writelines(f"{n}\t{p}\n" for n, p in entries)
    print(len(entries), "photos; numbers in", out + "_list.tsv")
elif len(a) >= 3:
    mp, td, out, extra = a[0], a[1], a[2], a[3:]
    entries = [(n, os.path.join(td, n + ".jpg")) for n in (l.split("\t")[0].strip() for l in open(mp) if l.strip())]
else:
    sys.exit(__doc__)
cols, rows, cell = (int(x) for x in (extra[:3] or (8, 5, 260)))
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
font = ImageFont.truetype(FONT, 22)
per = cols * rows
for s in range(0, len(entries), per):
    sheet = Image.new("RGB", (cols * cell, rows * cell), "black")
    d = ImageDraw.Draw(sheet)
    for k, (n, path) in enumerate(entries[s:s + per]):
        try:
            im = Image.open(path)
            im.draft("RGB", (cell * 2, cell * 2))
            im = ImageOps.exif_transpose(im).convert("RGB")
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
