# Timeline format and project.json

## work/project.json
```json
{
  "name": "film",                 // file name prefix of the exports
  "subject": "the person",        // for your notes; not shown
  "song": "../audio/song.wav",
  "start_beat": 0,                // the film starts on this beat of the song
  "flash_beats": [],              // white flash when an item starts on one of these beats
  "kick_every": 2, "kick_offset": 0,  // beats that make the picture pulse
  "seed": 7,                      // random tilts and positions; change it for a different shuffle
  "rtl": false,                   // true for Hebrew / Arabic captions (needs Pillow with libraqm)
  "old_prefixes": ["old_"],       // keys with these prefixes (or no date) get the warm old-photo look
  "scan_patterns": ["scan", "PHOTO"], // file names treated as scans by prep.py (rotation search)
  "font_hand": "...", "font_subs": "...", "pastels": [[255,228,214], ...]   // optional overrides
}
```
JSON does not allow comments: remove them in the real file.

## work/timelineN.txt
One item per line. The first number is the item's length in beats. Words inside an item use `_` for spaces.
The explanations at the right of each example line are for reading only: real lines end after their options.
```
#title Name|Happy 70th birthday         title for the next item; on the first item it is the hero opening
8 img old_018 hero crop=0.18,0,0.82,1  opening photo, cropped to the person (fractions x0,y0,x1,y1)
4 chap How_it_began                    chapter card
4 img old_001                          polaroid (card is the default)
4 img old_002 side                     slides in from the side
4 img old_003 full                     full screen with push
6 grid wed_01,wed_02,wed_03            2 to 6 small polaroids
4 img trip_07 scrap d=plane+heart say=A_sunny_day
4 img fam_12 full say=Sunday_lunch at=0.45,0.92   handwritten line at x,y (fractions)
4 vid ../raw/party/clip.mp4 12.5 crop=400,200,1120,630 dx=-2   clip from 12.5 s, cropped, slow pan
0 talk ../raw/party/clip.mp4 61.0 30.0 crop=400,200,1120,630 sub=talk/story.srt label=A_story audio=talk/src.wav
// comment lines start with //
```
- Paths must not contain spaces (lines are split on spaces): symlink such a file into `work/` under a short name,
  e.g. `ln -s "../raw/party film/clip.mp4" party.mp4`.
- Prepared photos are 2112x1188; `crop=` on `hero` is in fractions of that (x0,y0,x1,y1). For `vid`/`talk`
  clips `crop=x,y,w,h` is in the clip's own pixels: grab a frame (`ffmpeg -ss 90 -i clip.mp4 -frames:v 1 f.jpg`),
  look at it and read the box.
- `talk` items have length 0 beats: the song stops (1 s fade), the clip plays for its duration with its own sound
  (`audio=` replaces it, e.g. a chosen cleaned or original wav), subtitles from `sub=`, then the song resumes.
- A photo can appear twice (e.g. as the opening hero and again in its chronological place).
- The beat budget: the song gives `last beat − start_beat` beats. A photo takes 2 to 4, a grid 6, a chapter card 4,
  the opening 8. 160 photos at 4 beats will not fit in a 4-minute song: shorten single photos in dense chapters,
  use more grids, or cut picks. `render.py` warns when the timeline runs past the end of the song.
- `scripts/build_tl.py` is a starting builder: copy it to `work/build_tl1.py`, edit its PLAN (opening, chapters,
  talks, ending). It fits the photos to the budget and stops with "cut about N photos" when they cannot fit.
- Keep the timeline in a small Python builder (`build_tlN.py`) when it grows: chapters as lists, easy to reorder,
  and comments with the feedback each change answers.

## Rendering
```
python $BV/render.py timeline3.txt test.mp4      # prints item count and length, then one line per item
bash $BV/release.sh 3 "what changed"              # render + export + save in versions/v3 + git tag v3
```
Speed: about real time to 2x real time on a laptop CPU (a 4.5 minute film renders in 5 to 10 minutes).
For quick checks write a short timeline with only the part you changed.
