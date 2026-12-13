# Deserialization tables

## What each reader lets the input choose

| Reader | Input can choose | Safer replacement or control |
| --- | --- | --- |
| Python `pickle.load(s)`, `cPickle`, `dill`, `shelve`, `joblib.load` | any callable via `__reduce__` | data-only format; else exact-class `find_class` |
| `numpy.load(..., allow_pickle=True)` | pickled objects | `allow_pickle=False` (the default) |
| `torch.load` | pickled objects | PyTorch 2.6+ `weights_only=True` (default), or `safetensors` |
| `jsonpickle.decode` | callables via `py/reduce`, `py/object` | plain `json`; `safe=True` does not prevent `py/reduce` |
| PyYAML `yaml.load(..., UnsafeLoader)`, `unsafe_load` | any callable | `yaml.safe_load` |
| PyYAML `FullLoader` / `full_load` before 5.4 | code via `python/object/new` chains | upgrade, and use `safe_load` |
| Java `ObjectInputStream.readObject`, `XMLDecoder`, RMI, JMX | any `Serializable` class on the classpath | data-only format; else JEP 290 / 415 filter |
| .NET `BinaryFormatter`, `SoapFormatter`, `NetDataContractSerializer`, `LosFormatter`, `ObjectStateFormatter` | any type | `System.Text.Json`, `DataContractSerializer` with known types |
| Json.NET `TypeNameHandling` other than `None` | type from `$type` | `None`, or an `ISerializationBinder` allowlist |
| Jackson default typing, `@JsonTypeInfo(use = CLASS)` on `Object` | class from `@class` | logical type ids (`use = NAME`) or `PolymorphicTypeValidator` |
| PHP `unserialize`, `phar://` on file functions | class with `__wakeup`, `__destruct` | `json_decode`; `allowed_classes` is not enough per the PHP manual |
| Ruby `Marshal.load`, Psych before 4 `YAML.load` | any class | JSON, `YAML.safe_load` (Psych 4 `YAML.load` is safe_load) |
| JavaScript deep merge, deep defaults, deep clone, set-by-path | a property path into `Object.prototype` | maintained helpers, key filtering, `Object.create(null)`, `Map` |
| `node-serialize` `unserialize` | functions via `_$$ND_FUNC$$_` (CVE-2017-5941) | plain `JSON.parse` |

## Local test results (October 2026)

Marker side effect means the payload created a directory during the call.

| Test | Library / runtime | Result |
| --- | --- | --- |
| `pickle.loads` of a `__reduce__` gadget | Python 3.14.5 | side effect ran; caller's `isinstance(obj, dict)` check came after |
| `find_class` allowing `builtins.dict`, `builtins.list`, `collections.OrderedDict` | Python 3.14.5, protocols 0, 2, 5 | `UnpicklingError: blocked nt.mkdir`, no side effect |
| `find_class` allowing the whole `builtins` module | Python 3.14.5 | `eval` gadget loaded and ran |
| HMAC-SHA256 over raw bytes, tampered tag | Python 3.14.5 | rejected before unpickling, no side effect |
| HMAC valid, gadget signed by the key holder | Python 3.14.5 | side effect ran |
| `json.loads` of `py/reduce` text | Python 3.14.5 | plain `dict`, nothing built |
| `jsonpickle.decode` of `py/reduce` | jsonpickle 4.1.3 | side effect ran |
| `jsonpickle.decode(..., safe=True)` | jsonpickle 4.1.3 | side effect ran |
| `!!python/object/apply:os.mkdir` | PyYAML 6.0.3 | `FullLoader`, `full_load`, `safe_load` rejected; `load` without `Loader` is a `TypeError`; `UnsafeLoader` ran |
| CVE-2020-14343 `new:tuple [new:map [name:eval, ...]]` | PyYAML 6.0.3 / 5.3.1 | 6.0.3 rejected except `UnsafeLoader`; 5.3.1 ran under `load`, `FullLoader`, `full_load` |
| CVE-2020-1747 `new:type` with `extend: exec` | PyYAML 6.0.3 / 5.3.1 | same pattern as above |
| any of the three | PyYAML 5.3.1 and 6.0.3 `safe_load` | rejected |
| 9-level YAML alias bomb, 430 bytes | PyYAML 6.0.3 `safe_load` | parsed in about 1 ms (shared references); walking reached 5 million leaves in 0.3 s of 10^9 |
| Gadget class inside a `HashMap`, `readObject` side effect | Temurin 8u492, no filter | side effect ran before the caller's cast |
| same, `jdk.serialFilter=java.util.*;java.lang.*;!*` | Temurin 8u492 | `InvalidClassException: filter status: REJECTED`, no side effect |
| SerialDOS, 28 nested `HashSet`s, 1,640 bytes | Temurin 8u492, no filter | 11.1 s |
| same, class allowlist only | Temurin 8u492 | 13.0 s, loaded |
| same, `maxdepth=20` plus allowlist | Temurin 8u492 | rejected at depth 21 in under 0.1 s |
| `JSON.parse('{"__proto__":{...}}')` | Node 26.2.0 | own property `__proto__`; global prototype unchanged |
| `Object.assign({}, parsed)` | Node 26.2.0 | target's own prototype changed; global unchanged |
| object spread `{...parsed}` | Node 26.2.0 | no pollution |
| naive recursive merge, `__proto__` and `constructor.prototype` | Node 26.2.0 | both polluted `Object.prototype` |
| lodash `merge`, `defaultsDeep`, `set`, `zipObjectDeep` | lodash 4.17.4 | all polluted |
| same four | lodash 4.17.21 | none polluted |
| naive merge into `Object.create(null)`, `Map` from entries | Node 26.2.0 | no pollution; `__proto__` stays a plain key |
| `--disable-proto=delete` with lodash 4.17.4 `merge` | Node 26.2.0 | `__proto__` path blocked; `constructor.prototype` path still polluted |
| `Object.freeze(Object.prototype)` with lodash 4.17.4 `merge` | Node 26.2.0 | both paths blocked |
| inherited `shell` and `env` on `spawnSync` / `execFileSync` | Node 26.2.0 | not used by core; child ran without the polluted values |

## Java filter patterns (JEP 290)

| Pattern element | Effect |
| --- | --- |
| `com.example.dto.Order` | allow exactly this class |
| `com.example.dto.*` | allow classes in this package only (not subpackages) |
| `com.example.**` | allow this package and subpackages; usually too broad |
| `!*` | reject everything not matched earlier; always end with it |
| `maxdepth=N` | reject object graphs deeper than N |
| `maxrefs=N` | reject streams with more than N internal references |
| `maxarray=N` | reject arrays longer than N |
| `maxbytes=N` | reject streams longer than N bytes |

Filters are checked in order and the first match wins. Set them per stream
with `ObjectInputStream.setObjectInputFilter` where possible; the JVM-wide
`jdk.serialFilter` also applies to libraries you did not write. JEP 415
(Java 17) adds a filter factory so each context can combine the JVM-wide
filter with its own.

## Hidden readers checklist

| Place | Typical reader |
| --- | --- |
| sessions, "remember me" cookies, CSRF tokens | language serializer, sometimes signed |
| ASP.NET Web Forms ViewState | `ObjectStateFormatter` under the machine key |
| caches (Redis, memcached) | pickle, Java serialization, PHP serialize |
| task queues | Celery with `pickle` in `accept_content`, Python RQ (pickle) |
| model and data files | `torch.load`, `joblib.load`, `pickle`, `numpy.load(allow_pickle=True)` |
| message brokers and RPC | ActiveMQ OpenWire, Java RMI, JMX, Hessian |
| file paths reaching PHP file functions | `phar://` metadata on PHP before 8.0 |
| JSON APIs with polymorphic models | Jackson default typing, Json.NET `TypeNameHandling` |
| settings and profile updates in Node | deep merge of request JSON into defaults |
