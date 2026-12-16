# Voices from old videos

A 20 to 40 second moment of a grandparent telling a story can be the heart of the film. Ask the family which
moment; play it for them before building anything. Avoid speeches that only made sense at the original event
(an old birthday blessing for a younger age sounds odd now).

## Cut, clean, transcribe
```
bash $BV/voice.sh ../raw/party/film.mp4 79 34 talk/story he "a few words and names you expect to hear"
```
Builds, side by side:
- **A, original**: the clip's own sound. Gets a gentle highpass and level in the renderer, plus fades.
- **B, Demucs** (`htdemucs_ft`, two stems): removes background music. Works well on modern recordings.
- **C, BS-Roformer + DeepFilterNet + gate**: strongest separation and denoise.

Make a 30 second comparison for each (the clip with each audio) and let the family listen on a phone, the way
the guests will hear it. Record the choice in NOTES.md and point the `talk` item's `audio=` at it.

What we learned: on a ten-year-old party video with music under the voice, every cleaned version either
sounded robotic or kept a hiss, and listeners noticed the processing more than the noise. The original with a soft
fade in and out, and the film's song paused, sounded the most natural. Cleaning tools cannot restore what the
recording never captured.

## Subtitles
`voice.sh` runs whisper.cpp (`whisper-cli`, model `ggml-large-v3-turbo.bin`) to an `.srt`. On old, noisy
speech the transcript needs a human: send it to the family, or let them type what they hear. Short lines
(`-ml 42`), no more than two lines on screen. The renderer shows them with the round font at the bottom.

## Environments
Demucs, audio-separator and DeepFilterNet run in the separate **clean** environment (tested on Python 3.11 with
torch 2.5.1). Set `BV_CLEAN_PY` to that environment's python. The first runs download the Demucs models and the
BS-Roformer checkpoint (610 MB, kept in `~/.cache/audio-separator`). BS-Roformer needs a clip of at least ~10 s.
