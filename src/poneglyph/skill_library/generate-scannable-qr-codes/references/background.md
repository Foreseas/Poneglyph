# Background: QR codes

## Notes
- ISO/IEC 18004:2015 (QR Code bar code symbology): error correction levels L, M, Q, H with approximate recovery capacities 7, 15, 25 and 30 %; quiet zone of 4 modules; 40 versions (21x21 up to 177x177 modules).
- Denso Wave (QR code inventor) guidance: quiet zone, light-dark contrast, minimum module size depends on the scanner; error correction H for codes with partial damage or overlays.
- European Payments Council, EPC069-12 v3.1 "Quick Response Code: Guidelines to Enable Data Capture for the Initiation of a SEPA Credit Transfer" (fetched 2026-12-17): suitable for paper-based invoices with the payment data also printed as text; not for point-of-interaction use, where EPC 024-22 applies. The guideline defines service tag BCD, versions 001 and 002 (BIC optional within the EEA in 002), character sets (1 = UTF-8), identification SCT, field order and lengths (name 70, structured reference 35, unstructured remittance 140, beneficiary to originator information 70), maximum payload 331 bytes, error correction level M.
- Wi-Fi payload convention originates from the ZXing project (barcode contents wiki).
- Size rule of thumb (distance about 10 times the code width) is industry guidance, not part of the standard; dense codes need more.

## Result format
The payload (exact text), settings (error correction, quiet zone, size), the generation snippet for the chosen library, and the test steps.

## Failure cases
- Code scans on screen but not in print: check quiet zone cropping, ink spread, too small modules, glossy glare.
- Payment app rejects EPC code: check line order, empty lines for unused optional fields, amount format, both reference fields filled, trailing spaces.
- Payload too long for the chosen size: shorten the URL or increase the printed size.

## Sources (checked 2026-12-17)
- ISO/IEC 18004:2015.
- European Payments Council, EPC069-12 v3.1 (page fetched 2026-12-17).
- ZXing project documentation on barcode contents.
