"""Does the voice change between feelings? Dub against the real actors, each speaker against their own middle. python flat.py <video_dir> [...]"""
import sys,json,collections,numpy as np
J=lambda p:json.load(open(p,encoding="utf-8"));st=lambda a,b:12*np.log2(a/b)
for v in sys.argv[1:]:
    S={l["id"]:l for l in J(v+"/full/script.json")["lines"]};P=J(v+"/full/picked.json");A=J(v+"/work/actor_all.json");k=lambda l:"%.2f-%.2f"%(l["start"]-.05,l["end"]+.05)
    R=[]
    for i in P:
        l=S[i["id"]];a=A.get(k(l))
        if a and a["f0"] and i["f0"]: R.append((l["speaker"],l["emotion"],i,a,len(l["km"].replace(" ",""))/max(i["speech"],.2)))
    M={n:[np.median([f(r) for r in R if r[0]==n]) for f in(lambda r:r[2]["ar"],lambda r:r[2]["f0"],lambda r:r[3]["ar"],lambda r:r[3]["f0"],lambda r:r[4])] for n in {r[0] for r in R}}
    print(v,len(R),"lines | feeling: dub energy/pitch/melody/speed  <> actor energy/pitch/melody");g=collections.defaultdict(list)
    for n,e,i,a,s in R: m=M[n];g[e].append((i["ar"]-m[0],st(i["f0"],m[1]),i.get("rng",0),s/m[4],a["ar"]-m[2],st(a["f0"],m[3]),a.get("rng",0)))
    for e,x in sorted(g.items()): print("%-8s %3d  %+.2f %+.1f %4.1f x%.2f  <>  %+.2f %+.1f %4.1f"%((e,len(x))+tuple(np.mean(x,0))))
    q=np.array([np.mean(x,0) for x in g.values() if len(x)>3]);print("spread between feelings: dub energy %.3f pitch %.2f | actor energy %.3f pitch %.2f"%(q[:,0].std(),q[:,1].std(),q[:,4].std(),q[:,5].std()))
