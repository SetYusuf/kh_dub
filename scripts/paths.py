"""Where the programs and models are read from: the copy on the fast drive when it is complete, else this folder."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")


def fast():
    try: d = json.load(open(ROOT + "/config.json", encoding="utf-8")).get("fast_dir", "")
    except Exception: d = ""
    return d if d and os.path.exists(d + "/.ready") else ROOT


FAST = fast()
# a portable copy carries its downloaded models inside the project (cache/): use them without any Windows settings
for k, d in (("HF_HOME", "huggingface"), ("TORCH_HOME", "torch")):
    if os.path.isdir(f"{ROOT}/cache/{d}"): os.environ[k] = f"{ROOT}/cache/{d}"


def warm(*files):
    """Read big files once from start to end, so Windows keeps them in memory. A slow drive does this 40 times faster than the small jumps of the loaders."""
    for f in files:
        try:
            with open(f, "rb", buffering=0) as h:
                while h.read(1 << 24): pass
        except OSError: pass


def hop():
    """Start of a main program: if it was started with the python on the slow drive, continue in the same python on the fast one."""
    import sys, subprocess
    a = os.path.abspath(sys.executable).replace("\\", "/"); r = os.path.relpath(a, ROOT).replace("\\", "/") if a[:2].lower() == ROOT[:2].lower() else ""
    if FAST != ROOT and r.startswith(".venv") and os.path.exists(FAST + "/" + r): sys.exit(subprocess.call([FAST + "/" + r, "-u"] + sys.argv))
