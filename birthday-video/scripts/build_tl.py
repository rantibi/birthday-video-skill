"""build_tl.py <N> [--end-beat B]      a starting point for work/build_tlN.py (copy it there and edit PLAN)

Writes timelineN.txt from the prepared photos (prep/meta.tsv, in date order) so that they fit the song:
  budget  = beats from project.json start_beat to the end (the song's last beat, or --end-beat)
  each chapter: a chapter card, then its photos in a rhythm cycle (card, side, grid, full, ...)
  if the photos need more beats than the song has, single photos get shorter (4 -> 3 -> 2 beats) and grids
  bigger; if it still does not fit, it stops and says how many photos to cut (it never drops photos silently).
Prints the beat budget, the end beat and the film length. Run it again after every change to PLAN or the picks.
"""
import sys, json, os

N = sys.argv[1] if len(sys.argv) > 1 else "1"
CFG = json.load(open("project.json"))
BEATS = json.load(open("beats.json"))["beats"]
START = CFG.get("start_beat", 0)
END = int(sys.argv[sys.argv.index("--end-beat") + 1]) if "--end-beat" in sys.argv else len(BEATS) - 1
meta = [l.rstrip("\n").split("\t") for l in open("prep/meta.tsv") if l.strip()]
dated = sorted((m for m in meta if m[1]), key=lambda m: m[1])
undated = [m[0] for m in meta if not m[1]]     # order these by hand (or date them in dates_manual.tsv)
keys = [m[0] for m in dated]

# ---------------- PLAN: edit this part ----------------
# OPEN: the hero photo (recent, the person alone) with the title. END: the last photos, held longer.
# CHAPTERS: (card text with _ for spaces, list of keys). The default: one chapter per decade.
# TALKS: {chapter index: 'talk ...' line} plays after that chapter (see timeline-format.md).
OPEN = (keys[-1], "Name|A short line")
END_KEYS = keys[-1:]
CHAPTERS = []
for m in dated:
    dec = m[1][:3] + "0s"
    if not CHAPTERS or CHAPTERS[-1][0] != dec:
        CHAPTERS.append((dec, []))
    CHAPTERS[-1][1].append(m[0])
if undated:
    CHAPTERS.insert(0, ("Long_ago", undated))
TALKS = {}
CYCLE = ["card", "side", "card", "grid3", "card", "full", "card", "side", "grid4"]
# -------------------------------------------------------


def emit(ks, single, extra_grid):
    out, i, p = [], 0, 0
    while i < len(ks):
        m = CYCLE[p % len(CYCLE)]; p += 1
        if m.startswith("grid"):
            g = ks[i:i + int(m[4:]) + extra_grid]
            if len(g) >= 2:
                out.append((6, "grid " + ",".join(g))); i += len(g); continue
            m = "card"
        out.append((4 if m == "full" else single, f"img {ks[i]}" + ("" if m == "card" else " " + m))); i += 1
    return out


def build(single, extra_grid):
    items = [(8, f"img {OPEN[0]} hero")]
    for c, (name, ks) in enumerate(CHAPTERS):
        ks = [k for k in ks if k not in END_KEYS]
        if not ks:
            continue
        items.append((4, f"chap {name}"))
        items += emit(ks, single, extra_grid)
        if c in TALKS:
            items.append((0, TALKS[c]))
    items += [(8, f"img {k} full") for k in END_KEYS]
    return items


budget = END - START
for single, extra in ((4, 0), (3, 0), (3, 1), (2, 1), (2, 2)):
    items = build(single, extra)
    used = sum(n for n, _ in items)
    if used <= budget:
        break
else:
    photos = sum(t.count(",") + 1 for _, t in items if t.startswith(("img", "grid")))
    sys.exit(f"{photos} photos need {used} beats, the song has {budget} after the start beat: "
             f"cut about {int((used - budget) / 2.5) + 1} photos from the picks, or start on an earlier beat.")
with open(f"timeline{N}.txt", "w") as f:
    f.write(f"#title {OPEN[1]}\n" + "".join(f"{n} {t}\n" for n, t in items))
bt = BEATS[min(START + used, len(BEATS) - 1)] - BEATS[START]
print(f"timeline{N}.txt: {len(items)} items, beats {START}..{START + used} of {len(BEATS)} "
      f"(budget {budget}, single photos {single} beats), music {bt:.0f}s plus any talk")
