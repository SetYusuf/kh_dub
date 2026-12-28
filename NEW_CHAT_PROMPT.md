> **UPDATE 24 December 2026. This box wins over everything below it.**
> - Read `SKILL.md` first, sections "Casting" and "Acting". They hold the current rules.
> - The voices are now all 18 recordings in `Voice_folder/`, not 6. `scripts/casting.py` chooses them.
> - `"guide": "acted"` and `"guide": "real"` are the OLD ways: the user called the result a robot reading a script. Do not use them for a new video.
> - Every line needs the feeling of its scene. If `auto_dub.py` prints `FEELING FLAT`, do not give the video to the user.
> - English directions (`"guide": "direct"`) made women sound like a foreigner. Do not use them for women or children unless the user approves by ear.

# Prompt for a new chat: Khmer dubbing system

You are taking over a working project from an earlier chat. Read this whole file first, then `SKILL.md`, then do the job in section 1. Speak to me in short, plain English. I am not a programmer.

## 1. Your job, in this order

1. **Find out which computer you are on.** Check the graphics card, its memory, the RAM, the processor and free disk space. My main computer: RTX 3050 Laptop 4 GB, Ryzen 7 6800H, 16 GB RAM, project on `E:\claude_khmer_dub`, fast copy on `C:\khmer_dub_fast`. The other computer is about 20% weaker; its exact parts are not known yet.
2. **If this is the other computer, install the system** (section 6).
3. **Make it faster and lighter without making the voices worse** (section 5). Goals for a 1-hour movie, from link to finished file:
   - main computer: about 3 hours or less
   - weaker computer: about 3.5 hours or less
   - the laptop must stay healthy and usable: no crash, no full memory, less heat
4. **Prove it.** Time a real dub before and after on the same video, and show me both numbers. Never promise a time you did not measure or calculate from a measurement.
5. **Then keep dubbing.** When I send a link or a file, dub it.

Do not redo work that already works. Do not start by rewriting everything.

## 2. What this project does

I send a video (Chinese, English or other). The system replaces every spoken line with acted Khmer, in my own 6 cloned voices, and keeps the original picture and music. Result: `<Name>_Khmer.mp4` and `<Name>_Khmer.srt`.

The voices are made on my own graphics card. Claude's part is reading the pictures, deciding who speaks, writing the Khmer, and checking.

Steps for one video:

1. Download into `videos/<ascii_name>/`.
2. `scripts/prep.py <video> <video_dir>/work zh`: splits voice from music, writes down the speech.
3. `scripts/subs.py <video> <video_dir>/work`: finds every burned-in subtitle with time, face and pitch. Always do this if the video has subtitles: the speech recogniser missed about a third of the lines in the last video.
4. Claude looks at `work/subs/*.jpg`, decides who says each line, writes everyday spoken Khmer, and sets emotion and strength. Best example to copy: `videos/tt_7708302947641216264/make.py`.
5. `voice_lock.json`: one fixed voice per character. Start from `voice_presets.json`.
6. `scripts/auto_dub.py <video_dir> full <out.mp4>`: makes the voices, checks them, mixes the film. Run it in the background with a log file.
7. `scripts/check_final.py <out.mp4>`: loudness, clipping, damaged frames.

Main files: `auto_dub.py` (runs everything), `worker_vox.py` + `vox_batch.py` + `vox_model.py` (make the voices), `worker_judge.py` + `judges.py` (check them), `women.py` (acting for women and children), `voice_ref.py` (the voice samples), `pitch.py`, `mixer.py`, `tone.py`, `paths.py`, `make_fast.py`.

## 3. My rules. Never break these

- **Only my 6 voices** in `Voice_folder/`: 1 background woman, 2 background man, 3 grandma, 4 grandpa, 5 main woman, 6 main man. No Edge TTS, no stock voices, not even as a backup. If a file is missing or bad, stop and tell me.
- 5 is only for the main woman, 6 only for the main man. Other old people: 3 and 4. Everyone else, children too: 1 and 2. Characters who share a sample must sound different.
- One character keeps one voice for the whole movie.
- If you can't tell who is speaking, ask me. Don't guess.
- Voices must sound like real Cambodian people: human, natural, with emotion that fits the scene. Not a robot, not a foreigner speaking Khmer, not forced.
- Young women: bright and a bit sharp, but warm. Only older women are deep and warm. Set every woman's voice by her age.
- Lip timing: aim for 0.1 s. If a line does not fit, shorten the Khmer first; then slow the picture a little (at most 7%). Change voice speed by 10% at most.
- Sound: clean, music separate and quieter, 48 kHz, AAC 256k or more, peak -1 dB or lower.
- Videos up to 20 minutes: dub in full straight away. Longer: make a 1-minute sample and wait for my OK.
- Fix things in the whole system, for every new video, not only in one scene.
- Tell me before any download over 1 GB. Never delete my files. Never send my name, email or project to outside services.
- Be honest. You cannot hear sound, only measure it. Say so, and say plainly what is still weak.
- Save tokens. Tell me real progress when I ask. When a video is finished, show it in the chat.

## 4. What I like, and what failed

**Approved. Do not change:**
- Young male lead: voice 6, +3.5 semitones, formant 1.04, gain -1. "Perfect."
- Male friend: voice 2, +1 semitone, formant 1.0, pace 1.05. "Perfect."
- Both use the older way: an acted clip turned into the voice by Seed-VC. Keep it for men.
- The talking squirrel and the background man from my first video (`videos/Tiktok_Video/voice_lock.json`).

**The young woman (voice 5), history:**

| Version | How it was made | What I said |
|---|---|---|
| 1 | acted clip turned into her voice by Seed-VC | about 80% fit, but too deep, a bit robotic |
| 2 | pitch raised and stretched by computer | much worse, "forcing herself", robot |
| café test, voice 1 | Seed-VC clips | excited all the time, no calm |
| 3 | acted directly, with English directions | better voice, but a foreigner speaking Khmer |
| `voice_1.mp4`, `voice_2.mp4` | only my real Khmer recording as guide | **I have not answered yet** |

So for women and children: no pitch stretching after speaking, no English directions. The current way is `"guide": "acted"` in `voice_lock.json`: my real recording is the only guide, and the system makes the emotional clips from it.

**Still open, ask me about it:**
- I have not said yet if `videos/tt_7708302947641216264/tt_7708302947641216264_Khmer_v2.mp4` sounds Cambodian (mother, aunt, children).
- Big scenes are too soft. The actors shout and cry much harder than our voices.
- The two oldest sons in that video sound too alike (both voice 2, about 170 and 181 Hz).

**Tools that cannot hear an accent:** the Khmer speech recogniser, a language detector (`tools/lid`) and a naturalness scorer were all tested against my ears, and all failed. Do not use them to claim that a voice sounds Cambodian. Send me a short comparison instead. The public "VoxCPM2-Khmer" models on Hugging Face that were checked are exact copies of the model we already have, so don't download them.

## 5. Speed: where the time goes, and what to fix

Measured on the main computer on 2026-12-23, video of 7:41 (461 s), 137 lines, 15 new characters. The dubbing step took **2,661 s (44 min)**:

| Part | Time | Note |
|---|---|---|
| Making new character voices and moods | about 14 min | once per character, then saved in `moods/voices/` |
| Round 1: 705 recordings + checking | 14.5 min | needed |
| **Rounds 2 and 3: 780 more recordings + checking** | **15 min** | **small gain, mostly wasted** |
| Mixing | 1 min | fine |

Before that, `prep.py` took 146 s.

At this speed, a 1-hour movie with this much talking would take roughly 5 hours. With the fixes below, I expect about 2.5 to 3 hours on the main computer and a bit over 3 on the weaker one. These are calculations, not measurements. Prove them.

### Fix 1, the biggest: retry only the lines that need it

Rounds 2 and 3 only cut the "weak" lines from 100 to 93. Result by number of tries per line:

| Tries per line | Recordings | Word errors | Emotion level | Voice match | Lines off by over 0.3 s |
|---|---|---|---|---|---|
| first 2 | 274 | 13.3% | 0.558 | 0.766 | 51 |
| first 3 | 411 | 13.1% | 0.559 | 0.763 | 39 |
| **first 4** | **538** | **12.1%** | **0.560** | **0.766** | **38** |
| first 6 | 734 | 11.4% | 0.565 | 0.768 | 36 |
| all | 1,473 | 10.9% | 0.570 | 0.768 | 27 |

So extra tries help word errors and lip timing a little, but do almost nothing for emotion. Keep them for lines with a wrong length or wrong words. A line that is too long is better fixed by shorter Khmer than by more tries.

Cause: in `auto_dub.py`, `weak()` and `cost()` compare our energy with the actor's. In loud videos the actor measures about 1.0 and our voices reach about 0.6, so about 7 lines in 10 count as weak, many of them only because of energy.

What to do:
- Retry only for things a retry can fix: wrong words, wrong length, wrong voice, broken sound. Do not retry only because the energy is lower than the actor's.
- Compare energy inside the video (is this line louder than this character's normal?), not as an absolute number.
- Start with 3-4 tries, and stop early when a take is already good.
- More tries do **not** make the emotion stronger (0.558 to 0.570). Strong scenes need a better guide clip, not more tries.

### Fix 2: fit a weaker computer

- Making voices needs about 3.1 GB of graphics memory at its peak, the checker up to 2.8 GB. They take turns. Never run two graphics jobs at the same time: 4 GB will overflow and become very slow.
- Choose settings from the hardware by itself: `slots` (lines at the same time, now 24) and `kv_gb` (now 0.55) in `vox_batch.generate`, the checker's batch size, and the number of helper processes in `mixer.py`, `pitch.py` and `worker_judge.py`. Put them in one place, for example a `profile` in `config.json`: `normal`, `light`, `cool`.
- Test 8, 12, 16 and 24 slots and keep the fastest one that does not overflow.
- Keep the 10 quality steps and the same model. Do not switch to a smaller voice model.
- Less than 4 GB of graphics memory, or no NVIDIA card: tell me honestly that this system will not run well there, before you build anything.

### Fix 3: heat ("cool mode")

- The card runs at 95-100%, reaches 86-88 °C and slows itself from about 1,900 to 1,240 MHz.
- Add an optional cool mode: watch the temperature with `nvidia-smi`, and take short rests between groups of lines above a limit such as 80 °C. Measure whether it really costs time: a cooler card also runs faster.
- Do not change the power limit, drivers, antivirus or system security settings without asking me.

### Smaller ideas, only after fixes 1 to 3

- The checker takes about 0.35 s per recording. Check cheap things first (length, silence), and skip the full check for takes that already failed.
- Make the common moods of the 6 voices once, in advance, so new videos start faster.
- Keep loading from a fast SSD. A slow drive made every start 10 times slower.

### Already tried, no gain

- Bigger prompt groups in the generator.
- Closing the checker while voices are made (112 s against 115 s).
- Bigger batches in the Khmer recogniser: they changed its results.

### Rules for testing speed

- Copy the scripts before changing them (earlier copies are in `work_tests/sp/before/`).
- Use a short test first: about 60 seconds of `videos/tt_7708302947641216264`, in its own folder under `work_tests/`. Then time one full video.
- Quality must not drop. Compare word errors, voice match, clarity and timing before and after, then let me listen.
- The men must stay exactly the same: same samples, settings and seeds. `work_tests/sp/men.py` compares two finished versions of the first TikTok video.

## 6. Installing on the other computer

`setup_new_pc.ps1` exists but has **never been tested on a second computer**, and it is not complete. Fix it as you go.

**Needs:** Windows, an NVIDIA card with 4 GB or more, 16 GB RAM to be safe, about 50 GB free on an SSD, Python 3.11, ffmpeg, git.

**Copy from the main computer:**
- `SKILL.md`, `config.json`, `voices_map.json`, `voice_presets.json`, `requirements.lock.txt`, `setup_new_pc.ps1`, this file
- `scripts/`, `Voice_folder/`, `moods/`, `checkpoints/`
- `tools/voxcpm`, `tools/seed-vc` (3.6 GB)
- `models/VoxCPM2-4bit.pt` (2.4 GB), `models/emotion_dim`, `models/khmer_asr_ct2`
- `models/VoxCPM2` (4.7 GB): the daily start uses the 4-bit file, and `vox_model.load_small` reads only the config and tokenizer from this folder. So the small files should be enough; test it before leaving out the big one.
- From `E:\cache\huggingface\hub`: `models--Systran--faster-whisper-medium`, `models--adefossez--HTDemucs`, `models--seanghay--whisper-small-khmer-v2`, and any other model the scripts ask for
- From `C:\Users\<name>\.cache\torch\hub\checkpoints`: the Demucs file

**Do not copy:** `models/OmniVoice` (3.1 GB, the current steps don't use it), `.venv` and `.venv-omni` (make them new), `C:\khmer_dub_fast`, old videos and tests.

**Things the setup file misses:**
- `HF_HOME` is `E:\cache\huggingface` and `TORCH_HOME` is `E:\cache\torch` on the main computer. Set them on the new one, or the scripts won't find the models: they run offline.
- It still installs the OmniVoice package for `.venv-omni`. Find out which of its parts VoxCPM2 needs and install only those.
- `config.json` has fixed `E:/` paths, and `fast_dir` points to `C:/khmer_dub_fast`. Leave `fast_dir` empty if the project is already on a fast SSD.

**Test in this order:** both environments start, the graphics card is found, one Khmer sentence is made, a 60-second clip is dubbed, then a full video is timed.

## 7. Practical notes

- Voices 5 and 6 need `"lead": true` in `voice_lock.json`; the script refuses them for anyone else, and refuses `lead` with voices 1 to 4.
- Khmer longer than about 17 characters per second does not fit. Shorten it before the first run.
- Lock a line I like with `"take": "<path>", "tone": true` in `script.json`.
- `make.py` renumbers the lines. After a dub exists, edit `full/script.json` directly.
- After changing `.venv`, `tools` or `models` on the main computer, run `scripts/make_fast.py` again.
- Laughs, cries and screams that are not words stay original; `make.py` of the last video shows how.
- Long jobs: run them in the background with a log, and don't start a second one meanwhile.

## 8. Start now

Tell me in a few lines which computer you are on, whether it can run the system, and what you will do first. Then begin. Ask me only if you are truly blocked.
