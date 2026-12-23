---
name: announce-dynamic-content-with-live-regions
description: "Use this when status messages, toasts, search result counts, chat messages or form save confirmations are not announced to screen reader users. Covers aria-live polite vs assertive, role=status and role=alert, inserting the region before updating it, debouncing announcements, and not moving focus."
metadata:
  version: "1.0.1"
  tags: "aria-live, live-regions, screen-reader, toast, role-status, accessibility, a11y"
  example-task: "Our 'Saved' toast and the '24 results' count after filtering are silent for screen reader users. Announce them properly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Announce dynamic content with live regions

## Decision table

| Situation | Do |
| --- | --- |
| Non-urgent status (saved, result count) | role=status (aria-live=polite) |
| Urgent errors that need immediate attention | role=alert (assertive), sparingly |
| Region must exist in DOM before content changes | render empty container on load, then set text |
| Rapid updates (typing filters) | debounce announcements, announce final count only |

## Commands and code

```html
<div id="status" role="status" class="visually-hidden"></div>
<script>
function announce(msg) {
  const el = document.getElementById('status');
  el.textContent = '';
  setTimeout(() => { el.textContent = msg; }, 50);  // re-announce same text
}
</script>
```

## Pitfalls

- Adding a live region together with its content often announces nothing; the container must be present first.
- Toasts that vanish after a few seconds can fail WCAG 2.2.1 Timing Adjustable: users must be able to turn off, adjust or extend the limit, and a close button alone extends nothing. Keeping the message in a persistent status area avoids the time limit.
- display:none regions are not announced; use a visually-hidden class.
- assertive interrupts the user; overuse makes the app unusable with a screen reader.
