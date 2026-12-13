# Floating-label state matrix

| Situation | Label position | Verification |
| --- | --- | --- |
| Initially empty and blurred | Resting | Label remains identifiable and clickable. |
| Empty and focused | Raised | Space exists before typing begins. |
| Nonempty and focused | Raised | Input text and label do not overlap. |
| Nonempty after blur | Raised | Leaving the field does not obscure its value. |
| Cleared while focused | Raised | Focus still reserves the typing area. |
| Cleared and blurred | Resting | Position follows the empty control. |
| Prefilled on first render | Raised immediately | No misleading entrance animation. |
| Browser restores or autofills a value | Raised | State follows the actual value even without normal typing events. |
| Programmatic value change or form reset | Derived from new value and focus | No stale copied value controls the label. |
| Reduced motion enabled | Same final position | Transition is instant or suitably reduced. |

Also check keyboard focus, clicking the label, help/error associations, and long
localized labels. A screenshot verifies a settled appearance; it cannot establish
that autofill, reset, or focus transitions behave correctly.
