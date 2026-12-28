import subprocess,sys
from PIL import Image,ImageDraw
D="videos/yt_9mAEEHVFK1Q_41/";T=[96.0,143.4,145.8,213.7,214.5,215.6,237.0,238.0,259.9,260.7,264.4,269.8,271,272.8,290.5,292.1,294,295.5,297,298.5,299.6,300.2,347.8,349,351.3,352.8,354.7,357.6,359.2,360.6,362.4,364,366.8,368.3,369.7,371,478.6,490,493,498.5,499.5,500.2,564.8,570.9,323,326.5,329,374.5,340]
from concurrent.futures import ThreadPoolExecutor
def g(t): p=subprocess.run(["ffmpeg","-nostdin","-v","error","-ss",str(t),"-i",D+"dl/work_lo.mp4","-frames:v","1","-f","image2pipe","-c:v","png","-"],capture_output=True).stdout;import io;return Image.open(io.BytesIO(p)).convert("RGB")
with ThreadPoolExecutor(4) as x: I=list(x.map(g,T))
W=Image.new("RGB",(2000,10*216));d=ImageDraw.Draw(W)
for k,(t,i) in enumerate(zip(T,I)): x,y=k%5*400,k//5*216;W.paste(i.resize((400,int(400*i.height/i.width))),(x,y+14));d.text((x+3,y),"%.1f"%t,fill="yellow")
W.save(D+"work/sheets_gap/crops.jpg",quality=90)
