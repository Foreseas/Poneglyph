---
name: build-floating-label-inputs
description: "Build or repair floating-label form inputs so the label stays readable and correctly placed through focus, typing, blur, prefilled and programmatic values, browser autofill, form reset, validation errors and reduced motion, while remaining a real accessible label. Use when a label overlaps a value, stays down after autofill, jumps on load, or a component library field (for example MUI TextField) misplaces its label. Gives the traps models usually miss: :placeholder-shown needs a placeholder, autofill without input events and the :autofill pseudo-class, number inputs reporting an empty value for bad input, date and select fields that always need the raised state, controlled values set without events, and contrast in both label states."
metadata:
  version: "1.0.2"
  tags: "floating-label, frontend, forms, accessibility, ui, placeholder-shown, autofill, badinput, prefers-reduced-motion, mui-textfield, accessible-label"
  requires: "code-reading, code-editing"
  example-task: "The field label overlaps a saved value after blur; fix its state and accessibility."
  resources: "references/state-matrix.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text; browser behaviour (:placeholder-shown, :autofill, validity.badInput) from general knowledge of MDN and WHATWG, not re-read in this pass"
  not-checked: "current browser support tables; behaviour of specific component library versions"
---

# Build floating-label inputs

Inputs: the component code (framework, controlled or uncontrolled), field
types used, how values arrive (typing, server prefill, restore, autofill,
reset), validation and help text, and the browsers to support. Output: the
state model, markup, styles, motion, and verified behaviour per state.

## Decision rules

- Keep a real `<label for>` (or a wrapping label); a placeholder is not a label. The floating effect is styling of that label.
- State: `raised = focused || hasValue || alwaysRaisedType`. Derive `hasValue` from the authoritative value (props for controlled, the element for uncontrolled); never from a second copy that drifts on reset or autofill.
- `0` and whitespace are values; do not trim them away for the label decision.
- CSS-only approach: `:placeholder-shown` works only when the input has a placeholder; use `placeholder=" "` and raise the label on `:focus` or `:not(:placeholder-shown)`.
- Autofill may set the value without firing input events. Handle `:autofill` (and `:-webkit-autofill` for older engines) in CSS, or detect it with an `animationstart` listener on an autofill keyframe; verify in a real browser.
- Number inputs report `value === ""` while the text is invalid (for example "1e"); check `input.validity.badInput` too, or the label drops over typed text.
- Date, time, and select fields always render content or a format hint: keep them raised.
- Programmatic updates (form libraries, restore, reset): re-derive state after the value changes; with component libraries, force the raised state when a value is set without events (for example MUI `slotProps.inputLabel.shrink` or `InputLabelProps.shrink`, depending on version).
- Reserve space so the raised label never covers text, the caret or the focus ring; keep error and help text linked with `aria-describedby` and `aria-invalid`.
- Contrast (WCAG 1.4.3) applies to the label in both positions; test at 200 percent zoom and with long translated labels.
- Motion: no transition on first paint (avoid the jump on load); wrap transitions in `@media (prefers-reduced-motion: no-preference)`.

## Method

1. Map states with [state matrix](references/state-matrix.md): empty, focused, typed, blurred with value, prefilled, autofilled, reset, invalid, disabled.
2. Implement the derived state from the authoritative value; add the type and autofill rules.
3. Style with reserved space; add motion after initial settle, respecting reduced motion.
4. Verify in real browsers: autofill a saved login, reset the form, type an invalid number, load with a server value, zoom to 200 percent, screen reader announces the label.

Background: [background](references/background.md).

## Boundaries

Overall form and page design: website design and UI interaction skills.
Done when every state in the matrix shows a readable, non-overlapping label
in the target browsers.
