---
name: dub-user-preferences
description: What the user wants from the Khmer dub system - speed target, per-line emotion, sample rule, reply style
metadata:
  type: feedback
---
Stated by the user 2026-12-22:
- Speed: about 1 hour of video in about 3 hours; no long error hunts. Speeding up must not lower quality.
- Emotion matters most: every character's voice changes with the expression on screen; about 80% of a real voice actor. Voices 1-6 are approved as fitting.
- Videos of 20 minutes or less: dub in full, no approval. Long movies (2-3 h): 1-minute sample first, wait for approval.
- Lines that do not fit: shorten the Khmer, then slow that bit of picture unnoticeably; never rush the voice.
- Fixes go into the whole shared system, not one video.
- Answer questions directly and plainly before doing more work.

**Why:** the first test took 40 minutes for 51 s and the main characters sounded flat.
**How to apply:** use scripts/prep.py and scripts/auto_dub.py; compare each line's energy with the actor before calling it done.

Feedback on version 3 (2026-12-22):
- Father was too deep: wants a smooth, clean, lighter, not loud main male voice. Girl and father sounded like foreigners speaking Khmer and changed voice between lines.
- Version 2 squirrel and background man (Tiezhu) are approved: keep those takes unchanged.
- Wants ordinary Cambodian speech, one steady voice per character, acting that fits the situation, and token-efficient work.
**How to apply:** never guide Khmer voices with the foreign actor's audio; keep approved takes locked with "take".

Feedback on the first TikTok dub, tt_7693601553550298388 (2026-12-23): "almost 80% done".
- Both men are approved ("perfect, keep it"): voice 6 at +3.5 semitones, formant 1.04, gain -1 (young male lead) and voice 2 at +1, formant 1.0 (friend). Use these as the default men's settings and do not change them.
- Young woman was too deep and robotic. Young women: bright, clear, a bit sharp but warm. Only older women get a deep warm voice. Judge each woman's age and set the voice by age.
- 20 minutes for a 3.5-minute video is still too long.
**How to apply:** pick the voice by gender and age for every character; keep men's settings; spend improvement work on women's voices, acting and speed.

Feedback on version 2 of that video (2026-12-23): the young woman got worse, "a deep-voiced woman forcing herself to speak sharp", with robot in it. Version 1 of her was about 80% fit, only too deep.
**How to apply:** never raise a woman's voice by pitch or formant shifting; pick a naturally bright sample instead. Good measurements do not prove it sounds natural: for voice changes, send a short comparison and let the user's ear decide before redoing a video.

Café comparison (2026-12-23): voice 1 for the young woman was rejected ("excited all the time, no calm"); voice 5 kept, but still "a robot reading a line". Fixes must cover the whole video and every new video, never only one scene. Version 3 (women act directly in their own voice, see SKILL.md) was sent; verdict not yet known.

Handoff (2026-12-23): `NEW_CHAT_PROMPT.md` in the project root holds the full state, rules, speed findings and plan for a second, about 20% weaker computer. User's time goals for a 1-hour movie: about 3 h on the main computer, 3.5 h on the weaker one, laptop kept cool. Verdict on the family drama dub (tt_7708302947641216264, v2) not yet given.

Feedback (2026-12-23, evening): very unhappy that the 7-minute video (tt_7708302947641216264) sounds like a robot in all voices, although the 2-minute video had been fixed. Voice quality is inconsistent between videos.
**Why:** the system exists to dub any new video; fixes were tuned on the video complained about.
**How to apply:** verdict on the 7:41 dub is "robot": treat its voice method ("guide": "acted") as NOT approved. Prove voice fixes on a different, new video before calling them done. Order asked for: first optimise for the weaker old laptop (another Claude will install it there) at the same quality, report success or not and why, then fix the robot voice.

Voice samples (2026-12-23): 12 new recordings added to `Voice_folder/` (kid, female middle age, female old, male deep/sharp/old/small), 18 in total. The old "only 6 voices" rule now means all samples in that folder.
**How to apply:** cast every character with the sample whose name fits (kid sample for kids, fitted to boy or girl; old for old; cat sample for a cat if there is one), then adjust it slightly so two characters never sound identical. Goal: about 90% natural local Cambodian, no robot, no foreigner. Part 2 of a story must use exactly the same character voices as part 1. Work order: redo the 7-minute video first, then the user sends new videos to check it holds.

Verdict on version 3 of the 7-minute video (2026-12-24): the voices themselves (new samples, way "own") are GREAT and no longer foreign. But the delivery is a robot reading a script: no emotion change between excited, sad, calm, angry; some words mispronounced; some kids sound like an old man forcing a child's voice.
**Why:** the guide clip was a sentence of a formal reading, so its reading style was copied into every line.
**How to apply:** keep the samples as WHO speaks, never use a read-aloud sentence as HOW. Every line needs acting that fits the scene (excited, sad, calm, laughing, shocked, breathing), in the system for every new video. Never move a kid sample far down.

Asked again 2026-12-24: tone must match the scene (mad sounds mad), in the system for every new video. Main characters (boy, girl, man) use their own dedicated sample. For the MAIN WOMAN, test other samples / other short reference clips to find one that sounds natural: not forced, not a foreigner forcing Khmer.
**How to apply:** compare several female samples on the main woman's own emotional lines and let the user choose by ear.

Verdict 2026-12-24 (midday) on scene A (direct) and scene C (play): BOTH rejected, "worse than before": everybody only shouts, rushed, forced, no calm. The mother sounds like a 50-year-old and like a background character. The dating video tt_7693601553550298388 is the good example: its main characters stand out.
**Why:** I measured feeling as "stronger", labelled too many lines high, and squeezed the Khmer into short slots.
**How to apply:** feeling means every emotion (calm, sad, crying, warm, worried, angry), mostly normal talking, shouting only where the actor shouts. Unhurried speed. Main characters get the main samples and must stand out; background characters stay plainer. User asked to search for and download real recordings per feeling as acting reference, and it must sound local Cambodian.

Verdict 2026-12-24 (13:09) on tt_7696948500159859989 (first full dub with guide "play"): the MAN is accepted (voice 6 approved preset, older acting path): do not touch. The main WOMAN is rejected: robot, foreigner forcing Khmer, "a man trying to talk in a woman's voice".
What the user means by "calm": her normal voice is a light, bright, womanly everyday voice (like chatting in a shop), not loud, with calm underneath. NOT a low, slow, flat tone. From that normal, her voice must change with the mood of the scene (excited livelier, sad softer), always the same woman.
**Why:** measured 206 Hz / energy .54, while the liked dating girl was 254 Hz / .64; turning the real-talk clips into sample 5 also removed most of their feeling (.87 -> .64).
**How to apply:** main woman normal about 250 Hz without shifting the finished voice; never pick low takes for "calm"; short comparison first (work_tests/sp/her3.py -> work_tests/her3/her_1..3.mp4), user's ear chooses, then redo only her lines.

Verdict 2026-12-24 (about 13:30) on her_1..3: ALL rejected, "excited all the time, not speaking normal"; asked for ANOTHER sample than main_female (5) and female middle age 2 (10) for this woman. Causes: energy pushed to the dating girl's .64 on every line, and "!" on nearly every line.
**How to apply:** normal lines energy about .50 near the sample's own pitch; no "!" except for real cries; next test her4.py uses bg_female (1, calmest part at 40 s) and female middle age 1 (9, +2).

Verdict 2026-12-24 (about 13:50) on her_4..6: ALL rejected. 4 (bg_female, man's method) robot, no emotion; 5 (bg_female led by its own reading) worse, robot and slow; 6 (female middle age 1, +2) an old grandma: never use sample 9 for a young woman. The woman who recorded the samples has moved abroad, no new recordings possible. User allows adjusting the samples freely as long as it sounds like Cambodians talking.
Measured fault: the voice converter moves every feeling to the sample's own pitch (all 243-248 Hz), so feelings vanish unless each gets its own shift. Next try: work_tests/sp/her5.py (several lines spoken together after real Khmer talk, then converted with a shift per feeling).

Verdict 2026-12-24 (about 14:05) on her_7/her_8: rejected. NEW WAY OF WORKING asked by the user: stop dubbing; make sound-only voice clips from ALL samples (old man, old woman, grandma, grandpa, young man, kid ...), natural Khmer; the user listens and picks, and only the picked voices go into the dubbing system. Job: work_tests/sp/voices_all.py -> work_tests/voices_all/.

Verdict 2026-12-24 (about 14:40) on the first voice list (voices_all, 40 clips): A (led by the user's own reading) = robot reading, never use as the way of speaking. B (real everyday Khmer talk generated in a real talker's manner, then converted to the sample) = SOME clips really have feeling, "the passion of an actor": this is the direction. Wanted: as local as possible, a stop after the first word, a breath, then talk on; human stops, voice going up and down. Asked for 20-30 new clips, sound only, click to play in the chat.
Measured: real Khmer talk 11.6 letters/s with stops of about .25 s; our voices 15-19 letters/s with hardly any stop.
