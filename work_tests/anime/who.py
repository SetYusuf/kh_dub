import sys,os;sys.path.insert(0,"scripts")
import numpy as np,soundfile as sf,torch
from PIL import Image
S="videos/yt_9mAEEHVFK1Q_p2/work/sheets_gap/";I=[Image.open(S+"s%d.jpg"%i) for i in range(1,14)]
W=Image.new("RGB",(2000,2000));x=y=0
P=[]
for im in I:
    for t in range(im.height//60): P.append(im.crop((0,t*60,400,t*60+60)))
for k,p in enumerate(P):
    if k<165: W.paste(p,(k//33*400,k%33*60))
W.save(S+"subs1.jpg",quality=88);W2=Image.new("RGB",(2000,2000));[W2.paste(p,(k//33*400,k%33*60)) for k,p in enumerate(P[165:])];W2.save(S+"subs2.jpg",quality=88);print(len(P))
from seedvc_lib import load_campplus,campplus_embed
from scipy.signal import resample_poly
y,r=sf.read("videos/yt_9mAEEHVFK1Q_p2/work/voice.wav",dtype="float32",always_2d=True);y=resample_poly(y.mean(1),160,441);cm=load_campplus()
def e(a,b): c=y[int(a*16000):int(b*16000)];v=campplus_embed(cm,np.pad(c,(0,max(0,12800-len(c)))));return v/np.linalg.norm(v)
K={"Lang":[(36.93,37.91),(143,146),(146.6,148.1),(149.1,150.2),(538.4,539.6),(542.3,543.1),(529.6,531.9),(518,518.7)],"Girl":[(509.3,510.7),(511.3,513.3),(544.4,545.3),(546,546.8),(558.8,559.6),(557.9,558.3)],"Mei":[(27.2,30.2),(32.5,34),(47.6,49.2),(172.2,174.6),(178.3,180.9),(200.8,202.9)],"Father":[(218.7,220),(232.1,233.3),(223.7,224.7),(225.1,225.9)],"Master":[(6.6,9.4),(10.1,11.9),(16.1,18)],"Yi":[(2.7,3.7),(4.3,5.7)],"Boss":[(479.5,480.4),(480.75,481.7),(485.3,485.9)]}
C={k:np.mean([e(*q) for q in v],0) for k,v in K.items()}
for q in [(0.25,1.7),(1.89,2.1),(12.66,13.23),(24.96,25.58),(38.9,40.4),(74,75.4),(85.4,86.3),(86.3,87.2),(95.1,95.7),(95.8,96.8),(112.1,112.9),(113.7,114.2),(114.2,114.7),(114.7,115.2),(115.3,115.8),(115.9,116.4),(116.5,117.1),(118.3,119),(119.1,119.6),(119.8,120.5),(122.8,124.6),(130.7,131.6),(132.1,133.3),(133.5,135.5),(136.6,138),(138.3,138.9),(139.2,140.2),(140.2,142.1),(142.5,142.85),(161.6,162),(162,162.4),(163,163.8),(169.4,169.8),(194.6,195.7),(203.3,203.7),(214.3,214.6),(216.9,217.7),(218,218.3),(222.9,223.3),(231,231.5),(472.5,473.7),(474.4,474.8),(475.4,475.9),(476.2,478),(484,484.45),(486.1,487),(501.1,502),(502.1,503.1),(549.5,549.9),(550.96,551.75),(552.2,552.8),(553.1,553.56),(553.8,554.7),(555.3,555.45),(560.7,561.4),(561.7,562.2),(562.3,562.97)]:
    v=e(*q);s=sorted(((float(v@c/np.linalg.norm(c)),k) for k,c in C.items()),reverse=True);print(q," ".join("%s %.2f"%(k,x) for x,k in s[:3]))
