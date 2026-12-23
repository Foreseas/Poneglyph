---
name: scan-35mm-film-negatives-with-a-macro-digital-camera
description: "use this when digitizing 35mm color negative, black-and-white, or slide film strips rapidly at high resolution using a digital camera, 1:1 macro lens, high-CRI backlight, and copy stand/rail instead of a slow flatbed scanner. Not for wet-mount drum scanning."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "photography, film, scanning, archiving, macro"
  example-task: "Digitize a 36-frame roll of 35mm film in native camera RAW (12- or 14-bit) using a 95+ CRI LED panel, film carrier, and a macro lens matched to your sensor size (1:1 on full-frame, ~1:1.5 on APS-C)."
---
# Scan 35mm film negatives with a macro digital camera

## When to use / not
- Use when you own a mirrorless/DSLR camera and macro lens (or extension tubes) and want sharp, fast RAW digitizations of 35mm film rolls.
- Not for faded or warped negatives needing Infrared ICE hardware dust removal (dedicated film scanners with IR channels handle severe color-negative dust automatically, though IR does not work on traditional silver B&W film).

## Steps
1. **Dust film strips gently and mount flat in a masked film holder:** blow dust off both sides with a hand air blower (never compressed canned air propellant) and seat the strip flat in a 35mm film carrier that masks stray backlight around the frame edges.
2. **Use a high-CRI (>=95 CRI) diffused LED backlight spaced away from the film:** place the film holder 3–5 cm above a uniform 5000–5600 K high-CRI light pad so LED diffuser texture stays completely out of focus, and darken the room to kill reflections on the film.
3. **Align the camera sensor dead-parallel to the film plane:** use a copy stand, tripod pointing down, or lens-mounted film-digitizing tube; verify parallelism by placing a small flat mirror in the film holder and centering the lens reflection dead-center in live view.
4. **Shoot RAW at base ISO, sweet-spot aperture (f/5.6–f/8), and manual focus:** set base ISO (100/200), f/5.6–f/8 for corner-to-corner sharpness, expose to the right (ETTR) without clipping highlights on the histogram, use a 2-second timer or remote shutter, and zoom live view 10x to focus sharply on film grain.
5. **Process by film type and archive master RAWs:** for color negatives, sample the unexposed orange film base before inverting (e.g., Darktable Negadoctor / Negative Lab Pro); for black-and-white negatives, invert without orange-mask correction; for positive slides (E-6), do NOT invert—just set color balance and tone; keep untouched RAWs as archival masters.

## Pitfalls
- Using a cheap low-CRI phone screen or tablet as a backlight—RGB subpixels show up in focus and poor CRI mangles color negative hues.
- Shooting with room ceiling lights on, casting faint glossy reflections directly onto the negative surface.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
