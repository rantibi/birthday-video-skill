"""beats.py <song.wav> [out=beats.json]

Song analysis for planning the film:
  * tempo and the beat grid (every cut lands on a beat)
  * an energy bar every 2 s: find where the rhythmic part starts (a good opening beat) and the quiet parts
  * ~14 structural sections (verse / chorus boundaries) as beat numbers, to land chapters on them
Writes {"duration", "tempo", "beats": [...seconds], "sections": [{"beat", "time"}]}.
Convert mp3 first:  ffmpeg -i song.mp3 -ar 44100 song.wav
"""
import sys, json
import numpy as np, librosa

if len(sys.argv) < 2:
    sys.exit(__doc__)
out = sys.argv[2] if len(sys.argv) > 2 else "beats.json"
y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
dur = len(y) / sr
tempo, bf = librosa.beat.beat_track(y=y, sr=sr)
beats = librosa.frames_to_time(bf, sr=sr)
tempo = float(np.atleast_1d(tempo)[0])
print(f"duration {dur:.1f}s  tempo {tempo:.1f} bpm  {len(beats)} beats  (one beat = {60 / tempo:.3f}s)")

rms = librosa.feature.rms(y=y)[0]
t = librosa.times_like(rms, sr=sr)
print("\n  time  beat  energy")
for s in np.arange(0, dur, 2.0):
    m = (t >= s) & (t < s + 2)
    e = rms[m].mean() if m.any() else 0
    b = int(np.searchsorted(beats, s))
    print(f"{s:6.1f} {b:5d}  {'#' * int(e / rms.max() * 40)}")

C = librosa.feature.chroma_cqt(y=y, sr=sr)
M = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
F = np.vstack([librosa.util.normalize(C, axis=1), librosa.util.normalize(M, axis=1)])
Fs = librosa.util.sync(F, bf)
bounds = librosa.segment.agglomerative(Fs, min(14, Fs.shape[1]))
sections = [{"beat": int(i), "time": round(float(beats[i]), 2)} for i in bounds if i < len(beats)]
print("\nsection starts (beat @ seconds):", ", ".join(f"{s['beat']}@{s['time']}" for s in sections))
json.dump({"duration": dur, "tempo": tempo, "beats": beats.tolist(), "sections": sections}, open(out, "w"))
print("wrote", out)
