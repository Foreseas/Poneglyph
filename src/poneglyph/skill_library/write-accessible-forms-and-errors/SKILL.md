---
name: write-accessible-forms-and-errors
description: "Use this when building forms that work with screen readers, keyboards and autofill. Covers programmatic labels, grouping with fieldset/legend, autocomplete tokens, describing hints and errors with aria-describedby, aria-invalid, error summaries with focus, required fields, and not relying on placeholder."
metadata:
  version: "1.0.0"
  tags: "accessible-forms, form-validation, aria-describedby, autocomplete, a11y, error-messages, wcag"
  example-task: "Our signup form uses placeholders as labels and shows errors as red borders only. Make it accessible and autofill-friendly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write accessible forms and errors

## Decision table

| Situation | Do |
| --- | --- |
| Every input | visible <label for> (placeholder is not a label) |
| Hints and errors | element with id referenced by aria-describedby; aria-invalid=true when invalid |
| Submit with errors | error summary at top with links to fields, move focus to it |
| Personal data fields | autocomplete tokens (email, given-name, new-password, one-time-code) |

## Commands and code

```html
<label for="email">Email</label>
<input id="email" name="email" type="email" autocomplete="email" required
       aria-invalid="true" aria-describedby="email-hint email-err">
<p id="email-hint">We send the receipt here.</p>
<p id="email-err">Enter an email like name@example.com.</p>
<fieldset><legend>Plan</legend> ...radio buttons... </fieldset>
```

## Pitfalls

- Color-only error indication fails WCAG 1.4.1; add text and an icon.
- Validating on every keystroke and announcing errors is noisy; validate on blur or submit.
- Disabling paste in password or code fields breaks password managers.
- Custom inputs (date pickers) must remain operable by keyboard; a native input type=date is often good enough.
