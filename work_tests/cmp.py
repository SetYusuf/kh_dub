import json,numpy as np,soundfile as sf,parselmouth,sys
sys.path.insert(0,"scripts"); from scipy.signal import resample_poly,welch
V="videos/Tiktok_Video/"
def info(p):
    y,r=sf.read(p,dtype="float32",always_2d=True); y=y.mean(1); s=parselmouth.Sound(y.astype("f8"),r); h=s.to_harmonicity_cc(.02,75,.1,1.).values; h=h[h>-100]; f,P=welch(y,r,nperseg=2048); b=lambda a,c:10*np.log10(P[(f>=a)&(f<c)].sum()+1e-15)
    e=np.sqrt(np.convolve(y**2,np.ones(480)/480,"same"))[::240]; return np.median(h) if len(h) else 0, b(4000,8000)-b(200,2000), 20*np.log10(np.percentile(e,5)/np.percentile(e,95)+1e-9)
v2={i["id"]:i for i in json.load(open(V+"rec/picked.json",encoding="utf-8"))} if isinstance(json.load(open(V+"rec/picked.json",encoding="utf-8")),list) else json.load(open(V+"rec/picked.json",encoding="utf-8")); v3={i["id"]:i for i in json.load(open(V+"fast/picked.json",encoding="utf-8"))}
A={i["id"]:i for i in v3.values()}
for c in("Shengsheng","Mingyuan","Tiezhu","Squirrel"):
    ids=[k for k in v3 if v3[k]["speaker"]==c]
    for n,X in(("v2",v2),("v3",v3)):
        g=[X.get(k) or X.get(str(k)) for k in ids]; g=[x for x in g if x]; I=np.array([info(x["p"]) for x in g]); print("%-10s %s lines %d clarity %.1f brightness %.1f noise floor %.0f | energy gap %.2f pitch spread %.1f st match %.2f"%(c,n,len(g),*np.median(I,0),np.mean([abs(x["ar"]-A[k]["a_ar"]) for x,k in zip(g,ids)]),np.std([12*np.log2(x.get("f0") or 200) for x in g]),np.median([x["sim"] for x in g])))
    print("%-10s user's own sample: clarity %.1f brightness %.1f floor %.0f"%(c,*info(V+f"refs/{c}.wav")))
