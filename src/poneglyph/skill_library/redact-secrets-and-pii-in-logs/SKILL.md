---
name: redact-secrets-and-pii-in-logs
description: "Use this when logs, traces or error reports may contain passwords, tokens, cookies, card numbers or personal data. Covers redaction at the logger level, allow-listing fields instead of deny-listing, URL query and header scrubbing, exception messages with SQL parameters, and testing that redaction works."
metadata:
  version: "1.0.1"
  tags: "log-redaction, pii, secrets-in-logs, logging, gdpr, scrubbing, sentry"
  example-task: "Our request logger dumps headers and JSON bodies; an audit found Authorization headers and emails in logs. Add redaction and a test that proves it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Redact secrets and pii in logs

## Decision table

| Situation | Do |
| --- | --- |
| Structured request logs | allow-list logged fields; everything else omitted |
| Headers | drop Authorization, Cookie, Set-Cookie, X-Api-Key, Proxy-Authorization |
| URLs | strip or mask query values (tokens in reset links, OAuth code, state) |
| Error trackers (Sentry etc.) | enable server-side scrubbing plus before_send hook; turn off send_default_pii |

## Commands and code

```python
SENSITIVE = {'authorization','cookie','set-cookie','x-api-key','password','token','secret'}
def scrub(d):
    return {k: ('[REDACTED]' if k.lower() in SENSITIVE else scrub(v) if isinstance(v, dict) else v) for k, v in d.items()}
from urllib.parse import urlsplit, urlunsplit
def clean_url(u):
    p = urlsplit(u); return urlunsplit(p._replace(netloc=p.hostname or '', query='redacted' if p.query else '', fragment=''))
# test: log a request with a known fake token and assert it is absent from captured output
```

## Pitfalls

- Deny-lists miss new fields (access_token vs accessToken); normalize case and separators, or allow-list.
- ORM and driver exceptions often include bound parameter values; log the error class and a query id, not the full message.
- Debug logging of whole objects (repr of a user) leaks fields added later.
- Redaction must also cover traces (span attributes) and metrics labels.
- Deleting old logs is part of the fix: rotate keys that already leaked.
