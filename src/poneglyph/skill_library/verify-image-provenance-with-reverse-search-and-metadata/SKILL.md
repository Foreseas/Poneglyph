---
name: verify-image-provenance-with-reverse-search-and-metadata
description: "use this when checking whether an online photo or video still is authentic, recycled from an older event, or edited by combining reverse image search, visual clues, and C2PA/EXIF metadata checks. Not for courtroom forensic authentication."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited C2PA 2.1 & First Draft verification guides on 2026-12-23"
  resources: "references/background.md"
  tags: "research, verification, reverse-image-search, osint, media-literacy"
  example-task: "Check whether a dramatic storm photo circulating online is from today's event or recycled from an earlier year."
---
# Verify image provenance with reverse search and metadata

## When to use / not
- Before citing, republishing, or trusting a striking photo or video frame from social media or messaging apps.
- Not for legal chain-of-custody authentication or certified forensic pixel analysis.

## Steps
1. Check privacy, confidentiality, and legal rights BEFORE uploading any image to external reverse-search engines (never upload private/embargoed photos publicly); then run cleared images or clean video keyframes through at least two engines (Google Lens, TinEye sorted by 'Oldest', Yandex Images).
2. Separate the earliest web-index date from the true capture date (an older web index proves it predates a later claimed event, whereas a recent index date does NOT prove the photo was taken recently).
3. Inspect embedded metadata if you have the original file (using ExifTool or C2PA Content Credentials verify tool at `contentcredentials.org/verify`)—note that social platforms usually strip EXIF, so missing EXIF alone proves nothing.
4. Cross-check visual details against the claimed location and date: street signs, license plates, language on storefronts, weather/shadows, foliage season, and architecture.
5. Look for generative-AI or manipulation artifacts (warped text on signs, inconsistent shadows/reflections, unnatural hands, or mismatched edges), while remembering high-end edits can be subtle.
6. Record your conclusion conservatively (e.g., Recycled/Out-of-Context ONLY when backed by a verified earlier copy; Original Confirmed ONLY with independent corroboration; otherwise Unverified or Suspected Altered) and log cryptographic signature checks separately from factual-context checks.

## Pitfalls
- Checking only one reverse search engine—TinEye excels at exact oldest copies, while Google Lens and Yandex find cropped or flipped variants.
- Assuming stripped EXIF metadata means an image is fake (nearly all social networks strip EXIF on upload).
- Relying on automated 'AI image detector' percentages as definitive proof—false positives and negatives are common.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
