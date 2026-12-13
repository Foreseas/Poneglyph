# Navigation Presentation Semantics

Every transition answers what the destination is relative to here, whether return is still meaningful, and what back should do afterward. Presentation choice—push, replace, modal, sheet, overlay—is part of that meaning, not decoration.

## Mechanism

Push deepens a stack the user may climb back; replace moves forward when returning would revive an obsolete world (finished onboarding, completed purchase, signed-out wall). Modals host self-contained tasks with their own cancel/done; sheets host short interruptions that dismiss by drag; overlays float confirmation or lightbox above a still-visible context; system sheets and menus handle share, pickers, and item actions better than rebuilt routes.

One-way doors leave the stack: after an irreversible flow completes, back must not re-enter the old state, while preserving the user's place when auth or paywall was demanded by a local action. Back is blocked only for brief irreversible in-flight work or unsaved modal edits that need confirmation; trapping back inside funnels is usually a defect. Tabs are peers with independent stacks; full-attention flows live above them.

This is navigation's counterpart to element verb transitions: the verb is open/close/replace, the element is the presentation surface. Feedback about blocked back or failed dismiss belongs with multimodal interface feedback.

## Application rules

- Name the presentation before implementing chrome: push, replace, modal, sheet, overlay, or system controller.
- Prefer system or platform-native presentations for short interruptions and destructive confirms.
- Keep one-way completions on replace/guarded routes; keep action-triggered auth/paywall dismissible back onto the triggering place when unlocked.
- Let transient in-screen state consume the first back, then leave; avoid inventing traps.
- Study reference flows for grammar (what each step *is*), not only for pixels (reference first screen design).

## Failure modes

Using a sheet for a multi-step task that needed a modal stack, or a full-screen route for a tiny picker, mismatches meaning and recovery. Replace that dumps users on home after a local unlock loses place. Allowing back into login or an unfinished onboarding after completion feels broken. Blocking back without visible progress or save prompts, or animating tab switches like pushes, trains the wrong spatial model.
