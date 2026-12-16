"""make_demo.py <folder> [--hebrew]

Builds a synthetic practice project with no real people in it: coloured placeholder "photos" with capture
dates in their EXIF, a generated 120 bpm click-and-chord track, a test-pattern video clip with a tone,
a subtitle file, project.json, picks.tsv and a timeline that uses every style.
Use it to check an installation end to end (see SETUP.md), or to show the styles before real photos exist.
Needs only Pillow, numpy and ffmpeg.
"""
import os, sys, json, wave, subprocess, colorsys, numpy as np
from PIL import Image, ImageDraw, ImageFont

if len(sys.argv) < 2:
    sys.exit(__doc__)
ROOT = os.path.abspath(sys.argv[1]); HE = "--hebrew" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "fonts", "VarelaRound-Regular.ttf")
for d in ("raw/photos", "raw/videos", "audio", "work"):
    os.makedirs(os.path.join(ROOT, d), exist_ok=True)

# ---- placeholder photos: landscape, portrait and square, dated 1960..2025 ----
sizes = [(1600, 1067), (1067, 1600), (1400, 1400)]
f_big = ImageFont.truetype(FONT, 120)
picks = []
for i in range(18):
    w, h = sizes[i % 3]
    year = 1960 + i * 3 + (i % 2)
    r, g, b = [int(255 * c) for c in colorsys.hsv_to_rgb((i * 0.13) % 1, 0.35, 0.95)]
    im = Image.new("RGB", (w, h), (r, g, b)); d = ImageDraw.Draw(im)
    for k in range(0, max(w, h), 80):
        d.line([(k, 0), (0, k)], fill=(min(255, r + 20), min(255, g + 20), min(255, b + 20)), width=18)
    d.ellipse([w * .35, h * .25, w * .65, h * .25 + w * .3], outline=(255, 255, 255), width=14)
    d.text((w / 2, h * .78), f"photo {i + 1}", font=f_big, fill=(40, 40, 60), anchor="mm")
    ex = Image.Exif(); ex[306] = f"{year}:0{1 + i % 9}:1{i % 9} 12:00:00"
    p = os.path.join(ROOT, "raw/photos", f"placeholder_{i + 1:02d}.jpg")
    im.save(p, quality=90, exif=ex)
    picks.append(f"ph\t{i + 1:02d}\t{p}")
open(os.path.join(ROOT, "work/picks.tsv"), "w").write("\n".join(picks) + "\n")

# ---- a 120 bpm song: kick on every beat, chord pad, 48 s ----
sr, bpm, dur = 44100, 120, 48.0
t = np.arange(int(sr * dur)) / sr
y = np.zeros_like(t)
for b in np.arange(0, dur, 60 / bpm):
    m = (t >= b) & (t < b + 0.15); tt = t[m] - b
    y[m] += 0.8 * np.sin(2 * np.pi * (60 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 18)
for k, f0 in enumerate([220, 261.6, 329.6, 196, 246.9, 293.7]):
    y += 0.06 * np.sin(2 * np.pi * f0 * t) * (np.floor(t / 4) % 6 == k)
y = (np.clip(y, -1, 1) * 32000).astype(np.int16)
with wave.open(os.path.join(ROOT, "audio/song.wav"), "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(y.tobytes())

# ---- a short clip with sound, and subtitles for its spoken part ----
vid = os.path.join(ROOT, "raw/videos/clip.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=12",
                "-f", "lavfi", "-i", "sine=frequency=330:duration=12", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", vid], check=True)
lines = (["סבתא מספרת סיפור", "וכולם צוחקים"] if HE else ["Grandma tells a story", "and everyone laughs"])
open(os.path.join(ROOT, "work/story.srt"), "w").write(
    f"1\n00:00:00,300 --> 00:00:02,500\n{lines[0]}\n\n2\n00:00:02,600 --> 00:00:04,800\n{lines[1]}\n")

cfg = {"name": "demo", "subject": "the guest of honour", "song": "../audio/song.wav", "start_beat": 8,
       "flash_beats": [8, 48], "seed": 7, "rtl": HE, "old_prefixes": ["old_"]}
json.dump(cfg, open(os.path.join(ROOT, "work/project.json"), "w"), ensure_ascii=False, indent=1)

T = {True: dict(title="שם|יום הולדת 70 שמח", c1="איך_הכל_התחיל", c2="המשפחה", say1="יום_של_שמש", say2="בית_מלא_אהבה"),
     False: dict(title="Name|Happy 70th birthday", c1="How_it_began", c2="Family", say1="A_sunny_day", say2="A_home_full_of_love")}[HE]
tl = f"""// demo timeline: durations are in beats (0.5 s each at 120 bpm)
#title {T['title']}
8 img ph_18 hero
4 chap {T['c1']}
4 img ph_01
4 img ph_02 side
4 img ph_03 full
2 img ph_04
2 img ph_05 side
6 grid ph_06,ph_07,ph_08,ph_09
4 img ph_10 scrap d=heart+plane say={T['say1']}
4 img ph_11 scrap d=star
4 vid ../raw/videos/clip.mp4 1.0
0 talk ../raw/videos/clip.mp4 4.0 5.0 sub=story.srt label={T['c2']}
4 chap {T['c2']}
4 img ph_12 full say={T['say2']} at=0.45,0.9
6 grid ph_13,ph_14,ph_15
4 img ph_16 side
8 img ph_17
"""
open(os.path.join(ROOT, "work/timeline1.txt"), "w").write(tl)
print("demo project in", ROOT)
print("next (in", os.path.join(ROOT, "work"), "): beats.py ../audio/song.wav, prep.py picks.tsv, render.py timeline1.txt demo.mp4")
