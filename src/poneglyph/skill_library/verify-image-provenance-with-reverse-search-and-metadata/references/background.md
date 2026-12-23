# Verify image provenance with reverse search and metadata: background

## Notes
C2PA cryptographic Content Credentials record capture/editing provenance when preserved, but signature validation and factual verification (what/when/where) must always be logged separately—absence of credentials never implies forgery.

## Result format
A short provenance log: earliest found URL/date, visual geolocation checks, C2PA/EXIF findings (if original file available), and final verdict.

## Failure cases
- Image is heavily cropped or mirrored—crop tightly onto a distinctive landmark or un-mirror horizontally before re-searching.
- Video claim has no still photo—extract 2–3 distinct keyframes (avoiding title cards) and reverse-search each frame.
- Zero matches found anywhere—mark as Unverified rather than assuming it is authentic or new.

## Sources
- C2PA Content Credentials Specification v2.1: https://spec.c2pa.org/specifications/specifications/2.1/index.html
- First Draft — Visual Verification Guide: https://firstdraftnews.org/long-form-article/verifying-online-information/
