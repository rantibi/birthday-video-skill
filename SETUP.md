# Setup

**Minimum to start:** link the skill (see "Install the skill" below) and create the `bv-face` environment.
`bv-audio` is needed at the style and music step, `bv-clean` only for old voices. Claude can install them for you.

Tested on macOS (Apple Silicon) with Homebrew. Linux works the same with your package manager.
Everything runs on the CPU; no GPU or cloud service is needed.

## System tools
```bash
brew install ffmpeg libraqm uv
brew install whisper-cpp          # optional: subtitles for old recordings
```
- `ffmpeg` (with libx264) renders and exports.
- `libraqm` lets Pillow shape right-to-left text (Hebrew, Arabic). Recent Pillow wheels already include it; check below.
- `uv` creates the Python environments quickly (plain `python -m venv` + `pip` works too).

## Three Python environments
They are kept separate so a heavy or fragile install never breaks the others: the face/render stack needs no
PyTorch at all, and the audio-cleaning tools were tested together only on Python 3.11 with torch 2.5.1
(DeepFilterNet 0.5.6 is pinned to older releases), so that combination is what requirements/audio-clean.txt pins.

```bash
git clone https://github.com/rantibi/birthday-video-skill.git ~/projects/birthday-video-skill
cd ~/projects/birthday-video-skill
uv venv -p 3.13 ~/.venvs/bv-face   && uv pip install --python ~/.venvs/bv-face/bin/python  -r requirements/face-render.txt
uv venv -p 3.13 ~/.venvs/bv-audio  && uv pip install --python ~/.venvs/bv-audio/bin/python -r requirements/audio-analysis.txt
# optional, only for cleaning old voices:
uv venv -p 3.11 ~/.venvs/bv-clean  && uv pip install --python ~/.venvs/bv-clean/bin/python -r requirements/audio-clean.txt
```

| Environment | For | Main packages |
|---|---|---|
| `bv-face` | faces.py, review_sheet.py, prep.py, checks.py, cluster.py, sheet.py, build_tl.py, render.py, make_demo.py | insightface, onnxruntime, opencv, numpy, Pillow, pillow-heif |
| `bv-audio` | beats.py | librosa |
| `bv-clean` (optional) | voice.sh (`BV_CLEAN_PY=~/.venvs/bv-clean/bin/python`) | demucs, audio-separator, DeepFilterNet, torch 2.5 |

`who.py` and `fetch.sh` need only the system python3. To let Claude download shared Google Drive links:
```bash
uv tool install gdown
```

Check right-to-left support:
```bash
~/.venvs/bv-face/bin/python -c "from PIL import features; print(features.check('raqm'))"
```
`True` is needed only if your captions are Hebrew / Arabic (`"rtl": true` in project.json).

Optional Whisper model for subtitles (1.6 GB):
```bash
mkdir -p ~/models/whisper && curl -L -o ~/models/whisper/ggml-large-v3-turbo.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
```

The first face command downloads InsightFace's `buffalo_l` models (a 275 MB zip, 325 MB unpacked) to `~/.insightface/models/`.
Read their license in CREDITS.md.

## Install the skill in Claude Code
```bash
mkdir -p ~/.claude/skills
ln -s ~/projects/birthday-video-skill/birthday-video ~/.claude/skills/birthday-video
```
Then in Claude Code: "I want to make a video for my dad's 70th birthday". The skill loads and starts with the interview.
Tell Claude where your environments are (e.g. "face env is ~/.venvs/bv-face").

## Test the installation with the synthetic demo
No real photos needed: coloured placeholders, a generated 120 bpm track, a test-pattern clip.
```bash
BV=~/projects/birthday-video-skill/birthday-video/scripts
~/.venvs/bv-face/bin/python $BV/make_demo.py ~/bv-demo          # add --hebrew for right-to-left captions
cd ~/bv-demo/work
~/.venvs/bv-audio/bin/python $BV/beats.py ../audio/song.wav
~/.venvs/bv-face/bin/python $BV/prep.py picks.tsv
BV_PY=~/.venvs/bv-face/bin/python bash $BV/release.sh 1 "first demo"   # render + 3 exports + versions/v1 + git tag
```
The placeholders have no faces, so this checks every step except face matching itself
(the scripts take their no-face path). Test face matching on your own photos.
