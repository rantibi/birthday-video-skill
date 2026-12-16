"""Find the main person (the "subject") across a photo library. Everything runs locally.

ref  : faces.py ref <img> [<img> ...]
       Builds subject_ref.npy from the largest face in each reference image (use 4 to 10 clear photos
       from different ages). Prints how similar each reference is to the average.
scan : faces.py scan <out.tsv> <folder-zip-or-file> [...] [--name-filter REGEX] [--min 0.45]
       For every image (and one frame every 2 s of every video) writes the best similarity to the subject:
       score \t seconds_into_video \t faces_found \t face_width_fraction \t path   (zip members: zip::member)
       Zip archives (e.g. phone "Camera Uploads" exports) are read in place, nothing is extracted.
       Rows under --min are not written for zip members (there are usually tens of thousands).
       A photo with no upright face (or a weak one, for names matching scan_patterns in project.json) is tried
       turned 90 degrees both ways: album scans often lie sideways.
       Speed: about 1 to 2 photos a second on a laptop CPU; run big archives in the background.

subject_ref.npy is biometric data of a real person: keep it on your machine, never commit or upload it.
"""
import sys, os, io, re, json, zipfile, argparse, numpy as np, cv2
from PIL import Image, ImageOps
import pillow_heif

pillow_heif.register_heif_opener()
from insightface.app import FaceAnalysis

IMG = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}
VID = {".mp4", ".mov", ".avi", ".3gp", ".m4v"}
REF = os.environ.get("BV_REF", "subject_ref.npy")
CFG = json.load(open("project.json")) if os.path.exists("project.json") else {}
SCAN_PAT = re.compile("|".join(CFG.get("scan_patterns", ["scan", "PHOTO"])), re.I)

app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"], allowed_modules=["detection", "recognition"])
app.prepare(ctx_id=-1, det_size=(640, 640))


def norm(v):
    return v / np.linalg.norm(v)


def to_bgr(im, maxside=1600):
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((maxside, maxside))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def best_match(bgr, R):
    """(similarity, face width fraction, number of faces) of the face most like the subject"""
    best, fw, n = -1.0, 0.0, 0
    for f in app.get(bgr):
        if f.det_score < 0.6:
            continue
        n += 1
        s = float(max(R @ norm(f.normed_embedding)))
        if s > best:
            best, fw = s, (f.bbox[2] - f.bbox[0]) / bgr.shape[1]
    return best, fw, n


def video_frames(p, every=2.0):
    cap = cv2.VideoCapture(p)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for k in range(0, max(n, 1), max(1, int(fps * every))):
        cap.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, fr = cap.read()
        if ok:
            h, w = fr.shape[:2]
            s = min(1.0, 1280 / max(h, w))
            yield k / fps, cv2.resize(fr, None, fx=s, fy=s)


def cmd_ref(paths):
    embs = []
    for p in paths:
        fs = app.get(to_bgr(Image.open(p)))
        if not fs:
            print("no face:", p)
            continue
        f = max(fs, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        embs.append(norm(f.normed_embedding))
    if not embs:
        sys.exit("no faces found in the reference images")
    E = np.array(embs)
    c = norm(E.mean(0))
    print("references:", len(E), "similarity to the average:", np.round(E @ c, 2))
    print("a reference far below the others (< 0.5) is probably the wrong face: remove it and run again")
    np.save(REF, np.vstack([c[None], E]))
    print("wrote", REF)


def cmd_scan(a):
    R = np.load(REF)
    flt = re.compile(a.name_filter) if a.name_filter else None
    out = open(a.out, "a")

    def write(score, t, nf, fw, path):
        out.write(f"{score:.3f}\t{t:.0f}\t{nf}\t{fw:.3f}\t{path}\n")
        out.flush()

    for root in a.sources:
        if root.lower().endswith(".zip"):
            zf = zipfile.ZipFile(root)
            for n in zf.namelist():
                base = n.split("/")[-1]
                if os.path.splitext(base)[1].lower() not in IMG or (flt and not flt.search(base)):
                    continue
                try:
                    s, fw, nf = best_match(to_bgr(Image.open(io.BytesIO(zf.read(n))), 1024), R)
                except Exception:
                    continue
                if s >= a.min:
                    write(s, 0, nf, fw, f"{root}::{n}")
            continue
        if os.path.isfile(root):
            walk = [(os.path.dirname(root), None, [os.path.basename(root)])]
        elif os.path.isdir(root):
            walk = os.walk(root, followlinks=True)
        else:
            print("not a folder, zip or file, skipped:", root); continue
        for dp, _, fns in walk:
            for fn in sorted(fns):
                p, ext = os.path.join(dp, fn), os.path.splitext(fn)[1].lower()
                if flt and not flt.search(fn):
                    continue
                try:
                    if ext in IMG:
                        bgr = to_bgr(Image.open(p))
                        s, fw, nf = best_match(bgr, R)
                        if nf == 0 or (s < 0.3 and SCAN_PAT.search(fn)):   # sideways album scans: try a quarter turn each way
                            for rot in (cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_90_COUNTERCLOCKWISE):
                                r = best_match(cv2.rotate(bgr, rot), R)
                                if r[0] > s:
                                    s, fw, nf = r
                        write(s, 0, nf, fw, p)
                    elif ext in VID:
                        best = (-1.0, 0.0, 0, 0)
                        for t, fr in video_frames(p):
                            s, fw, nf = best_match(fr, R)
                            if s > best[0]:
                                best = (s, t, nf, fw)
                        write(best[0], best[1], best[2], best[3], p)
                except Exception as e:
                    out.write(f"-9\t0\t0\t0\t{p}\t{e}\n")
    print("done:", a.out)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "ref":
        cmd_ref(sys.argv[2:])
    elif len(sys.argv) > 3 and sys.argv[1] == "scan":
        ap = argparse.ArgumentParser()
        ap.add_argument("out"); ap.add_argument("sources", nargs="+")
        ap.add_argument("--name-filter", default=None, help="regex on the file name, e.g. '^20(2[1-6])-' for recent phone photos")
        ap.add_argument("--min", type=float, default=0.45, help="minimum similarity kept for zip members")
        cmd_scan(ap.parse_args(sys.argv[2:]))
    else:
        print(__doc__)
