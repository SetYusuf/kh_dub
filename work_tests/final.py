import json,sys,numpy as np,soundfile as sf,hashlib,subprocess; sys.path.insert(0,"scripts"); import tone
V="videos/Tiktok_Video/"; P=json.load(open(V+"v3/picked.json",encoding="utf-8")); rep=json.load(open(V+"v3/mix_report.json")); F=tone.F
br=lambda s:s[(F>4000)&(F<8000)].mean()-s[(F>300)&(F<2000)].mean()
for c in("Shengsheng","Mingyuan","Tiezhu","Squirrel"):
    q=[sf.read(i["p"],dtype="float32") for i in P if i["speaker"]==c]; r=sf.read(V+f"refs/{c}.wav",dtype="float32"); d=tone.curve([x[0] for x in q],q[0][1],*r); a=tone.spectrum([x[0] for x in q],24000); b=tone.spectrum([tone.apply(x[0],24000,d) for x in q],24000)
    f=[i["f0"] for i in P if i["speaker"]==c and i["f0"]]; print("%-10s brightness before %.1f after %.1f, your sample %.1f | pitch median %.0f (%.0f-%.0f)"%(c,br(a),br(b),br(tone.spectrum([r[0]],r[1])),np.median(f),min(f),max(f)))
print("worst line ends",sorted([(abs(l["end_err"]),l["id"]) for l in rep["lines"]])[-5:],"slowed",rep["slowed"],"max slow",max(l["slow"] for l in rep["lines"]),"seconds",rep["seconds"])
