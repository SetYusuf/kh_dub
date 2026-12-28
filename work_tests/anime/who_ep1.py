import sys;sys.path.insert(0,"scripts")
import numpy as np,soundfile as sf,librosa,parselmouth;from seedvc_lib import load_campplus,campplus_embed
R={"girl768":(768.24,769.12),"girl775":(774.88,776.24),"q777":(776.88,779.4),"q780":(780.02,781.7),"q772":(772.54,773.4),"zou782":(782.22,782.66),"lei861":(861.24,863.66),"lei864":(864.04,865.8),"lei874":(873.78,875.7),"mask877":(876.42,879.48),"mask880":(880.2,883.26),"q1121":(1120.7,1121.66),"girl1122":(1122.14,1124.0),"q1125":(1124.45,1125.75),"q1130":(1129.95,1131.6),"q1134":(1133.8,1135.6),"q1136":(1136.2,1137.0),"q1144":(1144.3,1145.5),"q1146":(1145.8,1146.7),"q915":(915.42,918.3),"q919":(919.5,920.4),"q1242":(1242.6,1243.05),"nar1403":(1403.2,1408.0),"nar1411":(1411.5,1413.6),"xq428":(428.3,430.4),"xq800":(800.54,802.2),"q1395":(1395.2,1396.6),"q1254":(1253.9,1256.1),"can794":(794.54,797.96),"can822":(822.48,823.78),"thug1316":(1316.5,1317.6),"thug1319":(1319.8,1320.4),"thug1321":(1321.7,1322.7),"art624":(624.2,632.3),"art647":(647.4,653)}
y,r=sf.read("videos/yt_WL9gMe6XPQ/work/voice.wav",dtype="float32");y=y.mean(1);m=load_campplus();E={};
for k,(a,b) in R.items():
    c=librosa.resample(y[int(a*r):int(b*r)],orig_sr=r,target_sr=16000);p=parselmouth.Sound(c.astype("f8"),16000).to_pitch_ac(.01,70,pitch_ceiling=500).selected_array["frequency"];p=p[p>0]
    e=campplus_embed(m,np.pad(c,(0,max(0,12800-len(c)))));E[k]=e/np.linalg.norm(e);R[k]=np.percentile(p,[20,50,80]).astype(int) if len(p)>4 else "-"
K=list(E);M=np.array([E[k] for k in K]);S=M@M.T
for i,k in enumerate(K): o=[j for j in np.argsort(-S[i]) if j!=i][:6];print(k,R[k],"  ".join("%s %.2f"%(K[j],S[i,j]) for j in o))
