"""Every burned-in subtitle with its time and picture, for lines the recogniser missed.
  .venv python scripts/subs.py <video.mp4> <work_dir> [top] [bottom]   (subtitle band as a part of the height)
Writes subs.json [{i,start,end}] and subs/*.jpg (number, time, voice pitch under each picture)."""
import sys, os, io, json, subprocess, numpy as np, soundfile as sf
from PIL import Image, ImageDraw
v, w = sys.argv[1:3]; a, b = [float(x) for x in (sys.argv[3:5] or (.74, .84))]; FPS = 6; W, H = 288, 512
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); F = []; M = []  # frames are kept as small JPEGs and text masks as bits: an hour of raw frames would need 9 GB of memory
while True:
    r = p.stdout.read(W * H * 3)
    if len(r) < W * H * 3: break
    f = np.frombuffer(r, "u1").reshape(H, W, 3); q = io.BytesIO(); Image.fromarray(f).save(q, 'JPEG', quality=90); F.append(q.getvalue()); g = f[int(a * H):int(b * H)].astype(int); m = (g.min(2) > 205)
    MS = m.shape; M.append(np.packbits(m))
def same(x, y): return (x & y).sum() / max(1, min(x.sum(), y.sum())) > .62 and max(x.sum(), y.sum()) < 2.2 * max(1, min(x.sum(), y.sum()))
S = []; cur = None
un = lambda x: np.unpackbits(x, count=MS[0] * MS[1]).reshape(MS).astype(bool); was = None
for i, m in enumerate(M):
    m = un(m); before, was = was, m
    on = 25 < m.sum() < 3500
    if cur and on and same(before, m): cur[1] = i + 1; continue
    if cur: S.append(cur)
    cur = [i, i + 1] if on else None
if cur: S.append(cur)
S = [s for s in S if s[1] - s[0] >= 2]; y, sr = sf.read(w + "/voice.wav", dtype="float32"); y = y.mean(1) if y.ndim > 1 else y
import parselmouth
out = []; os.makedirs(w + "/subs", exist_ok=True)
for k, (s, e) in enumerate(S):
    q = y[int(s / FPS * sr):int(e / FPS * sr)]; f0 = parselmouth.Sound(q.astype("f8"), sr).to_pitch_ac(.01, 65, pitch_ceiling=600).selected_array["frequency"]; f0 = f0[f0 > 0]
    out.append(dict(i=k, start=round(s / FPS, 2), end=round(e / FPS, 2), f0=int(np.median(f0)) if len(f0) > 5 else 0))
json.dump(out, open(w + "/subs.json", "w")); C, R = 8, 4; n = C * R; cw, ch = 236, 330
for k in range(0, len(S), n):
    I = Image.new("RGB", (C * cw, R * ch)); d = ImageDraw.Draw(I)
    for j, o in enumerate(out[k:k + n]):
        f = Image.open(io.BytesIO(F[(S[k + j][0] + S[k + j][1]) // 2])).crop((0, 100, W, 440)).resize((cw - 4, int(340 * (cw - 4) / W))); X, Y = j % C * cw, j // C * ch; I.paste(f, (X, Y + 16)); d.text((X + 2, Y + 2), f"#{o['i']} {o['start']:.1f}-{o['end']:.1f} {o['f0']}Hz", fill="yellow")
    I.save(f"{w}/subs/{k // n:02d}.jpg", quality=88)
print(len(S), "subtitles")
