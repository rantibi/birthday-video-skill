"""who.py: answer the family's notes by name and by timestamp (run in work/; no face model needed).

who.py names                      everyone in people/names.tsv, their relation, their group numbers, photo count
who.py photos <name>              the prepared photos with that person (all of their group numbers together)
who.py in <N> <name>              where photos with that person are on screen in version N (film time m:ss)
who.py at <N> <m:ss> [<m:ss>...]  what is on screen in version N at that time of the film, and which people are in it

Film times come from render_vN.log (the frame count of every item, so a `talk` is counted), and the items
from timelineN.txt (or versions/vN/timelineN.txt). <name> matches part of the name or the relation, any case.
people/names.tsv: number \t name \t relation   (numbers from people/clusters.tsv; several numbers per name are fine)
"""
import sys, os

FPS = 30


def rows(p):
    return [l.rstrip("\n").split("\t") for l in open(p, encoding="utf-8") if l.strip() and not l.startswith("#")]


def people():
    if not os.path.exists("people/names.tsv"):
        sys.exit("no people/names.tsv yet: run cluster.py and ask the family who is who")
    if os.path.getmtime("people/clusters.tsv") > os.path.getmtime("people/names.tsv") + 1:
        print("note: clusters.tsv is newer than names.tsv; check the numbers still match who_is_who.jpg")
    groups = {r[0]: set(r[2].split()) for r in rows("people/clusters.tsv")}
    out = {}
    for r in rows("people/names.tsv"):
        name, rel = r[1], (r[2] if len(r) > 2 else "")
        e = out.setdefault(name, {"rel": rel, "nums": [], "keys": set()})
        e["nums"].append(r[0]); e["keys"] |= groups.get(r[0], set())
        e["rel"] = e["rel"] or rel
    return out


def find(name):
    P = people()
    hit = [n for n in P if name.lower() in n.lower() or name.lower() in P[n]["rel"].lower()]
    if not hit:
        sys.exit(f"no one called '{name}' in people/names.tsv; known: {', '.join(P)}")
    keys = set().union(*(P[n]["keys"] for n in hit))
    return hit, keys


def items(n):
    tl = next((p for p in (f"timeline{n}.txt", f"../versions/v{n}/timeline{n}.txt") if os.path.exists(p)), None)
    if not tl or not os.path.exists(f"render_v{n}.log"):
        sys.exit(f"need timeline{n}.txt and render_v{n}.log (release.sh writes both)")
    its = []
    for line in open(tl, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith(("//", "#title")):
            continue
        p = line.split()
        kind, arg = p[1], (p[2] if len(p) > 2 else "")
        keys = arg.split(",") if kind == "grid" else [arg] if kind == "img" else []
        its.append({"kind": kind, "arg": arg, "keys": keys, "line": line})
    frames = []
    for l in open(f"render_v{n}.log", encoding="utf-8"):
        p = l.split()
        if len(p) > 4 and p[0].isdigit() and p[1] == "beat":
            frames.append(int(p[-1]))
    if len(frames) != len(its):
        sys.exit(f"render_v{n}.log has {len(frames)} items, the timeline {len(its)}: was the timeline edited after the release?")
    t = 0
    for it, f in zip(its, frames):
        it["t0"], it["t1"] = t / FPS, (t + f) / FPS
        t += f
    return its


def mmss(s):
    return f"{int(s // 60)}:{s % 60:04.1f}"


def secs(x):
    m, _, s = x.rpartition(":")
    return float(m or 0) * 60 + float(s)


def who_in(keys):
    P = people() if os.path.exists("people/names.tsv") else {}
    return [n for n in P if set(keys) & P[n]["keys"]]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["names"]:
        for n, e in people().items():
            print(f"{n}\t{e['rel']}\tgroups {','.join(e['nums'])}\t{len(e['keys'])} photos")
    elif a[:1] == ["photos"] and len(a) == 2:
        hit, keys = find(a[1])
        print(f"{', '.join(hit)}: {len(keys)} photos (prep/<key>.jpg)")
        print(" ".join(sorted(keys)))
    elif a[:1] == ["in"] and len(a) == 3:
        hit, keys = find(a[2])
        for i, it in enumerate(items(a[1])):
            if set(it["keys"]) & keys:
                print(f"{mmss(it['t0'])}-{mmss(it['t1'])}  item {i}  {it['kind']}  {' '.join(k for k in it['keys'] if k in keys)}")
    elif a[:1] == ["at"] and len(a) >= 3:
        its = items(a[1])
        for x in a[2:]:
            s = secs(x)
            i = next((i for i, it in enumerate(its) if it["t0"] <= s < it["t1"]), None)
            if i is None:
                print(f"{x}: after the end ({mmss(its[-1]['t1'])})"); continue
            it = its[i]
            ppl = who_in(it["keys"])
            print(f"{x}: item {i} ({mmss(it['t0'])}-{mmss(it['t1'])})  {it['line']}" + (f"   people: {', '.join(ppl)}" if ppl else ""))
            if it["kind"] == "talk":
                print("   (a talk: the clip plays from its in-point plus", f"{s - it['t0']:.1f}s)")
    else:
        print(__doc__)
