---
name: prevent-xml-external-entity-attacks
description: "Stop attacker-controlled XML from reading local files, triggering outbound fetches or exhausting the process through DTD external entities, parameter entities, XInclude, schema/stylesheet external access or embedded XML inside uploads (SOAP, OOXML, SVG, PDF/XFA): reject DOCTYPE when DTDs are unused, otherwise disable external general and parameter entities and external DTD loading, set ACCESS_EXTERNAL_* empty on Java transform and schema factories, keep XInclude off, prefer defusedxml or equivalent forbid-DTD APIs for untrusted input, and treat library defaults as version-specific — lxml 5.x/6.0.x left iterparse and ETCompatXMLParser resolving external entities after XMLParser was hardened, no_network does not block file://, LIBXML_NOENT expands entities rather than disabling them, and Apache Tika needed a tika-core upgrade for XFA-in-PDF XXE; proven against real parsers with file-entity and XInclude payloads."
metadata:
  version: "1.0.1"
  tags: "xxe, xml-external-entity, xml-external-entities, cwe-611, injection, cwe-776, owasp-a05, dtd, doctype, disallow-doctype-decl, external-entity, external-general-entities, external-parameter-entities, parameter-entity, billion-laughs, entity-expansion, xinclude, xml-bomb, soap, ooxml, svg, xfa, pdf-xfa, apache-tika, tika-core, cve-2025-54988, cve-2025-66516, cve-2026-41066, lxml, resolve-entities, iterparse, etcompatxmlparser, defusedxml, libxml2, xml-parse-no-xxe, jaxp, documentbuilderfactory, saxparserfactory, xmlinputfactory, stax, transformerfactory, access-external-dtd, access-external-schema, access-external-stylesheet, jdk.xml.dtd.support, feature-secure-processing, libxml-noent, libxml-set-external-entity-loader, xmlreader, dtdprocessing-prohibit, nokogiri, xml2js"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our API accepts application/xml for order import, a SOAP partner callback, and a document pipeline that runs Apache Tika on uploaded PDFs and OOXML. A bounty report showed file contents from an external entity and we also saw outbound probes. Inventory every XML, SOAP, SVG, OOXML and PDF/XFA parser path, harden each factory or switch to a forbid-DTD API, upgrade tika-core past the XFA XXE fixes, keep XInclude and stylesheet/schema external access off, and add tests that feed a file:// entity and an xi:include payload into the real parsers."
  resources: "references/xxe-tables.md"
---

# Prevent XML External Entity Attacks

Use when writing, reviewing or fixing any code that parses XML it did
not just author itself: `application/xml` or `text/xml` request bodies,
SOAP and SAML, SVG and Office Open XML packages, RSS/Atom, config or
catalog imports, XML-based RPC, or document extractors (Apache Tika,
PDFBox, LibreOffice filters) that pull XML out of PDFs, XFA forms or
OOXML parts. Also when a scanner or bounty reports CWE-611 / XXE, when
a parser "upgrade" was supposed to make defaults safe, or when the only
gate is `no_network` / `FEATURE_SECURE_PROCESSING` without rejecting
DOCTYPE. Inputs are every parse call with its library and version, whether
DTDs or XInclude are required, and which transforms or schemas run on
the same document. Produce a parser inventory, the hardening for each
path, and a payload suite that runs against the real libraries.

## Knowledge that changes decisions

- XXE is a *parser configuration* problem, not an input-sanitization
  problem. The document carries a DTD (or XInclude / external schema /
  stylesheet reference) that tells the parser to open `file://`,
  `http(s)://` or another URI. Escaping element text does not help;
  the declaration is processed before your application sees the tree.
  CWE-611 covers the external-entity case; CWE-776 covers unrestricted
  recursive entity expansion (Billion Laughs). OWASP's XXE prevention
  cheat sheet and the JAXP Security Guide are the primary control
  catalogs; this skill adds version-specific default traps and measured
  failure modes.
- Prefer rejecting the DTD entirely. If the application does not need
  DOCTYPE, set `disallow-doctype-decl` (Java DOM/SAX),
  `SUPPORT_DTD=false` plus `IS_SUPPORTING_EXTERNAL_ENTITIES=false`
  (StAX), `DtdProcessing.Prohibit` (.NET `XmlReader`),
  `forbid_dtd=True` / defusedxml (Python), or `jdk.xml.dtd.support=deny`
  for a process-wide JDK policy. Measured (Temurin 25.0.4.1): default
  DOM, SAX, StAX and identity `Transformer` all substituted
  `file:///…/secret.txt` into the document (`LEAK`); the same payloads
  failed closed under `disallow-doctype-decl` or `-Djdk.xml.dtd.support=deny`.
  Temurin 8u492 matched: default DOM and StAX leaked, hardened StAX and
  disallow-doctype blocked.
- "Safe by default" is version-scoped and API-scoped. lxml changed
  `XMLParser` / `fromstring` to `resolve_entities='internal'` in 5.0
  (LP#1742885), but left `iterparse()` and `ETCompatXMLParser()` on
  `resolve_entities=True` until 6.1.0 (GHSA-vfmq-68hx-4jfw /
  CVE-2026-41066). Measured on this box: lxml 5.4.0 and 6.0.4 —
  `fromstring` blocked the file entity, while default `iterparse` and
  `ETCompatXMLParser` returned `SECRET_XXE_FLAG_7Q`; lxml 6.1.2 blocked
  all three. Upgrading "past 5.0" is not enough if any call site still
  uses the lagging constructors, or pins `<6.1`.
- `no_network=True` is not a file:// control. Measured with lxml 5.4.0 /
  6.0.4 / 6.1.2: `XMLParser(resolve_entities=True, no_network=True)`
  still leaked the local secret via `SYSTEM "file://…"`. Network
  suppression and external-entity suppression are separate switches;
  set `resolve_entities` to `'internal'` or `False` (and prefer
  forbidding the DTD) for untrusted input.
- Expansion flags are named the opposite of what people expect. In
  libxml2 / PHP, `XML_PARSE_NOENT` / `LIBXML_NOENT` means *do* substitute
  entities (the historical "no entity reference nodes left" reading).
  Pairing `NOENT` with untrusted input without `XML_PARSE_NO_XXE`
  (libxml2 ≥ 2.13) or an external-entity loader that returns null is how
  "we enabled the safe flag" becomes an XXE. PHP's advisory
  GHSA-3qrf-m4j2-pcrr (and the OWASP PHP section) show that
  `libxml_set_external_entity_loader(null)` is **not** equivalent to a
  callback that returns `null`; install a rejecting callback and keep it
  installed for the parse.
- XInclude is a second loader. Disabling DTDs does not disable
  `xi:include`. Measured with lxml: after a normal parse,
  `tree.xinclude()` pulled `secret.txt` into the document even when
  entity resolution was internal-only. Keep XInclude off
  (`setXIncludeAware(false)` on Java factories; do not call
  `xinclude()` / equivalent on untrusted trees) unless the application
  owns every `href`.
- Transforms and schemas fetch on their own channels. Java
  `TransformerFactory` and `SchemaFactory` load DTDs, stylesheets and
  schemas through `ACCESS_EXTERNAL_DTD` /
  `ACCESS_EXTERNAL_STYLESHEET` / `ACCESS_EXTERNAL_SCHEMA`, not through
  the DOM entity flags. Measured (Temurin 25): a default identity
  transform leaked the file entity; setting both
  `ACCESS_EXTERNAL_DTD` and `ACCESS_EXTERNAL_STYLESHEET` to `""` made
  the same input fail with an external-access error. Harden those
  factories before `newTransformer` / `newSchema`, and do not take a
  stylesheet or schema URL from the document.
- Document pipelines hide XML parsers. CVE-2025-54988 reported XXE in
  Apache Tika's PDF/XFA path; CVE-2025-66516 expanded the affected
  artifacts because the fix lived in **tika-core** — upgrading only
  `tika-parser-pdf-module` left deployments vulnerable. Treat every
  extractor, SOAP stack, Office converter and SVG renderer as an XML
  sink: pin the core library that owns the parser, and disable XFA /
  form extraction when the product does not need it.
- Entity expansion DoS is adjacent, not identical. libxml2 2.13+ and
  current Expat reject extreme Billion Laughs graphs (measured: lxml
  raised `Maximum entity amplification factor exceeded` in under 1 ms
  for a classic nested payload). JDK defaults still allow DTDs
  (`jdk.xml.dtd.support=allow` in the Temurin 25 `jaxp.properties`) but
  ship tighter limits than older JDKs (`entityExpansionLimit=2500`).
  Do not treat "Billion Laughs blocked" as "XXE blocked": the file-entity
  payloads above leaked on the same JDK until DOCTYPE was denied.
- Fail closed when a security feature is unsupported. Catching
  `ParserConfigurationException` / `SAXNotRecognizedException` and
  continuing with the default factory is how partial hardening ships.
  Prefer `newDefaultInstance()` / `newDefaultFactory()` on modern JDKs
  so the built-in implementation is selected, then refuse to parse if
  any required feature cannot be set. For Python untrusted input, use
  defusedxml interfaces (measured: `EntitiesForbidden` /
  `DTDForbidden` on the file-entity payload) rather than relying on
  stdlib Expat behaviour alone; stdlib `ElementTree` rejected the
  undefined entity in our run, but defusedxml is the explicit policy
  layer Python's own docs point to for untrusted data.

## Method

1. Inventory every XML entry point. Search for parser factories and
   helpers (`DocumentBuilderFactory`, `SAXParserFactory`,
   `XMLInputFactory`, `TransformerFactory`, `SchemaFactory`,
   `XMLDecoder`, `XmlReader` / `XmlDocument`, `lxml.etree`,
   `xml.etree`, `defusedxml`, `DOMDocument` / `simplexml_*`,
   `Nokogiri::XML`, `xml2js` / `libxmljs`, Tika / PDFBox / OOXML
   unzip-and-parse). Record library versions and whether the call site
   enables DTD, `NOENT`, XInclude, or a custom entity resolver.
2. Classify each sink: (A) DTDs unused — reject DOCTYPE; (B) internal
   DTD or catalog required — keep a rejecting external resolver /
   `XML_PARSE_NO_XXE` / empty `ACCESS_EXTERNAL_*` and expansion limits;
   (C) document pipeline — pin core parser artifacts (tika-core, not
   only a format module) and disable unused XFA/SVG/OOXML XML paths.
3. Apply the control at the factory, before parse. Do not validate the
   tree after the fact; entity resolution and XInclude run during build.
   Pass streams you already opened, not attacker-chosen filenames or
   URLs, into the parse API (external-entity controls do not restrict
   the initial system id you hand the parser).
4. Cover sibling channels: XInclude, XSLT `document()` / `xsl:import`,
   schema imports, and SOAP/SAML stacks that build their own readers.
   Supply wrappers (dom4j, JDOM, Digester, JAXB) with a hardened reader
   and re-check whether the wrapper replaces the entity resolver.
5. Prove with the real library. Minimum probes: (1) external general
   entity to a marker file; (2) external parameter-entity / OOB style
   if the stack supports it; (3) `xi:include` when the API exposes it;
   (4) a nested entity expansion payload for DoS limits; (5) for Java,
   an identity transform and a schema validate of the same XXE body.
   Assert reject-or-non-resolution, not merely "no exception".
6. Lock versions and defaults in CI. Fail the build on lxml `<6.1` if
   `iterparse` / `ETCompatXMLParser` are used; on Tika `tika-core`
   `<3.2.2` for PDF pipelines; on JDK configs that still allow DTDs for
   untrusted ingress. Re-run the payload suite when the parser or JDK
   upgrades.

## Failure modes

- Hardening `XMLParser` / `fromstring` while `iterparse` or
  `ETCompatXMLParser` still use the old default (lxml 5.0–6.0.x).
- Setting `no_network` / `LIBXML_NONET` and leaving external file
  entities enabled.
- Calling `setExpandEntityReferences(false)` alone and treating it as
  a complete XXE fix (OWASP: it changes tree representation; use
  disallow-doctype or external-entity features). In our Temurin 25 run
  it blocked text substitution for a general entity, which is easy to
  misread as full protection — still reject DOCTYPE for untrusted input.
- Enabling `LIBXML_NOENT` / `XML_PARSE_NOENT` / Nokogiri `noent` on
  untrusted documents because the name sounds like "no entities".
- Upgrading `tika-parser-pdf-module` without upgrading `tika-core`
  (CVE-2025-66516 scope lesson).
- Catching "feature not recognized" and parsing anyway with defaults.
- Forbidding DTDs on the ingress parser but running an unhardened
  `TransformerFactory` or `SchemaFactory` on the same bytes.
- Assuming Go `encoding/xml`, Node `xml2js`, or "our JDK is new" means
  every wrapper and native binding on the classpath is safe — audit the
  actual library that touches the bytes.

## References

Primary sources and further tables: `references/xxe-tables.md`
(OWASP XXE Prevention Cheat Sheet, Oracle JAXP Security Guide, Python
XML security docs, lxml LP#1742885 and GHSA-vfmq-68hx-4jfw, libxml2
`XML_PARSE_NO_XXE`, PHP GHSA-3qrf-m4j2-pcrr, Apache Tika
CVE-2025-54988 / CVE-2025-66516, local lab measurements).
