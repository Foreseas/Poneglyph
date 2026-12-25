---
name: prevent-cross-site-scripting
description: "Stop attacker-controlled text from running as script in your origin (reflected, stored, DOM-based and mutation XSS) in server templates, single-page apps, Markdown and rich-text features. Escape per output context with an auto-escaping template engine instead of one global escape, treat attribute, URL, inline-script and event-handler positions as separate contexts, sanitize HTML only with a maintained DOM-based sanitizer and never edit its output afterwards, allow URL schemes by parsing instead of regex, lock DOM sinks with Trusted Types, and add a nonce- or hash-based strict CSP with strict-dynamic, object-src 'none' and base-uri 'none' as a second layer instead of a host allowlist; proven with a payload corpus run in a real browser."
metadata:
  version: "1.0.1"
  tags: "xss, cross-site-scripting, cwe-79, reflected-xss, stored-xss, persistent-xss, dom-xss, dom-based-xss, mutation-xss, mxss, self-xss, html-injection, script-injection, output-encoding, output-escaping, contextual-escaping, context-aware-escaping, autoescape, auto-escaping, jinja2-autoescape, markupsafe, safe-filter, tojson, json-in-script, script-breakout, attribute-injection, unquoted-attribute, event-handler-attribute, onerror, onclick, javascript-url, javascript-scheme, href-injection, url-scheme-allowlist, open-redirect-xss, innerhtml, outerhtml, insertadjacenthtml, document-write, dangerouslysetinnerhtml, v-html, bypasssecuritytrust, dom-sinks, sources-and-sinks, html-sanitizer, sanitize-html, dompurify, nh3, ammonia, bleach-deprecated, sanitizer-api, sethtml, markdown-xss, marked, python-markdown, rich-text-editor, user-generated-content, wysiwyg, trusted-types, require-trusted-types-for, trusted-types-policy, default-policy, tsec, safevalues, content-security-policy, csp, strict-csp, csp-nonce, nonce-based-csp, hash-based-csp, strict-dynamic, allowlist-csp, csp-bypass, jsonp-bypass, base-uri, base-tag-injection, object-src, unsafe-inline, unsafe-eval, csp-report-only, csp-evaluator, csp-reporting, report-to, xss-payload-corpus, browser-test, headless-chrome-test, owasp-xss-cheat-sheet, owasp-a03"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Flask app renders profiles with Jinja, puts a config object into an inline script with |safe, lets users write Markdown comments rendered with python-markdown, and the React dashboard sets innerHTML for notification previews. We have CSP script-src 'self' cdn.jsdelivr.net. A bug bounty report showed a stored XSS via a comment link. Find the remaining XSS paths, fix them per context, and design a CSP and tests that would have caught it."
  resources: "references/xss-tables.md"
  status: "verified"
  verified-by: "repeated the template, DOM sink, URL, CSP and Trusted Types results in Chrome 159 and compared the CSP study, the strict CSP article, the Trusted Types rollout slides, the WHATWG URL Standard, MDN, the DOMPurify advisories and the marked, bleach and jsdom documentation"
  sources-checked: "2026-12-25"
  not-checked: "the Markdown, sanitizer and mutation XSS measurements were not repeated"
---

# Prevent Cross-Site Scripting

Use when building, reviewing or fixing any place where data that someone
else controls ends up in a page your origin serves: server-rendered
templates, JSON embedded in HTML, single-page-app code that writes to the
DOM, Markdown, rich text, user profiles, notifications, error pages, admin
panels that display user data, email previews, and uploaded HTML or SVG.
Also when a scanner, pen test or bug bounty reports XSS, when choosing an
HTML sanitizer, or when designing or tightening a Content Security Policy.
Inputs are the template engine and front-end framework (with versions),
every place raw HTML is produced or accepted on purpose, the current CSP
header, which third-party scripts must keep working, and whether pages are
cached. Produce the per-context output rule, the sanitizer decision for any
HTML that users may author, the DOM sink inventory with its Trusted Types
policy, the CSP to deploy (report-only first), and a payload corpus that
runs in a real browser.

## Knowledge that changes decisions

XSS is a parsing problem, not a character problem. The same bytes are
harmless in one place and code in another because the browser runs up to
four parsers in sequence (HTML, then attribute value, then URL, then
JavaScript or CSS), and each decodes what the previous one left. An escape
function is correct only for one parser position. Everything below follows
from asking, for every insertion point, "which parser reads this first, and
what does it decode before the next one sees it?"

### Auto-escaping covers one context, not all of them

Template auto-escaping (Jinja with `autoescape=True`, Django, ERB, Razor,
React text children) HTML-encodes `< > & " '`. That is enough for element
text and for quoted attribute values, and for nothing else. Measured in
Chrome 154 with Jinja 3.1.6 auto-escaping on:

- Quoted attribute `alt="{{x}}"` with `" onerror="...`: safe, the quote is
  encoded.
- Unquoted attribute `alt={{x}}` with `a onerror=...`: script ran. A space
  ends an unquoted value, and a space is not escaped.
- `href="{{u}}"` with `javascript:...`: script ran on click. Nothing in the
  URL needs HTML encoding.
- Event handler `onclick="go('{{x}}')"` with `');...;('`: script ran. The
  attribute parser decodes `&#39;` back to `'` before the JavaScript parser
  sees it, so HTML-escaping inside a handler is no escaping at all.
- `<script>var cfg={{d|safe}}</script>` with `json.dumps` output containing
  `</script><img onerror=...>`: script ran. JSON encoding does not escape
  `</`, and the HTML parser ends the script element at the first
  `</script` regardless of JavaScript string quotes. Jinja's `|tojson`
  writes `\u003c` for `<` and was safe.

The decision rule: allow untrusted data only in element text, in quoted
attribute values of non-executing attributes, and as data read by script
from a JSON block or a `data-` attribute; never in event-handler
attributes, `style`, inline `<script>` bodies built by string, or URL
attributes without a scheme check. Every `|safe`, `Markup()`,
`mark_safe`, `html_safe`, `raw`, `dangerouslySetInnerHTML`, `v-html`,
`[innerHTML]` and `bypassSecurityTrust*` is an exception to auto-escaping
and is where review time goes.

### URL positions need parsing, not pattern matching

A `javascript:` URL in `href`, `src`, `action`, `formaction` or a
`location` assignment runs in your origin. Blocklists fail because the
browser URL parser is more forgiving than a regex: measured in Chrome 154,
`/^javascript:/i` rejected `JavaScript:` but passed `" javascript:..."`
(leading space) and `"java\tscript:..."` (embedded tab), and the browser
resolved both to protocol `javascript:`. The URL standard strips leading
and trailing C0 control characters and spaces and removes tabs and
newlines anywhere. Parse with the platform URL parser (`new URL(u, base)`)
and allow by scheme (`http:`, `https:`, maybe `mailto:`); that check
rejected both variants. Do the check where the URL is used, not where it
was stored, because the stored value may later reach a different sink.

### Markdown and rich text are HTML authoring

Markdown libraries are converters, not sanitizers. Measured: python-markdown
3.11 passed raw `<img src=x onerror=...>` through and kept
`[c](javascript:...)` as a live link (both ran in Chrome); marked 18.1.0
passed quoted raw HTML with `onerror` through and kept `javascript:` links
(it removed its `sanitize` option years ago). A raw-HTML tag with an
unquoted value containing `=` happened to be escaped by marked because it
is not valid inline HTML under CommonMark, which is a parser accident, not
a defense. Render Markdown to HTML, then sanitize the resulting HTML with
an allowlist sanitizer, then insert it without further string edits.

### Sanitizers decide on a parse tree, and that tree can change

A real sanitizer parses HTML into a DOM, removes everything not on an
allowlist, and serializes. The serialized string is parsed again when it
is inserted, and HTML parsing is not idempotent: foreign content (SVG,
MathML), table fixups, `<noscript>`, and form nesting rules can produce a
different tree the second time (mutation XSS). Heiderich et al. (CCS 2013)
named the class; Bentkowski's DOMPurify bypasses (2.0.0, CVE-2019-16728;
versions before 2.0.17 via MathML `mglyph` namespace confusion,
CVE-2020-26870) are worked examples.
Measured in Chrome 154: DOMPurify 2.0.0 let the MathML payload
`<form><math><mtext></form><form><mglyph><style></math><img onerror=...>`
through and it executed; DOMPurify 3.4.16 removed it. The 2019 SVG `</p>`
variant no longer fires in current Chrome, because the browser changed,
so old payloads passing does not prove a new sanitizer safe.

Consequences:
- Use a maintained DOM-based allowlist sanitizer in the context where the
  HTML will be parsed (DOMPurify in the browser, nh3/ammonia or
  sanitize-html on the server), keep it current, and pin no old versions.
  bleach is deprecated (PyPI status "7 - Inactive").
- Never modify sanitized output. Measured: `html.unescape()` applied after
  nh3 turned harmless `&lt;img onerror&gt;` text back into a live tag that
  ran. String replacement, truncation, `unescape`, template re-wrapping
  and "fixing" entities after sanitizing all re-open the hole.
- Prefer returning a DOM fragment or `TrustedHTML` (DOMPurify
  `RETURN_DOM_FRAGMENT` / `RETURN_TRUSTED_TYPE`) to skip the extra
  serialize-parse round trip, and forbid `svg` and `math` if users do not
  need them. The browser's own `element.setHTML()` (HTML Sanitizer API) does
  this in one step, but some widely used browsers still lack it (MDN,
  December 2026), so it needs a fallback.
- Sanitizing removes script but not other harm: links, forms, CSS and
  external images in sanitized HTML can still phish or leak (see
  contain-prompt-injection-in-agents for image-based exfiltration).

### DOM XSS lives in a short list of sinks

In single-page apps the server never sees the payload: data from
`location`, `postMessage`, storage, or an API response reaches a sink in
the browser. Measured: `innerHTML` with `<script>` did not run (scripts
inserted via `innerHTML` never execute) but `innerHTML` with
`<img src=x onerror=...>` did, and `textContent` with the same string was
inert. The sinks are few: HTML parsing (`innerHTML`, `outerHTML`,
`insertAdjacentHTML`, `document.write`, `DOMParser`, `srcdoc`,
`Range.createContextualFragment`), script loading (`script.src`,
`script.text`), code compilation (`eval`, `Function`, string `setTimeout`),
URL navigation (`location`, `href`, `window.open`), and library wrappers
around them (jQuery `.html()`, `$(html)`). Searching for these finds most
DOM XSS; enforcing types finds the rest.

Trusted Types turn that list into an enforced boundary. With
`require-trusted-types-for 'script'` a plain string assigned to a sink
throws a `TypeError` (measured: raw `innerHTML` assignment threw, a policy
object was accepted, and `trusted-types app` blocked creating any other
policy name). The security-relevant code shrinks to the policy functions.
All major browsers support them since February 2026 (MDN).
Google reports zero DOM XSS in applications that enforce Trusted Types
and overall XSS reports halved in 2020 and 2021 (Niemczura, Kokatsu, Kotowicz, W3C
talk); its earlier compile-time "API hardening" paper (ICSE 2021) reports
the same direction. A permissive `default` policy that returns its input
unchanged cancels the protection; a default policy should sanitize or
reject, and report.

### CSP is a second layer, and only the strict form works

Weichselbaum et al. (CCS 2016) analysed about 26,000 unique CSPs from
Google's search index: 94.72% could be bypassed, 75.81% of all policies had
at least one insecure host in their script allowlist, 14 of the 15
most common allowlisted domains served JSONP or AngularJS endpoints that
run attacker-chosen code, and 99.34% of hosts with a CSP got no XSS
benefit from it. Measured locally: `script-src 'self'` blocked inline
script but ran an injected `<script src=/jsonp?callback=...>` from the same
origin; `'unsafe-inline'` without a nonce let everything run;
`Content-Security-Policy-Report-Only` blocked nothing.

A strict policy is `script-src 'nonce-R' 'strict-dynamic'; object-src
'none'; base-uri 'none'` (or hashes for static pages). Measured: it
blocked injected inline script, the inline `onerror` handler and the JSONP
script, while a nonced loader and the script it created via
`createElement` both ran (`strict-dynamic` passes trust to scripts that
trusted code creates). With a nonce present, `'unsafe-inline'` was ignored
(injection blocked), which is why it is a safe fallback for old browsers.
`base-uri` matters: without it, an injected `<base href>` redirected a
nonced relative `<script src="app.js">` to another origin and that script
ran with the nonce; with `base-uri 'none'` it loaded from the right origin.

Strict CSP limits: an injection inside a nonced script or its `src`, in a
URL that trusted code loads via `createElement('script')`, or in a
library that builds script nodes from arguments (jQuery `.html()`,
AngularJS templates) still executes, as does anything via `eval` if
`'unsafe-eval'` is allowed. The nonce must be 128+ random bits, new for
every response; a page cached by a CDN or service worker with its nonce is
a static nonce. Use hashes for cacheable pages.

## Method

1. Inventory output points. List every template, every raw-HTML escape
   hatch (`|safe`, `Markup`, `dangerouslySetInnerHTML`, `v-html`,
   `bypassSecurityTrust*`), every inline `<script>` built with data, every
   URL attribute filled from data, and every DOM sink from the list above
   (grep, then confirm with a linter such as eslint-plugin-no-unsanitized
   or tsec). Record the source of the data that reaches each.
2. Assign one context per insertion point: element text, quoted attribute,
   URL, JSON data, or "HTML on purpose". Move anything in an event handler,
   `style`, unquoted attribute or string-built script into one of those
   (attach listeners in script, pass data via a JSON block or `data-`
   attribute, quote every attribute).
3. Fix per context. Text and quoted attributes: rely on auto-escaping and
   remove the escape hatch. JSON in HTML: a serializer that escapes `<`,
   `>` and `&` (Jinja `|tojson`, Django `json_script`),
   or a `<script type="application/json">` block read with `JSON.parse`.
   URLs: parse and allow by scheme at the sink. HTML on purpose: go to 4.
   DOM: `textContent`, `setAttribute` on non-URL attributes, element
   creation; never string-built HTML.
4. For user-authored HTML or Markdown: convert, then sanitize the final
   HTML with a maintained allowlist sanitizer at the last step, with the
   smallest tag and attribute list the feature needs, and insert the
   result without further string operations. Re-sanitize on output if the
   stored HTML predates the current sanitizer version.
5. Enforce at the DOM. Deploy `require-trusted-types-for 'script'` in
   report-only mode, fix violations by rewriting to safe APIs or routing
   through one or two named policies, restrict policy names with
   `trusted-types`, then enforce.
6. Add a strict CSP. Nonce per response (or hashes for static/cached
   pages), `'strict-dynamic'`, `object-src 'none'`, `base-uri 'none'`,
   optional `https: 'unsafe-inline'` fallback for old browsers; report-only
   first with a report endpoint, then enforce. Check it with CSP Evaluator
   or Lighthouse. Do not add hosts to `script-src` as the main mechanism.
7. Prove it in a real browser. Build a payload corpus with one payload per
   context (quoted and unquoted attribute breakouts, event-handler quote
   breakout, `</script>` in JSON, `javascript:` with case, leading space
   and tab, Markdown raw HTML and links, `<img onerror>` in DOM sinks,
   MathML and SVG mutation payloads, `<base href>` injection, JSONP
   `<script src>`). Each payload writes a marker (for example appends to
   `document.title`); run pages in headless Chrome and Firefox and assert
   no marker appears, with and without CSP, so the CSP is never the only
   thing passing the test. jsdom does not apply CSP and loads no images by
   default, so it misses `onerror` and CSP results.
8. Keep it working: lint rules for escape hatches and sinks in CI, the
   corpus as regression tests, sanitizer and framework versions under
   dependency monitoring, and CSP violation reports reviewed (expect noise
   from extensions).

## Boundaries and failure modes

- One global escape function applied to everything: correct for text,
  wrong for URLs, event handlers, scripts and CSS.
- Escaping on input (store-time) instead of output: data reaches contexts
  the input filter never knew about, and double-encoding bugs lead to
  people adding `|safe`.
- Input validation as the XSS fix: names, comments and URLs legitimately
  contain quotes, angle brackets and colons; validation narrows input, it
  does not decide output encoding.
- Regex or blocklist sanitizers and "strip `<script>`": event handlers,
  `javascript:` URLs, SVG and mutation payloads pass.
- Editing sanitizer output, or sanitizing in one parser and inserting into
  another (server-side sanitizer output placed into an attribute or a
  JavaScript string).
- Trusting framework escaping in its escape hatches: React, Angular and
  Vue escape text, not `dangerouslySetInnerHTML`, `v-html`,
  `bypassSecurityTrustHtml`, or URL attributes filled from data.
- Allowlist CSP with CDNs, `'self'` with user-controlled or JSONP
  endpoints, missing `base-uri` or `object-src`, `'unsafe-inline'`
  without a nonce, a static or cached nonce, or a report-only header left
  in place as if it enforced anything.
- Treating CSP as the fix and closing the bug: CSP has known gaps (above)
  and browsers without support; fix the injection too.
- Uploaded HTML or SVG served from the main origin: that is stored XSS
  regardless of templates; see handle-untrusted-uploads-and-archives.
- Testing only with `alert(1)` in a form field, or only in jsdom:
  payloads must cover each context and run where CSP and event handlers
  are real.
- Out of scope: CSRF, clickjacking, CORS and cookie flags (`HttpOnly`
  limits cookie theft but not what injected script can do in the page),
  and access control (enforce-object-level-authorization).

## Sources

- Weichselbaum, Spagnuolo, Lekies, Janc: "CSP Is Dead, Long Live CSP! On
  the Insecurity of Whitelists and the Future of Content Security Policy",
  ACM CCS 2016 (26,011 unique policies, bypass rates, `strict-dynamic`).
- Weichselbaum: "Mitigate cross-site scripting (XSS) with a strict Content
  Security Policy", web.dev (nonce/hash structure, fallbacks, limitations).
- Kotowicz: "Prevent DOM-based cross-site scripting vulnerabilities with
  Trusted Types", web.dev; w3c/trusted-types FAQ.
- Niemczura, Kokatsu, Kotowicz: "Trusted Types deployment at Meta,
  Microsoft & Google" (W3C talk, slides at
  https://gadgets.kotowicz.net/poc/Trusted%20Types%20rollouts%20-%20w3c.pdf;
  0 DOM XSS in TT apps, XSS halved 2020/2021, 31 code changes for 880 app
  migrations).
- Wang et al.: "If It's Not Secure, It Should Not Compile: Preventing
  DOM-Based XSS in Large-Scale Web Development with API Hardening", ICSE
  2021; Wang, Guðmundsson, Kotowicz: "Adopting Trusted Types in Production
  Web Frameworks", IEEE EuroS&P Workshops 2021.
- Heiderich et al.: "mXSS Attacks: Attacking well-secured Web-Applications
  by using innerHTML Mutations", ACM CCS 2013.
- Bentkowski (Securitum): "Write-up of DOMPurify 2.0.0 bypass using
  mutation XSS" (CVE-2019-16728, GHSA-chqj-j4fh-rw7m) and "Mutation XSS via
  namespace confusion – DOMPurify < 2.0.17 bypass"; DOMPurify PR #495.
- OWASP Cross Site Scripting Prevention and DOM based XSS Prevention Cheat
  Sheets (output contexts, safe sinks).
- WHATWG URL Standard (C0/space stripping, tab and newline removal).
- Local measurements, October 2026, browser rows repeated in December 2026,
  see the [tables](references/xss-tables.md).
- GitHub skill file reviewed as comparison (secondsky xss-prevention
  SKILL.md): a generic list of "escape output, use CSP, sanitize";
  it has no context-by-context failure cases, no URL-parser bypasses, no
  mutation XSS or sanitizer-output rule, no Trusted Types, and recommends
  CSP without distinguishing allowlist from strict policies.
