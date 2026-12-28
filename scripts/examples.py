"""The user's Emotion_examples: HOW a feeling sounds. Never whose voice it is.
female/ for women, man/ uncle/ grandpa/ for men, kid/ for children. A man is never led by a woman's clip: he then sounds like a woman, even in his own voice (user, 2026-12-24).
Every character first gets the example turned into his own voice at his own pitch, and that clip leads the line. Only a clip that already IS this character's voice is used as it is."""
import json, math, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); J = lambda p: json.load(open(ROOT + "/" + p, encoding="utf-8")); _c = {}
def lib(who):
    if who not in _c: _c[who] = J(f"Emotion_examples/{who}/examples.json")
    return _c[who]
# whose examples a character looks at, first to last. Children have only sad, scared and happy of their own: the rest comes from the women's folder, whose pitch is near theirs
LOOK = {"woman": ["female"], "old woman": ["female"], "man": ["man", "uncle"], "uncle": ["uncle", "man"], "old man": ["grandpa", "uncle", "man"], "boy": ["kid", "female"], "girl": ["kid", "female"]}
MID = {"female": 262., "man": 137., "uncle": 121., "grandpa": 126., "kid": 351.}  # usual pitch of each folder: how far a clip lies above or below it is kept, at 60 %
# feeling of a line -> folders, women | men and children
W = {"calm": ["normal_talk"], "curious": ["normal_talk"], "warm": ["loving"], "sad": ["sad"], "happy": ["happy"], "laugh": ["shy_laugh"], "mock": ["laughing_at_people"], "worried": ["worried"], "annoyed": ["sad_annoyed", "annoyed_in_love"], "angry": ["annoyed_and_angry"], "shout": ["mad_and_crying", "annoyed_and_angry"], "scared": ["scared"], "amazed": ["shocked"], "beg": ["begging_SPECIAL"], "whisper": ["whispering", "quiet_hiding"], "tired": ["tired"]}
M = {"calm": ["normal_talk"], "curious": ["normal_talk"], "warm": ["loving"], "sad": ["sad"], "happy": ["happy"], "laugh": ["laughing"], "mock": ["laughing"], "worried": ["worried"], "annoyed": ["annoyed"], "angry": ["angry_shouting"], "shout": ["calling_out", "angry_shouting"], "scared": ["scared_for_his_life"], "amazed": ["shocked"], "beg": ["begging"], "whisper": ["whispering"], "tired": ["tired"]}
FEELINGS = list(W)
ANIME = {"calm": "normal", "curious": "normal", "warm": "warm", "sad": "sad", ("sad", "high"): "after_crying", "happy": "happy", "laugh": "after_laughing", "mock": "cold", "worried": "worried", "annoyed": "angry", "angry": "angry", ("angry", "high"): "mad", "shout": "mad", "scared": "afraid", "amazed": "shocked", "beg": "begging", "whisper": "whispering", "tired": "sad"}
# voices the approved clips were recorded with: (voice, semitones) -> clip numbers
SAME = {("6", 3.5): lambda i: 41 <= i <= 53, ("13", 0): lambda i: 61 <= i <= 68, ("4", 0): lambda i: 71 <= i <= 78 and i != 74, ("15", 0): lambda i: i == 74, ("8", 0): lambda i: 81 <= i <= 83, ("7", 0): lambda i: 84 <= i <= 86, ("19", 0): lambda i: i in (29, 30)}
num = lambda c: int("".join(x for x in c["id"] if x.isdigit()) or 0)
def person(c): return "uncle" if c.get("type") == "mature man" and not c.get("lead") else c["kind"]
def is_his(c, clip): f = SAME.get((str(c["voice"]), c.get("semitones") or 0)); return bool(f and f(num(clip)) and (clip["folder"] != "female" or str(c["voice"]) == "19"))


def folders(who, e, s):
    if who != "female": return ["annoyed"] if e == "angry" and s != "high" else ["happy"] if who == "kid" and e in ("laugh", "mock") else M[e]  # medium anger is a firm voice, not a shout
    return ["scared_for_her_life", "scared"] if e == "scared" and s == "high" else ["annoyed_and_angry", "mad_and_crying"] if e == "angry" and s == "high" else ["sad_annoyed", "annoyed_and_angry"] if e == "angry" else W[e]


def clips(c, e, s="medium", n=4):
    """clips that show character c (his entry of voice_lock.json) how to say a line with this feeling"""
    if s == "low" and e not in ("sad", "warm", "whisper", "tired", "beg", "worried"): e = "calm"  # people do not act at full power in every line
    if str(c["voice"]).startswith("anime_"):  # Chinese-anime voices act everything themselves (scripts/anime_voices.py), nobody else leads them
        X = J("locked_voices/own_%s_0/clips.json" % c["voice"])[ANIME.get((e, s)) or ANIME[e]]["clips"]; return [dict(x, folder="anime", his=True, semi=0, p=ROOT + "/" + x["p"]) for x in X][:n]
    own = J("locked_voices/main_girl_12d/clips.json") if str(c["voice"]) == "19" else {}; out = []
    for who in LOOK[person(c)]:
        for f in folders(who, e, s):
            out += [dict(x, folder=who, raw_ok=True) for x in own.get(f, [])] + [dict(x, folder=who) for x in lib(who).get(f, {}).get("clips", [])]
        if out: break
    assert out, f"no example for {person(c)} {e}"
    q = "locked_voices/own_%s_%g/clips.json" % (c["voice"], c.get("semitones") or 0)  # the same feelings acted straight in this man's own voice (scripts/own_acting.py): no voice changer, so nothing gets rough or flat
    if LOOK[person(c)][0] in ("female", "man", "uncle", "grandpa") and os.path.exists(ROOT + "/" + q): out += [dict(x, folder="female" if LOOK[person(c)][0] == "female" else "uncle", raw_ok=True) for f in folders(LOOK[person(c)][0], e, s) for x in J(q).get(f, {}).get("clips", [])]
    for x in out: x["his"] = bool(x.get("raw_ok")) or is_his(c, x); x["semi"] = round(.6 * 12 * math.log2(x["hz"] / MID[x["folder"]]), 1); x["p"] = ROOT + "/" + x["p"]; x["text"] = x.get("text") or x["km"]
    mine = [x for x in out if x["his"]]; return (mine + [x for x in out if not x["his"]])[:n]


if __name__ == "__main__":
    for t, k, v, sm in (("young woman", "woman", "19", 0), ("mature woman", "woman", "9", 0), ("young man", "man", "6", 3.5), ("young man", "man", "17", 0), ("mature man", "man", "13", 0), ("old man", "old man", "4", 0), ("boy", "boy", "7", 0), ("girl", "girl", "8", 1)):
        c = dict(type=t, kind=k, voice=v, semitones=sm); print("\n%s, voice %s" % (t, v))
        for e in FEELINGS:
            for s in ("medium", "high"):
                x = clips(c, e, s); assert all(os.path.exists(i["p"]) and i["text"] for i in x); assert k in ("woman", "old woman", "boy", "girl") or all(i["folder"] != "female" for i in x)
                print("  %-8s %-6s %s" % (e, s, "  ".join("%s/%s%s" % (i["folder"], i["id"], " own" if i["his"] else " %+.1f" % i["semi"]) for i in x)))
