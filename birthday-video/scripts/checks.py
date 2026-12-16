"""checks.py  (run in work/ after prep.py)

Quality checks before building a timeline:
  checks.tsv : key \t date \t face_score \t face_width_fraction \t face_edge_margin \t aspect
               small faces (< 0.06 of the width) and faces touching the edge are weak picks
  dups.tsv   : pairs of near-identical pictures (bursts, the same print scanned twice)
  undated.tsv: pictures with no date: ask the family for at least the decade, put it in dates_manual.tsv
  look.tsv   : pictures to open and judge by eye: a weak face match (often a scan still lying sideways, or the
               wrong person) or a tiny face (a group photo where the person is a dot)
  --dup 0.9  : similarity for dups.tsv (0.9 finds real duplicates; 0.75 also lists merely similar photos)
"""
import sys
import os, numpy as np, cv2
from PIL import Image, ImageOps
import pillow_heif

pillow_heif.register_heif_opener()
from insightface.app import FaceAnalysis

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "recognition"])
app.prepare(ctx_id=-1, det_size=(640, 640))
REF = os.environ.get("BV_REF", "subject_ref.npy")
R = np.load(REF) if os.path.exists(REF) else None
meta = {}
for l in open("prep/meta.tsv"):
    if l.strip():
        k, d, rot, mode, sc, p = l.rstrip("\n").split("\t")
        meta[k] = (d, p, int(rot))
DUP = float(sys.argv[sys.argv.index("--dup") + 1]) if "--dup" in sys.argv else 0.9
out = open("checks.tsv", "w"); embs = {}; look = []
for k, (d, p, rot) in meta.items():
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    if rot:
        im = im.rotate(rot, expand=True)
    im.thumbnail((1200, 1200))
    best = None
    for f in app.get(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)):
        s = float(max(R @ (f.normed_embedding / np.linalg.norm(f.normed_embedding)))) if R is not None else float(f.det_score)
        if best is None or s > best[0]:
            best = (s, f.bbox)
    if best:
        x1, y1, x2, y2 = best[1]; fw = (x2 - x1) / im.width
        edge = min(x1, y1, im.width - x2, im.height - y2) / max(1, x2 - x1)
    else:
        fw, edge = 0, 0
    g = np.asarray(im.convert("L").resize((24, 24)), np.float32).ravel(); g = (g - g.mean()) / (g.std() + 1e-6)
    embs[k] = g / np.linalg.norm(g)
    if not best:
        look.append((k, "no face found: sideways scan, or a photo without the person?"))
    elif R is not None and best[0] < 0.3:
        look.append((k, f"weak face match {best[0]:.2f}: sideways scan or another person?"))
    elif fw < 0.03:
        look.append((k, f"tiny face ({fw:.1%} of the width)"))
    out.write(f"{k}\t{d}\t{best[0] if best else 0:.2f}\t{fw:.3f}\t{edge:.2f}\t{im.width / im.height:.2f}\n")
out.close()
ks = list(embs); M = np.array([embs[k] for k in ks]); S = M @ M.T
n = 0
with open("dups.tsv", "w") as o:
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            if S[i, j] > DUP:
                o.write(f"{ks[i]}\t{ks[j]}\t{S[i, j]:.2f}\n"); n += 1
und = [k for k, v in meta.items() if not v[0]]
open("undated.tsv", "w").write("".join(f"{k}\t{meta[k][1]}\n" for k in und))
open("look.tsv", "w").write("".join(f"{k}\t{why}\n" for k, why in look))
print(f"{len(meta)} checked, {n} near-duplicate pairs, {len(und)} undated, {len(look)} to look at (look.tsv)")
