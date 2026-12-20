# Verify email attachments before sending: background

## Notes
Checksums make 'is this the approved file?' a yes/no question. Draft-then-send creates a reviewable checkpoint before the irreversible step.

## Result format
A send checklist with filled values (file, size, sha256, recipients, subject), draft link or ID, and post-send confirmation.

## Failure cases
- Attachment too large: share via a link with access control.
- Checksum mismatch: stop and find the approved version.
- Bounce: check address and size limit before resending.

## Sources (checked 2026-12-17)
- Gmail Help, attachment size limits (support.google.com/mail)
- Microsoft Support, Outlook attachment size limits (support.microsoft.com)
- General operational and practitioner experience
