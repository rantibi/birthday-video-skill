#!/usr/bin/env bash
# export.sh <raw.mp4> <outdir> <name> [whatsapp_target_mb=15]
#
# Three deliverables from one render, all with the film's first frame embedded as the cover
# (the thumbnail people see in WhatsApp / Finder / Photos before they press play):
#   <name>.mp4           1080p master (re-muxed, no re-encode)
#   <name>_phone.mp4     720p, ~650 kb/s: plays smoothly on any phone, ~25 MB for 4.5 minutes
#   <name>_whatsapp.mp4  480p two-pass, bitrate computed from the duration to land under the target size
# Make the first frame the cover on purpose: open the film on the photo you want as the thumbnail.
set -euo pipefail
RAW=$1; OUT=$2; NAME=$3; MB=${4:-15}
mkdir -p "$OUT"
RAW=$(cd "$(dirname "$RAW")" && pwd)/$(basename "$RAW"); OUT=$(cd "$OUT" && pwd)
TMP=$(mktemp -d)
ffmpeg -y -v error -i "$RAW" -frames:v 1 -q:v 2 "$OUT/cover.jpg"

cover() {  # cover <in> <out>: add cover.jpg as an attached picture
  ffmpeg -y -v error -i "$1" -i "$OUT/cover.jpg" -map 0 -map 1 -c copy -disposition:v:1 attached_pic -movflags +faststart "$2"
}

cover "$RAW" "$OUT/$NAME.mp4"

ffmpeg -y -v error -i "$RAW" -vf scale=1280:-2 -c:v libx264 -b:v 650k -preset slow -c:a aac -b:a 96k "$TMP/p.mp4"
cover "$TMP/p.mp4" "$OUT/${NAME}_phone.mp4"

DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$RAW")
# video kb/s = 95% of (target size / duration) minus 64 kb/s audio; a 4.5 minute film gets ~360 kb/s
VK=$(python3 -c "print(min(1200, max(150, int(($MB*8192/$DUR - 64)*0.95))))")   # capped: short films need no more
( cd "$TMP" &&
  ffmpeg -y -v error -i "$RAW" -vf scale=854:-2 -c:v libx264 -b:v ${VK}k -maxrate $((VK*14/10))k -bufsize $((VK*28/10))k -pass 1 -an -f mp4 /dev/null &&
  ffmpeg -y -v error -i "$RAW" -vf scale=854:-2 -c:v libx264 -b:v ${VK}k -maxrate $((VK*14/10))k -bufsize $((VK*28/10))k -pass 2 -c:a aac -b:a 64k w.mp4 )
cover "$TMP/w.mp4" "$OUT/${NAME}_whatsapp.mp4"
rm -r "$TMP"
ls -lh "$OUT"/*.mp4 | awk '{print $5, $NF}'
