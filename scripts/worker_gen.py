"""Generator worker (.venv-omni): loads OmniVoice once, then answers JSON lines on stdin. {"cmd":"gen","jobs":[{out,text,ref,ref_text,dur,seed,lang?}]}
Codec stays on the CPU and GPU memory is capped: when 4 GB overflows, Windows swaps and everything crawls."""
import os, sys, json, time
T0 = time.time(); real = sys.stdout; sys.stdout = sys.stderr; os.environ.update(USE_HUB_KERNELS="NO", HF_HUB_OFFLINE="1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/scripts")
import torch, numpy as np, soundfile as sf, omni_fast
from omnivoice import OmniVoice
torch.cuda.set_per_process_memory_fraction(.66)
m = omni_fast.enable(OmniVoice.from_pretrained(ROOT + "/models/OmniVoice", device_map="cpu", dtype=torch.float16)); m.audio_tokenizer.float(); P = {}
say = lambda x: (real.write(json.dumps(x) + "\n"), real.flush()); say(dict(ready=round(time.time() - T0, 1)))


def gen(jobs, steps=16, budget=2600):
    jobs = [j for j in jobs if not os.path.exists(j["out"])]
    for j in jobs:
        k = (j["ref"], j["ref_text"])
        if k not in P: P[k] = m.create_voice_clone_prompt(ref_audio=j["ref"], ref_text=j["ref_text"])
    tok = m.audio_tokenizer; m._modules.pop("audio_tokenizer", None); m.to("cuda"); object.__setattr__(m, "audio_tokenizer", tok)
    size = lambda j: P[(j["ref"], j["ref_text"])].ref_audio_tokens.shape[-1] + 25 * j["dur"] + 60
    jobs.sort(key=size); i = 0
    while i < len(jobs):
        n = 1
        while i + n < len(jobs) and n < 12 and (n + 1) * size(jobs[i + n]) <= budget: n += 1
        b = jobs[i:i + n]; i += n; torch.manual_seed(b[0]["seed"])
        y = m.generate(text=[j["text"] for j in b], language=[j.get("lang", "km") for j in b], voice_clone_prompt=[P[(j["ref"], j["ref_text"])] for j in b],
                       duration=[j["dur"] for j in b], num_step=steps, postprocess_output=False, pad_duration=0., fade_duration=.01)
        for j, q in zip(b, y): os.makedirs(os.path.dirname(j["out"]), exist_ok=True); sf.write(j["out"], q, 24000, subtype="PCM_24")
    m.to("cpu"); torch.cuda.empty_cache(); return len(jobs)


for line in sys.stdin:
    q = json.loads(line); t = time.time()
    try: say(dict(ok=gen(q["jobs"]), sec=round(time.time() - t, 1), gb=round(torch.cuda.max_memory_reserved() / 2 ** 30, 2)))
    except Exception as e:
        import traceback; traceback.print_exc(); say(dict(error=repr(e)))
