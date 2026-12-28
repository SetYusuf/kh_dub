---
name: dub-progress-2026-12-23
description: Where the Khmer dub work stopped on the night of 2026-12-23 and the exact next steps
metadata:
  type: project
---
User paused for the night; continue 2026-12-24. Nothing is dubbed with the new voices yet.

**Done:** retries only for fixable faults (auto_dub.py; 1-minute clip 300 s -> 151 s, light profile 164 s); profile_pc.py; subs.py memory fix; C:\khmer_dub_fast deleted (user asked), all runs from E, which is a slow drive (voice worker took 337 s to load once; `paths.warm` added, its gain not measured). Praat pitch/length tool smooths human jitter 2.40 -> about 1.6 % (likely part of the robot sound): mixer.stretch now uses rubberband. casting.py + 18 samples in voices_map.json (12 new ones with checked "real" sentence); voices kept per story in characters/<series>.json for part 2. `"way": "own"` in voice_ref.py/auto_dub.py: sample only played faster/slower, never rebuilt. Old scripts: work_tests/sp/before_1223b.
**Not tested:** way "own" inside auto_dub, a full dub, setup_new_pc.ps1, self_test.py, make_package.py, minimal package list (work_tests/ab/minvenv).
**Next:** 1) rerun work_tests/sp/way2.py (A sample only, B real sentence as guide, C acted clip as guide; the first run's B was invalid) and choose; 2) dub videos/tt_7708302947641216264_v3 (script, cast ready), time it against 2,661 s, check_final, show the user; 3) then a NEW video from the user to prove consistency; 4) package for the old laptop; 5) update SKILL.md.
**Careful:** work_tests/ab contains junctions to .venv, models, tools: never delete it recursively through them. See [[dub-user-preferences]] and [[install-only-on-drive-e]].

**2026-12-24 update:** chosen way = B: the sample's one real sentence (clean end + 0.35 s silence) as guide, `"way": "own"` with guide "real"; word error 0.41 -> 0.17 after the clean end. Energy is now judged against each character's own normal, not the actor's absolute level. 1-minute check passed. Full redub writes videos/tt_7708302947641216264_v3/tt_7708302947641216264_Khmer_v3.mp4. Drive E start-up costs about 3-5 minutes per dub (scripts/warm_up.py helps).

2026-12-24 12:06: user gave a NEW video for the real test: tt_7696948500159859989 (TikTok), wants the FULL output with the new feeling system, no waiting for the scene verdicts. It has priority over the up-and-down test scene of the 7-minute video.
