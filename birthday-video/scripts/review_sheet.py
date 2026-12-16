"""review_sheet.py <scan.tsv> <min_score> <outdir> [--per-burst MIN] [--min-width F] [--cols 6 --rows 5]

Turns face-scan hits into numbered review tiles: the whole photo next to a close crop of the subject's face,
so a human can judge the expression (not just "she is in it"), then packs them into contact sheets.
Writes outdir/NNN.jpg tiles, outdir/map.tsv (number, score, path) and outdir/sheet_XX.jpg.
Zip members (zip::member) are read in place.
When the hits run into the thousands (an archive that is mostly of the person), thin them first:
  --per-burst 5   keeps only the best photo of each burst: photos taken less than 5 minutes apart (by EXIF time,
                  else a date-time in the file name) are one burst; best = score x face size. Undated photos all stay.
  --min-width 0.04  drops hits where the face is narrower than 4% of the photo (too small to show).
"""
import sys, os, io, re, zipfile, argparse, numpy as np, cv2
from datetime import datetime
from PIL import Image, ImageOps, ImageDraw, ImageFont
import pillow_heif

pillow_heif.register_heif_opener()
from insightface.app import FaceAnalysis

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "fonts", "VarelaRound-Regular.ttf")
ap = argparse.ArgumentParser()
ap.add_argument("scan"); ap.add_argument("min", type=float); ap.add_argument("out")
ap.add_argument("--per-burst", type=float, default=0, help="minutes: keep the best photo per burst")
ap.add_argument("--min-width", type=float, default=0, help="smallest face width, as a fraction of the photo")
ap.add_argument("--cols", type=int, default=6); ap.add_argument("--rows", type=int, default=5)
a = ap.parse_args()

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "recognition"])
app.prepare(ctx_id=-1, det_size=(640, 640))
R = np.load(os.environ.get("BV_REF", "subject_ref.npy"))
IMG = (".jpg", ".jpeg", ".heic", ".heif", ".png", ".webp")


def open_any(p):
    if "::" in p:
        z, n = p.split("::", 1)
        return Image.open(io.BytesIO(zipfile.ZipFile(z).read(n)))
    return Image.open(p)


os.makedirs(a.out, exist_ok=True)
rows = [l.rstrip("\n").split("\t") for l in open(a.scan) if l.strip()]
rows = [r for r in rows if float(r[0]) >= a.min and r[4].lower().endswith(IMG) and float(r[3]) >= a.min_width]


def taken(p):
    try:
        ex = open_any(p).getexif()
        d = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        if d:
            return datetime.strptime(d[:19], "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    m = re.search(r"((?:19|20)\d\d)[-_]?(\d\d)[-_]?(\d\d)[-_ T]?(\d\d)?[-_.:]?(\d\d)?", os.path.basename(p.split("::")[-1]))
    try:
        return datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4] or 0), int(m[5] or 0)) if m else None
    except ValueError:
        return None


if a.per_burst:
    n0 = len(rows)
    dated = sorted(((taken(r[4]), r) for r in rows), key=lambda x: (x[0] is None, x[0] or datetime.min))
    keep, burst, last = [], [], None
    best = lambda b: max(b, key=lambda r: float(r[0]) * float(r[3]) ** 0.5)
    for t, r in dated:
        if t is None:
            keep.append(r); continue
        if burst and (t - last).total_seconds() > a.per_burst * 60:
            keep.append(best(burst)); burst = []
        burst.append(r); last = t
    if burst:
        keep.append(best(burst))
    rows = keep
    print(f"{n0} hits -> {len(rows)} after keeping the best per {a.per_burst:g}-minute burst")
m = open(os.path.join(a.out, "map.tsv"), "w")
tiles = []
for i, r in enumerate(sorted(rows, key=lambda r: r[4]), 1):
    p = r[4]
    try:
        im = ImageOps.exif_transpose(open_any(p)).convert("RGB")
    except Exception:
        continue
    im.thumbnail((1600, 1600))
    fs = app.get(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR))
    if not fs:
        continue
    f = max(fs, key=lambda f: float(max(R @ (f.normed_embedding / np.linalg.norm(f.normed_embedding)))))
    x1, y1, x2, y2 = f.bbox; w, h = x2 - x1, y2 - y1
    face = im.crop((max(0, x1 - w * .6), max(0, y1 - h * .5), min(im.width, x2 + w * .6), min(im.height, y2 + h * 1.2)))
    face = face.resize((max(1, int(200 * face.width / max(1, face.height))), 200))
    full = im.copy(); full.thumbnail((300, 200))
    c = Image.new("RGB", (full.width + face.width + 4, 200), "black"); c.paste(full, (0, 0)); c.paste(face, (full.width + 4, 0))
    n = f"{i:03d}"; c.save(os.path.join(a.out, n + ".jpg"), quality=82); tiles.append((n, c))
    m.write(f"{n}\t{r[0]}\t{p}\n"); m.flush()

font = ImageFont.truetype(FONT, 24)
per, cw, chh = a.cols * a.rows, 520, 210
for s in range(0, len(tiles), per):
    sheet = Image.new("RGB", (a.cols * cw, a.rows * chh), "black"); d = ImageDraw.Draw(sheet)
    for k, (n, c) in enumerate(tiles[s:s + per]):
        x, y = (k % a.cols) * cw, (k // a.cols) * chh
        c = c.copy(); c.thumbnail((cw - 6, chh - 6)); sheet.paste(c, (x + 3, y + 3))
        d.rectangle([x + 3, y + 3, x + 60, y + 33], fill="black"); d.text((x + 8, y + 4), n, font=font, fill="yellow")
    out = os.path.join(a.out, f"sheet_{s // per + 1:02d}.jpg"); sheet.save(out, quality=80); print(out)
print(len(tiles), "tiles")
