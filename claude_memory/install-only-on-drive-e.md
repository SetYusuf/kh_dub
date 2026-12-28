---
name: install-only-on-drive-e
description: Never install or download to drive C; everything goes in E:\khmer_dub_files and is logged in INSTALLED.md there
metadata:
  type: feedback
---
Everything this project downloads or installs goes in `E:\khmer_dub_files` (drive E) and gets a line in `E:\khmer_dub_files\INSTALLED.md`. Nothing on drive C.
**Why:** the project's 24 GB fast copy filled the user's drive C (said angrily 2026-12-23).
**How to apply:** set cache/target paths to that folder before any pip, Hugging Face or model download; do not run scripts/make_fast.py to C: again. See [[dub-user-preferences]].

Drive D too: on 2026-12-25 I asked to put a copy of the programs on D for faster loading and the user said "No, only drive E". Do not ask again.
