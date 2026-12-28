"""Stage: score takes.  python score.py items.json   item: {p, km, ref}  adds cer, heard, sim, f0, rng, ar, dom, val"""
import os, sys, json, gc, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, librosa, torch
from judges import ASR, Emotion, cer
from seedvc_lib import load_campplus, campplus_embed


def score(items, cache=None):
    ys = [librosa.load(r["p"], sr=16000)[0] for r in items]
    asr = ASR()
    for r, h in zip(items, asr(ys)): r["heard"] = h; r["cer"] = round(cer(r["km"], h), 3)
    del asr; gc.collect(); torch.cuda.empty_cache()
    e = Emotion()
    for r, y in zip(items, ys): r["ar"], r["dom"], r["val"] = [round(float(x), 3) for x in e(y)]
    del e; gc.collect(); torch.cuda.empty_cache()
    cm = load_campplus(); emb = lambda y: campplus_embed(cm, y); R = {}
    for r, y in zip(items, ys):
        if r["ref"] not in R: R[r["ref"]] = emb(librosa.load(r["ref"], sr=16000)[0])
        r["sim"] = round(float(emb(y) @ R[r["ref"]]), 3)
        f = librosa.yin(y, fmin=70, fmax=600, sr=16000); a = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0][:len(f)]
        f = f[:len(a)][a > a.max() * .15]; s = 12 * np.log2(f); r["f0"] = round(float(np.median(f)), 0); r["rng"] = round(float(np.percentile(s, 90) - np.percentile(s, 10)), 1)
    return items


if __name__ == "__main__":
    t0 = time.time(); it = json.load(open(sys.argv[1], encoding="utf-8")); new = [x for x in it if "cer" not in x]
    if new: score(new)
    json.dump(it, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in new: print("%-22s cer %.2f sim %.2f ar %.2f dom %.2f val %.2f f0 %3.0f rng %4.1f | %s" % (os.path.basename(r["p"])[:-4], r["cer"], r["sim"], r["ar"], r["dom"], r["val"], r["f0"], r["rng"], r["heard"][:90]))
    print("scored in %.0fs" % (time.time() - t0))
