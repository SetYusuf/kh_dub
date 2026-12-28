"""Khmer transcript of each pause-delimited phrase: python khmer_asr.py file.wav [...]"""
import sys, torch, librosa, numpy as np
from transformers import WhisperProcessor, WhisperForConditionalGeneration
M = "seanghay/whisper-small-khmer-v2"
P = WhisperProcessor.from_pretrained(M)
m = WhisperForConditionalGeneration.from_pretrained(M, torch_dtype=torch.float16).cuda().eval()
pr = torch.tensor([[m.config.decoder_start_token_id] + [t for _, t in P.get_decoder_prompt_ids(language="km", task="transcribe")]]).cuda()
for p in sys.argv[1:]:
    y, sr = librosa.load(p, sr=16000)
    g = []
    for a, b in librosa.effects.split(y, top_db=32, frame_length=1024, hop_length=160):
        if g and (a - g[-1][1]) / sr < float(__import__("os").environ.get("GAP", ".22")): g[-1][1] = b
        else: g.append([a, b])
    print("##", p, "speech %.1fs" % (sum(b - a for a, b in g) / sr))
    for a, b in g:
        if b - a < 0.4 * sr: continue
        f = P(y[max(0, a - 800):b + 800][:sr * 30], sampling_rate=sr, return_tensors="pt").input_features.half().cuda()
        with torch.no_grad(): i = m.generate(f, decoder_input_ids=pr, num_beams=2, max_new_tokens=200)
        print("  %5.2f-%5.2f f0~%3.0f %s" % (a / sr, b / sr, np.median(librosa.yin(y[a:b], fmin=60, fmax=500, sr=sr)), P.batch_decode(i, skip_special_tokens=True)[0]), flush=True)
