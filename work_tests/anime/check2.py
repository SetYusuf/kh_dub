"""check of the finished film: mouth timing, how clear the words are over the background, leftover Chinese, original parts really original"""
import sys,json,subprocess,numpy as np
V="videos/yt_9mAEEHVFK1Q_p2"
def rd(p): return np.frombuffer(subprocess.run(["ffmpeg","-nostdin","-v","error","-i",p,"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout,"f4")
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as t: x,b,o,g=t.map(rd,(sys.argv[1],V+"/work/background_music.wav",V+"/work/voice.wav",V+"/work/orig44k.wav"))
n=min(map(len,(x,b,o,g)));S=json.load(open(V+"/full/script.json",encoding="utf-8"));L=S["lines"];db=lambda q:20*np.log10(np.sqrt((q.astype("f8")**2).mean())+1e-7)
from scipy.signal import stft
# leftover old voice: similarity of fine sound pattern between film and old voice where no original part is
F=lambda y:np.log(np.abs(stft(y,16000,nperseg=512,noverlap=352)[2][8:120])+1e-4)
def sim(p,q): p,q=F(p),F(q);p=p-p.mean(1,keepdims=True);q=q-q.mean(1,keepdims=True);return float((p*q).sum()/np.sqrt((p*p).sum()*(q*q).sum()))
R=[];lev=[]
for l in L:
    a,e=int(l["start"]*16000),int(l["end"]*16000);d=x[a:e]-b[a:e];bg=db(b[a:e]);lev.append(db(d)-bg);R.append((sim(x[a:e],o[a:e]),l["id"]))
print("words above background dB: median %.1f, lowest"%np.median(lev),sorted((round(v,1),l["id"]) for v,l in zip(lev,L))[:12]);print("likeness to the old voice, highest",[(round(a,2),i) for a,i in sorted(R)[::-1][:10]])
for a,e in S["original"]: i,j=int(a*16000),int(min(e*16000,n));c=np.corrcoef(x[i:j],g[i:j])[0,1];print("original %.1f-%.1f same %.2f level %+.1f"%(a,e,c,db(x[i:j])-db(g[i:j])),end=" | ")
cov=np.zeros(n//1600+1,bool)
for a,e in [(l["start"]-.1,l["end"]+.2) for l in L]+S["original"]: cov[int(max(a,0)*10):int(e*10)+1]=True
print("\nold voice loud but nothing there now:",[round(i/10,1) for i in range(n//1600) if not cov[i] and db(o[i*1600:i*1600+1600])>-33]);print("peak %.2f"%np.abs(x).max(),"film loudness vs original %+.1f"%(db(x)-db(g)))
