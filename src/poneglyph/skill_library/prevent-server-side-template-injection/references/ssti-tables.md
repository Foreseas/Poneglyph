# SSTI prevention tables

## Trusted source vs untrusted data

| Pattern | Example | SSTI? |
| --- | --- | --- |
| Trusted template + context | `env.get_template("hi.html").render(name=user)` / Twig `render("Dear {{ first_name }}", …)` | No (data only) |
| Concatenate into source | `env.from_string("Hello " + request.args.name)` / Twig `render("Dear " . $_GET['name'])` | Yes |
| Framework sugar | Flask `render_template_string("Hi " + name)` | Yes if `name` untrusted |
| User-authored template feature | CMS stores body, app `from_string(body)` | Yes by design — sandbox / logic-less / isolate |
| LLM prompt template | `Environment.from_string(uploaded_prompt).render(...)` | Yes (e.g. CVE-2024-34359) |

## Detection and fingerprint probes

| Probe | Typical meaning if evaluated |
| --- | --- |
| `{{7*7}}` → `49` | Jinja / Twig / many `{{ }}` engines |
| `{{7*'7'}}` → `7777777` | Jinja (string repeat) |
| `{{7*'7'}}` → `49` | Twig (numeric coercion) |
| `${7*7}` → `49` | Freemarker / some EL |
| `<%= 7*7 %>` → `49` | ERB |
| `#{7*7}` → `49` | some Ruby / EL dialects |

Do not trust a single probe: PortSwigger notes the same payload can succeed in more than one engine.

## Measured probes (local lab)

Environment: box Python 3.13, Jinja2 **3.1.6**, Chevron (Mustache). Marker `SSTI_RCE_FLAG_9K`.

| Probe | Result |
| --- | --- |
| `Environment().from_string("Hello " + "{{ 7*7 }}")` | **MATH_EVAL** `Hello 49` |
| Same concat + `lipsum` / `cycler` / `joiner` / `namespace` → `os.popen('echo …')` | **RCE_LEAK** marker |
| Trusted `"Hello {{ name }}"` + `name="{{ 7*7 }}"` (autoescape on) | literal `Hello {{ 7*7 }}` |
| Trusted template + RCE payload as `name` | literal / HTML-escaped; **not** executed |
| `autoescape=True` but concat into source | still **MATH_EVAL** `Hello 49` |
| `{{7*'7'}}` on Jinja 3.1.6 | `7777777` |
| `SandboxedEnvironment` + concat `{{ 7*7 }}` | still **MATH_EVAL** `Hello 49` |
| Sandbox + lipsum / cycler gadgets | `SecurityError` (blocked on 3.1.6) |
| `ImmutableSandboxedEnvironment` + attacker source math | **MATH_EVAL** `49` |
| Immutable sandbox + math as context | literal |
| Allowlisted template id `"greeting"` + hostile `name` | literal |
| Reject unknown template id | `ValueError` (fail closed) |
| Chevron `Hello {{ name }}` + `name="{{ 7*7 }}"` | literal |
| `"{0.meta.secret}".format(obj)` | marker leak (format traversal; adjacent) |
| `"{name}".format(name="{0.meta.secret}")` | literal nested braces |

## Engine control sketch

| Engine / API | Prefer | If user templates required |
| --- | --- | --- |
| Jinja2 / Flask | `get_template` / `render_template`; never concat into `from_string` / `render_template_string` | `SandboxedEnvironment` or `ImmutableSandboxedEnvironment`, Jinja **≥ 3.1.6**, minimal context, `unsafe()` on callables, CPU/memory/time limits, optional worker jail |
| Django | `{% %}` templates from files; avoid `Template(user_string)` | sandboxed third-party carefully; prefer logic-less for tenant content |
| Twig | filesystem loader + context; no `$_GET` in template string | Twig **≥ 3.27**; from 3.29 `Twig\Sandbox\Sandbox` with its own environment and `setStrict(true)`; allowlist tags, filters, methods; limit time and memory outside Twig |
| Freemarker | `ALLOWS_NOTHING_RESOLVER` for `?new`; leave `?api` off; no user `new Template(...)` | the manual advises against it; never `SAFER_RESOLVER` for this; small data model, 2.3.35 or later, isolate |
| Handlebars | precompile; no `compile` on request data; reject anything but strings | **≥ 4.7.10**, no `eval`-style helpers, leave prototype access off |
| Nunjucks | precompile; no `renderString` on request data | not supported: the documentation says it does not sandbox execution |
| Mustache / Chevron | default for user-authored formatting | allowlist partials; no user partial names from paths |
| ERB / Pug / Liquid / Velocity | treat string compile APIs as sinks | sandbox or remove feature |

## Version pins that matter

| Advisory | Issue | Fixed in |
| --- | --- | --- |
| CVE-2024-56326 / GHSA-q2x7-8rv6-6q7h | sandbox breakout via indirect `str.format` | 3.1.5 |
| CVE-2025-27516 / GHSA-cpwx-vrp4-4pq7 | sandbox breakout via the `attr` filter selecting `format` | 3.1.6 |
| CVE-2024-34359 / GHSA-56xg-wfcc-g829 | llama-cpp-python renders the chat template of a model file without a sandbox | 0.2.72 |
| CVE-2026-46633 / GHSA-7p85-w9px-jpjp | Twig: PHP code through the template name in `{% use %}`, also in the sandbox | 3.26.0 (more sandbox bypasses in 3.27.0) |
| CVE-2026-33937, CVE-2026-106446 | Handlebars: code through a syntax tree passed to `compile()` | 4.7.9, bypass 4.7.10 |
| CVE-2026-45618 / GHSA-gf2q-c269-pqgc | LiquidJS: code execution from a crafted template | 10.26.0 (limit bypasses up to 10.27.2) |
| CVE-2026-84939 / GHSA-27j2-h3m2-8237 | FreeMarker: path traversal when the attacker chooses the locale | 2.3.35 |

## Primary sources

- James Kettle / PortSwigger Research: Server-Side Template Injection (2015); Web Security Academy: Server-side template injection (prevention: no user-modifiable templates; logic-less engines; sandbox; container isolation)
- CWE-1336 Improper Neutralization of Special Elements Used in a Template Engine (peer CWE-917 EL injection; ChildOf CWE-94)
- OWASP ASVS 5.0, requirement 1.3.7 (level 2): protect against template injection by not building templates from untrusted input; sanitize/validate when unavoidable
- Jinja documentation: Sandbox (security considerations; `SandboxedEnvironment`; `ImmutableSandboxedEnvironment`; `unsafe`)
- Twig documentation: Sandbox; FreeMarker manual, FAQ "Can I allow users to upload templates"; Nunjucks API documentation, "User-Defined Templates Warning"
- GitHub Advisories named in the table above
