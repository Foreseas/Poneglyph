---
name: prevent-email-header-injection
description: "Use this when user input ends up in email headers (To, Subject, Reply-To, From name) or SMTP commands, e.g. contact forms and invite emails. Covers CRLF injection adding Bcc recipients, using library address objects, display-name encoding, and SMTP smuggling (end-of-data sequences) in older servers."
metadata:
  version: "1.0.0"
  tags: "email-header-injection, crlf, smtp, contact-form, mail, smtp-smuggling"
  example-task: "Our contact form puts the visitor's name and email into From and Subject; spammers use it to send Bcc mail to thousands. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Prevent email header injection

## Decision table

| Situation | Do |
| --- | --- |
| User text in Subject or display name | reject or strip \r and \n; let the mail library encode (RFC 2047) |
| User address used as sender | never put it in From (breaks DMARC); use your address in From and theirs in Reply-To after validation |
| Building raw SMTP or MIME by string concat | switch to email.message / MimeKit / nodemailer objects |
| Bulk recipients from input | one message per recipient, server-chosen list size limit |

## Commands and code

```python
from email.message import EmailMessage
from email.headerregistry import Address
if any(c in name + addr for c in '\r\n'): raise ValueError
m = EmailMessage()
m['From'] = Address('Acme Contact', addr_spec='contact@acme.example')
m['Reply-To'] = Address(display_name=name, addr_spec=addr)
m['Subject'] = f'Contact: {subject[:120]}'
```

## Pitfalls

- Python's email policy raises on newlines in header values with policy=default, but compat32 does not; set policy explicitly.
- Validating with a loose regex still allows quoted local parts containing newlines; parse with a real address parser.
- Rate-limit and captcha contact forms; injection fixes do not stop plain spam relay.
- Keep your MTA patched; SMTP smuggling (2023) abused differing end-of-data handling between servers.
