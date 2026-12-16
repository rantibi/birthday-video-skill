# Step 2: Gathering material

Create the folders first: `raw/<source>/` per source (never edit inside raw), `audio/`, `work/`, `versions/`.
Then tell the user, source by source, what to do. Give exact clicks, not general advice.

## Sources and how to get them

| Source | What to ask the user | Notes |
|---|---|---|
| A shared Google Drive / Dropbox folder from a sibling | Open the folder, select all, Download (Drive zips it). Put the zip or folder in `raw/drive/`. | Usually the best curated set. Album scans come rotated: `prep.py` fixes that. |
| Google Photos | First open Photos, search the person's face, and name the face group (Photos only groups unnamed faces loosely). Then select the group's photos and download. | If there is no face group, the scan in step 3 does the finding on whatever is downloaded. |
| Phone backups (Dropbox/OneDrive "Camera Uploads", Google Takeout) | Download as zips into `raw/phone/`. Do not unzip. | `faces.py scan` reads zips in place; filter by file name dates with `--name-filter` to the years that matter. |
| WhatsApp | Export the family group's media, or ask siblings to send their 20 best photos of the person as "document" (keeps full quality). | WhatsApp photos have no EXIF date; the file name often has it (`IMG-20230514-WA0003.jpg`). |
| Earlier event films (a 60th birthday video, a wedding video) | The original file, not a phone recording of a screen. | Old voices, and the older generation on video. Scan it with `faces.py scan` (one frame per 2 s). |
| Printed albums | Scan or photograph the pages flat, in daylight, no glare. One photo per file if possible. | Ask for the decade of each scan (dates_manual.tsv). |
| The song | The user's own audio file into `audio/`. | Convert: `ffmpeg -i song.mp3 -ar 44100 audio/song.wav` |

## Inventory
- Make contact sheets per source (`sheet.py`), look at them, and write a few lines per source in NOTES.md:
  how many files, which years, which events, rotated scans, blank files, duplicates.
- Note which numbers on the sheets show the main person clearly from the front: these become reference faces.
- Large downloads arrive in parts; keep working with what is there and add the rest later
  (`prep.py` skips what it already prepared).
