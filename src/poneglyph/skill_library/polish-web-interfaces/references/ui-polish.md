# UI Polish as Consistency Control

Interface polish is the control of small perceptual inconsistencies across geometry, motion, hierarchy, and state. Users rarely identify one defect; they experience the accumulation of mismatched details as friction. The durable technique is therefore not adding decoration but enforcing a small set of visual invariants throughout every state.

## Mechanism

Perception compares nearby elements. Nested corners look coherent when outer radius accounts for inner radius plus spacing. Icons feel aligned when optical weight and apparent center match adjacent text, even when geometric measurements differ. Elevation reads clearly when shadows communicate depth and borders communicate structure or state. Motion feels intentional when duration, distance, and easing reflect interaction frequency and hierarchy.

Reviewing all states—rest, hover, focus, active, loading, empty, error, and disabled—reveals discontinuities that a static happy-path screenshot hides. Slowing transitions during review makes abrupt paths, layout shifts, and competing animations easier to detect. These checks apply design principles at perceptual scale.

## Application rules

- Reuse spacing, radius, color, type, and motion tokens before introducing local values.
- Prefer interruptible transitions for interactive state changes and reserve staged sequences for infrequent entrances.
- Suppress first-paint animation for content that is already present, as in floating label input.
- Name transition properties explicitly and optimize only after observing a real rendering problem.
- Pair motion with static cues so meaning survives reduced motion, interruption, and low frame rates.
- For motion, transitions, and feedback patterns see the design-ui-interactions skill; for floating labels see build-floating-label-inputs.
- For adaptive layout see build-responsive-layouts; for measurable thresholds (contrast, target size, layout shift, line length) see polish audit.

## Failure modes

Local pixel fixes without shared invariants drift as the interface evolves. Excessive motion repeatedly taxes attention, while non-interruptible animation makes controls feel delayed. `transition: all`, speculative compositing hints, mixed icon styles, and decorative borders create side effects that are hard to reason about. Polish also fails when visual refinement masks missing semantics, weak focus treatment, unstable layout, or inaccessible state communication; correctness remains the boundary within which refinement operates.
