---
name: laptop-drives-2026-12-26
description: "Why the user's laptop freezes while Claude works - drive E stalls 140 ms and reads 59 MB/s, drive C has file system damage"
metadata:
  node_type: memory
  type: project
  originSessionId: 37cac720-8b44-4f68-b279-20f232b4696f
  modified: 2026-12-26T08:00:20.810Z
---

User on 2026-12-26: the laptop lags whenever Claude is open, though RAM is ~50% used, GPU low, not hot; says it was the same "back then" (so do not promise that moving the pagefile fixes it; he did not say yes to it).
Measured with nothing of mine running: E (Colorful CN600) big reads 59 MB/s, 1% of small reads take 140 ms. C/D (Micron 2400) 1,110 MB/s, 0.4 ms. The pagefile is on E.
Windows log: volume C "Full Repair Needed", 40 warnings since 2026-12-19, damaged folder is Steam's appcache/httpcache/32. 6 sudden shutdowns in 30 days.
**Why:** slow program loading and the freezing both come from drive E, not from the dubbing code.
**How to apply:** keep heavy file reading low while the user works; repair (chkdsk) or moving programs off E only with a clear yes. See [[install-only-on-drive-e]], [[speed-findings-2026-12-26]].
