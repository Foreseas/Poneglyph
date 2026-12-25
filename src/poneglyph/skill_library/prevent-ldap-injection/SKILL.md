---
name: prevent-ldap-injection
description: "Use this when building LDAP search filters or DNs from user input (login by username, directory lookups, group checks). Covers RFC 4515 filter escaping vs RFC 4514 DN escaping, wildcard abuse, anonymous and empty-password binds that succeed, and parameterized filter helpers per language."
metadata:
  version: "1.0.2"
  tags: "ldap-injection, ldap, active-directory, rfc4515, rfc4514, bind, authentication"
  example-task: "Login does a search with (uid=' + username + ') and then binds; a tester logs in with username *)(uid=* and an empty password. Fix it."
  status: "verified"
  verified-by: "compared the table, code and pitfalls against RFC 4513, 4514 and 4515, the OWASP LDAP Injection Prevention Cheat Sheet, OWASP WSTG v4.2, the JNDI docs and the source of ldap3, go-ldap and Spring LDAP; ran the JNDI filter arguments on JDK 8 and the two ldap3 functions, and searched .NET 11 for a built-in helper"
  sources-checked: "2026-12-25"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without (version 1.0.1)"
  not-checked: "no directory server was used, so how Active Directory or OpenLDAP answer an empty password was only read"
---

# Prevent ldap injection

## Decision table

| Situation | Do |
| --- | --- |
| Value goes into a search filter | escape * ( ) \ NUL as \2a \28 \29 \5c \00 (RFC 4515) with a library helper |
| Value goes into a DN (bind DN, base DN) | DN escaping (RFC 4514: , + " \ < > ; leading # or space, trailing space, NUL), never filter escaping |
| Attribute name, object class or base DN chosen by the user | map it to a fixed list of allowed values; escaping leaves letters and `=` alone, so `uid=x` in the attribute position changes the filter |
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
# Go: ldap.EscapeFilter(username), ldap.EscapeDN(value)
```

```java
// JNDI escapes filter arguments itself: *)(uid=* becomes \2a\29\28uid=\2a
ctx.search(base, "(&(uid={0})(objectClass=person))", new Object[]{ username }, controls);
```

## Pitfalls

- RFC 4513 unauthenticated bind: a DN with an empty password returns success on many servers; treat empty or whitespace passwords as failed login.
- Never filter on the password, as in `(&(uid=...)(userPassword=...))`: a password of `*` only asks whether one is stored, and injected parentheses can make the filter always true, which logs in the first entry found. Bind instead.
- `escape_rdn` of ldap3 2.9.1 raises `IndexError` for an empty string and leaves a raw NUL byte in the result; refuse both before calling it.
- Filter escaping does not make a DN safe and vice versa; use the helper for the context.
- Escaping must be done on the raw value once; double escaping breaks legitimate names with parentheses.
- Search results with more than one entry for a login filter mean the filter is wrong; fail closed instead of taking the first hit.

## Sources

- RFC 4515, search filters: https://www.rfc-editor.org/rfc/rfc4515
- RFC 4514, distinguished names: https://www.rfc-editor.org/rfc/rfc4514
- RFC 4513, section 5.1.2, unauthenticated bind: https://www.rfc-editor.org/rfc/rfc4513
- OWASP LDAP Injection Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/LDAP_Injection_Prevention_Cheat_Sheet.html
- OWASP WSTG v4.2, testing for LDAP injection: https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/07-Input_Validation_Testing/06-Testing_for_LDAP_Injection/
- JNDI, DirContext.search with filter arguments: https://docs.oracle.com/en/java/javase/21/docs/api/java.naming/javax/naming/directory/DirContext.html
- ldap3 2.9.1: https://github.com/cannatag/ldap3/tree/v2.9.1/ldap3/utils
- go-ldap: https://github.com/go-ldap/ldap/blob/master/v3/ldap.go
- Spring LDAP, LdapEncoder: https://docs.spring.io/spring-ldap/docs/current/api/org/springframework/ldap/support/LdapEncoder.html
