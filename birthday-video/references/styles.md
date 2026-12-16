# Step 5: Style and music

## The style menu
Show this list (in the user's language), then render short samples of 2 to 4 combinations on their real photos
(a 20 to 30 second timeline with the same photos in each, so only the style differs). Let them choose by watching.

| Item | What it looks like | Good for |
|---|---|---|
| `card` (polaroid) | A white-framed photo drops in on the beat with a small swing, slight tilt, soft shadow; previous cards stay piled behind it | The backbone; most photos |
| `side` | The polaroid slides in from the side with a back-ease and settles | Breaking a run of cards |
| `full` | Full-screen photo, the new one pushes the previous one off, slow 6% push-in and a pulse on the kick | Strong landscape photos, big moments |
| `hero` | Big polaroid on the left, large handwritten title on the right | The opening (name + a short line), or a chapter peak |
| `grid` | 2 to 6 small polaroids pop in one per half-beat or beat | Groups of grandchildren, a party, a holiday |
| `scrap` | A scrapbook page: paper texture, the photo taped on, doodles drawn on (heart, plane, star, sun, squiggle) | Trips, hobbies, playful moments |
| `chap` | A paper sheet pushes in, a word is written on in handwriting, with an underline and a heart | Chapter titles ("How it began", "The wedding", "Grandma") |
| `say=` | A handwritten line written on over the photo | Short lines from the family's blessing |
| `vid` | A video clip in a polaroid frame, song continues | A few seconds of movement from an old event |
| `talk` | The song pauses, a clip plays with its own sound, subtitles at the bottom, a label at the top | A grandparent's story, one toast |
| flash | A white flash on chosen beats (`flash_beats`) | Section changes in the song |
| light leak | Warm moving light over old / undated photos | Automatically on old photos |

Fonts: Amatic SC (handwriting, Latin + Hebrew) and Varela Round (subtitles, Latin + Hebrew). For other scripts,
set `font_hand` / `font_subs` in project.json to fonts that cover them. Set `"rtl": true` for Hebrew / Arabic.

Ideas the user may ask for that we tried and dropped: year counters and year chapter cards (the family did not want
years on screen); a caption on every photo (felt generic); an all-scrapbook film (too busy; best for one chapter).

## The music
```
ffmpeg -i song.mp3 -ar 44100 ../audio/song.wav
python $BV/beats.py ../audio/song.wav        # -> beats.json, prints the energy bars and section starts
```
Decide with the user, writing the decisions in project.json:
- `start_beat`: where the film begins. Choose the first beat of the rhythmic part (look at the energy bars).
  If the song has a slow intro, start after it; the film then ends when the song does, or fades out earlier.
- `flash_beats`: 2 to 5 section starts (from the section list) where a white flash marks a new part.
  The flash shows only on a photo item (`img`, `grid`), never on a chapter card or a talk: land a full-screen
  photo on each flash beat and put the chapter card just before it.
- `kick_every` / `kick_offset`: which beats make the picture pulse (2 / 0 = every other beat, the usual kick).
- Chapter landings: plan chapters so a `chap` card starts on a section start. Count beats: the timeline's
  durations are in beats, so the running total tells where each item lands (the renderer prints it).

Rough budget: film length in beats = (song end − start time) / beat length. At 112 bpm a 4 minute film is about
450 beats: e.g. 120 photos at 2 to 4 beats, 8 grids at 6, 5 chapter cards at 4.
