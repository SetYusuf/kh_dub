"""Best 8-9 seconds of each new voice: whole phrases, clean, lively, typical pitch, and most like the whole recording."""
import sys,json,numpy as np,soundfile as sf,parselmouth;sys.path.insert(0,"scripts")
from scipy.signal import resample_poly
from concurrent.futures import ProcessPoolExecutor
H="locked_voices/anime/"
def one(n):
    y,r=sf.read(H+"clean/"+n+".wav",dtype="float32");h=r//100;e=20*np.log10(np.sqrt((y[:len(y)//h*h].reshape(-1,h)**2).mean(1))+1e-7);q=e<np.percentile(e,90)-30;P=[];i=0
    while i<len(q):
        if q[i]:
            j=i
            while j<len(q) and q[j]: j+=1
            if j-i>=12:P.append((i,j))
            i=j
        i+=1
    f=parselmouth.Sound(y.astype("f8"),r).to_pitch_ac(.01,65,pitch_ceiling=550).selected_array["frequency"];M=np.median(f[f>0]);C=[]
    A=[0]+[b for a,b in P];B=[a for a,b in P]+[len(q)]
    for a in A:
        for b in B:
            if not 650<=b-a<=950: continue
            g=f[a:b];v=g[g>0]
            if len(v)<200: continue
            s=parselmouth.Sound(y[a*h:b*h].astype("f8"),r);k=s.to_harmonicity_cc(.02,75).values;k=np.median(k[k>-100]);st=12*np.log2(v/np.median(v));L=e[a:b][~q[a:b]]
            C.append((.12*min(k,16)+.10*min(np.percentile(st,90)-np.percentile(st,10),9)-.25*abs(12*np.log2(np.median(v)/M))-.05*L.std()-.8*max(0,q[a:b].mean()-.3),a,b))
    return n,sorted(C,reverse=True)[:6]
if __name__=="__main__":
    from seedvc_lib import load_campplus,campplus_embed;cm=load_campplus();N=sys.argv[1].split(",")
    def em(y,r): y=resample_poly(y,16000//np.gcd(r,16000),r//np.gcd(r,16000)).astype("f4");v=campplus_embed(cm,y);return v/np.linalg.norm(v)
    R=json.load(open(H+"refs.json"));V=json.load(open("voices_map.json",encoding="utf-8"))
    with ProcessPoolExecutor(4) as x: W=list(x.map(one,N))
    for n,C in W:
        y,r=sf.read(H+"clean/"+n+".wav",dtype="float32");c=em(y[:30*r],r);b=max(C,key=lambda c_:c_[0]+3*float(c@em(y[int(c_[1]*.01*r):int(c_[2]*.01*r)],r)));a0,b0=b[1]*.01,b[2]*.01
        z=y[max(0,int((a0-.05)*r)):int((b0+.12)*r)].copy();w=int(.02*r);z[:w]*=np.linspace(0,1,w);z[-w:]*=np.linspace(1,0,w);z=np.r_[z,np.zeros(int(.05*r),"f4")];o=H+"refs/"+n+".wav";sf.write(o,z,r,subtype="PCM_24")
        f=parselmouth.Sound(z.astype("f8"),r).to_pitch_ac(.01,65,pitch_ceiling=550).selected_array["frequency"];hz=int(np.median(f[f>0]));R[n]=dict(source=n,size=0,cut=[round(a0,2),round(b0,2)]);V["anime_"+n]=dict(file=o,start=0,end=round(len(z)/r,2),whole=True,text="",set="chinese anime",fits={},hz=hz);print(n,R[n]["cut"],"pitch",hz,"score %.2f like whole %.2f"%(b[0],float(c@em(z,r))))
    json.dump(R,open(H+"refs.json","w"),indent=1);json.dump(V,open("voices_map.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
