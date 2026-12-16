#!/usr/bin/env bash
# voice.sh <video> <start_sec> <dur_sec> <outdir> [language=he] [prompt]
#
# Prepares a spoken moment from an old video (a grandparent telling a story, a toast) for a `talk` item:
#   <outdir>/src.wav        the original sound of the clip, untouched           (variant A, usually the winner)
#   <outdir>/vocals.wav     Demucs htdemucs_ft voice stem (music/room removed)   (variant B)   [needs env 3]
#   <outdir>/clean.wav      BS-Roformer voice + DeepFilterNet + gate             (variant C)   [needs env 3]
#   <outdir>/src.srt        Whisper transcript as subtitles (needs whisper-cli + a ggml model)
# Then: render a short comparison clip of each variant, let the family listen on a phone, and pick.
# In our project every cleaned version sounded strange or kept a hiss; the original with soft fades won.
#
# Env: BV_CLEAN_PY=<python of the audio-cleaning env>  WHISPER_MODEL=<path to ggml-large-v3-turbo.bin>
set -euo pipefail
VID=$1; SS=$2; DUR=$3; OUT=$4; LANG_=${5:-he}; PROMPT=${6:-}
mkdir -p "$OUT"
ffmpeg -y -v error -ss "$SS" -t "$DUR" -i "$VID" -vn -ac 2 -ar 44100 "$OUT/src.wav"
echo "A: $OUT/src.wav"

if [ -n "${BV_CLEAN_PY:-}" ]; then
  BIN=$(dirname "$BV_CLEAN_PY")
  MODELS=${BV_MODEL_DIR:-$HOME/.cache/audio-separator}   # downloaded once, reused
  # each variant may fail on its own (see the logs); the others still get built
  if "$BV_CLEAN_PY" -m demucs -d cpu --two-stems=vocals -n htdemucs_ft -o "$OUT/sep" "$OUT/src.wav" > "$OUT/demucs.log" 2>&1; then
    cp "$OUT/sep/htdemucs_ft/src/vocals.wav" "$OUT/vocals.wav" && echo "B: $OUT/vocals.wav"
  else echo "B failed: see $OUT/demucs.log"; fi
  # BS-Roformer works on 8 s chunks: give it a clip of at least ~10 s
  if "$BIN/audio-separator" "$OUT/src.wav" -m model_bs_roformer_ep_317_sdr_12.9755.ckpt --model_file_dir "$MODELS" \
       --output_dir "$OUT/rof" --single_stem Vocals > "$OUT/rof.log" 2>&1 \
     && R=$(ls "$OUT"/rof/*Vocals*.* | head -1) \
     && ffmpeg -y -v error -i "$R" -ac 1 -ar 48000 "$OUT/rof/r48.wav" \
     && "$BIN/deepFilter" --pf -o "$OUT/rof" "$OUT/rof/r48.wav" > "$OUT/df.log" 2>&1 \
     && ffmpeg -y -v error -i "$OUT/rof/r48_DeepFilterNet3_pf.wav" \
          -af "highpass=f=90,lowpass=f=9000,agate=threshold=0.02:ratio=4:attack=5:release=180:range=0.08,dynaudnorm=f=200:g=11,volume=1.4" \
          "$OUT/clean.wav"; then
    echo "C: $OUT/clean.wav"
  else echo "C failed: see $OUT/rof.log and $OUT/df.log"; fi
else
  echo "(set BV_CLEAN_PY to also build the cleaned variants B and C)"
fi

# old recordings often peak at 0 dB and click when the talk starts: bring every variant's peak down to -1 dB
for F in src vocals clean; do
  [ -f "$OUT/$F.wav" ] || continue
  PK=$(ffmpeg -v info -i "$OUT/$F.wav" -af volumedetect -f null - 2>&1 | sed -n 's/.*max_volume: \(-*[0-9.]*\) dB.*/\1/p')
  if [ -n "$PK" ] && python3 -c "import sys; sys.exit(0 if float('$PK') > -1 else 1)"; then
    G=$(python3 -c "print(round(-1 - float('$PK'), 2))")
    ffmpeg -y -v error -i "$OUT/$F.wav" -af "volume=${G}dB" "$OUT/$F.tmp.wav" && mv "$OUT/$F.tmp.wav" "$OUT/$F.wav"
    echo "$F.wav: peak $PK dB -> -1 dB"
  fi
done

if command -v whisper-cli >/dev/null && [ -n "${WHISPER_MODEL:-}" ]; then
  ffmpeg -y -v error -i "$OUT/src.wav" -ar 16000 -ac 1 "$OUT/w16.wav"
  # A prompt with the names and words you expect improves old, noisy speech a lot.
  whisper-cli -m "$WHISPER_MODEL" -l "$LANG_" -ml 42 -sow ${PROMPT:+--prompt "$PROMPT"} -f "$OUT/w16.wav" -osrt -of "$OUT/src" > "$OUT/whisper.log" 2>&1
  echo "subtitles: $OUT/src.srt  (have a family member correct it: old recordings are hard for any model)"
else
  echo "(install whisper-cli and set WHISPER_MODEL to get subtitles)"
fi
