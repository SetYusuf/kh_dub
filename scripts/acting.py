"""Performances: HOW a line is said. For every kind of person, feeling and strength a few short acted Khmer clips, made once and kept in moods/acting/ for every video.
They only lend their acting (melody, breath, force). The voice that is heard is always the user's own sample."""
import os, json
# measured 2026-12-24: a direction written in Khmer is read out loud (84% wrong words), so directions are English; the user's ear must check for a foreign accent
KIND = {"girl": "A little girl", "boy": "A little boy", "woman": "A grown woman", "man": "A grown man", "old woman": "An old woman", "old man": "An old man"}
ACT = {"angry": "furious, shouting, voice breaking with anger", "sad": "crying, sobbing, trembling voice, about to break down", "happy": "overjoyed, excited, laughing", "calm": "relaxed, quiet everyday talk", "scared": "terrified, panicking, breathless", "amazed": "shocked, gasping, cannot believe it",
       "shout": "shouting urgently at the top of the voice", "curious": "curious, playful, asking", "worried": "worried, anxious, breathing fast", "warm": "tender, loving, soft, smiling"}
MILD = {"angry": "annoyed, sharp, scolding", "sad": "sad, sighing, close to tears", "happy": "happy, smiling, light laugh", "scared": "frightened, breathless", "amazed": "surprised", "shout": "calling out loudly"}
say = lambda e, s: (ACT if s == "high" else {**ACT, **MILD})[e] + (", quiet" if s == "low" else "")
# how far above or below the character's own normal energy a line with this feeling should be
# (2026-12-24: the user rejected scenes in which everybody shouted. Feeling is not loudness: most lines are normal talk, "medium" anger is a firm voice, only "high" is loud)
LIFT = {"angry": .10, "shout": .15, "happy": .08, "scared": .08, "amazed": .08, "curious": .0, "worried": -.02, "warm": -.10, "sad": -.10, "calm": -.10, "laugh": .08, "mock": .04, "annoyed": .04, "beg": -.02, "whisper": -.20, "tired": -.14}
lift = lambda e, s: LIFT[e] * ({"high": 1, "medium": .2, "low": -.3}[s] if LIFT[e] > 0 else {"high": .6, "medium": 1, "low": 1.3}[s])
AIM = {"angry": .95, "sad": .60, "happy": .88, "calm": .48, "scared": .90, "amazed": .85, "shout": 1.0, "curious": .65, "worried": .72, "warm": .50}  # energy each feeling should reach; "medium" sits closer to normal talk
aim = lambda e, s: AIM[e] + ({"high": 0, "medium": -.12, "low": -.2}[s] if AIM[e] > .6 else {"high": .04, "medium": -.04, "low": -.08}[s])
UP = {"angry": 2, "shout": 3, "happy": 2.5, "scared": 3, "amazed": 2.5, "curious": 1}; up = lambda e, s: UP.get(e, 0) * {"high": 1, "medium": .4, "low": 0}[s]  # strong feelings are spoken higher
LIB = "moods/acting/library.json"; KEEP = 3


def get(want, gen, judge, ref, log=print):
    from auto_dub import TEXT
    lib = json.load(open(LIB, encoding="utf-8")) if os.path.exists(LIB) else {}; key = lambda k, e, s: f"{k}_{e}_{s}".replace(" ", "_"); lack = sorted(x for x in want if key(*x) not in lib)
    if lack:
        log(len(lack), "new performances for the library")
        it = [dict(p=f"moods/acting/{key(k, e, s)}_{q}.wav", km=TEXT[e], ref=ref, x=key(k, e, s), style=f"{KIND[k]}, {say(e, s)}", q=q, e=e, s=s) for k, e, s in lack for q in range(6)]
        gen(cmd="gen", steps=10, jobs=[dict(out=i["p"], text=i["km"], style=i["style"], secs=8, seed=i["q"]) for i in it]); it = judge(cmd="score", items=it)
        for k, e, s in lack:
            c = sorted((i for i in it if i["x"] == key(k, e, s) and i["speech"] > .8 and i["f0"]), key=lambda i: 1.2 * i["cer"] + abs(i["ar"] - aim(e, s)) + .03 * max(0, 11 - i["hnr"])); assert c, "no usable performance for " + key(k, e, s)
            lib[key(k, e, s)] = [dict(p=i["p"], km=i["km"], ar=round(i["ar"], 2), cer=i["cer"], f0=round(i["f0"])) for i in c[:KEEP]]; log("performance %-24s energy %.2f (wanted %.2f) error %.2f" % (key(k, e, s), c[0]["ar"], aim(e, s), c[0]["cer"]))
        os.makedirs(os.path.dirname(LIB), exist_ok=True); json.dump(lib, open(LIB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return {x: [dict(p=c["p"], km=c["km"]) for c in lib[key(*x)]] for x in want}
 


# ---- real talk: how Cambodians speak when nobody reads anything ----
TALK = "moods/talk/library.json"  # made by scripts/talk_library.py from everyday conversations (CC BY 4.0, credit: seanghay/km-speech-corpus)
LOUD = ("angry", "shout", "scared", "amazed", "happy", "sad")  # with strength high: real people who are really mad, crying, shocked; a performance only where nobody real fits


name = lambda k, e, s: f"{'man' if k in ('man', 'old man') else 'woman'}_{e}" + ("_high" if s == "high" and e in LOUD else "")
def source(k, e, s, talk): return "talk" if talk.get(name(k, e, s)) else "perform"


def guides(want, gen, judge, ref, log=print):
    """(kind, feeling, strength) -> clips that show how to say it."""
    talk = json.load(open(TALK, encoding="utf-8")) if os.path.exists(TALK) else {}; T = [x for x in want if source(*x, talk) == "talk"]; P = {x for x in want if x not in T}; out = get(P, gen, judge, ref, log) if P else {}
    for k, e, s in T: out[k, e, s] = [dict(p=c["p"], km=c["km"]) for c in talk[name(k, e, s)][:3]]
    log("acting: %d feelings from real talk, %d performed" % (len(T), len(P))); return out


# ---- the two checks every video goes through ----
QUIET = ("calm", "warm", "whisper", "tired"); STRONG = ("angry", "shout", "scared", "amazed", "happy", "laugh")


def check_labels(L, amid, log=print):
    """Before dubbing: does the written feeling fit what the real actor does? L needs a_ar (energy) and a_dev (pitch against the actor's own middle)."""
    odd = []
    for l in L:
        up = l["a_ar"] - amid[l["speaker"]]
        if l["emotion"] in QUIET and up > .12 and l["a_dev"] > 2: odd.append((l, "the actor is much stronger"))
        elif l["emotion"] in STRONG and l["strength"] == "high" and up < -.12 and l["a_dev"] < 0: odd.append((l, "the actor is quiet here"))
    for l, why in odd: log("CHECK THE FEELING of line %s %s: written %s/%s, but %s | %s" % (l["id"], l["speaker"], l["emotion"], l["strength"], why, l["km"]))
    n = {}; [n.update({l["emotion"]: n.get(l["emotion"], 0) + 1}) for l in L]
    if len(L) >= 20 and max(n.values()) > .6 * len(L): log("CHECK THE FEELINGS: %d of %d lines have the same one (%s)" % (max(n.values()), len(L), max(n, key=n.get)))
    return [l["id"] for l, _ in odd]


def check_feeling(L, P, log=print):
    """After dubbing: energy and pitch of strong lines minus quiet lines, each speaker against their own middle. The reading robot of 2026-12-24 had .02 and 0.9."""
    import numpy as np
    st = lambda a, b: 12 * np.log2(a / b); R = [(l, P[l["id"]]) for l in L if P[l["id"]]["f0"]]; mid = {n: [np.median([i[k] for l, i in R if l["speaker"] == n]) for k in ("ar", "f0")] for n in {l["speaker"] for l, _ in R}}
    g = {"strong": [], "quiet": []}
    for l, i in R:
        k = "strong" if l["emotion"] in STRONG and l["strength"] != "low" else "quiet" if l["emotion"] in QUIET + ("sad",) else None
        if k: m = mid[l["speaker"]]; g[k].append((i["ar"] - m[0], st(i["f0"], m[1])))
    if min(len(x) for x in g.values()) < 3: log("FEELING: too few lines to measure"); return None
    e, f = np.mean(g["strong"], 0) - np.mean(g["quiet"], 0); flat = e < .08; log("FEELING %s: strong lines are %+.2f in energy and %+.1f semitones above quiet ones%s" % ("FLAT" if flat else "ok", e, f, ". This sounds like a robot reading: do not hand it over" if flat else "")); return dict(energy=round(float(e), 3), pitch=round(float(f), 2), flat=bool(flat))
