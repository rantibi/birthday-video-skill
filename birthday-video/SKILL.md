---
name: birthday-video
description: Make a personal celebration film (a parent's 70th birthday, an anniversary, a farewell) from a family's photo and video archive, cut to the beat of a song, with handwritten captions and old recorded voices. Use when someone wants a birthday / anniversary / tribute / memorial slideshow video from family photos, wants to find one person across thousands of photos, or asks to continue such a project. Runs fully on the user's machine; interviews the user, guides the download of material, finds the main person by face, asks the family who is who and how they are related, orders photos by date, offers styles, renders beat-locked versions and iterates on feedback.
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

0. **Check setup, in parallel with step 1.** Look for the environments (default `~/.venvs/bv-face`, `~/.venvs/bv-audio`). If missing, install them in the background following the repo's SETUP.md and run the synthetic demo (`make_demo.py`) once. The **clean** environment can wait until step 7.
1. **Intake interview** ✋ (references/intake.md). One message with a short list of questions. It opens with the sources: links to Drive / Dropbox folders, Google Photos albums, shared folders you can download from. Then: whose celebration, the date and the event, the song, length, tone, hard rules (words to avoid, no years, what opens and what ends the film), captions language, who gives feedback. Record the answers in NOTES.md.
2. **Gather material** (references/gathering.md). Download every link the user gave yourself (`fetch.sh`, in the background, one `raw/<source>/` per link). For the rest, tell the user exactly what to download and where to put it: shared Drive folders, Google Photos (name the face group first), phone backups as zip files (scan them in place, no need to unzip 25 GB), WhatsApp media, old videos (an earlier party film is gold: old voices), scanned albums. Inventory with `sheet.py --folder` contact sheets and a short NOTES.md section per source.
3. **Map the people and the time** (references/mapping.md).
   - Reference face ✋: send a numbered sheet of 6 to 10 candidate photos and ask "which numbers are <name>?" → `faces.py ref`; scan everything in the background → `faces.py scan`.
   - Review hits by eye with `review_sheet.py` (full photo next to the face crop; `--per-burst 5` when the hits run into the thousands). Apply the flattering-photo rule (below). ✋ Agree on the picks with the user.
   - `prep.py` normalises the picks (rotation of scans, crop around the face, date). `checks.py` finds duplicates, undated photos and photos to look at by eye (`look.tsv`).
   - Dates: EXIF, then file name, then ask (decade is enough) → `dates_manual.tsv`, `prep.py --redate`. Order strictly by date unless the user chose otherwise.
4. **Who is who** ✋ (references/people.md). A stop step, its own message: `cluster.py` → `people/who_is_who.jpg`, ask "who is each number, and how is he or she related to <name>?". Save `people/names.tsv` (number, name, relation) and the family tree in NOTES.md. Do not build a timeline before the answer: it decides who to focus on, and lets the family give notes by name later (`who.py`).
5. **Style and music** ✋ (references/styles.md). Offer the style menu, render 20 to 30 second samples of 2 to 4 directions on the user's real photos, let them pick. Run `beats.py` on the song: choose the start beat (the rhythmic part, not a slow intro), the chapter landings and the flash beats.
6. **Timeline, render, review loop** (references/timeline-format.md, references/review-loop.md). Fit the photos into the song first: beats available = last beat − start beat; `build_tl.py` (copy it to `work/build_tlN.py` and edit its PLAN) does the budget and says how many photos to cut. Write `work/build_tlN.py` or `timelineN.txt` directly, render with `release.sh N "what changed"`: it renders, exports full / phone / WhatsApp with the cover, copies the timeline into `versions/vN/` and git-tags `vN`. Send the WhatsApp file for feedback, take notes by timestamp or by name ("2:14 the photo with the hat goes", "put one with Dana instead"; `who.py at` / `who.py photos` find them), make all the changes, release N+1. Never overwrite a version.
7. **Voices from old videos** (optional, references/audio.md). `voice.sh` cuts the moment, builds cleaned variants and a Whisper transcript; the family corrects the subtitles and chooses the variant by ear.
8. **Deliver**: the full file for the screen at the party, the phone file for the family, the WhatsApp file to share. Ask if the opening frame works as a thumbnail.

When the family answers only part of a message, go on with the documented defaults (lessons.md), list each default you chose in NOTES.md, and put them to the family with the next version. The exceptions are the ✋ stops above that say otherwise (who is who).

## Rules learned the hard way (references/lessons.md has the full list)
- **Only flattering, natural photos of the main person.** Check the face crop of every candidate: tidy, natural expression, no odd moment. When in doubt, leave it out. One bad photo spoils the gift.
- Start on the energetic part of the song. A slow, heavy opening reads as a memorial.
- Open on a recent, beautiful photo of the person alone, with their name; then go back to the beginning.
- Vary the rhythm: chapter cards, photos sliding in, full-screen push-ins, small grids, scrapbook pages. Ten polaroids in a row is boring.
- Captions only where they say something real (a line from the family's blessing). No filler, and respect the "no years" kind of rules literally.
- The first frame is the cover thumbnail: design it.
- Old recordings: try cleaning, but keep the original sound with soft fades if the cleaned one sounds artificial. Let the family decide by ear.
- End on the family the user asked for (often the nuclear family photo), with the wider family just before.
