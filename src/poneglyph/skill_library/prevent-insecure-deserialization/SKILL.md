---
name: prevent-insecure-deserialization
description: "Keep attacker-controlled bytes from choosing which classes an application builds or which code runs while it builds them, when it reads serialized data back into objects with pickle, Java serialization, .NET BinaryFormatter, PHP unserialize, Ruby Marshal, YAML object tags, polymorphic JSON ($type, @class) or JavaScript deep merges. Prefer a data-only format bound to a fixed schema, and where a type-carrying format is unavoidable allowlist exact classes at the resolver (find_class, ObjectInputFilter) instead of filtering after load, because construction hooks run before the caller sees the result. Treat a MAC or signature as proof of who wrote the bytes, not that they are safe to run, set depth, reference and size limits because a class allowlist does not stop resource exhaustion, and close prototype pollution at the merge and property-set sinks; proven with payloads run against the real libraries."
metadata:
  version: "1.0.0"
  tags: "insecure-deserialization, unsafe-deserialization, deserialization, cwe-502, cwe-915, cwe-1321, owasp-a08, software-and-data-integrity, object-injection, gadget-chain, gadget, pickle, unpickler, find-class, restricted-unpickler, pickle-loads, cpickle, dill, shelve, jsonpickle, joblib, torch-load, weights-only, model-file, checkpoint, pyyaml, yaml-load, yaml-unsafe-load, safe-load, fullloader, unsafeloader, cve-2020-14343, cve-2020-1747, java-serialization, objectinputstream, readobject, serializable, jep-290, jep-415, objectinputfilter, serialfilter, jdk-serialfilter, ysoserial, commons-collections, serialdos, nested-hashset, maxdepth, maxrefs, maxbytes, binaryformatter, netdatacontractserializer, losformatter, viewstate, machinekey, asp-net-machine-key, typenamehandling, newtonsoft-json, json-net, serializationbinder, jackson, default-typing, polymorphic-typing, polymorphictypevalidator, php-unserialize, allowed-classes, phar, phar-deserialization, ruby-marshal, psych, prototype-pollution, proto-pollution, deep-merge, lodash-merge, defaultsdeep, lodash-set, zipobjectdeep, object-create-null, disable-proto, object-freeze, signed-cookie, hmac-before-parse, sign-then-parse, activemq, cve-2023-46604, goanywhere, cve-2025-10035, sharepoint, toolshell, cve-2025-53770, billion-laughs, yaml-alias-bomb"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Python job service stores task arguments as pickles in Redis and loads them in workers, the ML endpoint calls torch.load on customer-uploaded checkpoints, a Java microservice reads session state with ObjectInputStream, a config import accepts YAML parsed with yaml.load, and a Node settings API deep-merges request JSON into the defaults with an old lodash. A pen test got code execution through the import endpoint. Find every place we turn outside bytes back into objects, fix each by what the format lets the input choose, and add tests that run real payloads against the real libraries."
  resources: "references/deserialization-tables.md"
---

# Prevent Insecure Deserialization

Use when writing, reviewing or fixing any code that turns bytes it did not
just create itself back into objects: request bodies, cookies and session
blobs, cache entries, queue and job messages, uploaded files, imported
configuration, model checkpoints, RPC and message-broker payloads, and
anything read back from shared storage. Also when a scanner, pen test or
bug bounty reports insecure deserialization (CWE-502), mass assignment
(CWE-915) or prototype pollution (CWE-1321), and when choosing a wire or
storage format for a new feature. Inputs are every reader call with its
library and version, the format it accepts, where the bytes come from and
who else can write to that place. Produce a reader inventory classified by
what the format lets the input choose, the fix for each reader, and a
payload suite that runs real gadgets against the real libraries.

## Knowledge that changes decisions

- The format decides the risk, not the data. A format that carries type
  names (pickle, Java serialization, BinaryFormatter, PHP serialize, Ruby
  Marshal, YAML `!!python/...` tags, JSON with `$type` or `@class`) lets
  the input pick which classes are built. A data-only format (JSON, CBOR,
  MessagePack or Protocol Buffers decoded into plain values or a fixed
  schema) cannot name a class, so it cannot reach a gadget. The question
  for every reader is "can the bytes choose a type?", not "is this field
  validated?".
- Construction code runs before the caller sees anything. pickle calls
  `__reduce__` targets, Java calls `readObject`, PHP calls `__wakeup` and
  `__destruct`, during the load itself. A type check after loading is too
  late: a pickle whose result failed `isinstance(obj, dict)` had already
  created a directory, and a Java `Map` cast came after a gadget's
  `readObject` had run (local tests). The only useful filter sits at the
  point that resolves a type name to a class.
- Gadgets come from the classpath, not from your code. Frohoff and
  Lawrence (AppSecCali 2015) showed chains assembled only from library
  classes such as Apache Commons Collections; Breen (FoxGlove, 2015) used
  them against WebLogic, WebSphere, JBoss and Jenkins. Removing one gadget
  library does not fix the reader; the next library supplies another chain.
  This is why blocklists keep failing: Jackson's polymorphic typing grew a
  long deny-list of gadget classes through repeated CVEs before 2.10 moved
  to an allowlist validator (`PolymorphicTypeValidator`).
- An allowlist must name exact classes, not modules or packages. A
  restricted `Unpickler.find_class` that allowed only `builtins.dict`,
  `builtins.list` and `collections.OrderedDict` blocked the gadget under
  pickle protocols 0, 2 and 5; one that allowed the whole `builtins`
  module let `eval` through and ran code (local tests). `getattr`, `eval`,
  `exec`, `__import__` and `operator.attrgetter` all live in "harmless"
  modules.
- A MAC or signature proves who wrote the bytes, not that they are safe.
  Verifying an HMAC over the raw bytes before parsing stopped a tampered
  pickle without touching the unpickler, but a blob the key holder had
  signed still ran its gadget (local tests). The key becomes the single
  point of failure: Microsoft found more than 3,000 ASP.NET machine keys
  published in docs and repositories and saw one used in December 2024
  to forge ViewState and deploy the Godzilla framework (February 2025);
  ToolShell (CVE-2025-53770, SharePoint, July 2025) stole machine keys so
  forged ViewState kept working after the patch; and GoAnywhere MFT
  (CVE-2025-10035, CVSS 10) deserialized the inner object of a
  `SignedObject`, so exploitation hinged on one signing key. Rotate keys
  and investigate after exposure; a patch alone does not revoke a stolen
  key.
- Version and loader name matter, and "safe" flags can mislead. PyYAML
  6.0.3 rejected all three payloads tested (`!!python/object/apply`, the
  CVE-2020-14343 `new:tuple/map/eval` chain and the CVE-2020-1747
  `new:type` chain) with `FullLoader` and `safe_load`, and refused
  `yaml.load` without a `Loader`. PyYAML 5.3.1 ran both CVE chains through
  plain `yaml.load` and `FullLoader`. `UnsafeLoader` ran all three in both
  versions. jsonpickle 4.1.3 ran a `py/reduce` payload with
  `decode(..., safe=True)`; that flag only avoids `eval` for an old repr
  format (local tests). `torch.load(..., weights_only=True)` was itself
  bypassed up to PyTorch 2.5.1 (CVE-2025-32434, fixed in 2.6.0).
- A class allowlist does not bound cost. A 1,640-byte Java stream of 28
  nested `HashSet`s (Coekaerts' SerialDOS) took 11 to 13 s to read with
  no filter and with an allowlist of `java.util.*;java.lang.*;!*`, because
  every class in it was allowed; adding `maxdepth=20` rejected it in under
  0.1 s (Temurin 8u492, local tests). A 430-byte YAML alias bomb parsed in
  about 1 ms with `safe_load` because aliases are shared references, but
  walking the result touched 5 million leaves in 0.3 s on the way to
  10^9. Set depth, reference, array and byte limits on every reader, and
  limit what you do with the result, not only the parse.
- Prototype pollution is deserialization without a binary format. In
  JavaScript, writing an attacker-chosen key path into an object can reach
  `Object.prototype`, and every object then inherits the attacker's value.
  `JSON.parse` alone is not the sink: it stored `__proto__` as an own
  property and polluted nothing, and neither `Object.assign` nor object
  spread polluted the global prototype. The sinks are recursive merge,
  deep defaults, deep clone and set-by-path. A naive recursive merge
  polluted through both `__proto__` and `constructor.prototype`; lodash
  4.17.4 polluted through `merge`, `defaultsDeep`, `set` and
  `zipObjectDeep`, and 4.17.21 through none of them (Node 26.2.0, local
  tests). Shcherbakov, Balliu and Staicu (USENIX Security 2023) found 11
  universal gadgets in Node.js core and turned pollution into code
  execution in the NPM CLI, Parse Server and Rocket.Chat.
- Prototype pollution defences differ in coverage. `--disable-proto=delete`
  removed the `__proto__` path, but an old lodash `merge` still polluted
  through `constructor.prototype`; `Object.freeze(Object.prototype)`
  stopped both; a `Object.create(null)` target or a `Map` kept the key as
  plain data (Node 26.2.0, local tests). On that version the two
  child_process gadgets tested (`shell` and `env` inherited from the
  prototype) no longer took effect, so modern core is harder to exploit,
  but application and library code that reads optional properties from
  plain objects still inherits whatever pollution put there.
- Hidden readers are where the bugs live. Common unnoticed type-carrying
  readers: sessions and "remember me" cookies, ViewState, cache values
  (pickled objects in Redis or memcached), task queues (Celery with
  pickle, Python RQ), model and notebook files (`torch.load`, `joblib`,
  `pickle`, `numpy.load(allow_pickle=True)`), Java RMI, JMX and message
  brokers (ActiveMQ OpenWire, CVE-2023-46604, which instantiated an
  attacker-named class with a string constructor and was exploited for
  ransomware), PHP `phar://` paths reaching file functions (Thomas, Black
  Hat USA 2018; PHP 8.0 stopped unserializing phar metadata on open), and
  Jackson or Json.NET configured for default typing. "Only we write this
  cache" fails as soon as anything else can write to it, including an
  SSRF that speaks the cache protocol.

## Method

1. Inventory every reader. Search for the type-carrying APIs listed in
   [deserialization tables](references/deserialization-tables.md), the
   polymorphic JSON settings (Jackson default typing or
   `@JsonTypeInfo(use = CLASS)` on `Object` fields, Json.NET
   `TypeNameHandling` other than `None`), model loaders, and JavaScript
   deep merge, deep defaults and set-by-path helpers. For each, record the
   library and version, the format and loader, where the bytes come from,
   and every principal that can write to that source.
2. Classify each reader by what the input can choose: a type (any class,
   an allowlist, or nothing), a property path (prototype pollution), or
   only values. Readers whose input can choose a type or a path and whose
   source any outside party can influence go first.
3. Replace where you can. Move untrusted paths to a data-only format
   decoded into plain values, then into an explicit schema (dataclasses,
   Pydantic, records, Protocol Buffers messages). Use `yaml.safe_load` or
   Psych 4 `YAML.load` (which is `safe_load`), `System.Text.Json` or
   `DataContractSerializer` with known types instead of BinaryFormatter
   (in-box BinaryFormatter throws from .NET 9 on), JSON instead of PHP
   `unserialize` (PHP's own manual warns against untrusted input even
   with `allowed_classes`), and `safetensors` or `weights_only=True` on
   PyTorch 2.6 or later for model weights.
4. Where a type-carrying format must stay, allowlist exact classes at the
   resolver: `Unpickler.find_class`, a JEP 290 `ObjectInputFilter`
   (`jdk.serialFilter` or a per-stream filter; JEP 415 filter factories on
   Java 17+), Jackson `PolymorphicTypeValidator`, Json.NET
   `ISerializationBinder`, PHP `allowed_classes`. End every pattern with a
   reject-all (`!*`), never allow whole modules or packages, and log
   rejections.
5. Bound cost on every reader: maximum input bytes before reading, and
   `maxdepth`, `maxrefs` and `maxarray` (Java filters) or equivalent depth
   and size limits. Do not serialize, walk or log a decoded structure
   whose aliases or references could expand it.
6. Authenticate bytes that leave and return through an untrusted party.
   MAC or sign the raw bytes with a key from a secret store, verify in
   constant time before any parsing, include a purpose and version in the
   signed data, and still decode with steps 3 to 5. Find and replace any
   key copied from documentation or a sample (Microsoft publishes hashes
   of known disclosed ASP.NET keys); after a suspected compromise, rotate
   the key and investigate the host rather than only patching.
7. Close prototype pollution at the sinks. Use maintained helpers (lodash
   4.17.21 or later) or write merges that skip `__proto__`, `constructor`
   and `prototype`, merge into `Object.create(null)` targets or `Map`s,
   validate request JSON against a schema with no additional properties
   before merging, and consider `Object.freeze(Object.prototype)` at
   startup where dependencies tolerate it; `--disable-proto=delete` alone
   leaves the `constructor.prototype` path open.
8. Isolate what remains. Run unavoidable type-carrying readers (legacy
   formats, research model files) in a process or sandbox with no
   credentials, no network and a short timeout.
9. Prove it with real payloads. For each reader, add a test that loads a
   real gadget (a pickle `__reduce__` that creates a marker, YAML
   `!!python/object/apply` and the CVE-2020-14343 chain, a Java class with
   a side-effecting `readObject`, a SerialDOS stream, `{"__proto__":...}`
   and `{"constructor":{"prototype":...}}` into each merge) and asserts
   both that the call is rejected and that the marker side effect did not
   happen. Pin library versions in the test environment so an upgrade
   that changes behaviour shows up.

## Boundaries and failure modes

- Checking the type after load. Any `isinstance`, cast or schema check on
  the result of a type-carrying reader runs after the gadget.
- "Safe" in a name or flag. `FullLoader` was unsafe before PyYAML 5.4,
  jsonpickle `safe=True` still ran `py/reduce`, and `weights_only=True`
  was bypassable before PyTorch 2.6. Test the version you ship.
- Blocklists of known gadget classes. They lag behind new chains and fail
  open for classes nobody has listed yet.
- Allowlisting a module or package. One general-purpose callable inside
  it is enough.
- Treating a signature as a safety check. A leaked, published or
  hard-coded key turns signed blobs into an execution channel; verifying
  after parsing protects nothing.
- Allowlist without limits. Resource exhaustion uses only allowed
  classes; depth and size limits are separate controls.
- "Only our code writes this store." Caches, queues and shared storage
  have other writers, including attackers who reached them through SSRF
  or a compromised neighbour service.
- Prototype pollution fixes that cover one path. Filtering `__proto__`
  but not `constructor.prototype`, or patching `merge` but not `set` and
  `defaultsDeep`.
- Grep-only audits. A scanner that lists `pickle.loads` calls misses
  polymorphic JSON settings, model loaders, phar paths and merge helpers,
  and marks writer-controlled private files as critical while missing a
  shared cache. Classify by who can write the bytes.
- Not for: choosing serialization formats for performance only, schema
  evolution of data-only formats (see `evolve-api-contracts`), archive
  extraction (see `handle-untrusted-uploads-and-archives`), shell
  commands built from decoded values (see
  `prevent-os-command-injection`), or general security review triage
  (see `review-code-for-security-flaws`).

## Sources

- Frohoff and Lawrence, "Marshalling Pickles", AppSecCali 2015, and the
  ysoserial gadget collection; Breen, FoxGlove Security, "What Do
  WebLogic, WebSphere, JBoss, Jenkins, OpenNMS, and Your Application Have
  in Common?", 2015.
- Shcherbakov, Balliu and Staicu, "Silent Spring: Prototype Pollution
  Leads to Remote Code Execution in Node.js", USENIX Security 2023.
- OpenJDK JEP 290 (Filter Incoming Serialization Data, Java 9 and 8u121)
  and JEP 415 (Context-Specific Deserialization Filters, Java 17).
- Microsoft Learn, BinaryFormatter security guide and .NET 9 breaking
  change "In-box BinaryFormatter implementation removed and always
  throws"; Microsoft Threat Intelligence, "Code injection attacks using
  publicly disclosed ASP.NET machine keys", 6 February 2025.
- Muñoz and Mirosh, "Friday the 13th: JSON Attacks", Black Hat USA 2017
  (Json.NET `TypeNameHandling`, Jackson and other polymorphic JSON).
- Thomas, "It's a PHP Unserialization Vulnerability Jim, but Not as We
  Know It", Black Hat USA 2018 (phar).
- Advisories: PyYAML CVE-2020-1747 and CVE-2020-14343; PyTorch
  GHSA-53q9-r3pm-6pq6 (CVE-2025-32434); Apache ActiveMQ CVE-2023-46604;
  Fortra FI-2025-012 (GoAnywhere CVE-2025-10035) with watchTowr and
  Rapid7 analyses; SharePoint CVE-2025-53770 (ToolShell) analyses by
  Kaspersky Securelist and Forescout.
- Local tests (October 2026): Python 3.14.5 pickle and jsonpickle 4.1.3,
  PyYAML 6.0.3 and 5.3.1, Node 26.2.0 with lodash 4.17.4 and 4.17.21,
  Temurin 8u492 serialization filters; see the tables reference.
- jeremylongshore/claude-code-plugins-plus-skills
  `detecting-insecure-deserialization` SKILL.md, used only as a
  counterexample: a grep scanner that misses polymorphic JSON, model
  loaders and merge sinks, and calls a private pickle file "technically
  safe".
