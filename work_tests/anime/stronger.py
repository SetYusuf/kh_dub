import json,sys
sys.path.insert(0,"scripts");import acting
V="videos/yt_9mAEEHVFK1Q_41/";D=json.load(open(V+"full/scored.json",encoding="utf-8"));D=list(D.values()) if isinstance(D,dict) else D
P={i["id"]:i for i in json.load(open(V+"full/picked.json",encoding="utf-8"))};L=json.load(open(V+"full/script.json",encoding="utf-8"))["lines"]
for l in L: l["a_ar"]=P[l["id"]]["a_ar"]
acting.check_feeling(L,P);N=dict(P);pin={}
for l in L:
    k=l["id"];p=P[k];hi=l["emotion"] in acting.STRONG+("beg","worried","annoyed") and l["strength"]=="high";lo=l["emotion"] in acting.QUIET+("sad",)
    if not(hi or lo): continue
    t=l["end"]-l["start"]-sum(b-a for a,b in l.get("pauses",[]));off=lambda i:abs(i["speech"]/t-1)
    # a stronger (or calmer) recording may win only if words, voice, sound and length are as good
    g=[i for i in D if i["id"]==k and i["km"]==l["km"] and i["f0"] and i["cer"]<=max(.12,p["cer"]) and i["sim"]>=min(.62,p["sim"]) and off(i)<=max(.15,off(p)+.02) and i["hnr"]>=min(8.5,p["hnr"]) and i["rng"]>=min(5,p["rng"])]
    if not g: continue
    b=max(g,key=lambda i:i["ar"] if hi else -i["ar"])
    if abs(b["ar"]-p["ar"])>=.03 and (hi or b["ar"]>.38): N[k]={**p,**b};pin[k]=b["p"];print(k,l["speaker"],l["emotion"],"%.2f->%.2f wrong %.2f->%.2f voice %.2f->%.2f len %.2f->%.2f"%(p["ar"],b["ar"],p["cer"],b["cer"],p["sim"],b["sim"],off(p),off(b)))
print(len(pin));acting.check_feeling(L,N);json.dump(pin,open(V+"pin.json","w"),indent=0)
