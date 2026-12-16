# Step 3: Mapping people and time

All commands run in `work/` with the **face** environment. The first run downloads the InsightFace
`buffalo_l` model (about 280 MB) into `~/.insightface/models/`. Its models are licensed for
non-commercial research use only: fine for a family gift, not for a paid service (see CREDITS.md).

## 3.1 Reference face
Pick 4 to 10 photos where the person is clearly visible, from different ages if possible, and ask the user to confirm them.
```
python $BV/faces.py ref ../raw/drive/a.jpg ../raw/drive/b.jpg ...
```
Each reference prints its similarity to the average. One far below the others is probably someone else: drop it.

## 3.2 Scan everything
```
python $BV/faces.py scan scan.tsv ../raw/drive ../raw/photos ../raw/party_videos
python $BV/faces.py scan scan_phone.tsv ../raw/phone/*.zip --name-filter '^20(2[1-6])-' --min 0.45
```
Columns: score, seconds into video, faces, face width, path. With buffalo_l, about 0.45 and up is usually the same
person, 0.30 to 0.45 needs eyes, below is someone else. Children grow: a childhood photo can score low; old scans too.
Sort and look; do not trust a threshold blindly.

## 3.3 Choose by eye
```
python $BV/review_sheet.py scan.tsv 0.40 review
```
Each tile shows the whole photo and the face crop. Choose with the flattering rule: tidy, natural expression,
eyes open, no mid-word mouth, no unflattering angle. Prefer photos with something special (colour, a place, an event).
Show the sheets to the user and agree on the picks. Write `picks.tsv` (tag, id, path), e.g. `old 012 ../raw/drive/scan_012.jpg`.
Use tags to group sources (`old`, `party`, `phone`, `trip`); keys become `tag_id`.

## 3.4 Prepare
```
python $BV/prep.py picks.tsv          # -> prep/<key>.jpg + prep/meta.tsv
python $BV/checks.py                  # -> checks.tsv, dups.tsv, undated.tsv
python $BV/sheet.py prep/meta.tsv prep sheets/prep
```
Look at the prepared sheets: wrong rotation, a crop that cuts the face, duplicates. Fix by hand
(a straightened copy in `work/fixed/` and point picks.tsv at it), then rerun prep for that key (delete its jpg and meta row).

## 3.5 Who is who
```
python $BV/cluster.py                 # -> people/who_is_who.jpg, people/clusters.tsv
```
Send `who_is_who.jpg` to the user: "Who is each number? Several numbers can be the same person."
Write the answer in `people/names.tsv` (number, name) and the family tree in NOTES.md
(parents, siblings, partners, children, grandchildren). This drives the chapters (childhood, wedding, young family,
grandchildren) and the ending (nuclear family, then the wider family).

## 3.6 Dates and order
- `prep/meta.tsv` has the date found (EXIF, then a date in the file name). `undated.tsv` lists the rest.
- Ask the family for a year or decade for each undated scan ("this one is from the 70s?") and put them in
  `dates_manual.tsv` (key or file name, then `1975` or `1975-06`). Rerun prep for those keys.
- Treat photos dated by a scanner as undated: the EXIF date is the scan date. Group such files by name pattern.
- Order strictly by date inside each chapter unless the user decides otherwise. Old/undated photos get the
  warm light-leak treatment in the renderer (keys starting with a prefix in `old_prefixes`, or no date).
