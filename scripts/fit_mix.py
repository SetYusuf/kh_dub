"""Pick takes, fit them to the actor's timing, mix and export.
python fit_mix.py pick <video_dir> <set>    best take per line -> <set>/picked.json, prints lines that need another try
python fit_mix.py mix  <video_dir> <set> <out.mp4>"""
import os, sys, json, re, subprocess, numpy as np, librosa, soundfile as sf
J = lambda p: json.load(open(p, encoding="utf-8")); SR = 48000
CALM = {"sad", "warm", "worried"}


def speech(y, sr, db=33):
    iv = librosa.effects.split(y, top_db=db, frame_length=int(.03 * sr), hop_length=int(.005 * sr))
    return iv[0][0], iv[-1][1], iv


def stretch(y, sr, k):  # k = new length / old length
    if abs(k - 1) < .01 or len(y) < .1 * sr: return y
    import parselmouth
    from parselmouth.praat import call
    return call(parselmouth.Sound(y.astype("float64"), sr), "Lengthen (overlap-add)", 75, 600, float(k)).values[0].astype("float32") if k > 1 else \
        call(parselmouth.Sound(y.astype("float64"), sr), "Change gender", 75, 600, 1.0, 0, 1.0, float(k)).values[0].astype("float32")


def fit(y, sr, l):
    """Align to start/end; line up one inner pause with the actor's; speed change limited to 10 %."""
    a, b, iv = speech(y, sr); y = y[a:b]; T = l["end"] - l["start"]; iv = iv - a; ks = []
    lim = lambda k: float(np.clip(k, .91, 1.10))
    gaps = [(iv[i][1], iv[i + 1][0]) for i in range(len(iv) - 1) if iv[i + 1][0] - iv[i][1] > .06 * sr and iv[i][1] > .2 * sr and len(y) - iv[i + 1][0] > .2 * sr]
    if l["pauses"] and gaps:
        p = max(l["pauses"], key=lambda q: q[1] - q[0]); p = [p[0] - l["start"], p[1] - l["start"]]
        g = min(gaps, key=lambda g: abs((g[0] + g[1]) / 2 / len(y) - (p[0] + p[1]) / 2 / T))
        s1, s2 = y[:g[0]], y[g[1]:]; k1, k2 = lim(p[0] / (len(s1) / sr)), lim((T - p[1]) / (len(s2) / sr))
        s1, s2 = stretch(s1, sr, k1), stretch(s2, sr, k2); gap = T * sr - len(s1) - len(s2)
        if gap > .05 * sr:
            f = int(.008 * sr); s1[-f:] *= np.linspace(1, 0, f); s2[:f] *= np.linspace(0, 1, f)
            return np.concatenate([s1, np.zeros(int(gap), "float32"), s2]), [k1, k2]
    k = lim(T * sr / len(y)); return stretch(y, sr, k), [k]


if __name__ == "__main__":
    cmd, vd, st = sys.argv[1:4]; d = f"{vd}/{st}"; S = J(d + "/script.json"); L = S["lines"]
    if cmd == "pick":
        it = J(d + "/items.json"); out, bad = [], []
        bank = J(vd + "/refs/bank.json")
        for l in L:
            c = [x for x in it if x["id"] == l["id"]]; R = []
            med = np.median([x["f0"] for x in it if any(q["id"] == x["id"] and q["speaker"] == l["speaker"] for q in L)])
            for x in c:
                y, sr = librosa.load(x["p"], sr=None); y2, ks = fit(y, sr, l); e = len(y2) / sr - (l["end"] - l["start"])
                want = {"low": .5, "medium": .58, "high": .72}[l["strength"]] if l["emotion"] not in CALM else .5
                emo = max(0, want - x["ar"]) if l["emotion"] not in CALM else max(0, x["ar"] - .7)
                drift = max(0, abs(12 * np.log2(x["f0"] / med)) - 5) * .05
                R.append((x["cer"] + emo * 1.2 + max(0, .65 - x["sim"]) * 1.2 + max(0, abs(e) - .05) * 2 + drift, x, ks, e))
            s, x, ks, e = min(R, key=lambda r: r[0]); out.append(dict(x, speaker=l["speaker"], end_err=round(e, 3), speed=[round(k, 2) for k in ks], score=round(s, 2)))
            flag = "" if (x["cer"] <= .4 and abs(e) <= .1 and x["sim"] > .5) else "  <-- retry"
            if flag: bad.append(l["id"])
            print("%3d %-10s %-7s cer %.2f sim %.2f energy %.2f (actor %.2f) end %+.2fs stretch %s%s | %s | %s" % (l["id"], l["speaker"], l["emotion"], x["cer"], x["sim"], x["ar"], l["actor_arousal"], e, out[-1]["speed"], flag, l["km"], x["heard"]))
        json.dump(out, open(d + "/picked.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("retry", bad)
        print("median error %.2f, voice match %.2f, within 0.1 s: %d/%d" % (np.median([o["cer"] for o in out]), np.median([o["sim"] for o in out]), sum(abs(o["end_err"]) <= .1 for o in out), len(out)))
    if cmd == "mix":
        import pyloudnorm as pyln
        P = {p["id"]: p for p in J(d + "/picked.json")}; out = sys.argv[4]; W = vd + "/work"
        mus = librosa.load(W + "/background_music.wav", sr=SR, mono=False)[0]; mus = np.atleast_2d(mus); vo = librosa.load(W + "/voice.wav", sr=SR)[0]
        N = mus.shape[1]; dub = np.zeros(N, "float32"); act = np.zeros(N, "float32"); m = pyln.Meter(SR, block_size=.4); srt = []
        def loud(y): 
            y = np.pad(y, (0, max(0, int(.45 * SR) - len(y)))); v = m.integrated_loudness(y); return v if np.isfinite(v) else -25
        ref = {s: np.median([loud(vo[int(l["start"] * SR):int(l["end"] * SR)]) for l in L if l["speaker"] == s]) for s in {l["speaker"] for l in L}}
        for l in L:
            y, sr = librosa.load(P[l["id"]]["p"], sr=None); y = fit(y, sr, l)[0]; y = librosa.resample(y, orig_sr=sr, target_sr=SR, res_type="soxr_vhq")
            y = pyln.normalize.loudness(y, loud(y), 0) if False else y * 10 ** ((-18 + float(np.clip(loud(vo[int(l["start"] * SR):int(l["end"] * SR)]) - ref[l["speaker"]], -3, 3)) - loud(y)) / 20)
            y -= y.mean(); f = int(.006 * SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
            a = int(l["start"] * SR); dub[a:a + len(y)] += y; act[a:a + len(y)] = 1; srt.append((l["start"], l["start"] + len(y) / SR, l["km"]))
        hop = 480; e = act[::hop]; g = np.zeros(len(e)); s = 0.
        for i, x in enumerate(e): c = .12 if x > s else .03; s += c * (x - s); g[i] = s
        duck = 10 ** (-5 * np.interp(np.arange(N), np.arange(len(g)) * hop, g) / 20)
        mix = mus * duck * 10 ** (-1 / 20) + dub; mix = np.concatenate([mix[:, int(a * SR):int(b * SR)] for a, b in S["scenes"]], 1).T
        from scipy.signal import resample_poly
        mix = mix * 10 ** ((-14 - m.integrated_loudness(mix)) / 20)  # one fixed gain: no pumping of the background
        for _ in range(3):  # look-ahead limiter on the 4x peak, ceiling -2 dBTP so AAC stays below -1
            pk = np.abs(resample_poly(mix, 4, 1, axis=0)).max(1); pk = pk[:len(pk) // 4 * 4].reshape(-1, 4).max(1); pk = np.pad(pk, (0, len(mix) - len(pk)))
            from scipy.ndimage import minimum_filter1d, uniform_filter1d
            G = np.minimum(1, 10 ** (-2 / 20) / np.maximum(pk, 1e-9)); w = int(.006 * SR); G = uniform_filter1d(minimum_filter1d(G, w), w); mix *= G[:, None]
        sf.write(d + "/mix.wav", mix, SR, subtype="PCM_24")
        src = S.get("video") or f"{vd}/{os.path.basename(vd)}.mp4"; full = bool(S.get("video")) or len(S["scenes"]) == 1 and S["scenes"][0][0] == 0
        if full: v = ["-i", src, "-i", d + "/mix.wav", "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy"]
        else:
            t = "+".join(f"between(t,{a},{b - .001})" for a, b in S["scenes"])
            v = ["-i", src, "-i", d + "/mix.wav", "-filter_complex", f"[0:v]select='{t}',setpts=N/FRAME_RATE/TB[v]", "-map", "[v]", "-map", "1:a:0", "-c:v", "libx264", "-crf", "16", "-preset", "fast"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *v, "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), "-movflags", "+faststart", out], check=True)
        T = lambda t: "%02d:%02d:%02d,%03d" % (t // 3600, t // 60 % 60, t % 60, round(t % 1 * 1000) % 1000)
        off, q = 0, []
        for a, b in S["scenes"]: q += [(s - a + off, e - a + off, k) for s, e, k in srt if a <= s < b]; off += b - a
        open(os.path.splitext(out)[0] + ".srt", "w", encoding="utf-8-sig").write("\n".join(f"{i}\n{T(s)} --> {T(e)}\n{k.replace(',', ' ')}\n" for i, (s, e, k) in enumerate(q, 1))); print("wrote", out)
