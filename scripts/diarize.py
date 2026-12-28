"""Label speakers for each transcript segment with CAM++ embeddings + clustering, plus pitch.
(pyannote needs a gated Hugging Face token, so this is the token-free fallback.)

python diarize.py <voice.wav> <transcript.json> <out.json> [threshold=0.5]
"""
import sys, os, json
import numpy as np, librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seedvc_lib import load_campplus, campplus_embed
from scipy.cluster.hierarchy import linkage, fcluster

wav, tj, out = sys.argv[1:4]
thr = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
y, sr = librosa.load(wav, sr=16000)
segs = json.load(open(tj, encoding="utf-8"))["segments"]
model = load_campplus()
embs, keep = [], []
for i, s in enumerate(segs):
    a = y[int(s["start"] * sr): int(s["end"] * sr)]
    f0, vf, _ = librosa.pyin(a, fmin=60, fmax=500, sr=sr, frame_length=1024) if len(a) > 2048 else (None, None, None)
    s["f0"] = float(np.nanmedian(f0[vf])) if f0 is not None and vf.any() else None
    if len(a) >= sr * 0.8:
        embs.append(campplus_embed(model, a)); keep.append(i)
E = np.array(embs)
lab = fcluster(linkage(E, "average", metric="cosine"), t=thr, criterion="distance")
cent = {l: E[lab == l].mean(0) for l in set(lab)}
for i, l in zip(keep, lab):
    segs[i]["spk"] = f"S{l}"
for i, s in enumerate(segs):  # short segments: nearest centroid
    if "spk" not in s:
        a = y[int(s["start"] * sr): int(s["end"] * sr)]
        if len(a) < 1600:
            s["spk"] = "S?"; continue
        e = campplus_embed(model, np.pad(a, (0, max(0, 12800 - len(a)))))
        s["spk"] = "S%d" % max(cent, key=lambda l: float(e @ cent[l]))
summ = {}
for s in segs:
    d = summ.setdefault(s["spk"], {"n": 0, "sec": 0.0, "f0": []})
    d["n"] += 1; d["sec"] += s["end"] - s["start"]
    if s["f0"]: d["f0"].append(s["f0"])
for k, d in sorted(summ.items(), key=lambda x: -x[1]["sec"]):
    print(k, "lines", d["n"], "sec", round(d["sec"], 1), "median F0", round(float(np.median(d["f0"])), 1) if d["f0"] else None)
json.dump({"segments": segs}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for s in segs:
    print(f'{s["start"]:7.2f}-{s["end"]:7.2f} {s["spk"]:4} f0={s["f0"] and round(s["f0"])} {s["text"]}')
