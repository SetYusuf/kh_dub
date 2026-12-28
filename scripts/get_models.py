"""Downloads every AI model and voice tool the project needs, in exactly the versions the main computer uses (about 12 GB). For a copy that came from GitHub.
  .venv python scripts/get_models.py            download what is missing (can be started again after a lost connection)
  .venv python scripts/get_models.py check      only compare: is every file here, and does it still exist online in the same size?
Everything stays inside the project folder: models/, tools/ and cache/."""
import os, sys, hashlib, subprocess, urllib.request
ROOT = (os.environ.get("DUB_MODELS_TO") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
for k in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"): os.environ.pop(k, None)
os.environ["HF_HOME"] = ROOT + "/cache/huggingface"; os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
HUB, SVC = ROOT + "/cache/huggingface/hub", ROOT + "/tools/seed-vc/checkpoints"
# name, version, plain folder ("dir") or model store ("store"), where, files (None = all)
M = [("openbmb/VoxCPM2", "7936080b41163874f38610f46f438e2c0757f9fd", "dir", ROOT + "/models/VoxCPM2", ["audiovae.pth", "config.json", "model.safetensors", "special_tokens_map.json", "tokenization_voxcpm2.py", "tokenizer.json", "tokenizer_config.json"]),
     ("audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim", "6eba34a2485ea31cb03600241787c3a5edab8626", "dir", ROOT + "/models/emotion_dim", ["config.json", "model.safetensors", "preprocessor_config.json", "vocab.json"]),
     ("Systran/faster-whisper-medium", "08e178d48790749d25932bbc082711ddcfdfbc4f", "store", HUB, ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]),
     ("adefossez/HTDemucs", "cbc8a9b1a87023b7fd74e7b3412e6321c0eab003", "store", HUB, ["955717e8.safetensors", "htdemucs.yaml"]),
     ("seanghay/whisper-small-khmer-v2", "1072fe2cbb1d239f7fd5df6d59f96c3ea8122ac6", "store", HUB, ["added_tokens.json", "config.json", "generation_config.json", "merges.txt", "model.safetensors", "normalizer.json", "preprocessor_config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json", "vocab.json"]),
     ("Plachta/Seed-VC", "257283f9f41585055e8f858fba4fd044e5caed6e", "store", SVC, ["config_dit_mel_seed_uvit_whisper_base_f0_44k.yml", "config_dit_mel_seed_uvit_whisper_small_wavenet.yml", "DiT_seed_v2_uvit_whisper_base_f0_44k_bigvgan_pruned_ft_ema_v2.pth", "DiT_seed_v2_uvit_whisper_small_wavenet_bigvgan_pruned.pth"]),
     ("funasr/campplus", "4fabf087b172c8d3c2e461a824025321bfab0240", "store", SVC, ["campplus_cn_common.bin"]),
     ("lj1995/VoiceConversionWebUI", "e6d0c1a17da07c33557852f9dfa2bd44cc75737d", "store", SVC, ["rmvpe.pt"]),
     ("nvidia/bigvgan_v2_22khz_80band_256x", "633ff708ed5b74903e86ff1298cf4a98e921c513", "store", SVC + "/hf_cache", ["bigvgan_generator.pt", "config.json"]),
     ("nvidia/bigvgan_v2_44khz_128band_512x", "95a9d1dcb12906c03edd938d77b9333d6ded7dfb", "store", SVC + "/hf_cache", ["bigvgan_generator.pt", "config.json"]),
     ("openai/whisper-base", "e37978b90ca9030d5170a5c07aadb050351a65bb", "store", SVC + "/hf_cache", ["added_tokens.json", "config.json", "generation_config.json", "merges.txt", "model.safetensors", "normalizer.json", "preprocessor_config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer_config.json", "vocab.json"]),
     ("openai/whisper-small", "973afd24965f72e36ca33b3055d56a652f456b4d", "store", SVC + "/hf_cache", ["config.json", "model.safetensors", "preprocessor_config.json"])]
VOX = ["voxcpm==2.0.3", "bitsandbytes==0.51.0", "einops==0.8.2", "inflect==7.6.0", "more_itertools==11.2.1", "typeguard==4.7.0"]
SEED = ("https://github.com/Plachtaa/seed-vc", "51383efd921027683c89e5348211d93ff12ac2a8")
DEMUCS = ("https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th", "8726e21a")


def run(*a, **k): subprocess.run(a, check=True, **k)


def get(only=None):
    from huggingface_hub import snapshot_download, hf_hub_download
    if not only or "seed-vc" in only:
        d = ROOT + "/tools/seed-vc"  # the program first: a clone needs an empty place, so it is fetched into the folder step by step
        if not os.path.exists(d + "/inference.py"):
            os.makedirs(d, exist_ok=True); run("git", "init", "-q", d); run("git", "-C", d, "fetch", "-q", "--depth", "1", SEED[0], SEED[1]); run("git", "-C", d, "checkout", "-q", "FETCH_HEAD")
        print("OK seed-vc program", flush=True)
    if not only or "voxcpm" in only:
        d = ROOT + "/tools/voxcpm"
        if not os.path.isdir(d + "/voxcpm-2.0.3.dist-info"): run(sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--upgrade", "--target", d, *VOX)
        print("OK voxcpm program", flush=True)
    for name, rev, kind, where, files in M:
        if only and not any(o in name for o in only): continue
        for f in files:
            if kind == "dir": hf_hub_download(name, f, revision=rev, local_dir=where)
            else: hf_hub_download(name, f, revision=rev, cache_dir=where)
        if kind == "store":  # the programs ask for "main" without internet: point it at this exact version
            r = f"{where}/models--{name.replace('/', '--')}/refs"; os.makedirs(r, exist_ok=True); open(r + "/main", "w").write(rev)
        print("OK", name, flush=True)
    if not only or "campplus" in only:
        import shutil; s = f"{SVC}/models--funasr--campplus/snapshots/{M[6][1]}/campplus_cn_common.bin"; t = ROOT + "/tools/seed-vc/campplus_cn_common.bin"
        if not os.path.exists(t): shutil.copyfile(s, t)
    if not only or "demucs" in only:
        t = f"{ROOT}/cache/torch/hub/checkpoints/{os.path.basename(DEMUCS[0])}"
        if not os.path.exists(t): os.makedirs(os.path.dirname(t), exist_ok=True); urllib.request.urlretrieve(DEMUCS[0], t + ".part"); os.replace(t + ".part", t)
        h = hashlib.sha256(open(t, "rb").read()).hexdigest(); assert h.startswith(DEMUCS[1]), "the Demucs file is damaged: delete it and start again"; print("OK demucs", flush=True)
    if not only and not os.path.exists(ROOT + "/models/khmer_asr_ct2/model.bin"): run(sys.executable, ROOT + "/scripts/make_fast_asr.py"); print("OK Khmer listener", flush=True)
    if not only: print("ALL MODELS ARE HERE. The compressed voice model is made by itself at the first start.")


def check():
    from huggingface_hub import HfApi; from concurrent.futures import ThreadPoolExecutor; bad = 0; stores = [HUB, os.path.expandvars(r"E:/cache/huggingface/hub")]
    with ThreadPoolExecutor(6) as p: info = list(p.map(lambda m: {s.rfilename: s.size for s in HfApi().model_info(m[0], revision=m[1], files_metadata=True).siblings}, M))
    for (name, rev, kind, where, files), on in zip(M, info):
        for f in files:
            q = [f"{where}/{f}"] if kind == "dir" else [f"{w}/models--{name.replace('/', '--')}/snapshots/{rev}/{f}" for w in ([where] if where != HUB else stores)]; here = next((os.path.getsize(os.path.realpath(x)) for x in q if os.path.exists(x)), None)
            if here is None or here != on.get(f): bad += 1; print("DIFFERENT", name, f, "here", here, "online", on.get(f))
    print("checked %d models, %d files, %.1f GB, %d different or missing" % (len(M), sum(len(m[4]) for m in M), sum(on.get(f) or 0 for m, on in zip(M, info) for f in m[4]) / 1e9, bad)); return bad


if __name__ == "__main__": sys.exit(1 if check() else 0) if sys.argv[1:] == ["check"] else get(sys.argv[1:] or None)
