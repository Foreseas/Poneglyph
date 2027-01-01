---
name: handle-text-and-unicode
description: Keep user-visible and identifying text correct from bytes to screen by decoding at the edge with an explicit encoding, choosing the length unit (bytes, code units, code points or grapheme clusters) for each limit, truncating only at grapheme boundaries, normalizing to a chosen form before comparing or storing keys, separating verbatim from canonical identifiers with an idempotent, versioned canonicalization, using case folding instead of lowercasing for caseless matching, applying PRECIS-style rules for usernames and passwords, detecting confusables, bidi controls and invisible characters, sorting with an explicit locale collation, and proving it with a catalog of hostile test strings.
metadata:
  version: "1.0.1"
  tags: "unicode, utf-8, utf8, utf-16, utf16, text-encoding, character-encoding, charset, encoding-bug, mojibake, decode-error, unicodedecodeerror, replacement-character, u-fffd, bom, byte-order-mark, utf8mb3, utf8mb4, mysql-utf8, emoji, emoji-breaks, incorrect-string-value, string-length, character-count, code-point, code-unit, surrogate-pair, lone-surrogate, grapheme, grapheme-cluster, extended-grapheme-cluster, user-perceived-character, intl-segmenter, uax-29, text-segmentation, truncate-string, truncation, max-length, varchar-limit, character-limit, tweet-length, normalization, unicode-normalization, nfc, nfd, nfkc, nfkd, nfkc-casefold, canonical-equivalence, compatibility-equivalence, combining-character, combining-mark, diacritics, accent-insensitive, precomposed, decomposed, string-comparison, string-equality, caseless-matching, case-insensitive, case-folding, casefold, tolowercase, lowercase-comparison, turkish-i, dotless-i, final-sigma, eszett, kelvin-sign, locale-sensitive-casing, username, username-canonicalization, verbatim-vs-canonical, account-takeover-unicode, spotify-unicode, nodeprep, stringprep, precis, rfc-8264, rfc-8265, usernamecasemapped, opaquestring, password-normalization, confusables, homoglyph, homograph, idn-homograph, uts-39, skeleton, mixed-script, spoofing, trojan-source, bidi, bidirectional-text, bidi-override, rtl, right-to-left, cve-2021-42574, zero-width, zero-width-space, zwj, invisible-characters, soft-hyphen, collation, sorting, alphabetical-order, locale-sort, intl-collator, localecompare, icu, uca, uts-10, nondeterministic-collation, postgres-collation, glibc-collation, index-corruption-collation, regex-unicode, unicode-property-escapes, isdigit, unicode-digits, search-normalization, slug, filename-encoding, i18n, internationalization"
  requires: "code-reading, test-execution"
  example-task: "Users can register both 'José' typed on macOS and 'José' typed on Windows as separate accounts, a lookalike 'аdmin' with a Cyrillic a passed review, emoji in display names get cut into broken characters by our 30-character limit and MySQL rejects some of them, case-insensitive login fails for German and Turkish users, and the member list sorts 'Ärger' after 'Zoo'. Define the text pipeline, fix storage, comparison, limits and sorting, migrate existing accounts safely, and add tests that would have caught each bug."
  resources: "references/text-decision-tables.md"
---

# Handle text and unicode

Use when code decodes, stores, measures, truncates, compares, searches,
sorts, canonicalizes, validates or displays text that can contain anything
beyond ASCII: usernames, emails and handles, display names and profiles,
search boxes and tags, slugs and file names, chat and comments, imported
CSV and legacy data, form limits and database column sizes, identifiers in
source code, and any lookup where two strings must count as "the same".
Also use when reviewing such code and when text shows `Ã©` or `�`, emoji
are rejected or split, two visibly identical strings do not match, one
account can be registered twice, a lookalike name or code change slipped
through review, case-insensitive matching fails for some languages, or
sorting looks wrong to users. Inputs are every boundary where bytes become
text and back, every place a length limit, comparison, key or sort order is
applied, the languages, databases and libraries in the path, and the
security weight of each string (display only, searchable, identifying,
secret). Produce a decoding rule per boundary, a length unit per limit, a
normalization and folding policy per purpose, a canonicalization function
for identifiers with its idempotence check and version, a spoofing policy,
a collation choice for every sort, a migration plan for existing data, and
tests.

## Knowledge

A string has four lengths, and each answers a different question. The
family emoji `👨‍👩‍👧‍👦` is one grapheme cluster (what a user calls one
character), seven code points (four people joined by three zero-width
joiners), eleven UTF-16 code units (JavaScript `length`, Java `length()`)
and twenty-five UTF-8 bytes. A flag such as `🇩🇪` is two code points and
one grapheme. Byte length bounds storage and wire size; code points are
what PostgreSQL and MySQL `utf8mb4` count in `varchar(n)`; graphemes are
what a user-facing "30 characters" means, computed with `Intl.Segmenter`,
ICU break iterators or a UAX #29 library. Cutting at any other unit
corrupts text: cutting UTF-8 bytes mid-sequence yields `U+FFFD` on decode,
cutting UTF-16 mid-pair leaves a lone surrogate that makes JavaScript's
`encodeURIComponent` throw `URIError` and breaks strict JSON and UTF-8
encoders, and cutting between code points splits a family into separate
people or strips the accent from a decomposed letter.

Decoding belongs at the edge with a declared encoding. Guessing encodings,
decoding twice, or decoding Latin-1 bytes as UTF-8 (and the reverse)
produces mojibake that later stages cannot repair reliably. Decide per
boundary whether invalid bytes are rejected or replaced; replacement is
lossy and should never happen silently for identifiers. A byte order mark
is metadata: WHATWG `TextDecoder` strips a leading UTF-8 BOM by default
and keeps it with `ignoreBOM: true`, so the same file can compare unequal
depending on the decoder. MySQL's legacy `utf8` is `utf8mb3`, which stores
only the Basic Multilingual Plane and cannot hold emoji or many CJK
extension characters; the MySQL manual deprecates it and recommends
`utf8mb4` for all new applications, and connection, table, column and
index definitions must all agree.

The same visible text can have different code points. `é` is either the
precomposed `U+00E9` or `e` plus combining acute `U+0301`; they render
identically, compare unequal, and differ in length (4 versus 5 code
points in `café`). Input methods, operating systems and copy-paste
sources produce either form. Unicode normalization defines canonical
equivalence: NFC composes, NFD decomposes, and both give equivalent text a
unique binary form. Compatibility forms NFKC and NFKD additionally fold
look-alike variants: the ligature `ﬁ` becomes `fi`, superscript `²`
becomes `2`, fullwidth `ＡＢＣ１` becomes `ABC1`, the Ohm sign becomes
Greek Omega. UAX #15 warns that NFKC and NFKD must not be blindly applied
to arbitrary text because they erase distinctions that matter; treat them
like case mapping, appropriate for identifiers and search keys, not for
the stored original. No normalization form is closed under concatenation:
two NFC strings can join into a non-NFC string (an `a` followed by a
separately stored combining circumflex), so normalize after building a
string, not only its parts. All forms are closed under substring.

Lowercasing is not caseless matching. `'straße'.lower()` stays `straße`
while `'STRASSE'.lower()` is `strasse`; Unicode case folding (Python
`casefold()`, ICU `foldCase`) maps `ß` to `ss` and is designed to remove
case distinctions. Case operations can change length: `'İ'.lower()` is
`i` plus combining dot `U+0307` (two code points), and `'ß'.upper()` is
`SS`. Casing is locale-sensitive in Turkish and Azerbaijani, where `I`
lowercases to dotless `ı` and `i` uppercases to dotted `İ`; JavaScript
`toLowerCase()` ignores locale while `toLocaleLowerCase('tr')` honours
it, so server and client can disagree. Greek capital sigma lowercases to
`ς` at the end of a word and `σ` elsewhere, and the Kelvin sign `U+212A`
lowercases to ASCII `k`. Case folding and normalization interact: the
Unicode Standard defines canonical caseless match as
`NFD(casefold(NFD(x)))` because folding `U+0345` (combining
ypogegrammeni) to `ι` changes how marks order. Folding and then applying
NFC without normalizing first makes the canonically equivalent strings
`α + U+0345 + U+0313` and `α + U+0313 + U+0345` compare unequal;
normalizing first makes them equal. ICU's `NFKC_Casefold` packages
compatibility normalization, folding and default-ignorable removal in one
mapping for identifier keys.

Identifiers need two values. The verbatim value is what the user typed
and what is displayed; the canonical value is derived by a fixed function
and is the only thing used for uniqueness, lookup, authorization and
links. That function must be idempotent, because services re-apply it
when values pass between them. Spotify's 2013 account takeover came from
breaking that property: their canonical username function used XMPP
`nodeprep`, which is defined only for Unicode 3.2 input and did not
reject newer code points. `ᴮᴵᴳᴮᴵᴿᴰ` canonicalized to `BIGBIRD` on
registration, which did not collide with the existing `bigbird`, but a
password reset applied the function again, got `bigbird`, and set the
victim's password. Their fix registered only names that are fixpoints,
`f(x) == x`, and rejected inputs where `f(f(x)) != f(x)`. PRECIS (RFC 8264)
states that applying a profile is not necessarily idempotent and says to
reapply the rules until the output is stable, rejecting input that has not
stabilized after three more passes. Canonical values also depend on the
Unicode version of the library that computed them, so a library upgrade is
a data migration for every stored key.

RFC 8265 gives tested profiles. `UsernameCaseMapped` maps fullwidth and
halfwidth forms to their standard forms, lowercases with Unicode
`toLowerCase()`, applies NFC and enforces the bidi rule;
`UsernameCasePreserved` skips the case mapping. Even so, `ß` and `ss`
stay different usernames, and so do `σ` and the final `ς`; a server that
wants them treated as one must add a registration policy that refuses the
second. The `OpaqueString` profile for passwords maps non-ASCII spaces to
`U+0020` and applies NFC, but deliberately does no case mapping and no
width mapping, because those produce false accepts and reduce security,
and no bidi rule, because it would cut entropy. Normalize passwords the
same way at enrollment and every login, before hashing, or users whose
keyboard switches composition forms are locked out.

Normalization does not stop spoofing. Cyrillic `а` (`U+0430`) and Latin
`a` are canonically unrelated yet identical on screen; the Trojan Source
research used homoglyph function names such as Latin `H` versus Cyrillic
`Н`, and showed that bidirectional override and isolate controls
(`U+202A`–`U+202E`, `U+2066`–`U+2069`) can make source code display in an
order different from how the compiler reads it (CVE-2021-42574). UTS #39
defines confusable detection: `X` and `Y` are confusable exactly when
`skeleton(X) == skeleton(Y)`; it also defines mixed-script detection and
restriction levels for identifiers. A skeleton is a comparison key only,
never a value to store as the name or display. Invisible characters such
as zero-width space `U+200B` and soft hyphen `U+00AD` make lookalike
duplicates, but zero-width joiner `U+200D` is part of many emoji, so
blanket stripping of "invisible" characters breaks legitimate text.

Code-point order is not alphabetical order. In JavaScript `'a' < 'B'` is
`false`, and `['ä','z','a'].sort()` yields `a, z, ä`. Correct order is
locale-dependent: German collation puts `ä` next to `a`, Swedish puts it
after `z`. Use the Unicode Collation Algorithm through ICU, `Intl.Collator`
or the database with an explicit locale. In PostgreSQL a deterministic
collation still breaks ties bytewise; a nondeterministic ICU collation
(`deterministic = false`, for example `und-u-ks-level2` for
case-insensitive) makes differently encoded strings equal but cannot be
used with some pattern-matching operations, and the docs suggest
`normalize()` as an alternative for normalization differences. Collation
rules come from ICU or the C library and change between versions; the
PostgreSQL wiki documents that glibc 2.28 changed locale data enough to
leave existing indexes in the wrong order, so an OS or ICU upgrade needs
an index rebuild plan.

Character classes are Unicode-aware in some places and not in others.
JavaScript `/^\w+$/` rejects `café` and `/^.$/` does not match one emoji
without the `u` flag; `\p{L}` requires it. Python's `str.isdigit()` is
true for superscript `²`, which `int()` then rejects, and for Arabic-Indic
`٣`, which `int()` accepts as 3; a "digits only" check feeding an ASCII
system must say `[0-9]`.

## Method

1. Map every boundary where bytes become text or text becomes bytes:
   HTTP bodies and headers, files and CSV imports, database connections,
   queues, logs, file names and external APIs. Record the declared
   encoding, the error policy (reject or replace) and BOM handling for
   each, and make the database charset and connection charset `utf8mb4`
   or UTF-8 end to end.
2. Classify each string by purpose: display-only, searchable, identifying
   (usernames, handles, emails, slugs, tags, file keys), secret
   (passwords, passphrases) or code. The purpose decides normalization,
   folding and spoofing checks; one rule for all text is always wrong for
   some of it.
3. For each length limit, name the unit: grapheme clusters for
   user-facing limits, code points for SQL column sizes, bytes for
   storage, protocol and index-key limits. Validate in the same unit the
   database enforces and truncate only at grapheme boundaries, appending
   any ellipsis after the cut.
4. Choose a normalization form for stored text, normally NFC, and apply it
   at ingestion and after concatenation or templating. Keep the verbatim
   original where users expect their exact input back.
5. For identifiers, define one canonical function, for example width
   mapping, NFC, case folding (or RFC 8265 `UsernameCaseMapped`), then
   NFC again, or ICU `NFKC_Casefold` when compatibility folding is wanted.
   Normalize before folding. Reapply until stable, reject unstable inputs,
   register only fixpoints, store both verbatim and canonical values, put
   the unique index on the canonical value, and record the Unicode and
   library version that produced it.
6. Restrict the identifier repertoire before checking confusables:
   disallow controls, bidi controls and default-ignorables, limit mixing
   of scripts (UTS #39 restriction levels), compute a skeleton and refuse
   a new identifier whose skeleton matches an existing one, and decide
   the policy for pairs such as `ß`/`ss` that the canonical form keeps
   apart.
7. For passwords, apply RFC 8265 `OpaqueString` before hashing at both
   enrollment and verification, with no case or width mapping. If existing
   hashes were made without normalization, verify against the raw input
   first and rehash after a successful login rather than locking users
   out.
8. For search, build a separate search key, typically NFKC plus case
   folding and optional accent removal by decomposing and dropping
   combining marks, and keep it out of uniqueness and authorization
   decisions.
9. For display, isolate user text whose direction is unknown (`dir="auto"`
   or first-strong isolate `U+2068` ... `U+2069`), escape or flag bidi
   controls in code review tools and logs, and never show a skeleton or
   folded key to users.
10. For sorting, pass an explicit locale to the collator or the SQL
    `COLLATE`, decide case and accent sensitivity per list, and put
    collation versions in the upgrade checklist with a reindex step.
11. Migrate existing data in phases: compute canonical values in a new
    column, report collisions instead of merging them automatically,
    resolve collisions with account owners, then add the unique
    constraint and switch lookups.
12. Test with the catalog in the reference file: composed versus
    decomposed, family emoji and flags at the limit, `ß`, `İ`, Turkish
    locale, final sigma, Kelvin sign, fullwidth letters, Cyrillic
    lookalikes, bidi controls, zero-width characters, unpaired surrogates
    and invalid UTF-8, plus a property test that the canonical function is
    idempotent and that canonically equivalent inputs map to the same key.

Read [the decision tables](references/text-decision-tables.md) for the normalization form
and comparison per purpose, casing and platform traps, and the list of test strings.

## Boundaries and failure modes

- `lower()` or `toLowerCase()` used for caseless comparison misses `ß`
  versus `ss` and differs by locale; use case folding for matching and
  locale casing only for display.
- A canonical function that is not idempotent, or is computed by
  different Unicode versions on different services, lets two accounts
  share a key at one step and differ at another; this is an account
  takeover class, not a cosmetic bug.
- NFKC applied to stored content destroys meaning (`x²` becomes `x2`);
  keep it to keys.
- Normalizing parts but not the joined string leaves non-normalized keys
  that miss the unique index.
- Treating normalization as anti-spoofing: Latin and Cyrillic lookalikes
  survive every normalization form and need confusable detection.
- Stripping all zero-width characters breaks emoji sequences; strip
  specific characters by purpose.
- JavaScript `length`, `substring` or `slice` used for user-facing limits
  over-counts emoji and splits surrogate pairs.
- MySQL `utf8` (`utf8mb3`) columns or connections reject emoji with an
  incorrect-string-value error, or store an altered value with only a
  warning when strict mode is off.
- Case-insensitive collations or nondeterministic collations used as the
  only uniqueness check hide that the application compares differently,
  and change behaviour when the database or ICU is upgraded.
- Upgrading glibc or ICU without reindexing collated text indexes leaves
  queries returning wrong or missing rows.
- Normalizing or case-mapping passwords inconsistently between
  enrollment and login locks users out; case-folding them silently
  weakens them.
- Out of scope: full machine translation and locale formatting of
  numbers and dates; money formatting belongs with monetary handling and
  time zone display with time handling.
