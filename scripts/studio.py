"""A close, clean studio voice: hiss, wind and rumble out, silence between the words, no change of voice, timing or melody (user, 2026-12-25: "like a $1,000 mic, no wind in it").
Each moment of a sung or spoken tone is averaged a little with its neighbouring voice-beats: the voice repeats, noise does not. Then what is left of the steady noise is taken off, band by band."""
import numpy as np, librosa
from scipy.signal import butter, sosfiltfilt, stft, istft
from scipy.ndimage import uniform_filter1d, uniform_filter


def beats(y, r, lo):
    z = librosa.resample(y, orig_sr=r, target_sr=16000); f, v, p = librosa.pyin(z, fmin=lo, fmax=min(620, lo * 5.5), sr=16000, frame_length=1024 if lo > 100 else 2048, hop_length=80); return f


def clear(y, r, f):
    """how much of the voice repeats from beat to beat, dB (higher = cleaner)"""
    o = []
    for k in np.flatnonzero(~np.isnan(f)):
        c = int(k * .005 * r); T = int(round(r / f[k])); n = 3 * T
        if c - n < 0 or c + n + T + 3 >= len(y): continue
        a = y[c - n // 2:c + n // 2]; q = max(np.dot(a, b) / np.sqrt((a @ a) * (b @ b) + 1e-12) for d in (-2, -1, 0, 1, 2) for b in [y[c - n // 2 + T + d:c + n // 2 + T + d]]); o.append(10 * np.log10(max(q, .01) / max(1 - q, .001)))
    return float(np.median(o)) if o else 0.


known = {}


def squeeze(p, _c=known):
    """how squeezed the throat sounds: 0 = open and ringing, 1 = "something stuck in his throat" (measured on 150 shouts, 2026-12-25)"""
    if p not in _c:
        import parselmouth, soundfile as sf; from parselmouth.praat import call
        try: y, r = sf.read(p); s = parselmouth.Sound(y, r); q = call([s, s.to_pitch_ac(.01, 75, pitch_ceiling=600)], "To PointProcess (cc)"); j = call(q, "Get jitter (local)", 0, 0, .0001, .02, 1.3) * 100; h = call([s, q], "Get shimmer (local)", 0, 0, .0001, .02, 1.3, 1.6) * 100; _c[p] = float(np.clip(((j - 1.5) / 2 + (h - 5) / 6) / 2, 0, 1.5)) if j == j and h == h else 1.
        except Exception: _c[p] = 1.
    return _c[p]


def hush(y, r):
    """level of the pauses under the level of the words, dB (lower = quieter pauses)"""
    n = int(.02 * r); e = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)); return float(20 * np.log10((np.percentile(e, 8) + 1e-7) / np.percentile(e, 85)))


def clean(y, r, man, depth=.7):
    y = np.asarray(y, "f8"); y = sosfiltfilt(butter(3, 75 if man else 120, "hp", fs=r, output="sos"), y); f = beats(y, r, 70 if man else 160); a = clear(y, r, f), hush(y, r)
    ok = ~np.isnan(f)
    if ok.sum() > 8 and depth:
        t = np.arange(len(y)); k = np.arange(len(f)) * .005 * r; T = np.interp(t, k[ok], r / f[ok]); w = np.hanning(int(.02 * r)); v = np.convolve(np.interp(t, k, ok.astype(float)), w / w.sum(), "same") * depth; g = lambda s: np.interp(t + s, t, y)
        z = .40 * y + .22 * (g(-T) + g(T)) + .08 * (g(-2 * T) + g(2 * T)); F = np.fft.rfft(z - y); q = np.fft.rfftfreq(len(y), 1 / r); F *= 1 / (1 + (q / 7000) ** 6); y = y + np.fft.irfft(F, len(y)) * v
    n = 2048 if man else 1536; _, _, Z = stft(y, r, nperseg=n, noverlap=n * 3 // 4); P = np.abs(Z) ** 2; e = P.sum(0); q = e < np.percentile(e, 95) * 1e-3
    if q.sum() < 4: q = e <= np.percentile(e, 8)
    N = np.median(P[:, q], 1, keepdims=True) * 1.45; N = np.minimum(N, np.percentile(e, 95) * 1e-3 / len(N) * 4); G = np.sqrt(np.clip(1 - 2.2 * N / (uniform_filter(P, (3, 3)) + 1e-20), .02, 1)); G = uniform_filter(G, (3, 3)); _, y2 = istft(Z * G, r, nperseg=n, noverlap=n * 3 // 4); y = np.pad(y2, (0, max(0, len(y) - len(y2))))[:len(y)]
    e = np.sqrt(uniform_filter1d(y ** 2, int(.025 * r)) + 1e-14); g = uniform_filter1d(np.clip((20 * np.log10(e / e.max()) + 50) / 10, 0, 1), int(.03 * r)); y = y * (.03 + .97 * g)
    return y.astype("f4"), dict(clear=(round(a[0], 1), round(clear(y, r, f), 1)), hush=(round(a[1]), round(hush(y, r))))
