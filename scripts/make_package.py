"""Make one folder with everything another computer needs, except Python packages (setup_new_pc.ps1 installs those there).
  .venv python scripts/make_package.py <new empty folder>
Link files of the model stores become real files, so the folder can be copied with a USB drive."""
import os, sys, json, shutil, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); size = [0]


def tree(a, b, skip=lambda p: False):
    for d, D, F in os.walk(a):
        D[:] = [x for x in D if x not in (".git", "__pycache__", "blobs", ".cache", ".locks")]
        for f in F:
            s = os.path.join(d, f)
            if skip(s.replace("\\", "/")): continue
            t = os.path.join(b, os.path.relpath(s, a)); os.makedirs(os.path.dirname(t), exist_ok=True); r = os.path.realpath(s); n = os.path.getsize(r); size[0] += n
            if not (os.path.exists(t) and os.path.getsize(t) == n): shutil.copyfile(r, t)


def main(out):
    out = out.replace("\\", "/"); assert not os.path.exists(out) or not os.listdir(out) or os.path.exists(out + "/.package"), "choose a new, empty folder"
    os.makedirs(out, exist_ok=True); open(out + "/.package", "w").close(); hub = os.environ.get("HF_HOME", os.path.expanduser("~/.cache/huggingface")).replace("\\", "/") + "/hub/"
    for f in ("SKILL.md", "voices_map.json", "voice_presets.json", "requirements.lock.txt", "requirements.voice.txt", "setup_new_pc.ps1", "NEW_CHAT_PROMPT.md", "START_HERE_OLD_LAPTOP.md"): shutil.copyfile(f"{ROOT}/{f}", f"{out}/{f}")
    c = json.load(open(ROOT + "/config.json", encoding="utf-8")); c.update(fast_dir="", profile="auto"); [c.pop(k, 0) for k in ("python", "ffmpeg", "gpu")]; json.dump(c, open(out + "/config.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for d in ("scripts", "characters", "Voice_folder", "Emotion_examples", "voice_for_chinese_anime", "locked_voices", "moods", "checkpoints", "tools/voxcpm", "tools/seed-vc", "models/emotion_dim", "models/khmer_asr_ct2"): tree(f"{ROOT}/{d}", f"{out}/{d}"); print(d, "%.1f GB so far" % (size[0] / 2 ** 30), flush=True)
    tree(ROOT + "/models/VoxCPM2", out + "/models/VoxCPM2", lambda p: p.endswith(("model.safetensors", "audiovae.pth")))  # the 4-bit file holds these weights
    os.makedirs(out + "/models", exist_ok=True); shutil.copyfile(ROOT + "/models/VoxCPM2-4bit.pt", out + "/models/VoxCPM2-4bit.pt"); size[0] += os.path.getsize(ROOT + "/models/VoxCPM2-4bit.pt")
    for m in ("models--Systran--faster-whisper-medium", "models--adefossez--HTDemucs"): tree(hub + m, f"{out}/cache/huggingface/hub/{m}")
    m = "models--seanghay--whisper-small-khmer-v2"; tree(hub + m, f"{out}/cache/huggingface/hub/{m}", lambda p: p.endswith((".safetensors", ".bin", ".pt")))  # only its word list is read, the fast copy has the weights
    for f in glob.glob(os.path.expanduser("~/.cache/torch/hub/checkpoints/955717e8*.th")): os.makedirs(out + "/cache/torch/hub/checkpoints", exist_ok=True); shutil.copyfile(f, out + "/cache/torch/hub/checkpoints/" + os.path.basename(f))
    for f in glob.glob(os.path.expanduser("~/.claude/projects/E--claude-khmer-dub/memory/*.md")): os.makedirs(out + "/claude_memory", exist_ok=True); shutil.copyfile(f, out + "/claude_memory/" + os.path.basename(f))  # what the user taught Claude: the other Claude reads it before the first dub
    for d in ("videos", "work_tests"): os.makedirs(f"{out}/{d}", exist_ok=True)
    print("READY %.1f GB in %s" % (size[0] / 2 ** 30, out))


if __name__ == "__main__": main(sys.argv[1])
