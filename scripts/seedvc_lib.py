"""Thin wrapper around Seed-VC (v1, whisper-small, 22.05 kHz) that loads the models once
and converts many short clips to one of several cached reference voices.

Usage (python):
    from seedvc_lib import SeedVC
    vc = SeedVC()                       # loads on GPU, fp16
    vc.set_ref("main_male", "ref.wav")  # caches the reference prompt
    wav, sr = vc.convert("source.wav", "main_male", steps=30)
"""
import os, sys, argparse
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import FAST as SKILL_DIR
SEEDVC_DIR = os.path.join(SKILL_DIR, "tools", "seed-vc")


class SeedVC:
    def __init__(self, fp16=True):
        cwd = os.getcwd()
        os.chdir(SEEDVC_DIR)
        sys.path.insert(0, SEEDVC_DIR)
        try:
            import inference as inf  # noqa
            args = argparse.Namespace(f0_condition=False, checkpoint=None, config=None, fp16=fp16)
            (self.model, self.semantic_fn, _f0, self.vocoder, self.campplus,
             self.to_mel, self.mel_args) = inf.load_models(args)
            self.inf = inf
        finally:
            os.chdir(cwd)
        import torch, torchaudio, librosa
        self.torch, self.torchaudio, self.librosa = torch, torchaudio, librosa
        self.device = inf.device
        self.sr = self.mel_args["sampling_rate"]  # 22050
        self.fp16 = fp16
        self.refs = {}

    def set_ref(self, name, path, max_sec=25):
        torch, ta = self.torch, self.torchaudio
        ref = self.librosa.load(path, sr=self.sr)[0][: self.sr * max_sec]
        ref = torch.tensor(ref).unsqueeze(0).float().to(self.device)
        with torch.no_grad():
            r16 = ta.functional.resample(ref, self.sr, 16000)
            S_ori = self.semantic_fn(r16)
            mel2 = self.to_mel(ref)
            feat2 = ta.compliance.kaldi.fbank(r16, num_mel_bins=80, dither=0, sample_frequency=16000)
            feat2 = feat2 - feat2.mean(dim=0, keepdim=True)
            style2 = self.campplus(feat2.unsqueeze(0))
            l2 = torch.LongTensor([mel2.size(2)]).to(self.device)
            prompt, *_ = self.model.length_regulator(S_ori, ylens=l2, n_quantizers=3, f0=None)
        self.refs[name] = (mel2, style2, prompt)

    def convert(self, src, ref_name, steps=30, cfg=0.7, length_adjust=1.0):
        torch, ta = self.torch, self.torchaudio
        mel2, style2, prompt = self.refs[ref_name]
        if isinstance(src, str):
            audio = self.librosa.load(src, sr=self.sr)[0]
        else:
            audio = src
        x = torch.tensor(audio).unsqueeze(0).float().to(self.device)
        with torch.no_grad():
            x16 = ta.functional.resample(x, self.sr, 16000)
            S_alt = self.semantic_fn(x16)  # clips are < 30 s
            mel = self.to_mel(x)
            tl = torch.LongTensor([int(mel.size(2) * length_adjust)]).to(self.device)
            cond, *_ = self.model.length_regulator(S_alt, ylens=tl, n_quantizers=3, f0=None)
            cat = torch.cat([prompt, cond], dim=1)
            with torch.autocast(device_type=self.device.type,
                                dtype=torch.float16 if self.fp16 else torch.float32):
                out = self.model.cfm.inference(cat, torch.LongTensor([cat.size(1)]).to(self.device),
                                               mel2, style2, None, steps, inference_cfg_rate=cfg)
                out = out[:, :, mel2.size(-1):]
            wav = self.vocoder(out.float()).squeeze().cpu().numpy()
        return wav.astype(np.float32), self.sr

    def embed(self, wav16k):
        """CAM++ speaker embedding (192-d, L2-normalised) for a 16 kHz numpy clip."""
        torch, ta = self.torch, self.torchaudio
        x = torch.tensor(wav16k).unsqueeze(0).float().to(self.device)
        with torch.no_grad():
            f = ta.compliance.kaldi.fbank(x, num_mel_bins=80, dither=0, sample_frequency=16000)
            f = f - f.mean(dim=0, keepdim=True)
            e = self.campplus(f.unsqueeze(0)).squeeze(0).cpu().numpy()
        return e / (np.linalg.norm(e) + 1e-9)


def load_campplus():
    """Load only the CAM++ speaker-embedding model (small, for diarization / speaker picking)."""
    import torch
    sys.path.insert(0, SEEDVC_DIR)
    os.environ.setdefault("HF_HUB_CACHE", os.path.join(SEEDVC_DIR, "checkpoints", "hf_cache"))
    from modules.campplus.DTDNN import CAMPPlus
    from huggingface_hub import hf_hub_download
    p = hf_hub_download("funasr/campplus", "campplus_cn_common.bin",
                        cache_dir=os.path.join(SEEDVC_DIR, "checkpoints"))
    m = CAMPPlus(feat_dim=80, embedding_size=192)
    m.load_state_dict(torch.load(p, map_location="cpu"))
    return m.eval()


def campplus_feat(wav16k):
    """The preparation on the processor; may run ahead, beside other work."""
    import torch, torchaudio as ta
    with torch.no_grad():
        f = ta.compliance.kaldi.fbank(torch.tensor(wav16k).unsqueeze(0).float(), num_mel_bins=80, dither=0, sample_frequency=16000)
        return f - f.mean(dim=0, keepdim=True)


def campplus_embed(model, wav16k, device="cpu", feat=None):
    import torch
    f = campplus_feat(wav16k) if feat is None else feat
    with torch.no_grad():
        e = model.to(device)(f.unsqueeze(0).to(device)).squeeze(0).cpu().numpy()
    return e / (np.linalg.norm(e) + 1e-9)
