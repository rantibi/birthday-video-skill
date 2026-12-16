"""cluster.py [--min-size 4] [--max 20] [--thr 0.42] [--all]

Groups every face in the current picks (keys from picks.tsv that are in prep/meta.tsv; --all = every prepared
photo) into people, then draws people/who_is_who.jpg: one numbered face per person, largest groups first,
with how many photos each appears in. Send it to the family: "who is each number, and how is he or she related
to <name>?" (several numbers can be the same person).
Writes people/clusters.tsv: number \t photos \t keys...
You write people/names.tsv from the answer: number \t name \t relation   (relation to the main person).
Running it again renumbers the groups: names.tsv is then carried over to the new numbers by shared photos
(the old files are kept as *_prev.tsv) and the new groups without a name are listed.
"""
import os, argparse, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from insightface.app import FaceAnalysis

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "fonts", "VarelaRound-Regular.ttf")
ap = argparse.ArgumentParser()
ap.add_argument("--min-size", type=int, default=4, help="smallest group shown on the sheet")
ap.add_argument("--max", type=int, default=20, help="most groups shown")
ap.add_argument("--thr", type=float, default=0.42, help="similarity needed to join a group")
ap.add_argument("--all", action="store_true", help="cluster every prepared photo, not only the current picks")
a = ap.parse_args()

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "recognition"])
app.prepare(ctx_id=-1, det_size=(640, 640))
keys = [l.split("\t")[0] for l in open("prep/meta.tsv") if l.strip()]
if not a.all and os.path.exists("picks.tsv"):
    picked = {"_".join(l.split("\t")[:2]) for l in open("picks.tsv") if l.strip() and not l.startswith("#")}
    keys = [k for k in keys if k in picked]
cl = []  # [sum_embedding, [(key, bbox, width)]]
for k in keys:
    im = Image.open(f"prep/{k}.jpg").convert("RGB")
    for f in app.get(cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)):
        w = f.bbox[2] - f.bbox[0]
        if w < 45 or f.det_score < 0.6:
            continue
        e = f.normed_embedding / np.linalg.norm(f.normed_embedding)
        best, bi = 0, -1
        for i, c in enumerate(cl):
            s = float(e @ (c[0] / np.linalg.norm(c[0])))
            if s > best:
                best, bi = s, i
        if best > a.thr:
            cl[bi][0] += e; cl[bi][1].append((k, f.bbox, w))
        else:
            cl.append([e.copy(), [(k, f.bbox, w)]])
cl.sort(key=lambda c: -len(c[1]))
top = [c for c in cl if len({t[0] for t in c[1]}) >= a.min_size][:a.max]
os.makedirs("people", exist_ok=True)
font = ImageFont.truetype(FONT, 30)
sheet = Image.new("RGB", (5 * 260, max(1, (len(top) + 4) // 5) * 300), "black"); d = ImageDraw.Draw(sheet)
if os.path.exists("people/clusters.tsv"):
    os.replace("people/clusters.tsv", "people/clusters_prev.tsv")
with open("people/clusters.tsv", "w") as out:
    for i, c in enumerate(top):
        k, b, w = max(c[1], key=lambda t: t[2])
        im = Image.open(f"prep/{k}.jpg"); x1, y1, x2, y2 = b; m = (x2 - x1) * .35
        sheet.paste(im.crop((x1 - m, y1 - m, x2 + m, y2 + m)).resize((250, 250)), ((i % 5) * 260, (i // 5) * 300 + 40))
        n = len({t[0] for t in c[1]})
        d.text(((i % 5) * 260 + 5, (i // 5) * 300 + 2), f"{i + 1}  ({n})", font=font, fill="yellow")
        out.write(f"{i + 1}\t{n}\t" + " ".join(sorted({t[0] for t in c[1]})) + "\n")
sheet.save("people/who_is_who.jpg", quality=85)
cent = np.array([c[0] / np.linalg.norm(c[0]) for c in top]) if top else np.zeros((0, 512))
if os.path.exists("people/names.tsv") and os.path.exists("people/clusters_prev.tsv"):
    # carry names to the new numbers by face: a new group takes the name of the old named group whose
    # average face is closest (photo overlap would not work: the main person is in almost every photo)
    named = [l.rstrip("\n").split("\t") for l in open("people/names.tsv") if l.strip()]
    os.replace("people/names.tsv", "people/names_prev.tsv")
    if os.path.exists("people/faces.npy"):
        old = np.load("people/faces.npy")
        new, unnamed = [], []
        for i in range(len(top)):
            best, row = 0.5, None
            for r in named:
                j = int(r[0]) - 1
                if j < len(old) and float(cent[i] @ old[j]) > best:
                    best, row = float(cent[i] @ old[j]), r
            (new.append([str(i + 1)] + row[1:]) if row else unnamed.append(i + 1))
        with open("people/names.tsv", "w") as f:
            f.writelines("\t".join(r) + "\n" for r in new)
        print(f"names carried to the new numbers: {len(new)}; groups without a name: {unnamed or 'none'}")
    else:
        print("the numbers changed and names.tsv cannot be carried over (no people/faces.npy from the last run): "
              "it is now people/names_prev.tsv; map the names again from the new who_is_who.jpg")
np.save("people/faces.npy", cent)   # average face per number, to carry names over the next rerun (keep private)
