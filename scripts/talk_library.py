"""Real everyday Khmer talk, sorted by feeling -> moods/talk/. It lends only the way of speaking; the voice heard is always the user's own sample.
.venv python scripts/talk_library.py <scored.json>   (items from worker_judge "score", plus raw = the original text)"""
import sys, os, json, re, shutil; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import ROOT; os.chdir(ROOT)
# energy, valence (0 bad - 1 good), words that belong to the feeling
WANT = {"calm": (.45, .50, "ចឹង|ទេ|ណា"), "warm": (.50, .62, "អរគុណ|ស្រឡាញ់|កូន|ម៉ែ|ម៉ាក់|អូន"), "sad": (.42, .36, "យំ|ស្ដាយ|ស្តាយ|នឹក|ឈឺ|ខូចចិត្ត|សោក"), "worried": (.55, .40, "ខ្លាច|បារម្ភ|ម៉េច|អត់ ដឹង|មិន ដឹង"), "curious": (.58, .55, "ម៉េច|អី|មែនអត់|ហេតុអី|\\?"),
        "angry": (.68, .30, "ខឹង|មួម៉ៅ|កុំ|បិទ មាត់|ធុញ|អញ|អត់ បាន"), "happy": (.66, .68, "សប្បាយ|សើច|អរ|oh"), "amazed": (.68, .55, "អូយ|មែន|ណាស់"), "scared": (.65, .35, "ខ្លាច|ភ័យ|ខ្មោច"), "shout": (.75, .45, "!")}

# only talk: the collection also holds news readers, and a reader as guide is the robot again (found 2026-12-24)
TALKY = "ចឹង|អញ្ចឹង|ហ្នឹង|អី|អត់|ម៉េច|ណា |ណា$|អូយ|ឯង|បង|អូន|ចុះ|អោយ|ហា |ម៉ាក់|មែនទែន|អ្ហា|ហឹម|គាត់|វា "; FORMAL = "នៃ|លាន|ផលិត|អង្គភាព|លោក|រដ្ឋ|ប្រទេស|ក្រុមហ៊ុន|សេដ្ឋកិច្ច|យន្ត|ប្រព័ន្ធ|បច្ចេក|ឯកឧត្តម|ជំនាញ|ពិភពលោក|សំដៅ|[A-Za-z]"
real = lambda i: len(re.findall(TALKY, i["raw"])) >= 1 and not re.search(FORMAL, i["raw"])

# really mad, crying, shocked: real people too. They are loud and high, so words are recognised worse and the usual limits would throw them out
STRONG = {"angry": (.92, .25, "កុំ|អត់|ឯង|សោះ|!"), "sad": (.80, .15, "យំ|ខុស|ឈឺ|ម៉ាក់|សុំទោស"), "shout": (.95, .45, "!|មក|ទៅ"), "scared": (.88, .25, "ភ័យ|ខ្លាច|អូយ|អួយ"), "amazed": (.88, .45, "អូយ|អួយ|ម៉េច|ម្លេះ|ណាស់"), "happy": (.90, .75, "សប្បាយ|អរ|ហា|!")}


def strong(S, n=3):
    lib = {}; S = [i for i in S if i["cer"] <= .5 and i["hnr"] >= 7 and 1.0 <= i["speech"] <= 6 and i["f0"] and i["ar"] >= .74 and real(i)]
    for g, ok in (("man", lambda f: 95 < f < 230), ("woman", lambda f: 215 < f < 520)):
        G = [i for i in S if ok(i["f0"])]; used = set()
        for e in ("sad", "angry", "scared", "amazed", "happy", "shout"):
            a, v, w = STRONG[e]; c = [i for i in sorted(G, key=lambda i: 1.2 * abs(i["ar"] - a) + 1.0 * abs(i["val"] - v) + .8 * i["cer"] - (.12 if re.search(w, i["raw"]) else 0)) if i["p"] not in used and abs(i["val"] - v) < .22 and i["ar"] > a - .16][:n]; used |= {i["p"] for i in c}
            if not c: continue  # nobody real fits: the performances stay for this one
            lib[f"{g}_{e}_high"] = []
            for x, i in enumerate(c): p = f"moods/talk/{g}_{e}_high_{x}.wav"; shutil.copy2(i["p"], p); lib[f"{g}_{e}_high"].append(dict(p=p, km=i["raw"].replace(" ", ""), ar=i["ar"], val=i["val"], f0=round(i["f0"]), src=os.path.basename(i["p"])))
    return lib


def build(S, n=5):
    lib = {}; S = [i for i in S if i["cer"] <= .35 and i["hnr"] >= 8.5 and 1.8 <= i["speech"] <= 7.5 and i["f0"] and real(i)]
    for g, ok in (("man", lambda f: 80 < f < 165), ("woman", lambda f: 175 < f < 330)):
        G = [i for i in S if ok(i["f0"])]
        used = set()
        for e in ("sad", "angry", "scared", "warm", "worried", "happy", "shout", "amazed", "curious", "calm"):
            a, v, w = WANT[e]; c = sorted([i for i in G if i["p"] not in used], key=lambda i: 1.6 * abs(i["ar"] - a) + 1.2 * abs(i["val"] - v) + .8 * i["cer"] - (.12 if re.search(w, i["raw"]) else 0) - .008 * min(i["rng"], 12))[:n]; lib[f"{g}_{e}"] = []; used |= {i["p"] for i in c}
            for x, i in enumerate(c): p = f"moods/talk/{g}_{e}_{x}.wav"; os.makedirs("moods/talk", exist_ok=True); shutil.copy2(i["p"], p); lib[f"{g}_{e}"].append(dict(p=p, km=i["raw"].replace(" ", ""), ar=i["ar"], val=i["val"], f0=round(i["f0"]), src=os.path.basename(i["p"])))
    return lib, len(S)


if __name__ == "__main__":
    A = json.load(open(sys.argv[1], encoding="utf-8")); lib, n = build(A); lib.update(strong(A)); json.dump(lib, open("moods/talk/library.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(n, "usable clips")
    for k, c in lib.items(): print("%-14s" % k, " ".join("%.2f/%.2f/%d" % (i["ar"], i["val"], i["f0"]) for i in c), "|", c[0]["km"][:60] if c else "none")
