import sys,json,numpy as np,soundfile as sf,parselmouth
d="videos/yt_9mAEEHVFK1Q/work";y,r=sf.read(d+"/voice.wav",dtype="float32",always_2d=True);y=y.mean(1);h=r//100
e=20*np.log10(np.sqrt((y[:len(y)//h*h].reshape(-1,h)**2).mean(1))+1e-7);e=np.convolve(e,np.ones(3)/3,"same");on=e>-42;S=[];i=0
while i<len(on):
    if on[i]:
        j=i
        while j<len(on) and on[j:j+14].any(): j+=1
        if j-i>=8:S.append((i,j))
        i=j
    i+=1
tr=json.load(open(d+"/transcript.json",encoding="utf-8"))["segments"];sb=json.load(open(d+"/subs.json"))
for a,b in S:
    q=y[a*h:b*h].astype("f8");f=parselmouth.Sound(q,r).to_pitch_ac(.01,65,pitch_ceiling=600).selected_array["frequency"] if b-a>5 else np.zeros(1);f=f[f>0]
    A,B=a/100,b/100;print("%.2f-%.2f %4.0fdB %4d"%(A,B,e[a:b].max(),np.median(f) if len(f) else 0),"T",[i for i,s in enumerate(tr) if s["start"]<B and s["end"]>A],"S",[s["i"] for s in sb if s["start"]<B and s["end"]>A])
