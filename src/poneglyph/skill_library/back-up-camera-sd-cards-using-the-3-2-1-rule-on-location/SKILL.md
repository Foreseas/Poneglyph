---
name: back-up-camera-sd-cards-using-the-3-2-1-rule-on-location
description: "use this when offloading and checksum-verifying camera memory cards on multi-day shoots or trips so no irreplaceable photos or footage are lost. Not for enterprise NAS RAID administration."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "photography, backup, storage, workflow, sd-cards"
  example-task: "Offload 180 GB of wedding RAWs from dual SD cards to two separate SSDs plus encrypted cloud sync."
---
# Back up camera SD cards using the 3-2-1 rule on location

## When to use / not
- You shoot important events, travel, or client work and must protect memory-card media before formatting anything.
- You only take casual phone photos already auto-synced continuously to a verified cloud library.

## Steps
1. Shoot to dual camera card slots in Backup/Mirror mode whenever your camera body supports it so a single card failure mid-shoot loses zero frames.
2. Before offloading, slide the SD card's physical write-protect tab to LOCK (if using full-size SD) and copy into dated folders (`YYYY-MM-DD_Event_Card01`)—never cut/move.
3. Copy to TWO physically separate drives (e.g., primary NVMe SSD + secondary portable SSD/HDD) using a checksum-verified offload tool (or `rsync -av` followed by an explicit post-copy checksum read-back such as `sha256sum` on BOTH destination drives, since `rsync --checksum` governs file selection rather than verifying written blocks).
4. Work toward the 3-2-1 rule: 3 total copies on at least 2 media/devices with 1 true offsite full copy (carrying a second drive in another bag reduces theft risk on location, but does not count as a true geographically separate offsite copy until full originals are synced offsite or stored at another location).
5. NEVER format any camera memory card until both destination drives pass post-copy checksum read-back, RAW/video playback spot-checks succeed, and your full offsite third copy is complete.

## Pitfalls
- Using Move/Cut instead of Copy+Verify, where a bumped USB cable mid-transfer can corrupt or erase files.
- Storing your laptop and both backup SSDs inside the exact same camera backpack—one theft or spill destroys all copies at once.
- Formatting SD cards on a computer instead of in-camera after backups are verified.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
