"""Voice worker (.venv-omni): VoxCPM2 in 4-bit. JSON lines on stdin: {"cmd":"gen","jobs":[{out,text,secs,seed,ref?,mood?,mood_text?,style?}]}
Steps off the graphics card between requests so the judge can use it."""
import os, sys, json, time
T0 = time.time(); real = sys.stdout; sys.stdout = sys.stderr; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT + "/scripts")
import warm_up; print("programs read: %.0f MB in %.0f s" % warm_up.go(sys.prefix), flush=True)
import torch, soundfile as sf, vox_model
put = lambda x: (real.write(json.dumps(x) + "\n"), real.flush())
if os.path.exists(vox_model.SMALL): m = vox_model.load_small()
else: m = vox_model.load(); vox_model.save_small(m)
import vox_batch; from profile_pc import profile, Cooler; PC = profile(); cool = Cooler(PC['hot']); print('profile', PC, flush=True)
vox_model.tune(m); m.base_lm.kv_cache = m.residual_lm.kv_cache = None  # the batched path keeps its own
m.to("cpu"); torch.cuda.empty_cache(); warm_up.note(sys.prefix); put(dict(ready=round(time.time() - T0, 1)))
for line in sys.stdin:
    q = json.loads(line); t = time.time(); n = 0
    try:
        J = [j for j in q["jobs"] if not os.path.exists(j["out"])]
        m.warm(sorted({(j["ref"], "right") for j in J if j.get("ref")} | {(j["mood"], "left") for j in J if j.get("mood")})); m.to("cuda"); m.device = "cuda"
        for j in J: j["text"] = (f"({j['style']})" if j.get("style") else "") + j["text"].replace(",", " ")
        def save(i, y): os.makedirs(os.path.dirname(J[i]["out"]), exist_ok=True); sf.write(J[i]["out"] + ".part", y, 48000, subtype="PCM_24", format="WAV"); os.replace(J[i]["out"] + ".part", J[i]["out"])
        from concurrent.futures import ThreadPoolExecutor
        pen = ThreadPoolExecutor(2); wait = []; keep = lambda i, y: wait.append(pen.submit(save, i, y))  # drive E is slow: files are written beside the work, the card does not wait
        if J: vox_batch.generate(m, J, q.get("steps", 10), 2.0, done=keep, slots=PC["slots"], kv_gb=PC["kv_gb"], cool=cool)
        [w.result() for w in wait]; pen.shutdown(); n = len(J)
        r = dict(ok=n)
    except Exception as e:
        import traceback; traceback.print_exc(); r = dict(error=repr(e))
    m.to("cpu"); torch.cuda.empty_cache(); print('rested %.0f s' % cool.rest, flush=True); put(dict(r, sec=round(time.time() - t, 1), gb=round(torch.cuda.max_memory_reserved() / 2 ** 30, 2)))
