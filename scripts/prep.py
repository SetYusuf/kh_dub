"""First steps in one go: split voice/music, transcribe, group speakers, picture sheets for reading who speaks.
  .venv python scripts/prep.py <video.mp4> <work_dir> [language] [model]
Writes voice.wav, background_music.wav, transcript.json (text, words, speaker group, pitch) and sheets/*.jpg. Finished parts are skipped."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import hop
if __name__ == "__main__": hop()
import json, time, subprocess, numpy as np
T0 = time.time(); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/scripts"); os.environ["HF_HUB_OFFLINE"] = os.environ.get("HF_HUB_OFFLINE", "1")
import torch, soundfile as sf
lib = os.path.join(os.path.dirname(torch.__file__), "lib"); os.add_dll_directory(lib); os.environ["PATH"] = lib + os.pathsep + os.environ["PATH"]
def log(*a): print("[%5.0fs]" % (time.time() - T0), *a, flush=True)


def split(video, w, block=300, pad=4):  # five-minute blocks, so a 3-hour movie never fills the memory
    from demucs.pretrained import get_model; from demucs.apply import apply_model
    raw = w + "/orig44k.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", raw], check=True); n = sf.info(raw).frames; sr = 44100
    m = get_model("htdemucs").cpu().eval(); v = m.sources.index("vocals") if hasattr(m, "sources") else 3; log("audio out, splitter loaded")
    with sf.SoundFile(w + "/voice.part.wav", "w", sr, 2, "PCM_16") as fv, sf.SoundFile(w + "/music.part.wav", "w", sr, 2, "PCM_16") as fm:
        for a in range(0, n, block * sr):
            b = min(n, a + block * sr); s, e = max(0, a - pad * sr), min(n, b + pad * sr); x = torch.tensor(sf.read(raw, start=s, stop=e, dtype="float32", always_2d=True)[0].T); r = x.mean(0); mu, sd = r.mean(), r.std() + 1e-8
            with torch.no_grad(): y = apply_model(m, ((x - mu) / sd)[None], device="cuda", split=True, overlap=.1, shifts=0)[0] * sd + mu
            k = slice(a - s, a - s + b - a); fv.write(y[v][:, k].T.numpy()); fm.write((y.sum(0) - y[v])[:, k].T.numpy())
    os.replace(w + "/voice.part.wav", w + "/voice.wav"); os.replace(w + "/music.part.wav", w + "/background_music.wav"); del m; torch.cuda.empty_cache(); log("voice and music split, GPU %.1f GB" % (torch.cuda.max_memory_reserved() / 2 ** 30))


def transcribe(w, lang, model):
    from faster_whisper import WhisperModel, BatchedInferencePipeline; from faster_whisper.audio import decode_audio
    y = decode_audio(w + "/voice.wav", sampling_rate=16000); m = WhisperModel(model, device="cuda", compute_type="int8_float16")
    log("recogniser loaded")
    from faster_whisper.vad import get_speech_timestamps, VadOptions  # cut at real pauses first: otherwise two speakers end up glued in one line
    c = get_speech_timestamps(y, VadOptions(threshold=.45, min_silence_duration_ms=130, speech_pad_ms=60, min_speech_duration_ms=120, max_speech_duration_s=7)); clips = []
    for k in c:
        k = dict(start=k["start"] / 16000, end=k["end"] / 16000)
        if clips and k["start"] - clips[-1]["end"] < .12 and (min(k["end"] - k["start"], clips[-1]["end"] - clips[-1]["start"]) < .35): clips[-1]["end"] = k["end"]
        else: clips.append(k)
    if lang is None: lang = m.detect_language(np.concatenate([y[int(k["start"] * 16000):int(k["end"] * 16000)] for k in clips][:40]))[0]
    S, info = BatchedInferencePipeline(m).transcribe(y, language=lang, batch_size=12, word_timestamps=True, vad_filter=False, clip_timestamps=clips, beam_size=2, condition_on_previous_text=False)
    seg = []
    for s in S:
        cur = []
        for x in (s.words or []):
            if cur and x.start - cur[-1].end > .3: seg.append(cur); cur = []
            cur.append(x)
        if cur: seg.append(cur)
    seg = [dict(start=round(float(c[0].start), 2), end=round(float(c[-1].end), 2), text="".join(x.word for x in c).strip(), words=[[round(float(x.start), 2), round(float(x.end), 2), x.word] for x in c]) for c in seg]; seg = [s for s in seg if s["text"] and s["end"] - s["start"] > .08]
    del m; log("transcribed %d lines, language %s" % (len(seg), info.language)); return y, seg, info.language


def speakers(y, seg, thr=.5):
    import parselmouth; from concurrent.futures import ThreadPoolExecutor; from seedvc_lib import load_campplus, campplus_embed; from scipy.cluster.hierarchy import linkage, fcluster
    cut = lambda s: y[int(s["start"] * 16000):int(s["end"] * 16000)]
    def f0(s):
        c = cut(s)
        if len(c) < 2000: return None
        p = parselmouth.Sound(c.astype("f8"), 16000).to_pitch_ac(.01, 75, pitch_ceiling=600).selected_array["frequency"]; p = p[p > 0]; return round(float(np.median(p))) if len(p) > 4 else None
    with ThreadPoolExecutor(6) as ex: F = list(ex.map(f0, seg))
    cm = load_campplus(); E = np.array([campplus_embed(cm, np.pad(cut(s), (0, max(0, 12800 - len(cut(s)))))) for s in seg]); long = [i for i, s in enumerate(seg) if s["end"] - s["start"] >= .8]
    if len(long) > 2:
        lab = fcluster(linkage(E[long], "average", metric="cosine"), t=thr, criterion="distance"); C = {int(l): E[long][lab == l].mean(0) for l in set(lab)}; ks = list(C); M = np.array([C[k] / np.linalg.norm(C[k]) for k in ks]); q = E @ M.T
        for s, r in zip(seg, q): o = np.argsort(-r); s["spk"] = "S%d" % ks[o[0]]; s["sure"] = round(float(r[o[0]] - (r[o[1]] if len(o) > 1 else 0)), 2)
    for s, f in zip(seg, F): s["f0"] = f
    log("speaker groups:", {k: sum(s.get("spk") == k for s in seg) for k in sorted({s.get("spk", "S?") for s in seg})})


def sheets(video, w, seg, cols=4, rows=4, W=480):
    from PIL import Image, ImageDraw; from concurrent.futures import ThreadPoolExecutor; os.makedirs(w + "/sheets", exist_ok=True)
    def grab(s):
        r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-ss", "%.2f" % ((s["start"] + s["end"]) / 2), "-i", video, "-frames:v", "1", "-vf", f"scale={W}:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", "4", "-"], capture_output=True).stdout; import io
        return Image.open(io.BytesIO(r)).convert("RGB") if r else Image.new("RGB", (W, W * 9 // 16))
    with ThreadPoolExecutor(5) as ex:
        for p in range(0, len(seg), cols * rows):
            b = seg[p:p + cols * rows]; I = list(ex.map(grab, b)); h = max(i.height for i in I) + 16; sh = Image.new("RGB", (W * cols, h * ((len(b) + cols - 1) // cols)))
            for k, (i, s) in enumerate(zip(I, b)): x, z = k % cols * W, k // cols * h; sh.paste(i, (x, z + 16)); ImageDraw.Draw(sh).text((x + 4, z + 2), "line %d  %.1fs  %s  %s Hz" % (p + k, s["start"], s.get("spk"), s.get("f0")), fill="yellow")
            sh.save(w + "/sheets/%03d.jpg" % (p // (cols * rows)), quality=85)
    log("picture sheets ready")


def main(video, w, lang=None, model="medium"):
    os.makedirs(w, exist_ok=True)
    if not (os.path.exists(w + "/voice.wav") and os.path.exists(w + "/background_music.wav")): split(video, w)
    y, seg, lg = transcribe(w, None if lang in (None, "auto") else lang, model); speakers(y, seg); json.dump(dict(language=lg, segments=seg), open(w + "/transcript.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1); sheets(video, w, seg); log("PREP FINISHED")
    if os.environ.get("DUB_ENGINE") != "0": torch.cuda.empty_cache(); import engine; engine.early()  # the voice programs load while the script is being written, so nobody waits for them later


if __name__ == "__main__": main(*sys.argv[1:])
