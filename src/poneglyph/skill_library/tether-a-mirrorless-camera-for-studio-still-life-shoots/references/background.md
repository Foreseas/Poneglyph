# Tether a mirrorless camera for studio still-life shoots: background

## Notes
Active USB-C tether cables use built-in signal repeaters for 5–10 m runs; keep cables off walkways with gaffer tape or cable ramps.

## Result format
Verified tethered capture saving sequentially named RAW files into a structured session folder with strain-relieved cabling.

## Failure cases
- Software does not detect the camera—close background utilities (macOS Image Capture, Dropbox auto-import, manufacturer helpers) that lock the PTP/MTP USB interface.
- Transfers crawl or drop frames—switch to a direct motherboard USB-C port instead of an unpowered hub.
- Camera battery drains rapidly in live view—use a manufacturer-approved AC coupler / dummy battery or verified USB-PD power source.

## Sources (checked 2026-12-23)
- Darktable Tethering Documentation: https://docs.darktable.org/usermanual/stable/en/tethering/overview/
- Adobe Lightroom Classic — Import Photos from a Tethered Camera: https://helpx.adobe.com/lightroom-classic/desktop/import-photos/import-photos-tethered-camera.html
- USB-IF USB Type-C Cable and Connector Specification Overview: https://www.usb.org/usb-type-cr-cable-and-connector-specification
