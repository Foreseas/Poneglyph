# Sync external audio tracks with camera video using clap slates: background

## Notes
A 2-second visible hand clap and matching 48 kHz sample rate save hours of frustrating manual lip-sync nudging in post-production.

## Result format
Frame-accurate, drift-free synced video clips linked to clean external audio ready for editing.

## Failure cases
- Audio slowly drifts out of sync after 45 minutes despite 48 kHz settings: independent quartz clocks drift slightly; either cut during a silent breath every 15 minutes to re-nudge 1 frame, or compute the exact rate-stretch factor from your **measured head-to-tail clap duration ratio**.
- You forgot to clap at the start: zoom into a sharp plosive consonant ('P', 'B', or 'T') in the waveform and align it visually to the exact frame the speaker's lips burst open.

## Sources (checked 2026-12-23)
- Blackmagic Design DaVinci Resolve Manual: Syncing Audio & Video Clips (https://www.blackmagicdesign.com/products/davinciresolve)
- Sound Devices: Why 48 kHz Sample Rate Matters for Video Sync (https://www.sounddevices.com/)
