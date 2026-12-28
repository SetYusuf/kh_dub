"""Stage: OmniVoice batch generation (run with .venv-omni).  python omni_gen.py jobs.json
job: {out, text, ref, ref_text, dur|null, seed, lang?, steps?, instruct?}   existing outputs are skipped.
The audio codec runs on the CPU so the whole stage stays under 2 GB of GPU memory."""
import os, sys, json, time
os.environ.setdefault("USE_HUB_KERNELS", "NO"); os.environ.setdefault("HF_HUB_OFFLINE", "1")
import torch, soundfile as sf
from omnivoice import OmniVoice
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
jobs = [j for j in json.load(open(sys.argv[1], encoding="utf-8")) if not os.path.exists(j["out"])]
if jobs:
    t0 = time.time()
    m = OmniVoice.from_pretrained(os.path.join(ROOT, "models", "OmniVoice"), device_map="cuda:0", dtype=torch.float16)
    m.audio_tokenizer.to("cpu"); torch.cuda.empty_cache(); P = {}
    for j in jobs:
        k = (j["ref"], j["ref_text"])
        if k not in P: P[k] = m.create_voice_clone_prompt(ref_audio=j["ref"], ref_text=j["ref_text"])
        torch.manual_seed(j.get("seed", 0))
        y = m.generate(text=j["text"], language=j.get("lang", "km"), voice_clone_prompt=P[k], duration=j.get("dur"), instruct=j.get("instruct"),
                       num_step=j.get("steps", 32), guidance_scale=j.get("cfg", 2.0), postprocess_output=False, pad_duration=0.0, fade_duration=0.01)[0]
        os.makedirs(os.path.dirname(j["out"]), exist_ok=True); sf.write(j["out"], y, 24000, subtype="PCM_24")
    print("generated %d in %.0fs, peak GPU %.2f GB" % (len(jobs), time.time() - t0, torch.cuda.max_memory_reserved() / 2 ** 30))
