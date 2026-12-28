"""Is every sound file that the voice and emotion lists name really here? For a copy on another laptop.  python scripts/check_sounds.py [git]   (git: is it in the repository)"""
import os, sys, json, glob, subprocess
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); need = {}
def walk(x, p):
    if isinstance(x, (dict, list)): [walk(v, p) for v in (x.values() if isinstance(x, dict) else x)]
    elif isinstance(x, str) and x.lower().endswith((".wav", ".mp3", ".mpeg", ".mp4")) and "/" in x.replace("\\", "/"): need.setdefault(x.replace("\\", "/"), p)
for p in ["voices_map.json", "voice_presets.json", "moods/library.json"] + glob.glob("locked_voices/*/clips.json") + glob.glob("moods/voices/*/*.json") + glob.glob("Emotion_examples/*/examples.json"):
    if os.path.exists(p): walk(json.load(open(p, encoding="utf-8")), p)
G = set(subprocess.run(["git", "-c", "core.quotepath=off", "ls-files"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()) if sys.argv[1:] == ["git"] else None
bad = {f: p for f, p in need.items() if not (f in G if G is not None else os.path.exists(f))}
for f, p in sorted(bad.items()): print("MISSING\t%s\t%s" % (f, p))
print("%d sound files needed, %d missing" % (len(need), len(bad)))
