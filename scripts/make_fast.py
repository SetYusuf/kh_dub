"""Copy the programs and models to a faster drive (the originals stay where they are; delete the copy any time, the system then uses the originals).
  .venv python scripts/make_fast.py [C:/khmer_dub_fast]
Run it again after changing anything in .venv, .venv-omni, tools or models: only changed files are copied."""
import os, sys, json, shutil, subprocess, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = (sys.argv[1:] or ["C:/khmer_dub_fast"])[0].replace("\\", "/")
SKIP = {"models": ["OmniVoice"], "tools": [".git"]}


def main():
    t = time.time(); free = shutil.disk_usage(os.path.splitdrive(os.path.abspath(D))[0] + "/").free / 2 ** 30
    have = os.path.exists(D + "/.ready"); assert have or free > 32, f"only {free:.0f} GB free on that drive, 32 needed"
    os.makedirs(D, exist_ok=True)
    if have: os.remove(D + "/.ready")
    for n in ("models", "tools", ".venv", ".venv-omni"):
        a = ["robocopy", os.path.join(ROOT, n), os.path.join(os.path.abspath(D), n), "/E", "/XJF", "/MT:16", "/R:1", "/W:1", "/NFL", "/NDL", "/NJH", "/NP", "/XD", "__none__"] + SKIP.get(n, [])
        if n == "models": a += ["/XF", os.path.join(ROOT, "models", "VoxCPM2", "model.safetensors")]  # only the compressed copy is used
        r = subprocess.run(a, capture_output=True, text=True, errors="replace"); print(n, "code", r.returncode, "%.0f s" % (time.time() - t), flush=True)
        if r.returncode >= 8: print(r.stdout[-1500:]); sys.exit("copy failed: the originals are still used")
    for n in ("models", "tools"):  # model stores use link files, which need admin rights to copy: a hard link does the same job
        for a, _, F in os.walk(os.path.join(ROOT, n)):
            if ".git" in a or "OmniVoice" in a: continue
            for f in F:
                s = os.path.join(a, f)
                if os.path.islink(s):
                    d = os.path.join(D, os.path.relpath(s, ROOT)); q = os.path.join(D, os.path.relpath(os.path.realpath(s), os.path.realpath(ROOT))); os.makedirs(os.path.dirname(d), exist_ok=True)
                    if os.path.lexists(d): os.remove(d)
                    os.link(q, d)
    open(D + "/.ready", "w").write("copy of " + ROOT); p = ROOT + "/config.json"; c = json.load(open(p, encoding="utf-8")); c["fast_dir"] = D; json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2); print("done")


if __name__ == "__main__": main()
