"""How surely a multilingual recogniser hears a voice as Khmer (0-1). Same words in each group make it a fair accent comparison.
python scripts/accent.py name=glob [name=glob ...]"""
import os, sys, glob, numpy as np, torch
os.environ["HF_HUB_OFFLINE"] = "1"; lib = os.path.join(os.path.dirname(torch.__file__), "lib"); os.add_dll_directory(lib); os.environ["PATH"] = lib + os.pathsep + os.environ["PATH"]
from faster_whisper import WhisperModel; from faster_whisper.audio import decode_audio
m = WhisperModel("medium", device="cuda", compute_type="int8_float16")
for a in sys.argv[1:]:  # lines of one group are joined into clips of about 8 s: single words are too short to judge
    n, g = a.split("="); Y = []
    for p in sum([sorted(glob.glob(x)) for x in g.split(",")], []):
        y = decode_audio(p, sampling_rate=16000); w = np.where(np.abs(y) > .03 * np.abs(y).max())[0]; y = y[w[0]:w[-1]]; Y.append(np.r_[y * .08 / np.sqrt((y ** 2).mean()), np.zeros(4000, "f4")])
    J, c = [], []
    for y in Y * (3 if len(Y) < 4 else 1):
        c.append(y)
        if sum(map(len, c)) > 16000 * 8: J.append(np.concatenate(c)); c = []
    if c and (not J or sum(map(len, c)) > 16000 * 4): J.append(np.concatenate(c))
    R = [dict(m.detect_language(y.astype("f4"))[2]) for y in J]; k = [r.get("km", 0) for r in R]
    print("%-20s heard as Khmer %.2f  (%s) next guess: %s" % (n, np.mean(k), " ".join("%.2f" % x for x in k), " ".join("%s %.2f" % max(((q, v) for q, v in r.items() if q != "km"), key=lambda t: t[1]) for r in R)))
