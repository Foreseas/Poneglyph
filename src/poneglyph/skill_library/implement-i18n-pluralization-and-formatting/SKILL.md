---
name: implement-i18n-pluralization-and-formatting
description: "Use this when localizing an app's UI text, numbers, dates and currencies. Covers ICU MessageFormat plural and select rules (languages with many plural forms), never concatenating translated fragments, Intl APIs for formatting, locale negotiation, RTL layout, and pseudo-localization testing."
metadata:
  version: "1.0.1"
  tags: "i18n, localization, icu-messageformat, pluralization, intl, rtl, l10n"
  example-task: "Our app builds messages like count + ' item' + (count > 1 ? 's' : '') and formats prices with toFixed(2). Localize properly for German, Polish and Arabic."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Implement i18n pluralization and formatting

## Decision table

| Situation | Do |
| --- | --- |
| Counts in messages | ICU plural with categories (one, few, many, other) from CLDR, not n > 1 |
| Sentences with variables | whole-sentence messages with placeholders; never concatenate fragments |
| Numbers, dates, currency | Intl.NumberFormat / DateTimeFormat (or ICU in the backend) with the user's locale |
| RTL languages | dir="rtl" on html, CSS logical properties (margin-inline-start) |

## Commands and code

```javascript
// message: '{count, plural, one {# item} few {# items} many {# items} other {# items}}'
new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(1234.5)  // '1.234,50 €'
new Intl.PluralRules('pl').select(5)   // 'many'
new Intl.DateTimeFormat('ar-EG', { dateStyle: 'medium' }).format(d)
// pseudo-locale test: wrap and lengthen strings to find hardcoded text and overflow
```

## Pitfalls

- English has two plural forms; Polish, Russian and Arabic have up to six; the 'other' category is always required.
- Currency is not a locale property; store the currency with the amount.
- Translated strings are often 30-40% longer; avoid fixed-width buttons.
- Sorting needs Intl.Collator; the default sort compares UTF-16 code units, which is not linguistic order.
