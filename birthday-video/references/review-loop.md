# Step 6: Versions and the feedback loop

## Every version is kept
`release.sh N "message"` does it all:
- renders `timelineN.txt`
- exports `versions/vN/<name>_vN.mp4` (1080p), `_phone.mp4` (720p), `_whatsapp.mp4` (480p, about 15 MB) with
  the first frame as the cover thumbnail
- copies the timeline and renderer into `versions/vN/`
- commits `work/` (code and text only; media is git-ignored) and tags it `vN`

So the user can say "go back to v7's opening" or "combine the ending of v9 with v10": `git show v7:timeline7.txt`.
Never overwrite a released version; a fix is a new number. Name versions in the user's language if they prefer
(e.g. a Hebrew file name for the WhatsApp copy).

## Taking feedback
- Send the WhatsApp file (fast to download) and ask for notes with timestamps or names.
- Find what a note means before you change anything:
  - "at 1:12" → `python $BV/who.py at N 1:12` (the item on screen at that film time, talks counted, and who is in it)
  - "a photo with Dana instead" → `python $BV/who.py photos Dana`, then `who.py in N Dana` for where Dana already is
  - "too much of X / not enough of Y" → `who.py in N X` counts X's appearances
- Write every note into NOTES.md under the version, then answer with the list of changes you will make.
- Typical notes and how to act:
  - "The opening is slow / gloomy" → start on a later beat, open on a recent smiling photo.
  - "It is monotonous" → mix styles: side, full, grid, chapter cards, a scrapbook chapter.
  - "That photo of her is not nice" → remove it everywhere; look for every near-duplicate of it too.
  - "Wrong person / wrong year" → fix the data (names.tsv, dates_manual.tsv), not only the timeline.
  - "Add the photo I just put in Downloads" → prep it, place it chronologically, ask about a caption.
  - "The cover should be X" → make X the first frame (the export takes the cover from frame one).
- Before release, watch the changed parts yourself: extract frames at the changed timestamps
  (`ffmpeg -ss 134 -i v5.mp4 -frames:v 1 check.jpg`) and look at them.

## When it is done
Deliver the three files, tell the user which file is for which screen, and keep the project folder: families
often ask for a variant later (a shorter cut, another language, a new photo).
