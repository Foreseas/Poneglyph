# Text and unicode decision tables

Reference for `handle-text-and-unicode`. Values below were checked with
Python 3.13 (Unicode 15.1 data) and Node 20 unless a source is named.

## 1. Length units

| Example | Graphemes | Code points | UTF-16 units | UTF-8 bytes |
| --- | --- | --- | --- | --- |
| `café` (precomposed `é`) | 4 | 4 | 4 | 5 |
| `café` (`e` + `U+0301`) | 4 | 5 | 5 | 6 |
| `🇩🇪` | 1 | 2 | 4 | 8 |
| `👨‍👩‍👧‍👦` | 1 | 7 | 11 | 25 |

| Limit | Unit | How |
| --- | --- | --- |
| User-facing "N characters" | grapheme clusters | `Intl.Segmenter(..., {granularity: "grapheme"})`, ICU `BreakIterator`, Python `regex` `\X` or a UAX #29 library |
| PostgreSQL `varchar(n)`, MySQL `utf8mb4` `VARCHAR(n)` | code points | count code points, not JS `length` |
| Storage, protocol fields, index key size | bytes | encode, then measure; cut at a grapheme boundary that fits |
| Java `String.length()`, JS `length` | UTF-16 code units | only for APIs that themselves count code units |

## 2. Normalization form by purpose

| Purpose | Form | Note |
| --- | --- | --- |
| Stored text, documents, messages | NFC | keep verbatim original if users expect it back |
| Exact equality of user text | NFC on both sides | after concatenation, not only per part |
| Identifier key (usernames, handles, tags) | NFC + case fold + NFC, or `NFKC_Casefold` | normalize before folding; check idempotence |
| Search key | NFKC + case fold, optional mark removal (NFD, drop `Mn`) | never used for uniqueness or auth |
| Passwords | RFC 8265 `OpaqueString`: non-ASCII spaces to `U+0020`, NFC | no case mapping, no width mapping, no bidi rule |
| Source code identifiers | NFC (or NFKC per language rules) plus confusable and bidi checks | languages differ; check the compiler's own rule |
| Display | no transformation beyond NFC | isolate direction-unknown text |

## 3. Comparison by purpose

| Comparison | Mechanism | Trap it avoids |
| --- | --- | --- |
| Exact | NFC then binary compare | composed versus decomposed |
| Caseless | case fold (canonical caseless match `NFD(casefold(NFD(x)))`) | `ß`/`ss`, `U+0345` ordering |
| Caseless plus compatibility | `NFKC_Casefold` or `NFKD(casefold(NFKD(casefold(NFD(x)))))` | fullwidth, ligatures, Kelvin sign |
| Spoof check | UTS #39 `skeleton(X) == skeleton(Y)` plus mixed-script restriction | Cyrillic `а` versus Latin `a` |
| Sort | UCA via ICU or `Intl.Collator` with explicit locale | `a, z, ä` code-point order |
| Database equality, case-insensitive | application canonical key with unique index; nondeterministic ICU collation only as a deliberate choice | upgrade drift, unsupported `LIKE` |

## 4. Casing traps

| Input | Operation | Result |
| --- | --- | --- |
| `ß` | `upper()` | `SS` (length changes) |
| `ß` | `lower()` / `casefold()` | `ß` / `ss` |
| `İ` (`U+0130`) | `lower()` | `i` + `U+0307` (2 code points) |
| `I` | `toLocaleLowerCase('tr')` | `ı` (dotless) |
| `i` | `toLocaleUpperCase('tr')` | `İ` |
| `ΟΔΟΣ` | Python `lower()` | `οδος` ending in final sigma `ς` (`U+03C2`) |
| `ς` | `casefold()` | `σ` |
| `K` Kelvin sign `U+212A` | `lower()` | ASCII `k` |
| Ohm sign `U+2126` | NFC | Greek capital Omega `U+03A9` |

## 5. Characters to handle by policy

| Characters | Code points | Default for identifiers | Default for free text |
| --- | --- | --- | --- |
| Bidi embedding, override | `U+202A`–`U+202E` | reject | strip or escape in code, logs and review UIs |
| Bidi isolates | `U+2066`–`U+2069` | reject | allow in prose, escape in code |
| Zero-width space | `U+200B` | reject | allow, show in diffs |
| Zero-width joiner / non-joiner | `U+200D` / `U+200C` | reject unless the script needs them | allow (emoji, Indic and Persian text) |
| Soft hyphen | `U+00AD` | reject | allow |
| Byte order mark mid-string | `U+FEFF` | reject | strip at decode only |
| C0/C1 controls except tab and newline | `U+0000`–`U+001F`, `U+007F`–`U+009F` | reject | reject or escape |
| Unpaired surrogates | `U+D800`–`U+DFFF` alone | reject | reject at the boundary |

## 6. Language and platform traps

| Platform | Trap |
| --- | --- |
| JavaScript | `length`, `slice`, `substring` count UTF-16 units; `encodeURIComponent` throws `URIError` on lone surrogates; `/./` and `\w` are not Unicode-aware without `u` and `\p{...}`; `toLowerCase()` ignores locale; `sort()` without a comparator sorts by code unit |
| WHATWG `TextDecoder` | strips a leading UTF-8 BOM unless `ignoreBOM: true`; default `fatal: false` replaces invalid bytes with `U+FFFD` |
| Python | `lower()` is not caseless; `isdigit()` is true for `²` (rejected by `int()`) and for `٣` (accepted by `int()` as 3); `unicodedata` version follows the interpreter |
| MySQL | `utf8` is `utf8mb3`, BMP only, deprecated; use `utf8mb4` for server, connection, tables and columns |
| PostgreSQL | `normalize(text, NFC/NFD/NFKC/NFKD)` and `IS NORMALIZED` need a UTF8 server encoding; nondeterministic collations restrict some pattern matching; collation provider upgrades require reindexing |
| glibc / ICU | locale data changes between versions (glibc 2.28 notably), reordering collated indexes |
| XMPP stringprep / nodeprep | defined for Unicode 3.2 only; unassigned newer code points broke idempotence (Spotify 2013) |

## 7. Test catalog

| Case | Input | Expected |
| --- | --- | --- |
| Composition | `"Jos\u00e9"` and `"Jose\u0301"` | same canonical key, one account |
| Concatenation | `"a"` + `"\u0302"` | normalized after join equals `"â"` |
| Grapheme limit | 29 ASCII chars + `👨‍👩‍👧‍👦` at a 30 limit | accepted whole or cut before the family, never mid-sequence |
| Flag cut | `"🇩🇪🇫🇷"` truncated to 1 grapheme | `"🇩🇪"` |
| Lone surrogate | `"\uD83D"` | rejected at the boundary |
| Invalid UTF-8 | bytes `C3 28` | rejected or replaced per policy, never silently for identifiers |
| BOM | `EF BB BF 41` | same value as `41` after decoding |
| Emoji storage | `"😀"` in MySQL | stored and read back intact |
| Eszett | `"STRASSE"` vs `"straße"` | caseless match true; username policy decides registration |
| Turkish | `"İstanbul"` under `tr` and root locale | documented, consistent result on client and server |
| Final sigma | `"ΟΔΟΣ"` lower | ends in `ς`; folded key ends in `σ` |
| Kelvin and Ohm | `"\u212A"`, `"\u2126"` | identifier keys `k`, `ω` |
| Fullwidth | `"ＡＤＭＩＮ"` | identifier key `admin`, so it collides with `admin` |
| Homoglyph | `"\u0430dmin"` (Cyrillic а) | refused as confusable with `admin` |
| Bidi | `"user\u202Egnp.exe"` | rejected as identifier, escaped in display |
| Zero width | `"ad\u200Bmin"` | refused as identifier; emoji with ZWJ still accepted as display text |
| Idempotence | property: random strings `s` | `f(f(s)) == f(s)`, and `f(nfd(s)) == f(nfc(s))` |
| `U+0345` order | `"α\u0345\u0313"` vs `"α\u0313\u0345"` | equal under canonical caseless match |
| Sorting | `["Zoo","Ärger","apfel"]` with `de` | `apfel, Ärger, Zoo` |
| Digits | `"²"`, `"٣"` in an ASCII-digit field | rejected |

## Sources

- Unicode Standard Annex #15, Unicode Normalization Forms (revision 58,
  Unicode 18.0): canonical and compatibility equivalence, "Normalization
  Forms KC and KD must not be blindly applied to arbitrary text", no form
  closed under concatenation, all closed under substringing.
- Unicode Standard Annex #29, Unicode Text Segmentation (revision 49):
  grapheme clusters as user-perceived characters.
- Unicode Technical Standard #39, Unicode Security Mechanisms (revision
  34): skeleton-based confusable detection, mixed-script detection,
  restriction levels.
- Unicode Standard, section 3.13 Default Case Algorithms: case folding
  and canonical caseless match; ICU `Normalizer2` `nfkc_cf`
  (`NFKC_Casefold`).
- RFC 8264 PRECIS framework: order of rules, non-idempotence, reapply
  until stable and reject after three more passes. RFC 8265 PRECIS
  usernames and passwords: `UsernameCaseMapped`,
  `UsernameCasePreserved`, `OpaqueString`, `ß`/`ss` and final sigma
  examples.
- Spotify Engineering, "Creative usernames and Spotify account
  hijacking" (2013): verbatim versus canonical usernames, `nodeprep`
  non-idempotence outside Unicode 3.2, fixpoint registration fix.
- Boucher and Anderson, Trojan Source (trojansource.codes):
  bidirectional control reordering in source code, CVE-2021-42574, and
  homoglyph identifiers.
- MySQL 8.0 Reference Manual, "The utf8mb3 Character Set": BMP only,
  deprecated, use `utf8mb4`.
- PostgreSQL documentation, Collation Support (nondeterministic
  collations, ICU custom collations) and String Functions (`normalize`).
- PostgreSQL wiki, "Locale data changes": glibc 2.28 locale update and
  index corruption risk.
- Python documentation `str.casefold()`; MDN `Intl.Segmenter`,
  `Intl.Collator`, `String.prototype.normalize`, `TextDecoder`.
- Library docs for cross-checks: Julia `Unicode.normalize`/`graphemes`,
  utf8proc case folding, zg caseless matching.
