# For Claude on the second (weaker) laptop

This folder is complete: scripts, voices, moods and models. Read this file, then `SKILL.md`. Then read every file in `claude_memory/` (what the user liked, rejected and taught) and save those facts in your own memory. If that folder or the voices and models are missing, this is only the GitHub copy: ask the user for the full package made by `scripts/make_package.py`. `NEW_CHAT_PROMPT.md` holds the user's rules (section 3 always applies); its speed and install sections are older than this file.

1. Copy the whole folder to an SSD (a short path without spaces, for example `D:\claude_khmer_dub`). Do not copy `.venv` folders from the main computer.
2. The user needs Python 3.11 and ffmpeg on PATH, and an NVIDIA driver. Tell the user before starting: about 6 GB will be downloaded.
3. `powershell -ExecutionPolicy Bypass -File .\setup_new_pc.ps1`. It stops with a clear message if the card has under 4 GB or something is missing, and ends with a self test (12 sentences in voice 2).
4. Settings choose themselves (`scripts/profile_pc.py`, `"profile": "auto"` in `config.json`). They change speed, memory and heat only, never the model, the 10 quality steps or the seeds.
   - `light`: smaller groups and fewer helper programs. Chosen under 12 threads, 14 GB RAM or 4,000 MB card memory. If "GPU" in the log comes near the card's memory, or the laptop becomes slow, set it by hand.
   - `cool`: rests above 80 C.
5. Then dub a 60 second clip, time it, and only then a full video. Tell the user the measured times. Do not promise times measured on the main computer.

Voices: new videos use `scripts/casting.py` and `"way": "own"` (see "Casting" in SKILL.md). Do not change the voice method here: it is decided on the main computer with the user's ear, and changes come as new `scripts/`. Copy `characters/` between the laptops too, so part 2 of a story keeps its voices.
