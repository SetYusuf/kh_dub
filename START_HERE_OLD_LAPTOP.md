# For Claude on another laptop

You have a copy of the user's Khmer dubbing project, usually cloned from their PRIVATE GitHub repository. In it: programs, all voices, emotion examples, recorded feelings, rules and Claude's notes. Not in it: Python packages and AI models (`setup_new_pc.ps1` downloads them, the same versions as on the main laptop), old films and finished dubs (not needed).

1. The folder should be on an SSD with a short path without spaces, for example `D:\claude_khmer_dub`.
2. Read `SKILL.md` (the rules "PINNED BY THE USER" always apply), then every file in `claude_memory/`: what the user liked, rejected and taught. Save those facts in your own memory. They were true on the main laptop: things about its drives do not apply here. Section 3 of `NEW_CHAT_PROMPT.md` still applies, its install and speed parts are old.
3. Needed: Windows, NVIDIA card with 4 GB or more and its driver, 16 GB RAM, about 50 GB free, Python 3.11 (`py -3.11`), ffmpeg and git on PATH. Tell the user what is missing before installing it, and that about 18 GB will be downloaded.
4. Run `powershell -ExecutionPolicy Bypass -File .\setup_new_pc.ps1` in the background with a log. It can be started again if the internet stops. It ends with a self test (12 sentences, at least 8 must be good). `python scripts/check_sounds.py` must say 0 missing (or only the ones named at the end of this file). The first start also makes the compressed voice model (about 2.5 GB, once).
5. This setup was written on the main laptop and had not been run on a second one when it was written (2026-12-28). If something fails, find the cause and fix the setup. Never change the voices, the voice model, the 10 quality steps or the way voices are made to get around a problem.
6. Speed settings choose themselves (`scripts/profile_pc.py`): `light` for a weaker laptop, `cool` rests above 80 C.
7. Then ask the user for a video link and dub 60 seconds. The user judges by ear. Tell them the measured time. Only then a full video.

Same story in a later part: use the same series file in `characters/`, so everyone keeps their voice.
Never make the repository public: it holds the user's voices. Do not push from this laptop unless the user asks.
