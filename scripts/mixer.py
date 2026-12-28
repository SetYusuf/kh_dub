"""Timing and mixing. Voices are treated on their own (clean-up, level, tone) and laid over the separate music/effects track."""
from concurrent.futures import ProcessPoolExecutor; from concurrent.futures.process import BrokenProcessPool
import tone, os, subprocess, numpy as np, soundfile as sf, parselmouth, pyloudnorm as pyln
from parselmouth.praat import call
from scipy.signal import resample_poly, butter, sosfilt, sosfiltfilt
from profile_pc import profile, slim
from scipy.ndimage import minimum_filter1d, uniform_filter1d
SR = 48000; RATE = 16.5  # comfortable Khmer speed, written characters per second


def plan_time(L, S, slow=1.07):
    """Room for each line: the actor's time, then the silence after it (up to 0.35 s), then slowing the picture there by at most 7 %."""
    L.sort(key=lambda l: l["start"]); ends = [b for a, b in S["scenes"]]
    for i, l in enumerate(L):
        T = l["end"] - l["start"]; need = len(l["km"].replace(" ", "").replace(",", "")) / RATE; nxt = min([L[i + 1]["start"]] if i + 1 < len(L) else [1e9] + ends); nxt = min([nxt] + [e for e in ends if e > l["start"]])
        ext = float(np.clip(min(need - T, nxt - l["end"] - .08), 0, .35)); rest = need - T - ext; k = float(np.clip(1 + rest / (T + ext), 1, slow)) if rest > .06 and S.get("allow_slow", True) else 1.
        l["slot"], l["ext"], l["k"] = T, ext, k; l["room"] = float(np.clip(nxt - l["end"] - .08, 0, .35)); l["dur"] = (T + ext) * k



def refit(l, sec, slow=1.07, allow=True):
    """The voice is made: give it the time it really takes. First the silence after the line, then a picture slow-down nobody notices."""
    if l.get("sync"): l["ext"] = 0.; l["k"] = 1.; l["dur"] = l["slot"]; return  # the voice stops when the mouth stops
    T = l["slot"]; want = sec / 1.08; l["ext"] = float(np.clip(want - T, 0, l["room"])); rest = want - T - l["ext"]; l["k"] = float(np.clip(1 + rest / (T + l["ext"]), 1, slow)) if allow and rest > .03 else 1.; l["dur"] = (T + l["ext"]) * l["k"]


def speech(y, sr):
    r = np.sqrt(np.convolve(y ** 2, np.ones(int(.02 * sr)) / int(.02 * sr), "same")); w = np.where(r > r.max() * .03)[0]; return max(0, w[0] - int(.01 * sr)), min(len(y), w[-1] + int(.02 * sr)), r


def stretch(y, sr, k):
    if abs(k - 1) < .025 or len(y) < .12 * sr: return y
    # rubberband keeps the human irregularities; the old tool (Praat) smoothed every line it touched and made it sound like a machine
    z = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"rubberband=tempo={1 / float(k):.5f}:formant=preserved:window=long", "-f", "f32le", "-"], input=np.asarray(y, "f4").tobytes(), capture_output=True, check=True).stdout, "f4"); n = int(round(len(y) * float(k)))
    return np.pad(z, (0, max(0, n - len(z))))[:n]


def fit(y, sr, l):
    a, b, r = speech(y, sr); y = y[a:b]; r = r[a:b]; T = l["dur"]; lim = lambda k: float(np.clip(k, .91, 1.10))
    if l.get("pauses"):
        p = max(l["pauses"], key=lambda q: q[1] - q[0]); s = T / l["slot"]; p = [(q - l["start"]) * s for q in p]; q = r < r.max() * .05; e = np.flatnonzero(np.diff(np.r_[0, q.astype(int), 0])); g = [(i, j) for i, j in zip(e[::2], e[1::2]) if j - i > .05 * sr and i > .2 * sr and len(y) - j > .2 * sr]
        if g:
            i, j = min(g, key=lambda g: abs(sum(g) / 2 / len(y) - sum(p) / 2 / T)); u, v = stretch(y[:i], sr, lim(p[0] / (i / sr))), stretch(y[j:], sr, lim((T - p[1]) / ((len(y) - j) / sr))); gap = int(T * sr) - len(u) - len(v)
            if gap > .05 * sr:
                f = int(.008 * sr); u = u.copy(); v = v.copy(); u[-f:] *= np.linspace(1, 0, f); v[:f] *= np.linspace(0, 1, f); return np.concatenate([u, np.zeros(gap, "f4"), v])
    return stretch(y, sr, lim(T * sr / len(y)))


def polish(y, m):  # close, clean voice: rumble out, even level, silence between words
    y = sosfilt(butter(3, 80, "hp", fs=SR, output="sos"), y);
    e = np.sqrt(uniform_filter1d(y ** 2, int(.03 * SR)) + 1e-9); t = np.sqrt((y[e > e.max() * .1] ** 2).mean()); g = np.where(e > t, (e / t) ** -.2, 1.); y = y * uniform_filter1d(g, int(.01 * SR))
    gate = uniform_filter1d((e > e.max() * .005).astype("f8"), int(.04 * SR)); return y * (.15 + .85 * gate)  # breaths stay: without them a voice sounds like a machine


def loud(y, sr=SR):
    m = pyln.Meter(sr, block_size=.4); y = np.pad(y, (0, max(0, int(.45 * sr) - len(y)))); v = m.integrated_loudness(y); return v if np.isfinite(v) else -30


def one(a):  # one line: length, tone, level (runs in a helper process)
    p, l, tc, gain = a; y, sr = sf.read(p, dtype="float32"); y = fit(y if l.get("take") and not l.get("tone") else tone.apply(y, sr, tc), sr, l)  # approved takes keep their sound
    if l.get("studio"): import studio; y, l["studio"] = studio.clean(y, sr, l["studio"] == "man"); print("studio line %s: voice %s, pauses %s" % (l["id"], *("%s -> %s dB" % l["studio"][k] for k in ("clear", "hush"))), flush=True)  # hiss and wind out
    y = polish(resample_poly(y, SR // sr, 1) if SR % sr == 0 else y, None)
    y = y * 10 ** ((-18 + l["a_db"] * .6 + gain - loud(y)) / 20); f = int(.005 * SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); return y


def ready(studio_too=True):  # a helper loads its tools before it is needed: the first cleaned line after a restart waited 40 s for them
    if studio_too: import studio; studio.clean(np.sin(np.arange(24000) * .03).astype("f4") * .1, 48000, True)


def crew(L, S):
    """Helpers for the last step, started while the card still makes the voices. Every line is finished on its own, so the sound is the same to the last bit."""
    if len(L) < 6: return None
    n = profile()["mix_helpers"] if len(L) > 40 else 3; ex = ProcessPoolExecutor(n, initializer=ready, initargs=(bool(S.get("clean")),)); slim(lambda: [ex.submit(abs, 0) for _ in range(n)]); return ex


def pieces(scenes, L, size=120.):  # a long movie is mixed in parts, cut where nobody speaks, so it never fills the memory
    out = []
    for a, b in scenes:
        t = a
        while b - t > size * 1.5:
            c = [x for x in np.arange(t + size, min(b - 5, t + size * 1.4), .25) if all(x < l["start"] - .4 or x > l["end"] + l["ext"] + .6 for l in L)]
            if not c: size_ = min(b - 5, t + size * 1.4); c = [x for x in np.arange(size_, b - 5, .25) if all(x < l["start"] - .4 or x > l["end"] + l["ext"] + .6 for l in L)]
            if not c: break
            out.append((t, float(c[0]))); t = float(c[0])
        out.append((t, b))
    return out


def programme(x):  # loudness of the whole film without loading copies of it
    if len(x) < 600 * SR: return pyln.Meter(SR, block_size=.4).integrated_loudness(x)
    p = subprocess.Popen(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]), "-i", "-", "-af", "ebur128=framelog=quiet", "-f", "null", "-"], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for i in range(0, len(x), SR * 30): p.stdin.write(x[i:i + SR * 30].tobytes())
    p.stdin.close(); t = p.stderr.read().decode(errors="replace"); p.wait(); return float(t.rsplit("I:", 1)[1].split("LUFS")[0])


def mix(vd, S, L, P, out, lock, ex=None):
    mu, r = sf.read(vd + "/work/background_music.wav", dtype="float32", always_2d=True); g = np.gcd(r, SR); _ = 0
    for a, b in S.get("original", []):  # laughs, cries, screams without words and background crowds: the film's own sound comes back (user, 2026-12-25)
        i, j = max(0, int(a * r)), min(len(mu), int(b * r)); o, q = sf.read(vd + "/work/orig44k.wav", start=i, stop=j, dtype="float32", always_2d=True); assert q == r, "orig44k.wav and the background need the same rate"
        n = len(o); f = min(int(.03 * r), n // 2); w = np.ones(n, "f4"); w[:f] = np.linspace(0, 1, f); w[n - f:] = np.linspace(1, 0, f); mu[i:i + n] += (o - mu[i:i + n]) * w[:, None]
    ROOM = {}; LEV = {}
    if S.get("mouth", True) and os.path.exists(vd + "/work/voice.wav"):  # the voice comes from the mouth: no ghost of the old actor around it, and the actor's own bit of room behind it (scripts/mouth.py, user 2026-12-26)
        import mouth; vr = sf.info(vd + "/work/voice.wav").samplerate; T = []
        for l in sorted(L, key=lambda l: l["start"]):
            a, e = max(0., l["start"] - .35), max(l["end"], l.get("actor_end", 0)) + .6
            if T and a - T[-1][1] < .5: T[-1][1] = max(e, T[-1][1])
            else: T.append([a, e])
        free = np.ones(len(mu), bool); [free.__setitem__(slice(max(0, int(a * r)), int(b * r)), False) for a, b in S.get("original", [])]
        for a, e in T if vr == r else []:
            i, j = max(0, int(a * r) - r // 2), min(len(mu), int(e * r) + r // 2); v, _ = sf.read(vd + "/work/voice.wav", start=i, stop=j, dtype="float32", always_2d=True); n = min(len(v), j - i)
            if n < 4096: continue
            z = mouth.ghost(mu[i:i + n], v[:n], r); t = np.arange(i, i + n) / r; w = np.clip(np.minimum(t - a, e - t) / .15, 0, 1) * uniform_filter1d(free[i:i + n].astype("f4"), int(.03 * r)); mu[i:i + n] += (z - mu[i:i + n]) * w[:, None].astype("f4")
        MUTE = {l["id"] for l in L if np.abs(sf.read(vd + "/work/voice.wav", start=int(l["start"] * vr), stop=int(l["end"] * vr), dtype="float32", always_2d=True)[0]).max() < .002}  # the film is silent there: nothing of the actor to follow
        for n in {l["speaker"] for l in L}:
            q = [l for l in L if l["speaker"] == n][:40]; W = []
            for l in [l for l in q if l["id"] not in MUTE]: v, _ = sf.read(vd + "/work/voice.wav", start=int(l["start"] * vr), stop=int((l["end"] + .2) * vr), dtype="float32", always_2d=True); W.append(mouth.wet(v, vr, [(0, l["end"] - l["start"])]))
            ROOM[n] = min(-20., float(np.median(W))) if W else -24.  # never so much that the words get blurred
        # as loud as the actor was at that moment, 3 dB clearer: at one fixed loudness the voices were 9 dB above the actors and stood on top of the film instead of in the mouth (user, 2026-12-26)
        for l in L: LEV[l["id"]] = loud(sf.read(vd + "/work/voice.wav", start=int(l["start"] * vr), stop=int(l["end"] * vr), dtype="float32", always_2d=True)[0].mean(1), vr)
        c = float(np.median([x for k, x in LEV.items() if k not in MUTE] or [-24.]))
        for l in L:
            if l["id"] in MUTE: LEV[l["id"]] = float(np.median([LEV[x["id"]] for x in L if x["speaker"] == l["speaker"] and x["id"] not in MUTE] or [c])) + {"low": -2, "medium": 0, "high": 2.5}[l["strength"]] - (3 if l["emotion"] == "whisper" else 0)
        LEV = {k: c + float(np.clip(x - c, -5, 6)) + 3 for k, x in LEV.items()}
        print("mouth: ghost taken out around %d places, room %s" % (len(T), {k: round(x) for k, x in ROOM.items()}), flush=True)
    keep = S.get("keep_background"); [l.update(studio="man" if "man" in lock[l["speaker"]].get("kind", "") and "woman" not in lock[l["speaker"]]["kind"] else "high") for l in L if S.get("clean") and not l.get("natural")]  # keep: the film's own background at exactly its own level
    rep = []; outA, warp, srt, off = [], [], [], 0.
    TC = {}  # one fixed tone curve per character, towards the user's own sample
    for n in {l["speaker"] for l in L}: q = [sf.read(P[l["id"]]["p"], dtype="float32") for l in L if l["speaker"] == n and (not l.get("take") or l.get("tone"))]; q0 = sf.read(f"{vd}/refs/{n}_long.wav", dtype="float32"); TC[n] = tone.curve([x[0] for x in q], q[0][1], *q0, hi=6) if q else None
    jobs = [(P[l["id"]]["p"], l, TC[l["speaker"]], lock[l["speaker"]].get("gain", 0)) for l in L]; ex = ex or (ProcessPoolExecutor(profile()['mix_helpers']) if len(L) > 40 else None); 
    try: Y = dict(zip([l["id"] for l in L], list(ex.map(one, jobs, chunksize=4 if len(L) > 40 else 1)) if ex else map(one, jobs)))
    except BrokenProcessPool: print("a helper stopped: finishing the lines one by one", flush=True); Y = dict(zip([l["id"] for l in L], map(one, jobs)))
    if ex: ex.shutdown()
    for a, b in pieces(S["scenes"], L):
        h = min(int(a * r), r // 10); M = resample_poly(mu[int(a * r) - h:int(b * r) + r // 10], SR // g, r // g, axis=0).astype("f4"); h = round(h * SR / r); M = M[h:h + round((b - a) * SR)]; ls = [l for l in L if a <= l["start"] < b]; seg, t = [], 0.
        for l in ls:  # local slow-down of picture + background where a line needs room
            if l["k"] > 1.005: s, e = l["start"] - a, l["end"] + l["ext"] - a; seg += [(t, s, 1.), (s, e, l["k"])]; t = e
        seg.append((t, b - a, 1.)); new = lambda x: sum((min(x, e) - s) * k for s, e, k in seg if x > s); parts = []
        for s, e, k in seg:
            z = M[int(s * SR):int(e * SR)]
            if k > 1 and len(z): z = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(M.shape[1]), "-i", "-", "-af", f"atempo={1 / k:.5f}", "-f", "f32le", "-"], input=z.tobytes(), capture_output=True, check=True).stdout, "f4").reshape(-1, M.shape[1]); n = int(round((e - s) * k * SR)); z = np.pad(z, ((0, max(0, n - len(z))), (0, 0)), mode="edge")[:n]
            parts.append(z)
        M = np.concatenate(parts); N = len(M); D = np.zeros((N, 2), "f8"); act = np.zeros(N, "f4")
        for l in ls:
            y = Y.pop(l["id"]); i = int(new(l["start"] - a) * SR); y = y[:N - i]
            if l["id"] in LEV and len(y): y = y * 10 ** (float(np.clip(LEV[l["id"]] - loud(y), -16, 6)) / 20)
            if keep and len(y): v = lambda q: 10 * np.log10(float((q ** 2).mean()) + 1e-9); up = float(np.clip(5 - v(y) + v(M[i:i + len(y)].mean(1)), 0, 9)); y = y * 10 ** (up / 20)  # the background stays, so a line that would drown in it is spoken louder
            y2 = mouth.room(y, SR, ROOM[l["speaker"]])[:N - i] if ROOM else y[:, None]; D[i:i + len(y2)] += y2; act[i:i + len(y)] = 1
            srt.append((off + i / SR, off + (i + len(y)) / SR, l["km"])); rep.append(dict(id=l["id"], end_err=round(len(y) / SR - l["slot"] * l["k"], 3), slow=round(l["k"], 3)))
        act = uniform_filter1d(np.maximum.reduceat(act, np.arange(0, N, 480)), 13); act = np.interp(np.arange(N), np.arange(len(act)) * 480, np.minimum(1, act * 1.6))
        mid = sosfiltfilt(butter(2, [300, 4500], "bp", fs=SR, output="sos"), M, axis=0)  # speech band steps back further, so voice and background stay apart
        outA.append((M - mid * (1 - 10 ** (-6 / 20)) * act[:, None] * (not keep)) * (1 - (1 - 10 ** (-4 / 20)) * act * (not keep))[:, None] * (1 if keep else 10 ** (-1 / 20)) + (D if M.shape[1] == 2 else D.mean(1, keepdims=True))); outA[-1] = outA[-1].astype("f4"); warp += [(a + s, a + e, k, off + new(s)) for s, e, k in seg]; off += N / SR
    del mu; x = np.concatenate(outA); outA.clear(); x *= np.float32(10 ** (float(np.clip(-16 - programme(x), 0, 4)) / 20) if keep and LEV else 1 if keep else 10 ** ((-14 - programme(x)) / 20)); w = int(.006 * SR); B = SR * 20
    for _ in range(3):
        G = []
        for i in range(0, len(x), B):
            u = max(0, i - 4 * w); pk = np.abs(resample_poly(x[u:i + B + 4 * w], 4, 1, axis=0)).max(1); pk = pk[:len(pk) // 4 * 4].reshape(-1, 4).max(1); G.append(uniform_filter1d(minimum_filter1d(np.minimum(1, 10 ** (-(.5 if keep else 2) / 20) / np.maximum(pk, 1e-9)), w), w)[i - u:i - u + min(B, len(x) - i)].astype("f4"))
        x *= np.concatenate(G)[:, None]
    wav = os.path.splitext(out)[0] + "_mix.wav"; sf.write(wav, x, SR, subtype="PCM_24"); src = S.get("video") or f"{vd}/{os.path.basename(vd)}.mp4"; whole = bool(S.get("video")) or (len(S["scenes"]) == 1 and S["scenes"][0][0] < .01); slow = [w for w in warp if w[2] > 1]
    if whole:
        v = ["-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy"]; o0 = S["scenes"][0][0]
        if slow:  # stretch the picture by its time stamps only: no re-encoding, no quality loss
            add = "+".join(f"{k - 1:.6f}*max(0,min(T*TB,{e - o0:.4f})-{s - o0:.4f})" for s, e, k, _ in slow); f = lambda n: "(" + n + "+(" + add.replace("T*TB", n + "*TB") + ")/TB)"; v += ["-bsf:v", f"setts=pts='{f('PTS')}':dts='{f('DTS')}'".replace(",", "\\,") if False else f"setts=pts='{f('PTS')}':dts='{f('DTS')}'"]
    else: t = "+".join(f"between(t,{a},{b - .001})" for a, b in S["scenes"]); v = ["-filter_complex", f"[0:v]select='{t}',setpts=N/FRAME_RATE/TB[v]", "-map", "[v]", "-map", "1:a:0", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", wav, *v, "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), "-movflags", "+faststart", out], check=True); os.remove(wav)
    T = lambda t: "%02d:%02d:%02d,%03d" % (t // 3600, t // 60 % 60, t % 60, int(t % 1 * 1000)); open(os.path.splitext(out)[0] + ".srt", "w", encoding="utf-8-sig").write("\n".join(f"{i}\n{T(s)} --> {T(max(e, s + .8))}\n{k.replace(',', ' ')}\n" for i, (s, e, k) in enumerate(srt, 1)))
    return dict(lines=rep, slowed=len(slow), seconds=round(off, 2))
