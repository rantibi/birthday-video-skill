# birthday-video: a Claude Code skill for family celebration films

Turn a family's photo archive into a beat-synced film for a parent's 70th birthday, an anniversary or a farewell.
Claude interviews you, tells you what to download, finds the guest of honour across thousands of photos by
face, asks the family who is who and how they are related, puts everything in date order, lets you pick a style, and renders version
after version until the family is happy.

It grew out of one real project: a 70th birthday film for a mother, made with Claude Code over eleven versions
in two days, from a shared Drive folder, phone backups, scanned albums and an old party video with the
grandmother telling a story. This repository is the process and the code from that project, generalised.
**It contains no family material**: no photos, voices, names, faces or music.

## What the skill does
1. **Intake interview**: who, when, which song, length, tone, hard rules (words to avoid, "no years on screen"),
   what opens and what ends the film, who gives feedback.
2. **Gathering**: tries to download the shared links you give it (Dropbox, Google Drive), and exact instructions for Google Drive / Google Photos / phone backup zips / WhatsApp / old videos /
   scanned albums, and where to put each.
3. **Mapping**: a reference face of the main person, a scan of every photo and video (zip archives read in place),
   review sheets that show each candidate's face up close, dates from EXIF, file names or the family's memory,
   strict chronological order.
4. **Who is who**: a numbered sheet of the faces for the family to name, with each person's relation, so
   later notes can be given by name ("a photo with Dana instead", "what is on screen at 1:12").
5. **Style and music**: a menu of looks (polaroids that drop in on the beat, side slides, full-screen push-ins,
   grids, scrapbook pages with drawn doodles, handwritten chapter cards and captions, video clips, a paused-song
   "talk" moment with subtitles) and a beat grid of your song, so every cut lands on a beat.
6. **Render and review loop**: a timeline file, a renderer, three exports per version (1080p for the party
   screen, 720p for phones, ~15 MB for WhatsApp, all with a cover thumbnail), every version kept in
   `versions/vN` and tagged in git, feedback taken by timestamp.
7. **Old voices** (optional): cut a story from an old video, compare the original with cleaned versions, get
   local Whisper subtitles, let the family choose by ear.
8. **Lessons learned**: only flattering, natural photos of the main person; start on the rhythmic part of the
   song; open on a recent photo; break monotony; captions only when they mean something; and more in
   [`references/lessons.md`](birthday-video/references/lessons.md).

Right-to-left captions (Hebrew, Arabic) are supported; the bundled fonts cover Latin and Hebrew.

## Quick start
1. Install the tools and the three Python environments: [SETUP.md](SETUP.md).
2. Link the skill into Claude Code:
   ```bash
   ln -s "$PWD/birthday-video" ~/.claude/skills/birthday-video
   ```
3. Run the synthetic demo once to check everything renders (instructions at the end of SETUP.md).
4. Ask Claude Code: *"I want to make a film for my mother's 70th birthday."*

## Repository layout
```
birthday-video/            the skill (copy or link it into ~/.claude/skills/)
  SKILL.md                 the process Claude follows
  references/              intake, gathering, mapping, people, styles, timeline format, review loop, audio, lessons
  scripts/                 fetch.sh · faces.py · review_sheet.py · prep.py · checks.py · cluster.py · sheet.py
                           who.py · beats.py · build_tl.py · render.py · export.sh · release.sh · voice.sh
                           make_demo.py
  assets/fonts/            Amatic SC + Varela Round (SIL OFL 1.1)
requirements/              one file per Python environment
SETUP.md  CREDITS.md  LICENSE
```

## Privacy and rights
- **Everything runs locally.** Photos, face embeddings, names and voices never leave your computer; the skill
  tells Claude not to upload them anywhere. Keep your project folder out of any public repository.
- **Ask the family.** The people in the photos and recordings should be happy to be in the film, and the
  person celebrated should be the first to see it shown, not the last.
- **Face models are non-commercial.** InsightFace's `buffalo_l` models are for non-commercial research use.
  Personal family use fits; a paid service needs a different license. See [CREDITS.md](CREDITS.md).
- **Music.** Bring a song you have the right to use. Playing it at a private party is one thing; posting the film
  publicly with a commercial song may get it muted or removed.

## Credits
Built on InsightFace, OpenCV, NumPy, Pillow, pillow-heif, librosa, FFmpeg, Demucs, DeepFilterNet,
python-audio-separator, whisper.cpp / Whisper, Amatic SC and Varela Round. Licenses and links: [CREDITS.md](CREDITS.md).

## License
The code and documents in this repository: MIT, see [LICENSE](LICENSE). Bundled fonts: SIL Open Font License 1.1.
Third-party tools and models keep their own licenses.

---

<div dir="rtl">

## בעברית

סקיל עבור Claude Code שהופך ארכיון תמונות משפחתי לסרטון חגיגי שערוך לקצב של שיר: יום הולדת 70 להורה, יום נישואין, פרידה.
Claude מראיין אתכם, מנסה להוריד בעצמו את הקישורים ששלחתם ומסביר מה להוריד ידנית, מוצא את בעל או בעלת השמחה בין אלפי תמונות לפי זיהוי פנים,
מכין דף "מי זה מי" שבו המשפחה כותבת שם וקרבה לכל פנים, כדי שאפשר יהיה לתת הערות לפי שם, מסדר הכול לפי תאריך, מציע סגנונות (פולארואידים שנוחתים על הביט, דפי
אלבום עם ציורים, כיתוב בכתב יד, קטע וידאו ישן שבו סבתא מספרת סיפור) ומרנדר גרסה אחרי גרסה לפי ההערות שלכם.

הכול רץ על המחשב שלכם בלבד. תמונות, פנים, שמות וקולות לא עולים לשום מקום. כיתוב בעברית מימין לשמאל נתמך,
והגופנים המצורפים כוללים עברית.

הסקיל נולד מסרטון אמיתי ליום ההולדת ה70 של אמא, שנבנה עם Claude Code באחת עשרה גרסאות. המאגר הזה מכיל רק את
התהליך והקוד, בלי אף תמונה, שם או קול מהמשפחה.

התקנה: [SETUP.md](SETUP.md). קרדיטים ורישיונות: [CREDITS.md](CREDITS.md).

</div>
