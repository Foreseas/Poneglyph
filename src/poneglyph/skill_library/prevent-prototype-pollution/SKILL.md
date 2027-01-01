---
name: prevent-prototype-pollution
description: "Stop attacker-controlled keys from modifying Object.prototype or swapping a target object's prototype (CWE-1321): treat unsafe recursive merges of request bodies, nested query/body parsers, and obj[key]=value sinks as pollution sources; reject __proto__, constructor, and prototype on every write path (not only one branch); prefer Map/Set or Object.create(null) for user-keyed data; never trust missing properties as false (use Object.hasOwn / explicit defaults); JSON.parse alone is not pollution but Object.assign of a __proto__ own-key triggers the setter and scopes a new prototype while object spread does not; --disable-proto and Object.freeze(Object.prototype) are defense in depth because constructor.prototype remains; proven on Node 20.19.2 with classic merge, path assignment, toy qs, assign vs spread, hasOwn sinks, and a frozen-prototype vm."
metadata:
  version: "1.0.2"
  tags: "prototype-pollution, proto, __proto__, cwe-1321, merge, object-prototype, constructor-prototype, deep-merge, recursive-merge, unsafe-merge, request-body-merge, object-assign, object-create-null, object-hasown, map-set, qs, lodash-merge, jquery-extend, minimist, nested-query, json-merge, disable-proto, object-freeze, realm-lockdown, privilege-escalation, isadmin, owasp, nodejs, javascript"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Node API deep-merges req.body into defaults with a home-grown recursive merge, parses nested query keys like a[b]=c, and checks if (user.isAdmin) without ensuring the property is own. A report showed {} picking up polluted flags after a crafted JSON body. Inventory every merge, nested parser and dynamic key write, reject __proto__/constructor/prototype on all branches, switch user-keyed maps to Map or Object.create(null), harden sinks with Object.hasOwn and explicit defaults, and add regression tests that feed those payloads into the real helpers."
  resources: "references/prototype-pollution-tables.md"
---

# Prevent Prototype Pollution

Use when writing, reviewing or fixing JavaScript or TypeScript that builds
or merges objects from untrusted input: recursive `merge` / `extend` /
`defaultsDeep`, nested query or form parsers (`a[b][c]=x`), dynamic
`obj[key] = value` from request fields, headers, CLI args or config files,
`Object.assign` of parsed JSON into options, or authorization / feature
checks that read a property that may be absent on the object. Also when a
scanner or bounty reports CWE-1321 / prototype pollution, when
`{}.isAdmin` becomes true after handling a request, or when upgrading
lodash, jQuery, qs, minimist or similar after a pollution advisory.
Inputs are every merge and nested-key parser with library and version,
every dynamic property write whose key is attacker-influenced, and every
sink that treats a missing property as a security decision. Produce an
inventory of sources and sinks, the hardening for each, and a payload
suite run against the real helpers.

## Knowledge that changes decisions

- Prototype pollution is a *key-controlled write* problem, not a string
  sanitization problem. JavaScript resolves missing properties on the
  prototype chain. If an attacker can execute the shape
  `obj[attackerKey][prop] = value` (or a recursive merge that does the
  same) with `attackerKey` equal to `__proto__`, the write lands on
  `Object.prototype` and every ordinary object inherits it. The sibling
  path `constructor` then `prototype` reaches the same place when the
  merge *walks into* the existing `Function` instead of replacing it.
  CWE-1321 names the weakness; MDN and the OWASP Prototype Pollution
  Prevention cheat sheet are the primary control catalogs.
- Pollution and exploitation are separate phases. Pollution only plants
  inherited defaults. Exploitation is application code that *reads* a
  missing property and changes control flow (`if (user.isAdmin)`),
  request options (`fetch(url, { mode: "cors" })` picking up polluted
  `method` / `body`), sanitizer or iframe config (`srcdoc`), or gadget
  chains that turn a polluted property into XSS or RCE. Closing sources
  without hardening sinks still leaves the next merge bug one step from
  impact.
- `JSON.parse` alone does not pollute. Measured (Node 20.19.2):
  `JSON.parse('{"__proto__":{"polluted":"yes"}}')` created an *own*
  enumerable `"__proto__"` data property; `Object.prototype.polluted`
  stayed unset and `({}).polluted` was `undefined`. Pollution starts when
  a later assignment or merge *triggers the `__proto__` setter* or walks
  `constructor.prototype`.
- Recursive merges are the classic source. Measured with a
  lodash-style `if (!target[key]) target[key] = {}` merge:
  payload `{"__proto__":{"polluted":"PP_FLAG_A"}}` set
  `Object.prototype.polluted` to `PP_FLAG_A` so `({}).polluted` read the
  flag; payload `{"constructor":{"prototype":{"polluted":"PP_FLAG_B"}}}`
  did the same via the existing `Object` function's `.prototype`. A path
  setter that *replaces* a non-object `constructor` with `{}` first
  fails to hit the global prototype — the gadget depends on preserving
  the Function. Filter unsafe keys *before any branch* that writes
  (including the "key not yet own on target" branch); recent scoped
  bugs such as CVE-2022-24802 / CVE-2024-38986 class issues missed one
  branch.
- `Object.assign` versus object spread diverge on JSON `__proto__`.
  Measured: `Object.assign({ mode: "cors" }, JSON.parse('{"__proto__":{"x":1}}'))`
  made the result see `x === 1` by replacing the target's prototype
  (scoped pollution; `Object.prototype` unchanged). The same payload with
  `{ mode: "cors", ...options }` kept `x` unset and stored `"__proto__"`
  as an own name — spread does not invoke setters. Do not treat
  "we use spread" as a full merge defense: nested recursive merges still
  need key filters.
- Nested query parsers recreate the path gadget. Measured with a toy
  bracket parser: `__proto__[polluted]=PP_FLAG_Q` set
  `({}).polluted === "PP_FLAG_Q"`. Real libraries (historical qs,
  minimist, jquery `$.extend(true, ...)`) shipped the same class of bug;
  pin past the fixed versions and still reject unsafe path segments in
  first-party parsers.
- Sinks must not treat inherited values as authoritative. Measured:
  after `Object.prototype.isAdmin = true`, a user `{ name: "alice" }`
  made naive `!!user.isAdmin` true, while
  `Object.hasOwn(user, "isAdmin") && user.isAdmin` stayed false.
  `'role' in user` and `for...in` both saw the polluted key;
  `Object.keys` did not. Prefer `Object.hasOwn`, explicit defaults on
  options objects, and `Map.get` for dictionaries (`Map` storage is
  immune; note `map.admin` still reads the prototype — use `.get`).
- Structural defenses beat blocklists alone. Create objects that will
  receive dynamic keys with `Object.create(null)` (measured: assigning
  `obj['__proto__']['polluted']` stored data on the null-prototype
  object and left `Object.prototype` clean). Prefer `Map` / `Set` for
  ad-hoc key-value data. Schema validators (Ajv / Zod) with
  `additionalProperties: false` reject unknown keys before they reach a
  merge. Node `--disable-proto=delete|throw` removes the `__proto__`
  accessor but not `constructor.prototype`. `Object.freeze(Object.prototype)`
  blocked the write in an isolated `vm` (strict mode `TypeError`); freeze
  is shallow, breaks polyfills that mutate built-ins, and is irreversible
  in-process — use SES / realm lockdown when that trade is acceptable.

## Method

1. Inventory sources: every recursive merge / deep extend, nested
   query or body parser, `Object.assign` / `_.merge` / `$.extend(true)`
   of untrusted objects, CLI/config parsers, and any
   `obj[key] = value` where `key` comes from input. Record library and
   version.
2. Inventory sinks: authorization and feature flags read from objects,
   options bags passed to `fetch` / HTTP clients / sanitizers / templates,
   and any code that treats "property absent" as false without
   `Object.hasOwn` or an explicit default.
3. For each source, apply one primary control: allowlist keys; or reject
   `__proto__`, `constructor`, and `prototype` on *every* write branch
   before recursion; or stop deep-merging untrusted input and copy only
   known fields into a fresh `Object.create(null)` or typed object.
4. Prefer safer containers: `Map` / `Set` for dictionaries; null-prototype
   objects for dynamic maps that must stay objects; schema validation
   with unknown-key rejection at the trust boundary.
5. Harden sinks: set explicit defaults (`{ isAdmin: false, ... }`), check
   `Object.hasOwn`, avoid `for...in` over untrusted objects (use
   `Object.keys` / `Object.entries`), and build options bags as
   null-prototype or fully specified literals.
6. Defense in depth where the runtime allows: Node `--disable-proto`,
   freeze or SES lockdown for high-sensitivity realms, dependency pins
   past known advisories (lodash merge ≥ 4.17.12, jQuery ≥ 3.4.0 for
   CVE-2019-11358, qs past CVE-2022-24999, minimist past CVE-2021-44906).
7. Prove with the real helpers. Minimum probes: (1) JSON
   `{"__proto__":{"polluted":"FLAG"}}` through each merge; (2)
   `{"constructor":{"prototype":{"polluted":"FLAG"}}}`; (3) nested query
   `__proto__[polluted]=FLAG` and `constructor[prototype][polluted]=FLAG`
   through each parser; (4) `Object.assign` vs spread of a parsed
   `__proto__` own-key; (5) assert `Object.prototype` lacks the flag and
   `Object.hasOwn` sinks stay closed. Reset polluted keys between cases
   or run cases in separate processes / `vm` contexts.

Read [the tables](references/prototype-pollution-tables.md) for the keys to reject on
write paths, which operations pollute and which do not, and a control sketch.

## Failure modes

- Filtering `__proto__` only in the "already own on target" branch and
  leaving the else / `Object.assign(target, { [key]: ... })` path open
  (scoped or global pollution still lands).
- Assuming `JSON.parse` is unsafe by itself, or assuming it is always
  safe without checking later merges.
- Replacing `Object.assign` with spread and calling the merge story
  closed while a recursive merge or nested parser remains.
- Blocking `__proto__` but allowing `constructor.prototype` path
  assignment, or relying only on `--disable-proto`.
- Authorization checks of the form `if (user.isAdmin)` / `if (!user.isAdmin)`
  when non-admins omit the own property.
- Using `for...in` or the `in` operator on untrusted objects as a
  security signal.
- Freezing `Object.prototype` in a shared process without checking
  polyfills, or believing `Object.seal` alone stops value changes on
  existing data properties.
- Pinning a dependency "past the CVE" while a first-party deep merge
  remains unfiltered.

## Boundaries

XSS sinks that consume polluted HTML or `srcdoc` still need the
cross-site scripting skill once a string reaches the DOM. Agent or LLM
tool payloads that become object keys overlap
`contain-prompt-injection-in-agents` for trust boundaries, but the object-write hardening is this skill.
Server-side template injection and insecure deserialization are different
classes: they execute attacker programs or revive attacker object graphs,
not inherited property defaults.

Completion means every untrusted merge or nested-key parser rejects
unsafe keys or copies into allowlisted / null-prototype structures,
sinks that decide trust use own-property checks or explicit defaults,
regressions cover `__proto__` and `constructor.prototype` payloads on
the real code paths, and dependency versions known for pollution bugs
are pinned past their fixes.
