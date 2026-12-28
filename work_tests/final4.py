import json,numpy as np
V="videos/Tiktok_Video/"; g=lambda a:{i["id"]:i for i in json.load(open(V+a+"/picked.json",encoding="utf-8"))}
for v in("v3","v4"):
    P=g(v)
    for c in("Shengsheng","Mingyuan","Tiezhu"):
        q=[i for i in P.values() if i["speaker"]==c and i["speech"]>.35 and i["id"]!=900]; f=[i["f0"] for i in q if i["f0"]]; print("%s %-10s pitch %.0f Hz (%.0f-%.0f) spread %.1f st | error %.2f match %.2f clarity %.1f energy gap %.2f"%(v,c,np.median(f),min(f),max(f),np.std([12*np.log2(x) for x in f]),np.median([i["cer"] for i in q]),np.median([i["sim"] for i in q]),np.median([i["hnr"] for i in q]),np.mean([abs(i["ar"]-i["a_ar"]) for i in q])))
r=json.load(open(V+"v4/mix_report.json")); print("line ends off by >0.1:",[(l["id"],l["end_err"]) for l in r["lines"] if abs(l["end_err"])>.1],"slowed",r["slowed"],"length",r["seconds"])
print("locked v2 takes:",[(i["id"],i["p"].split("/")[-3]) for i in g("v4").values() if "/rec/" in i["p"]])
