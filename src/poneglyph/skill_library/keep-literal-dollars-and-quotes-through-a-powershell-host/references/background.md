# Keep literal dollars and quotes through a PowerShell host — Background

## Documented behaviour
- Single-quoted strings are verbatim; no substitution happens. Double-quoted strings substitute variables. The backtick is the escape character in double-quoted strings.
- Here-strings span multiple lines and interpret inner quotation marks literally. They begin with the opening mark followed by a newline and end with a newline followed by the closing mark.
- PowerShell removes outer quotes before passing arguments to native commands.
- `&&` and `||` arrived with PowerShell 7.
- `$LASTEXITCODE` holds the exit code of the last native program that ran. Read it immediately, because the next native program overwrites it.
- In cmd, `/c` runs the command and exits, `&&` runs the next command only after success, and `/v:on` enables delayed expansion, where `!` substitutes an environment variable's value at run time.
- `chr(36)` and `chr(34)` in Python return the characters `## Documented behaviour
- Single-quoted strings are verbatim; no substitution happens. Double-quoted strings substitute variables. The backtick is the escape character in double-quoted strings.
- Here-strings span multiple lines and interpret inner quotation marks literally. They begin with the opening mark followed by a newline and end with a newline followed by the closing mark.
- PowerShell removes outer quotes before passing arguments to native commands.
- `&&` and `||` arrived with PowerShell 7.
- `$LASTEXITCODE` holds the exit code of the last native program that ran. Read it immediately, because the next native program overwrites it.
- In cmd, `/c` runs the command and exits, `&&` runs the next command only after success, and `/v:on` enables delayed expansion, where `!` substitutes an environment variable's value at run time.
- `chr(36)` and `chr(34)` in Python return the characters  and `"`.

Remote execution wrappers can transform commands in their own way. If results differ from the rules above, inspect how that wrapper passes commands.

## Sources
- https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_quoting_rules
- https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pipeline_chain_operators
- https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_automatic_variables
- https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/cmd
- https://docs.python.org/3/library/functions.html#chr
