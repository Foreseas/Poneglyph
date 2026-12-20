---
name: record-clean-screen-demos
description: "use this when recording a software tutorial, product walkthrough, bug reproduction or course screencast on a computer: preparing a clean desktop and browser profile, setting 1080p resolution and display scaling, silencing notifications, scripting clicks, recording clear audio, pacing cursor movements and exporting cleanly. Not for talking-head camera filming."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "video, screen-recording, tutorial, product-demo, screencast, content-creation"
  example-task: "Record a crisp 2-minute product demo of a web app for user onboarding."
---
# Record clean screen demos

## Preparation
1. **Clean environment**: use a dedicated browser profile (no personal bookmarks, extensions or autofill history), hide desktop icons, close unrelated apps, enable Do Not Disturb.
2. **Resolution & zoom**: record at 1920×1080 (16:9) at 30 fps (60 fps only for fast animation); zoom the browser/UI to 125–150 % so text stays readable on smaller screens and mobile.
3. **Fake/demo data**: never show real customer emails, passwords, API keys or personal addresses.
4. **Audio**: use an external mic in a quiet room (see record-clear-voice-audio); consider recording voiceover separately after the screen capture for tighter pacing.

## Recording
1. **Write a beat list** (exact clicks and 1-sentence narration per step); keep demos under 2–3 minutes per topic.
2. **Move the cursor deliberately**: slow, direct movements; pause 1 second before clicking and 1 second after a screen changes so viewers can follow.
3. **Highlight clicks or zoom in** during editing on small menus instead of waving the cursor in circles.
4. **Record in clean segments** (clap or pause 2 seconds before retrying a mistake so editing cuts are easy).
5. **Add captions** (see write-video-subtitles) and export as H.264 MP4 (see convert-video-files-with-ffmpeg).

## Pitfalls
- Recording a 4K ultrawide monitor unscaled — text becomes microscopic.
- Pop-up chat notifications revealing private messages mid-recording.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
