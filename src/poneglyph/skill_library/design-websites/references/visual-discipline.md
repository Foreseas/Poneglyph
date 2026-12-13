# Anti-Template Visual Discipline

Generic generative defaults—gradient CTAs, glass everywhere, mixed radii, emoji chrome—read as template within seconds. Discipline is a small set of locked invariants that make an app look intentional rather than assembled.

## Mechanism

A coherent product spends one accent where money and state matter and lets neutrals carry the rest. Corner radii follow one stated scale. Greys stay in one temperature family. Iconography stays in one symbol system optically matched to type (icon label alignment). Labels for the same intent use one phrasing. Emphasis stays inside the typeface family. Full state cycles—loading shaped like content, empty that teaches the next action, specific inline errors—are part of the design, not leftovers.

These invariants come from the product and its references (reference first screen design), not from unprompted model priors. Overrides exist when brand explicitly needs an exception and can name why; without that reason, novelty usually signals slop. Consistency control in ui polish is the broader frame; this pattern names the template failure mode specifically.

## Application rules

- Lock accent count, radius scale, and grey family before shipping a second screen.
- Prefer platform symbols over emoji in chrome; keep emoji in content only when voice truly warrants it.
- Ship empty, loading, error, and long-content states with the same skeleton as success.
- Prefer semantic/system colors across light and dark rather than one-off hex pairs that drift per screen.
- Treat a failed invariant count (extra accents, rogue radii, chrome emoji) as a concrete defect to fix.

## Failure modes

Different accent hues per screen, mixed warm/cool greys, and unbound corner radii make the UI feel patched together. Happy-path-only screens collapse under empty and error reality. Gradient/glow defaults and emoji toolbars telegraph template origin. Rebuilding native switches and pickers with slightly wrong timing also reads as fake even when colors are locked.
