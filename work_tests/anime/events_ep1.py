# where the voice track is loud, with level and pitch, against the subtitles
import json,numpy as np,soundfile as sf,parselmouth
V="videos/yt_WL9gMe6XPQ/work/";y,r=sf.read(V+"voice.wav",dtype="float32");y=y.mean(1);h=r//50
e=20*np.log10(np.sqrt((y[:len(y)//h*h].reshape(-1,h)**2).mean(1))+1e-7);S=[]
on=e>-44;i=0
while i<len(on):
    if on[i]:
        j=i
        while j<len(on) and on[j:j+9].any(): j+=1
        S.append((i/50,j/50)); i=j
    i+=1
B=json.load(open(V+"subs.json"));out=[]
for a,b in S:
    if b-a<.12 or a<135 or a>1520: continue
    c=y[int(a*r):int(b*r)];p=parselmouth.Sound(c.astype("f8"),r).to_pitch_ac(.01,70,pitch_ceiling=600).selected_array["frequency"] if len(c)>r*.08 else np.zeros(1);p=p[p>0]
    out.append("%.2f-%.2f %3.0fdB %s Hz subs %s"%(a,b,e[int(a*50):int(b*50)].max(),int(np.median(p)) if len(p)>4 else "-",",".join(str(s["i"]) for s in B if s["start"]<b and s["end"]>a)))
open(V+"events.txt","w").write("\n".join(out));print(len(out));print("\n".join(out))
