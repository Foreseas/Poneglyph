# Background: phone numbers

## Notes
- ITU-T Recommendation E.164: international public telecommunication numbers have at most 15 digits (country code plus national significant number), excluding the international prefix.
- Google libphonenumber (README and FAQ): parsing with a default region, formats E164, INTERNATIONAL, NATIONAL, RFC3966; isPossibleNumber vs isValidNumber; metadata updated regularly; number type detection limitations (FIXED_LINE_OR_MOBILE for regions like the US).
- RFC 3966: tel URI scheme, global numbers with + and the ;ext= parameter.
- Italian numbers keep the leading zero of geographic numbers after the country code (+39 06 ... for Rome), a common parsing trap.
- WHATWG HTML: input type=tel has no format validation; autocomplete tokens tel, tel-national, tel-country-code.
- SMS pumping fraud: provider guidance (e.g. Twilio, Vonage) recommends geo permissions, rate limits and conversion monitoring; OWASP Authentication and MFA cheat sheets discourage SMS as a sole strong factor.

## Result format
Schema fields, parsing rules with the library call, display rules, verification limits, and a migration plan with a failure list.

## Failure cases
- Unknown country for old records: try the account address country, else mark for manual review.
- Numbers with letters (vanity numbers): convert keypad letters before parsing or reject with a hint.
- Fax-only or shared numbers in B2B: store a type field; do not send SMS.

## Sources (checked 2026-12-17)
- ITU-T E.164 (11/2010).
- google/libphonenumber README and FAQ.
- IETF RFC 3966.
- OWASP Multifactor Authentication Cheat Sheet.
