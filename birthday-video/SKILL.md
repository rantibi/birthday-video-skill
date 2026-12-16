---
name: birthday-video
description: Make a personal celebration film (a parent's 70th birthday, an anniversary, a farewell) from a family's photo and video archive, cut to the beat of a song, with handwritten captions and old recorded voices. Use when someone wants a birthday / anniversary / tribute / memorial slideshow video from family photos, wants to find one person across thousands of photos, or asks to continue such a project. Runs fully on the user's machine; interviews the user, guides the download of material, finds the main person by face, asks the family who is who, orders photos by date, offers styles, renders beat-locked versions and iterates on feedback.
---

# Birthday video

You are producing a gift for a real family. The person in the film will watch it in front of everyone they love.
Every choice serves two things: they look good, and the family recognises their own story.

Work in a project folder chosen with the user (default `~/Documents/<name><age>`), laid out as
`raw/` (sources, never modified) · `audio/` · `work/` (all scripts' input and output, a git repo) · `versions/vN/`.
Scripts are in `scripts/` next to this file. Set `BV=<this skill folder>/scripts` and run them as `python $BV/<script>` from `work/`.
Environments are described in the repo's SETUP.md: **face** (faces, prep, render), **audio** (beats), optional **clean** (old voices).

## Privacy, always
- Photos, faces, names, embeddings (`subject_ref.npy`) and voices stay on the user's machine. Never upload them to any service, never put them in a public repo, never search the web with them.
- Do not download the song for the user from YouTube or similar. Ask them for the file they own.
- Keep a `work/NOTES.md`: decisions, who is who, every piece of feedback with its date. Re-read it when resuming.

## The process
Follow the steps in order; each has a reference file with details. Ask the user before moving to the next step only where marked ✋.

0. **Check setup, in parallel with step 1.** Look for the environments (default `~/.venvs/bv-face`, `~/.venvs/bv-audio`). If missing, install them in the background following the repo's SETUP.md and run the synthetic demo (`make_demo.py`) once. The **clean** environment can wait until step 6.
1. **Intake interview** ✋ (references/intake.md). One message with a short list of questions: whose celebration, the date and the event, the song, length, tone, hard rules (words to avoid, no years, what opens and what ends the film), captions language, who gives feedback. Record the answers in NOTES.md.
2. **Gather material** (references/gathering.md). Tell the user exactly what to download and where to put it: shared Drive folders, Google Photos (name the face group first), phone backups as zip files (scan them in place, no need to unzip 25 GB), WhatsApp media, old videos (an earlier party film is gold: old voices), scanned albums. Inventory with `sheet.py` contact sheets and a short NOTES.md section per source.
3. **Map the people and the time** (references/mapping.md).
   - Reference face from 4 to 10 clear photos the user confirms → `faces.py ref`; scan everything → `faces.py scan`.
   - Review hits by eye with `review_sheet.py` (full photo next to the face crop). Apply the flattering-photo rule (below).
   - `prep.py` normalises the picks (rotation of scans, crop around the face, date). `checks.py` finds duplicates, tiny faces and undated photos.
   - `cluster.py` → `people/who_is_who.jpg` ✋ send it to the family: "who is each number?" Save the answer in `people/names.tsv` and NOTES.md.
   - Dates: EXIF, then file name, then ask (decade is enough) → `dates_manual.tsv`. Order strictly by date unless the user chose otherwise.
4. **Style and music** ✋ (references/styles.md). Offer the style menu, render 20 to 30 second samples of 2 to 4 directions on the user's real photos, let them pick. Run `beats.py` on the song: choose the start beat (the rhythmic part, not a slow intro), the chapter landings and the flash beats.
5. **Timeline, render, review loop** (references/timeline-format.md, references/review-loop.md). Write `work/build_tlN.py` or `timelineN.txt` directly, render with `release.sh N "what changed"`: it renders, exports full / phone / WhatsApp with the cover, copies the timeline into `versions/vN/` and git-tags `vN`. Send the WhatsApp file for feedback, take notes by timestamp ("2:14 the photo with the hat goes"), make all the changes, release N+1. Never overwrite a version.
6. **Voices from old videos** (optional, references/audio.md). `voice.sh` cuts the moment, builds cleaned variants and a Whisper transcript; the family corrects the subtitles and chooses the variant by ear.
7. **Deliver**: the full file for the screen at the party, the phone file for the family, the WhatsApp file to share. Ask if the opening frame works as a thumbnail.

## Rules learned the hard way (references/lessons.md has the full list)
- **Only flattering, natural photos of the main person.** Check the face crop of every candidate: tidy, natural expression, no odd moment. When in doubt, leave it out. One bad photo spoils the gift.
- Start on the energetic part of the song. A slow, heavy opening reads as a memorial.
- Open on a recent, beautiful photo of the person alone, with their name; then go back to the beginning.
- Vary the rhythm: chapter cards, photos sliding in, full-screen push-ins, small grids, scrapbook pages. Ten polaroids in a row is boring.
- Captions only where they say something real (a line from the family's blessing). No filler, and respect the "no years" kind of rules literally.
- The first frame is the cover thumbnail: design it.
- Old recordings: try cleaning, but keep the original sound with soft fades if the cleaned one sounds artificial. Let the family decide by ear.
- End on the family the user asked for (often the nuclear family photo), with the wider family just before.
