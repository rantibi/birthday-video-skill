"""render.py <timeline.txt> <out.mp4>

Beat-locked slideshow renderer: numpy/OpenCV frames piped into ffmpeg (1920x1080, 30 fps).
Run it from the project's work/ folder. Settings come from project.json (see references/timeline-format.md).

Timeline lines (one item per line, durations in beats of the song):
  #title <text>|<sub>                       title for the next item (first item: hero opening title)
  <nb> img <key> [card|side|full|scrap|hero] [crop=x0,y0,x1,y1] [say=words_with_underscores] [at=x,y] [d=heart+plane]
  <nb> grid <key1>,<key2>,...               2 to 6 small polaroids popping in on the beat
  <nb> chap <word_with_underscores>         chapter card: a paper sheet pushes in, the word is written on
  <nb> vid <path> <in_sec> [crop=x,y,w,h] [dx=px_per_s]
  0 talk <path> <in_sec> <dur> [crop=x,y,w,h] [dx=..] [sub=<srt>] [label=<text>] [audio=<wav>]
                                            pauses the song, plays the clip with its own sound + subtitles
  // comment
Keys refer to prep/meta.tsv rows written by prep.py.
"""
import sys, os, json, random, re, subprocess, numpy as np, cv2, shlex
from PIL import Image, ImageOps, ImageEnhance, ImageDraw, ImageFont, ImageFilter
import pillow_heif
pillow_heif.register_heif_opener()

FPS, W, H = 30, 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.environ.get("BV_CONFIG", "project.json")))
beats = np.array(json.load(open(CFG.get("beats", "beats.json")))["beats"])
BEAT_DT = float(np.median(np.diff(beats)))           # used past the last detected beat
START_BEAT = int(CFG.get("start_beat", 0))           # the film starts on this beat of the song
AUDIO_START = float(beats[START_BEAT]) - 0.04
CUT_LEAD = 0.10          # cut a little before the beat so the card lands on it
FLASH_BEATS = set(CFG.get("flash_beats", []))        # white flash when an item starts on one of these beats
SONG = CFG["song"]
HAND = CFG.get("font_hand", os.path.join(HERE, "..", "assets", "fonts", "AmaticSC-Bold.ttf"))
ROUND = CFG.get("font_subs", os.path.join(HERE, "..", "assets", "fonts", "VarelaRound-Regular.ttf"))
DIR = "rtl" if CFG.get("rtl", False) else None       # Hebrew / Arabic captions need Pillow with libraqm
OLD_PREFIXES = tuple(CFG.get("old_prefixes", ["old_"]))
KICK_EVERY, KICK_OFFSET = int(CFG.get("kick_every", 2)), int(CFG.get("kick_offset", 0))
SEED = int(CFG.get("seed", 7))
PASTELS = [tuple(c) for c in CFG.get("pastels", [(255, 228, 214), (253, 242, 200), (220, 243, 228), (221, 236, 250), (247, 222, 240), (255, 236, 205)])]
if DIR:
    from PIL import features
    if not features.check("raqm"):
        sys.exit("rtl=true needs Pillow built with libraqm (brew install libraqm, then reinstall pillow). See SETUP.md")
meta = {}
for l in open("prep/meta.tsv"):
    k, d, rot, mode, sc, p = l.rstrip("\n").split("\t")
    meta[k] = dict(date=d, rot=int(rot), mode=mode, path=p)
rng = random.Random(SEED)


def ease(p):
    p = min(max(p, 0.0), 1.0); return 1 - (1 - p) ** 3


def fit(txt, size, maxw, stroke=0):
    """the font size, reduced only if the text would be wider than maxw (long Latin captions)"""
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    while size > 40 and d.textlength(txt, font=ImageFont.truetype(HAND, size), direction=DIR) + 2 * stroke > maxw:
        size -= 6
    return size


def grade(im, old=False):
    im = ImageEnhance.Color(im).enhance(0.98 if old else 1.16)
    im = ImageEnhance.Brightness(im).enhance(1.07)
    return ImageEnhance.Contrast(im).enhance(1.05)


def is_old(k):
    return k.startswith(OLD_PREFIXES) or not meta[k]["date"]


def load_photo(k):
    m = meta[k]
    im = ImageOps.exif_transpose(Image.open(m["path"])).convert("RGB")
    if m["rot"]:
        im = im.rotate(m["rot"], expand=True)
    im.thumbnail((1700, 1700), Image.LANCZOS)
    return grade(im, is_old(k))


def make_card(im, maxw, maxh, cap=None):
    s = min(maxw / im.width, maxh / im.height)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    b = int(min(im.size) * 0.035) + 12
    bb = int(b * 3.4) if cap else b                      # polaroid-style bottom strip for the handwriting
    cw, ch = im.width + 2 * b, im.height + b + bb
    M = 70
    out = Image.new("RGBA", (cw + 2 * M, ch + 2 * M), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0); ImageDraw.Draw(sh).rectangle([M + 10, M + 18, M + cw + 10, M + ch + 18], fill=95)
    out.paste(Image.new("RGBA", out.size, (40, 30, 20, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(20)))
    card = Image.new("RGBA", (cw, ch), (255, 253, 248, 255)); card.paste(im, (b, b))
    if cap:
        d = ImageDraw.Draw(card); f = ImageFont.truetype(HAND, int(bb * 0.78))
        d.text((cw / 2, b + im.height + bb / 2), cap, font=f, fill=(52, 60, 92, 255), anchor="mm", direction=DIR)
    out.alpha_composite(card, (M, M))
    return np.asarray(out).astype(np.float32) / 255.0


def card_layout(im, maxw, maxh):
    s = min(maxw / im.width, maxh / im.height)
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s)); b = int(min(w, h) * 0.035) + 12
    return w, h, 70 + b


def fast_card(tpl, lay, frame):
    w, h, o = lay
    a = tpl.copy(); a[o:o + h, o:o + w, :3] = np.asarray(frame.resize((w, h), Image.BILINEAR)).astype(np.float32) / 255.0
    return a


def place(dst, src, cx, cy, ang, sc, alpha=1.0):
    h, w = src.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, sc)
    M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    wp = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = wp[:, :, 3:4] * alpha
    dst *= (1 - a); dst += wp[:, :, :3] * a


def pastel_bg(i):
    c = np.array(PASTELS[i % len(PASTELS)], np.float32) / 255.0
    g = np.linspace(1.04, 0.94, H, dtype=np.float32)[:, None, None]
    return np.clip(np.ones((H, W, 3), np.float32) * c * g, 0, 1)


def rgba(im):
    return np.asarray(im).astype(np.float32) / 255.0


def title_layer(text, sub):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(HAND, fit(text, 230, W * 0.8)); f2 = ImageFont.truetype(HAND, fit(sub, 120, W * 0.8))
    cy = H - 215
    bw = max(d.textlength(text, font=f1, direction=DIR), d.textlength(sub, font=f2, direction=DIR) if sub else 0) + 150
    pill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([W / 2 - bw / 2, cy - 165, W / 2 + bw / 2, cy + (150 if sub else 95)], radius=50, fill=(255, 252, 246, 230))
    im.alpha_composite(pill.filter(ImageFilter.GaussianBlur(1.5)))
    d.text((W / 2, cy - 50), text, font=f1, fill=(232, 80, 80, 255), anchor="mm", direction=DIR)
    if sub:
        d.text((W / 2, cy + 85), sub, font=f2, fill=(33, 83, 91, 255), anchor="mm", direction=DIR)
    return rgba(im)


def hero_title(text, sub):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = W * 0.76; sz = 400 if len(text) <= 4 else 310
    while sz > 150 and d.textlength(text, font=ImageFont.truetype(HAND, sz), direction=DIR) > W * 0.40: sz -= 10
    d.text((x, H / 2 - (110 if len(text) <= 4 else 90)), text, font=ImageFont.truetype(HAND, sz), fill=(232, 80, 80, 255), anchor="mm", direction=DIR, stroke_width=4, stroke_fill=(255, 252, 246, 255))
    if sub:
        d.text((x, H / 2 + 110), sub, font=ImageFont.truetype(HAND, fit(sub, 175, W * 0.44, 3)), fill=(33, 83, 91, 255), anchor="mm", direction=DIR, stroke_width=3, stroke_fill=(255, 252, 246, 255))
    return rgba(im)


def hero_sub(sub):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W * 0.76, H / 2 + 110), sub, font=ImageFont.truetype(HAND, fit(sub, 175, W * 0.44, 3)), fill=(33, 83, 91, 255), anchor="mm", direction=DIR, stroke_width=3, stroke_fill=(255, 252, 246, 255))
    return rgba(im)


def label_layer(text):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(HAND, 120)
    d.text((W / 2, 92), text, font=f, fill=(232, 80, 80, 255), anchor="mm", direction=DIR, stroke_width=5, stroke_fill=(255, 252, 246, 255))
    return rgba(im)


def sub_layer(text):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(ROUND, 58)
    d.text((W / 2, H - 70), text, font=f, fill=(255, 255, 255, 255), anchor="mm", direction=DIR, stroke_width=6, stroke_fill=(30, 30, 40, 255))
    return rgba(im)


def read_srt(p):
    subs = []
    for blk in open(p).read().strip().split("\n\n"):
        ls = blk.strip().split("\n")
        if len(ls) < 3: continue
        a, b = ls[1].split(" --> ")
        ts = lambda s: sum(float(x) * m for x, m in zip(s.replace(",", ".").split(":"), (3600, 60, 1)))
        subs.append((ts(a), ts(b), sub_layer(" ".join(ls[2:]))))
    return subs


def video_frames(path, ins, n, crop=None, dx=0.0, outw=1280):
    vf = []
    if crop:
        x, y, w, h = crop; vf.append(f"crop={w}:{h}:'{x}+{dx}*t':{y}")
    vf += [f"scale={outw}:-2", "eq=saturation=1.15:brightness=0.04:contrast=1.04", "colorbalance=rm=0.03:bm=-0.06:rh=0.02:bh=-0.04"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ins), "-i", path, "-vf", ",".join(vf), "-frames:v", str(n), "-r", str(FPS),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fh = int(round(outw * (crop[3] / crop[2] if crop else 9 / 16) / 2) * 2)
    fr = np.frombuffer(raw, np.uint8); k = len(fr) // (outw * fh * 3)
    fr = fr[: k * outw * fh * 3].reshape(k, fh, outw, 3)
    return [Image.fromarray(f) for f in fr] or [Image.new("RGB", (outw, fh), "white")]


# ---------- parse + timing ----------
items, pend = [], None
for line in open(sys.argv[1]):
    line = line.strip()
    if not line or line.startswith("//"): continue
    if line.startswith("#title"):
        pend = line[7:].split("|"); continue
    p = shlex.split(line) if '"' in line else line.split()   # "quoted paths" may contain spaces
    items.append(dict(nb=float(p[0]), kind=p[1], args=p[2:], title=pend)); pend = None

bi, song_f = float(START_BEAT), 0   # song_f: frames of song consumed so far
audio = []                          # ('song', f0, f1) / ('talk', path, ins, nframes)
seg_start = 0
for it in items:
    it["b0"] = bi
    if it["kind"] == "talk":
        it["n"] = round(float(it["args"][2]) * FPS)
        o_ = dict(a.split("=", 1) for a in it["args"][1:] if "=" in a)
        src = (o_["audio"], 0.0) if "audio" in o_ else (it["args"][0], float(it["args"][1]))
        audio.append(("song", seg_start, song_f)); audio.append(("talk", src[0], src[1], it["n"]))
        seg_start = song_f; continue
    bi += it["nb"]
    last = it is items[-1]
    t_end = beats[int(bi)] if int(bi) < len(beats) else beats[-1] + (bi - len(beats) + 1) * BEAT_DT
    f_end = round((t_end - (0 if last else CUT_LEAD) - AUDIO_START) * FPS)
    it["n"] = max(1, f_end - song_f); song_f = f_end
audio.append(("song", seg_start, song_f))
if bi > len(beats) - 1:
    print(f"warning: the timeline ends on beat {bi:.0f} but the song has {len(beats)} beats: the last items play "
          "after the music ends. Shorten or remove items.", flush=True)
total_f = song_f + sum(a[3] for a in audio if a[0] == "talk")
total = total_f / FPS
print(f"{len(items)} items, {total:.1f}s, song {song_f / FPS:.1f}s", flush=True)

# ---------- audio graph ----------
fc, labels, ins = [], [], ["-ss", f"{AUDIO_START:.4f}", "-i", SONG]
talk_inputs = {}
for i, a in enumerate(audio):
    if a[0] == "song":
        s0, s1 = a[1] / FPS, a[2] / FPS
        if s1 - s0 < 0.05: continue
        f = f"[0:a]atrim={s0:.4f}:{s1:.4f},asetpts=PTS-STARTPTS"
        if i > 0: f += ",afade=t=in:d=1.0"
        if i < len(audio) - 1: f += f",afade=t=out:st={s1 - s0 - 1.0:.3f}:d=1.0"
        fc.append(f + f"[a{i}]")
    else:
        _, path, tin, n = a
        if path not in talk_inputs:
            talk_inputs[path] = len(talk_inputs) + 1; ins += ["-i", path]
        j = talk_inputs[path]; d = n / FPS
        fc.append(f"[{j}:a]atrim={tin:.3f}:{tin + d:.3f},asetpts=PTS-STARTPTS,aresample=44100,highpass=f=90,"
                  f"dynaudnorm=f=200:g=11,volume=1.6,afade=t=in:d=0.6,afade=t=out:st={d - 0.9:.3f}:d=0.9[a{i}]")
    labels.append(f"[a{i}]")
fc.append("".join(labels) + f"concat=n={len(labels)}:v=0:a=1,aformat=sample_rates=44100:channel_layouts=stereo,"
          f"afade=t=out:st={total - 3:.2f}:d=3[aout]")
vin = len(talk_inputs) + 1
fc.append(f"[{vin}:v]fade=t=out:st={total - 2.5:.2f}:d=2.5[vout]")
enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", *ins, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", sys.argv[2]], stdin=subprocess.PIPE)

kick = beats[(np.arange(len(beats)) % KICK_EVERY) == KICK_OFFSET]     # the beats that make the picture pulse


def pulse(song_t):
    j = np.searchsorted(kick, song_t) - 1
    if j < 0: return 0.0
    dt = song_t - kick[j]
    return float(np.exp(-dt / 0.11)) if dt >= 0 else 0.0



# ======================= styles =======================
# img flags: card (drop in, piles up) | side (slides in from the side) | full (whole screen, push-in) |
#            scrap (scrapbook page: tape + drawn doodles, d=heart+plane+star+sun+squiggle) | hero ; img opt crop=x0,y0,x1,y1 (fractions)
# <nb> grid k1,k2,..   small polaroids popping in on the beat
# img opt say=text_with_underscores [at=x,y fractions]: a handwritten line is written on
# <nb> chap text_with_underscores   a paper sheet pushes in from the side, the word is written on
import math
CORAL, NAVY, TEAL = (232 / 255, 80 / 255, 80 / 255), (52 / 255, 60 / 255, 92 / 255), (33 / 255, 120 / 255, 120 / 255)
BIDX = np.arange(len(beats), dtype=float)


def back(p, s=1.9):
    p = min(max(p, 0.0), 1.0); p -= 1; return p * p * ((s + 1) * p + s) + 1


def load_photo(k, crop=None):
    m = meta[k]
    im = ImageOps.exif_transpose(Image.open(m["path"])).convert("RGB")
    if m["rot"]: im = im.rotate(m["rot"], expand=True)
    if crop:
        x0, y0, x1, y1 = crop; im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    im.thumbnail((1700, 1700), Image.LANCZOS)
    return grade(im, is_old(k))


_rng = np.random.default_rng(SEED)
_fine = cv2.GaussianBlur(_rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8)
_blot = cv2.GaussianBlur(_rng.normal(0, 1, (H // 8, W // 8)).astype(np.float32), (0, 0), 6)
_blot = cv2.resize(_blot / (np.abs(_blot).max() + 1e-6), (W, H))
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_vig = 1 - 0.10 * (((_xx - W / 2) / (W / 2)) ** 2 + ((_yy - H / 2) / (H / 2)) ** 2)


def paper_bg(i):
    tint = np.array(PASTELS[i % len(PASTELS)], np.float32) / 255.0
    base = 0.55 * np.array([0.98, 0.955, 0.91], np.float32) + 0.45 * tint
    return np.clip(base[None, None, :] * (1 + 0.018 * _fine[:, :, None] + 0.035 * _blot[:, :, None]) * _vig[:, :, None], 0, 1).astype(np.float32)


_leak = np.zeros((H, int(W * 1.6), 3), np.float32)
_ly, _lx = np.mgrid[0:H, 0:_leak.shape[1]].astype(np.float32)
for _cx, _cy, _r, _col in ((0.45, 0.25, 0.5, (1.0, 0.55, 0.25)), (0.62, 0.7, 0.4, (1.0, 0.35, 0.45))):
    _leak += np.exp(-((_lx - _cx * _leak.shape[1]) ** 2 + (_ly - _cy * H) ** 2) / (_r * H) ** 2)[:, :, None] * np.array(_col, np.float32)
_leak = np.clip(_leak, 0, 1); del _ly, _lx


def light_leak(fr, t, start=0.15, dur=1.6, peak=0.38):
    p = (t - start) / dur
    if p <= 0 or p >= 1: return fr
    a = peak * math.sin(math.pi * p); x0 = int((1 - p) * (_leak.shape[1] - W))
    return 1 - (1 - fr) * (1 - _leak[:, x0:x0 + W] * a)


def text_rgba(txt, size, color, stroke=0):
    f = ImageFont.truetype(HAND, size); d = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, r, b = d.textbbox((0, 0), txt, font=f, direction=DIR, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 160, b - t + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80 - l, 20 - t), txt, font=f, fill=tuple(int(c * 255) for c in color) + (255,), direction=DIR,
                            stroke_width=stroke, stroke_fill=(255, 252, 246, 255))
    return rgba(im)


def say_layer(txt, size=165):
    t = text_rgba(txt, fit(txt, size, W * 0.86, 7), CORAL, stroke=7)
    pad = 30; out = np.zeros((t.shape[0] + 2 * pad, t.shape[1] + 2 * pad, 4), np.float32)
    sh = cv2.GaussianBlur(t[:, :, 3], (0, 0), 9) * 0.55
    out[pad + 6:pad + 6 + t.shape[0], pad + 4:pad + 4 + t.shape[1], 3] = sh
    a = t[:, :, 3:4]; sub = out[pad:pad + t.shape[0], pad:pad + t.shape[1]]
    sub[:, :, :3] = t[:, :, :3] * a; sub[:, :, 3:4] = a + sub[:, :, 3:4] * (1 - a)
    rgb = np.where(sub[:, :, 3:4] > 0, sub[:, :, :3] / np.maximum(sub[:, :, 3:4], 1e-6), 0); sub[:, :, :3] = rgb
    return out


def write_on(layer, p, soft=40):
    if p >= 1: return layer
    w = layer.shape[1]; x = np.arange(w, dtype=np.float32); edge = (w + soft) * (1 - p)
    out = layer.copy(); out[:, :, 3:4] *= np.clip((x - edge + soft) / soft, 0, 1)[None, :, None]
    return out


def pts_heart(cx, cy, s):
    t = np.linspace(0, 2 * np.pi, 90)
    return np.stack([cx + s * np.sin(t) ** 3, cy - s * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) / 16], 1)


def pts_star(cx, cy, s):
    a = np.linspace(-np.pi / 2, 1.5 * np.pi, 11); r = np.where(np.arange(11) % 2 == 0, s, s * 0.45)
    p = np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)
    return np.concatenate([np.linspace(p[i], p[i + 1], 8) for i in range(10)])


def pts_curve(a, b, bend):
    t = np.linspace(0, 1, 80)[:, None]; a, b = np.array(a, float), np.array(b, float)
    m = (a + b) / 2 + np.array([-(b - a)[1], (b - a)[0]]) * bend
    return (1 - t) ** 2 * a + 2 * (1 - t) * t * m + t ** 2 * b


def pts_squiggle(x0, x1, y):
    x = np.linspace(x0, x1, 90); return np.stack([x, y + 10 * np.sin((x - x0) / 24)], 1)


def doodle_strokes(name, box, side):
    x0, y0, x1, y1 = box; s = 90
    ox = max(110, x0 - 170) if side > 0 else min(W - 110, x1 + 170)
    if name == "heart": return [(pts_heart(ox, y0 + 150, s * 0.9), False)]
    if name == "star": return [(pts_star(ox, y1 - 150, s * 0.8), False)]
    if name == "sun":
        cx, cy, r = ox, y0 + 150, 46; t = np.linspace(0, 2 * np.pi, 60)
        st = [(np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1), False)]
        for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
            st.append((np.array([[cx + 64 * np.cos(a), cy + 64 * np.sin(a)], [cx + 92 * np.cos(a), cy + 92 * np.sin(a)]]), False))
        return st
    if name == "plane":
        c = pts_curve((ox + side * 40, y1 - 40), (ox - side * 30, y0 + 120), 0.4 * side)
        p, d = c[-1], c[-1] - c[-5]; d /= np.linalg.norm(d) + 1e-6; n = np.array([-d[1], d[0]])
        return [(c, True), (np.array([p - 34 * d, p + 30 * d]), False), (np.array([p + 24 * n - 4 * d, p - 24 * n - 4 * d]), False),
                (np.array([p - 30 * d + 12 * n, p - 30 * d - 12 * n]), False)]
    if name == "squiggle": return [(pts_squiggle(x0 + 40, x1 - 40, y1 + 46), False)]
    return []


def draw_strokes(fr, strokes, p, t, color, th=7):
    step = int(t * 12); rr = np.random.default_rng(1000 + step)
    lens = [np.sum(np.linalg.norm(np.diff(s, axis=0), axis=1)) for s, _ in strokes]; budget = p * sum(lens)
    for (s, dashed), L in zip(strokes, lens):
        if budget <= 0: break
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))])
        k = np.searchsorted(cum, min(budget, L)); pts = s[:max(2, k + 1)].copy(); budget -= L
        ph = rr.uniform(0, 6.3, 2); u = np.linspace(0, 1, len(pts))
        pts[:, 0] += 2.2 * np.sin(9 * u + ph[0]); pts[:, 1] += 2.2 * np.sin(7 * u + ph[1])
        if dashed:
            for i in range(0, len(pts) - 1, 4): cv2.polylines(fr, [pts[i:i + 3].astype(np.int32)], False, color, th, cv2.LINE_AA)
        else:
            cv2.polylines(fr, [pts.astype(np.int32)], False, color, th, cv2.LINE_AA)


def scrap_card(im):
    land = im.width >= im.height
    s = min((1060 if land else 600) / im.width, (700 if land else 780) / im.height)
    ph = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS); b = 14
    card = Image.new("RGBA", (ph.width + 2 * b, ph.height + 2 * b), (255, 255, 255, 255)); card.paste(ph, (b, b))
    M = 60; out = Image.new("RGBA", (card.width + 2 * M, card.height + 2 * M), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0); ImageDraw.Draw(sh).rectangle([M + 8, M + 14, M + card.width + 8, M + card.height + 14], fill=80)
    out.paste(Image.new("RGBA", out.size, (40, 30, 20, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
    out.alpha_composite(card, (M, M))
    return rgba(out)


TAPE = Image.new("RGBA", (170, 54), (250, 232, 150, 185))
for _x in range(0, 170, 9): ImageDraw.Draw(TAPE).line([(_x, 0), (_x + 4, 54)], fill=(255, 245, 200, 60), width=2)
TAPE = rgba(TAPE)


def paste_layer(card, layer, cx, cy):
    h, w = layer.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    sub = card[y0:y0 + h, x0:x0 + w]; a = layer[:sub.shape[0], :sub.shape[1], 3:4]
    sub[:, :, :3] = sub[:, :, :3] * (1 - a) + layer[:sub.shape[0], :sub.shape[1], :3] * a
    sub[:, :, 3:4] = np.maximum(sub[:, :, 3:4], a)


GRID = {2: [(0.3, 0.5), (0.7, 0.5)], 3: [(0.2, 0.47), (0.5, 0.53), (0.8, 0.47)], 4: [(0.29, 0.29), (0.71, 0.3), (0.3, 0.72), (0.7, 0.71)],
        5: [(0.2, 0.3), (0.5, 0.27), (0.8, 0.3), (0.34, 0.72), (0.66, 0.72)],
        6: [(0.19, 0.29), (0.5, 0.29), (0.81, 0.29), (0.19, 0.72), (0.5, 0.72), (0.81, 0.72)]}
GSIZE = {2: (860, 800), 3: (700, 780), 4: (880, 470), 5: (620, 450), 6: (600, 440)}


def beatpos(st, b0):
    return float(np.interp(st, beats, BIDX)) - b0


last_fr = np.ones((H, W, 3), np.float32)


def push(fr, f, nfr, dirx):
    """first frames: the new picture pushes the previous one off screen"""
    if f >= nfr: return fr
    q = ease((f + 1) / nfr); off = int(W * (1 - q))
    if off <= 0: return fr
    out = np.empty_like(fr)
    if dirx > 0:   # new picture enters from the right
        out[:, :off] = last_fr[:, W - off:]; out[:, off:] = fr[:, :W - off]
    else:          # from the left
        out[:, W - off:] = last_fr[:, :off]; out[:, :W - off] = fr[:, off:]
    return out


pile, bgcount, song_cursor = [], 0, 0
for k, it in enumerate(items):
    n, kind, args = it["n"], it["kind"], it["args"]
    opts = dict(a.split("=", 1) for a in args[1:] if "=" in a)
    flags = [a for a in args[1:] if "=" not in a and not re.match(r"^[\d.]+$", a)]
    flash = int(round(it["b0"])) in FLASH_BEATS and kind not in ("talk", "chap") and k > 0
    hero = kind == "img" and "hero" in flags
    tl = (hero_title(*(it["title"] + [""])[:2]) if hero else title_layer(*(it["title"] + [""])[:2])) if it["title"] else None
    if k == 0 and it["title"]:
        tl0 = hero_title(it["title"][0], ""); tsub = hero_sub((it["title"] + [""])[1]); tl = None
    lab = label_layer(opts["label"].replace("_", " ")) if "label" in opts else None
    subs = read_srt(opts["sub"]) if "sub" in opts else []
    side = 1 if k % 2 else -1
    say = say_layer(opts["say"].replace("_", " ")) if "say" in opts else None
    sat = tuple(float(v) for v in opts["at"].split(",")) if "at" in opts else (0.5, 0.88)
    style = kind
    vids = None
    if kind == "img":
        key = args[0]
        style = next((s for s in ("full", "side", "scrap", "hero") if s in flags), "card")
        old = is_old(key)
    if style in ("full", "scrap", "grid", "chap", "hero"): pile = []
    if style == "full":
        canvas = rgba(grade(Image.open(f"prep/{key}.jpg").convert("RGB"), old))
        ch, cw = canvas.shape[:2]; base = W / cw
    elif style == "chap":
        bgcount += 1; sheet = paper_bg(bgcount)
        word = text_rgba(args[0].replace("_", " "), fit(args[0].replace("_", " "), 350, W * 0.8, 4), CORAL, stroke=4)
        ww = word.shape[1]; under = pts_squiggle(W / 2 - ww / 2 + 60, W / 2 + ww / 2 - 60, H / 2 + 150)
        hs = pts_heart(W / 2 + ww / 2 + 40, H / 2 - 150, 55)
    elif style == "grid":
        keys = args[0].split(","); g = len(keys); bgcount += 1; base_bg = pastel_bg(bgcount)
        gw, gh = GSIZE[g]; cards = []
        for i, kk in enumerate(keys):
            im = load_photo(kk); c = make_card(im, gw * (0.92 if im.width >= im.height else 0.62), gh)
            gx, gy = GRID[g][i]
            cards.append((c, gx * W + rng.uniform(-25, 25), gy * H + rng.uniform(-18, 18), rng.uniform(-6, 6), is_old(kk)))
        step = max(0.5, min(1.0, round(it["nb"] * 0.6 / g * 2) / 2))
    elif style == "scrap":
        bgcount += 1; base_bg = paper_bg(bgcount)
        c0 = scrap_card(load_photo(key)); cw_, ch_ = c0.shape[1], c0.shape[0]
        paste_layer(c0, TAPE, 60 + 70, 60 + 8); paste_layer(c0, TAPE, cw_ - 60 - 70, 60 + 8)
        cx, cy, ang = W / 2 + 130 * side, H / 2, rng.uniform(1, 2.5) * -side
        box = (cx - cw_ / 2 + 60, cy - ch_ / 2 + 60, cx + cw_ / 2 - 60, cy + ch_ / 2 - 60)
        strokes = []
        for nm in opts.get("d", "").split("+"):
            if nm: strokes += doodle_strokes(nm, box, side)
    else:
        if not pile or kind == "talk": bgcount += 1
        base_bg = pastel_bg(bgcount)
        if kind != "talk":
            for (c, px, py, pa, ps) in pile[-4:]: place(base_bg, c, px, py, pa, ps)
        if kind == "img":
            crop = tuple(float(v) for v in opts["crop"].split(",")) if "crop" in opts else None
            im = load_photo(key, crop); land = im.width >= im.height
            if hero:
                pile = []; base_bg = pastel_bg(bgcount + 1)
                card = make_card(im, 1380 if land else 880, 780 if land else 880)
                cx, cy, ang = W * 0.33, H / 2 + 10, -3.0
            else:
                f_ = 0.7 if it["title"] else 1.0
                card = make_card(im, (1300 if land else 900) * f_, (780 if land else 820) * f_)
                ang = rng.uniform(2, 5.5) * side
                if style == "side":
                    cx, cy = W / 2 + side * rng.uniform(150, 260), H / 2 + rng.uniform(-30, 30)
                else:
                    cx, cy = W / 2 + rng.uniform(-90, 90), H / 2 + rng.uniform(-25, 25) - (150 if it["title"] else 0)
        else:
            crop = tuple(int(v) for v in opts["crop"].split(",")) if "crop" in opts else None
            vids = video_frames(args[0], float(args[1]), n, crop, float(opts.get("dx", 0)))
            vw, vh = (1400, 820) if kind == "vid" else (1240, 700)
            card = make_card(vids[0], vw, vh); lay = card_layout(vids[0], vw, vh)
            ang, cx, cy = rng.uniform(-1.5, 1.5), W / 2, H / 2 + (25 if kind == "talk" else 0)
    for f in range(n):
        p = f / max(1, n - 1); lt = f / FPS
        st = AUDIO_START + (song_cursor + f) / FPS + CUT_LEAD
        pu = 0.0 if kind == "talk" else pulse(st)
        bp = beatpos(st, it["b0"]) if kind != "talk" else 0
        if style == "full":
            s = base * (1.0 + 0.06 * p + 0.015 * pu)
            M = np.float32([[s, 0, W / 2 - s * cw / 2 + side * 34 * (p - 0.5)], [0, s, H / 2 - s * ch / 2]])
            fr = cv2.warpAffine(canvas, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)[:, :, :3].copy()
            fr = push(fr, f, 8, side)
        elif style == "chap":
            fr = sheet.copy()
            draw_strokes(fr, [(under, False)], ease((bp - 0.6) / 1.0), lt, TEAL, 9)
            draw_strokes(fr, [(hs, False)], ease((bp - 1.4) / 0.9), lt, CORAL, 8)
            place(fr, write_on(word, ease((bp - 0.25) / 1.3)), W / 2, H / 2 - 20, 0, 1.0 + 0.01 * pu)
            fr = push(fr, f, 9, side)
        elif style == "grid":
            fr = base_bg.copy(); anyold = False
            for i, (c, gx, gy, ga, o_) in enumerate(cards):
                q = (bp - i * step) / 0.35
                if q < 0: continue
                anyold |= o_
                d = back(q, 1.6); place(fr, c, gx, gy, ga + 10 * (1 - min(1, q)) * (1 if i % 2 else -1), (1.5 - 0.5 * d) * (1 + 0.01 * pu), min(1.0, q * 2.5))
            if anyold: fr = light_leak(fr, lt)
        elif style == "scrap":
            fr = base_bg.copy(); sc = 1 + 0.2 * (1 - back(lt / 0.24, 2.2))
            place(fr, c0, cx, cy, ang, sc * (1 + 0.012 * pu), min(1.0, lt / 0.08))
            if strokes and bp > 1.0: draw_strokes(fr, strokes, ease((bp - 1.0) / 1.4), lt, CORAL, 9)
        else:
            fr = base_bg.copy(); c = card
            if vids is not None: c = fast_card(card, lay, vids[min(f, len(vids) - 1)])
            if kind == "talk":
                place(fr, c, cx, cy, ang, 1.0, alpha=min(1.0, f / 8.0))
            elif style == "side":
                q = back(lt / 0.36, 1.3); x = cx + side * (1 - q) * (W * 0.75)
                place(fr, c, x, cy, ang + side * 28 * (1 - ease(lt / 0.36)), 1.0 + 0.02 * p + 0.014 * pu)
            elif hero:
                e = 1.0 if k == 0 else ease(f / 8.0); place(fr, c, cx, cy - 40 * (1 - e), ang, (1.0 + 0.15 * (1 - e)) * (1 + 0.01 * p), alpha=min(1.0, 0.3 + e))
            else:
                e = ease(f / 4.0)
                place(fr, c, cx, cy - 60 * (1 - e), ang + 9 * (1 - e) * (1 if ang >= 0 else -1),
                      (1.0 + 0.22 * (1 - e)) * (1.0 + 0.02 * p + 0.014 * pu), alpha=min(1.0, 0.3 + e))
            if kind == "img" and old: fr = light_leak(fr, lt)
        if flash and f < 6:
            fr = fr + (1 - fr) * (0.7 * (1 - f / 6))
        if say is not None and lt > 0.25:
            place(fr, write_on(say, ease((lt - 0.25) / 0.55)), sat[0] * W, sat[1] * H, -2.5, 1.0 + 0.01 * pu)
        tdel = 4
        if k == 0 and it["title"]:   # the name is there with the photo from the first frame, the subtitle comes in later
            fr = fr * (1 - tl0[:, :, 3:4]) + tl0[:, :, :3] * tl0[:, :, 3:4]
            a = tsub[:, :, 3:4] * ease((f - 40) / 8.0); fr = fr * (1 - a) + tsub[:, :, :3] * a
        for layer, a_ in ((tl, (ease((f - tdel) / 8.0) * (1 - ease((f - (n - 12)) / 10.0) if f > n - 12 and not hero else ease((f - tdel) / 8.0))) if tl is not None else 0),
                          (lab, ease((f - 6) / 10.0) if lab is not None else 0)):
            if layer is not None and a_ > 0:
                a = layer[:, :, 3:4] * a_; fr = fr * (1 - a) + layer[:, :, :3] * a
        tsec = f / FPS
        for (s0, s1, layer) in subs:
            if s0 <= tsec < s1:
                a = layer[:, :, 3:4]; fr = fr * (1 - a) + layer[:, :, :3] * a
        fr = np.clip(fr, 0, 1)
        enc.stdin.write((fr * 255).astype(np.uint8).tobytes())
    last_fr = fr
    if kind != "talk":
        song_cursor += n
    if style in ("card", "side"):
        pile.append((card, cx, cy, ang, 1.02))
    if kind in ("talk", "vid"): pile = []
    print(f"{k} beat {it['b0']:.0f} song {song_cursor / FPS - n / FPS if kind != 'talk' else song_cursor / FPS:.1f}s", kind, args[0][-24:], style, n, flush=True)

enc.stdin.close(); enc.wait()
print("done", sys.argv[2], f"{total:.1f}s")
