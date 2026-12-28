"""One command from labelled script to finished dub.
  .venv python scripts/auto_dub.py <video_dir> <set> <out.mp4>
Needs <video_dir>/voice_lock.json, <video_dir>/work/{voice.wav,background_music.wav,script.json} and <set>/script.json
(lines: id, speaker, zh, km, emotion, strength, start, end, pauses). Finished work is reused, so it can be stopped and restarted."""
import os, sys, json, time, subprocess, threading, numpy as np, soundfile as sf, parselmouth
from parselmouth.praat import call
from scipy.signal import resample_poly
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); T0 = time.time()
J = lambda p: json.load(open(p, encoding="utf-8")); st = lambda a, b: 12 * np.log2(max(a, 1) / max(b, 1))
def W(p, x): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(x, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
def log(*a): print("[%5.0fs]" % (time.time() - T0), *a, flush=True)
def lvl(y): return np.clip(y * (.09 / np.sqrt((y[np.abs(y) > .05 * np.abs(y).max()] ** 2).mean())), -.98, .98)
def rd(p, sr=24000):
    y, r = sf.read(p, dtype="float32", always_2d=True); y = y.mean(1); g = np.gcd(sr, r); return resample_poly(y, sr // g, r // g).astype("f4") if r != sr else y

# what each emotional reference says; the same words in every voice
TEXT = {"scared": "ជួយផង! ជួយផង! មានអ្វីមួយនៅខាងក្រោយខ្ញុំ! លឿនឡើង ខ្ញុំខ្លាចណាស់!", "sad": "ខ្ញុំនឹកម៉ែណាស់។ ហេតុអីក៏ម៉ែទៅចោលខ្ញុំ? ខ្ញុំឈឺចាប់ណាស់។",
        "happy": "អស្ចារ្យណាស់! យើងធ្វើបានហើយ! មើលនែ ខ្ញុំសប្បាយចិត្តណាស់!", "warm": "មកនេះកូន អង្គុយជិតខ្ញុំមក។ កុំបារម្ភអី ខ្ញុំនៅទីនេះហើយ។",
        "worried": "ម៉ោងប៉ុន្មានហើយ? ខ្ញុំបារម្ភណាស់ កុំទៅណាឆ្ងាយអី។", "shout": "លឿនឡើង! កាន់ឲ្យជាប់! កុំលែងដៃ! ឡើងមក!", "angry": "ចេញទៅឲ្យឆ្ងាយ! ខ្ញុំមិនចង់ឃើញមុខឯងទៀតទេ!",
        "curious": "នេះជាអ្វីហ្នឹង? ម៉េចក៏វាធំម្ល៉េះ? ប្រាប់ខ្ញុំមើល!", "amazed": "អូយ! មែនឬ? ខ្ញុំមិននឹកស្មានសោះ! វាកើតឡើងមែន!", "calm": "ថ្ងៃនេះមេឃល្អណាស់។ យើងដើរទៅផ្សារជាមួយគ្នា ហើយត្រឡប់មកវិញ។"}


class Worker:
    def __init__(s, py, script):
        s.n = script; s.p = subprocess.Popen([ROOT + "/" + py, "-u", ROOT + "/scripts/" + script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(ROOT + "/work_tests/" + script + ".log", "w"), text=True, encoding="utf-8", cwd=ROOT)
        s.r = False
    def get(s):
        l = s.p.stdout.readline()
        if not l: raise RuntimeError(f"{s.n} stopped, see work_tests/{s.n}.log")
        r = json.loads(l)
        if "error" in r: raise RuntimeError(s.n + ": " + r["error"])
        return r
    def __call__(s, **q):
        if not s.r: log(s.n, "loaded in", s.get()["ready"], "s"); s.r = True
        s.p.stdin.write(json.dumps(q) + "\n"); s.p.stdin.flush(); r = s.get(); log(q["cmd"], "done in", r["sec"], "s (GPU %.2f GB)" % r["gb"]); return r["ok"]


def main(vd, setn, out):
    os.chdir(ROOT); vd = vd.rstrip("/\\").replace("\\", "/"); d = f"{vd}/{setn}"; S = J(d + "/script.json"); L = S["lines"]; lock = J(vd + "/voice_lock.json"); vm = J("voices_map.json")
    sys.path.insert(0, ROOT + "/scripts"); import tone; from mixer import mix, plan_time, fit
    for n, c in lock.items(): assert (c["voice"] in "56") == bool(c.get("lead")), f"{n}: voices 5 and 6 are for the two leads only"
    for v in vm.values(): assert os.path.exists(v["file"]), "missing sample " + v["file"]
    for l in L: assert l["speaker"] in lock, f"line {l['id']}: unknown speaker {l['speaker']} - ask the user"; assert l["emotion"] in TEXT, l["emotion"]
    if not os.path.exists("models/khmer_asr_ct2/model.bin"): log("one-time setup of the fast recogniser"); subprocess.run([".venv/Scripts/python.exe", "scripts/make_fast_asr.py"], check=True)
    gen, judge = Worker(".venv-omni/Scripts/python.exe", "worker_gen.py"), Worker(".venv/Scripts/python.exe", "worker_judge.py")
    # 1 locked character voice, straight from the user's sample
    base = {}
    for n in {l["speaker"] for l in L}:
        c = lock[n]; v = vm[c["voice"]]; p = f"{vd}/refs/{n}.wav"
        if not os.path.exists(p):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(v["start"]), "-t", str(v["end"] - v["start"]), "-i", v["file"], "-ac", "1", "-ar", "24000", "-f", "f32le", "-"], capture_output=True, check=True).stdout; y = np.frombuffer(raw, "f4")
            if c["semitones"] or c["formant"] != 1:
                s = parselmouth.Sound(y.astype("f8"), 24000); f = s.to_pitch_ac(.01, 65, pitch_ceiling=450).selected_array["frequency"]
                y = call(s, "Change gender", 65, 500, c["formant"], float(np.median(f[f > 0])) * 2 ** (c["semitones"] / 12), 1.0, 1.0).values[0]
            os.makedirs(vd + "/refs", exist_ok=True); sf.write(p, lvl(y), 24000, subtype="PCM_24")
        f = parselmouth.Sound(rd(p).astype("f8"), 24000).to_pitch_ac(.01, 75, pitch_ceiling=600).selected_array["frequency"]; base[n] = float(np.median(f[f > 0]))
    # 2 how the original actors really say every line
    ap = vd + "/work/actor_all.json"; M = J(vd + "/work/script.json")["lines"]; sp = [[l["start"], l["end"]] for l in M] + [[l["start"] - .05, l["end"] + .05] for l in L]
    A = J(ap) if os.path.exists(ap) else {}; key = lambda a: "%.2f-%.2f" % tuple(a); new = [a for a in sp if key(a) not in A]
    if new: A.update({key(a): r for a, r in zip(new, judge(cmd="emotion", wav=vd + "/work/voice.wav", spans=new))}); W(ap, A)
    med = {n: np.median([x for x in [A[key([l["start"], l["end"]])]["f0"] for l in M if l["speaker"] == n] + [A[key([l["start"] - .05, l["end"] + .05])]["f0"] for l in L if l["speaker"] == n] if x > 0] or [200]) for n in base}
    ld = {n: np.median([A[key([l["start"] - .05, l["end"] + .05])]["db"] for l in L if l["speaker"] == n]) for n in base}
    for l in L:
        a = A[key([l["start"] - .05, l["end"] + .05])]; l["a_ar"] = a["ar"]; l["a_dev"] = float(np.clip(st(a["f0"], med[l["speaker"]]), -4, 6)) if a["f0"] else 0.; l["a_db"] = float(np.clip(a["db"] - ld[l["speaker"]], -5, 5))
    # 3 emotional references: per character, emotion and strength, guided by that actor's own strongest matching lines
    bp = vd + "/refs/bank2.json"; bank = J(bp) if os.path.exists(bp) else {}; need = sorted({(l["speaker"], l["emotion"], l["strength"]) for l in L if f"{l['speaker']}_{l['emotion']}_{l['strength']}" not in bank}); g1, vc, it, G = [], [], [], {}
    vo = rd(vd + "/work/voice.wav") if need else None
    for n, e, s in need:
        k = f"{n}_{e}_{s}"; same = [l for l in L if (l["speaker"], l["emotion"], l["strength"]) == (n, e, s)]
        want = max({"high": .72, "medium": .55, "low": .4}[s], np.median([l["a_ar"] for l in same])); pool = [dict(start=l["start"], end=l["end"], zh=l["zh"], ar=l["a_ar"] + .1) for l in same]
        pool += [dict(start=l["start"], end=l["end"], zh=l["zh"], ar=A[key([l["start"], l["end"]])]["ar"]) for l in M if l["speaker"] == n and l["end"] - l["start"] > .8 and not any(abs(l["start"] - x["start"]) < .6 for x in same)]
        pool = [p for p in pool if p["end"] - p["start"] > .5]; pool.sort(key=lambda p: -p["ar"] if s == "high" else abs(p["ar"] - want)); use, tot = [], 0
        own = [p for p in pool if any(p["start"] == l["start"] for l in same)]; pool = own + [p for p in pool if p not in own]
        for p in pool:
            if tot >= 2.6: break
            use.append(p); tot += p["end"] - p["start"]
        y = np.concatenate([np.pad(vo[int(p["start"] * 24000):int(p["end"] * 24000)], (0, 2400)) for p in use]); gp = f"{vd}/bank2/guide_{k}.wav"; os.makedirs(vd + "/bank2", exist_ok=True); sf.write(gp, lvl(y), 24000)
        semi = float(np.clip(np.median([l["a_dev"] for l in same]), -2, 5)); G[k] = want
        for q in range(8 if s == "high" else 5):
            r, o = f"{vd}/bank2/raw/{k}_{q}.wav", f"{vd}/bank2/vc/{k}_{q}.wav"; t = TEXT[e]
            g1.append(dict(out=r, text=t, ref=gp, ref_text=" ".join(p["zh"] for p in use), dur=round(len(t) / (17 if s == "high" else 14.5 if s == "medium" else 13), 2), seed=q)); vc.append(dict(src=r, out=o, ref=f"{vd}/refs/{n}.wav", semi=semi)); it.append(dict(p=o, km=t, ref=f"{vd}/refs/{n}.wav", k=k))
    if need:
        log(len(need), "new emotional references"); gen(cmd="gen", jobs=g1)
        raw = {i["p"]: i for i in judge(cmd="score", items=[dict(i, p=v["src"]) for i, v in zip(it, vc)])}; keep = []  # conversion is slow: only the 2 clearest, most acted of each 4
        for k, want in G.items(): keep += sorted([v["src"] for i, v in zip(it, vc) if i["k"] == k], key=lambda p: raw[p]["cer"] + abs(raw[p]["ar"] - want) * 1.2)[:2]
        ok = [v["src"] in keep for v in vc]; vc = [v for v, o in zip(vc, ok) if o]; it = [i for i, o in zip(it, ok) if o]; judge(cmd="vc", jobs=vc); it = judge(cmd="score", items=it)
        for k, want in G.items():
            x = min([i for i in it if i["k"] == k], key=lambda i: i["cer"] + abs(i["ar"] - want) * 1.2 + max(0, .8 - i["sim"]) + max(0, 13 - i["hnr"]) * .03); y = rd(x["p"]); a = np.where(np.abs(y) > .03 * np.abs(y).max())[0]; p = f"{vd}/refs/b_{k}.wav"; r0 = rd(f"{vd}/refs/{k.rsplit('_', 2)[0]}.wav"); y = tone.apply(y, 24000, tone.curve([y], 24000, r0, 24000)); sf.write(p, lvl(y[max(0, a[0] - 480):a[-1] + 1200]), 24000, subtype="PCM_24")
            bank[k] = dict(ref=p, ref_text=x["km"], cer=x["cer"], sim=x["sim"], ar=x["ar"], want=round(float(want), 2), toned=1); log("ref %-28s energy %.2f (actor %.2f) error %.2f match %.2f clarity %.1f" % (k, x["ar"], want, x["cer"], x["sim"], x["hnr"]))
        W(bp, bank)
    for k, b in bank.items():
        if not b.get("toned"): y = rd(b["ref"]); sf.write(b["ref"], lvl(tone.apply(y, 24000, tone.curve([y], 24000, rd(f"{vd}/refs/{k.rsplit('_', 2)[0]}.wav"), 24000))), 24000, subtype="PCM_24"); b["toned"] = 1
    W(bp, bank)
    # 4 lines: takes -> score against the actor -> automatic redo of weak ones
    plan_time(L, S); ip = d + "/scored.json"; done = {i["p"]: i for i in J(ip)} if os.path.exists(ip) else {}
    import glob; same = {(l["id"], l["km"], l["speaker"]) for l in L}  # good takes of the very same line from another set (such as the sample) are reused
    for q in glob.glob(vd + "/*/scored.json"):
        for i in J(q): (i["p"] not in done and "speech" in i and os.path.exists(i["p"]) and any((i["id"], i["km"], n) in same and i["ref"].endswith(f"/{n}.wav") for n in lock)) and done.update({i["p"]: i})
    alt = lambda l: [k for k in bank if k.startswith(l["speaker"] + "_") and k.split("_")[-2] == l["emotion"]]
    import hashlib
    # the recogniser cannot judge cries of a letter or two, and it spells names its own way
    names = S.get("names", []); errs = lambda l, i: min(i["cer"], .3) if len(l["km"].strip("!?។ ")) <= 4 else max(0, i["cer"] - (.25 if any(n in l["km"] for n in names) else 0))
    def cost(l, i):
        e = i["speech"] - l["dur"]; dev = st(i["f0"], base[l["speaker"]]) if i["f0"] else -9
        gap = max(0, abs(i["ar"] - l["a_ar"]) - .05) * (2.0 if l["strength"] == "high" else 1.2)  # big lines: acting first
        return errs(l, i) + gap + .035 * abs(dev - l["a_dev"]) + (1.5 if i["speech"] > .6 else .3) * max(0, .7 - i["sim"]) + 1.5 * max(0, abs(e) / l["dur"] - .1) + .03 * max(0, 12 - i["hnr"]) + (1 if i["f0"] == 0 else 0)
    pin = {i["p"]: i for l in L if l.get("take") and l["take"] not in done for i in [dict(p=l["take"], km=l["km"], ref=f"{vd}/refs/{l['speaker']}.wav", id=l["id"])]}
    if pin: done.update({i["p"]: i for i in judge(cmd="score", items=list(pin.values()))})
    def best(l):
        if l.get("take"): return done[l["take"]]
        c = [i for i in done.values() if i["id"] == l["id"] and i["km"] == l["km"]]; return min(c, key=lambda i: cost(l, i)) if c else None
    weak = lambda l: not l.get("take") and (lambda i: i is None or i["f0"] == 0 or (i["sim"] < .5 and i["speech"] > .6) or errs(l, i) > .4 or (l["strength"] == "high" and l["a_ar"] - i["ar"] > .17) or cost(l, i) > .7)(best(l))
    def star(l):  # this character's own clearest take in the same mood: a better model to copy than the first reference
        c = [(x, i) for x in L if x["speaker"] == l["speaker"] and x["id"] != l["id"] and (x["emotion"], x["strength"]) == (l["emotion"], l["strength"]) for i in done.values() if i["id"] == x["id"] and i["km"] == x["km"] and errs(x, i) <= .28 and i["sim"] >= .66 and i["speech"] >= 1.1 and abs(i["ar"] - l["a_ar"]) < .14]
        return min(c, key=lambda t: errs(*t) + 1.5 * abs(t[1]["ar"] - l["a_ar"]) + max(0, .8 - t[1]["sim"]))[1] if c else None
    for rnd in range(3):
        todo = [l for l in L if (weak(l) if rnd else best(l) is None)]; jobs, items = [], []
        if not todo: continue
        for l in todo:
            n = (3 if l["strength"] == "high" else 2) if rnd == 0 else (4 if l["strength"] == "high" else 3); ks = [f"{l['speaker']}_{l['emotion']}_{l['strength']}"] + ([k for k in alt(l) if not k.endswith(l["strength"])] if rnd else [])
            use = {k: bank[k] for k in ks}; x = star(l) if rnd else None
            if x:
                y = rd(x["p"]); a = np.where(np.abs(y) > .03 * np.abs(y).max())[0]; k = "star" + os.path.basename(x["p"])[:-4]; y = tone.apply(y, 24000, tone.curve([y], 24000, rd(f"{vd}/refs/{l['speaker']}.wav"), 24000)); f = f"{d}/stars/{k}.wav"; os.makedirs(d + "/stars", exist_ok=True); sf.write(f, lvl(y[max(0, a[0] - 480):a[-1] + 1200]), 24000, subtype="PCM_24"); use[k] = dict(ref=f, ref_text=x["km"]); ks = [k, k, ks[0]]
            c0 = sum(i["id"] == l["id"] for i in done.values())  # never repeat a seed already tried
            for q in range(c0, c0 + n):
                k = ks[q % len(ks)]; b = use[k]; o = f"{d}/takes/{l['id']:04d}_{hashlib.md5((l['km'] + k).encode()).hexdigest()[:5]}_{q}.wav"
                jobs.append(dict(out=o, text=l["km"], ref=b["ref"], ref_text=b["ref_text"], dur=round(max(.95, l["dur"] * (1.06, 1.12, 1.2, 1.3)[q % 4] + .06 * rnd), 2), seed=q)); items.append(dict(p=o, km=l["km"], ref=f"{vd}/refs/{l['speaker']}.wav", id=l["id"]))
        log("round %d: %d lines, %d takes" % (rnd + 1, len(todo), len(jobs))); gen(cmd="gen", jobs=jobs)
        for i in judge(cmd="score", items=items): done[i["p"]] = i
        W(ip, list(done.values()))
    for w in (gen, judge): w.p.stdin.close()
    P = {}
    for l in L: i = best(l); P[l["id"]] = dict(i, speaker=l["speaker"], a_ar=l["a_ar"], a_dev=l["a_dev"], dev=round(st(i["f0"], base[l["speaker"]]), 1), weak=bool(weak(l)))
    W(d + "/picked.json", list(P.values()))
    for l in L:
        i = P[l["id"]]; log("%4s %-10s %-7s %-6s energy %.2f/%.2f pitch %+.1f/%+.1f error %.2f match %.2f clarity %4.1f %s| %s | %s" % (l["id"], l["speaker"], l["emotion"], l["strength"], i["ar"], l["a_ar"], i["dev"], l["a_dev"], i["cer"], i["sim"], i["hnr"], "WEAK " if i["weak"] else "", l["km"], i["heard"]))
    # 5 mix
    r = mix(vd, S, L, P, out, lock); W(d + "/mix_report.json", r); v = list(P.values())
    log("lines %d, weak %d | error %.2f match %.2f clarity %.1f | energy follows actor r=%.2f, mean gap %.2f | end within 0.1 s: %d" % (len(L), sum(i["weak"] for i in v), np.median([i["cer"] for i in v]), np.median([i["sim"] for i in v]), np.median([i["hnr"] for i in v]), np.corrcoef([i["ar"] for i in v], [i["a_ar"] for i in v])[0, 1] if len(v) > 2 else 0, np.mean([abs(i["ar"] - i["a_ar"]) for i in v]), sum(abs(x["end_err"]) <= .1 for x in r["lines"])))
    log("FINISHED", out)


if __name__ == "__main__": main(*sys.argv[1:4])
