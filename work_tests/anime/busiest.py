"""Which 10 minutes have the most talking? Counts burned-in subtitles over the whole film (small picture) and real speech in the sound."""
import subprocess,json,numpy as np,sys
D="E:/claude_khmer_dub/videos/yt_9mAEEHVFK1Q_p2/dl/";W,H,F=320,133,3;a,b=int(.84*H),int(.97*H)
p=subprocess.Popen(["ffmpeg","-nostdin","-v","error","-threads","4","-i",D+"lo.mp4","-an","-vf",f"fps={F},scale={W}:{H},crop={W}:{b-a}:0:{a},format=gray","-f","rawvideo","-"],stdout=subprocess.PIPE);on=[];new=[];prev=None
while True:
    r=p.stdout.read(W*(b-a))
    if len(r)<W*(b-a): break
    g=np.frombuffer(r,"u1").reshape(-1,W)[:,W//6:-W//6].astype(int);m=g>185;t=8<m.sum()<900 and (np.abs(np.diff(g,axis=1))>50).sum()>25;on.append(t);new.append(t and (prev is None or (prev&m).sum()<.55*max(1,min(prev.sum(),m.sum()))));prev=m if t else None
from faster_whisper.audio import decode_audio;from faster_whisper.vad import get_speech_timestamps,VadOptions
y=decode_audio(D+"audio.m4a",sampling_rate=16000);S=np.zeros(len(y)//1600+2)
for k in get_speech_timestamps(y,VadOptions(threshold=.5)): S[k["start"]//1600:k["end"]//1600]=1
quiet=np.array([np.abs(y[i:i+16000]).max()<.002 for i in range(0,len(y)-16000,16000)]);R=[]
for s in range(1239,min(len(on)//F,len(y)//16000)-600,30): R.append((int(sum(new[s*F:(s+620)*F])),int(sum(on[s*F:(s+620)*F])//F),int(S[s*10:(s+620)*10].sum()/10),int(quiet[s:s+620].sum()),s))
json.dump(R,open("E:/claude_khmer_dub/videos/yt_9mAEEHVFK1Q_p3/work/busiest.json","w"))
print("subtitles, seconds with words, seconds of speech, muted seconds, start");[print(*x[:4],"%d:%02d"%divmod(x[4],60)) for x in sorted(R,key=lambda x:-(x[1]+x[2]))[:15]]
