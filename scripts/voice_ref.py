"""One fixed reference per character, straight from the user's sample: 48 kHz, up to 10 s, pitch and throat size from voice_lock.json."""
import os, json, subprocess, numpy as np, soundfile as sf, parselmouth
from parselmouth.praat import call
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")


def f0(y, sr, lo=65, hi=600):
    f = parselmouth.Sound(y.astype("f8"), sr).to_pitch_ac(.01, lo, pitch_ceiling=hi).selected_array["frequency"]; f = f[f > 0]; return float(np.median(f)) if len(f) else 0.


def size(y, semitones):
    """A bigger or smaller person: play the recording a little slower or faster. No speech is rebuilt by computer, so the small human irregularities stay (the old pitch tool removed a third of them: that was the robot)."""
    if abs(semitones) < .05: return y
    from fractions import Fraction; from scipy.signal import resample_poly
    r = Fraction(2 ** (-semitones / 12)).limit_denominator(200); return resample_poly(y, r.numerator, r.denominator).astype("f4")


def cut(v, a, b): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-to", str(b), "-i", ROOT + "/" + v["file"], "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4")
def level(y): return np.clip(y * .08 / np.sqrt((y[np.abs(y) > .05 * np.abs(y).max()] ** 2).mean()), -.98, .98)


def own(vd, n, c, what):
    """way "own": the user's recording itself. what = "long" (who speaks) or "guide" (one real sentence with its exact words: how a Cambodian speaks)."""
    v = json.load(open(ROOT + "/voices_map.json", encoding="utf-8"))[c["voice"]]; r = v.get("real") or dict(start=v["start"], end=v.get("end"), text=v.get("text")); p = f"{vd}/refs/{n}_{what}.wav"; tag = json.dumps(["own", v["file"], c["semitones"], v["start"] if what == "long" else [r["start"], r["end"], "end2"]]); t = p + ".json"
    if not (os.path.exists(p) and os.path.exists(t) and open(t).read() == tag):
        if what == "long":
            y = cut(v, v["start"], v["start"] + 11); q = None if v.get("whole") else np.sqrt(np.convolve(y ** 2, np.ones(4800) / 4800, "same")); y = y if v.get("whole") else y[:len(y) - 72000 + int(np.argmin(q[-72000:-2400]))]  # ends in a pause, not inside a word
        else:  # a clean end and a breath of silence: cut inside running speech, the voice maker went on with the old sentence and damaged the first word of every line
            y = cut(v, r["start"], r["end"]).copy()
            if v.get("real"): y = y[:len(y) - 1920]; y[-2880:] *= np.linspace(1, 0, 2880, dtype="f4") ** 1.5
            y = np.concatenate([y, np.zeros(16800, "f4")])
        os.makedirs(vd + "/refs", exist_ok=True); sf.write(p, level(size(y, c["semitones"])), 48000, subtype="PCM_24"); open(t, "w").write(tag)
    return p if what == "long" else dict(p=p, km=r["text"])


def make(vd, n, c, secs=10):
    if c.get("way") == "own": return own(vd, n, c, "long")
    p = f"{vd}/refs/{n}_long.wav"; tag = json.dumps([c["voice"], c["semitones"], c["formant"], secs]); t = p + ".json"
    if os.path.exists(p) and os.path.exists(t) and open(t).read() == tag: return p
    v = json.load(open(ROOT + "/voices_map.json", encoding="utf-8"))[c["voice"]]; raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(v["start"]), "-t", str(secs), "-i", ROOT + "/" + v["file"], "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout; y = np.frombuffer(raw, "f4")
    r = np.sqrt(np.convolve(y ** 2, np.ones(4800) / 4800, "same")); cut = len(y) - 48000 + int(np.argmin(r[-48000:-2400])) if len(y) > 96000 else len(y); y = y[:cut]  # end in a pause, not inside a word
    if c["semitones"] or c["formant"] != 1: y = call(parselmouth.Sound(y.astype("f8"), 48000), "Change gender", 65, 500, c["formant"], f0(y, 48000, 65, 450) * 2 ** (c["semitones"] / 12), 1.0, 1.0).values[0]
    y = y * .08 / np.sqrt((y[np.abs(y) > .05 * np.abs(y).max()] ** 2).mean()); os.makedirs(vd + "/refs", exist_ok=True); sf.write(p, np.clip(y, -.98, .98), 48000, subtype="PCM_24"); open(t, "w").write(tag); return p


def preset(name):
    """Settings for voice_lock.json from voice_presets.json, for example preset("young woman lead")."""
    c = dict(json.load(open(ROOT + "/voice_presets.json", encoding="utf-8"))[name]); v = json.load(open(ROOT + "/voices_map.json", encoding="utf-8"))[c["voice"]]
    if "hz" in c:
        y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(v["start"]), "-t", "10", "-i", ROOT + "/" + v["file"], "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4"); c["semitones"] = round(2 * 12 * float(np.log2(c.pop("hz") / f0(y, 48000, 65, 450)))) / 2
    if name.endswith("lead") : c["lead"] = True
    c["age"] = name; return c


def guide(vd, n, c):
    """The user's own recording with its exact words: a real Cambodian speaking, so the character keeps that way of speaking. Same pitch settings as the reference."""
    if c.get("way") == "own": return own(vd, n, c, "guide")
    v = json.load(open(ROOT + "/voices_map.json", encoding="utf-8"))[c["voice"]]; p = f"{vd}/refs/{n}_guide_{c['voice']}_{c['semitones']}_{c['formant']}.wav"
    if not os.path.exists(p):
        y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(v["start"]), "-to", str(v["end"]), "-i", ROOT + "/" + v["file"], "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4")
        if c["semitones"] or c["formant"] != 1: y = call(parselmouth.Sound(y.astype("f8"), 48000), "Change gender", 65, 500, c["formant"], f0(y, 48000, 65, 450) * 2 ** (c["semitones"] / 12), 1.0, 1.0).values[0]
        y = y * .08 / np.sqrt((y[np.abs(y) > .05 * np.abs(y).max()] ** 2).mean()); os.makedirs(vd + "/refs", exist_ok=True); sf.write(p, np.clip(y, -.98, .98), 48000, subtype="PCM_24")
    return dict(p=p, km=v["text"])
