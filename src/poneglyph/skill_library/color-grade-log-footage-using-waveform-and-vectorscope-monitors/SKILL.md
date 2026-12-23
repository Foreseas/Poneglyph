---
name: color-grade-log-footage-using-waveform-and-vectorscope-monitors
description: "use this when converting flat camera Log footage (S-Log3, C-Log, V-Log, Apple Log) to Rec.709 and balancing exposure, contrast, and skin tones objectively using video scopes. Not for HDR Dolby Vision mastering."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "media, video, color-grading, davinci-resolve, scopes"
  example-task: "Transform Sony S-Log3 interview footage to Rec.709 in DaVinci Resolve and align skin tones on the vectorscope."
---
# Color grade Log footage using waveform and vectorscope monitors

## When to use / not
- Camera Log footage looks flat and gray in your editor and you need accurate, consistent exposure and natural skin tones across shots.
- You shot standard Rec.709 camera footage that already has baked-in contrast and color space.

## Steps
1. Set up a color-managed pipeline or place ONE official Color Space Transform (CST) / technical LUT at the END of your chain (exact Camera Gamut + Log Gamma -> Rec.709 Gamma 2.4) so grading operates cleanly in wide Log space without double-applying an output transform.
2. Open the Luma Waveform and RGB Parade scopes (never trust an uncalibrated laptop screen alone) and set overall exposure/contrast: anchor true blacks cleanly near 0–5 IRE without crushing detail and brightest non-specular highlights near 85–95 IRE.
3. Neutralize white balance using the RGB Parade on a neutral gray/white object in the scene—align the Red, Green, and Blue traces to identical height on neutral areas.
4. Enable the Skin Tone Indicator line on the Vectorscope as a general reference, sample a lit patch of skin, and check hue/tint in context—ambient lighting, color casts, and individual skin undertones naturally vary around the line.
5. Match adjacent camera angles shot-by-shot using split-screen stills + RGB Parade; if adding a creative look LUT, place it in the exact input color space it expects (never stacking a second display transform on top of your CST) and blend gently (e.g., 20–40%).

## Pitfalls
- Slapping a creative teal-and-orange LUT directly onto raw Log footage without first matching camera gamut/gamma and balancing exposure.
- Grading in a bright sunlit room or with Night Shift / True Tone screen filters turned on, which skews every color decision.
- Crushing shadow blacks below 0 IRE or clipping highlights above 100 IRE (broadcast/Rec.709 legal limits).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
