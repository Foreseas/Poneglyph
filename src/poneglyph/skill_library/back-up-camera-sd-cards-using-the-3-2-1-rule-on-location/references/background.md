# Back up camera SD cards using the 3-2-1 rule on location: background

## Notes
Keep full, backed-up cards in a labeled waterproof case flipped upside-down (or marked 'FULL') so you never accidentally format a card containing unbacked images.

## Result format
Verified 3-copy offload log: Card ID, File Count, Byte/Checksum Match on Drive A and Drive B, Offsite/Separate-Bag Copy Status.

## Failure cases
- SD card mounts read-only or shows I/O errors—stop writing immediately, make a raw sector image (`ddrescue`) if possible, and run read-only recovery (PhotoRec/R-Studio) onto a separate drive.
- Hotel Wi-Fi is too slow for full RAW cloud sync—treat overnight JPEG previews/proxies and splitting drives across bags as interim risk reduction only (not a true offsite full copy), and keep original SD cards unformatted until full RAW/video files reach a genuine offsite location.
- USB bus power drops on a portable HDD—use a powered hub or direct laptop port and avoid daisy-chaining drives.

## Sources (checked 2026-12-23)
- CISA / US-CERT Data Backup Options (3-2-1 Backup Strategy): https://www.cisa.gov/sites/default/files/publications/data_backup_options.pdf
- Library of Congress — Personal Digital Archiving for Photographs: https://guides.loc.gov/personal-digital-archiving/photographs
- rsync Manual Checksum Verification Option: https://download.samba.org/pub/rsync/rsync.1
