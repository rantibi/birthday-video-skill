#!/usr/bin/env bash
# fetch.sh <link> <raw/source_name>      (run in the project folder; only for links the user gave you)
#
# Downloads one shared link into its own raw/<source_name>/ folder, then prints how many photos and videos arrived.
#   Dropbox file or folder link  -> curl with dl=1 (a folder arrives as one zip; faces.py scan reads zips in place)
#   Google Drive file or folder  -> gdown, if installed (uv tool install gdown)
#   any direct file link         -> curl
# Not possible without the user's login: Google Photos albums, WhatsApp, iCloud, WeTransfer pages.
# For those, and whenever this fails or the count is lower than what the user sees, give the click instructions
# in references/gathering.md. Never ask the user for a password, cookie or token.
set -euo pipefail
URL=$1; OUT=$2
mkdir -p "$OUT"
case "$URL" in
  *dropbox.com*)
    U=$(printf '%s' "$URL" | sed -E 's/([?&])dl=0/\1dl=1/')
    case "$U" in *dl=1*) ;; *\?*) U="$U&dl=1" ;; *) U="$U?dl=1" ;; esac
    NAME=$(basename "${URL%%\?*}"); case "$NAME" in *.*) ;; *) NAME="$NAME.zip" ;; esac
    curl -fL --retry 3 -o "$OUT/$NAME" "$U" ;;
  *drive.google.com*|*docs.google.com*)
    command -v gdown >/dev/null || { echo "gdown is not installed: uv tool install gdown   (or give the click instructions)"; exit 2; }
    ( cd "$OUT" && gdown "$URL" ) ;;
  *photos.app.goo.gl*|*photos.google.com*|*icloud.com*|*wetransfer.com*|*we.tl*|*chat.whatsapp.com*)
    rmdir "$OUT" 2>/dev/null || true
    echo "this link needs the user's own login or browser: give the click instructions (references/gathering.md)"; exit 2 ;;
  *)
    curl -fL --retry 3 -O --output-dir "$OUT" "$URL" ;;
esac
# a downloaded html page means the link was not public (or needs a click to confirm)
if [ -n "$(find "$OUT" -type f -size -2M -exec grep -lis -e '<!doctype html' -e '<html' {} + 2>/dev/null)" ]; then
  echo "warning: an html page arrived instead of files: the link is probably not public. Ask the user to share it as 'anyone with the link', or use the click instructions."
fi
python3 - "$OUT" <<'EOF'
import sys, os, zipfile
img = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"); vid = (".mp4", ".mov", ".avi", ".3gp", ".m4v")
ni = nv = 0
for dp, _, fs in os.walk(sys.argv[1]):
    for f in fs:
        p, e = os.path.join(dp, f), os.path.splitext(f)[1].lower()
        if e == ".zip":
            try:
                for n in zipfile.ZipFile(p).namelist():
                    x = os.path.splitext(n)[1].lower(); ni += x in img; nv += x in vid
            except zipfile.BadZipFile:
                print("not a valid zip:", p)
        else:
            ni += e in img; nv += e in vid
print(f"{sys.argv[1]}: {ni} photos, {nv} videos (zips counted inside). Tell the user the numbers and ask if that is everything.")
EOF
