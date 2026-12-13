# Build floating-label inputs: background

Longer explanation kept from the previous version of this skill (1.0.1). The SKILL.md rules take precedence where they differ.

Inputs are the field component, its framework or DOM model, the value ownership
model, and the surrounding form's design. Produce a component change that preserves
label identity and value readability, with a small state-based verification report.
Use this skill when floating labels are requested or already present.

## Knowledge

Derive label position from one invariant:

```text
raised = focused || hasValue
```

Focus creates space before typing; a value keeps that space after blur. Maintaining
a separate visual flag creates disagreement with the actual input. Focus alone
lets the label fall over a nonempty value.

Initial state and later transitions differ. A prefilled or restored field should
start raised without an entrance animation. Reduced-motion settings change how a
transition is displayed, never whether the label reaches the correct position.

## Method

1. Preserve a real label associated with the input using matching identifiers or
   native label nesting. Placeholder text is not a replacement for the label.
2. Identify the authoritative value. For controlled components, derive presence
   from the provided value; for uncontrolled components, use the actual control.
   Do not let a second copied value drift from browser edits or form resets.
3. Drive position, spacing, and motion from the derived state. Define presence for
   the field type; `0` is a value, and text containing spaces should not cause a
   label to overlap visible content merely because it trims to an empty string.
4. Handle initial values, programmatic updates, restoration, and autofill through
   the platform and framework's actual behavior. Verify browser autofill in a
   browser where available rather than assuming typing events cover it.
5. Keep required, invalid, help, and error relationships intact. Reserve enough
   room for the raised label without obscuring the entered text or focus indicator.
6. Add motion only after the initial settled state. Respect reduced motion and
   verify that state remains clear with animation disabled.

For concrete transitions and expected outcomes, use the
[state matrix](state-matrix.md). If browser tools are unavailable, report
which states were reviewed in code and which remain unverified.

## Boundaries and failure modes

Do not apply text-input placeholder tricks to controls whose native appearance or
value behavior differs without checking that behavior. Label clicks should focus
the associated control. Error text must remain associated and visible; color or
motion alone should not carry the error meaning. Keep the surrounding form's
design and validation behavior unless the requested fix requires a change.
