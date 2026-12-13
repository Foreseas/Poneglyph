# Adaptive Layout as Constraint Solving

Layouts that survive real use treat available space, text size, locale direction, safe insets, and input mode as living constraints—not as a fixed device sketch. Hierarchy is preserved when those constraints change; breakage appears when a design assumes one width, one language, or one text scale.

## Mechanism

Structure communicates through alignment, grouping, indentation, spacing, and progressive disclosure. Responsive decisions then key off available dimensions and size classes rather than device names or orientation labels. As text grows for accessibility, primary content keeps its relative priority even when wrapping or stacking changes; secondary chrome yields first. Safe areas and layout guides keep interactive and critical content reachable. Right-to-left, external displays, multitasking, and resizable windows are ordinary cases of the same constraint set, not late patches.

This pairs with purpose led interface: adaptation protects the purpose under changing conditions. It also pairs with floating label input-style first-paint discipline—settled layouts should not thrash into place when constraints are already known.

## Application rules

- Prefer grids and spacing systems that remain coherent across widths rather than one-off pixel packing.
- Reveal complexity in layers; keep the next action obvious without exposing every control at once.
- When Dynamic Type or localization expands text, preserve hierarchy and avoid fixed-height traps that clip content.
- Treat partially obscured content as intentional and symmetrical when it must peek, not as accidental clipping.
- Avoid changing layout mid-interaction unless the change is a clear response to an explicit user action.

## Failure modes

Device-named layouts fail on the next form factor. Ignoring safe areas, RTL, or large text produces clipped, unreachable, or reversed interfaces. Dense packing that looks fine at default size collapses under accessibility sizes. Inconsistent spacing and alignment make hierarchy unreadable. Sudden dynamic rearrangements while people are mid-task destroy spatial memory.
