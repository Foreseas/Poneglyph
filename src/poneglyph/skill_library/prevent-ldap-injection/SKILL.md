---
name: prevent-ldap-injection
description: "Use this when building LDAP search filters or DNs from user input (login by username, directory lookups, group checks). Covers RFC 4515 filter escaping vs RFC 4514 DN escaping, wildcard abuse, anonymous and empty-password binds that succeed, and parameterized filter helpers per language."
metadata:
  version: "1.0.1"
  tags: "ldap-injection, ldap, active-directory, rfc4515, rfc4514, bind, authentication"
  example-task: "Login does a search with (uid=' + username + ') and then binds; a tester logs in with username *)(uid=* and an empty password. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Prevent ldap injection

## Decision table

| Situation | Do |
| --- | --- |
| Value goes into a search filter | escape * ( ) \ NUL as \2a \28 \29 \5c \00 (RFC 4515) with a library helper |
| Value goes into a DN (bind DN, base DN) | DN escaping (RFC 4514: , + " \ < > ; leading # or space, trailing space, NUL), never filter escaping |
| Password check | search for the user first, then bind as that DN with the given password; reject empty passwords before binding |
| Wildcards are a feature (user search) | escape input, then append your own * server side and require a minimum length |

## Commands and code

```python
from ldap3.utils.conv import escape_filter_chars
from ldap3.utils.dn import escape_rdn
flt = f"(&(objectClass=person)(uid={escape_filter_chars(username)}))"
if not password:
    raise AuthError()  # empty password = unauthenticated bind, often 'succeeds'
# bind only over verified TLS (LDAPS or StartTLS) and fail closed
# Java: spring LdapEncoder.filterEncode / nameEncode; .NET: no built-in, escape manually
# Go: ldap.EscapeFilter(username)
```

## Pitfalls

- RFC 4513 unauthenticated bind: a DN with an empty password returns success on many servers; treat empty or whitespace passwords as failed login.
- Filter escaping does not make a DN safe and vice versa; use the helper for the context.
- Escaping must be done on the raw value once; double escaping breaks legitimate names with parentheses.
- Search results with more than one entry for a login filter mean the filter is wrong; fail closed instead of taking the first hit.
