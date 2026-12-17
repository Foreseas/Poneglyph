---
name: store-and-format-telephone-numbers
description: "use this when an application, CRM, shop or spreadsheet import collects, validates, stores, displays, dials or texts teletelephone numbers (mobile and landline) from several countries: E.164 storage, why numbers must never be integers, parsing national input with a default region, trunk prefixes like (0), validation libraries and their metadata updates, extensions, mobile versus landline guesses, tel links, and SMS verification abuse. Not for message delivery itself and not for general request validation (validate-request-payloads-strictly)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "backend, telephone-numbers, e164, libphonenumber, telefonnummer, international-format, sms-verification, data-quality, crm"
  example-task: "Our CRM stores telephone numbers as BIGINT and free text like '0171 1234567' or '+49 (0)30 123456'; SMS reminders fail for foreign customers. Define parsing and storage."
---

# Store and format teletelephone numbers

## When to use / not

Use for any system that keeps or uses telephone numbers. Not for message delivery or general payload validation (validate-request-payloads-strictly).

## Storage

- Store the canonical **E.164** string: "+" country code + national significant number, digits only, **max 15 digits**, e.g. +4930123456. Keep extensions in a separate field.
- Never store as integer, float or number cell: the leading + and zeros are lost, large values overflow or turn into scientific notation in spreadsheets.
- Optionally keep the raw input and the region used for parsing, for audits and re-parsing.

## Parsing input

- Use a maintained library based on Google's libphonenumber (Java/C++/JS; ports such as libphonenumber-js, Python phonenumbers, .NET libphonenumber-csharp). Keep it updated: numbering plans change several times a year.
- National input needs a **default region** (user's country, shipping country or a country selector); "0171 1234567" with region DE -> +491711234567.
- The **trunk prefix** (0 in Germany, UK, etc.) is dropped in E.164; "+49 (0)30 ..." means +4930...; never keep both. Some countries have no trunk prefix (e.g. Italy keeps its leading 0 after +39).
- Accept spaces, dashes, dots, parentheses on input; use `<input type="tel" autocomplete="tel">`; do not enforce a fixed length or pattern per country yourself.
- isPossibleNumber (length plausibility) is cheap; isValidNumber checks ranges against metadata. Short codes and emergency numbers are not E.164.

## Display and use

- Format for display: national format for users in the same country, international format otherwise; always dial and link with E.164: `<a href="tel:+4930123456">` (RFC 3966; extensions as ;ext=).
- Mobile vs landline from number type is a hint only: number portability and shared ranges (e.g. North America) make it unreliable. For SMS-only features, verify by sending.

## Verification and abuse

- Prove ownership with a one-time code: short expiry, attempt limits, resend limits per number, per IP and per account.
- **SMS pumping / toll fraud**: attackers trigger codes to premium or expensive international ranges. Limit allowed destination countries, cap spend, add bot protection, monitor conversion rate of sent vs verified codes.
- Telephone numbers are personal data: minimise, mask in logs (e.g. +49 171 ****567), and do not use SMS as the only factor for high-value accounts (SIM swap).

## Migration of messy data

Parse each value with the region of the record (customer country), keep failures in a review list, never guess the country silently.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
