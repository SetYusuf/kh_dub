"""Measure audio quality of speech files: noise floor, bandwidth, clipping, pitch, pauses.

python audio_qc.py <file> [<file> ...]
snr   : 95th minus 5th percentile frame level, dB (low = constant noise under the speech)
floor : 5th percentile frame level, dBFS
bw    : frequency below which 99% of the speech energy sits, and the highest band within 60 dB of peak
hf    : 4-10 kHz energy relative to 0.2-4 kHz, dB (very negative = muffled)
flat  : spectral flatness of the quietest frames, 0-1 (near 1 = hiss / wind)
"""
import sys, subprocess
import numpy as np, librosa


def load(path, sr=48000):
    stereo = b"2" == subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", path], capture_output=True).stdout.strip().strip(b",")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", "pan=mono|c0=0.5*c0+0.5*c1" if stereo else "anull", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy(), sr


def measure(path):
    y, sr = load(path)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) ** 2
    f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    lev = 10 * np.log10(S.sum(0) / (2048 * 2048 * 0.1875) + 1e-12)
    p5, p95 = np.percentile(lev, 5), np.percentile(lev, 95)
    loud, quiet = S[:, lev > np.percentile(lev, 60)].mean(1), S[:, lev <= np.percentile(lev, 8)]
    c = np.cumsum(loud) / loud.sum()
    db = 10 * np.log10(loud / loud.max() + 1e-15)
    hf = 10 * np.log10(loud[(f >= 4000) & (f < 10000)].sum() / loud[(f >= 200) & (f < 4000)].sum() + 1e-12)
    flat = float(np.median(librosa.feature.spectral_flatness(S=np.sqrt(quiet[(f > 100) & (f < 10000)]) + 1e-9)))
    y16 = librosa.resample(y, orig_sr=sr, target_sr=16000)
    f0, v, _ = librosa.pyin(y16[: 16000 * 30], fmin=60, fmax=500, sr=16000, frame_length=1024)
    f0 = f0[v]
    return dict(dur=len(y) / sr, snr=p95 - p5, floor=p5, bw99=f[np.searchsorted(c, .99)],
                bwmax=f[np.where(db > -60)[0].max()], hf=hf, flat=flat, peak=float(np.abs(y).max()),
                clip=int((np.abs(y) > 0.999).sum()), f0=float(np.median(f0)) if len(f0) else float("nan"),
                f0sd=float(np.std(12 * np.log2(f0 / np.median(f0)))) if len(f0) else float("nan"))


if __name__ == "__main__":
    print(f"{'file':34s} {'dur':>6s} {'snr':>5s} {'floor':>6s} {'bw99':>6s} {'bwmax':>6s} {'hf':>6s} {'flat':>5s} {'peak':>5s} {'clip':>5s} {'F0':>5s} {'F0sd':>5s}")
    for p in sys.argv[1:]:
        m = measure(p)
        n = "/".join(p.replace("\\", "/").split("/")[-2:])[-34:]
        print(f"{n:34s} {m['dur']:6.1f} {m['snr']:5.1f} {m['floor']:6.1f} {m['bw99']:6.0f} {m['bwmax']:6.0f} {m['hf']:6.1f} {m['flat']:5.2f} {m['peak']:5.2f} {m['clip']:5d} {m['f0']:5.0f} {m['f0sd']:5.2f}")
