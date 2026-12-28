"""Faster OmniVoice decoding, same model and same maths.
The stock loop pads the guidance ("uncond") pass to the full reference length; here it runs at its own short length,
and lines of similar length are batched together. Work per line = (reference + text + speech) + speech, instead of 2 x everything."""
import math, torch
from omnivoice.models import omnivoice as ov


def pad(seqs, masks, fill):
    n = max(x.size(-1) for x in seqs); B, C = len(seqs), seqs[0].size(-2); d = seqs[0].device
    ids = torch.full((B, C, n), fill, dtype=torch.long, device=d); am = torch.zeros((B, n), dtype=torch.bool, device=d); at = torch.zeros((B, 1, n, n), dtype=torch.bool, device=d)
    for i, (x, a) in enumerate(zip(seqs, masks)):
        k = x.size(-1); ids[i, :, :k] = x; am[i, :k] = a; at[i, :, :k, :k] = True
        if k < n: r = torch.arange(k, n, device=d); at[i, :, r, r] = True
    return ids, am, at


def heads(m, ids, am, at, spans):  # logits only for the speech being generated
    h = m.llm(inputs_embeds=m._prepare_embed_inputs(ids, am), attention_mask=at, return_dict=True)[0]
    f = lambda x: m.audio_heads(x).view(1, x.size(1), m.config.num_audio_codebook, m.config.audio_vocab_size).permute(0, 2, 1, 3).float()
    return [f(h[i:i + 1, a:b]) for i, (a, b) in enumerate(spans)]


@torch.inference_mode()
def generate_iterative(self, task, cfg):
    B, C, M = task.batch_size, self.config.num_audio_codebook, self.config.audio_mask_id; T = task.target_lens
    inp = [self._prepare_inference_inputs(task.texts[i], T[i], task.ref_texts[i], task.ref_audio_tokens[i], task.langs[i], task.instructs[i], cfg.denoise) for i in range(B)]
    X = [x["input_ids"].view(C, -1) for x in inp]; A = [x["audio_mask"].view(-1) for x in inp]; L = [x.size(-1) for x in X]
    ci, ca, ct = pad(X, A, M); ui, ua, ut = pad([x[:, -t:] for x, t in zip(X, T)], [a[-t:] for a, t in zip(A, T)], M)
    tok = [torch.full((1, C, t), M, dtype=torch.long, device=self.device) for t in T]
    ts = ov._get_time_steps(t_start=0.0, t_end=1.0, num_step=cfg.num_step, t_shift=cfg.t_shift).tolist(); sch = []
    for t in T:
        tot = rem = t * C; s = []
        for k in range(cfg.num_step):
            n = rem if k == cfg.num_step - 1 else min(math.ceil(tot * (ts[k + 1] - ts[k])), rem); s.append(int(n)); rem -= int(n)
        sch.append(s)
    lay = torch.arange(C, device=self.device).view(1, -1, 1)
    for k in range(cfg.num_step):
        cl = heads(self, ci, ca, ct, [(l - t, l) for l, t in zip(L, T)]); ul = heads(self, ui, ua, ut, [(0, t) for t in T])
        for i in range(B):
            n = sch[i][k]
            if n <= 0: continue
            p, sc = self._predict_tokens_with_scoring(cl[i], ul[i], cfg); sc = sc - lay * cfg.layer_penalty_factor
            if cfg.position_temperature > 0: sc = ov._gumbel_sample(sc, cfg.position_temperature)
            sc = sc.masked_fill(tok[i] != M, -float("inf")); ix = torch.topk(sc.flatten(), n)[1]
            f = tok[i].flatten(); f[ix] = p.flatten()[ix]; tok[i] = f.view_as(tok[i])
            ci[i, :, L[i] - T[i]:L[i]] = tok[i][0]; ui[i, :, :T[i]] = tok[i][0]
    return [t[0] for t in tok]


def enable(m):
    import types; m._generate_iterative = types.MethodType(generate_iterative, m); return m
