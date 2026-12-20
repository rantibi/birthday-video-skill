# Credits and licenses

This skill is glue around excellent open tools and models. Each keeps its own license; installing them is your
responsibility, and **the licenses of the models matter as much as those of the code**. Licenses were checked
in December 2026 on the pages linked below; check again before any commercial use.

## Faces, photos and rendering (environment 1)

| Tool | Used for | License | Link |
|---|---|---|---|
| InsightFace (library) | face detection and recognition | MIT (code) | https://github.com/deepinsight/insightface |
| InsightFace `buffalo_l` models | the face detector + ArcFace recognizer the scripts download on first run | **Non-commercial research use only.** The project asks commercial users to contact it for licensing. | https://github.com/deepinsight/insightface/tree/master/python-package |
| ONNX Runtime | runs the InsightFace models | MIT | https://github.com/microsoft/onnxruntime |
| OpenCV (`opencv-python-headless`) | image warping, compositing, drawing | Apache-2.0 | https://github.com/opencv/opencv |
| NumPy | all frame maths | BSD-3-Clause | https://github.com/numpy/numpy |
| Pillow | image loading, text rendering (with libraqm for right-to-left text) | MIT-CMU | https://github.com/python-pillow/Pillow |
| pillow-heif | iPhone HEIC photos | BSD-3-Clause (bundles libheif, which has its own license) | https://github.com/bigcat88/pillow_heif |
| FFmpeg | decoding clips, encoding the film, audio mixing, exports | LGPL-2.1-or-later; builds with `--enable-gpl` (e.g. with libx264, as Homebrew's) are GPL-2.0-or-later | https://ffmpeg.org/legal.html |

> ⚠️ **The face models are not free for commercial use.** Making a film for your own family is the kind of
> personal, non-commercial use this skill is built for. If you want to offer this as a paid service, you need
> a commercial license from InsightFace or a different face model.

## Music analysis (environment 2)

| Tool | Used for | License | Link |
|---|---|---|---|
| librosa | beat tracking, energy, section boundaries | ISC | https://github.com/librosa/librosa |
| soundfile | audio I/O for librosa | BSD-3-Clause | https://github.com/bastibe/python-soundfile |

## Old voices (environment 3, optional)
These were evaluated on the original project. In the end the family chose the original recording with fades,
but the tools are part of the workflow for comparing.

| Tool | Used for | License | Link |
|---|---|---|---|
| Demucs (Meta AI Research), model `htdemucs_ft` | separating voice from music | MIT (repository archived in 2025) | https://github.com/facebookresearch/demucs |
| DeepFilterNet 3 | speech denoising | MIT OR Apache-2.0 (dual) | https://github.com/Rikorose/DeepFilterNet |
| python-audio-separator | runs UVR community separation models | MIT | https://github.com/nomadkaraoke/python-audio-separator |
| BS-Roformer checkpoint `model_bs_roformer_ep_317_sdr_12.9755` (trained by viperx, distributed with the UVR community model set) | vocal separation | **No explicit license found** for the weights. Ultimate Vocal Remover's code is MIT and asks for credit to UVR and its developers. Treat as personal use only. | https://github.com/TRvlvr/model_repo/releases · https://github.com/Anjok07/ultimatevocalremovergui |
| PyTorch | runs Demucs / DeepFilterNet | BSD-3-Clause | https://github.com/pytorch/pytorch |

## Transcripts

| Tool | Used for | License | Link |
|---|---|---|---|
| whisper.cpp (`whisper-cli`) | speech to subtitles, locally | MIT | https://github.com/ggml-org/whisper.cpp |
| OpenAI Whisper `large-v3-turbo` weights (ggml conversion) | the speech model | MIT (code and weights) | https://github.com/openai/whisper |
| gdown (optional) | downloading shared Google Drive links in `fetch.sh` | MIT | https://github.com/wkentaro/gdown |

## Fonts (bundled in `birthday-video/assets/fonts/`, unmodified)

| Font | Used for | License | Link |
|---|---|---|---|
| Amatic SC Bold | handwritten titles, captions, chapter words (Latin + Hebrew) | SIL Open Font License 1.1 (`amaticsc-OFL.txt`) | https://github.com/google/fonts/tree/main/ofl/amaticsc |
| Varela Round | subtitles and labels (Latin + Hebrew) | SIL Open Font License 1.1 (`varelaround-OFL.txt`), Reserved Font Names "Varela" and "Varela Round" | https://github.com/google/fonts/tree/main/ofl/varelaround |

## Design
The visual styles (polaroids, handwritten captions, scrapbook pages, light leaks) are inspired by common
photo-slideshow templates. All graphics are drawn by the scripts here.

## Made with
Claude Code (Anthropic) wrote and ran the scripts in conversation with the family, over eleven versions of the film.

## Not included, on purpose
- **No music.** Use a song you have the rights to play at your event. Posting the film publicly with a
  commercial song may be blocked or muted by the platform.
- **No family photos, videos, voices, names or face data.** The demo creates coloured placeholders.
