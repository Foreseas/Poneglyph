# Write PowerShell scripts: background

## Notes
PowerShell is object-based, unlike text shells. Microsoft docs describe approved verbs and error handling.

## Result format
Script with parameters, error handling, comments, and test notes including -WhatIf run.

## Failure cases
- Script blocked: check execution policy.
- Unexpected string behaviour: remember objects.
- Access denied: run with required permissions.

## Sources (checked 2026-12-18)
- Microsoft Learn, PowerShell documentation (learn.microsoft.com/powershell)
- Microsoft Learn, about_Try_Catch_Finally, about_Preference_Variables (learn.microsoft.com/powershell/module/microsoft.powershell.core/about)
