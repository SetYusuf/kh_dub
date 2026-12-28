---
name: speed-findings-2026-12-26
description: What made dubbing slow (user - "1 minute takes 40 minutes"), what was fixed without touching the voices, what was tried and is useless
metadata:
  type: project
---
User on 2026-12-26: 1 minute of video took about 40 minutes; wants it much faster with exactly the same voice and emotion.
Causes measured: both voice programs loading at once from cold = 381 s; final cleaning one line at a time; several hand-made rounds of tries per scene; the graphics card at 87 C slowing itself down. Making the voices is already at the card's limit.
Drive E is an SSD (Colorful CN600), not a hard disk, but reads only 90-180 MB/s and gets slower with many readers.
Final test the same day: a 27-line scene from cold 1,035 s before, 795 and 820 s after, same quality; most of the rest is the graphics card itself.
**Why:** speed must never come from fewer tries, fewer steps or another model without his yes.
**How to apply:** see "Waiting as little as possible" in SKILL.md: engine loads early, one run per scene, redo lines together. Backup of the old scripts: work_tests/sp/before_1226. The first real start after a computer restart has not been timed with the new loading; check work_tests/worker_*.log then. See [[dub-user-preferences]], [[install-only-on-drive-e]].
