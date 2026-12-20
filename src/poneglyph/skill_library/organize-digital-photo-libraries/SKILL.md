---
name: organize-digital-photo-libraries
description: "use this when thousands of personal or work photos are scattered across phones, cameras, drives and cloud accounts and need a clean, searchable archive: consolidating without losing originals, adopting a simple year/event folder scheme, culling duplicates and blurry shots, using ratings and albums, preserving dates/EXIF and linking to backups. Not for editing photo exposure."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "photography, photo-organization, archiving, culling, folders, digital-assets"
  example-task: "Consolidate 15,000 photos from two phones and three old USB drives into one clean archive."
---
# Organize digital photo libraries

## Steps
1. **Back up everything raw first** before deleting or moving anything (see back-up-personal-photos).
2. **Adopt a simple, tool-independent folder structure**: `YYYY/YYYY-MM-DD_Short-Event-Name/` (e.g. `2026/2026-07-14_Lisbon-Trip/`). Avoid deep nested topic trees that break when a photo fits two topics.
3. **Consolidate & deduplicate safely**: stage copies in per-source subfolders (e.g. `_Staging/phone/`, `_Staging/camera/`) so identical filenames like `IMG_0001.JPG` never overwrite each other; remove byte-identical duplicates first (`fdupes`/checksum), and review visual/near-duplicate matches separately by hand before deleting anything.
4. **Preserve timestamps**: check EXIF `DateTimeOriginal` before renaming; messaging-app images often lose EXIF dates — keep them in a dated folder or fix dates with `exiftool`.
5. **Cull in two fast passes**:
   - Pass 1: delete obvious misses (pocket shots, blurred duplicates, screenshots you don't need).
   - Pass 2: star-rate keepers (★ = keep, ★★★ = best highlights/album).
6. **Use albums/tags sparingly** for cross-year themes (people, projects, "Best of 2026") rather than duplicating files on disk.
7. **Maintain monthly** (15 minutes): offload phone/camera, cull recent burst shots, verify backup sync.

## Pitfalls
- Relying solely on a proprietary app catalogue without understanding where the actual files live.
- Deleting originals after exporting compressed JPEGs.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
