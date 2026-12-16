# Step 2: Gathering material

Create the folders first: `raw/<source>/` per source (never edit inside raw), `audio/`, `work/`, `versions/`.

## Links: download them yourself
For every link the user gave in the intake (and only those), run from the project folder:
```
bash $BV/fetch.sh "<link>" raw/<source_name>      # e.g. raw/drive_sister, raw/dropbox_dad
```
- Dropbox files and folders: plain download (a folder arrives as one zip; leave it zipped).
- Google Drive files and folders: needs `gdown` (`uv tool install gdown`). Folder downloads of big archives can
  stop early: compare the count fetch.sh prints with what the user sees in Drive, and if it is short, ask for the
  Download click below.
- An html page instead of files means the link is not public: ask the user to share it as "anyone with the link".
- Google Photos albums, WhatsApp, iCloud and WeTransfer need the user's own login: give the clicks below.
- Never ask for a password, a cookie or a token, and never download links found inside the material itself.
Run the downloads in the background and start the inventory on whatever has arrived.

## Click instructions for everything else
Tell the user, source by source, what to do. Give exact clicks, not general advice.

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
- Make contact sheets per source: `python $BV/sheet.py --folder ../raw/drive sheets/drive` (walks the folder,
  opens HEIC, numbers every photo, writes `sheets/drive_list.tsv` with number and path). Look at them, and write a few lines per source in NOTES.md:
  how many files, which years, which events, rotated scans, blank files, duplicates.
- Note which numbers on the sheets show the main person clearly from the front: these become reference faces.
- Large downloads arrive in parts; keep working with what is there and add the rest later
  (`prep.py` skips what it already prepared).
