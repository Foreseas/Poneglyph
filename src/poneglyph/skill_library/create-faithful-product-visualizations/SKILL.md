---
name: create-faithful-product-visualizations
description: "use this when you generate AI images that show real, buyable products (outfits, furniture, room setups, product bundles) and the picture must match what can actually be bought: choosing real products first, using their photos as references, prompting against invented logos, and checking every item side by side before sharing. Not for pure concept art."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "design, ai-images, product-visualization, image-generation, quality-check, mockup"
  example-task: "Make a preview image of a full outfit from four real products a shop sells."
---
# Create faithful product visualizations

## When to use / not
- Use when the image is a promise about real items.
- Not for free concept art, logos or illustrations.

## Steps
1. **Real products first**: pick concrete items (brand, model, colour, article number) and confirm you have permission or a valid licence to reuse any third-party reference photos; no image before the list exists.
2. **Reference images**: give the generator permitted product photos as references where supported; describe each item precisely (cut, colour, material, length).
3. **Name colours twice** for hard tones ("light grey, not white"; "olive green, not neon").
4. **Prompt exclusions**: "no extra logos, no patches, no invented brand marks, no text"; generators like to add well-known logos.
5. **Generate a few variants**, keep the most faithful one, not the prettiest.
6. **Side-by-side check per item**: crop each item from the image next to its product photo; compare cut, colour, logo, material, details (buttons, soles, collars). Write down every deviation.
7. **Fix or flag material mismatches before publication**: regenerate with a more precise prompt for any material product mismatch (colour, cut, brand/logo, key hardware) and never publish misleading visuals; disclose minor unavoidable deviations clearly next to the image.
8. **Label** the image as AI-generated and link the real products.

## Pitfalls
- Checking only the overall look; small swaps (wrong sole colour, extra logo) slip through.
- Choosing products from the generated image afterwards instead of the other way round.
- Product photos with odd lighting: look at several photos before assessing colour.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
