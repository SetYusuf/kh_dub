# any Chinese left? listen in Chinese to the finished film where the old voice might show through:  leftover.py film start:seconds ...
import os,sys,torch,subprocess,numpy as np
p=os.path.join(os.path.dirname(torch.__file__),"lib");os.add_dll_directory(p);os.environ["PATH"]=p+os.pathsep+os.environ["PATH"]
from faster_whisper import WhisperModel
m=WhisperModel("medium",device="cuda",compute_type="int8_float16",local_files_only=True);print("ready",flush=True)
for q in sys.argv[2:]:
    a,d=map(float,q.split(":"));x=np.frombuffer(subprocess.run(["ffmpeg","-nostdin","-v","error","-ss",str(a),"-t",str(d),"-i",sys.argv[1],"-vn","-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout,"f4")
    S,i=m.transcribe(x,language="zh",beam_size=2,condition_on_previous_text=False,temperature=0);print(a,[(s.text,round(s.avg_logprob,2)) for s in S][:3],flush=True)
