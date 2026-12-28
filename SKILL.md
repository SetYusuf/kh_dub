---
name: claude-khmer-dub
description: Dub a video (Chinese, English or any language) into Khmer (ខ្មែរ) with the user's own cloned voice samples and acted emotion - and output a dubbed mp4 plus a Khmer .srt. Use this whenever the user gives a video file or link and asks to dub it, voice it over, translate it to Khmer, or make a Khmer version, even if they only drop a video and say "dub this".
---

# Khmer Dub (the user's own voice samples)

Input: one video (file or link). Output: `<Name>_Khmer.mp4` and `<Name>_Khmer.srt`, original picture and music kept, every spoken line replaced by acted Khmer.

Environment: Windows, NVIDIA RTX 3050 with 4 GB VRAM. Windows commands only. Run stages one at a time (each script loads its model once and exits). SKILL_DIR is the folder of this file.

## PINNED BY THE USER (2026-12-27, said three times): check these in EVERY video, before writing lines and again before sending

1. **Laugh, cry, scream:** the original audio, never generated. When words start, the Khmer goes on.
2. **Crowd behind the character, or a character walking past a crowd:** the original audio, no Khmer.
3. **Main character inside a crowd and the people talk to each other:** Khmer, different voices, each at its own volume, one louder, another lower. Never two at the same level (`"gain"` of each person in cast.json). The main character's volume stays.
4. **Every voice comes from that character's mouth,** never from everywhere like background sound: start, stop and loudness follow the actor (`mouth.py`, `mixer.py`), nobody speaks over a closed mouth.
5. **Chinese anime voices go by file name:** the name of the file in `voice_for_chinese_anime/` says which character gets it, and notes in the name ("abit faster", "warm", "clearer") are done in `scripts/anime_clean.py`. No file fits: make a new voice that fits the character and sounds human, never like a robot.
6. **The main woman gets the main female voice** (`female_main`), never the deep quiet one (`female_quiet`) or a side voice, even if she talks little or looks cold. Decide who is a main character from the whole story (looks, time on screen, name in the subtitles) BEFORE casting; the file note "doesn't talk much" is for side women only. (User, 2026-12-27: "the woman is the main character but you put her in the deep voice".)

## Hard rules

- Voices come only from `Voice_folder/` (map: `voices_map.json`). No Edge, MMS or any stock voice, not even as a fallback. If a sample is missing or bad, stop and tell the user.
- Never guess who is speaking. If picture, subtitle and voice do not settle it, ask the user.
- One character, one voice: settings live in `<video>/voice_lock.json`, and every line and every retake reads it. Never change it mid-movie.
- Length rule: a video of 20 minutes or less is dubbed in full straight away, no sample and no approval step. Over 20 minutes (2-3 hour movies): dub a 1-minute sample first, and do the rest only after the user approves it. Always show the table character -> voice -> pitch in the report.
- Speed changes of the picture are allowed only as small local slow-downs viewers will not notice, and only after shortening the Khmer did not make the line fit.
- Never say it is done until the file exists, plays and was measured (`scripts/check_final.py`). Say plainly what falls short.
- Never invent dialogue. Do not edit the picture otherwise. Never delete the user's files. Tell the user before downloads over 1 GB.
- Voices come from VoxCPM2 (Apache-2.0, commercial use allowed). Seed-VC converts the acted mood clips.
- Never guide the Khmer voice with the foreign actor's audio: the user heard a foreign accent. The actor is only measured (energy, pitch, timing).
- A take the user likes is locked with `"take": "<path>", "tone": true` on its line in script.json and is never changed again (`tone` keeps the same finishing as when the user heard it; leave it out only for takes from before December 2026).

## Casting (new videos: always this way)

`voices_map.json` lists every recording in `Voice_folder/` (18), who it suits (`fits`), its pitch and one `real` sentence with its exact words. 5 is only for the main woman, 6 only for the main man.

1. Write `<Name>/characters.json` (format at the top of `scripts/casting.py`): story name, and for each character type (small boy, girl, teen girl, mature woman, old man ...), who, lead, number of lines, and the actor's usual pitch if known. An animal needs its own sample: if there is none, ask the user for one.
2. `.venv` `python scripts/casting.py <Name>` writes `voice_lock.json`. Nobody shares a voice: the same sample is used again only at least 1.5 semitones apart.
   Main characters (`"lead": true`) get their own sample by themselves: main man `male_main_finalize`, main boy `kid 1`, main girl `kid 2`. The main woman gets `main_female_finalze`, never moved, as in the dating video the user liked.
3. **Part 2 of a story: use the same `series` name and the same character names.** They then get exactly the same voices from `characters/<series>.json`. Never delete that folder.

How it speaks (`"way": "own"`): the sample decides only WHO speaks. It is played a little slower or faster (bigger or smaller person: adults up to 1.5 semitones, children 1 down or 2 up). Never rebuild speech with Praat (pitch, range or length): it removes the small human irregularities and sounds like a robot. Children always get a kid sample.

## Acting (every video, every line)

The user rejected version 3 of the family drama: good voices, but "a robot reading a script". Its guide was a sentence of the sample, and the samples are formal readings. So **never use a read-aloud sentence as guide (`guide: "real"`)**.

- **The feeling comes from the user's `Emotion_examples/` (his decision, 2026-12-25), never the voice.** `female/` for women, `man/`, `uncle/`, `grandpa/` for men, `kid/` for children, one folder per feeling, clips chosen by his ear. `scripts/examples.py` picks them: each clip is first turned into the character's OWN voice, and that clip leads the line. Every character keeps his own unique voice; only expression and emotion are copied. This is the default (`guide: "play"`); nothing has to be set.
- **Men act in their own voice (2026-12-25).** `scripts/own_acting.py` lets each man's voice act every feeling itself, once, kept in `locked_voices/own_<voice>_<semitones>/`. The voice changer made them rough, flat, "like a robot". Never make a man deeper than his sample; voice 18 is not used ("$5 mic").
- **One sentence = one line in script.json.** Subtitles cut speech into pieces of 1.4 s; dubbed piece by piece it sounds like a robot. Join pieces of the same speaker that belong together (gap under 0.3 s, up to about 6 s).
- **The voice must fit the face**, not only be clean: before a full dub show a 30-second sample with the main speaking characters, and dub the rest only after the user's yes.
- **A man never copies a woman's clip**, not even converted to his voice: "you use the man voice with the expression of a woman", he sounded like a woman. Boys and girls use the kid folder; feelings it lacks come from the women's.
- Main woman = voice 19 (12d, approved as perfect), at normal talking volume, quiet only when the scene is. Main man = voice 6 preset, approved: do not change either.
- Clips he passed on (41a, 42a, 43b, 46a, 47a, 53a) are never used. New clips go in only after his yes. Test: `python scripts/examples.py` lists who copies what.
- **Feeling is not loudness.** Two scenes were rejected on 2026-12-24 because "they are just shouting, no calm". Most lines of a story are normal talk. `high` only where the actor is really loud (in that video 30 of 137 lines); a firm or cold angry line is `medium`; quiet sad and loving lines are `low`. Never raise a label to get more feeling.
- Khmer that fits at 14 letters per second or slower: shorten it rather than let a character rush.
- Main characters stand out: `"lead": true` gives them the main samples unchanged and everybody else sits 2 dB further back.
- A direction in Khmer is read out loud by the model. Never use one.
- In script.json give every line the feeling of the picture (`emotion`) and how strong it is (`strength`): look at the face and listen to the actor, do not leave whole scenes on one feeling.
- Write the Khmer the way a person in that feeling says it: short bursts for anger and fear, "..." where someone sighs, sobs or hesitates, sounds such as ហាហា, ហ៊ឺយ, អូយ, ហា only where the actor makes them. No commas inside short lines.
- Words the voice often gets wrong (tested 2026-12-24, 4 tries each): one-word shouts. Write ឈប់ទៅ! not ឈប់!, ហ៊ឺ ចង្រៃ! not ថុយ!, ម្នាក់ម្តង! not មួយៗសិន!. Spaces between words and writing ៗ out do not help. Still unsolved: ពូថៅ, ឆ្កែ, ទ្វារ, ឃុំ; other wording did not help, so give these more tries.
- After every dub: `python scripts/flat.py <Name>`. It compares how much the voices change between feelings with the real actors. A spread near zero is a robot, whatever the other numbers say.

A guide clip must end cleanly, with its words matching to the letter; otherwise the first word of every line is damaged.
New recording: `scripts/samples.py` measures it; then add it to `voices_map.json` with `fits` and a checked `real` sentence.
The older ways (`guide`: acted, or none) stay only so finished videos can be repeated.

## 2. Get the video

- A local file: use it.
- A link: `yt-dlp -f "bv*+ba/b" --write-subs --sub-langs all -o "<dir>/<Name>.%(ext)s" <url>`. If yt-dlp fails, say so and ask for the file.

Each video gets its own folder with ASCII names and underscores:
```
<Name>/
  <Name>.mp4               original
  voice_lock.json          character -> voice, pitch, pace (reuse for every episode)
  work/                    voice.wav, background_music.wav, script.json, lines/
  <Name>_Khmer.mp4
  <Name>_Khmer.srt
```
For a series, put each episode in its own subfolder and share one `voice_lock.json` so every character keeps the same voice.

## 3. First steps: one command

`.venv` `python scripts/prep.py <Name>/<Name>.mp4 <Name>/work [zh|en|auto]`
It splits voice and music, transcribes, groups speakers and makes `work/sheets/*.jpg` (one picture per line, with line number, time, speaker group and pitch). About 3-4 minutes for an 8-minute video.

## 4. Who speaks, and what

1. Read `work/transcript.json` and the sheets. Burned-in subtitles on the sheets are more reliable than the transcript: correct the text from them.
2. Speaker groups (`spk`) are only a hint: they over-split on drama audio. Decide from picture, story and pitch (about 85-160 Hz male, 180-400 Hz female or child).
3. Split a line where the speaker changes. Keep the real start and end.
4. If a speaker cannot be settled, ask the user. Do not guess.

## 6. Translate into spoken Khmer

Write the lines (format in section 7):
```
{ "lines": [ { "start": 0.28, "end": 2.32, "speaker": "Lin", "km": "...", "emotion": "sad", "strength": "high" } ] }
```
Rules:
- Natural spoken Khmer, not word-for-word. Short and speakable; Khmer runs longer than Chinese or English, so cut filler instead of speeding up.
- Keep Khmer punctuation (។ ? !) for pauses and tone.
- Match register to the relationship (court or royal words for palace stories, បង/អូន for couples and families, ឯង/អញ for rough equals).
- Spell each character name the same way in every line and episode; store them in `voice_lock.json`.
- Label every line with `emotion` and `strength` from the actor's voice and the scene, before generating.
- Keep jokes and insults as mild as the original, and mention in your report where a joke was hard to carry over.

## 7. Act, fit and mix: one command

1. `<Name>/voice_lock.json` (written by casting.py; optional `"gain": -2` dB for kids). Never change it halfway.
2. `work/script.json` and `<Name>/<set>/script.json` (same lines; `<set>` is `full`, or `sample` for the 1-minute sample):
```
{"scenes": [[0, 468.5]], "names": ["character names in Khmer"], "video": "optional: copy this file's picture",
 "lines": [{"id":1,"speaker":"Lin","zh":"original text","km":"...","emotion":"sad","strength":"high","start":0.28,"end":2.32,"pauses":[[1.1,1.4]]}]}
```
   emotion: calm (everyday talk), curious, warm (loving), sad, happy, laugh, mock (laughs at somebody), worried, annoyed, angry, shout (mad, shouting; a woman: mad and crying), scared, amazed (shocked), beg, whisper (hiding, secret), tired. strength: low, medium, high. Label from the actor's voice and face, line by line: never one label for a whole scene.
3. `.venv` `python scripts/auto_dub.py <Name> <set> <Name>/<Name>_Khmer.mp4` (run in the background, log to a file). It can be stopped and started again: finished takes are reused.

`voice_lock.json` also needs `"kind"` per character: girl, boy, woman, man, old woman, old man (who acts the mood clips).

What it does: measures how strongly each actor says each line; takes the user's emotion example for that person and feeling (scripts/examples.py) and turns it into the character's own voice; VoxCPM2 then speaks each line with the user's sample as the speaker and the mood clip as the acting, 8 lines at a time; scores clarity, energy against the actor, same voice, steady pitch and length; redoes weak lines up to twice; slows the picture locally by at most 7 % where a line needs room; cleans each voice on its own and lays it over the separate background.

4. Read the log. Lines marked LONG: shorten the Khmer. Lines marked WEAK: reword or shorten the Khmer (or fix a wrong emotion label) and run the same command again; only changed and weak lines are redone.

## 9. Check and report

`python scripts/check_final.py <out.mp4> <video> <set>`, then compare each character's lines for voice drift. Report briefly: files, table of voices, what is weak, any line whose speaker needs the user's answer. Khmer needs a native speaker's ear.

## Notes

- Speed (measured 2026-12-23, RTX 3050): 51 s clip from zero = 3.5 min with known voices, about 6 min when a character's voice or mood is new; first steps 3.5 min per 8 min of video; mixing a 60-minute film 6 min. Same model, weights and 10 quality steps as before: never trade quality for speed.
- (Deleted 2026-12-23 at the user's wish: nothing on drive C; installs go to `E:/khmer_dub_files`, noted in INSTALLED.md there.) `C:/khmer_dub_fast` was a copy of the programs and models on the fast drive (drive E: reads 10 times slower). The scripts use it by themselves (`scripts/paths.py`, `fast_dir` in config.json). After changing .venv, .venv-omni, tools or models run `scripts/make_fast.py` again. If the copy is deleted, everything still works from here, only slower.
- `moods/voices/` keeps each character voice already turned into a mood; the same sample and settings in a new video reuse it. Do not delete it.
- Keep the voice worker under 3 GB on the graphics card. The card slows itself down when hot (87 C): a raised or cooled laptop is faster.

- Two venvs: `.venv` (Demucs, Whisper, Seed-VC, scoring) and `.venv-omni` (VoxCPM2 needs newer torch/transformers; code in tools/voxcpm, weights in models/VoxCPM2 and the compressed models/VoxCPM2-4bit.pt).
- Error rates come from a Khmer recogniser that struggles with names and lines under 1 s: use them to compare takes, not as an absolute grade.
- Burned-in subtitles plus a strip of frames are the fastest way to confirm who speaks.
- If `faster-whisper` cannot find cuDNN, put `.venv/Lib/site-packages/torch/lib` on PATH first.

## Changing something later

Edit the line's `km` in `script.json` and re-run sections 7-8. Changing `voice_lock.json` or a voice changes every episode, so ask first.

## Women's voices (December 2026)
- Judge every woman's age (teen girl, young, mature, old; lead or not) from the picture and the original voice, and take her settings with `voice_ref.preset("young woman lead")` etc. from `voice_presets.json`. If the age is unclear, ask.
- (Older way, replaced by "Acting" above; only for repeating finished videos.) Women and children: `"guide": "acted"`. They are guided only by the user's real Khmer recording (`voice_ref.guide`), from which the system makes their emotional clips. No English directions (the user heard a foreigner speaking Khmer), no voice converter, no pitch stretching after speaking. Men without `guide` keep the approved way. Whether this sounds Cambodian: verdict from the user still open on 2026-12-23. No software here can hear an accent: always ask the user.
- How strong each woman's line is comes from the original actress (`auto_strength`). Write her Khmer as everyday speech, not textbook sentences.
- Speed, TikTok test of 3:38: whole dub step 809 s at first, 559 s after restarting the checker once voices are converted (includes making 7 moods; saved ones skip that).

- Burned-in subtitles: run `scripts/subs.py <video> <work>` after prep.py. It finds every subtitle with time, face and pitch, also the lines the recogniser misses (it missed about a third on tt_7708302947641216264). Example of a full script writer with voice table and kept cries and laughs: `videos/tt_7708302947641216264/make.py`.
- Khmer longer than about 17 characters per second does not fit: shorten it before the first run.
- Speed, 7:41 video with 137 lines and 15 new characters: first dub 44 min, fix round of 24 lines 6.6 min.

## Speed and computer (24 December 2026)
- `scripts/profile_pc.py` picks the settings (`"profile"` in config.json: auto, normal, light, cool). They never change the model, the 10 steps or the seeds.
- Another try happens only for wrong words, wrong voice, broken sound or wrong length. Energy is compared with the character's own normal.
- `scripts/warm_up.py` reads ahead only the small program files that were used last time (list in `work_tests/needed_*.json`, renewed by itself). Never go back to reading everything: it was 9 GB, and the scoring program used only 310 MB of its 3,900.

## Waiting as little as possible (26 December 2026, the user: "1 minute takes 40 minutes")
- **The programs load while the script is being written.** `prep.py` starts that by itself when it ends. Without prep.py (a cut scene, a redo) run `python scripts/engine.py start` as the very first step; it returns at once.
- **One run for the whole scene.** Write all lines, then start `auto_dub.py` once. Round after round of hand-made tries for single lines was most of the waiting on 2026-12-25 (4 rounds, 12 minutes of computer time, for one minute of film). Only redo lines the log marks WEAK or LONG, or that the user names, all together in one run.
- Watch the running log instead of sitting idle: check frames and lip times of the next scene meanwhile.
- The voice model, 10 steps, seeds and number of tries were not changed for speed, and must not be.
- Tried and useless, do not repeat: more lines at once on the card, several sounds decoded together (5 times slower, the card overflows), asking the recogniser for 2-3 batches at once.
- The card is at its limit and slows down at 87 C. A raised laptop with free air is the only thing left that makes the voice making itself faster.

## Lip sync and clean scenes (user, 2026-12-25)
- **Never use subtitle times for the mouth.** Take start, end and pause of every line from the separated original voice (`work_tests/sp/snap.py`), then look at frames where two people stand together. Set `"sync": true` on the line: the voice then stops when the mouth stops. Write the Khmer to about 14 letters per second of real speech.
- **No Chinese left.** The film's own sound is kept only where nobody speaks; run `work_tests/sp/check5.py` before showing.
- **Shouting = emotion `shout`** ("calling_out", open throat). "Terrified" and "furious" squeeze the throat.
- Script options for a scene that must be perfect: `"clean": true, "keep_background": true, "more": 9, "allow_slow": false`.

## Laughs, cries, screams and crowds: EVERY video (user, 2026-12-25)
Before writing the script of any video, listen for these parts (voice track loud, recogniser finds no words) and look at the frames.
- **Laugh, cry or scream without words:** never generate it. Put its time in the script: `"original": [[start, end], ...]`; the mixer brings the film's own sound back there (needs `work/orig44k.wav`). When the words start, the Khmer line starts, on the mouth. Do not let an "original" part reach into spoken words.
- Happy, sad or scared **talking**, and screamed **words**, are still dubbed.
- **Crowd in the background** (cheering, chatter, people beside a rider): `"original"`, no Khmer lines.
- **Crowd as the main scene:** Khmer, several different voices, each on its own mouth, each at its own volume (`gain` in voice_lock.json: some up, some down). The main character's volume stays as it is.
- **Thinking in the head:** same start and end as in the film.
- **Side characters must not sound like robots:** very high clarity (over about 18 dB) with a flat melody is a robot, not a good microphone. Real actors measure 14-17.

## Chinese anime (3D): its own voices (user, 2026-12-26)
- Voices in `voice_for_chinese_anime` are ONLY for Chinese anime; `Voice_folder` is only for movies and dramas. Each anime voice is only for the kind of character its file name says. Clean copies: `locked_voices/anime/clean` (made by `scripts/anime_clean.py`; the user's files stay untouched).
- `characters.json`: `"style": "chinese anime"` and a `"role"` for everybody: male_main, male_villain, male_king, male_master, male_bg, female_main, female_teen, female_villain, female_young, female_bg1, female_bg2, old_woman, kid. Main roles once per story; bg, kid and old_woman may be used for several people with `"semitones"` (men 0 to +2). `"cameo": true` allows one funny line by a voice that is already taken.
- Every voice has 14 acted feelings (`locked_voices/own_anime_<role>_0`), which lead every line by themselves. New voice or a weak feeling: `scripts/anime_voices.py <voice> <feelings>` (more tries: `DUB_FROM=8` in front), then `scripts/anime_finish.py` builds the clips for the user in `anime_voice_clips`. Never use a try with a long held sound (it sounds like a moan); women must never sound like children.
- Burned-in subtitles of a wide film: `scripts/subs_wide.py <video> <work>` gives every subtitle with its picture (words and speaker together). Trust these words, not the recogniser; take the times from the voice track.
- Script: write `<Name>/lines.txt` and `<Name>/cast.json`, then `scripts/lines_to_script.py <Name>` makes characters.json and both script.json files and names every line that is too long for the mouth.

## The voice must come from the mouth (user, 2026-12-26)
`mixer.py` does this by itself with `scripts/mouth.py`: the leftover of the old actor is taken out of the background around every line, and the new voice gets a little of the actor's own room, in the middle. Do not add other echo.
- **Loudness = the actor's own loudness, 3 dB clearer** (mixer.py does it by itself). Before 2026-12-26 every line had one fixed loudness, 9 dB above the actors: the voice stood on top of the film. `actor_end.json` and `more_lines.json` beside lines.txt are optional: until when the old actor's leftover must be cleaned, and extra tries for single lines. A line put in later is written `149>N|...` so the others keep their recordings.
- Wind Guardians, first 10 minutes (148 lines, 16 people): first pass 25 min, redo 14 min, last mix 6 min.
- **Next part of a film:** own folder `<Name>_p2`, same `series` in cast.json: everybody keeps the voice of part 1 (check with `work_tests/anime/same_voice.py`). Start exactly where the last part ended (part 1 of Wind Guardians ended at 619.6 s, part 2 at 1239.5 s).
- **Check the sound for holes before writing anything:** YouTube muted this film from 855.5 to about 1064 s and from 6197 s. Words then come from the burned-in subtitles, times from the picture; auto_dub.py and mixer.py notice a silent actor by themselves; put a soft room sound (made from the film's own quiet moments, no music) into work/background_music.wav, and tell the user.
