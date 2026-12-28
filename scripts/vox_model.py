"""VoxCPM2 (Apache-2.0, 48 kHz, speaks Khmer, takes written acting instructions) squeezed into 4 GB:
the language part runs in 4-bit, the part that makes the sound is untouched. Needs tools/voxcpm and models/VoxCPM2."""
import os, sys, types, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import ROOT, FAST, warm; sys.path.append(FAST + "/tools/voxcpm"); os.environ.setdefault("HF_HUB_OFFLINE", "1")



def light():
    """voxcpm imports librosa only to read a wav, and librosa opens thousands of files. Same reading, same soxr resampler, no librosa."""
    if "librosa" in sys.modules: return
    import transformers, math, numpy as np, soundfile as sf, soxr; from transformers import LlamaTokenizerFast
    def rd(p, sr=22050, mono=True, **k):
        y, r = sf.read(p, dtype="float32", always_2d=True); y = y.mean(1) if y.shape[1] > 1 else y[:, 0]
        if sr and sr != r: n = math.ceil(len(y) * sr / r); y = soxr.resample(y, r, sr, quality="HQ")[:n]; y = np.pad(y, (0, n - len(y))); r = sr
        return y, r
    x = types.ModuleType("librosa"); x.load = rd; sys.modules["librosa"] = x


def load(path=ROOT + "/models/VoxCPM2", ctx=1400):
    light(); pk = types.ModuleType("voxcpm"); pk.__path__ = [FAST + "/tools/voxcpm/voxcpm"]; sys.modules["voxcpm"] = pk  # skips the package's web-app imports
    from voxcpm.model import voxcpm2 as V
    import bitsandbytes as bnb
    from safetensors import safe_open
    from transformers import LlamaTokenizerFast
    dt = torch.bfloat16; cfg = V.VoxCPMConfig.model_validate_json(open(path + "/config.json", encoding="utf-8").read()); cfg.max_length = 8
    vae = V.AudioVAEV2(config=cfg.audio_vae_config) if getattr(cfg, "audio_vae_config", None) else V.AudioVAEV2()
    ck = torch.load(path + "/audiovae.pth", map_location="cpu", weights_only=True); vae.load_state_dict(ck.get("state_dict", ck), strict=False)
    keep = {c: c.reset_parameters for c in (torch.nn.Linear, torch.nn.Embedding)}  # real weights come next: skip the slow random start
    for c in keep: c.reset_parameters = lambda self: None
    old = torch.get_default_dtype(); torch.set_default_dtype(dt)
    m = V.VoxCPM2Model(cfg, LlamaTokenizerFast.from_pretrained(path), vae, None, device="cpu"); torch.set_default_dtype(old)
    for c, f in keep.items(): c.reset_parameters = f
    for n, c in m.named_children():
        if n != "audio_vae": c.to(dt)
    P = dict(m.named_parameters()) | dict(m.named_buffers()); got = set()
    with safe_open(path + "/model.safetensors", "pt") as f, torch.no_grad():  # one tensor at a time: never two copies in RAM
        for k in f.keys():
            if k in P: P[k].copy_(f.get_tensor(k)); got.add(k)
    miss = [k for k, _ in m.named_parameters() if k not in got and not k.startswith("audio_vae.")]; assert not miss, miss[:5]
    n = 0
    for lm in (m.base_lm, m.residual_lm):
        for mod in list(lm.modules()):
            for c, l in list(mod.named_children()):
                if isinstance(l, torch.nn.Linear) and not isinstance(l, bnb.nn.Linear4bit):
                    q = bnb.nn.Linear4bit(l.in_features, l.out_features, bias=l.bias is not None, compute_dtype=dt, quant_type="nf4")
                    q.weight = bnb.nn.Params4bit(l.weight.data.float(), requires_grad=False, quant_type="nf4"); q.bias = l.bias; setattr(mod, c, q.to("cuda")); n += 1
    m = m.to("cuda").eval(); m.device = "cuda"; m.config.dtype = "bfloat16"; m.config.max_length = ctx
    for lm in (m.base_lm, m.residual_lm): lm.setup_cache(1, ctx, "cuda", dt)
    print("4-bit layers", n, "GPU %.2f GB" % (torch.cuda.memory_allocated() / 2 ** 30), file=sys.stderr, flush=True); return m


SMALL = FAST + "/models/VoxCPM2-4bit.pt"


def save_small(m):  # one-time: keep the compressed weights, so the next start does not repeat the work
    import bitsandbytes as bnb
    Q = {n: (l.weight.data.cpu(), {k: (v.cpu() if torch.is_tensor(v) else v) for k, v in l.weight.quant_state.as_dict(packed=True).items()}) for n, l in m.named_modules() if isinstance(l, bnb.nn.Linear4bit)}
    skip = {n + ".weight" for n in Q}; torch.save(dict(q=Q, rest={k: p.data.cpu() for k, p in list(m.named_parameters()) + list(m.named_buffers()) if k not in skip}), SMALL + ".part"); os.replace(SMALL + ".part", SMALL)


def load_small(path=FAST + "/models/VoxCPM2", ctx=1400):
    light(); pk = types.ModuleType("voxcpm"); pk.__path__ = [FAST + "/tools/voxcpm/voxcpm"]; sys.modules["voxcpm"] = pk
    from voxcpm.model import voxcpm2 as V
    import bitsandbytes as bnb
    from transformers import LlamaTokenizerFast
    dt = torch.bfloat16; cfg = V.VoxCPMConfig.model_validate_json(open(path + "/config.json", encoding="utf-8").read()); cfg.max_length = 8; tok = LlamaTokenizerFast.from_pretrained(path); warm(SMALL); ck = torch.load(SMALL, map_location="cpu", mmap=True, weights_only=True)
    with torch.device("meta"):
        vae = V.AudioVAEV2(config=cfg.audio_vae_config) if getattr(cfg, "audio_vae_config", None) else V.AudioVAEV2(); keep, V.resolve_runtime_device = V.resolve_runtime_device, lambda *a: "meta"; pick, V.pick_runtime_dtype = V.pick_runtime_dtype, lambda *a: "bfloat16"
        m = V.VoxCPM2Model(cfg, tok, vae, None, device="meta"); V.resolve_runtime_device, V.pick_runtime_dtype = keep, pick
    mods = dict(m.named_modules())
    for n, (w, st) in ck["q"].items():
        l = mods[n]; par, c = n.rsplit(".", 1); q = bnb.nn.Linear4bit(l.in_features, l.out_features, bias=l.bias is not None, compute_dtype=dt, quant_type="nf4", device="meta")
        q.weight = bnb.nn.Params4bit.from_prequantized(data=w, quantized_stats=st, requires_grad=False, device="cuda"); setattr(mods[par], c, q)
    mods = dict(m.named_modules())
    for k, v in ck["rest"].items():
        par, c = k.rsplit(".", 1) if "." in k else ("", k); o = mods[par]; v = v.to("cuda")
        if c in o._parameters: o._parameters[c] = torch.nn.Parameter(v, requires_grad=False)
        else: o._buffers[c] = v
    left = [k for k, p in list(m.named_parameters()) + list(m.named_buffers()) if p.is_meta]; assert not left, left[:8]
    m.eval(); m.device = "cuda"; m.config.dtype = "bfloat16"; m.config.max_length = ctx
    for lm in (m.base_lm, m.residual_lm): lm.setup_cache(1, ctx, "cuda", dt)
    return m


def tune(m):  # remember encoded references, keep the graphics memory tidy
    enc, C = m._encode_wav, {}
    def f(p, *a, **k):
        key = (p, os.path.getmtime(p), str(a), str(sorted(k.items())))
        d = p + "." + k.get("padding_mode", "right") + ".enc"  # kept beside the clip: reading it again costs over a second each time
        if key not in C and not a and set(k) <= {"padding_mode", "trim_silence_vad"} and not k.get("trim_silence_vad") and os.path.exists(d):
            q = torch.load(d, weights_only=True)
            if q["t"] == key[1]: C[key] = q["x"]
        if key not in C:  # on the CPU: reading a long clip needs more memory than the 4 GB card has left
            back = next(m.audio_vae.parameters()).device; m.audio_vae.to(f.dev); m.device = f.dev
            try: C[key] = enc(p, *a, **k)
            finally: m.audio_vae.to(back); m.device = "cuda"
            if not k.get("trim_silence_vad"): torch.save(dict(t=key[1], x=C[key].clone()), d)
        return C[key]
    f.dev = "cpu"
    def warm(clips):  # called while the language model is still off the card: there is room to read all new clips there, in a fraction of the time
        f.dev = "cuda"
        try: [f(p, padding_mode=k) for p, k in clips]
        finally: f.dev = "cpu"; m.audio_vae.cpu(); torch.cuda.empty_cache()
    m.warm = warm; m._encode_wav = f; torch.cuda.set_per_process_memory_fraction(.8); return m


@torch.inference_mode()
def say(m, text, ref="", style="", seed=0, steps=10, cfg=2.0, secs=5., mood="", mood_text=""):
    """ref = who speaks (user's sample), mood + mood_text = acted Khmer clip that sets how it is said, style = written instruction."""
    torch.manual_seed(seed); t = f"({style}){text}" if style else text; ratio = max(2.5, secs * 6.25 * 1.0 / max(1, len(m.text_tokenizer(t))))
    w = m.generate(target_text=t, reference_wav_path=ref, prompt_wav_path=mood, prompt_text=mood_text, inference_timesteps=steps, cfg_value=cfg, max_len=int(secs * 6.25) + 4)
    return w.squeeze().float().cpu().numpy()
