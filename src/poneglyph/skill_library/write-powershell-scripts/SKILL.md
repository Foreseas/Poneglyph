---
name: write-powershell-scripts
description: "use this when writing or debugging PowerShell scripts for Windows or cross-platform automation: cmdlet naming and pipeline objects, variables and case-insensitivity, parameters and validation, error handling with try/catch and ErrorAction, exit codes, quoting and paths with spaces, execution policy, and safe file operations. Not for bash scripts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "scripting, powershell, windows, automation, administration, shell"
  example-task: "Write a PowerShell script that archives log files older than 30 days."
---
# Write PowerShell scripts

## Steps
1. **Version**: Windows PowerShell 5.1 vs PowerShell 7+ (cross-platform); check `$PSVersionTable`.
2. **Objects, not text**: pipeline passes objects; filter with `Where-Object`, select `Select-Object`, sort `Sort-Object`.
3. **Variables** are case-insensitive; avoid reusing names differing only by case. Automatic variables like `$_`.
4. **Parameters**:
   ```powershell
   param([Parameter(Mandatory)][string]$Path, [int]$Days = 30)
   ```
   add validation attributes (`[ValidateScript({Test-Path $_})]`).
5. **Errors**: `-ErrorAction Stop` makes non-terminating errors catchable; `try/catch/finally`; `$ErrorActionPreference = 'Stop'` at top.
6. **Exit codes**: `exit 1` for failures; native commands set `$LASTEXITCODE`.
7. **Paths**: quote paths with spaces; use `Join-Path`; `-LiteralPath` for names with wildcards.
8. **Safety**: guard every mutation with `[CmdletBinding(SupportsShouldProcess)]` and `if ($PSCmdlet.ShouldProcess($Target, 'Remove old log')) { Remove-Item -LiteralPath $Target }`, and test with `-WhatIf` to verify the target remains unchanged.
9. **Execution policy**: scripts may be blocked; use signed scripts or organisation policy.
10. **Logging**: `Write-Verbose`, transcripts.

## Pitfalls
- Comparing with `=` instead of `-eq`.
- `foreach` vs `ForEach-Object` performance.
- Encoding differences (5.1 defaults).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
