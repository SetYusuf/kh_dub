"""Turn work/script_src.txt (start|end|speaker|zh|km) into work/script.json.

python build_script.py <video_dir>
"""
import sys, os, json

vd = sys.argv[1]
lines = []
for raw in open(os.path.join(vd, "work", "script_src.txt"), encoding="utf-8"):
    raw = raw.strip()
    if not raw or raw.startswith("#"):
        continue
    st, en, spk, zh, km = [x.strip() for x in raw.split("|")]
    lines.append({"start": float(st), "end": float(en), "speaker": spk, "zh": zh, "km": km})
lines.sort(key=lambda x: x["start"])
for i, l in enumerate(lines):
    l["id"] = i
json.dump({"lines": lines}, open(os.path.join(vd, "work", "script.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(len(lines), "lines")
