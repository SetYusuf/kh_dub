"""Measure a finished dub.  python check_final.py <out.mp4> [<video_dir> <set>]"""
import sys, subprocess, re, json, numpy as np, os
p = sys.argv[1]
r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,bit_rate,channels,width,height,duration,nb_frames", "-of", "json", p], capture_output=True, text=True).stdout
for s in json.loads(r)["streams"]: print({k: s[k] for k in s if k not in ("programs",)})
e = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print("loudness", re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1], "LUFS | true peak", re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1], "dBTP | range", re.findall(r"LRA:\s+([\d.]+) LU", e)[-1], "LU")
d = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-fps_mode", "passthrough", "-enc_time_base:v", "demux", "-f", "null", "-"], capture_output=True, text=True).stderr
print("decode errors:", len(d.splitlines()))
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-af", "pan=mono|c0=0.5*c0+0.5*c1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout; y = np.frombuffer(raw, "f4")
print("samples at full scale:", int((np.abs(y) >= .999).sum()))
if len(sys.argv) > 3:
    import librosa
    S = json.load(open(f"{sys.argv[2]}/{sys.argv[3]}/script.json", encoding="utf-8")); W = sys.argv[2] + "/work/"
    m = librosa.load(W + "background_music.wav", sr=48000)[0]; o = librosa.load(W + "orig44k.wav", sr=48000)[0]; off = 0; on, bg, a, b = [], [], [], []
    mask = np.zeros(len(m), bool)
    for l in S["lines"]: mask[int((l["start"] - .3) * 48000):int((l["end"] + .5) * 48000)] = True
    db = lambda x: 10 * np.log10(np.mean(np.concatenate(x) ** 2) + 1e-12)
    for s, t in S["scenes"]:
        i, j = int(s * 48000), int(t * 48000); k = mask[i:j]; z = y[int(off * 48000):int(off * 48000) + j - i]; n = min(len(z), len(k)); z, k = z[:n], k[:n]
        on.append(z[k]); bg.append(z[~k]); a.append(o[i:j][:n][~k]); off += t - s
    print("level in speech %.1f dB, between lines %.1f dB (original there %.1f dB)" % (db(on), db(bg), db(a)))
