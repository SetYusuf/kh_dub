"""Pitch and clarity work, kept in a light file so several processes can share it (parselmouth uses one core per process)."""
import os, numpy as np, soundfile as sf, parselmouth
from parselmouth.praat import call


def voice(y, sr=16000):  # pitch median, range, clarity of the voice (HNR), seconds of speech
    s = parselmouth.Sound(y.astype("f8"), sr); q = s.to_pitch_ac(.01, 75, voicing_threshold=.5, pitch_ceiling=650).selected_array["frequency"]; q = q[q > 0]
    if len(q) < 5: return 0., 0., 0., 0.
    h = s.to_harmonicity_cc(.02, 75, .1, 1.).values; h = h[h > -100]; st = 12 * np.log2(q); r = np.sqrt(np.convolve(y ** 2, np.ones(400) / 400, "same")[::160]); w = np.where(r > r.max() * .03)[0]
    return float(np.median(q)), float(np.percentile(st, 90) - np.percentile(st, 10)), float(np.median(h)) if len(h) else 0., float((w[-1] - w[0]) / 100)


def livelier(p, k=1.5):  # big lines: widen the voice's own rise and fall, same average pitch, same speed
    if os.path.exists(p + ".wide"): return
    y, r = sf.read(p); f = parselmouth.Sound(y, r).to_pitch_ac(.01, 75, pitch_ceiling=650).selected_array["frequency"]; f = f[f > 0]
    if len(f) > 8:
        m = float(np.median(f)); z = call(parselmouth.Sound(y, r), "Change gender", max(75, m / 2.2), min(700, m * 2.4), 1.0, m, k, 1.0).values[0]; sf.write(p, np.clip(z * np.abs(y).max() / max(1e-6, np.abs(z).max()), -.98, .98), r, subtype="PCM_24")
    open(p + ".wide", "w").close()


def act(a):
    """Women and children: put the line where the actor puts it (higher when excited, lower when sad) and give it as much rise and fall. Throat size stays, so it is still the same person."""
    p, base, want, rng, high = a
    if os.path.exists(p + ".wide"): return
    y, r = sf.read(p); f = parselmouth.Sound(y, r).to_pitch_ac(.01, 100, pitch_ceiling=700).selected_array["frequency"]; f = f[f > 0]
    if len(f) > 8:
        m = float(np.median(f)); q = 12 * np.log2(f); own = float(np.percentile(q, 90) - np.percentile(q, 10)); shift = float(np.clip(want - 12 * np.log2(m / base), -2.5, 3)); k = float(np.clip(rng / max(own, 1), 1.25 if high else 1, 1.5)); t = m * 2 ** (shift / 12)
        if abs(shift) > .5 or k > 1.08: z = call(parselmouth.Sound(y, r), "Change gender", max(90, m / 2.2), min(750, m * 2.4), 1.0, t, k, 1.0).values[0]; sf.write(p, np.clip(z * np.abs(y).max() / max(1e-6, np.abs(z).max()), -.98, .98), r, subtype="PCM_24")
    open(p + ".wide", "w").close()
