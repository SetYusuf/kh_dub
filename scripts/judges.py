"""Judges used to pick takes. Load one at a time (4 GB GPU).
ASR   : Khmer transcript + character error rate (rough clarity score, use to compare takes)
Emotion: arousal / dominance / valence, 0-1 (audeering wav2vec2 dim model, measuring only)
"""
import os, re, numpy as np
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import torch
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import FAST as ROOT, warm
norm = lambda s: re.sub(r"\[[a-z\-]+\]|[\s។!?,.…៖ៗ\u200b\u17d4-\u17da]", "", s)


def cer(a, b):
    a, b = norm(a), norm(b)
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (a[i - 1] != b[j - 1]))
    return d[len(b)] / max(1, len(a))


class ASR:
    def __init__(self, dev="cuda"):
        from transformers import WhisperProcessor, WhisperForConditionalGeneration
        import glob  # direct path: seedvc_lib redirects the HF cache, which would hide this model
        g = glob.glob(os.path.join(os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface"), "hub/models--seanghay--whisper-small-khmer-v2/snapshots/*"))
        M = g[0] if g else "seanghay/whisper-small-khmer-v2"
        self.p = WhisperProcessor.from_pretrained(M)
        self.m = WhisperForConditionalGeneration.from_pretrained(M, torch_dtype=torch.float16).to(dev).eval()
        self.pr = [self.m.config.decoder_start_token_id] + [t for _, t in self.p.get_decoder_prompt_ids(language="km", task="transcribe")]

    def __call__(self, ys, bs=8, beams=2):
        out = []
        for i in range(0, len(ys), bs):
            b = [np.pad(y, (800, max(800, 16000 - len(y)))) for y in ys[i:i + bs]]
            f = self.p(b, sampling_rate=16000, return_tensors="pt").input_features.half().cuda()
            with torch.no_grad():
                g = self.m.generate(f, decoder_input_ids=torch.tensor([self.pr] * len(b)).cuda(), num_beams=beams, max_new_tokens=int(min(110, 24 + 22 * max(len(y) for y in b) / 16000)))
            out += self.p.batch_decode(g, skip_special_tokens=True)
        return out


class ASRFast:
    """Same Khmer recogniser on CTranslate2: several times faster and lighter. Made by setup from the original weights."""
    def __init__(self):
        lib = os.path.join(os.path.dirname(torch.__file__), "lib"); os.add_dll_directory(lib); os.environ["PATH"] = lib + os.pathsep + os.environ["PATH"]
        import ctranslate2, glob; from transformers import WhisperProcessor
        g = glob.glob(os.path.join(os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface"), "hub/models--seanghay--whisper-small-khmer-v2/snapshots/*"))
        warm(os.path.join(ROOT, "models", "khmer_asr_ct2", "model.bin")); self.ct, self.p = ctranslate2, WhisperProcessor.from_pretrained(g[0]); self.m = ctranslate2.models.Whisper(os.path.join(ROOT, "models", "khmer_asr_ct2"), device="cuda", compute_type="float16"); self.to("cpu")
        self.pr = self.p.tokenizer.convert_tokens_to_ids(["<|startoftranscript|>", "<|km|>", "<|transcribe|>", "<|notimestamps|>"])

    def to(self, d): self.m.load_model() if d == "cuda" else self.m.unload_model(to_cpu=True)

    def __call__(self, ys, bs=16, beams=2):
        from concurrent.futures import ThreadPoolExecutor
        def prep(i): b = [np.pad(y, (800, max(800, 16000 - len(y)))) for y in ys[i:i + bs]]; return np.ascontiguousarray(self.p(b, sampling_rate=16000, return_tensors="np").input_features.astype("f4")), max(len(y) for y in b), len(b)
        out = []; I = list(range(0, len(ys), bs))
        with ThreadPoolExecutor(1) as pool:  # the next batch is prepared while the card works on this one; same batches, same answers
            nxt = pool.submit(prep, I[0]) if I else None
            for k in range(len(I)):
                f, longest, n = nxt.result(); nxt = pool.submit(prep, I[k + 1]) if k + 1 < len(I) else None
                g = self.m.generate(self.ct.StorageView.from_array(f), [self.pr] * n, beam_size=beams, max_length=int(min(220, 2 * (28 + 22 * longest / 16000))), suppress_blank=True)
                out += self.p.batch_decode([r.sequences_ids[0] for r in g], skip_special_tokens=True)
        return out


class Emotion:
    def __init__(self, dev="cuda"):
        from transformers import Wav2Vec2Config, Wav2Vec2Model
        from safetensors.torch import load_file
        d = os.path.join(ROOT, "models", "emotion_dim")
        warm(os.path.join(d, "model.safetensors")); w = load_file(os.path.join(d, "model.safetensors")); c = Wav2Vec2Config.from_pretrained(d)
        self.m = Wav2Vec2Model(c)
        sd = {k[9:]: v for k, v in w.items() if k.startswith("wav2vec2.")}
        for a, b in (("weight_g", "parametrizations.weight.original0"), ("weight_v", "parametrizations.weight.original1")):
            k = "encoder.pos_conv_embed.conv."
            if k + a in sd: sd[k + b] = sd.pop(k + a)
        miss = self.m.load_state_dict(sd, strict=False)
        assert not [k for k in miss.missing_keys if "masked_spec" not in k], miss.missing_keys
        self.m = self.m.half().to(dev).eval()
        self.w = {k: v.float().to(dev) for k, v in w.items() if k.startswith("classifier.")}

    def __call__(self, y):
        x = torch.tensor((y - y.mean()) / (y.std() + 1e-7)).half().cuda()[None]
        with torch.no_grad():
            h = self.m(x).last_hidden_state.float().mean(1)
            h = torch.tanh(h @ self.w["classifier.dense.weight"].T + self.w["classifier.dense.bias"])
            o = h @ self.w["classifier.out_proj.weight"].T + self.w["classifier.out_proj.bias"]
        return o[0].cpu().numpy()  # arousal, dominance, valence

    def batch(self, ys, bs=8):
        """Same as calling it on each clip; clips are padded and averaged over their own length only."""
        out = []
        for i in range(0, len(ys), bs):
            b = [(y - y.mean()) / (y.std() + 1e-7) for y in ys[i:i + bs]]; n = max(max(map(len, b)), 4000); x = np.zeros((len(b), n), "f4"); a = np.zeros((len(b), n), "i8")
            for k, y in enumerate(b): x[k, :len(y)] = y; a[k, :len(y)] = 1
            with torch.no_grad():
                a = torch.tensor(a).cuda(); h = self.m(torch.tensor(x).half().cuda(), attention_mask=a).last_hidden_state.float()
                k = self.m._get_feature_vector_attention_mask(h.shape[1], a).float()[..., None]; h = (h * k).sum(1) / k.sum(1)
                h = torch.tanh(h @ self.w["classifier.dense.weight"].T + self.w["classifier.dense.bias"]); o = h @ self.w["classifier.out_proj.weight"].T + self.w["classifier.out_proj.bias"]
            out += list(o.cpu().numpy())
        return out
