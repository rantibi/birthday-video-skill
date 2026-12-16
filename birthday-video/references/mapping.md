# Step 3: Mapping people and time

All commands run in `work/` with the **face** environment. The first run downloads the InsightFace
`buffalo_l` model (about 280 MB) into `~/.insightface/models/`. Its models are licensed for
non-commercial research use only: fine for a family gift, not for a paid service (see CREDITS.md).

## 3.1 Reference face
Pick 6 to 10 candidate photos where the person is clearly visible, from different ages if possible, put them on a
numbered sheet and ask the user "which numbers are <name>?". `ref` takes the largest face in each photo, so prefer
photos where the person is alone or clearly the biggest face (in a couple photo the partner is often larger).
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
Sort and look; do not trust a threshold blindly. Old album scans of the person as a child often score 0.1 to 0.35:
review all scans by eye (`sheet.py --folder`) instead of by score.
Speed: about 1 to 2 photos a second on a laptop CPU (a 3000-photo archive takes 30 to 40 minutes): run scans in the
background, two folders in parallel, and keep talking with the user meanwhile.

## 3.3 Choose by eye
```
python $BV/review_sheet.py scan.tsv 0.40 review
python $BV/review_sheet.py scan.tsv 0.45 review --per-burst 5 --min-width 0.04   # when hits are in the thousands
```
An archive that is mostly of the person can give a thousand hits or more. Thin before you look: `--per-burst 5`
keeps the best photo of each 5-minute burst (EXIF time or a date-time in the file name), `--min-width` drops faces
too small to show. Aim for 300 to 500 tiles; undated photos (scans) always stay.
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
Look at the prepared sheets and at every line of `look.tsv` (no face, a weak match, a tiny face): wrong rotation,
a crop that cuts the face, duplicates, a group photo where the person is a dot. Fix a rotation by hand
(a straightened copy in `work/fixed/`, point picks.tsv at it) and run `prep.py picks.tsv --redo <key>`.

## 3.5 Who is who
Its own stop step after the dates: see people.md (step 4).

## 3.6 Dates and order
- `prep/meta.tsv` has the date found (EXIF, then a date in the file name). `undated.tsv` lists the rest.
- Ask the family for a year or decade for each undated scan ("this one is from the 70s?") and put them in
  `dates_manual.tsv` (key or file name, then `1975` or `1975-06`), then `prep.py picks.tsv --redate`.
- Many undated scans: put them on one numbered sheet in the order you propose (by apparent age) and ask the family
  to correct it ("7 goes after 12"), instead of asking scan by scan.
- Treat photos dated by a scanner as undated: the EXIF date is the scan date. Group such files by name pattern.
- Order strictly by date inside each chapter unless the user decides otherwise. Old/undated photos get the
  warm light-leak treatment in the renderer (keys starting with a prefix in `old_prefixes`, or no date).
