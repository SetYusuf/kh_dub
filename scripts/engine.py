"""The engine: loads the voice maker and the judge once and keeps them ready for the next scene or video. Drive E needs minutes to load them.
Starts by itself when a dub needs it and stops after 45 idle minutes (memory is free again).   python scripts/engine.py start | stop | status
"start" returns at once and loads one program after the other in the background: prep.py does it, so everything is ready when the script is written.
Only programs on this computer that can read work_tests/engine.json can talk to it."""
import os, sys, json, time, secrets, subprocess, threading, hashlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing.connection import Listener, Client
from paths import ROOT, FAST
INFO = ROOT + "/work_tests/engine.json"; IDLE = 45 * 60
WHO = {"worker_vox.py": (".venv-omni/Scripts/python.exe", ("worker_vox.py", "vox_model.py", "vox_batch.py", "profile_pc.py", "warm_up.py", "paths.py")), "worker_judge.py": (".venv/Scripts/python.exe", ("worker_judge.py", "judges.py", "seedvc_lib.py", "pitch.py", "profile_pc.py", "warm_up.py", "paths.py"))}


def sign(n):  # a changed program must be loaded again
    h = hashlib.md5()
    for f in WHO[n][1] + ("../config.json",): h.update(open(f"{ROOT}/scripts/{f}", "rb").read())
    return h.hexdigest()


LOAD = threading.Lock()  # one program loads at a time: from cold, both at once took 381 s, because they fight over the slow drive and push each other's files out of the memory (2026-12-26)


class Kept:
    def __init__(s, n): s.n, s.p, s.lock, s.sig = n, None, threading.Lock(), None
    def read(s):
        l = s.p.stdout.readline()
        if not l: s.p = None; raise RuntimeError(f"{s.n} stopped, see work_tests/{s.n}.log")
        return json.loads(l)
    def end(s):
        if s.p:
            try: s.p.stdin.close(); s.p.wait(30)
            except Exception: s.p.kill()
        s.p = None
    def begin(s):
        """starts it if needed; returns how long this request waited for loading"""
        t = time.time(); g = sign(s.n)
        if s.p and (s.p.poll() is not None or s.sig != g): s.end()
        if s.p: return 0.
        py = (FAST if os.path.exists(FAST + "/" + WHO[s.n][0]) else ROOT) + "/" + WHO[s.n][0]; s.sig = g
        if s.n != "worker_vox.py": time.sleep(1)  # asked for in the same moment: the voice maker goes first, the scoring is only needed minutes later (it was luck before: 181 s of waiting, 2026-12-26)
        with LOAD: return s.launch(py, t)
    def launch(s, py, t):
        s.p = subprocess.Popen([py, "-u", ROOT + "/scripts/" + s.n], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(f"{ROOT}/work_tests/{s.n}.log", "w"), text=True, encoding="utf-8", cwd=ROOT, creationflags=0x08000000)
        r = s.read()
        if "error" in r: raise RuntimeError(r["error"])
        return time.time() - t
    def ask(s, q):
        with s.lock:
            w = s.begin()
            if q is None: return dict(ok=1, sec=0, gb=0, waited=w)
            s.p.stdin.write(json.dumps(q) + "\n"); s.p.stdin.flush(); return dict(s.read(), waited=w)


def serve():
    K = {n: Kept(n) for n in WHO}; key = secrets.token_bytes(24); L = Listener(("127.0.0.1", 0), authkey=key); last = [time.time(), 0]
    json.dump(dict(port=L.address[1], key=key.hex(), pid=os.getpid()), open(INFO + ".part", "w")); os.replace(INFO + ".part", INFO)
    def bye():
        for k in K.values(): k.end()
        try: os.remove(INFO)
        except OSError: pass
        os._exit(0)
    def idle():
        while True:
            time.sleep(20)
            if not last[1] and time.time() - last[0] > IDLE: bye()
    threading.Thread(target=idle, daemon=True).start()
    def early():  # one after the other: together they fight over the slow drive and the memory
        for n in WHO:
            last[1] += 1
            try: K[n].ask(None)
            except Exception as e: print("early start:", repr(e), flush=True)
            finally: last[1] -= 1; last[0] = time.time()
    def talk(c):
        try:
            while True:
                n, q = c.recv(); last[1] += 1
                try: r = dict(on=[k.n for k in K.values() if k.p and k.p.poll() is None]) if n == "status" else bye() if n == "stop" else dict(on=[], begun=bool(threading.Thread(target=early, daemon=True).start() or 1)) if n == "start" else K[n].ask(q)
                except Exception as e: r = dict(error=repr(e))
                finally: last[1] -= 1; last[0] = time.time()
                c.send(r)
        except (EOFError, OSError): pass
    while True:
        try: c = L.accept()
        except Exception: continue  # a wrong key, or a caller that went away
        threading.Thread(target=talk, args=(c,), daemon=True).start()


def connect(start=True):
    for t in range(150):
        try: i = json.load(open(INFO)); return Client(("127.0.0.1", i["port"]), authkey=bytes.fromhex(i["key"]))
        except (OSError, ValueError, EOFError):
            if not start: return None
            if t == 0: subprocess.Popen([sys.executable, "-u", ROOT + "/scripts/engine.py", "serve"], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=open(ROOT + "/work_tests/engine.log", "w"), stderr=subprocess.STDOUT, creationflags=0x08000000 | 0x00000200)
            time.sleep(.2)
    raise RuntimeError("the engine did not start, see work_tests/engine.log")


def early():
    """Begin loading and go on with other work. Never stops the caller, whatever happens."""
    try: c = connect(); c.send(("start", None)); c.recv(); c.close(); return True
    except Exception as e: print("the engine could not be started early:", repr(e), flush=True); return False


class Live:
    """same use as auto_dub.Worker, but the program behind it stays loaded"""
    def __init__(s, n, log=print):
        s.n, s.log, s.c = n, log, connect(); s.c.send((n, None)); s.w = True  # begins loading at once, in the background
    def get(s):
        r = s.c.recv()
        if "error" in r: raise RuntimeError(s.n + ": " + r["error"])
        return r
    def wait(s):
        if s.w: s.log(s.n, "ready, loading took %.0f s" % s.get()["waited"]); s.w = False
    def __call__(s, **q):
        s.wait()
        s.c.send((s.n, q)); r = s.get(); s.log(q["cmd"], "done in", r["sec"], "s (GPU %.2f GB)" % r["gb"]); return r["ok"]
    def close(s): s.c.close()


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "status"
    if a == "serve": serve()
    elif a == "start": print("loading in the background" if early() else "not started")
    else:
        c = connect(False)
        if not c: print("the engine is off")
        else:
            c.send((a, None))
            try: print("ready:", c.recv()["on"])
            except (EOFError, OSError): print("the engine is off now")
