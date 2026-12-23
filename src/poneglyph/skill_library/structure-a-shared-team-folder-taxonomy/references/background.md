# Structure a shared team folder taxonomy: background

## Notes
ISO 15489 records-management principles emphasize function-based classification over ad-hoc personal folders; keeping the hierarchy flat (3–4 levels) and prefixing top-level folders with two-digit numbers is a practical design convention for predictable cross-OS sorting.

## Result format
A 3-level folder tree, a role-to-folder permission matrix, a short root README with naming rules, and an archive cadence.

## Failure cases
- Legacy tools or scripts break when folder paths change—map dependencies and migrate during a quiet window.
- Users keep saving files to the root directory—set root permissions to read-only for non-admins and verify with a non-admin test account that inherited subfolder write permissions and restricted-folder denials work as intended before rollout.
- Sync clients choke on special characters—forbid `/ \ : * ? " < > |` in folder names.

## Sources (checked 2026-12-23)
- ISO 15489-1 Records Management Overview: https://www.iso.org/standard/62542.html
- Microsoft SharePoint Information Architecture Guidance: https://learn.microsoft.com/en-us/sharepoint/information-architecture-modern-experience
- Google Workspace Shared Drives Best Practices: https://support.google.com/a/users/answer/9310351
