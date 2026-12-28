"""Give generated speech the tone (brightness, body) of the user's own sample. Fixed curve per character, so the voice never changes between lines."""
import numpy as np
from scipy.signal import welch, firwin2, fftconvolve
F = np.geomspace(120, 10500, 40)


def spectrum(ys, sr):  # smoothed level per band over the spoken parts only
    y = np.concatenate(ys); n = int(.02 * sr); k = len(y) // n; b = y[:k * n].reshape(k, n); e = (b ** 2).mean(1); b = b[e > np.percentile(e, 95) * .01].ravel(); f, P = welch(b, sr, nperseg=int(sr * .04))
    return np.array([10 * np.log10(P[(f >= c / 1.19) & (f <= c * 1.19)].mean() + 1e-14) for c in F])


def curve(ys, sr, ref, rsr, lo=-6, hi=9):
    d = spectrum([ref], rsr) - spectrum(ys, sr); d -= d[(F > 300) & (F < 2000)].mean(); d = np.clip(np.convolve(np.pad(d, 2, "edge"), np.ones(5) / 5, "valid"), lo, hi); return np.where(F < 250, np.clip(d, -3, 3), d)


def apply(y, sr, d):
    f = np.r_[0, F, sr / 2]; g = 10 ** (np.r_[d[0], d, d[-1]] / 20); h = firwin2(1025, f, g, fs=sr); return fftconvolve(np.pad(y, 512), h, "valid").astype("f4")[:len(y)]
