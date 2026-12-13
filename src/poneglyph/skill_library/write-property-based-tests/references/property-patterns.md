# Property patterns

Worked examples use Python with Hypothesis and TypeScript with fast-check.
The shapes carry over to proptest, jqwik, ScalaCheck and QuickCheck.

## Codec: roundtrip, error contract, determinism

```python
from hypothesis import given, example, strategies as st

json_values = st.recursive(
    st.none() | st.booleans() | st.integers()
    | st.floats(allow_nan=False, allow_infinity=False) | st.text(),
    lambda children: st.lists(children) | st.dictionaries(st.text(), children),
    max_leaves=25,
)

@given(json_values)
@example({})
@example({"": [None, -0.0, "\u00e9"]})
def test_roundtrip(v):
    assert decode(encode(v)) == v

@given(st.binary())
def test_decode_rejects_cleanly(raw):
    try:
        decode(raw)
    except DecodeError:
        pass          # documented error; any other exception fails the test

@given(st.dictionaries(st.text(), st.integers()))
def test_encoding_is_deterministic(d):
    shuffled = dict(reversed(list(d.items())))
    assert encode(d) == encode(shuffled)   # only if canonical output is promised
```

Pitfalls: `encode(decode(s)) == s` fails for whitespace or key order and is
not a bug unless the format promises canonical form. `-0.0 == 0.0` and NaN
never equals itself, so exclude NaN or compare bitwise. Lone surrogates
(`"\ud800"`) break text roundtrips through UTF-8; whether that is a bug
depends on whether the format accepts arbitrary strings.

## Normalizer: idempotence plus a meaning-preserving check

```python
@given(st.text())
def test_normalize_idempotent(s):
    once = normalize(s)
    assert normalize(once) == once

@given(st.text())
def test_normalize_preserves_equivalence(s):
    assert unicodedata.normalize("NFC", normalize(s)) == unicodedata.normalize("NFC", s)
```

Idempotence alone passes for a function that returns `""`. Pair it with a
property that ties the output to the input.

## Key-value store: model, postconditions, metamorphic

```python
keys = st.integers(min_value=0, max_value=20)   # small range forces collisions
ops = st.lists(st.tuples(keys, st.integers()))

def build(pairs):
    t = Tree()
    for k, v in pairs:
        t = t.insert(k, v)
    return t

@given(ops, keys, st.integers())
def test_insert_matches_model(pairs, k, v):
    t = build(pairs)
    model = dict(t.to_list())
    model[k] = v
    assert dict(t.insert(k, v).to_list()) == model
    assert t.insert(k, v).is_valid()            # invariant as a supporting check

@given(ops, keys, keys, st.integers())
def test_find_after_insert(pairs, k, k2, v):     # postcondition
    t = build(pairs)
    expected = v if k == k2 else t.find(k2)
    assert t.insert(k, v).find(k2) == expected

@given(ops, keys, keys, st.integers(), st.integers())
def test_insert_order_irrelevant_for_distinct_keys(pairs, k1, k2, v1, v2):  # metamorphic
    if k1 == k2:
        return
    t = build(pairs)
    assert t.insert(k1, v1).insert(k2, v2).to_list() == t.insert(k2, v2).insert(k1, v1).to_list()
```

A narrow key range is deliberate: with full-width integers two generated
keys almost never collide and the overwrite path is never exercised.

## Generator self-tests and distribution

```python
from hypothesis import event, given

@given(trees())
def test_generator_produces_valid_trees(t):
    assert t.is_valid()
    event(f"size={min(len(t), 10)}")
    event("has duplicate insert" if t.had_overwrite else "no overwrite")
```

Run with `pytest --hypothesis-show-statistics` and check that empty,
small, large and overwrite cases all appear. In QuickCheck use `cover` to
fail when a class is below a required percentage; in fast-check use
`fc.statistics(arb, classify)`. Shrunk values must also be valid; a custom
shrinker that breaks the invariant produces misleading counterexamples.

## Stateful testing in Hypothesis

```python
from hypothesis.stateful import RuleBasedStateMachine, rule, precondition, invariant, Bundle

class QueueMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.real = BoundedQueue(capacity=3)
        self.model = []

    @precondition(lambda self: len(self.model) < 3)
    @rule(x=st.integers())
    def push(self, x):
        self.real.push(x)
        self.model.append(x)

    @precondition(lambda self: self.model)
    @rule()
    def pop(self):
        assert self.real.pop() == self.model.pop(0)

    @rule()
    def push_when_full_is_rejected(self):
        if len(self.model) == 3:
            with pytest.raises(QueueFull):
                self.real.push(0)

    @invariant()
    def sizes_agree(self):
        assert len(self.real) == len(self.model)

TestQueue = QueueMachine.TestCase
```

Use `Bundle` when later steps need values returned by earlier ones (ids of
created records, handles, sessions). The failure report prints the minimal
sequence of steps, which is usually the best bug report available.

## Stateful testing in fast-check

```ts
class PushCmd implements fc.Command<Model, Real> {
  constructor(readonly x: number) {}
  check(m: Readonly<Model>) { return m.items.length < 3; }
  run(m: Model, r: Real) { r.push(this.x); m.items.push(this.x); }
  toString() { return `push(${this.x})`; }
}
class PopCmd implements fc.Command<Model, Real> {
  check(m: Readonly<Model>) { return m.items.length > 0; }
  run(m: Model, r: Real) { expect(r.pop()).toBe(m.items.shift()); }
  toString() { return "pop"; }
}
const cmds = [fc.integer().map(x => new PushCmd(x)), fc.constant(new PopCmd())];
fc.assert(fc.property(fc.commands(cmds, { size: "+1" }), s => {
  fc.modelRun(() => ({ model: { items: [] }, real: new BoundedQueue(3) }), s);
}));
```

`fc.scheduledModelRun` with `fc.scheduler()` lets fast-check control the
order in which promises resolve, so async races shrink to a reproducible
schedule.

## Planted-bug check

Before trusting a new suite, break the code on purpose and confirm at least
one property fails: flip `<` to `<=` in a comparator, drop the last element
in an iterator, ignore one field in `encode`, skip the overwrite branch in
`insert`. A property set that survives these is too weak. Mutation-testing
tools automate the same idea at scale.

## Settings and reproducibility

```python
from hypothesis import settings, HealthCheck
settings.register_profile("dev", max_examples=20)
settings.register_profile("ci", max_examples=200, deadline=2000, print_blob=True)  # or None only with a test timeout and memory cap
settings.register_profile("nightly", max_examples=2000, deadline=5000)
```

Load the profile from an environment variable. Keep `.hypothesis/` cached
between CI runs or replay failures via `@reproduce_failure` from the
printed blob; in fast-check, log `seed` and `path` from the failure and pass
them back to `fc.assert` to replay. Do not suppress `HealthCheck.filter_too_much`
to make a test pass; fix the generator.

## Review checklist with severities

| Issue | Severity | Sign |
|---|---|---|
| Tautology | critical | assertion true for any implementation |
| Vacuous | critical | filters reject almost everything or contradict |
| No assertion | high | calls the function and stops |
| Reimplementation | high | expected value recomputed with the same logic |
| Invalid generated or shrunk values | high | failures on inputs the code never accepts |
| Weaker property than available | medium | checks length, not order or content |
| Filtering instead of generating | medium | stacked `assume()` for simple ranges |
| Interesting cases never generated | medium | statistics show no duplicates, empties, extremes |
| Float equality, map order, clock | medium | intermittent failures |
| Budget and deadline | low | tiny example counts, default deadline on slow work; deadline disabled with no test timeout, size bounds or memory cap (medium when the code parses untrusted input) |

Report every finding with its severity and name the strongest property the
code supports that the suite does not assert.

## Sources

- John Hughes, "How to Specify It! A Guide to Writing Properties of Pure
  Functions", TFP 2019 (LNCS 12053), and the rjmh/how-to-specify-it repo.
- Trail of Bits skills, property-based-testing (property catalog, review
  severities, failure classification).
- Hypothesis documentation: strategies, `@example`, settings profiles,
  health checks, statistics, stateful testing.
- fast-check documentation: commands, `modelRun`, scheduler, statistics,
  replay with seed and path.
- Scott Wlaschin, "Choosing properties for property-based testing".
