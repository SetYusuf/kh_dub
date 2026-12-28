"""Voice changer only (.venv): turns an example into a character's own voice, then goes away. Kept apart from the judge: inside it, it left so much in memory that the judge had to be loaded a second time.
{"cmd":"vc","jobs":[{src,out,ref,semi}]}"""
import os, sys, json, time
T0 = time.time(); real = sys.stdout; sys.stdout = sys.stderr
os.environ["HF_HUB_OFFLINE"] = "1"; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/scripts"); from paths import FAST
os.environ["HF_HUB_CACHE"] = os.path.join(FAST, "tools", "seed-vc", "checkpoints", "hf_cache")
say = lambda x: (real.write(json.dumps(x, ensure_ascii=True) + "\n"), real.flush())
import soundfile as sf, torch
torch.cuda.set_per_process_memory_fraction(.72)
from vc44 import VC44
print("libraries %.0f s" % (time.time() - T0), flush=True); vc = VC44(); say(dict(ready=round(time.time() - T0, 1)))
for line in sys.stdin:
    q = json.loads(line); t = time.time()
    try:
        for j in q["jobs"]:
            if os.path.exists(j["out"]): continue
            os.makedirs(os.path.dirname(j["out"]), exist_ok=True); sf.write(j["out"] + ".part", vc(j["src"], j["ref"], j.get("semi", 0)), 44100, subtype="PCM_24", format="WAV"); os.replace(j["out"] + ".part", j["out"])
        say(dict(ok=len(q["jobs"]), sec=round(time.time() - t, 1), gb=round(torch.cuda.max_memory_reserved() / 2 ** 30, 2)))
    except Exception as e:
        import traceback; traceback.print_exc(); say(dict(error=repr(e)))
