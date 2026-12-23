# Create a master slide template in PowerPoint and LibreOffice: background

## Notes
Real placeholders help preserve logical reading order for screen-reader accessibility—always inspect the reading order in an exported tagged PDF.

## Result format
Verified `.potx` / `.otp` template with 16:9 ratio, defined theme colors/fonts, 4–6 placeholder-based layouts, and tested slide-reset behavior.

## Failure cases
- Pasting slides from an old deck brings legacy fonts—use 'Use Destination Theme' when pasting and click Home -> Reset on each imported slide.
- Cross-platform font shift between Windows PowerPoint and macOS/Linux LibreOffice—use metric-compatible or open fonts (e.g., Liberation Sans / Noto Sans / Inter) installed on all machines.
- Slide numbers disappear on Title Slide—uncheck 'Don't show on title slide' in Header & Footer settings if you want the number visible, or keep it checked intentionally rather than deleting the placeholder.

## Sources (checked 2026-12-23)
- Microsoft Support — Create and Save a PowerPoint Template: https://support.microsoft.com/en-us/powerpoint/create-and-save-a-powerpoint-template
- Microsoft Support — What Is a Slide Master in PowerPoint?: https://support.microsoft.com/en-us/powerpoint/training/what-is-a-slide-master-in-powerpoint
- LibreOffice Impress Master Slides Documentation: https://help.libreoffice.org/latest/en-US/text/simpress/guide/masterpage.html
