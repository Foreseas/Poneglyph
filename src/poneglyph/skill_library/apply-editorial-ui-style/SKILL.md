---
name: apply-editorial-ui-style
description: "use this when reading content should look editorial or magazine-like: long-form articles, essays, case studies, newsletters on the web, publication homepages with strong serif typography, comfortable measure, figures, pull quotes and drop caps. Covers type and grid tokens, text-wrap, drop-cap support, pull-quote and reading-order accessibility. Not for app UIs, tools or analytics (sibling styles: Material 3, minimal Swiss, data-dense dashboard)."
metadata:
  version: "1.0.1"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  variant-family: "ui-visual-style"
  variant: "editorial"
  resources: "references/background.md"
  tags: "ui-visual-style, variant-editorial, editorial-design, magazine-layout, long-form-reading, typography"
  example-task: "Lay out a long-form case study with a serif reading column, figures, a pull quote and a drop cap that work for screen readers."
---

# Apply the editorial UI style
## When to use / not

Use where reading is the job: articles, essays, reports on the web, publication fronts, case studies. Siblings: product UI -> a Material 3 style; rational corporate pages -> a minimal/Swiss style; premium brand storytelling -> a luxury style.

## Tokens

| Token | Value |
| --- | --- |
| Measure | 45-75 characters per line, aim near 66: max-width: 65ch on the text column |
| Body | Serif text face 18-21px, line-height 1.5-1.65, weight 400; paragraph spacing = one line or first-line indent, not both |
| Display | High-contrast serif or condensed sans 40-80px, line-height 1.05-1.15, tighter tracking |
| Grid | 12 columns: text in columns 3-9, notes or captions in 10-12, figures may break out to full bleed |
| Color | Ink #1a1a1a on paper #fdfcf8; one section color; links underlined |

## Typography rules

1. Headings: text-wrap: balance (Baseline 2024) for even lines; body: text-wrap: pretty where supported (progressive enhancement).
2. Hyphenation: hyphens: auto only works with a correct lang attribute; keep it off for headings.
3. Numerals: oldstyle-nums in prose, lining tabular-nums in tables.
4. Use real quotation marks and dashes; set hanging-punctuation only as enhancement (Safari only).

## Drop caps and pull quotes

```css
.article > p:first-of-type::first-letter { float: left; font-size: 3.2em; line-height: .9; padding: .05em .08em 0 0; }
@supports (initial-letter: 3) or (-webkit-initial-letter: 3) {
  .article > p:first-of-type::first-letter { float: none; padding: 0 .1em 0 0;
    -webkit-initial-letter: 3; initial-letter: 3; } }
```

- initial-letter is not Baseline (limited availability): keep the float fallback.
- Make the drop cap with ::first-letter, never a separate span or image of the letter, so the word is read whole.
- A pull quote repeats body text: mark the decorative copy aria-hidden="true" (or place it so it is not read twice), and keep it out of the heading outline.

## Structure

article > header (h1, standfirst, byline, <time datetime>), figures with <figure>/<figcaption>, footnotes linked both ways, one h1, headings in order (SC 1.3.1), reading order equals DOM order even in multi-column layouts. Avoid CSS multi-column for long web text: readers would scroll up and down.

## Anti-patterns

Justified text without hyphenation (rivers); light gray body text; 100+ character lines on desktop; scroll-jacking or parallax on text; ads or newsletter modals interrupting the first screen of reading.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
