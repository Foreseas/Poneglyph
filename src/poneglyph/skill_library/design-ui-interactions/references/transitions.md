# Element-Then-Verb Transition Selection

When choosing a UI transition, match the *visible element* first (modal, tooltip, badge, tabs, field label…), then the *verb* (open, close, swap, reveal, hover). Prefer the lower-overhead surface when two recipes fit; when no recipe fits, use a restrained transition consistent with the product.

## Mechanism

Selection is a two-key lookup: surface identity, then interaction verb. A trigger with a growing anchored surface is a different recipe from a centered modal even if both “open.” A text change in place is a swap, not a page slide. Tie-break toward the lighter effect (e.g. anchored dropdown over modal, card resize over full panel) unless the design explicitly needs the heavier one.

Timing and easing still come from usage-matched tokens (usage matched motion); this technique only decides *which* motion story to tell. Orchestration details (reflow before replay, close-class cleanup, reduced-motion) travel with the chosen story as application rules, not as a separate catalog.

## Application rules

- Name the on-screen element before naming the animation library or duration.
- Apply the verb second: open vs close often need asymmetric durations/easings from the token scale.
- If two fits remain, pick the lower-overhead surface unless product intent clearly requires the heavier one.
- If no clear match exists, choose a simple transition that preserves the interaction meaning.
- Preserve prefers-reduced-motion on the chosen recipe.
- Animate the meaningful inner nodes, not a generic outer shell, when the shell is shared layout.
- Clean up completed or cancelled motion and verify rapid reversals. Prefer explicit animation APIs over forced layout reads or fixed cleanup timers.
- Avoid `transition: all`; enumerate the properties the verb actually changes.
- Do not animate first paint when the element is already in its settled end state (ties to floating label input).

## Failure modes

- **Verb-first guessing:** picking “fade” or “slide” from habit without identifying the element—wrong origin, wrong weight, wrong a11y story.
- **Overhead inflation:** using a modal celebration where an icon swap or check animation would do.
- **Silent mismatch:** forcing a recipe whose motion implies a different interaction.
- **Orchestration skips:** no reflow → animation does not replay; no close cleanup → next open jumps; no reduced-motion → fails audits.
- **Container focus:** animating the outer box while siblings reflow—jank and incorrect transform origins.
- **Settled-state animation:** already-open panels or already-raised labels animate on mount and feel broken.
