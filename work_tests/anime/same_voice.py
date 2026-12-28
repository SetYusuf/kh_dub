"""Is every character in part 2 the same person as in part 1? Compares the voices in the finished recordings (1.0 = same recording)."""
import sys,json;sys.path.insert(0,"scripts")
import numpy as np,soundfile as sf;from scipy.signal import resample_poly;from seedvc_lib import load_campplus,campplus_embed;import parselmouth
cm=load_campplus();R={}
for k,v in (("1","videos/yt_9mAEEHVFK1Q/"),("2","videos/yt_9mAEEHVFK1Q_p2/")):
    for i in json.load(open(v+"full/picked.json",encoding="utf-8")):
        if i["speech"]<.7: continue
        y,r=sf.read(i["p"],dtype="float32");y=resample_poly(y,16000//np.gcd(r,16000),r//np.gcd(r,16000));e=campplus_embed(cm,np.pad(y,(0,max(0,12800-len(y)))));R.setdefault((k,i["speaker"]),[]).append((e/np.linalg.norm(e),i["f0"],i["id"]))
m=lambda q:(lambda c:c/np.linalg.norm(c))(np.mean([x[0] for x in q],0))
N1=sorted({n for k,n in R if k=="1"});N2=sorted({n for k,n in R if k=="2"})
for n in N2:
    s=sorted(((float(m(R["2",n])@m(R["1",a])),a) for a in N1),reverse=True);print("%-12s part 2: %2d lines, pitch %3.0f"%(n,len(R["2",n]),np.median([x[1] for x in R["2",n]])),"| part 1 same person: %.2f pitch %.0f"%(float(m(R["2",n])@m(R["1",n])),np.median([x[1] for x in R["1",n]])) if n in N1 else "| new","| nearest in part 1:"," ".join("%s %.2f"%(a,x) for x,a in s[:3]))
    if n in N1: c=m(R["1",n]);w=sorted((round(float(x[0]@c),2),x[2]) for x in R["2",n]);print("     least like part 1:",w[:5])
print("inside part 2:",[(a,b,round(float(m(R["2",a])@m(R["2",b])),2)) for i,a in enumerate(N2) for b in N2[i+1:] if float(m(R["2",a])@m(R["2",b]))>.7])
