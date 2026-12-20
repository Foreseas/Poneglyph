---
name: write-error-messages
description: "use this when you write or review user-facing error and warning messages in web apps, sites or forms: saying what happened, why and how to fix it in plain words, placing messages next to the problem, avoiding blame and codes, and preserving safe user input. Not for empty states or general microcopy (write-interface-microcopy), logging or API error formats."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "writing, ux-writing, error-messages, forms, microcopy, usability"
  example-task: "Rewrite the message 'Error 422: invalid input' on a sign-up form."
---
# Write error messages

## When to use / not
- Use for messages people read in an interface.
- Not for API error responses or logs (see the API and logging skills) or CLI output (design-cli-tool-interfaces).

## A good message answers
1. **What happened** in plain words ("We couldn't save your changes").
2. **Why**, if known and useful ("The connection was lost").
3. **What to do now**: a concrete action or button ("Try again" / "Check the card number").

## Rules
- Specific beats generic: "Password needs at least 12 characters" not "Invalid password".
- No blame ("You entered wrong data") and no humour on serious errors.
- Put inline field errors next to the field, after the user leaves it or on submit, not while typing.
- Preserve safe user inputs (name, email, selections) after a validation error instead of clearing the form, while intentionally clearing passwords and sensitive payment fields (e.g. CVV/card secrets).
- Error codes only as secondary info for support, not as the message.
- Do not use colour alone; add an icon and text; connect messages to fields for screen readers (`aria-describedby`).
- Prevent errors first: hints, examples, sensible formats (accept spaces in phone numbers).
- Route non-error empty states to `write-interface-microcopy`.

## Pitfalls
- Security messages that reveal too much ("this email does not exist") enable account enumeration; use neutral wording for login and reset.
- All-caps and exclamation marks feel like shouting.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
