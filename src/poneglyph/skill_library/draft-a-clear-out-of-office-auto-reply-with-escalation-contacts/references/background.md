# Draft a clear out-of-office auto-reply with escalation contacts: background

## Notes
RFC 3834 recommends suppressing auto-replies to mailing lists and rate-limiting replies per sender, though behavior varies across mail servers so loop prevention is not guaranteed; keeping external replies concise also limits data leaks.

## Result format
Configured auto-reply message(s) matching your client (separate internal/external in Outlook, or recipient-restricted in Gmail) with confirmed backup contacts, scheduled dates, and zero private travel leaks.

## Failure cases
- No single colleague covers all your work—list 2 clearly scoped backups ('For billing: billing@..., for Project X: Name <email>').
- Auto-reply triggers on automated newsletters—verify your mail server follows RFC 3834 (`Auto-Submitted` / `Precedence` / `List-*` headers) and restrict external replies if bulk-mail loops occur.
- Returned early or extended leave—update the return date promptly so senders have accurate expectations.

## Sources (checked 2026-12-23)
- IETF RFC 3834 Recommendations for Automatic Responses to Electronic Mail: https://datatracker.ietf.org/doc/html/rfc3834
- Microsoft Support — How to Set Up Out of Office Automatic Replies in Outlook: https://support.microsoft.com/en-us/outlook/mail/how-to-set-up-out-of-office-automatic-replies-in-outlook
- Google Workspace Gmail Out of Office Vacation Responder: https://support.google.com/mail/answer/25922
