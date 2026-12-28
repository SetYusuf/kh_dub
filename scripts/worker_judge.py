"""Judge worker (.venv): loads its models once, then answers JSON lines on stdin. Weights wait in RAM and visit the GPU only while working.
{"cmd":"score","items":[{p,km,ref,...}]}  -> items + cer, heard, ar, dom, val, sim, f0, rng, hnr, speech
{"cmd":"vc","jobs":[{src,out,ref,semi}]}  -> 44.1 kHz conversion that keeps the acted pitch (loaded on first use)
{"cmd":"emotion","wav":path,"spans":[[a,b],...]} -> arousal, pitch, level of the original actors"""
import os, sys, json, time, glob
T0 = time.time(); real = sys.stdout; sys.stdout = sys.stderr
os.environ["HF_HUB_OFFLINE"] = "1"; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/scripts"); from paths import FAST
os.environ["HF_HUB_CACHE"] = os.path.join(FAST, "tools", "seed-vc", "checkpoints", "hf_cache")  # must be set before any Hugging Face import
import warm_up; print("programs read: %.0f MB in %.0f s" % warm_up.go(sys.prefix), flush=True)
import numpy as np, soundfile as sf, parselmouth, torch
from scipy.signal import resample_poly
from judges import ASR, ASRFast, Emotion, cer
from pitch import voice; from profile_pc import profile, slim
torch.cuda.set_per_process_memory_fraction(.72)


def load(p, sr=16000):
    y, r = sf.read(p, dtype="float32", always_2d=True); y = y.mean(1); g = np.gcd(sr, r); return resample_poly(y, sr // g, r // g).astype("f4") if r != sr else y


class Judge:
    def __init__(s):
        from concurrent.futures import ProcessPoolExecutor; N = profile()['helpers']; s.procs = ProcessPoolExecutor(N); mm = sys.modules["__main__"]; f = mm.__dict__.pop("__file__", None); slim(lambda: [s.procs.submit(time.sleep, .2) for _ in range(N)]); mm.__file__ = f  # helpers must not load torch again
        s.asr, s.emo = ASRFast(), Emotion("cpu"); from seedvc_lib import load_campplus, campplus_embed; s.cm, s.ce, s.R, s.vc = load_campplus(), campplus_embed, {}, None

    def to(s, d):
        s.asr.to(d); s.emo.m.to(d); s.emo.w = {k: v.to(d) for k, v in s.emo.w.items()}; s.cm.to(d)
        if d == "cpu": torch.cuda.empty_cache()

    def score(s, items):
        tm = [time.time()]; tick = lambda n: (tm.append(time.time()), print("%s %.1fs" % (n, tm[-1] - tm[-2])))
        from concurrent.futures import ThreadPoolExecutor
        pool = ThreadPoolExecutor(6); Y = list(pool.map(load, [i["p"] for i in items])); o = sorted(range(len(Y)), key=lambda i: len(Y[i])); F = s.procs.map(voice, Y, chunksize=4); tick("load")
        s.to("cuda"); tick("to gpu"); E = s.emo.batch([Y[i] for i in o]); torch.cuda.empty_cache(); tick("emotion")
        def who():  # after the recogniser, not beside it: together they waited for each other (2026-12-26)
            for i in items:
                if i["ref"] not in s.R: s.R[i["ref"]] = s.ce(s.cm, load(i["ref"]), "cuda")
            return [s.ce(s.cm, y, "cuda", feat=f.result()) for y, f in zip(Y, B)]
        from seedvc_lib import campplus_feat; B = [pool.submit(campplus_feat, y) for y in Y]
        H = s.asr([Y[i] for i in o], 8, 2); torch.cuda.empty_cache(); tick("asr"); V = who(); tick("speaker"); F = list(F); tick("pitch"); pool.shutdown()
        for k, i in enumerate(o):
            r, y = items[i], Y[i]; r["heard"] = H[k]; r["cer"] = round(cer(r["km"], H[k]), 3); r["ar"], r["dom"], r["val"] = [round(float(x), 3) for x in E[k]]
            r["sim"] = round(float(V[i] @ s.R[r["ref"]]), 3); r["f0"], r["rng"], r["hnr"], r["speech"] = [round(x, 2) for x in F[i]]
        s.to("cpu"); return items

    def emotion(s, wav, spans):
        s.to("cuda"); y = load(wav); Y = [y[max(0, int(a * 16000)):max(0, int(b * 16000))] for a, b in spans]; o = sorted(range(len(Y)), key=lambda i: len(Y[i])); F = s.procs.map(voice, Y, chunksize=4); E = s.emo.batch([Y[i] for i in o]); out = [None] * len(Y); F = list(F)
        for k, i in enumerate(o): f = F[i]; out[i] = dict(ar=round(float(E[k][0]), 3), dom=round(float(E[k][1]), 3), val=round(float(E[k][2]), 3), f0=round(f[0], 1), rng=round(f[1], 1), db=round(float(20 * np.log10(np.sqrt((Y[i] ** 2).mean()) + 1e-6)), 1))
        s.to("cpu"); return out

    def convert(s, jobs):
        if s.vc is None:
            from vc44 import VC44; s.vc = VC44()
        else: s.vcto("cuda")
        for j in jobs:
            if os.path.exists(j["out"]): continue
            os.makedirs(os.path.dirname(j["out"]), exist_ok=True); sf.write(j["out"], s.vc(j["src"], j["ref"], j.get("semi", 0)), 44100, subtype="PCM_24")
        s.vcto("cpu"); return len(jobs)

    def vcto(s, d):
        v = s.vc
        for k in v.m: v.m[k].to(d)
        for f in (v.voc, v.camp): f.to(d)
        for c in list(v.sem.__closure__ or []) + list(getattr(v.f0, "__self__", v).__dict__.values()):
            c = getattr(c, "cell_contents", c)
            if isinstance(c, torch.nn.Module): c.to(d)
        torch.cuda.empty_cache()


if __name__ == "__main__":
    import multiprocessing; J = Judge(); say = lambda x: (real.write(json.dumps(x, ensure_ascii=True) + "\n"), real.flush()); warm_up.note(sys.prefix); say(dict(ready=round(time.time() - T0, 1)))
    for line in sys.stdin:
        q = json.loads(line); t = time.time()
        try: r = J.score(q["items"]) if q["cmd"] == "score" else J.emotion(q["wav"], q["spans"]) if q["cmd"] == "emotion" else J.convert(q["jobs"])
        except Exception as e:
            import traceback; traceback.print_exc(); say(dict(error=repr(e))); continue
        say(dict(ok=r, sec=round(time.time() - t, 1), gb=round(torch.cuda.max_memory_reserved() / 2 ** 30, 2)))
