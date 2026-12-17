---
name: generate-scannable-qr-codes
description: "use this when generating QR codes in code or graphics tools for print, packaging, posters, invoices, tickets, Wi-Fi access or screens and they must scan reliably: error correction levels, quiet zone, print size versus scanning distance, contrast and inverted colours, logos in the middle, vector output, static versus redirect codes, payload formats for URLs, Wi-Fi and contact cards, and the EPC payment QR code for SEPA transfers on invoices. Not for responsive image delivery (serve-responsive-images-efficiently)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "integrations, qr-code, error-correction, epc-qr, girocode, sepa-transfer, print-output, barcode, qr-code-erstellen"
  example-task: "Generate the QR code for the bank transfer on our PDF invoices (IBAN, amount, invoice number) and a QR code with our logo for a 2-metre-away poster; both must scan on cheap phones."
---

# Generate scannable QR codes

## When to use / not

Use when producing QR codes (ISO/IEC 18004). Not for general image optimisation.

## Settings

| Setting | Rule |
| --- | --- |
| Error correction | L ~7 %, M ~15 %, Q ~25 %, H ~30 % recoverable. M is the usual default; H only when covering part of the code (logo) or for rough surfaces. Higher levels need more modules for the same data. |
| Quiet zone | **4 modules** of empty light margin on every side; frames, text or crop marks inside it break scanning. |
| Data length | Shorter payload = fewer, bigger modules. Use a short URL on your own domain; avoid long tracking strings. |
| Size | Rule of thumb: code width at least about 1/10 of the scanning distance (20 cm -> 2 cm; 2 m -> 20 cm), larger for dense codes or poor light. |
| Contrast | Dark modules on a light background with strong contrast. Inverted (light on dark) codes fail on some scanners; avoid low-contrast brand colours and gradients. |
| Logo | Only in the centre, error correction H, covering well under the recoverable share; never over the three finder patterns, timing lines or the quiet zone. Test. |
| Output | Vector (SVG, PDF, EPS) for print; raster only scaled by whole pixels per module with nearest-neighbour, no JPEG. |

## Static vs redirect

A static code encodes the final content and works forever. "Dynamic" codes point to a redirect service: they stop working when the subscription ends. If you need editability, redirect from a domain you control.

## Payload formats

- URL: full https URL; show the readable URL next to the code (users can check where it leads; QR phishing is common).
- Wi-Fi: `WIFI:T:WPA;S:<ssid>;P:<password>;H:false;;` with special characters `\ ; , : "` escaped by a backslash.
- Contact: vCard (BEGIN:VCARD ... END:VCARD) or MECARD; keep it short.

## EPC payment code (SEPA credit transfer on invoices)

Lines separated by line feed, in this order: `BCD` / `002` (version; 001 requires the BIC) / `1` (UTF-8) / `SCT` / BIC (optional in version 002) / beneficiary name (max 70) / IBAN / amount as `EUR123.45` (dot decimal, no thousands separator, 0.01-999999999.99, may be empty) / purpose code (optional, 4 letters) / structured creditor reference (max 35, e.g. RF reference) **or** unstructured remittance text (max 140), never both / optional note to the payer. Maximum 331 bytes, error correction **M**. Print the payment data as text next to it, as the guidelines intend for paper invoices. For point-of-sale or screen-only payment, the EPC recommends a different standard.

## Test

Decode generated codes automatically (e.g. a zxing-based decoder) and compare with the intended payload; test the printed proof at final size and material (gloss, curved surfaces) with several phones and camera apps.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
