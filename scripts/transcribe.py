"""Transcribe voice.wav with faster-whisper (CUDA, int8_float16) and write segments json.

python transcribe.py <voice.wav> <out.json> [model=medium] [language=auto]
"""
import sys, json
from faster_whisper import WhisperModel

wav, out = sys.argv[1], sys.argv[2]
model_name = sys.argv[3] if len(sys.argv) > 3 else "medium"
lang = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "auto" else None

m = WhisperModel(model_name, device="cuda", compute_type="int8_float16")
segs, info = m.transcribe(wav, language=lang, word_timestamps=True, vad_filter=True,
                          vad_parameters={"min_silence_duration_ms": 300},
                          beam_size=5, condition_on_previous_text=False)
res = {"language": info.language, "prob": info.language_probability, "segments": []}
for s in segs:
    res["segments"].append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                            "words": [{"s": round(w.start, 2), "e": round(w.end, 2), "w": w.word} for w in (s.words or [])]})
    print(f"{s.start:7.2f}-{s.end:7.2f} {s.text.strip()}")
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("language", info.language, info.language_probability, "segments", len(res["segments"]))
