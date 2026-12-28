# how deep is a voice: pitch, size of the throat (formants), share of low sound
import sys,json,numpy as np,soundfile as sf,parselmouth,librosa
def m(y,r):
    if y.ndim>1:y=y.mean(1)
    y=librosa.resample(y.astype("f4"),orig_sr=r,target_sr=16000);s=parselmouth.Sound(y.astype("f8"),16000);p=s.to_pitch_ac(.01,60,pitch_ceiling=500);f=p.selected_array["frequency"];v=f>0
    F=s.to_formant_burg(.01,5,5000,.025,50);t=p.xs()[v];q=np.array([[F.get_value_at_time(k,x) for k in (1,2,3,4)] for x in t[::3]]);S=np.abs(np.fft.rfft(y))**2;h=np.fft.rfftfreq(len(y),1/16000)
    return "pitch %3.0f (%3.0f-%3.0f)  formants %s  low sound under 250Hz %2.0f%%  bright over 2k %2.0f%%"%(np.median(f[v]),*np.percentile(f[v],[10,90]),np.nanmedian(q,0).round().astype(int),100*S[h<250].sum()/S.sum(),100*S[h>2000].sum()/S.sum())
if __name__=="__main__":
    V="videos/yt_WL9gMe6XPQ/";P=[i for i in json.load(open(V+"full/picked.json",encoding="utf-8"))]
    for n in ("male_fat","male_king","male_villain","male_main","male_oldvillain","male_sidevillain"): print("ref ",n,m(*sf.read("locked_voices/anime/refs/%s.wav"%n)))
    x,r=sf.read("voice_for_chinese_anime/big fat male character.wav",frames=48000*20);print("user file, first 20 s",m(x,r))
    for i in P:
        if i["speaker"]=="Canniu": print(i["id"],m(*sf.read(i["p"])))
    S=json.load(open(V+"full/script.json",encoding="utf-8"))["lines"]
    y=[];[y.append(sf.read(V+"work/voice.wav",start=int(l["start"]*44100),stop=int(l["end"]*44100))[0]) for l in S if l["speaker"]=="Canniu"];print("THE CHINESE ACTOR",m(np.concatenate(y),44100))
    for n in ("MrLei","XuQing"): print(n,m(np.concatenate([sf.read(i["p"])[0] for i in P if i["speaker"]==n][:15]),sf.info(P[0]["p"]).samplerate))
