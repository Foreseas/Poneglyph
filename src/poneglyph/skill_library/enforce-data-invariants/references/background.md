# Enforce data invariants: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use after a bug caused by an invalid value, or when designing how untrusted
input enters a system. Inputs are the bad value and the harm it caused, the
path it travelled from creation to the harmful operation, and the type
facilities of the language. Produce the named invariant, the one place where
untrusted data becomes a trusted representation, the remaining guards with the
risk each covers, and a test per layer. If code cannot be executed, mark the
layer tests as unverified.

## Knowledge

A validator checks a property and throws away what it learned. A parser checks
the same property and returns a more precise value that carries it: a
non-empty list, a map with unique keys, an absolute existing directory, a
positive amount in cents. Code that accepts the precise type cannot receive the
bad value. If the boundary later stops checking, its return type changes and
callers break at compile or construction time instead of in production. A
validator's result can be ignored, so it is easy to forget; a function whose
only job is to raise an error and return nothing is a smell.

Shotgun parsing is the opposite: checks scattered through processing code,
hoping one of them catches each bad case. The program may act on part of an
input before discovering another part is invalid, leaving partial state that
must be rolled back, which is not always possible. Redundant "cannot happen"
branches also rot: when an earlier check changes, the later branch silently
becomes reachable.

Guards beyond the boundary still matter where the type does not reach:

- **Bypass paths.** Alternate constructors, deserializers that set fields
  directly, test fixtures and mocks, raw queries, foreign interfaces.
- **Irreversible effects.** Deleting, writing outside a directory, running
  git init, charging money. Assert the precondition at the point of effect.
- **Context dangers.** In test or dev mode, refuse dangerous effects outside a
  sandbox such as the temp directory.
- **Forensics.** Logging the value, working directory, and caller stack just
  before the effect does not prevent anything, but makes the next escape
  diagnosable.

Each extra layer must name a risk the boundary type cannot cover. The same
check copied into every function without a distinct risk is shotgun parsing
under a nicer name.

## Method

1. Name the invariant in domain terms, independent of code: the workspace path
   is non-empty, absolute, and an existing directory; keys are unique; an
   amount is positive.
2. Trace the bad value backward from the harmful operation to where it was
   created, listing every hop. Fix at the origin, not at the symptom.
3. Pick the boundary: the earliest point where data arrives from outside, such
   as a request, CLI argument, environment variable, file, database row,
   message, or test setup. Parse there into the most precise reasonable
   representation: a dedicated type, an immutable value with a smart
   constructor and no public raw constructor, or a schema library that returns
   typed output. Push the burden of proof up as far as possible but no
   further; refinements that only one branch needs are parsed when that branch
   is chosen.
4. Change downstream signatures to require the precise type and follow the
   breakages up the call chain until you reach the creation site or a place
   where the weaker form is genuinely allowed. Remove checks and impossible
   branches that the type now makes redundant.
5. Parse completely before acting. Start no side effect with a partly checked
   input; parse in several passes when later structure depends on earlier
   fields.
6. Map remaining risks and add one guard per risk: route bypass paths through
   the same smart constructor, assert preconditions at irreversible effects,
   add environment guards for test and dev contexts, and log context before
   the effect. Record each layer with [the layer map](layer-map.md).
7. Prove each layer on its own. Show the bad value cannot be turned into the
   precise type; bypass the boundary through the fixture or mock path and show
   the next guard rejects it; keep a regression test that reproduces the
   original bug and now fails safely.

## Boundaries and failure modes

Never coerce or default a bad value to keep going; "empty path means the
current directory" is exactly how such bugs do damage. Boundary errors should
name the field and the rule so the caller can fix the input; deeper guards
fail loudly instead of repairing data.

A smart constructor gives false confidence when fields stay public or mutable,
or when a deserializer or reflection can build the value without it. Without
a static type system the same shape still helps, but enforcement relies on
convention and tests, so put the check inside the constructor itself.
Duplicated, denormalized copies of the same data are a representable illegal
state; keep one source of truth or confine synchronization to one module.

Some invariants, such as numeric ranges or cross-field rules, are impractical
to encode in types; use an opaque type with a smart constructor, or at least a
documented assertion. Do not refactor a whole application to remove a single
impossible branch. Cheap authorization and size limits may run before full
parsing to avoid denial of service. Loading this skill does not authorize
running dangerous operations to reproduce a bug.

Completion means the invariant is named, one boundary produces a precise type
that downstream code requires, redundant checks are gone, every remaining
guard names its risk and has a test that passes with earlier layers bypassed,
and the original bug no longer reproduces.
