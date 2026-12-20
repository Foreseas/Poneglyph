---
name: track-changes-and-merge-document-edits
description: "use this when collaborating on a Word, LibreOffice Writer or Google Docs document across multiple reviewers: turning on Track Changes or Suggesting mode, using comments instead of inline notes, naming versions cleanly, comparing two un-tracked copies, resolving edits systematically and cleaning metadata before final release. Not for git version control."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "office, track-changes, document-review, collaboration, versioning, word"
  example-task: "Combine feedback from three reviewers who edited separate copies of a contract draft."
---
# Track changes and merge document edits

## Steps
1. **Enable tracking before editing**: Word Review > Track Changes; Writer Edit > Track Changes > Record; Google Docs Suggesting mode.
2. **Comments for questions, edits for text**: never type "[TODO: check this]" directly into body text where it can survive into the final copy.
3. **One master copy** whenever possible; if files travel by email, use date and initials in the filename (`Proposal_2026-12-20_v03_AB.docx`), never "final_final2".
4. **Compare vs Combine separate copies**: use Word Review > Compare > **Combine** to merge tracked revisions from multiple reviewers into one file; use **Compare** when tracking was off — note that Compare shows only the net differences between two snapshots and cannot reconstruct every intermediate edit or who made it.
5. **Resolve in one pass**: review each change (Accept / Reject) and resolve every comment; leave unresolved points in a short summary list.
6. **Clean before external release**: accept all final changes, delete all comments, turn Track Changes off, and run Document Inspector (Word) to remove hidden revision history and author metadata.

## Pitfalls
- Sending a "final" file with Track Changes merely hidden ("No Markup") instead of accepted — recipients can switch back to "All Markup" and read deleted internal remarks.
- Two people editing offline without a designated owner to merge.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
