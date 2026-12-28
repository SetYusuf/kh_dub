"""One place for the settings that depend on the computer. config.json: "profile": "auto" | "normal" | "light" | "cool".
auto looks at the hardware. Only speed, memory and heat change here: model, 10 quality steps, seeds and the recogniser's batch size (it changes its results) stay the same."""
import os, json, subprocess, threading, time
from paths import ROOT
SETS = {"normal": dict(slots=24, kv_gb=.55, helpers=4, mix_helpers=5, hot=0),
        "light": dict(slots=16, kv_gb=.40, helpers=3, mix_helpers=3, hot=0),
        "cool": dict(slots=24, kv_gb=.55, helpers=3, mix_helpers=3, hot=80)}  # hot: rest above this temperature


def smi(q):
    try: return [float(x) for x in subprocess.run(["nvidia-smi", "--query-gpu=" + q, "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=10, creationflags=0x08000000).stdout.splitlines()[0].split(",")]
    except Exception: return []


def name():
    n = os.environ.get("DUB_PROFILE") or json.load(open(ROOT + "/config.json", encoding="utf-8")).get("profile", "auto")
    if n != "auto": return n
    import ctypes; m = (ctypes.c_ulonglong * 8)(); m[0] = 64; ctypes.cast(m, ctypes.POINTER(ctypes.c_ulong))[0] = 64; ctypes.windll.kernel32.GlobalMemoryStatusEx(m); ram = m[1] / 2 ** 30
    return "light" if (os.cpu_count() or 4) < 12 or ram < 14 or (smi("memory.total") or [0])[0] < 4000 else "normal"


def profile(): n = name(); return dict(SETS[n], name=n)


def slim(start):
    """Starts helper programs with one maths thread each: otherwise every one of them reserves 1 GB for threads it never uses (measured 2026-12-26)."""
    k = "OPENBLAS_NUM_THREADS"; was = os.environ.get(k); os.environ[k] = "1"
    try: return start()
    finally: os.environ.pop(k) if was is None else os.environ.__setitem__(k, was)


class Cooler:
    """Call it often while the card works: above the limit it waits until the card is 5 degrees cooler, 20 s at most."""
    def __init__(s, hot): s.hot, s.t, s.rest, s.on = hot, 0., 0., True; threading.Thread(target=s.watch, daemon=True).start() if hot else None
    def watch(s):
        while s.on: s.t = (smi("temperature.gpu") or [0])[0]; time.sleep(1.5)
    def __call__(s):
        if not s.hot or s.t < s.hot: return
        t = time.time()
        while s.t > s.hot - 5 and time.time() - t < 20: time.sleep(.3)
        s.rest += time.time() - t
