---
name: acting-test-2026-12-24
description: Measured result of six ways to put emotion into the Khmer voices, and what was ruled out
metadata:
  type: project
---
Version 3 of the 7-minute video was flat: pitch moved 0.8 semitones between feelings, the real actors 3.3. Cause: the guide clip was a formal reading ([[dub-user-preferences]]).
Energy gap angry minus calm / voice match: reading guide .03/.73; English direction .22/.66; performance converted to the character's voice .19/.71; performance used directly .45/.28 (becomes another person); Khmer direction .13/.74 but it is read out loud (84% wrong words).
**Why:** English directions once made the user hear a foreigner (women), so numbers alone cannot choose.
**How to apply:** `guide` in voice_lock.json: "play" (performed), "direct" (English direction), "free" (sample and words only); code in scripts/acting.py. Scene comparison is in videos/tt_7708302947641216264_v4 (scene_A/B/C). Let the user's ear pick before redubbing the whole video. Children: kid samples only, at most 1 semitone down, 2 up.

Update midday: both scenes rejected ("only shouting"). New approach in `guide: "play"`: way of speaking comes from real everyday Khmer conversation clips (E:\khmer_dub_files\downloads\khmer_conversation, CC BY 4.0, seanghay/km-speech-corpus) sorted by feeling with scripts/talk_library.py, converted to the character's voice; only truly loud lines use performances. News readers in that collection must stay filtered out. Main woman = sample 5 unmoved. Labels: "high" only where the actor is really loud. Scene to be judged: videos/tt_7708302947641216264_v4/scene2_calm.mp4. No Khmer dataset with emotion labels exists publicly (searched 2026-12-24).
