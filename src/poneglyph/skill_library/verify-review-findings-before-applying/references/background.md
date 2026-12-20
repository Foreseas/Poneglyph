# Verify review findings before applying: background

## Notes
External reviews are cheap to produce and expensive to apply wrongly. In practice a sizeable share of review findings is unsupported once each is checked against a primary source.

## Result format
A findings table (ID | finding | evidence | decision | reason | change ref) and a summary count accepted/rejected/deferred.

## Failure cases
- Primary source not accessible: defer, do not accept.
- Reproduction impossible (environment): accept only with a strong documented source.
- Conflicting reviews: test both claims; the evidence decides.

## Sources (checked 2026-12-17)
- General operational and practitioner experience
- NIST guidance on software verification practices, SSDF SP 800-218 (csrc.nist.gov)
