# Prototype pollution tables

## Source vs trigger

| Step | What happens | Pollutes `Object.prototype`? |
| --- | --- | --- |
| `JSON.parse('{"__proto__":{"polluted":"yes"}}')` | Own data property named `"__proto__"` | No |
| Recursive merge / `obj[k1][k2]=v` with `k1="__proto__"` | Invokes setter / walks to prototype | Yes (global) |
| Same with `constructor` then `prototype` when Function is preserved | Writes through `Object.prototype` | Yes (global) |
| `Object.assign(target, parsed)` with `__proto__` own-key | Setter replaces *target* prototype | Scoped (target only) |
| `{ ...parsed }` object spread | Copies own names; no setter | No (for this vector) |
| `Object.create(null)` then assign `__proto__` key | Normal own data on null-proto object | No |

## Measured lab (Node 20.19.2)

Marker values `PP_FLAG_*`. Cases run with prototype extras wiped between trials; freeze case used `vm.runInNewContext`.

| Probe | Result |
| --- | --- |
| `JSON.parse` `__proto__` payload alone | own `__proto__` key; **no** global pollution |
| Classic `if (!target[key])` merge + `__proto__` payload | **GLOBAL** `({}).polluted === "PP_FLAG_A"` |
| Classic merge + `constructor.prototype` payload | **GLOBAL** `({}).polluted === "PP_FLAG_B"` |
| Path set `['__proto__','polluted']` | **GLOBAL** `PP_FLAG_D` |
| Path set `['constructor','prototype','polluted']` *without* replacing Function | **GLOBAL** `PP_FLAG_C` |
| Path set that replaces non-object `constructor` with `{}` | no global pollution (gadget broken) |
| `Object.assign({mode:'cors'}, parsed __proto__)` | target sees nested props; global clean (**scoped**) |
| `{ mode:'cors', ...parsed }` | no `x` on result; own name `"__proto__"`; global clean |
| Toy qs `__proto__[polluted]=PP_FLAG_Q` | **GLOBAL** |
| Safe key filter rejecting `__proto__` / `constructor` / `prototype` | global clean |
| `Object.prototype.isAdmin=true` then `!!{name:'alice'}.isAdmin` | **true** (naive sink) |
| Same + `Object.hasOwn(user,'isAdmin') && user.isAdmin` | **false** |
| `'role' in user` / `for...in` after polluting `role` | sees inherited key; `Object.keys` does not |
| `Map.get('admin')` vs `({}).admin` after polluting `admin` | Map storage correct; object dot-lookup polluted |
| `Object.freeze(Object.prototype)` then `__proto__` write in strict `vm` | `TypeError`; no write |

## Control sketch

| Situation | Prefer | Also |
| --- | --- | --- |
| Deep merge of untrusted JSON | Allowlist fields into a new object; or reject unsafe keys on **all** write branches | Pin lodash ≥ 4.17.12 if still using `merge` / `defaultsDeep` |
| Nested query / body parser | Reject unsafe path segments; prefer flat schemas | Pin qs / minimist past pollution CVEs; avoid inventing bracket parsers |
| Options bag from user JSON | Explicit fields; `Object.create(null)`; avoid `Object.assign` of raw parse | Spread is safer for the `__proto__` setter vector but is not a deep-merge fix |
| Dictionary keyed by user strings | `Map` / `Set`, or `Object.create(null)` | Never use `map.admin` — use `map.get('admin')` |
| AuthZ / feature flag read | Own property or explicit default `false` | `Object.hasOwn`; no `for...in` / `in` for security |
| Process hardening | Node `--disable-proto=delete` or `throw` | Still filter `constructor.prototype`; consider SES freeze for high-sensitivity |

## Unsafe keys to reject on write paths

| Key | Why |
| --- | --- |
| `__proto__` | Accessor reaches `Object.prototype` (unless disabled) |
| `constructor` | Leads to `.prototype` on functions |
| `prototype` | Direct prototype object when reached via constructor |

Reject these at every nesting level. Filtering only the first segment is not enough for `a.constructor.prototype.x`.

## Advisory anchors (illustrative)

| Advisory | Area | Note |
| --- | --- | --- |
| CVE-2019-10744 / CVE-2018-16487 | lodash `merge` / `defaultsDeep` | Guards for `__proto__` in ≥ 4.17.12 |
| CVE-2019-11358 | jQuery `$.extend` deep | Fixed in ≥ 3.4.0 |
| CVE-2021-44906 / CVE-2020-7598 | minimist | Key filtering in ≥ 1.2.6 |
| CVE-2022-24999 | qs | Prototype key restrictions |
| CVE-2022-24802 / CVE-2024-38986 class | deep-merge libs | Scoped pollution when one merge branch skipped the filter |

## Primary sources

- MDN: [JavaScript prototype pollution](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/Prototype_pollution)
- OWASP Cheat Sheet Series: [Prototype Pollution Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html)
- CWE-1321: Improperly Controlled Modification of Object Prototype Attributes ('Prototype Pollution') — https://cwe.mitre.org/data/definitions/1321.html
- Node.js: `--disable-proto` CLI flag documentation
- PortSwigger / industry write-ups on prototype pollution gadgets (client-side XSS and server-side RCE chains) for exploitation-phase awareness
- GitHub engineering guidance patterns (e.g. null-prototype maps, `isSafeKey` helpers in agent/tooling codebases) as implementation cross-checks
