---
name: apply-playful-illustrative-ui-style
description: "use this when a product should feel playful, friendly or illustrative: rounded chunky shapes, bright palettes, mascots and illustrations, springy micro-animations, claymorphism, for consumer, learning, kids or onboarding experiences. Covers tokens, bright-color contrast traps, alt text for illustrations and reduced-motion handling. Not for raw high-attitude looks, nostalgia or premium restraint (sibling styles: brutalism, retro, luxury)."
metadata:
  version: "1.0.1"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  variant-family: "ui-visual-style"
  variant: "playful"
  resources: "references/background.md"
  tags: "ui-visual-style, variant-playful, playful-ui, illustrative-design, claymorphism, friendly-ui, micro-animations"
  example-task: "Design an onboarding flow for a language-learning app with a mascot, bright colors and bouncy feedback that respects reduced motion."
---

# Apply the playful illustrative UI style
## When to use / not

Use for consumer apps, learning and kids products, community tools, onboarding and empty states, games-adjacent UI. Siblings: loud raw attitude -> apply-brutalist-ui-style; pixel or era looks -> a retro style; premium restraint -> a luxury style; serious finance or health tools -> a minimal/Swiss style.

## Tokens

| Token | Value |
| --- | --- |
| Radius | 16-28px cards, pill buttons (9999px), 12px inputs |
| Type | Rounded or humanist sans, 600-800 headings, body 16-18px at 400-500 |
| Color | 3-4 bright brand colors plus a deep ink color (e.g. #1f2937) for text |
| Shadow | Soft and colored, e.g. 0 6px 0 #c2410c under an orange button (chunky "clay") or 0 10px 24px rgb(0 0 0 / .12) |
| Motion | 150-300ms, spring-like ease cubic-bezier(.34,1.56,.64,1) for small elements only |
| Spacing | 8px base, generous: 16, 24, 32, 48 |

## Bright colors and contrast

- White text on bright fills often fails: white on #ff9f1c is 2.05:1, white on #3b82f6 is 3.68:1 (both fail 4.5:1 for normal text). Use dark ink on bright fills (#1f2937 on #ffc94d is 9.6:1) or darken the fill.
- Large display text (24px, or 18.66px bold) needs 3:1; buttons labels are usually normal text.
- Do not encode answers only by green/red (SC 1.4.1): add icons and words ("Correct", "Try again").

## Illustrations and mascots

- Decorative illustrations: alt="" (or CSS background); informative ones (instructions, diagrams): short alt describing the meaning, not the drawing style.
- Text inside illustrations must also exist as real text.
- Animated mascots or Lottie files: lazy-load, provide a static first frame, no autoplay longer than 5 seconds without pause (SC 2.2.2).

## Motion

```css
.pop { transition: transform .25s cubic-bezier(.34,1.56,.64,1); }
.pop:active { transform: scale(.96); }
@media (prefers-reduced-motion: reduce) {
  .pop, .confetti, .parallax { transition: none; animation: none; transform: none; }
}
```

Reduced motion means removing movement (bounce, parallax, zoom), not all feedback: keep color or opacity changes. Nothing flashes more than 3 times per second (SC 2.3.1); confetti is short and non-blocking. WCAG 2.2 SC 2.3.3 (AAA) asks that motion triggered by interaction can be disabled.

## Anti-patterns

Jokes in error messages about money or data loss; every element animated; illegible display fonts in body text; mascots covering focus or content; playful copy that hides the actual instruction.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
