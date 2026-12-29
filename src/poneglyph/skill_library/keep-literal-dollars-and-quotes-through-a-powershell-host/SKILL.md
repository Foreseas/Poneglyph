---
name: keep-literal-dollars-and-quotes-through-a-powershell-host
description: "use this when a PowerShell command on Windows, often through a remote or automated shell, expands dollar signs or breaks quotes in an inline command such as python -c, for example when JSON keys like $path turn into empty strings, when escaped quotes fail, or when && is rejected in Windows PowerShell 5.1. Covers single-quoted strings, backtick escaping, here-strings, script files and $LASTEXITCODE (PowerShell expandiert Variablen, Anführungszeichen, Remote-Shell)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: Microsoft Learn pages about_Quoting_Rules, about_Pipeline_Chain_Operators, about_Automatic_Variables ($LASTEXITCODE) and cmd."
  not-checked: "the PowerShell example was not executed; behaviour of specific remote wrappers and native argument passing modes was not checked"
  resources: "references/background.md"
  tags: "windows, powershell, python, quoting, remote-shell, debugging"
  example-task: "Write a JSON file containing keys that start with a dollar sign on a Windows machine through PowerShell without losing the dollar signs."
---
# Keep literal dollars and quotes through a PowerShell host

## When to use / not
- Use when a command sent to a Windows machine behaves as if `$name` vanished, or a quote ended the string too early.
- Use when a JSON or config file written by `python -c` suddenly has empty keys, or a tool reports invalid JSON afterwards.
- Not for untrusted input passed to batch files through cmd; pass such input another way.
- Not for Linux or macOS shells such as bash, whose quoting rules differ.
- Never assume a command ran as written; read back the file or output it produced.

## Steps
1. **Identify the shell and version:** read `$PSVersionTable.PSVersion`. Behaviour differs between Windows PowerShell 5.1 and PowerShell 7 and later. A remote wrapper may add its own quoting layer.
2. **Prefer a script file for non-trivial code:** put the code in a `.py` file and run `python ./make.py`. The interpreter reads the file directly. The path and any arguments on the command line are still parsed by PowerShell and still need correct quoting.
3. **Keep literal text in single quotes:** a single-quoted PowerShell string is verbatim, so `'$path'` stays `$path`. Write a literal single quote inside it as `''`. For several lines use a single-quoted here-string (`@'` ... `'@`), with each marker's line break respected.
4. **Escape correctly in double quotes:** PowerShell's escape character is the backtick `` ` ``, not the backslash. Use it before `$` or before an embedded double quote.
5. **Minimize quotes passed to native programs:** PowerShell interprets the string and strips the outer quotes before passing it on, and how embedded quotes arrive depends on the version. Avoid them or generate the characters in code, for example ``chr(36)`` and `chr(34)`.
6. **Chain commands by version:** `&&` and `||` are pipeline chain operators starting with PowerShell 7. In Windows PowerShell 5.1, run the next command only after checking that the previous one succeeded.
7. **Read the exit code where the process ran:** in PowerShell, read `$LASTEXITCODE` right after the native program. Only if you deliberately run inside cmd and need run-time expansion, use `cmd /v:on` with `!ERRORLEVEL!`, and single-quote that string in PowerShell.
8. **Verify:** read back the file or output and check that keys such as `$path` survived. Then run the consumer of the file and check its exit code.

## Example
```powershell
Write-Output '$path'      # prints $path
Write-Output "`$path"     # prints $path

@'
import json, sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps({"$path": "src"}), encoding="utf-8")
'@ | Set-Content -Path .\make.py -Encoding ascii

python .\make.py '.\out.json'
if ($LASTEXITCODE -ne 0) { throw "make.py failed: $LASTEXITCODE" }
Get-Content .\out.json    # expect {"$path": "src"}
```

## Pitfalls
- Blaming the target tool when PowerShell already changed the text.
- Using `\"` to escape a quote in a PowerShell string.
- Assuming a script file also protects the arguments passed to it.
- Treating one wrapper's quirks, such as rewritten line breaks, as general PowerShell rules.
- Copying text with smart quotes, which PowerShell treats as quotation marks.

Background and sources: [references/background.md](references/background.md).
