"""Measure every original line: arousal/dominance/valence, pitch, level, pauses -> work/actor.json
python actor_emotion.py <video_dir> [start-end,start-end]   (seconds; default all)"""
import sys, os, json, numpy as np, librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from judges import Emotion
W = os.path.join(sys.argv[1], "work"); e = Emotion()
R = [tuple(map(float, r.split("-"))) for r in sys.argv[2].split(",")] if len(sys.argv) > 2 else None
v = librosa.load(os.path.join(W, "voice16k.wav"), sr=16000)[0]; out = []
for l in json.load(open(os.path.join(W, "script.json"), encoding="utf-8"))["lines"]:
    if R and not any(a <= l["start"] < b for a, b in R): continue
    y = v[int(l["start"] * 16000):int(l["end"] * 16000)]
    a, d, va = [float(x) for x in e(y)]
    f = librosa.yin(y, fmin=70, fmax=600, sr=16000); r = librosa.feature.rms(y=y, frame_length=640, hop_length=160)[0]
    iv = librosa.effects.split(y, top_db=28, frame_length=640, hop_length=160) / 16000
    out.append(dict(id=l["id"], arousal=a, dominance=d, valence=va, f0=float(np.median(f[:len(r)])), db=float(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-6)),
                    on=round(float(iv[0][0]), 2), off=round(float(iv[-1][1]), 2), pauses=[[round(float(p[1]), 2), round(float(q[0]), 2)] for p, q in zip(iv, iv[1:]) if q[0] - p[1] > .15]))
    print("%3d %6.1f %-11s A%.2f D%.2f V%.2f f0 %3.0f %5.1fdB %s %s" % (l["id"], l["start"], l["speaker"], a, d, va, out[-1]["f0"], out[-1]["db"], out[-1]["pauses"], l["zh"]), flush=True)
json.dump(out, open(os.path.join(W, "actor.json"), "w"), indent=1)
