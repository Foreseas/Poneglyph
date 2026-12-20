---
name: write-interface-microcopy
description: "use this when you write or review short interface texts such as button labels, form labels and hints, placeholders, tooltips, confirmation dialogs, empty states, onboarding tips and success messages: clear verbs, consistent terms, short length, localisation and accessibility. Not for error messages or marketing copy."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "writing, microcopy, ux-writing, buttons, forms, interface-text"
  example-task: "Rewrite the button labels and form hints of a newsletter sign-up and account settings page."
---
# Write interface microcopy

## When to use / not
- Use for short texts inside a product.
- Not for error messages (see write-error-messages) or landing pages (write-landing-page-copy).

## Rules
1. **Buttons say what happens**: verb + object ("Save changes", "Send invite"), not "OK" or "Submit".
2. **Labels above fields**, always visible; placeholders are examples, not labels.
3. **Hints** only when needed; show format examples ("DD.MM.YYYY").
4. **Confirmations** for destructive actions name the object and consequence ("Delete 'Q3 report'? This cannot be undone."); button repeats the verb ("Delete"), avoid Yes/No.
5. **Success messages** confirm what happened and next step if any.
6. **Empty states**: what will appear here and how to start.
7. **Consistent terms** for the same action across the product (a glossary helps).
8. **Short**: cut filler; front-load key words.
9. **Tone** fits the moment: friendly for welcome, neutral for settings, calm for problems.
10. **Localisation**: allow ~30 % more space for translations; avoid idioms.
11. **Accessibility**: prefer visible rendered text labels next to icons where space permits; for icon-only buttons, supply an accessible name via `aria-label` (note `aria-label` is read by assistive tech, not visibly rendered), and avoid instructions based solely on colour or position ("click the green button on the right").

## Pitfalls
- Clever wording that confuses.
- Different words for the same action ("Sign in" vs "Log in").

Background, result format, failure cases and sources: [references/background.md](references/background.md).
