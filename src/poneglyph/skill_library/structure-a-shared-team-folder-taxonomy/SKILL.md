---
name: structure-a-shared-team-folder-taxonomy
description: "use this when designing or reorganizing a shared Google Drive, SharePoint, or NAS folder hierarchy for a team so files are easy to find and permissions stay clean. Not for personal desktop cleanup or automated enterprise records-retention compliance."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, file-management, taxonomy, collaboration, sharepoint"
  example-task: "Design a 3-level shared drive folder structure for a 15-person operations team with clear permission boundaries."
---
# Structure a shared team folder taxonomy

## When to use / not
- Setting up a new shared drive or untangling a cluttered team repository where people cannot find current files.
- Regulated legal-hold archives or automated document-management systems with mandatory metadata schemas.

## Steps
1. Audit the top-level folders currently in use and group active work into 5 to 8 mutually exclusive domains (for example, 01-Admin, 02-Clients, 03-Projects, 04-Templates, 99-Archive).
2. Limit folder depth to 3–4 levels AND verify the longest FULL synced local path (sync root + nested folders + filename) stays under OS/client path limits (e.g., Windows 260-character limit—shallow folder count alone does not guarantee safe path length if folder names are long).
3. Align permission boundaries with top-level folders by role group (not per-person nested overrides), and verify inherited read, write, and denied-access behavior using dedicated test accounts BEFORE migrating real files.
4. Create a clear separation between active working files, approved read-only templates, and dated archive folders.
5. Publish a one-page `_README-Filing-Rules.txt` in the root documenting naming conventions, where drafts live, and how completed projects move to Archive.
6. Schedule a 15-minute quarterly hygiene sweep to move finished folders into Archive and revoke stale external share links.

## Pitfalls
- Creating folders by employee name instead of function—when someone leaves, their files become orphaned.
- Breaking permission inheritance on dozens of deeply nested subfolders, making access audits impossible.
- Duplicating the same document across multiple folders instead of storing one canonical file and linking to it.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
