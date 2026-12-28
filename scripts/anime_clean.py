"""Clean copies of the user's Chinese-anime voices (voice_for_chinese_anime -> locked_voices/anime/clean). The user's own files are never changed.
Broken peaks are rebuilt, hiss and room hum taken out, a muffled recording opened up a little. Pitch, speed and throat stay exactly as recorded.   python scripts/anime_clean.py"""
import os, sys, subprocess, numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); sys.path.insert(0, ROOT + "/scripts")
IN, OUT = ROOT + "/voice_for_chinese_anime/", ROOT + "/locked_voices/anime/clean/"
# file: name used in the system, man?, how strongly the voice beats are evened (0-1), treble opened by at most (dB)
F = {"male main.wav": ("male_main", 1, .5, 4), "male villian.wav": ("male_villain", 1, .6, 4), "male king or good boss.wav": ("male_king", 1, .6, 3), "male master teacher.wav": ("male_master", 1, .6, 3), "uncle male voice.wav": ("male_bg", 1, .5, 3),
     "famale main_make_the sound clearer.wav": ("female_main", 0, .5, 3), "friend of female character.wav": ("female_teen", 0, .5, 2), "female villian.wav": ("female_villain", 0, .6, 2), "female who sound like a kid in the movie.wav": ("female_young", 0, .5, 0), "old women.wav": ("old_woman", 0, .5, 8), "kid.wav": ("kid", 0, .6, 2),
     # 2026-12-27. "speed" and "warm": what the user wrote in the file name
     "auntie_voice_adjust her voice like ahuman'.mp3": ("female_auntie", 0, .3, 6), "bg_male_voice.wav": ("male_extra", 1, .4, 3), "big fat male character.wav": ("male_fat", 1, .4, 6), "female_who_doesnt_talk_much_villian_hero_make her voice abit warm and abit faster.wav": ("female_quiet", 0, .3, 6),
     "friewnd of main character.wav": ("male_friend", 1, .7, 0), "grandma_finalize.mp3": ("female_grandma", 0, .4, 2), "grandpa_voice.mpeg": ("male_grandpa", 1, .4, 5), "kid 2.wav": ("kid2", 0, .3, 2), "mom voice.wav": ("female_mom", 0, .4, 3), "old man villain.wav": ("male_oldvillain", 1, .4, 6),
     "side female villain_make sure to fix the sound.wav": ("female_sidevillain", 0, .5, 3), "side villian_make he voice abit faster.wav": ("male_sidevillain", 1, .4, 4), "the one girl that doesnt talk much.mp3": ("female_silent", 0, .3, 4)}
SPEED = {"female_quiet": 1.08, "male_sidevillain": 1.08}; WARM = {"female_quiet": 2.0}  # speaking speed (pitch stays) and body of the voice, dB


def band(y, r):  # treble against the voice's body, dB, words only
    n = int(.04 * r); b = y[:len(y) // n * n].reshape(-1, n); e = (b ** 2).mean(1); P = np.abs(np.fft.rfft(b[e > np.percentile(e, 60)] * np.hanning(n), axis=1)) ** 2; P = P.mean(0); f = np.fft.rfftfreq(n, 1 / r); return 10 * np.log10(P[(f > 2500) & (f < 6000)].sum() / P[(f > 80) & (f < 2500)].sum())


def one(a):
    import studio; f, (n, man, depth, top) = a; p = IN + f; y, r = sf.read(p, dtype="float32", always_2d=True); y = y.mean(1); cut = int((np.abs(y) > .985).sum())
    if cut > 20: q = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(r), "-ac", "1", "-i", "-", "-af", "volume=0.6,adeclip=window=55:overlap=75:arorder=8:threshold=3", "-f", "f32le", "-"], input=y.astype("f4").tobytes(), capture_output=True, check=True); y = np.frombuffer(q.stdout, "f4")[:len(y)]
    e = np.sqrt(np.convolve(y ** 2, np.ones(int(.05 * r)) / int(.05 * r), "same")); out, i = [], 0; S = []
    while i < len(y):  # about 9 seconds at a time, cut where nobody speaks
        j = min(len(y), i + 9 * r); j = j if len(y) - j < 3 * r else j - 2 * r + int(np.argmin(e[j - 2 * r:j])); j = len(y) if len(y) - j < 3 * r else j
        z, s = studio.clean(y[i:j], r, bool(man), depth); out.append(z); S.append(s); i = j
    z = np.concatenate(out); t = band(z, r); up = float(np.clip(-13 - t, 0, top))
    if up > .3:
        F = np.fft.rfft(z); q = np.fft.rfftfreq(len(z), 1 / r); g = up / (1 + np.exp(-(np.log2(np.maximum(q, 1) / 2600)) * 4)); z = np.fft.irfft(F * 10 ** (g / 20), len(z))
    if n in WARM: F = np.fft.rfft(z); q = np.fft.rfftfreq(len(z), 1 / r); z = np.fft.irfft(F * 10 ** (WARM[n] * np.exp(-(np.log2(np.maximum(q, 1) / 320) / .9) ** 2) / 20), len(z))
    if n in SPEED: import parselmouth; from parselmouth.praat import call; z = call(parselmouth.Sound(z.astype("f8"), r), "Lengthen (overlap-add)", 75 if man else 120, 600, 1 / SPEED[n]).values[0]
    z = z * .09 / np.sqrt((z[np.abs(z) > .05 * np.abs(z).max()] ** 2).mean()); k = np.abs(z).max(); z = z * min(1, .97 / k); sf.write(OUT + n + ".wav", z.astype("f4"), r, subtype="PCM_24")
    return "%-15s broken peaks %4d -> %d | clearness %4.1f -> %4.1f dB | pauses %4.0f -> %4.0f dB | treble %.1f, opened %.1f dB" % (n, cut, (np.abs(z) > .985).sum(), np.mean([s["clear"][0] for s in S]), np.mean([s["clear"][1] for s in S]), np.mean([s["hush"][0] for s in S]), np.mean([s["hush"][1] for s in S]), t, up)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(5) as x: print("\n".join(x.map(one, [i for i in F.items() if len(sys.argv) < 2 or i[1][0] in sys.argv[1].split(",")])))
