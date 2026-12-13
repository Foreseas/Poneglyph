# XXE prevention tables

## Parser controls (prefer reject DOCTYPE)

| Stack | Reject DTD / DOCTYPE | If DTD must stay | Also set |
| --- | --- | --- | --- |
| Java DOM (`DocumentBuilderFactory`) | `disallow-doctype-decl=true` (+ FSP) | external-general/parameter-entities=false; load-external-dtd=false; rejecting `EntityResolver` | `setXIncludeAware(false)`; prefer `newDefaultInstance()` |
| Java SAX | same disallow-doctype on factory before `getXMLReader` | same SAX features false | parse through the configured reader |
| Java StAX (`XMLInputFactory`) | `SUPPORT_DTD=false` | `IS_SUPPORTING_EXTERNAL_ENTITIES=false` + rejecting `XMLResolver` | both properties; DTD-off alone may still accept DOCTYPE depending on provider |
| Java transform / schema | n/a (separate channel) | `ACCESS_EXTERNAL_DTD` / `_STYLESHEET` / `_SCHEMA` = `""` | set before `newTransformer` / `newSchema`; catalog `RESOLVE=strict` if local DTDs needed |
| JDK process-wide | `-Djdk.xml.dtd.support=deny` or jaxp config | `ignore` skips DTDs; keep expansion limits | Temurin 25 default `jaxp.properties` still has `dtd.support=allow`, `entityExpansionLimit=2500` |
| Python untrusted | `defusedxml` (`forbid_dtd=True` when possible) | n/a for untrusted | check `pyexpat.EXPAT_VERSION`; do not use deprecated `defusedxml.lxml` as long-term path |
| Python lxml | `XMLParser(resolve_entities='internal' or False, load_dtd=False, no_network=True)` and **same for `iterparse` / `ETCompatXMLParser`** | catalog / local only via explicit resolver | lxml ≥ 6.1.0 for safe defaults on all constructors; never call `xinclude()` on untrusted trees |
| libxml2 C | omit `DTDLOAD` / `NOENT`; use `XML_PARSE_NO_XXE` (≥ 2.13) with `NOENT` if substitution required | rejecting entity loader | 2.9+ stopped much default XXE; do not re-enable load flags casually |
| PHP | rejecting `libxml_set_external_entity_loader(fn() => null)` | avoid `LIBXML_NOENT` / `DTDLOAD` / `DTDVALID` on untrusted | passing `null` *to* `libxml_set_external_entity_loader` is not a reject callback (GHSA-3qrf-m4j2-pcrr / OWASP) |
| .NET | `XmlReader` + `DtdProcessing.Prohibit`, `XmlResolver=null` | carefully constrained resolver | ≥ 4.5.2 safer defaults for several APIs; ASP.NET `httpRuntime targetFramework` must not drag effective version below the safe line |
| Ruby Nokogiri | default config (do **not** enable `noent`) | custom allowlisted resolver only if required | `noent` enables substitution |
| Node | prefer non-libxml2 parsers (`xml2js` etc.) that do not resolve external entities | avoid `libxmljs` for untrusted input | verify version; do not re-enable entity expansion |
| Go | stdlib `encoding/xml` does not resolve external entities | audit third-party XML libs separately | still validate size / nesting |

## Measured probes (local lab)

Environment: box Python 3.13.5 (Expat 2.8.3), lxml 5.4.0 (libxml2 2.13.8), lxml 6.0.4 and 6.1.2 (libxml2 2.14.6), defusedxml 0.7.1, Go 1.24.4, Node 20.19.2 + xml2js 0.6.2, Temurin JDK 25.0.4.1; Windows PC Temurin 8u492. Marker file `SECRET_XXE_FLAG_7Q`.

| Probe | Result |
| --- | --- |
| lxml 5.4.0 / 6.0.4 `fromstring` / default `XMLParser` + file entity | blocked (`Entity 'xxe' not defined`) |
| lxml 5.4.0 / 6.0.4 `XMLParser(resolve_entities=True)` + file entity | **LEAK** marker |
| lxml 5.4.0 / 6.0.4 `XMLParser(resolve_entities=True, no_network=True)` + file entity | **LEAK** marker (`no_network` ≠ file block) |
| lxml 5.4.0 / 6.0.4 default `iterparse` + file entity | **LEAK** marker (GHSA-vfmq-68hx-4jfw window) |
| lxml 5.4.0 / 6.0.4 default `ETCompatXMLParser` + file entity | **LEAK** marker |
| lxml 6.1.2 default `iterparse` / `ETCompatXMLParser` + file entity | blocked |
| lxml any tested version: parse + `xinclude()` on `xi:include href="secret.txt"` | **LEAK** marker |
| defusedxml `ElementTree.fromstring` + file entity | `EntitiesForbidden` |
| defusedxml `forbid_dtd=True` | `DTDForbidden` |
| CPython `xml.etree.ElementTree.fromstring` + file entity | `ParseError: undefined entity` (no leak in this run) |
| Go `encoding/xml` unmarshal + file entity | syntax error on entity, no leak |
| Node xml2js 0.6.2 + file entity | parse error "Invalid character entity", no leak |
| JDK 25 default DOM / SAX / StAX / identity Transformer + file entity | **LEAK** marker |
| JDK 25 `disallow-doctype-decl` DOM/SAX | `SAXParseException` DOCTYPE disallowed |
| JDK 25 StAX `SUPPORT_DTD=false` + `IS_SUPPORTING_EXTERNAL_ENTITIES=false` | entity not declared / fail closed |
| JDK 25 `-Djdk.xml.dtd.support=deny` | `JAXP00010008` DOCTYPE disallowed on DOM/SAX/StAX/Transformer |
| JDK 25 Transformer with `ACCESS_EXTERNAL_DTD` and `_STYLESHEET` = `""` | external access error, no leak |
| JDK 8u492 default DOM / StAX + file entity | **LEAK** marker |
| JDK 8u492 disallow-doctype / hardened StAX | fail closed |
| Classic Billion Laughs via lxml (all resolve modes, libxml2 2.13+/2.14) | `Maximum entity amplification factor exceeded` in &lt;1 ms |

## Hidden XML surfaces

| Surface | Why it matters | Control sketch |
| --- | --- | --- |
| SOAP / SAML | envelopes often parsed with DTDs historically enabled | harden the SOAP stack's reader; reject DOCTYPE at gateway |
| SVG upload | XML with entities / XLink | rasterize or parse with forbid-DTD; serve as attachment |
| OOXML (`*.docx` etc.) | ZIP of XML parts | treat each part as untrusted XML; path-safe unzip first |
| PDF XFA / AcroForm | XML inside PDF (Tika CVE-2025-54988 / CVE-2025-66516) | upgrade **tika-core** ≥ 3.2.2; or disable XFA/AcroForm extraction |
| XSLT / XML Schema | external includes independent of instance DTD | empty `ACCESS_EXTERNAL_*`; app-owned stylesheet/schema only |
| `XMLDecoder` / type-carrying XML | integrity / gadget problem as well as XXE | do not feed untrusted input (see insecure-deserialization skill) |

## Primary sources

- OWASP Cheat Sheet Series: XML External Entity Prevention
- Oracle: Java API for XML Processing (JAXP) Security Guide (JDK 24+ docs; `jdk.xml.dtd.support`, strict template)
- Python docs: XML Processing Modules — XML security; defusedxml project
- lxml 5.0 changelog LP#1742885 (`resolve_entities='internal'` default)
- GHSA-vfmq-68hx-4jfw / CVE-2026-41066 — lxml `iterparse` / `ETCompatXMLParser` default XXE until 6.1.0
- libxml2 2.13 release notes — `XML_PARSE_NO_XXE`
- PHP GHSA-3qrf-m4j2-pcrr — external entity loader mitigation details
- Apache Tika CVE-2025-54988 and scope expansion CVE-2025-66516 (tika-core fix)
- CWE-611 Improper Restriction of XML External Entity Reference; CWE-776 Missing XML Validation / entity expansion
