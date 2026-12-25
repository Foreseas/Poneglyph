---
name: prevent-server-side-template-injection
description: "Stop attacker-controlled text from being compiled as template source (SSTI / CWE-1336), which evaluates expressions server-side and often reaches RCE through the engine object model: never concatenate or interpolate untrusted input into from_string, render_template_string, Handlebars.compile, Nunjucks renderString/compile, Twig ArrayLoader, Freemarker new Template, ERB, or equivalent; pass untrusted values only as named context into a trusted precompiled template; when user-authored templates are a product requirement prefer a logic-less engine (Mustache) or a maintained sandbox with minimal context, pinned versions, and resource limits — autoescape prevents XSS not SSTI, and sandboxes are bypass-prone (Jinja CVE-2024-56326 / CVE-2025-27516); proven with Jinja 3.1.6 lab probes where concat of {{7*7}} rendered Hello 49 and lipsum/cycler/joiner/namespace gadgets echoed an RCE marker while the same payloads stayed literal as context."
metadata:
  version: "1.0.1"
  tags: "ssti, server-side-template-injection, template-injection, cwe-1336, cwe-94, cwe-917, owasp-a03, jinja, jinja2, from-string, render-template-string, flask-render-template-string, twig, freemarker, velocity, handlebars, nunjucks, mustache, liquid, erb, pug, tornado-template, django-template, sandboxedenvironment, sandbox-bypass, cve-2024-56326, cve-2025-27516, cve-2024-34359, expression-language-injection, el-injection, logic-less-template, autoescape-not-enough, template-source-vs-data"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Flask app builds marketing emails with render_template_string('Hello ' + user.name), lets support paste Jinja snippets into ticket replies, and an LLM feature loads prompt templates from user-uploaded files. A bounty showed {{7*7}} becoming 49. Inventory every from_string / compile / ArrayLoader path, switch untrusted values to context on trusted templates, sandbox or containerize any remaining user-authored templates with pinned Jinja >=3.1.6 and minimal context, and add tests that feed math and gadget payloads into the real engines."
  resources: "references/ssti-tables.md"
  status: "verified"
  verified-by: "compared PortSwigger's research and academy pages, CWE-1336, OWASP ASVS 5.0 requirement 1.3.7, the Jinja sandbox page and changelog, the sandbox and security notes of Twig, FreeMarker, Handlebars, Nunjucks and Mustache, and the GitHub advisories up to December 2026; the str.format examples were run again"
  sources-checked: "2026-12-25"
  not-checked: "the Jinja and Chevron measurements were not run again; the documentation of Velocity, Pebble, Pug, ERB and Tornado was not opened"
---

# Prevent Server-Side Template Injection

Use when writing, reviewing or fixing code that renders templates with any
untrusted influence: personalized email or PDF bodies, CMS or helpdesk
"custom template" fields, notification subjects, invoice layouts, report
builders, multi-tenant themes, LLM or agent prompt templates built with
Jinja/Twig/Handlebars, or any `from_string` / `compile` / `renderString`
call whose argument is not a developer-owned constant. Also when a scanner
or bounty reports CWE-1336 / SSTI, when `{{7*7}}` or `${7*7}` appears as
`49` in a response, or when XSS fixes (autoescape, DOMPurify) are proposed
as the only control for a template-math finding. Inputs are every template
engine and version, every API that turns a string into a compiled template,
whether users may author templates by design, and which objects are passed
as render context. Produce an inventory of source-vs-data call sites, the
hardening for each, and a payload suite run against the real libraries.

## Knowledge that changes decisions

- SSTI is a *template-source* problem, not an output-escaping problem.
  Template engines combine a fixed program (the template) with volatile
  data (the context). PortSwigger's research and academy material show the
  bug as concatenating user input into the program: Twig
  `$twig->render("Dear " . $_GET['name'])` versus passing `first_name` as
  data into `"Dear {{ first_name }}"`. CWE-1336 names the weakness;
  CWE-94 / CWE-917 cover adjacent code and expression-language injection.
  Escaping HTML does not stop the engine from evaluating `{{ ... }}`
  before any HTML leaves the process.
- Measured (Jinja 3.1.6 on this lab): `Environment().from_string("Hello " +
  "{{ 7*7 }}").render()` returned `Hello 49`. The same string passed as
  `render(name="{{ 7*7 }}")` into `"Hello {{ name }}"` returned the
  literal `Hello {{ 7*7 }}`. Autoescape-on with a vulnerable
  concatenation still returned `Hello 49`. Treat "we have autoescape" as
  irrelevant to SSTI closure.
- RCE follows from object-model traversal once the engine evaluates
  attacker expressions. Measured on the same Jinja 3.1.6 default
  environment: concatenating payloads that walk `lipsum`, `cycler`,
  `joiner`, or `namespace` into `__globals__['os'].popen(...)` each echoed
  the marker `SSTI_RCE_FLAG_9K`. Passing those payload strings as context
  into a trusted template left them literal (HTML-escaped). The fix that
  removes the class is to stop compiling attacker text, not to block one
  gadget.
- Sandboxes are defense in depth, not a substitute for trusted source.
  Jinja `SandboxedEnvironment` blocked the lipsum/cycler gadgets
  (`SecurityError` on `__globals__` / `__init__`) but still evaluated
  `{{ 7*7 }}` from attacker-controlled source (`Hello 49`). Immutable
  sandbox matched: math from source evaluated; math as context stayed
  literal. PortSwigger and Jinja's own sandbox docs warn that sandboxing
  untrusted templates is hard; CVE-2024-56326 and CVE-2025-27516
  (`|attr` / indirect `str.format`) were sandbox breakouts fixed only in
  3.1.5 / 3.1.6. Pin versions, minimize context, mark dangerous callables
  `unsafe()`, prefer `ImmutableSandboxedEnvironment`, and still plan for
  process isolation when user-authored templates are a product feature.
- The other engines have the same limits, and old versions are open. Twig:
  before 3.26.0 a crafted name in `{% use %}` ran PHP code even inside the
  sandbox (CVE-2026-46633), and 3.27.0 closed more sandbox bypasses; from
  3.29 use `Twig\Sandbox\Sandbox` with an environment of its own and a
  strict `SecurityPolicy`. It does not limit CPU, memory or time.
  FreeMarker's manual advises against templates from untrusted users and,
  if you need them, asks for `ALLOWS_NOTHING_RESOLVER`; it calls
  `SAFER_RESOLVER` not restrictive enough. Nunjucks has no sandbox at all.
  Handlebars: `compile()` also accepts a parsed syntax tree, so an object
  from a JSON body became code execution (CVE-2026-33937, bypass
  CVE-2026-106446, fixed in 4.7.10): check that the argument is a string.
  LiquidJS before 10.26.0 ran code from a crafted template (CVE-2026-45618).
- Prefer logic-less engines when users must author formatting. Mustache /
  Chevron substitute variables and sections without arbitrary expression
  evaluation. Measured with Chevron: `Hello {{ name }}` plus
  `name="{{ 7*7 }}"` returned the literal braces. Logic-less is not a free
  pass on partials or template-name injection: allowlist which partials
  and template ids load from disk; do not let users name the file path.
- Detect before you invent gadgets. PortSwigger's plaintext probe is
  arithmetic in engine syntax (`{{7*7}}`, `${7*7}`, `<%= 7*7 %>`); a
  response containing `49` is evidence of evaluation. Fingerprint with
  multi-engine probes: measured `{{7*'7'}}` on Jinja returned `7777777`
  (Twig returns `49`). Do not conclude the engine from a single hit.
- Adjacent footguns share the "attacker controls the program" shape.
  Python `str.format` with `{0.attr...}` walks attributes (measured:
  `"{0.meta.secret}".format(obj)` leaked a marker; named
  `"{name}".format(name=...)` did not evaluate nested format syntax).
  LLM stacks that build prompts with Jinja (CWE-1336 example
  CVE-2024-34359: llama-cpp-python up to 0.2.71 rendered the chat template
  from a model file's metadata without a sandbox) are SSTI under another
  product name — see also
  contain-prompt-injection-in-agents for the agent trust boundary, but
  close the template compile the same way.
- Common sinks to inventory: Jinja/Flask `from_string` /
  `render_template_string`; Django `Template(string)`; Tornado
  `template.Template`; Twig runtime `ArrayLoader` / string loaders;
  Freemarker `new Template(name, reader, cfg)`; Velocity / Pebble string
  loaders; Handlebars `Handlebars.compile`; Nunjucks `renderString` /
  `compile`; Liquid `parse`; ERB `ERB.new`; Pug `compileClient` /
  server compile from request bodies. CMS "email template" and
  "notification builder" features often hide these behind a friendly UI.

## Method

1. Inventory every compile/render-from-string call and every product
   feature that lets a human edit template source. Record engine and
   version. Separate call sites into (A) developer-owned source +
   untrusted data, (B) untrusted source (bug or feature).
2. For (A), keep trusted source on disk or as constants; pass untrusted
   values only as named context. Remove string concatenation,
   f-strings, and `+` that bake request/DB fields into the template
   body. Prefer `render_template("x.html", ...)` over
   `render_template_string`.
3. For (B), decide product need. If custom templates are unnecessary,
   delete the feature. If they are required: move to a logic-less engine
   when the design allows; otherwise use the vendor sandbox with pinned
   patched versions, an allowlist of template ids/paths, a minimal
   context (no request, no ORM objects, no `os`/`settings`), resource
   limits (CPU, memory, wall time, output size), and ideally a separate
   locked-down worker/container as PortSwigger recommends when arbitrary
   evaluation is accepted as inevitable.
4. Harden loaders. Allowlist template names; reject `../`, absolute
   paths, and user-controlled loader search paths (template name
   injection is SSTI's sibling). Do not construct Freemarker/Twig/Jinja
   loaders from tenant-supplied roots without a jail.
5. Prove with the real engine. Minimum probes: (1) arithmetic in each
   candidate syntax; (2) a known RCE/gadget or sandbox-escape attempt for
   that engine; (3) the same strings passed as context into a trusted
   template (must stay literal); (4) template-name / partial-name
   injection. Assert non-evaluation for untrusted source paths you claim
   to have removed, and sandbox fail-closed for any remaining
   user-authored path.
6. Lock versions and CI. Fail builds on Jinja `<3.1.6`, Twig `<3.27`,
   Handlebars `<4.7.10`, FreeMarker `<2.3.35` or LiquidJS `<10.27.2` when any
   sandbox or user-template path exists, and check their advisories again
   before a release; ban
   `render_template_string` / `from_string` on dataflow from request
   parameters in SAST rules; re-run the payload suite on engine upgrades.

## Failure modes

- Treating SSTI as XSS and "fixing" only with autoescape or a HTML
  sanitizer while `from_string` still concatenates user input.
- Enabling `SandboxedEnvironment` but still compiling attacker source
  with rich context (request, user model, `config`) and calling it closed.
- Pinning Jinja "past 3.0" without reaching 3.1.6 (sandbox breakouts
  CVE-2024-56326 / CVE-2025-27516).
- Allowing users to choose template filenames or partials that resolve
  outside an allowlist (path/name injection).
- Building LLM prompts with `Environment.from_string(user_prompt)` or
  untrusted files (CVE-2024-34359 class).
- Assuming Mustache/Handlebars are safe while exposing `compile` on
  user strings with helpers that execute code, or while resolving
  partials from user-controlled names.
- Catching `SecurityError` / compile errors and falling back to a
  non-sandboxed environment.

## References

Primary sources and measured tables: `references/ssti-tables.md`
(PortSwigger SSTI research and Web Security Academy, CWE-1336, OWASP
ASVS template-injection requirement, Jinja sandbox docs and
CVE-2024-56326 / CVE-2025-27516, local Jinja 3.1.6 / Chevron lab).
