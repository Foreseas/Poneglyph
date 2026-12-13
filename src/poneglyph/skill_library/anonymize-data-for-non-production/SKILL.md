---
name: anonymize-data-for-non-production
description: "use this when preparing realistic database or API fixtures for staging. Choose synthetic substitution, join-preserving pseudonyms or aggregation and test linkability, singling out and inference risk before release."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "data-anonymization, masking, pseudonymization, test-data, privacy, re-identification"
  example-task: "Keep customer-to-order joins in staging while removing contact details, secrets and rare identifying combinations."
---

# Anonymize data for non-production

## When to use

Define the test behavior and the recipient's access to auxiliary data. Prefer generated fixtures when real distributions or relationships add no value. Treat linkable pseudonyms as personal data.

## Prerequisites

Use an approved isolated transformation environment with restricted input, no live messaging or production credentials, a column allowlist and an assigned release reviewer. The example uses Python 3.10+ and SQL. Keep any token key inside the transformation environment.

## Decision table

| Situation | Action |
| --- | --- |
| Need uniqueness, formatting or edge cases only | Generate synthetic IDs and reserved `.invalid` contacts. Disable outbound delivery independently. |
| Need exact joins across tables | Use random remapping with a protected lookup or keyed pseudonyms in a consistent domain. Apply personal-data controls. |
| Need trend distributions | Generalize time and location, cap rare values or aggregate. Check combinations against the release context. |
| Free text, images, JSON, tokens or credentials | Omit by default. Replace with purpose-built examples and revoke any exposed live credentials. |

## Steps / commands

1. Draw the join graph. Specify output type, null behavior, permitted transformations and test invariant for each field. Drop unlisted columns. Filter a referentially closed subset inside the restricted environment.
2. For a pseudonymized dataset, generate a random secret per release unless cross-release linkage is explicitly needed. Include tenant and entity type to prevent accidental joins. Use the same canonical text representation on both sides of each intended join.

```python
import hashlib, hmac, json

def token(key: bytes, tenant: str, domain: str, value: str | None):
    if value is None:
        return None
    msg = json.dumps([tenant, domain, value], ensure_ascii=False,
                     separators=(",", ":")).encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()
```

3. Transform parent and child customer keys with domain `customer`. Use a separate domain for unrelated IDs. Preserve leading zeros. Replace contact fields with synthetic values and remove raw IDs from filenames, metadata, logs, hidden sheets and exports.
4. Coarsen quasi-identifiers and measure small groups on the actual candidate release. Example threshold five is a review trigger only. Count distinct people when rows repeat.

```sql
SELECT region_band, age_band, signup_month,
       count(DISTINCT person_token) AS people
FROM candidate
GROUP BY region_band, age_band, signup_month
HAVING count(DISTINCT person_token) < 5;
```

5. Keep small-group results inside the review boundary. Test rare combinations, distinctive event sequences, single-valued sensitive outcomes within groups and linkage across previous extracts using authorized fixtures. Generalize, suppress or synthesize and repeat.
6. Verify uniqueness, foreign keys, null rates and the intended test behavior. Scan for seeded markers and disallowed fields. Export a fresh sanitized dataset only after review. Enforce limited access, expiry and cleanup of intermediate copies.

## Pitfalls

- An unkeyed hash of predictable identifiers permits guessing. Stable tokens still leak equality and frequency. Removing the key cannot by itself establish anonymity.
- A minimum group size does not prevent attribute inference or linkage through auxiliary data. Consistent date offsets may preserve distinctive intervals.

## Result format

Deliver the field transformation matrix, intended join domains, aggregate risk findings, integrity tests, residual classification and expiry. Require zero unauthorized identifiers, secrets, original contacts and orphaned keys. Exclude input samples and token keys from the report.

## Failure cases

- If risk remains high, withhold the extract and produce synthetic fixtures or a more aggregated release. If linkage is necessary, keep the dataset under pseudonymous-data controls.
- On a collision or broken join, check canonicalization, tenant and domain before widening storage. Never export the mapping to fix test failures.

## Sources

- [De-identification governance and disclosure risk, SP 800-188](https://csrc.nist.gov/pubs/sp/800/188/final)
- [Identifiability and motivated intruder assessment](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-sharing/anonymisation/how-do-we-ensure-anonymisation-is-effective/)
- [EU GDPR Recital 26 and Article 4(5)](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/)
- [Python HMAC interface](https://docs.python.org/3/library/hmac.html)
- [Reserved test domains, RFC 2606](https://www.rfc-editor.org/rfc/rfc2606.html)
