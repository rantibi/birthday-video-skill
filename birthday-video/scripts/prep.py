"""prep.py <picks.tsv> [outdir=prep] [--redate] [--redo KEY ...]

picks.tsv: tag \t id \t path    (tag groups the source, e.g. old / phone / party; key = tag_id)
For every chosen picture:
  * reads the capture date: dates_manual.tsv override, then EXIF, then a date in the file name
  * scans are often sideways: undated files (or names matching scan_patterns in project.json) are tried
    at 0/90/180/270 degrees and the rotation where a face is found best is kept
  * composes a 2112x1188 canvas (10% larger than the film, room for a slow push-in):
    landscape -> cover crop that keeps the subject's face in frame; portrait / square -> whole photo on a
    soft blurred backdrop
Writes outdir/<key>.jpg and appends outdir/meta.tsv: key \t date \t rotation \t mode \t face_score \t path
Already prepared keys are skipped, so it is safe to run again after adding picks.
  --redate       after editing dates_manual.tsv: rewrites the dates in meta.tsv, keeps the images
  --redo K1 K2   prepares those keys again (e.g. after pointing picks.tsv at a straightened copy in fixed/)
dates_manual.tsv (optional): key-or-filename \t YYYY or YYYY-MM or YYYY-MM-DD  (for scans of old prints)
Works without subject_ref.npy (then it centres on the largest face).
"""
import sys, os, io, re, json, zipfile, numpy as np, cv2
from datetime import datetime
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
import pillow_heif

pillow_heif.register_heif_opener()
from insightface.app import FaceAnalysis

W, H = 2112, 1188
CFG = json.load(open("project.json")) if os.path.exists("project.json") else {}
SCAN_PAT = re.compile("|".join(CFG.get("scan_patterns", ["scan", "PHOTO"])), re.I)
app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "recognition"])
app.prepare(ctx_id=-1, det_size=(640, 640))
REF = os.environ.get("BV_REF", "subject_ref.npy")
R = np.load(REF) if os.path.exists(REF) else None
MANUAL = {}
if os.path.exists("dates_manual.tsv"):
    for l in open("dates_manual.tsv"):
        if l.strip() and not l.startswith("#"):
            k, d = l.rstrip("\n").split("\t")[:2]
            MANUAL[k.strip()] = d.strip()


def open_any(p):
    if "::" in p:
        z, n = p.split("::", 1)
        return Image.open(io.BytesIO(zipfile.ZipFile(z).read(n)))
    return Image.open(p)


def subject_face(im):
    """(score, bbox, det_score) of the face most like the subject (or the largest face without a reference)"""
    bgr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
    best = None
    for f in app.get(bgr):
        if R is not None:
            s = float(max(R @ (f.normed_embedding / np.linalg.norm(f.normed_embedding))))
        else:
            s = (f.bbox[2] - f.bbox[0]) / im.width
        if best is None or s > best[0]:
            best = (s, f.bbox, float(f.det_score))
    return best


def date_of(key, p, im):
    base = os.path.basename(p.split("::")[-1])
    for k in (key, base):
        if k in MANUAL:
            return MANUAL[k]
    try:
        ex = im.getexif()
        d = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        if d:
            return datetime.strptime(d[:19], "%Y:%m:%d %H:%M:%S").strftime("%Y-%m-%d")
    except Exception:
        pass
    m = re.search(r"((?:19|20)\d\d)[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])", base)
    return f"{m[1]}-{m[2]}-{m[3]}" if m else ""


args = sys.argv[1:]
redate = "--redate" in args
redo = set(args[args.index("--redo") + 1:]) if "--redo" in args else set()
pos = [x for x in args[:args.index("--redo")] if "--redo" in args] if "--redo" in args else args
pos = [x for x in pos if x != "--redate"]
if not pos:
    sys.exit(__doc__)
rows = [l.rstrip("\n").split("\t") for l in open(pos[0]) if l.strip() and not l.startswith("#")]
out = pos[1] if len(pos) > 1 else "prep"
os.makedirs(out, exist_ok=True)
mp = os.path.join(out, "meta.tsv")
if (redo or redate) and os.path.exists(mp):
    kept = []
    for l in open(mp):
        f = l.rstrip("\n").split("\t")
        if f[0] in redo:
            if os.path.exists(os.path.join(out, f[0] + ".jpg")):
                os.remove(os.path.join(out, f[0] + ".jpg"))
            continue
        base = os.path.basename(f[5].split("::")[-1])
        if redate and (f[0] in MANUAL or base in MANUAL):
            f[1] = MANUAL.get(f[0], MANUAL.get(base))
        kept.append("\t".join(f) + "\n")
    open(mp, "w").writelines(kept)
    print(f"redo {len(redo)} keys" + (", dates refreshed from dates_manual.tsv" if redate else ""))
meta = open(mp, "a")
for tag, idn, p in rows:
    key = f"{tag}_{idn}"
    if os.path.exists(os.path.join(out, key + ".jpg")):
        continue
    if "::" in p:   # a zip member: copy just this photo out so later steps can open it directly
        z, n = p.split("::", 1)
        os.makedirs("from_zips", exist_ok=True)
        dst = os.path.join("from_zips", os.path.basename(n))
        if not os.path.exists(dst):
            open(dst, "wb").write(zipfile.ZipFile(z).read(n))
        d0 = date_of(key, p, open_any(p))
        if d0 and key not in MANUAL:
            MANUAL[key] = d0
        p = dst
    raw = open_any(p)
    d = date_of(key, p, raw)
    im = ImageOps.exif_transpose(raw).convert("RGB")
    im.thumbnail((2600, 2600))
    small = im.copy(); small.thumbnail((1200, 1200))
    scan = not d or bool(SCAN_PAT.search(os.path.basename(p)))
    rot, face = 0, subject_face(small)
    if scan:
        cand = [(0, face)] + [(r, subject_face(small.rotate(r, expand=True))) for r in (90, 180, 270)]
        cand = [c for c in cand if c[1]]
        # a clear match decides by similarity; when every match is weak (a small child, a faded print) or there
        # is no reference, the most face-like detection decides. Upright stays unless another turn is clearly better.
        strong = R is not None and any(c[1][0] >= 0.3 for c in cand)
        idx = 0 if strong else 2
        if cand:
            r, f = max(cand, key=lambda c: c[1][idx])
            if face is None or f[idx] > face[idx] + 0.05:
                rot, face = r, f
        if rot:
            im = im.rotate(rot, expand=True)
    sc = im.width / (small.width if rot in (0, 180) else small.height)
    if im.width / im.height >= 1.25:   # landscape: cover crop, keep the face inside
        s = max(W / im.width, H / im.height)
        big = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        cx, cy = big.width / 2, big.height / 2
        if face:
            x1, y1, x2, y2 = [v * sc * s for v in face[1]]
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2 + (y2 - y1) * 0.8
        left = int(min(max(cx - W / 2, 0), big.width - W))
        top = int(min(max(cy - H / 2, 0), big.height - H))
        canvas = big.crop((left, top, left + W, top + H)); mode = "cover"
    else:                              # portrait / square: blurred backdrop + the whole photo
        bg = ImageOps.fit(im, (W, H)).filter(ImageFilter.GaussianBlur(40))
        bg = ImageEnhance.Brightness(bg).enhance(0.55)
        fg = im.copy(); fg.thumbnail((W, int(H * 0.94)), Image.LANCZOS)
        if fg.height < H * 0.94:
            fg = im.resize((int(im.width * H * 0.94 / im.height), int(H * 0.94)), Image.LANCZOS)
        canvas = bg; canvas.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2)); mode = "contain"
    canvas.save(os.path.join(out, key + ".jpg"), quality=92)
    meta.write(f"{key}\t{d}\t{rot}\t{mode}\t{face[0] if face else -1:.2f}\t{p}\n"); meta.flush()
    print(key, d or "NO DATE", rot, mode)
