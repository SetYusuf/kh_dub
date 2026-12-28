import sys,subprocess,io;from PIL import Image,ImageDraw;from concurrent.futures import ThreadPoolExecutor
out=sys.argv[1];T=[float(x) for x in sys.argv[2:]];v="videos/yt_WL9gMe6XPQ/dl/picture.mp4"
g=lambda t:Image.open(io.BytesIO(subprocess.run(["ffmpeg","-nostdin","-v","error","-threads","1","-ss","%.2f"%t,"-i",v,"-frames:v","1","-vf","scale=480:-2","-f","image2pipe","-c:v","mjpeg","-q:v","3","-"],capture_output=True).stdout)).convert("RGB")
with ThreadPoolExecutor(3) as ex:I=list(ex.map(g,T))
S=Image.new("RGB",(1920,(len(T)+3)//4*220))
for k,(t,i) in enumerate(zip(T,I)):S.paste(i,(k%4*480,k//4*220+14));ImageDraw.Draw(S).text((k%4*480+4,k//4*220),"%.1f"%t,fill="yellow")
S.save(out,quality=88)
