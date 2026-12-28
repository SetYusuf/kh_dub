import subprocess,glob,os,numpy as np,parselmouth
from concurrent.futures import ProcessPoolExecutor
def one(p):
    y=np.frombuffer(subprocess.run(["ffmpeg","-nostdin","-v","error","-i",p,"-ac","1","-ar","24000","-f","f32le","-"],capture_output=True).stdout,"f4").astype("f8");s=parselmouth.Sound(y,24000);f=s.to_pitch_ac(.01,65,pitch_ceiling=550).selected_array["frequency"];v=f[f>0];h=s.to_harmonicity_cc(.02,75).values;h=h[h>-100]
    e=np.sqrt(np.convolve(y**2,np.ones(720)/720,"same"))[::240];d=20*np.log10(e+1e-7);P=np.abs(np.fft.rfft(y[:len(y)//960*960].reshape(-1,960)*np.hanning(960),axis=1))**2;q=np.fft.rfftfreq(960,1/24000);P=P[d[:0].size or slice(None)].mean(0);tr=10*np.log10(P[(q>2500)&(q<6000)].sum()/P[(q>80)&(q<2500)].sum())
    st=12*np.log2(v/np.median(v));talk=(d>np.percentile(d,95)-25).mean();return "%-88s %5.0fs pitch %3.0f range %4.1f st clarity %4.1f noise floor %4.0f (voice %3.0f) treble %5.1f broken peaks %d talk %.0f%%"%(os.path.basename(p),len(y)/24000,np.median(v),np.percentile(st,90)-np.percentile(st,10),np.median(h),np.percentile(d,3),np.percentile(d,90),tr,(np.abs(y)>.985).sum(),100*talk)
if __name__=="__main__":
    with ProcessPoolExecutor(4) as x: print("\n".join(x.map(one,[p for p in sorted(glob.glob("voice_for_chinese_anime/*")) if not p.endswith("ini")])))
