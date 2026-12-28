"""Picks the best recording of every feeling for the Chinese-anime voices, locks it for dubbing, and builds one clip per voice to listen to.   python scripts/anime_finish.py [output folder]"""
import os, sys, json, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); sys.path[:0] = [ROOT + "/scripts"]; os.chdir(ROOT); J = lambda p: json.load(open(p, encoding="utf-8"))
import anime_voices as A
SHOW = {"after_laughing": "TALKING, STILL LAUGHING INSIDE", "after_crying": "TALKING AFTER CRYING", "mad": "MAD (SHOUTING)", "cold": "COLD, PROUD"}; ORDER = ["normal", "happy", "after_laughing", "warm", "sad", "after_crying", "worried", "afraid", "shocked", "begging", "angry", "mad", "cold", "whispering"]


def bad(i): return [n for n, b in (("words", i["cer"] > .25), ("other person", i["sim"] < .58), ("drawn sound", i["drawn"] > .42), ("rough", i["hnr"] < (5.5 if i["v"].startswith("male") else 10)), ("wrong feeling", abs(i["ar"] - A.E[i["e"]][0]) > .22)) if b]


def finish(a):  # light: hiss out, even level. The voice itself is not touched
    import studio; p, man = a; y, r = sf.read(p, dtype="float32"); y, s = studio.clean(y, r, man, .35); y = np.trim_zeros(np.where(np.abs(y) < 2e-4, 0, y)); y = np.pad(y, (int(.03 * r), int(.12 * r))); m = pyln.Meter(r, block_size=.4); v = m.integrated_loudness(np.pad(y, (0, max(0, int(.5 * r) - len(y))))); y = y * 10 ** ((-17 - v) / 20); return (y * min(1, .95 / np.abs(y).max())).astype("f4"), s


def slide(title, sub, n, p):
    from PIL import Image, ImageDraw, ImageFont; im = Image.new("RGB", (1280, 720), (16, 18, 28)); d = ImageDraw.Draw(im); F = lambda s: ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", s); d.text((640, 250), title, font=F(54), fill=(150, 170, 255), anchor="mm"); d.text((640, 370), sub, font=F(66 if len(sub) < 26 else 50), fill=(255, 255, 255), anchor="mm"); d.text((640, 480), n, font=F(34), fill=(140, 140, 150), anchor="mm"); im.save(p)


if __name__ == "__main__":
    O = sys.argv[1] if len(sys.argv) > 1 else "anime_voice_clips"; T = "work_tests/anime/clips/"; os.makedirs(O, exist_ok=True); os.makedirs(T, exist_ok=True); X = J(A.H + "scored.json"); weak = {}
    for i in X: i["cost"] = round(float(A.cost(i, i["e"], i["base"])), 3)
    with ProcessPoolExecutor(4) as ex:
        for k, v in enumerate(A.WHO, 1):
            if len(sys.argv) > 2 and v not in sys.argv[2].split(','): continue
            C, pick = {}, []
            for e in ORDER:
                q = sorted((i for i in X if (i["v"], i["e"]) == (v, e)), key=lambda i: i["cost"] + .6 * len(bad(i)))
                if not q: continue
                pick.append(q[0]); C[e] = dict(clips=[dict(id=os.path.basename(i["p"])[:-4], p=i["p"], text=i["km"], hz=i["f0"] or i["base"]) for i in q[:2] if i is q[0] or not bad(i)])
                if bad(q[0]): weak.setdefault(v, []).append((e, bad(q[0])))
            if len(pick) < len(ORDER): print(v, "not complete yet"); continue
            os.makedirs(f"locked_voices/own_anime_{v}_0", exist_ok=True); json.dump(C, open(f"locked_voices/own_anime_{v}_0/clips.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            Y = list(ex.map(finish, [(i["p"], v.startswith("male")) for i in pick])); r = 48000; au, tx = [], []
            for n, (i, (y, s)) in enumerate(zip(pick, Y), 1): y = np.r_[np.zeros(int(.35 * r), "f4"), y, np.zeros(int(.65 * r), "f4")]; au.append(y); p = f"{T}{v}_{n}.png"; slide(v.replace("_", " ").upper().replace("BG", "BACKGROUND "), SHOW.get(i["e"], i["e"].upper()), "%d of %d" % (n, len(pick)), p); tx.append((p, len(y) / r))
            w = f"{T}{v}.wav"; sf.write(w, np.concatenate(au), r, subtype="PCM_24"); n = len(pick)
            from PIL import Image; fr, t = [], 0.
            for p, d in tx: fr.append((np.asarray(Image.open(p).convert("RGB")).tobytes(), round((t + d) * 5) - round(t * 5))); t += d
            q = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-r", "5", "-i", "-", "-i", w, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", f"{O}/{k:02d}_{v}.mp4"], stdin=subprocess.PIPE)  # this ffmpeg hangs on still pictures, so it gets finished frames
            for f, n in fr: [q.stdin.write(f) for _ in range(n)]
            q.stdin.close(); assert q.wait(120) == 0
            print("%-15s %4.0f s  same person %.2f  wrong words %.2f  longest sound %.2f s  clear %.1f dB" % (v, sum(map(len, au)) / r, np.mean([i["sim"] for i in pick]), np.mean([i["cer"] for i in pick]), max(i["drawn"] for i in pick), np.mean([s["clear"][1] for _, s in Y])), flush=True)
    print("weak:", weak)
