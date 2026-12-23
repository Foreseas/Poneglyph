---
name: manage-focus-in-dialogs-and-spa-navigation
description: "Use this when keyboard or screen-reader users get lost when modals open, content changes, or single-page app routes change. Covers native <dialog> with showModal, focus trapping, returning focus, inert, route-change focus and announcements, and skip links."
metadata:
  version: "1.0.1"
  tags: "focus-management, modal-dialog, inert, spa-navigation, keyboard-accessibility, a11y, skip-link"
  example-task: "When our modal opens, Tab moves behind it; after closing, focus jumps to the top. SPA route changes are not announced. Fix focus handling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Manage focus in dialogs and spa navigation

## Decision table

| Situation | Do |
| --- | --- |
| Modal | native <dialog>.showModal() (focus trap, Escape, inert background built in) |
| Custom modal | set inert on the rest of the page, move focus into dialog, restore focus to opener on close |
| SPA route change | move focus to the new page's h1 (tabindex=-1) or a wrapper, and update document.title |
| Long nav before content | skip link to main |

## Commands and code

```javascript
const opener = document.activeElement;
dialog.showModal();
(dialog.querySelector('[autofocus]') ?? dialog.querySelector('button'))?.focus();  // not needed after showModal(), which focuses itself
dialog.addEventListener('close', () => opener?.focus(), { once: true });
// route change:
document.title = `${pageTitle} - Acme`;
const h1 = document.querySelector('main h1'); h1.setAttribute('tabindex', '-1'); h1.focus();
```

## Pitfalls

- Focus traps built with keydown handlers miss screen reader virtual cursors; inert or showModal actually hides the background.
- Restoring focus to an element that was removed fails silently; pick a sensible fallback.
- Do not move focus on every small update; use live regions for status messages.
- outline: none without a visible replacement removes the focus indicator (WCAG 2.4.7).
