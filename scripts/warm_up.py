"""Read the big program files of an environment from start to end before starting it, so a slow drive does not feed them in tiny pieces. Plain Python only.  python warm_up.py <env folder> [more files]"""
import sys, os, glob, time, json
from concurrent.futures import ThreadPoolExecutor
BIG = float(os.environ.get("DUB_WARM_MB", 5)) * 2 ** 20  # the giant program files are not read ahead: of 3,900 MB only 310 are ever used. From cold: 101 s with everything, 47 s with the used files, 34 s with the small ones (2026-12-26)


def one(p):
    n = 0
    try:
        with open(p, "rb", buffering=0) as h:
            while True:
                b = h.read(1 << 23)
                if not b: return n
                n += len(b)
    except OSError: return n


def book(env): return os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/work_tests/needed_%s.json" % os.path.basename(env.rstrip("/\\"))


def note(env):
    """Called when a program is ready: remembers which files it really opened, so the next start reads only those. Reading everything pushed useful files out of the memory again (measured 2026-12-26)."""
    try:
        import ctypes; from ctypes import wintypes as w
        k, p = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi"); k.GetCurrentProcess.restype = ctypes.c_void_p; h = ctypes.c_void_p(k.GetCurrentProcess()); A = (ctypes.c_void_p * 4096)(); n = w.DWORD(); F = set()
        p.EnumProcessModulesEx(h, A, ctypes.sizeof(A), ctypes.byref(n), 3)
        for a in A[:n.value // ctypes.sizeof(ctypes.c_void_p)]: b = ctypes.create_unicode_buffer(1024); p.GetModuleFileNameExW(h, ctypes.c_void_p(a), b, 1024); F.add(b.value)
        F |= {str(c) for m in list(sys.modules.values()) for c in [getattr(m, "__dict__", {}).get("__cached__")] if isinstance(c, str)}; e = os.path.normcase(os.path.abspath(env)); F = sorted(f for f in F if os.path.normcase(os.path.abspath(f)).startswith(e) and os.path.exists(f))
        if len(F) > 50: json.dump(F, open(book(env) + ".part", "w", encoding="utf-8")); os.replace(book(env) + ".part", book(env))
    except Exception as x: print("file list not kept:", repr(x), flush=True)


def go(env, extra=(), small=5e5):
    """The files the program opened last time, read in one go. The first time: all program files, found by name."""
    t = time.time()
    try: F = [f for f in json.load(open(book(env), encoding="utf-8")) if os.path.exists(f) and os.path.getsize(f) < BIG]
    except (OSError, ValueError): F = []
    if len(F) > 50:
        with ThreadPoolExecutor(4) as a: n = sum(a.map(one, list(extra) + sorted(F, key=os.path.getsize, reverse=True)))
        return n / 2 ** 20, time.time() - t
    return everything(env, extra, small)


def everything(env, extra=(), small=5e5):
    t = time.time(); S = env + "/Lib/site-packages/"; big, tiny = [], []
    for d, D, F in os.walk(S):
        D[:] = [x for x in D if x not in ("tests", "test", "testing", "include", "gradio", "gradio_client", "omnivoice", "pandas", "tensorboard", "caffe2") and not x.endswith(".dist-info")]
        for f in F:
            if f.endswith((".dll", ".pyd")): (big if os.path.getsize(os.path.join(d, f)) > small else tiny).append(os.path.join(d, f))
            elif f.endswith(".pyc") and ("transformers" not in d or "\\models" not in d.replace("/", "\\") or any(k in d for k in ("wav2vec2", "whisper", "llama", "auto", "models\\__pycache__"))): tiny.append(os.path.join(d, f))
    with ThreadPoolExecutor(4) as a, ThreadPoolExecutor(12) as b: x = a.map(one, sorted(big + list(extra), key=os.path.getsize)); y = b.map(one, tiny); n = sum(x) + sum(y)
    return n / 2 ** 20, time.time() - t


if __name__ == "__main__": print("%.0f MB in %.0f s" % go(sys.argv[1], sys.argv[2:]))
