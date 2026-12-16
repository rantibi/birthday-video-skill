#!/usr/bin/env bash
# release.sh <N> "<what changed>"      (run in the project's work/ folder)
#
# Renders timeline<N>.txt, exports the three files into ../versions/v<N>/, keeps a copy of the timeline and
# the renderer next to them, then commits work/ (scripts, timelines, small text files: media is ignored)
# and tags it vN. Any earlier version can be rebuilt or combined later:  git show v7:timeline7.txt
set -euo pipefail
N=$1; MSG=${2:-"v$N"}
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${BV_PY:-python}
NAME=${BV_NAME:-$(python3 -c "import json;print(json.load(open('project.json')).get('name','film'))")}
V=../versions/v$N
mkdir -p "$V"
"$PY" "$HERE/render.py" "timeline$N.txt" "$V/raw.mp4" > "render_v$N.log" 2>&1 || { tail -20 "render_v$N.log"; exit 1; }
grep '^warning' "render_v$N.log" || true
bash "$HERE/export.sh" "$V/raw.mp4" "$V" "${NAME}_v$N"
rm "$V/raw.mp4"
cp "timeline$N.txt" "$HERE/render.py" "$V/"
[ -d .git ] || git init -q
[ -f .gitignore ] || printf '%s\n' '*.mp4' '*.mov' '*.jpg' '*.jpeg' '*.heic' '*.png' '*.wav' '*.mp3' '*.flac' '*.npy' 'prep/' 'from_zips/' 'sep/' 'rof/' > .gitignore
git add -A && git commit -qm "v$N: $MSG" && git tag -f "v$N" >/dev/null
echo "v$N saved in $V and tagged"
