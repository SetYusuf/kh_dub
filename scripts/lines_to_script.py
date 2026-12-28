"""lines.txt (who|start|end|feeling|l,m,h|original words|Khmer|pause;pause) + cast.json -> characters.json, work/script.json, full/script.json; shows lines too long or too short for the mouth.
  .venv python scripts/lines_to_script.py <video_dir>     cast.json: {"series", "style", "end", "names", "original": [[a,b],..], "more", "people": {"L": ["LangMing", {type, role, who, lead}]}}"""
import sys, json, re, os
vd = sys.argv[1].rstrip("/\\"); C = json.load(open(vd + "/cast.json", encoding="utf-8")); L = []; n = {}; ACTOR = json.load(open(vd + "/actor_end.json")) if os.path.exists(vd + "/actor_end.json") else {}; MORE = json.load(open(vd + "/more_lines.json")) if os.path.exists(vd + "/more_lines.json") else {}
k0 = 0
for q in (x for x in open(vd + "/lines.txt", encoding="utf-8").read().splitlines() if x.strip()):
    m = re.match(r"(\d+)>", q); q = q[m.end():] if m else q; i = int(m[1]) - 1 if m else k0; k0 += not m  # "149>N|..." is a line put in later: the other lines keep their numbers and recordings
    w, a, b, e, s, zh, km, *p = q.split("|"); a, b = float(a), float(b); w = C["people"][w][0]; n[w] = n.get(w, 0) + 1
    l = dict(id=i + 1, speaker=w, zh=zh, km=km, emotion=e, strength={"l": "low", "m": "medium", "h": "high"}[s], start=a, end=b, sync=True)
    if str(i + 1) in ACTOR and ACTOR[str(i + 1)] > b + .05: l["actor_end"] = ACTOR[str(i + 1)]  # a storyteller may stop earlier than the old actor: his leftover is still cleaned away
    if str(i + 1) in MORE: l["more"] = MORE[str(i + 1)]  # extra tries for this line
    if p: l["pauses"] = [[float(v) for v in x.split("-")] for x in p[0].split(";")]
    t = b - a - sum(y - x for x, y in l.get("pauses", [])); k = len(re.sub(r"[^\u1780-\u17a2\u17a5-\u17d3]", "", km).replace("\u17d2", "")); rate = k / t
    if rate > 16.5 or rate < 6.5: print("%3d %-9s %6.2f %.2fs %2d letters %4.1f/s %s" % (i + 1, w, a, t, k, rate, km))
    if L and a < L[-1]["end"] - .02: print("   overlap", L[-1]["id"], i + 1)
    for x, y in C["original"]:
        if a < y - .03 and b > x + .03: print("   original part cuts line", i + 1, x, y)
    L.append(l)
json.dump(dict(series=C["series"], style=C["style"], people={v[0]: dict(v[1], lines=n.get(v[0], 0)) for v in C["people"].values()}), open(vd + "/characters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
S = dict(scenes=[[0, C["end"]]], names=C["names"], guide="play", auto_strength=False, more=C.get("more", 0), clean=True, keep_background=True, allow_slow=False, original=C["original"], lines=L)
for d in ("work", "full"): os.makedirs(vd + "/" + d, exist_ok=True); json.dump(S, open(f"{vd}/{d}/script.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(L), "lines", n)
