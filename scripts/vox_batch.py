"""Several lines at once through VoxCPM2: same weights and maths as the stock one-at-a-time loop, each row keeps its own positions."""
import math, hashlib, torch, torch.nn.functional as TF
from einops import rearrange
from voxcpm.modules.minicpm4.model import apply_rotary_pos_emb


class Got(Exception): pass


def prepare(m, j, secs, cfg, steps):  # let the stock code build the input, and stop it just before it generates
    old = m._inference
    def grab(text, tm, feat, fm, **k): raise Got(text, tm, feat, fm)
    m._inference = grab
    try: m.generate(target_text=j["text"], reference_wav_path=j.get("ref", ""), prompt_wav_path=j.get("mood", ""), prompt_text=j.get("mood_text", ""), inference_timesteps=steps, cfg_value=cfg)
    except Got as e: return e.args
    finally: m._inference = old


def step(lm, x, pos, K, V, mask, rows):
    B = x.size(0); cs = None
    if lm.rope_emb is not None: cs = [c[:, None, None] for c in lm.rope_emb(pos)]
    for i, d in enumerate(lm.layers):
        a = d.self_attn; f = d.scale_depth / math.sqrt(d.num_hidden_layers) if d.use_mup else 1.; h = d.input_layernorm(x)
        q = a.q_proj(h).view(B, a.num_heads, 1, a.head_dim); k = a.k_proj(h).view(B, a.num_key_value_heads, 1, a.head_dim); v = a.v_proj(h).view(B, a.num_key_value_heads, 1, a.head_dim)
        if cs: q, k = apply_rotary_pos_emb(q, k, *cs)
        K[i][rows, :, pos] = k[:, :, 0]; V[i][rows, :, pos] = v[:, :, 0]
        o = TF.scaled_dot_product_attention(q, K[i], V[i], attn_mask=mask, enable_gqa=True); x = x + a.o_proj(o.reshape(B, -1)) * f; x = x + d.mlp(d.post_attention_layernorm(x)) * f
    return lm.norm(x)


def read(m, X, sc):
    """Read several prompts together. The filler sits after each prompt, where a causal model never looks."""
    ln = [x[0].size(1) for x in X]; n = max(ln); pad = lambda i: torch.cat([TF.pad(q[i], [0, 0] * (q[i].dim() - 2) + [0, n - q[i].size(1)]) for q in X]); text, tm, feat, fm = (pad(i) for i in range(4))
    fe = m.enc_to_lm_proj(m.feat_encoder(feat)); ix = torch.arange(len(X), device=fe.device); last = torch.tensor(ln, device=fe.device) - 1
    e, kv1 = m.base_lm(inputs_embeds=tm.unsqueeze(-1) * m.base_lm.embed_tokens(text.cpu()).to(fe.device) * sc + fm.unsqueeze(-1) * fe, is_causal=True)
    e = m.fsq_layer(e) * fm.unsqueeze(-1) + e * tm.unsqueeze(-1); r, kv2 = m.residual_lm(inputs_embeds=m.fusion_concat_proj(torch.cat((e, fm.unsqueeze(-1) * fe), -1)), is_causal=True); tail = []
    for q in X: at = q[3][0].nonzero()[:, 0] if q[3][0, -1].item() == 1 else []; k = min(3, len(at)); tail.append([q[2][0, i].clone() for i in at[-k:]] if k else [])
    return e[ix, last], r[ix, last], feat[ix, last], (kv1, kv2), ln, tail


@torch.inference_mode()
def generate(m, jobs, steps=10, cfg=2.0, min_len=2, slots=24, kv_gb=.55, done=None, rd=2, wait=5, grow=1.25, cool=None, one=True, stat=None):
    """Slots stay full: when a line ends, the next one takes its place. Takes with the same prompt read it once. done(i, wav) is called as they finish."""
    D = m.feat_decoder; same = lambda j: (j.get("ref", ""), j.get("mood", ""), j.get("mood_text", ""), j["text"]); size = {}; prep = lambda j: prepare(m, j, j["secs"], cfg, steps); mx = [int(j["secs"] * 6.25) + 4 for j in jobs]
    m.audio_vae.cpu(); m.base_lm.embed_tokens.cpu(); torch.cuda.empty_cache(); sc = m.config.lm_config.scale_emb if m.config.lm_config.use_mup else 1.0
    for j in jobs:
        if same(j) not in size: size[same(j)] = prep(j)[0].size(1)
    need = [size[same(j)] + n + 1 for j, n in zip(jobs, mx)]; Q = sorted(range(len(jobs)), key=lambda i: (max(need[k] for k in range(len(jobs)) if same(jobs[k]) == same(jobs[i])) if len(jobs) < 400 else need[i], same(jobs[i]), jobs[i]["seed"]))
    if one: Q = Q[::-1]  # one group, long lines first: small groups each ended with the card waiting for a last line
    lat = {}; out = [None] * len(jobs); kept = {}  # prompts already read whose other takes still wait

    def flush():  # the decoder visits the card only when a good number of lines is waiting
        if not lat: return
        torch.cuda.empty_cache(); m.audio_vae.to("cuda")
        for i, (q, k) in lat.items():
            z = rearrange(torch.stack(q)[None], "b t p d -> b d (t p)").to(torch.float32); n = z.size(-1); z = TF.pad(z, (0, -n % 32))  # round lengths: every new length costs the card a slow first time. The decoder only looks back, so silence after the end changes nothing
            y = m.audio_vae.decode(z); y = y[..., m.patch_size * m._decode_chunk_size * k:y.size(-1) * n // z.size(-1)]; y = y.reshape(-1).float().cpu().numpy()
            if done: done(i, y)
            else: out[i] = y
        lat.clear(); m.audio_vae.cpu(); torch.cuda.empty_cache()

    while Q:
        M = max(need[i] for i in Q) if one else min(max(need), int(need[Q[0]] * grow) + 8); per = sum(2 * l.config.num_hidden_layers * l.config.num_key_value_heads * (l.config.kv_channels or l.config.hidden_size // l.config.num_attention_heads) * 2 for l in (m.base_lm, m.residual_lm)) * M
        dev, dt = "cuda", torch.bfloat16; ts = torch.linspace(1, 0, steps + 1, device=dev, dtype=dt); ts = ts + (torch.cos(torch.pi / 2 * ts) - 1 + ts); ar = torch.arange(M, device=dev)
        B = max(1, min(slots, int(kv_gb * 2 ** 30 / per), len(Q))); cache = None; job = [-1] * B; t = [0] * B; seqs = [None] * B; G = [None] * B; pos = torch.zeros(B, dtype=torch.long, device=dev); h = r = cond = None
        while True:
            free = [b for b in range(B) if job[b] < 0]
            if Q and need[Q[0]] <= M and (len(free) >= max(1, B // wait) or len(free) == B):
                take = [];
                while Q and len(take) < len(free) and need[Q[0]] <= M: take.append(Q.pop(0))
                keys = list(dict.fromkeys(same(jobs[i]) for i in take))
                old = [k for k in keys if k in kept]; keys = [k for k in keys if k not in kept]; later = {same(jobs[i]) for i in Q}
                for ks in [[k] for k in old] + [keys[s:s + rd] for s in range(0, len(keys), rd)]:
                    if ks[0] in kept: e0, r0, c0, kvs, ln, tail = kept[ks[0]]
                    else:
                        e0, r0, c0, kvs, ln, tail = read(m, [prep(next(jobs[i] for i in take if same(jobs[i]) == k)) for k in ks], sc)
                        for x, k in enumerate(ks):
                            if k in later and len(kept) < 4: kept[k] = (e0[x:x + 1].clone(), r0[x:x + 1].clone(), c0[x:x + 1].clone(), [[(a[x:x + 1, :, :ln[x]].clone(), v[x:x + 1, :, :ln[x]].clone()) for a, v in q] for q in kvs], [ln[x]], [tail[x]])
                    if cache is None:
                        cache = [[[torch.zeros(B, k.size(1), M, k.size(3), device=dev, dtype=k.dtype) for k in kv] for kv in zip(*q)] for q in kvs]
                        h, r, cond = (torch.zeros((B,) + tuple(x.shape[1:]), device=dev, dtype=x.dtype) for x in (e0, r0, c0))
                    to, fr = [], []
                    for i in take:
                        if same(jobs[i]) in ks:
                            b = free.pop(0); x = ks.index(same(jobs[i])); to.append(b); fr.append(x); job[b], t[b], pos[b] = i, 0, ln[x]; seqs[b] = [len(tail[x])] + list(tail[x])
                            G[b] = torch.Generator(dev).manual_seed(jobs[i]["seed"] * 100003 + int(hashlib.md5(jobs[i]["text"].encode()).hexdigest()[:6], 16))  # own dice per line: a take does not depend on its neighbours
                    n = kvs[0][0][0].size(2); to, fr = torch.tensor(to, device=dev), torch.tensor(fr, device=dev); h[to], r[to], cond[to] = e0[fr], r0[fr], c0[fr]
                    for c, kv in zip(cache, kvs):
                        for i, (k, v) in enumerate(kv): c[0][i][to, :, :min(n, M)] = k[fr][:, :, :M]; c[1][i][to, :, :min(n, M)] = v[fr][:, :, :M]
                    del kvs, e0, r0, c0
                for k in [k for k in kept if k not in later]: del kept[k]
            if cool: cool()
            on = [b for b in range(B) if job[b] >= 0]
            if not on: break
            if stat is not None: stat.append(len(on))
            A = torch.tensor(on, device=dev); mu = torch.cat((m.lm_to_dit_proj(h[A]), m.res_to_dit_proj(r[A])), -1); z = torch.cat([torch.randn((1, D.in_channels, m.patch_size), generator=G[b], device=dev, dtype=mu.dtype) for b in on])
            f = D.solve_euler(x=z, t_span=ts, mu=mu, cond=cond[A].transpose(1, 2).contiguous(), cfg_value=cfg, use_cfg_zero_star=True).transpose(1, 2); stop = m.stop_head(m.stop_actn(m.stop_proj(h[A]))).argmax(-1).tolist()
            for x, b in enumerate(on):
                seqs[b].append(f[x])
                if (t[b] > min_len and stop[x] == 1) or t[b] + 1 >= mx[job[b]]: lat[job[b]] = (seqs[b][1:], seqs[b][0]); job[b] = -1
                t[b] += 1
            if all(j < 0 for j in job): continue
            fe = torch.zeros((B,) + tuple(f.shape[1:]), device=dev, dtype=f.dtype); fe[A] = f; cond = fe; e = m.enc_to_lm_proj(m.feat_encoder(fe.unsqueeze(1)))[:, 0]; p = pos.clamp(max=M - 1); mask = (ar[None] <= p[:, None])[:, None, None]; rows = torch.arange(B, device=dev)
            h = m.fsq_layer(step(m.base_lm, e, p, *cache[0], mask, rows)); r = step(m.residual_lm, m.fusion_concat_proj(torch.cat((h, e), -1)), p, *cache[1], mask, rows); pos[A] += 1
            if len(lat) >= 160: flush()
        del cache, h, r, cond; flush()
    return out
