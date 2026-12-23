---
name: audit-and-clean-up-digital-cloud-storage
description: "use this when Google Drive, iCloud, OneDrive, or Dropbox approaches its storage limit and you want to reclaim gigabytes quickly by targeting large files, duplicate media, and trash bins without accidentally deleting irreplaceable records. Not for enterprise S3 lifecycle policies."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "productivity, cloud-storage, digital-hygiene, backups, organization"
  example-task: "Your 100 GB Google/iCloud storage is 98 % full and blocking incoming emails; safely free 30+ GB in under an hour."
---
# Audit and clean up full digital cloud storage safely

## When to use / not
- Use when personal cloud storage is nearly full or cluttered with years of duplicates and oversized exports.
- Not for deleting tax, legal, or sole-copy family photo archives without verifying an independent backup first.

## Steps
1. **Safety rule first:** never delete the **only copy** of irreplaceable family photos, contracts, or tax records—verify you have an independent backup (3-2-1 rule: 3 copies, 2 media, 1 offsite) before mass deletion.
2. **Sort by file size descending** using the provider's native storage manager (e.g., Google One Storage Manager, iCloud Manage Storage, OneDrive Largest Files) to target the largest space hogs first (screen recordings, raw 4K videos, old ZIP backups, ISO installers, oversized email attachments).
3. Inspect **hidden space hogs**: WhatsApp/messenger cloud backups, old phone device backups from devices you no longer own, app-specific backup folders, and **Email Spam + Sent attachments >10 MB**.
4. Review **photo/video libraries** for low-value bulk: burst-shot duplicates, accidental pocket videos, blurry screenshots, and downloaded memes—export raw archival videos to an external encrypted drive if you want them off paid cloud.
5. Check **shared folders** you no longer need (in some providers, synced shared folders count against quota) and deduplicate identical exported folders using checksum/duplicate tools on a local mirror.
6. **Verify provider retention and quota rules before permanently purging Trash:** confirm you have a verified restorable copy of anything you might still need, check whether your provider counts deleted items against quota or auto-purges after a plan-specific window, and then permanently delete only selected items.

## Pitfalls
- Deleting photos from a synced phone gallery thinking it only frees local space—iCloud Photos and Google Photos sync deletions across ALL devices.
- Spending 2 hours deleting 50 KB PDFs instead of sorting by size and removing five 2 GB screen recordings in 2 minutes.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
