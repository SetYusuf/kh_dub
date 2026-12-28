"""Measure every recording in Voice_folder on the processor: who it sounds like (pitch, throat size, brightness) and where one voice changes to another.
  .venv python scripts/samples.py   -> work_tests/samples.json"""
import os, sys, json, subprocess, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import ROOT
import parselmouth; from parselmouth.praat import call
EXT = (".wav", ".mp3", ".mpeg", ".m4a", ".flac", ".ogg")


def read(p, sr=48000): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4")


def one(p):
    y = read(p, 24000).astype("f8"); s = parselmouth.Sound(y, 24000); q = s.to_pitch_ac(.01, 65, pitch_ceiling=600).selected_array["frequency"]; v = q[q > 0]; st = 12 * np.log2(v)
    f = s.to_formant_burg(.02, 5, 5500 if np.median(v) > 165 else 5000, .025, 50); T = f.ts(); g = np.interp(T, np.arange(len(q)) * .01, q) > 0; F = np.array([[f.get_value_at_time(k, t) for k in (1, 2, 3, 4)] for t in T[g][::3]])
    h = s.to_harmonicity_cc(.02, 75, .1, 1.).values; h = h[h > -100]; Y = np.abs(np.fft.rfft(y)) ** 2; w = np.fft.rfftfreq(len(y), 1 / 24000); band = lambda a, b: 10 * np.log10(Y[(w > a) & (w < b)].sum() + 1e-12)
    e = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, "same"))[::240]; quiet = 20 * np.log10(np.percentile(e, 5) / np.percentile(e, 90) + 1e-6)
    by = [int(np.median(x[x > 0])) if (x > 0).sum() > 20 else 0 for x in np.array_split(q, max(1, round(len(y) / 24000 / 10)))]
    return dict(file=os.path.basename(p), sec=round(len(y) / 24000, 1), f0=int(np.median(v)), range_st=round(float(np.percentile(st, 95) - np.percentile(st, 5)), 1), F=[int(x) for x in np.nanmedian(F, 0)], hnr=round(float(np.median(h)), 1), bright=round(band(3000, 11000) - band(150, 3000), 1), noise=round(float(quiet)), f0_by_10s=by, speech=round(float((q > 0).mean()), 2))


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    V = ROOT + "/Voice_folder/"; P = [V + f for f in sorted(os.listdir(V)) if f.lower().endswith(EXT)]
    with ProcessPoolExecutor(5) as ex: R = list(ex.map(one, P))
    json.dump(R, open(ROOT + "/work_tests/samples.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in R: print("%-26s %5.1fs f0 %3d range %4.1f F1-4 %s clear %4.1f bright %5.1f noise %d voiced %.2f %s" % (r["file"], r["sec"], r["f0"], r["range_st"], r["F"], r["hnr"], r["bright"], r["noise"], r["speech"], r["f0_by_10s"]))
