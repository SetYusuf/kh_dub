"""The voice comes from the character's mouth, not from everywhere (user, 2026-12-26: "the voice is all over the place, like a background character").
Measured on two films: the actor stands exactly in the middle, narrow, with a short bit of room behind him. Ours was bone dry, and a ghost of the Chinese actor (up to half of the sound) was left around it in the background.
1 ghost(): what the background still shares with the separated actor is taken out, only around our lines.   2 room(): the actor's own amount of room, narrow and in the middle."""
import numpy as np
from scipy.signal import stft, istft, fftconvolve, butter, sosfilt
from scipy.ndimage import uniform_filter
dB = lambda x: 10 * np.log10(float(np.mean(np.square(x, dtype="f8"))) + 1e-12)


def ghost(b, v, r, passes=2):
    """b: background (n, 2), v: the separated actor (n, 2). The part of b that moves together with v is removed; music and effects that merely sound at the same time stay."""
    n, h = 2048, 512; m = v.mean(1); out = b.astype("f4").copy(); K = dict(fs=r, nperseg=n, noverlap=n - h)
    f, _, V = stft(m, **K); ok = ((f > 120) & (f < 9000))[:, None]
    for d in (0, 1, 2)[:passes + 1]:  # the actor himself, then his echo 12 and 23 ms later
        D = np.zeros_like(V); D[:, d:] = V[:, :V.shape[1] - d]; P = uniform_filter(np.abs(D) ** 2, (5, 21)) + 1e-10
        for c in range(out.shape[1]):
            _, _, B = stft(out[:, c], **K); X = B * np.conj(D); S = uniform_filter(X.real, (5, 21)) + 1j * uniform_filter(X.imag, (5, 21)); Q = uniform_filter(np.abs(B) ** 2, (5, 21)) + 1e-10; co = np.abs(S) ** 2 / (P * Q)
            H = S / P * np.clip((co - .06) / .25, 0, 1) * ok; _, y = istft(B - H * D, fs=r, nperseg=n, noverlap=n - h); y = y[:len(out)]; out[:len(y), c] = y
    return out


def wet(v, r, lines):
    """how much room the film puts on this person: level 40-120 ms after his words end, against the words, dB"""
    q = []
    m = v.mean(1) if v.ndim > 1 else v
    for a, b in lines:
        w = m[max(0, int(a * r)):int(b * r)]
        if len(w) < .3 * r: continue
        t = m[int((b + .04) * r):int((b + .12) * r)]; q += [dB(t) - dB(w)] if len(t) else []
    return float(np.clip(np.median(q), -32, -16)) if q else -24.


_ir = {}
def impulse(r):  # floor and walls close by (7-29 ms), then a short soft tail; the same every time
    if r not in _ir:
        g = np.random.default_rng(7); n = int(.34 * r); t = np.arange(n) / r; tail = g.standard_normal((n, 2)); mid = tail.mean(1, keepdims=True); tail = mid + .28 * (tail - mid); tail *= (10 ** (-3 * t / .30) * np.clip((t - .012) / .02, 0, 1))[:, None]; tail *= .05 / np.sqrt((tail[:int(.1 * r)] ** 2).mean()) / 8
        for ms, a in ((7.3, .30), (11.9, -.22), (17.1, .19), (23.7, -.13), (28.9, .10)): tail[int(ms * r / 1000)] += a * .5
        _ir[r] = sosfilt(butter(2, [220, 5200], "bp", fs=r, output="sos"), tail, axis=0)
    return _ir[r]


def room(y, r, w):
    """y mono -> (n + tail, 2): the dry voice in the middle plus its room at the level w (from wet())"""
    I = impulse(r); z = np.stack([fftconvolve(y, I[:, c]) for c in (0, 1)], 1); k = np.sqrt(10 ** (w / 10) * float((np.square(y)).mean()) / (float((z ** 2).mean()) * len(z) / len(y) + 1e-12)); out = z * min(k, 1.2); out[:len(y)] += np.asarray(y)[:, None]; return out
