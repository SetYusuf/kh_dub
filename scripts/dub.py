"""Khmer dub pipeline helper. Every stage reads <video>/voice_lock.json (character -> sample, pitch, pace).
python dub.py refs  <video_dir>            one locked reference per character, made from the user's sample
python dub.py bank  <video_dir>            jobs for the emotional references   -> bank/omni.json, bank/vc.json, bank/items.json
python dub.py bankpick <video_dir>         keep the best emotional reference per character + emotion
python dub.py lines <video_dir> <set> [n]  jobs for the lines of <set>/script.json (n takes)"""
import os, sys, json, numpy as np, librosa, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(p, encoding="utf-8"))
def W(p, x): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(x, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
lvl = lambda y: np.clip(y * (0.09 / np.sqrt((y[np.abs(y) > 0.05 * np.abs(y).max()] ** 2).mean())), -.98, .98)


def keep(p, it):  # finished scores are reused, only new takes get scored
    old = {x["p"]: x for x in J(p) if "cer" in x} if os.path.exists(p) else {}
    return [old.get(x["p"], x) if old.get(x["p"], x)["km"] == x["km"] else x for x in it]


def check_lock(lock, vm):
    leads = [c for c in lock.values() if c.get("lead")]
    for n, c in lock.items():
        assert c["voice"] in vm, f"{n}: unknown voice"
        assert (c["voice"] in "56") == bool(c.get("lead")), f"{n}: voices 5 and 6 are for the two leads only"
    assert len({c["voice"] for c in leads}) == len(leads), "two leads share a voice"
    for v in vm.values(): assert os.path.exists(os.path.join(ROOT, v["file"])), "missing sample " + v["file"]


if __name__ == "__main__":
    cmd, vd = sys.argv[1], sys.argv[2].rstrip("/\\"); lock, vm = J(vd + "/voice_lock.json"), J(ROOT + "/voices_map.json"); check_lock(lock, vm)
    R = lambda c: f"{vd}/refs/{c}.wav"
    if cmd == "refs":
        import parselmouth
        from parselmouth.praat import call
        for n, c in lock.items():
            v = vm[c["voice"]]; y = librosa.load(os.path.join(ROOT, v["file"]), sr=24000, offset=v["start"], duration=v["end"] - v["start"])[0]
            if c["semitones"] or c["formant"] != 1:  # PSOLA keeps formants, so no chipmunk effect
                f = librosa.pyin(y, fmin=65, fmax=450, sr=24000)[0]; m = np.nanmedian(f)
                y = call(parselmouth.Sound(y.astype("float64"), 24000), "Change gender", 65, 500, c["formant"], m * 2 ** (c["semitones"] / 12), 1.0, 1.0).values[0]
            os.makedirs(vd + "/refs", exist_ok=True); sf.write(R(n), lvl(y), 24000, subtype="PCM_24"); print(n, "voice", c["voice"], "%.1fs" % (len(y) / 24000))
    if cmd == "bank":
        P = J(vd + "/bank_plan.json"); a, b, it = [], [], []
        for k in P["banks"]:
            t, n = P["texts"][k["emo"]], f"{k['char']}_{k['emo']}"
            y = np.concatenate([np.pad(librosa.load(vd + "/work/voice.wav", sr=24000, offset=s, duration=e - s)[0], (0, 2400)) for s, e in k["spans"]])
            os.makedirs(vd + "/bank", exist_ok=True); g = f"{vd}/bank/guide_{n}.wav"; sf.write(g, lvl(y), 24000)
            for s in range(P["takes"]):
                r, o = f"{vd}/bank/raw/{n}_{s}.wav", f"{vd}/bank/vc/{n}_{s}.wav"
                a.append(dict(out=r, text=t, ref=g, ref_text=k["zh"], seed=s)); b.append(dict(src=r, out=o, ref=R(k["char"]), semi=k["semi"]))
                it.append(dict(p=o, km=t, ref=R(k["char"]), key=n))
        W(vd + "/bank/omni.json", a); W(vd + "/bank/vc.json", b); W(vd + "/bank/items.json", keep(vd + "/bank/items.json", it)); print(len(a), "bank takes")
    if cmd == "bankpick":
        P = J(vd + "/bank_plan.json"); it = J(vd + "/bank/items.json"); sel = {}
        calm = {"sad", "warm", "worried"}
        for k in P["banks"]:
            n = f"{k['char']}_{k['emo']}"; c = [x for x in it if x["key"] == n]
            s = lambda x: x["cer"] - x["sim"] * .8 - (0 if k["emo"] in calm else x["ar"] * .8)
            x = min(c, key=s); e = librosa.load(x["p"], sr=24000)[0]; e = librosa.effects.trim(e, top_db=35)[0]; q = librosa.load(R(k["char"]), sr=24000)[0]
            p = f"{vd}/refs/{n}.wav"; sf.write(p, lvl(np.concatenate([q, np.zeros(4800), e])), 24000, subtype="PCM_24")
            sel[n] = dict(ref=p, ref_text=vm[lock[k["char"]]["voice"]]["text"] + " " + P["texts"][k["emo"]], cer=x["cer"], sim=x["sim"], ar=x["ar"], take=x["p"])
            print("%-20s cer %.2f sim %.2f energy %.2f" % (n, x["cer"], x["sim"], x["ar"]))
        W(vd + "/refs/bank.json", sel)
    if cmd == "lines":
        d = f"{vd}/{sys.argv[3]}"; n = int(sys.argv[4]) if len(sys.argv) > 4 else 3; B = J(vd + "/refs/bank.json"); a, it = [], []
        for l in J(d + "/script.json")["lines"]:
            old = [x for x in (J(d + "/items.json") if os.path.exists(d + "/items.json") else []) if x["id"] == l["id"] and x["km"] == l["km"] and "cer" in x]
            it += [x for x in old if not os.path.basename(x["p"]).startswith("%03d_%d" % (l["id"], l.get("ver", 0)))]
            if not l.get("ver") and old: it += [x for x in old if x not in it]; continue  # good line: keep it as it is
            b = B[f"{l['speaker']}_{l['emotion']}"]
            for s in range(n):
                o = f"{d}/takes/{l['id']:03d}_{l.get('ver', 0)}{s}.wav"
                a.append(dict(out=o, text=l["km"], ref=b["ref"], ref_text=b["ref_text"], dur=round((l["end"] - l["start"]) * 1.06 + (.12, .25, .4, .55)[s % 4] if l.get("ver") else max(.7, l["end"] - l["start"]), 2), seed=s + 10 * l.get("ver", 0)))
                it.append(dict(p=o, km=l["km"], ref=R(l["speaker"]), id=l["id"]))
        W(d + "/omni.json", a); W(d + "/items.json", keep(d + "/items.json", it)); print(len(a), "takes")
