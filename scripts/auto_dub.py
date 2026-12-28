"""One command from labelled script to finished dub.
  .venv python scripts/auto_dub.py <video_dir> <set> <out.mp4>
Needs <video_dir>/voice_lock.json, <video_dir>/work/{voice.wav,background_music.wav,script.json} and <set>/script.json
(lines: id, speaker, zh, km, emotion, strength, start, end, pauses). Finished work is reused, so it can be stopped and restarted."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import ROOT, FAST, hop; from profile_pc import profile
if __name__ == "__main__": hop()
from concurrent.futures import ProcessPoolExecutor; from concurrent.futures.process import BrokenProcessPool; from pitch import livelier
import glob, json, time, subprocess, threading, numpy as np, soundfile as sf, parselmouth; import studio
from parselmouth.praat import call
from scipy.signal import resample_poly
T0 = time.time()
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

# how the mood clips are acted; the acting voice is then turned into the character's own voice (user's sample)
KIND = {"girl": "A little girl", "boy": "A little boy", "woman": "A young woman", "man": "A young man", "old woman": "An old woman", "old man": "An old man"}
ACT = {"happy": "very happy, excited, laughing", "sad": "sad, crying, trembling voice", "angry": "angry, sharp", "scared": "terrified, panicking, breathless", "amazed": "surprised, astonished", "shout": "shouting urgently", "curious": "curious, playful, asking", "worried": "worried, anxious", "warm": "warm, loving, gentle, smiling", "calm": "relaxed, friendly, natural conversation"}
HOW = {"high": ", very strong emotion", "medium": "", "low": ", quiet and soft"}; AIM = {"high": .85, "medium": .66, "low": .48}; SOFT = ("woman", "old woman"); own = lambda c: c.get("way") == "own"; DEEP = ("anime_male_fat",)  # giants stay deep even when they shout: a take that climbs loses, and nothing lifts it afterwards (user, 2026-12-27: "why he sound like a kid")
soft = lambda c: c.get("kind") in SOFT or bool(c.get("guide")) or own(c)  # these act directly in their own voice, see women.py


class Worker:
    def __init__(s, py, script):
        s.a = (py, script); s.n = script; s.p = subprocess.Popen([(FAST if os.path.exists(FAST + "/" + py) else ROOT) + "/" + py, "-u", ROOT + "/scripts/" + script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(ROOT + "/work_tests/" + script + ".log", "w"), text=True, encoding="utf-8", cwd=ROOT)
        s.r = False
    def get(s):
        l = s.p.stdout.readline()
        if not l: raise RuntimeError(f"{s.n} stopped, see work_tests/{s.n}.log")
        r = json.loads(l)
        if "error" in r: raise RuntimeError(s.n + ": " + r["error"])
        return r
    def fresh(s):  # start again empty: the voice converter leaves so much in memory that everything after it runs at half speed
        s.p.stdin.close(); s.p.wait(); s.__init__(*s.a)
    def close(s): s.p.stdin.close()
    def wait(s):
        if not s.r: log(s.n, "loaded in", s.get()["ready"], "s"); s.r = True
    def __call__(s, **q):
        s.wait()
        s.p.stdin.write(json.dumps(q) + "\n"); s.p.stdin.flush(); r = s.get(); log(q["cmd"], "done in", r["sec"], "s (GPU %.2f GB)" % r["gb"]); return r["ok"]



def main(vd, setn, out):
    os.chdir(ROOT); vd = vd.rstrip("/\\").replace("\\", "/"); d = f"{vd}/{setn}"; S = J(d + "/script.json"); L = S["lines"]; lock = J(vd + "/voice_lock.json"); vm = J("voices_map.json")
    sys.path.insert(0, ROOT + "/scripts"); import tone, examples; from mixer import mix, plan_time, refit, crew
    for n, c in lock.items(): assert c["voice"] not in ("5", "6", "19") or c.get("lead"), f"{n}: voices 5, 6 and 19 are for the two leads only"
    for v in vm.values(): assert os.path.exists(v["file"]), "missing sample " + v["file"]
    for l in L: assert l["speaker"] in lock, f"line {l['id']}: unknown speaker {l['speaker']} - ask the user"; assert l["emotion"] in examples.FEELINGS, l["emotion"]
    if not os.path.exists("models/khmer_asr_ct2/model.bin"): log("one-time setup of the fast recogniser"); subprocess.run([".venv/Scripts/python.exe", "scripts/make_fast_asr.py"], check=True)
    if os.environ.get("DUB_ENGINE") == "0": gen, judge = Worker(".venv-omni/Scripts/python.exe", "worker_vox.py"), Worker(".venv/Scripts/python.exe", "worker_judge.py")
    else: import engine; gen, judge = engine.Live("worker_vox.py", log), engine.Live("worker_judge.py", log)  # stay loaded for the next scene
    def change(jobs):  # the voice changer runs on its own and leaves nothing behind, so the judge need not be loaded again
        w = Worker(".venv/Scripts/python.exe", "worker_vc.py"); w(cmd="vc", jobs=jobs); w.p.stdin.close(); w.p.wait()
    assert S.get("repeat_old") or not any(own(c) and (S.get("guide") or c.get("guide")) == "real" for c in lock.values()), "guide \"real\" copies a read-aloud sentence: every line sounds like a robot reading. Use the acting ways (SKILL.md, Acting)"
    # 1 locked character voice, straight from the user's sample
    import voice_ref, women, acting; ACTED = ("play", "direct", "free"); acts = lambda n: (own(lock[n]) or n in EX) and lock[n].get("guide") in ACTED; [c.update(guide=S.get("guide") or c.get("guide", "play")) for c in lock.values() if own(c) or not S.get("repeat_old")]; EX = set() if S.get("repeat_old") else {n for n, c in lock.items() if c.get("guide") == "play"}; ref = {n: voice_ref.make(vd, n, lock[n]) for n in {l["speaker"] for l in L}}
    base = {n: voice_ref.f0(rd(p), 24000) for n, p in ref.items()}
    base = {n: b * 2 ** (women.BRIGHT.get(women.who(lock[n]), 0) / 12) if soft(lock[n]) else b for n, b in base.items()}
    for n in ref: assert lock[n].get("kind") in KIND, f"{n}: set kind in voice_lock.json to one of {list(KIND)}"
    # 2 how the original actors really say every line
    ap = vd + "/work/actor_all.json"; M = J(vd + "/work/script.json")["lines"]; sp = [[l["start"], l["end"]] for l in M] + [[l["start"] - .05, l["end"] + .05] for l in L]
    A = J(ap) if os.path.exists(ap) else {}; key = lambda a: "%.2f-%.2f" % tuple(a); new = [a for a in sp if key(a) not in A]
    if new: A.update({key(a): r for a, r in zip(new, judge(cmd="emotion", wav=vd + "/work/voice.wav", spans=new))}); W(ap, A)
    mute = {l["id"] for l in L if A[key([l["start"] - .05, l["end"] + .05])]["db"] < -60}  # the film itself is silent there (a video site muted it): the actor cannot be measured, so the feeling and strength in the script decide
    if mute:
        lv = {"low": (-.08, -2), "medium": (0, 0), "high": (.1, 2.5)}; hear = [l for l in L if l["id"] not in mute]; every = [A[key([l["start"] - .05, l["end"] + .05])] for l in hear] or [dict(ar=.6, db=-24)]
        for l in (l for l in L if l["id"] in mute):
            q = [A[key([x["start"] - .05, x["end"] + .05])] for x in hear if x["speaker"] == l["speaker"]]; q = q if len(q) > 3 else every; d1, d2 = lv[l["strength"]]
            A[key([l["start"] - .05, l["end"] + .05])] = dict(ar=float(np.median([x["ar"] for x in q])) + d1, db=float(np.median([x["db"] for x in q])) + d2, f0=0, rng=0, dom=.5, val=.5)
        for l in M:
            if l["id"] in mute: A[key([l["start"], l["end"]])] = dict(A[key([l["start"], l["end"]])], f0=0)
        log("the film is silent under %d lines: their strength comes from the script" % len(mute))
    med = {n: np.median([x for x in [A[key([l["start"], l["end"]])]["f0"] for l in M if l["speaker"] == n] + [A[key([l["start"] - .05, l["end"] + .05])]["f0"] for l in L if l["speaker"] == n] if x > 0] or [200]) for n in base}
    ld = {n: np.median([A[key([l["start"] - .05, l["end"] + .05])]["db"] for l in L if l["speaker"] == n]) for n in base}
    amid = {n: np.median([A[key([l["start"] - .05, l["end"] + .05])]["ar"] for l in L if l["speaker"] == n]) for n in base}
    for l in L:
        a = A[key([l["start"] - .05, l["end"] + .05])]; l["a_ar"] = a["ar"]; l["a_dev"] = float(np.clip(st(a["f0"], med[l["speaker"]]), -1.5, 4)) if a["f0"] else 0.; l["a_db"] = float(np.clip(a["db"] - ld[l["speaker"]], -5, 5)); l["a_rng"] = a.get("rng", 0)
        if soft(lock[l["speaker"]]) and not l.get("take") and S.get("auto_strength", True):  # women and children: how strong comes from the actor, line by line
            l["a_dev"] = float(np.clip(st(a["f0"], med[l["speaker"]]), -4, 6)) if a["f0"] else 0.
            if acts(l["speaker"]):  # against this character's own normal: in a loud film an absolute limit made nearly every line "very strong"
                up = a["ar"] - amid[l["speaker"]]
                if l["emotion"] == "calm": l["strength"] = "medium"
                elif up > .07: l["strength"] = "high"
                elif up < -.09: l["strength"] = "low" if l["emotion"] in ("sad", "warm", "worried") else "medium"
                continue
            if a["ar"] >= .78 and l["emotion"] != "calm": l["strength"] = "high"
            elif a["ar"] <= .47 and l["strength"] == "medium" and l["emotion"] in ("calm", "sad", "warm", "worried"): l["strength"] = "low"
    for l in L:  # whispers are quiet; the main girl talks at a normal volume, not softly all the time (user, 2026-12-24)
        if l["emotion"] == "whisper": l["a_db"] = min(l["a_db"], -5.)
        elif lock[l["speaker"]]["voice"] == "19": l["a_db"] = max(l["a_db"], -2.)
    acting.check_labels(L, amid, log)
    # 3 moods: acted in natural Khmer (never from the foreign actor: that brings a foreign accent), kept in moods/ for every video,
    #   then turned once into each character's own voice
    bp = vd + "/refs/moods.json"; bank = J(bp) if os.path.exists(bp) else {}; tag = {n: json.dumps([lock[n][k] for k in ("voice", "semitones", "formant", "kind")] + ([{"real": "real1", "acted": "real2", "play": "talk5", "direct": "say1", "free": "free1"}.get(lock[n].get("guide"), "direct2"), women.who(lock[n])] if soft(lock[n]) else []) + (["own3", vm[lock[n]["voice"]].get("real")] if own(lock[n]) else []) + (["examples1", examples.person(lock[n])] if n in EX else [])) for n in ref}
    todo = [l for l in L if not l.get("take")]; ex = sorted({(l["speaker"], l["emotion"], l["strength"]) for l in todo if l["speaker"] in EX}); need = sorted({(l["speaker"], l["emotion"], l["strength"]) for l in todo if l["speaker"] not in EX and bank.get(f"{l['speaker']}_{l['emotion']}_{l['strength']}", {}).get("tag") != tag[l["speaker"]]})
    lib = J("moods/library.json") if os.path.exists("moods/library.json") else {}; T = lambda k: k.replace(" ", "_"); lack = sorted({(lock[n]["kind"], e, s) for n, e, s in need if not soft(lock[n]) and T(f"{lock[n]['kind']}_{e}_{s}") not in lib})
    if lack:
        log(len(lack), "new acted moods for the library"); it = [dict(p=f"moods/raw/{T(k)}_{e}_{s}_{q}.wav", km=TEXT[e], ref=next(iter(ref.values())), k=T(f"{k}_{e}_{s}"), s=s, kind=k, q=q, e=e) for k, e, s in lack for q in range(10 if s == "high" else 5)]
        gen(cmd="gen", steps=10, jobs=[dict(out=i["p"], text=i["km"], style=f"{KIND[i['kind']]}, {ACT[i['e']]}{HOW[i['s']]}", secs=8, seed=i["q"]) for i in it]); it = judge(cmd="score", items=it)
        for k in {i["k"] for i in it}: c = sorted([i for i in it if i["k"] == k and i["speech"] > .8], key=lambda i: 1.2 * i["cer"] + 1.5 * max(0, AIM[i["s"]] - i["ar"]) + .5 * max(0, i["ar"] - AIM[i["s"]] - .1) + max(0, i["rng"] - 11) * .05 + max(0, 12 - i["hnr"]) * .03); lib[k] = [dict(p=i["p"], km=i["km"], ar=i["ar"], cer=i["cer"]) for i in c[:2]]
        W("moods/library.json", lib)
    UP = {"happy": 2.5, "angry": 1.5, "scared": 3, "amazed": 2.5, "shout": 3, "curious": 1.5}; semi = lambda n, e, s: UP.get(e, 0) * {"high": 2.2 if lock[n]["kind"] in ("girl", "boy") else 1.4, "medium": .5, "low": 0}[s]
    # WHO speaks is the user's sample, HOW comes from a performance: the sample is a formal reading, and as a guide it made every feeling sound like a robot reading a script (user, 2026-12-24)
    #   play: a performance, turned into the character's own voice, leads the line | direct: a short direction | free: only the sample and the words
    for n, e, s in [x for x in need if lock[x[0]].get("guide") in ("direct", "free")]: bank[f"{n}_{e}_{s}"] = dict(tag=tag[n], clips=[dict(style=acting.say(e, s)) if lock[n]["guide"] == "direct" else {}]); need.remove((n, e, s))
    # a voice that was already turned into this mood in another video (same sample, same settings) is used again
    import hashlib, shutil; vkey = {n: hashlib.md5((tag[n] + json.dumps({k: v for k, v in vm[lock[n]["voice"]].items() if k in ("file", "start", "end", "text")}, sort_keys=True)).encode() + open(vm[lock[n]["voice"]]["file"], "rb").read()).hexdigest()[:12] for n in ref}; CV = lambda n, e, s: f"moods/voices/{vkey[n]}/{e}_{s}"
    # the user's Emotion_examples lead every line: each clip is first turned into the character's own voice (scripts/examples.py)
    if os.environ.get("DUB_ENGINE") != "0":  # men act every feeling straight in their own voice, made once and kept; the voice changer made them rough and flat (user, 2026-12-25)
        import own_acting; by = {}
        for n, e, s in ex:
            c = lock[n]
            if examples.LOOK[examples.person(c)][0] in ("female", "man", "uncle", "grandpa") and c["voice"] != "6" and not c["voice"].startswith("anime_"): e2 = "calm" if s == "low" and e not in ("sad", "warm", "whisper", "tired", "beg", "worried") else e; by.setdefault((c["voice"], float(c["semitones"])), set()).update(f for f in examples.folders(examples.LOOK[examples.person(c)][0], e2, s) if f in (own_acting.F if own_acting.girl(c["voice"]) else own_acting.D))
        for w, f in by.items(): own_acting.make([w], sorted(f), log)
    exc = {x: examples.clips(lock[x[0]], *x[1:]) for x in ex}; exp = lambda n, c: c["p"] if c["his"] else f"moods/voices/{vkey[n]}/ex_{c['folder']}_{c['id']}_{os.path.getsize(c['p'])}.wav"
    it = {exp(n, c): dict(p=exp(n, c), src=c["p"], km=c["text"], ref=ref[n], semi=c["semi"], id=c["id"], n=n) for (n, e, s), C in exc.items() for c in C if not c["his"] and not any(k["his"] for k in C)}
    seen = "moods/voices/examples_scored.json"; SC = J(seen) if os.path.exists(seen) else {}; new = [i for p, i in it.items() if p not in SC or not os.path.exists(p)]
    if new:
        log(len(new), "examples turned into the characters' own voices"); [os.makedirs(os.path.dirname(i["p"]), exist_ok=True) for i in new]
        change([dict(src=i["src"], out=i["p"], ref=i["ref"], semi=i["semi"]) for i in new]); SC.update({i["p"]: i for i in judge(cmd="score", items=new)}); W(seen, SC)
    for (n, e, s), C in exc.items():
        mine = [c for c in C if c["his"]]; oth = sorted((c for c in C if not c["his"] and exp(n, c) in SC), key=lambda c: SC[exp(n, c)]["cer"] + 2 * max(0, .7 - SC[exp(n, c)]["sim"]) - .5 * SC[exp(n, c)]["ar"]); U = mine[:2] or oth[:2]  # his own clips alone when there are any: a converted one beside them brings the rough sound back
        bank[f"{n}_{e}_{s}"] = dict(tag=tag[n], clips=[dict(p=exp(n, c), km=c["text"]) for c in U]); log("example %-26s %s" % (f"{n}_{e}_{s}", " | ".join("%s/%s %s" % (c["folder"], c["id"], "his own" if c["his"] else "energy %.2f match %.2f error %.2f pitch %.0f" % tuple(SC[exp(n, c)][k] for k in ("ar", "sim", "cer", "f0"))) for c in U)))
    W(bp, bank)
    for n, e, s in list(need):
        c = CV(n, e, s) + ".json"; k = f"{n}_{e}_{s}"
        if os.path.exists(c) and lock[n].get("guide") != "real":
            b = J(c)
            if soft(lock[n]): bank[k] = dict(tag=tag[n], clips=b["clips"]); need.remove((n, e, s)); W(bp, bank); continue
            src = [x["p"] for x in lib[T(f"{lock[n]['kind']}_{e}_{s}")]]
            if b["src"] == src: bank[k] = dict(tag=tag[n], clips=b["clips"]); need.remove((n, e, s)); W(bp, bank)
    play = [x for x in need if lock[x[0]].get("guide") == "play"]; need = [x for x in need if x not in play]
    for x in [x for x in play if os.path.exists(CV(*x) + ".json")]: bank["%s_%s_%s" % x] = dict(tag=tag[x[0]], clips=J(CV(*x) + ".json")["clips"]); play.remove(x)
    if play:
        perf = acting.guides({(lock[n]["kind"], e, s) for n, e, s in play}, gen, judge, next(iter(ref.values())), log); it = [dict(p=f"{CV(n, e, s)}_{x}.wav", src=c["p"], km=c["km"], ref=ref[n], n=n, e=e, s=s, semi=acting.up(e, s) if s == "high" else 0) for n, e, s in play for x, c in enumerate(perf[lock[n]["kind"], e, s])]
        for i in it: os.makedirs(os.path.dirname(i["p"]), exist_ok=True)
        change([dict(src=i["src"], out=i["p"], ref=i["ref"], semi=i["semi"]) for i in it]); it = judge(cmd="score", items=it)
        for n, e, s in play:
            c = sorted((i for i in it if (i["n"], i["e"], i["s"]) == (n, e, s)), key=lambda i: i["cer"] + 1.5 * max(0, .7 - i["sim"]) + .8 * abs(i["ar"] - (acting.aim(e, s) if s == "high" else .57 + acting.lift(e, s))))[:2]; C = [dict(p=i["p"], km=i["km"]) for i in c]; W(CV(n, e, s) + ".json", dict(clips=C)); bank[f"{n}_{e}_{s}"] = dict(tag=tag[n], clips=C)
            log("acting %-28s energy %.2f match %.2f error %.2f pitch %.0f" % (f"{n}_{e}_{s}", c[0]["ar"], c[0]["sim"], c[0]["cer"], c[0]["f0"]))
    W(bp, bank)
    # strong feelings: the real sentence alone reads everything alike, so half of the tries follow a clip in which the same voice acts that feeling (made straight from the real sentence)
    FEEL = ("sad", "scared", "shout", "happy", "worried"); feel = lambda n, e, s: own(lock[n]) and (e in FEEL or s == "high")
    for n, e, s in [x for x in need if feel(*x) and os.path.exists(CV(*x) + ".json")]: bank[f"{n}_{e}_{s}"] = dict(tag=tag[n], clips=[voice_ref.guide(vd, n, lock[n])] + J(CV(n, e, s) + ".json")["clips"][:1]); need.remove((n, e, s)); W(bp, bank)
    for n, e, s in [x for x in need if lock[x[0]].get("guide") == "real" and not feel(*x)]: bank[f"{n}_{e}_{s}"] = dict(tag=tag[n], clips=[voice_ref.guide(vd, n, lock[n])]); need.remove((n, e, s)); W(bp, bank)
    act = [x for x in need if soft(lock[x[0]])]; need = [x for x in need if x not in act]
    if act:
        G = {}  # one set of recordings per character and emotion; the strength only decides which of them is chosen
        for n, e, s in act: G.setdefault((n, e, "all" if lock[n].get("guide") else s), []).append(s)
        it = [dict(j, n=n, e=e, g=g) for n, e, g in G for j in women.jobs(None if lock[n].get("guide") else women.WHO[women.who(lock[n])], ref[n], e, "medium" if g == "all" else g, f"{CV(n, e, g)}_try", 10 if "high" in G[n, e, g] else 7, voice_ref.guide(vd, n, lock[n]) if lock[n].get("guide") else None)]
        gen(cmd="gen", steps=10, jobs=[{k: j[k] for k in ("out", "text", "style", "ref", "secs", "seed", "mood", "mood_text") if k in j} for j in it]); it = judge(cmd="score", items=[dict(p=j["out"], km=women.SAY[j["e"]], ref=j["ref"], n=j["n"], e=j["e"], g=j["g"]) for j in it])
        for (n, e, g), SS in G.items():
            mine = [i for i in it if (i["n"], i["e"], i["g"]) == (n, e, g)]; keep = set()
            for s in SS:
                c = sorted(mine, key=lambda i: women.cost(i, e, s, base[n])); C = [dict(p=i["p"], km=women.SAY[e]) for i in c[:2]]; keep |= {i["p"] for i in c[:2]}; W(CV(n, e, s) + ".json", dict(clips=C)); bank[f"{n}_{e}_{s}"] = dict(tag=tag[n], clips=[voice_ref.guide(vd, n, lock[n])] + C[:1] if own(lock[n]) else C)
                log("mood %-28s energy %.2f (wanted %.2f) match %.2f error %.2f pitch %.0f" % (f"{n}_{e}_{s}", c[0]["ar"], women.aim(e, s), c[0]["sim"], c[0]["cer"], c[0]["f0"]))
            used = {os.path.normpath(x["p"]) for q in glob.glob(f"{os.path.dirname(CV(n, e, g))}/{e}_*.json") for x in J(q)["clips"]}  # another strength may still use a recording from an earlier video
            for i in mine:
                if i["p"] not in keep and os.path.normpath(i["p"]) not in used: os.remove(i["p"])
        W(bp, bank)
    if need:
        it = [dict(p=f"{vd}/moods/{n}_{e}_{s}_{x}.wav", src=c["p"], km=c["km"], ref=ref[n], k=f"{n}_{e}_{s}", n=n, semi=semi(n, e, s)) for n, e, s in need for x, c in enumerate(lib[T(f"{lock[n]['kind']}_{e}_{s}")])]
        for i in it:
            if os.path.exists(i["p"]): os.remove(i["p"])  # made with older voice settings
        change([dict(src=i["src"], out=i["p"], ref=i["ref"], semi=i["semi"]) for i in it])
        for i in it: y, r = sf.read(i["p"], dtype="float32"); r0, r1 = sf.read(i["ref"], dtype="float32"); sf.write(i["p"], lvl(tone.apply(y, r, tone.curve([y], r, r0, r1))), r, subtype="PCM_24")
        it = judge(cmd="score", items=it)
        for k in {i["k"] for i in it}: c = sorted([i for i in it if i["k"] == k], key=lambda i: i["cer"] + max(0, .85 - i["sim"]) * 1.5 - (1.2 if k.endswith("high") else .5) * i["ar"]); bank[k] = dict(tag=tag[c[0]["n"]], clips=[dict(p=i["p"], km=i["km"]) for i in c]); log("mood %-28s energy %.2f match %.2f error %.2f" % (k, c[0]["ar"], c[0]["sim"], c[0]["cer"]))
        W(bp, bank)
        for n, e, s in need:
            C = []
            for x, c in enumerate(bank[f"{n}_{e}_{s}"]["clips"]): q = f"{CV(n, e, s)}_{x}.wav"; os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy2(c["p"], q); C.append(dict(p=q, km=c["km"]))
            W(CV(n, e, s) + ".json", dict(src=[x["p"] for x in lib[T(f"{lock[n]['kind']}_{e}_{s}")]], clips=C))
    if S.get("only_moods"):  # preparing voices, no video
        for w in (gen, judge): w.close()
        log("VOICES READY"); return
    # 4 lines: takes -> score against the actor -> automatic redo of weak ones
    plan_time(L, S); ip = d + "/scored.json"; done = {i["p"]: i for i in J(ip)} if os.path.exists(ip) else {}
    ids = {(l["id"], l["km"], tag[l["speaker"]]) for l in L}  # takes of the very same line and voice from another set (such as the sample) are reused
    for q in glob.glob(vd + "/*/scored.json"): done.update({i["p"]: i for i in J(q) if i["p"] not in done and (i["id"], i["km"], i.get("v")) in ids and os.path.exists(i["p"])})
    done = {k: i for k, i in done.items() if (i["id"], i["km"], i.get("v")) in ids}
    import hashlib
    # the recogniser cannot judge cries of a letter or two, and it spells names its own way
    names = S.get("names", []); errs = lambda l, i: min(i["cer"], .3) if len(l["km"].strip("!?។ ")) <= 4 else max(0, i["cer"] - (.25 if any(n in l["km"] for n in names) else 0))
    normal = {}  # each character's own usual energy, from the recordings of this video
    want = lambda l: l["slot"] - max(0, max((q[1] - q[0] for q in l.get("pauses", [])), default=0) - .25)  # how long the words themselves should take: a long pause of the actor is put in afterwards
    def cost_own(l, i):  # clear words, always the same person, right length, and as much above or below the character's normal as the actor is
        n = l["speaker"]; dev = st(i["f0"], base[n]) if i["f0"] else -9; aim = normal.get(n, .62) + float(np.clip(.6 * (l["a_ar"] - amid[n]), -.12, .14)) + {"high": .04, "medium": 0, "low": -.04}[l["strength"]] + {"sad": -.09, "warm": -.05, "calm": -.04, "shout": .08, "scared": .05, "happy": .03, "angry": .03}.get(l["emotion"], 0)
        if acts(n):  # the feeling first: as far above or below normal as such a feeling is, and a melody that is free to move
            aim = .57 + acting.lift(l["emotion"], l["strength"]) + float(np.clip(.4 * (l["a_ar"] - amid[n]), -.06, .06)); hi = 6 if l["strength"] == "high" else 3  # .57 = normal talk, measured on the approved dating video
            return errs(l, i) + 1.8 * max(0, abs(i["ar"] - aim) - .02) + (1.5 * max(0, i["ar"] - aim - .05) if l["strength"] != "high" else 0) + .03 * abs(dev - .5 * l["a_dev"]) + .12 * max(0, dev - hi) + .12 * max(0, -dev - 3.5) + (2 if i["speech"] > .6 else .6) * max(0, .70 - i["sim"]) + 2.2 * max(0, abs(i["speech"] - l["dur"]) / l["dur"] - .08) + .03 * max(0, 10 - i["hnr"]) + (1 if i["f0"] == 0 else 0)
        return errs(l, i) + 1.6 * max(0, abs(i["ar"] - aim) - .03) + .05 * abs(dev - .4 * l["a_dev"]) + .12 * max(0, dev - 2.5 - max(0, .4 * l["a_dev"])) + .10 * max(0, -dev - 3) + (2 if i["speech"] > .6 else .6) * max(0, .74 - i["sim"]) + 2.2 * max(0, abs(i["speech"] - l["dur"]) / l["dur"] - .08) + .03 * max(0, 11 - i["hnr"]) + (1 if i["f0"] == 0 else 0)
    high = lambda l, i: .25 * max(0, st(i["f0"], base[l["speaker"]]) - (3 if l["strength"] == "high" else 1.5)) if lock[l["speaker"]]["voice"] in DEEP and i["f0"] else 0
    def cost(l, i): return cost1(l, i) + high(l, i) + (.04 * max(0, 14 - i["hnr"]) if S.get("clean") else 0) + (.05 * max(0, 10 - i["hnr"]) + .06 * max(0, i["hnr"] - 15.5) + .05 * max(0, 7.5 - i["rng"]) * (i["speech"] > .7) if S.get("human", True) and not S.get("repeat_old") else 0) + (3 * max(0, abs(i["speech"] - want(l)) / want(l) - .07) if l.get("sync") else 0) + (.5 * studio.squeeze(i["p"]) if S.get("clean") and "woman" not in lock[l["speaker"]]["kind"] else 0)  # "sync": as long as the mouth moves; # "clean": a clean sound counts more; "human" (always on): too smooth or too flat is a robot (the maid, 2026-12-25)
    def cost1(l, i):
        if own(lock[l["speaker"]]): return cost_own(l, i)
        e = i["speech"] - l["dur"]; dev = st(i["f0"], base[l["speaker"]]) if i["f0"] else -9
        gap = max(0, abs(i["ar"] - l["a_ar"]) - .05) * (2.2 if l["strength"] == "high" else 1.2)  # big lines: acting first
        return max(0, errs(l, i) - (.15 if l["strength"] == "high" and len(l["km"]) > 5 else 0)) + gap + (.05 if soft(lock[l["speaker"]]) else .03) * abs(dev - .7 * l["a_dev"]) + .12 * max(0, abs(dev) - (6.5 if soft(lock[l["speaker"]]) else 4.5)) + (1.5 if i["speech"] > .6 else .5) * max(0, .7 - i["sim"]) + (1 if i["sim"] < .4 else 0) + 2.2 * max(0, abs(e) / l["dur"] - .1) + .03 * max(0, 12 - i["hnr"]) + (1 if i["f0"] == 0 else 0)
    pin = {i["p"]: i for l in L if l.get("take") and l["take"] not in done for i in [dict(p=l["take"], km=l["km"], ref=ref[l["speaker"]], id=l["id"], v=tag[l["speaker"]])]}
    if pin: done.update({i["p"]: i for i in judge(cmd="score", items=list(pin.values()))})
    for n in base: q = [i["ar"] for i in done.values() if i["f0"] and any(l["id"] == i["id"] and l["speaker"] == n for l in L)]; normal[n] = float(np.median(q)) if len(q) > 2 else .62
    def best(l):
        if l.get("take"): return done[l["take"]]
        c = [i for i in done.values() if i["id"] == l["id"] and i["km"] == l["km"]]; return min(c, key=lambda i: cost(l, i)) if c else None
    def off(l, i):  # seconds the finished line would still miss its place, after everything the mixer is allowed to do
        m = dict(l); refit(m, i["speech"], allow=S.get("allow_slow", True)); return i["speech"] * float(np.clip(m["dur"] / max(i["speech"], .05), .91, 1.10)) - m["slot"] * m["k"]
    def faults(l, i):  # wrong words, wrong voice, broken sound, wrong length. Low energy is not here: 1,473 recordings showed that more tries do not make a line stronger
        return ["missing"] if i is None else [n for n, bad in (("broken", i["f0"] == 0), ("voice", i["sim"] < .5 and i["speech"] > .6), ("words", errs(l, i) > (.3 if len(l["km"].strip("!?។ ")) <= 4 else .25)), ("length", abs(off(l, i)) > .2)) if bad]
    mine = lambda l: [i for i in done.values() if i["id"] == l["id"] and i["km"] == l["km"]]
    def toolong(l):  # every take is far over: only shorter Khmer helps
        c = mine(l); m = min((off(l, i) for i in c), default=0); return m > .2 and m > 1.5 * float(np.std([i["speech"] for i in c]))
    def again(l): f = faults(l, best(l)); return bool(f) and not (f == ["length"] and toolong(l))
    weak = lambda l: not l.get("take") and bool(faults(l, best(l)))
    # men without a guide keep the first round the user approved
    quota = lambda l: (7 if l["strength"] == "high" else 5) if acts(l["speaker"]) else (6 if l["strength"] == "high" else 4) if own(lock[l["speaker"]]) else (6 if l["strength"] == "high" else 3) if not soft(lock[l["speaker"]]) else 4 if l["strength"] == "high" else 3
    more = S.get("more", 0); quota0 = quota; quota = lambda l: quota0(l) + more + l.get("more", 0)  # "more": extra tries per line for a scene that must be perfect
    if any(not l.get("take") and len(mine(l)) < quota(l) for l in L): gen.wait()  # loading comes first: beside it the helpers fought for the slow drive and doubled the wait
    team = crew(L, S)  # the finishing helpers load beside the voice making
    for rnd in range(3):
        have = lambda l: len(mine(l))
        todo = [l for l in L if not l.get("take") and (again(l) and have(l) < quota(l) + 6 if rnd else have(l) < quota(l))]; jobs, items = [], []
        if not todo: continue
        for l in todo:
            n = quota(l) - have(l) if rnd == 0 else 3; C = bank[f"{l['speaker']}_{l['emotion']}_{l['strength']}"]["clips"]; c0 = sum(i["id"] == l["id"] and i["km"] == l["km"] for i in done.values())
            for q in range(c0, c0 + n):
                c = C[(q + l["id"]) % len(C)] if acts(l["speaker"]) else C[(q // 2) % len(C)]; o = f"{d}/takes/{l['id']:04d}_{hashlib.md5((l['km'] + l['emotion'] + l['strength'] + tag[l['speaker']]).encode()).hexdigest()[:6]}_{q}.wav"
                jobs.append(dict(out=o, text=l["km"], ref=ref[l["speaker"]], **(dict(mood=c["p"], mood_text=c["km"]) if "p" in c else c), secs=max(1.6, l["dur"] * 1.8), seed=q)); items.append(dict(p=o, km=l["km"], ref=ref[l["speaker"]], id=l["id"], v=tag[l["speaker"]]))
        log("round %d: %d lines, %d takes" % (rnd + 1, len(todo), len(jobs))); gen(cmd="gen", steps=10, jobs=jobs)
        big = [j["out"] for j in jobs for l in todo if os.path.basename(j["out"]).startswith("%04d_" % l["id"]) and l["strength"] == "high" ]; by = {l["id"]: l for l in todo}
        big = [p for p in big if not soft(lock[by[int(os.path.basename(p)[:4])]["speaker"]]) and lock[by[int(os.path.basename(p)[:4])]["speaker"]]["voice"] not in DEEP]  # women and children: the take stays exactly as it was spoken
        if big:
            with ProcessPoolExecutor(profile()["helpers"]) as ex: list(ex.map(livelier, big, chunksize=2))
        for i in judge(cmd="score", items=items): done[i["p"]] = i
        if S.get("clean") and team:  # the same measurement as in cost(), done by the helpers instead of one after another
            men = [i["p"] for i in items if "woman" not in lock[by[i["id"]]["speaker"]]["kind"]]
            try: studio.known.update(zip(men, list(team.map(studio.squeeze, men, chunksize=4))))
            except BrokenProcessPool: team = None
        who = {l["id"]: l["speaker"] for l in L}
        for n in base: q = [i["ar"] for i in done.values() if who.get(i["id"]) == n and i["f0"]]; normal[n] = float(np.median(q)) if len(q) > 2 else .62
        W(ip, list(done.values()))
    for w in (gen, judge): w.close()
    P = {}
    for l in L: i = best(l); P[l["id"]] = dict(i, speaker=l["speaker"], a_ar=l["a_ar"], a_dev=l["a_dev"], dev=round(st(i["f0"], base[l["speaker"]]), 1), weak=weak(l), faults=[] if l.get("take") else faults(l, i), long=not l.get("take") and toolong(l))
    # energy inside the video: is this line as far above the character's own normal as the actor's is above theirs?
    mid = {n: [np.median([P[l["id"]][k] for l in L if l["speaker"] == n]) for k in ("a_ar", "ar")] for n in base}
    for l in L: i = P[l["id"]]; m = mid[l["speaker"]]; i["lift"], i["a_lift"] = round(float(i["ar"] - m[1]), 2), round(float(l["a_ar"] - m[0]), 2); i["soft"] = i["a_lift"] - i["lift"] > .12
    W(d + "/picked.json", list(P.values()))
    for l in L:
        i = P[l["id"]]; log("%4s %-10s %-7s %-6s energy %.2f/%.2f pitch %+.1f/%+.1f error %.2f match %.2f clarity %4.1f %s| %s | %s" % (l["id"], l["speaker"], l["emotion"], l["strength"], i["ar"], l["a_ar"], i["dev"], l["a_dev"], i["cer"], i["sim"], i["hnr"], ("WEAK " + "+".join(i["faults"]) + " " if i["weak"] else "") + ("SOFT " if i["soft"] else "") + ("LONG: shorten the Khmer " if i["long"] or (i["speech"] > l["dur"] * 1.18 and not l.get("take")) else ""), l["km"], i["heard"]))
    W(d + "/feeling.json", acting.check_feeling(L, P, log))
    # 5 mix
    for l in L: refit(l, P[l["id"]]["speech"], allow=S.get("allow_slow", True))
    r = mix(vd, S, L, P, out, lock, team); W(d + "/mix_report.json", r); v = list(P.values())
    log("lines %d, weak %d, softer than the scene %d | error %.2f match %.2f clarity %.1f | energy follows actor r=%.2f, mean gap %.2f | end within 0.1 s: %d" % (len(L), sum(i["weak"] for i in v), sum(i["soft"] for i in v), np.median([i["cer"] for i in v]), np.median([i["sim"] for i in v]), np.median([i["hnr"] for i in v]), np.corrcoef([i["ar"] for i in v], [i["a_ar"] for i in v])[0, 1] if len(v) > 2 else 0, np.mean([abs(i["ar"] - i["a_ar"]) for i in v]), sum(abs(x["end_err"]) <= .1 for x in r["lines"])))
    log("FINISHED", out)


if __name__ == "__main__": main(*sys.argv[1:4])
