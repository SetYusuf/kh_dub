"""Who gets which voice. Every character gets the user's sample that fits their age and sex, moved a little up or down, so nobody sounds like anybody else.
  .venv python scripts/casting.py <video_dir>
reads <video_dir>/characters.json: {"series": "name of the story", "people": {"Lin": {"type": "boy", "who": "eldest son", "lead": false, "hz": 250, "lines": 10, "voice": "7"}}}
  type: small boy, small girl, boy, girl, teen boy, teen girl, young man, young woman, mature man, mature woman, old man, old woman, animal (add "voice": the animal's sample)
  hz (the actor's own usual pitch), lines, voice (forces a sample) and semitones (forces how far it is moved) may be left out.
writes <video_dir>/voice_lock.json and remembers everybody in characters/<series>.json: in part 2, 3, ... the same people get exactly the same voices."""
import os, sys, json, hashlib, itertools, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import ROOT
# usual pitch of each kind of person, and how far a sample may be moved (semitones). Moving is done by playing speed only: it changes size and pitch together, as in a bigger or smaller person
# (children come out 2 semitones higher than their sample, measured 2026-12-24, so they aim lower)
HZ = {"small boy": 290, "small girl": 300, "boy": 250, "girl": 272, "teen boy": 175, "teen girl": 255, "young man": 135, "young woman": 230, "mature man": 118, "mature woman": 208, "old man": 112, "old woman": 178}
CHILD = ("small boy", "small girl", "boy", "girl"); MOVE = lambda t, m=0: (1 if m < 0 else 2) if t in CHILD else 1.5  # a child lowered further sounds like an old man acting a child (user, 2026-12-24)
KIND = {"small boy": "boy", "small girl": "girl", "boy": "boy", "girl": "girl", "teen boy": "man", "teen girl": "woman", "young man": "man", "young woman": "woman", "mature man": "man", "mature woman": "woman", "old man": "old man", "old woman": "old woman", "animal": "boy"}
st = lambda a, b: 12 * math.log2(a / b); J = lambda p: json.load(open(p, encoding="utf-8"))

# main characters always use their own sample, as in the dating video whose leads stand out (user, 2026-12-24), and are never moved; everybody else is 2 dB further back
LEAD = {"young woman": "19", "mature woman": "5", "teen girl": "19", "young man": "6", "mature man": "6", "boy": "7", "small boy": "7", "girl": "8", "small girl": "8"}


def want(c):  # between the usual pitch of such a person and what this actor does
    h = HZ.get(c["type"]); return h if h is None or not c.get("hz") else h * 2 ** (max(-3, min(3, st(c["hz"], h))) * .5 / 12)


# Chinese anime (characters.json: "style": "chinese anime") has its own voices, each only for the person its file is named after; movies and dramas never get them (user, 2026-12-26)
ROLES = ("male_main", "male_villain", "male_king", "male_master", "male_bg", "female_main", "female_teen", "female_villain", "female_young", "female_bg1", "female_bg2", "old_woman", "kid",
         "female_quiet", "female_silent", "female_mom", "female_auntie", "female_grandma", "female_sidevillain", "male_extra", "male_fat", "male_friend", "male_grandpa", "male_oldvillain", "male_sidevillain", "kid2")  # second row: the user's files of 2026-12-27
ANIME = {"young man": "male_bg", "teen boy": "male_bg", "mature man": "male_bg", "old man": "male_master", "teen girl": "female_teen", "young woman": "female_bg1", "mature woman": "female_bg2", "old woman": "old_woman", "boy": "kid", "girl": "kid", "small boy": "kid", "small girl": "kid"}  # when no role is given


def anime(n, c, used):
    r = c.get("role") or ({"young man": "male_main", "young woman": "female_main", "teen girl": "female_teen"}.get(c["type"]) if c.get("lead") else None) or ANIME.get(c["type"]); assert r in ROLES, f"{n}: role must be one of {ROLES}"
    near = [u["semitones"] for u in used if u["voice"] == "anime_" + r]; assert not near or "bg" in r or r in ("kid", "kid2", "old_woman", "male_extra", "female_auntie") or c.get("cameo"), f"{n}: {r} already belongs to another character of this story: give a background role"
    m = float(c["semitones"]) if c.get("semitones") is not None else next((m for m in (0., 1., -1., 1.5) if all(abs(m - x) >= 1 for x in near) and not (m < 0 and r.startswith("male"))), 1.5); return "anime_" + r, m  # several background people: a slightly smaller or bigger person, men never deeper


def pick(c, V, used):
    best = None
    for k, v in V.items():
        if v.get("set"): continue  # Chinese-anime voices
        if c.get("voice") and k != str(c["voice"]) or not c.get("voice") and c["type"] not in v["fits"]: continue
        if k in ("5", "6", "19") and not c.get("lead"): continue
        if k == "1" and any(u["voice"] == "19" for u in used) or k == "19" and any(u["voice"] == "1" for u in used): continue  # 19 was made from 1: one person  # the user keeps these two for the main woman and the main man
        if k == "18" and not c.get("voice"): continue  # the roughest recording in the folder: "$5 mic" (user, 2026-12-25)
        near = [u for u in used if u["voice"] == k]
        for m in [x / 2 for x in range(-6, 7)]:
            if c.get("lead") and k in ("5", "6", "19") and m and c.get("semitones") is None: continue
            if abs(m) > MOVE(c["type"], m) or c.get("semitones") is not None and m != c["semitones"]: continue
            if m < 0 and "man" in KIND[c["type"]] and "woman" not in KIND[c["type"]] and c.get("semitones") is None: continue  # a man made deeper sounded wrong and weak on a phone (user, 2026-12-25)
            gap = min((abs(m - u["semitones"]) for u in near), default=9)
            if gap < 1.5: continue
            s = 2.0 * v["fits"].get(c["type"], 0) + .12 * abs(m) + (.16 * abs(st(v["hz"] * 2 ** (m / 12), want(c))) if want(c) else 0) + (.5 * len(near) if c["type"] not in CHILD else .1 * len(near)) + max(0, 2.5 - gap) * .2
            if best is None or s < best[0]: best = (s, k, m)
    assert best, f"no free sample left for a {c['type']}: add a recording to Voice_folder or voices_map.json"
    return best


def cast(vd):
    C = J(vd + "/characters.json"); V = J(ROOT + "/voices_map.json"); sp = f"{ROOT}/characters/{C['series']}.json"; old = J(sp) if os.path.exists(sp) else {}; lock = {}; sha = lambda k: hashlib.md5(open(f"{ROOT}/{V[k]['file']}", "rb").read()).hexdigest()
    for n in C["people"]:
        if n in old:
            assert sha(old[n]["voice"]) == old[n]["sample"], f"the recording of {n} was changed: put {V[old[n]['voice']]['file']} back, or part 2 will sound different"
            lock[n] = old[n]
    used = list(old.values())
    if "anime" in C.get("style", ""):
        for n, c in sorted(((n, c) for n, c in C["people"].items() if n not in old), key=lambda x: -x[1].get("lines", 0)):
            k, m = anime(n, c, used); kid = k.startswith("anime_kid"); kd = KIND[c["type"]]; lock[n] = dict(voice=k, semitones=m, formant=1.0, way="own", kind=kd, type=c["type"], who=c.get("who", ""), role=k[6:], lead=bool(c.get("lead")), gain=c.get("gain", -2 if "bg" in k or k == "anime_male_extra" else 0), sample=sha(k)); used.append(lock[n])  # "gain" in cast.json: people of a crowd never talk at one level (user, 2026-12-25, 2026-12-27)
            assert kid or ("woman" in kd) == (k[6:].startswith("female") or k.endswith("old_woman")), f"{n}: {k} does not fit a {c['type']}"
        C = dict(C, people={})
    taken = {u["voice"] for u in used}
    for n, c in sorted(C["people"].items(), key=lambda x: -x[1].get("lines", 0)):  # two leads of one kind: the one with more lines gets the sample
        if n not in old and c.get("lead") and not c.get("voice") and LEAD.get(c["type"]) and LEAD[c["type"]] not in taken: c["voice"] = LEAD[c["type"]]; taken.add(c["voice"])
    for n, c in sorted(((n, c) for n, c in C["people"].items() if n not in old), key=lambda x: (x[1].get("semitones") is None, not x[1].get("lead"), -x[1].get("lines", 0))):
        if c.get("lead") and c["type"] == "young man" and c["voice"] == "6":  # approved by the user as perfect on 2026-12-23: exactly these settings
            import voice_ref; lock[n] = dict(voice_ref.preset("young man lead"), type=c["type"], who=c.get("who", ""), lead=True, sample=sha("6")); used.append(lock[n]); continue
        _, k, m = pick(c, V, used); lock[n] = dict(voice=k, semitones=m, formant=1.0, way="own", kind=KIND[c["type"]], type=c["type"], who=c.get("who", ""), lead=bool(c.get("lead")), gain=V[k].get("gain", 0) if c.get("lead") else -2, sample=sha(k)); used.append(lock[n])
    os.makedirs(ROOT + "/characters", exist_ok=True); json.dump({**old, **lock}, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); json.dump(lock, open(vd + "/voice_lock.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for n, c in lock.items(): print("%-14s %-13s %-28s %+.1f  about %d Hz%s" % (n, c["type"], os.path.basename(V[c["voice"]]["file"]), c["semitones"], V[c["voice"]]["hz"] * 2 ** (c["semitones"] / 12), "  (from the earlier part)" if n in old else ""))
    return lock


if __name__ == "__main__": cast(sys.argv[1].rstrip("/\\"))
