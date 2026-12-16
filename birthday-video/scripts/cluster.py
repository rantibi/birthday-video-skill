"""cluster.py [--min-size 4] [--max 20] [--thr 0.42]

Groups every face found in the prepared photos (prep/*.jpg) into people, then draws people/who_is_who.jpg:
one numbered face per person, largest groups first, with how many photos each appears in.
Send that image to the family and ask "who is who?" (and which numbers are the same person).
Writes people/clusters.tsv: number \t photos \t keys...  Fill in people/names.tsv yourself: number \t name.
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
a = ap.parse_args()

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "recognition"])
app.prepare(ctx_id=-1, det_size=(640, 640))
keys = [l.split("\t")[0] for l in open("prep/meta.tsv") if l.strip()]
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
with open("people/clusters.tsv", "w") as out:
    for i, c in enumerate(top):
        k, b, w = max(c[1], key=lambda t: t[2])
        im = Image.open(f"prep/{k}.jpg"); x1, y1, x2, y2 = b; m = (x2 - x1) * .35
        sheet.paste(im.crop((x1 - m, y1 - m, x2 + m, y2 + m)).resize((250, 250)), ((i % 5) * 260, (i // 5) * 300 + 40))
        n = len({t[0] for t in c[1]})
        d.text(((i % 5) * 260 + 5, (i // 5) * 300 + 2), f"{i + 1}  ({n})", font=font, fill="yellow")
        out.write(f"{i + 1}\t{n}\t" + " ".join(sorted({t[0] for t in c[1]})) + "\n")
sheet.save("people/who_is_who.jpg", quality=85)
print(f"{len(cl)} groups, {len(top)} on people/who_is_who.jpg")
