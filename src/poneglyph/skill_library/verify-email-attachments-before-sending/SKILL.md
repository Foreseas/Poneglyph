---
name: verify-email-attachments-before-sending
description: "use this when an important email must go out with attachments such as a CV, contract, invoice or report, especially when sent by a script, an assistant or an agent: checking the right file version by name, size and checksum, attaching via upload instead of pasted encodings, sending a test, and confirming exact text when resuming a send. Not for newsletters."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "office, email, attachments, verification, checklist, automation"
  example-task: "Send an application email with a PDF CV through an automated assistant and make sure the right file arrives."
---
# Verify email attachments before sending

## When to use / not
- Use for one-off important emails with files.
- Not for bulk mailings.

## Checklist
1. **Right file**: compare file name, date, size and a checksum (e.g. sha256) with the approved master copy.
2. **Open it once**: page count, name and date inside the document, no comments or tracked changes left.
3. **Format**: PDF for documents that must look the same everywhere; check file size against the recipient's limit (often 10–25 MB).
4. **Attach as a real file** using the mail tool's upload/attachment function; avoid pasting base64 or large inline data, which can corrupt or bloat messages.
5. **Draft first**: create a draft, check recipients (To/CC/BCC), subject, greeting, attachment name and size in the draft view.
6. **Authorised test send**: obtain approval before sending any automated test email (even to yourself), then open and verify the received attachment.
7. **Resuming an uncertain send**: before retrying after a timeout or error, check the Sent folder first so you do not send duplicates; if not sent, restate the exact final text and exact file, never "same as before".
8. **After sending**: check the sent folder copy for attachment presence and size.

## Pitfalls
- Sending an old CV version with the same file name.
- Personal data in file metadata (author, comments).
- Agents re-generating text on retry, so the second mail differs from the approved one.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
