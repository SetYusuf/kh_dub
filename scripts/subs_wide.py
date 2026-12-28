"""Burned-in subtitles of a widescreen film: time of each one, and picture sheets with the whole frame, so the words AND the speaker are seen together.
  .venv python scripts/subs_wide.py <video.mp4> <work_dir> [top] [bottom]"""
import sys, os, json, subprocess, numpy as np; from PIL import Image, ImageDraw
v, w = sys.argv[1:3]; a, b = [float(x) for x in (sys.argv[3:5] or (.84, .97))]; FPS = 6; W, H = 640, 266
p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-threads", "4", "-i", v, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); M = []; F = {}; S = []; cur = None; i = 0; prev = None
def close(c):
    if c and c[1] - c[0] >= 3: S.append(c)
while True:
    r = p.stdout.read(W * H * 3)
    if len(r) < W * H * 3: break
    f = np.frombuffer(r, "u1").reshape(H, W, 3); g = f[int(a * H):int(b * H), W // 6:-W // 6].astype(int); m = (g.min(2) > 200); lo = g.max(2) < 90; near = np.zeros_like(m); near[1:] |= lo[:-1]; near[:-1] |= lo[1:]; near[:, 1:] |= lo[:, :-1]; near[:, :-1] |= lo[:, 1:]; m &= True
    edge = (np.abs(np.diff(g.mean(2), axis=1)) > 60).sum(); on = 30 < m.sum() < 2600 and edge > 60
    if cur and on and (prev & m).sum() / max(1, min(prev.sum(), m.sum())) > .6: cur[1] = i + 1; cur[2].append(f) if len(cur[2]) < 200 and (i - cur[0]) % 3 == 0 else None
    else: close(cur); cur = [i, i + 1, [f]] if on else None
    prev = m; i += 1
close(cur); os.makedirs(w + "/subs", exist_ok=True); json.dump([dict(i=k, start=round(s / FPS, 2), end=round(e / FPS, 2)) for k, (s, e, _) in enumerate(S)], open(w + "/subs.json", "w")); C, R = 4, 6
for k in range(0, len(S), C * R):
    I = Image.new("RGB", (C * 500, R * 224)); d = ImageDraw.Draw(I)
    for j, (s, e, fr) in enumerate(S[k:k + C * R]): x, y = j % C * 500, j // C * 224; I.paste(Image.fromarray(fr[len(fr) // 2]).resize((496, 206), Image.LANCZOS), (x, y + 16)); d.text((x + 3, y + 2), "#%d  %.1f-%.1f" % (k + j, s / FPS, e / FPS), fill="yellow")
    I.save("%s/subs/%02d.jpg" % (w, k // (C * R)), quality=90)
print(len(S), "subtitles")
