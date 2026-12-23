---
name: store-large-files-with-git-lfs
description: "Use this when a Git repository needs large binary assets (models, media, datasets, game assets) or already suffers from big history. Covers Git LFS tracking patterns, .gitattributes, migrating existing history, LFS quotas and bandwidth, CI checkout, locking for binary files, and alternatives (DVC, artifact storage)."
metadata:
  version: "1.0.1"
  tags: "git-lfs, large-files, gitattributes, binary-assets, git, dvc, repository-size"
  example-task: "Our repo is 6 GB because of PSD and video files committed over years; clones take 20 minutes. Move them to LFS and keep the repo usable."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Store large files with git lfs

## Decision table

| Situation | Do |
| --- | --- |
| New binary types | git lfs track "*.psd" and commit .gitattributes before adding files |
| Already committed binaries | git lfs migrate import --include=... --everything (rewrites history, coordinate team) |
| Binary files edited by several people | git lfs lock / unlock (lockable attribute) |
| Datasets/models with pipelines | DVC or object storage instead of LFS |

## Commands and code

```bash
git lfs install
git lfs track '*.psd' '*.mp4'
git add .gitattributes && git commit -m 'Track media with LFS'
git lfs migrate info --everything --top=10
git lfs migrate import --include='*.psd,*.mp4' --everything
GIT_LFS_SKIP_SMUDGE=1 git clone <url>   # clone without downloading LFS objects
```

## Pitfalls

- Tracking a pattern does not convert files already in history; migrate or they stay in Git objects.
- History rewrite means everyone must re-clone; old clones pushing back reintroduce the blobs.
- LFS storage and bandwidth are metered on hosted platforms; CI fetching all LFS files on every run burns quota.
- Attributes apply when files are staged (git add): files staged before the LFS pattern existed stay normal blobs; convert them with git lfs migrate.
