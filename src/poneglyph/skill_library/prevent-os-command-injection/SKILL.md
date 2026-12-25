---
name: prevent-os-command-injection
description: "Keep attacker-controlled input from changing which program runs, which options it gets, or what a shell does when an application starts other processes: call the program directly with an argument array instead of a shell string, keep every value out of option position with --, --end-of-options or a ./ prefix because argv arrays do not stop argument injection, quote once per shell layer when a shell is unavoidable (sh -c, ssh, su -c, docker exec), never let wildcards expand user-named files into options, pin the executable by absolute path and extension and pass a minimal environment, and on Windows treat .bat/.cmd targets and ANSI command-line parsing (BatBadBut, WorstFit best-fit) as separate injection points; proven with a payload suite that runs the real binaries."
metadata:
  version: "1.0.1"
  tags: "command-injection, os-command-injection, shell-injection, cwe-78, cwe-77, cwe-88, argument-injection, option-injection, parameter-injection, flag-injection, owasp-a03, subprocess, shell-true, os-system, popen, child-process, child_process, exec, execfile, spawn, execsync, shell-option, dep0190, runtime-exec, processbuilder, exec-command, std-process-command, proc-open, backticks, shlex-quote, shell-quoting, escapeshellarg, double-dash, end-of-options, git-argument-injection, upload-pack, ext-protocol, gitpython, cve-2022-24439, tar-checkpoint-action, wildcard-injection, glob-injection, leading-dash-filename, find-exec, ssh-remote-command, nested-shell, sh-c, bash-env, ld-preload, environment-injection, path-hijack, pathext, batbadbut, cve-2024-27980, cve-2024-24576, batch-file-arguments, cmd-exe-escaping, worstfit, best-fit, cve-2024-4577, getcommandlinea, windows-command-line, network-edge-device, cisa-secure-by-design"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Python service converts uploads with subprocess.run(f'convert {name} out.png', shell=True), a Node worker clones customer repos with execFile('git', ['clone', repoUrl, dir]), a nightly cron runs 'tar czf backup.tgz *' in the shared uploads folder, and on our Windows build agents a Go tool calls exec.Command('sign', userTag) where sign is a .cmd script. A pen tester got code execution through the repo URL field. Find every place we start a process with outside data, fix each by where the data lands, and add tests that run the real binaries."
  resources: "references/cmdi-tables.md"
  status: "verified"
  verified-by: "compared the 2026 CWE list, the CISA and FBI alert, the BatBadBut and WorstFit articles, the Node, Rust, PHP and GitPython advisories, the Python, Go, Node, PHP and git documentation, Microsoft on UTF-8 code pages and SonarSource's list, and repeated the git, tar, find, quoting, environment, Python and Node probes on Windows"
  sources-checked: "2026-12-25"
  not-checked: "the rm wildcard probe was not repeated; the Java and Ruby rows and the environment variable table were not compared"
---

# Prevent OS Command Injection

Use when writing, reviewing or fixing any code that starts another
process with data it did not write itself: file names, URLs, branch or
tag names, user search terms, upload metadata, configuration values, queue
messages, environment values, tool calls from an LLM agent, or anything
read back from a database. Also when a scanner, pen test or bug bounty
reports command injection (CWE-78/CWE-77) or argument injection (CWE-88),
when wrapping a CLI (git, tar, ffmpeg, ImageMagick, ssh, curl, zip,
openssl, psql) instead of using a library, when a cron or shell script
touches a folder users can write to, and when the same code runs on
Windows. Inputs are every process-start call with its runtime and version,
the target program and its argument parser, the operating systems it runs
on, and where each argument and environment value comes from. Produce a
sink inventory classified by which parser sees the data, the fix for each
sink, and a payload suite that executes the real binaries.

## Knowledge that changes decisions

Command injection is a parse problem with more than one parser. Su and
Wassermann (POPL 2006) define injection as input that does not stay one
syntactic unit at its intended position; for process starts that
position can be judged by up to four parsers in sequence, and a fix at
one layer does nothing at the next:

1. The shell, if one is involved (`sh -c`, `cmd.exe /c`, `os.system`,
   `shell=True`, `exec()` in Node, backticks, `system()` in PHP/Ruby/C).
   It splits words and interprets `; | & $( ) \` > <`, globs and
   variables.
2. The target program's own option parser. A value that starts with `-`
   becomes an option even inside a perfectly separated argument array.
3. On Windows, the target's command-line parser. Windows passes one
   string, not an array; each runtime re-joins the array with its own
   quoting, the C runtime or the program splits it again, and batch files
   go through `cmd.exe` whatever the caller asked for.
4. The process environment and program lookup: `PATH`, `PATHEXT`,
   `BASH_ENV`, `LD_PRELOAD`, `GIT_SSH_COMMAND` and similar variables
   decide which code runs before any argument is read.

The class is old and still exploited at scale. CWE-78 is number 2 of the
2026 CWE Top 25, the first edition that counts real exploitation: only 0.05
points behind cross-site scripting although it has about a quarter of its
CVE records (2,034 against 7,945). In July 2024 CISA and the FBI issued a Secure by Design alert after
unauthenticated command injection in network edge devices
(CVE-2024-20399 Cisco NX-OS, CVE-2024-3400 Palo Alto PAN-OS,
CVE-2024-21887 Ivanti Connect Secure). Its concrete ask: call built-in
library functions instead of commands, separate command from arguments,
and enforce it at pull-request time by banning `os.system`,
`subprocess.run` with a string and `shell=True`.

### Layer 1: no shell, or one quote per shell layer

An argument array with no shell removes layer 1 completely: measured in
a local lab (Python 3.13.5, Node 20.19.2), `x; touch MARKER` ran the second
command through `shell=True` and Node `execSync` with a template string,
and did nothing through `subprocess.run([...])` or `execFile`. Three
traps keep the shell in place:

- Node `spawn`/`execFile` with `{shell: true}` and an args array
  concatenates the array into a shell string unescaped; the injection ran
  on Linux. Node now warns with DEP0190 ("Passing args to a child process
  with shell option true can lead to security vulnerabilities, as the
  arguments are not escaped, only concatenated", seen on Node 26.2.0).
- Quoting that does not match the parser: wrapping input in double
  quotes still let `$(touch MARKER)` run. Single-quote escaping
  (`shlex.quote`, `escapeshellarg`) held against `x'; touch MARKER; '`.
- Every additional shell needs its own quoting. One `shlex.quote` around
  a string that passed through `sh -c` twice let the injection through;
  quoting once per layer stopped it. `ssh host cmd args...`,
  `su -c`, `docker exec ... sh -c`, `kubectl exec -- sh -c`, `xargs sh -c`
  and CI `run:` steps that re-evaluate variables are such second layers:
  ssh joins its command words with spaces and the remote login shell
  parses them again.

### Layer 2: argument injection survives argument arrays

An array keeps the value one argument; it does not keep it an operand.
Measured with git 2.47.3: `git ls-remote --upload-pack='touch MARKER' main`
executed the command through both Python `subprocess.run([...])` and Node
`execFile`, and `git diff --output=PATH HEAD` with the "ref" supplied as
`--output=PATH` wrote a file. This is the GitPython RCE
(CVE-2022-24439, all versions up to 3.1.29: a crafted clone URL became
`--upload-pack`/`-u`). Programs that run commands or write files through
options include git (`--upload-pack`, `--output`, `-c core.sshCommand`,
`ext::` URLs), ssh (`-oProxyCommand`), tar (`--checkpoint-action=exec`,
`--use-compress-program`), find (`-exec`, `-fprint`), zip (`-TT`),
rsync (`-e`), curl (`-o`, `-K`), sendmail (`-X`), psql, chrome
(`--gpu-launcher`); SonarSource's Argument Injection Vectors list tracks
them with CVEs.

Fixes by parser type:

- POSIX parsers honour `--`: after it every argument is an operand.
  `git ls-remote -- '--upload-pack=...'` was refused ("strange pathname
  ... blocked") and `tar cf x.tar -- *names*` treated option-shaped names
  as files.
- git separates paths, not revisions, with `--`. For refs use
  `--end-of-options` (git 2.24 and later): the injected `--output` was
  refused. Better still, resolve a user ref first with
  `git rev-parse --verify -q --end-of-options "$ref^{commit}"` and pass
  the resulting hash, which can never start with `-`.
- Parsers without `--` (zip, many vendor tools): prefix paths with `./`
  or make them absolute (SonarSource remediation; elFinder fix for
  CVE-2021-32682). Values that are not paths need an allowlist pattern
  that cannot start with `-`.
- Protocol and scheme gates matter as much as option gates: git refused
  `ext::sh -c ...` by default ("transport 'ext' not allowed") and ran it
  once `protocol.ext.allow=always` was set. Pass
  `GIT_ALLOW_PROTOCOL=https:ssh` (or validate the URL scheme yourself) for
  user URLs, and never let user input reach `-c` config.

Wildcards create argument injection without any request parameter. In a
directory containing files named `--checkpoint=1` and
`--checkpoint-action=exec=sh s.sh`, `tar cf x.tar *` executed `s.sh`
(the DefenseCode "Unix Wildcards Gone Wild" technique, 2014), and `rm *`
next to a file named `-rf` deleted a subdirectory. `./*` or `-- *` stopped
both. Any cron job, backup or cleanup script that globs a user-writable
folder is an injection sink.

### Layer 3: Windows has its own parsers

- BatBadBut (RyotaK, Flatt Security, April 2024). `CreateProcess` runs
  `.bat`/`.cmd` files through `cmd.exe`, which ignores backslash escaping
  and expands `%VAR%` before parsing quotes, so runtimes that quote arrays
  for the C runtime are wrong for batch targets. Measured on Windows:
  Python 3.14.5 `subprocess.run(["t.bat", '"&echo INJ>pwn.txt'])` created
  the file (Python chose a documentation-only fix); Node 26.2.0 refused
  with `EINVAL` (the CVE-2024-27980 fix makes spawning a batch file
  without `shell` an error; it was complete only with the July 2024
  releases, CVE-2024-36138). Rust (CVE-2024-24576, 1.77.2), PHP
  (CVE-2024-1874) and Haskell patched it; Go, Ruby and Erlang documented it;
  Java declined. Default `PATHEXT`
  contains `.BAT;.CMD`, so `exec.Command("test", arg)` can pick a planted
  `test.bat`: always name the executable with its extension and absolute
  path. If a batch target is unavoidable, either keep user data out of
  its arguments (pass it through a file or stdin) or apply RyotaK's
  escaping (`%` to `%%cd:~,%`, backslashes before `"` doubled, `"` to
  `""`, newlines removed, whole argument in double quotes, `cmd /V:OFF
  /E:ON`).
- WorstFit (Orange Tsai and splitline, Black Hat Europe 2024). Programs
  built with ANSI `main`/`GetCommandLineA` see the command line after
  Windows "best-fit" conversion: fullwidth `＂` (U+FF02) becomes `"`,
  `＼`/`¥` become `\`, and in some code pages a soft hyphen (0xAD)
  becomes `-`. Characters your quoting never touched turn into quotes
  and dashes after you quoted. CVE-2024-4577 (PHP-CGI, `?%ADs`) is the
  best-known case; curl, Microsoft tar, psql and Perl were reported as
  "won't fix". Defence: reject non-ASCII in arguments to ANSI programs,
  prefer wide-character programs (`wmain`), or set the UTF-8 active code
  page manifest for programs you build.

### Layer 4: environment and lookup are code

Passing a user-influenced environment is injection by another name: a
child bash script with `BASH_ENV` pointing at an attacker file ran that
file before the script; the same script with a minimal environment did
not. Shellshock (CVE-2014-6271) made any environment value code in
vulnerable bash. Start children with an explicit allowlisted environment
(`env={...}` rather than `os.environ | user_vars`), resolve the program to
an absolute path at deploy time, and never let input pick the program
name, a `PATH` entry or a working directory that contains executables.

## Method

1. Inventory process starts. Grep for every API in the table in
   [command-injection tables](references/cmdi-tables.md) (`os.system`,
   `subprocess`, `Popen`, `child_process`, `Runtime.exec`,
   `ProcessBuilder`, `exec.Command`, `std::process::Command`,
   `proc_open`, backticks, `system`), plus shell scripts, cron entries,
   CI steps, Dockerfile `RUN` lines that interpolate variables, and tools
   an LLM agent can call. Record for each: runtime and version, OS, shell
   yes/no, target program, which arguments and environment values carry
   outside data, and where that data originates (including stored data).
2. Prefer no process. Replace the CLI with a library or built-in where
   one exists (file operations, archives, image metadata, HTTP, git via
   a library that does not shell out). This removes all four layers.
3. Remove shells. Convert string commands to argument arrays with the
   program as an absolute path with extension. Delete `shell=True` and
   Node `shell: true`; where a pipeline was the reason, build it from two
   processes connected by pipes in code. Where a shell is truly needed
   (a vendor script), pass outside data as positional parameters
   (`sh -c 'tool -- "$1"' sh "$value"`) or via environment/stdin rather
   than splicing it into the script text, and count every shell layer
   (ssh, su, docker/kubectl exec) that will parse it again.
4. Close option position. For each argument with outside data, look up
   how the target parses options (POSIX `--`, git `--end-of-options`,
   none). Insert the separator before the first user operand, prefix
   paths with `./`, resolve git refs to hashes, and validate non-path
   values against an allowlist that cannot start with `-`. Check the
   program's dangerous options and schemes in the vectors table and gate
   schemes (`GIT_ALLOW_PROTOCOL`, URL scheme allowlist).
5. Fix globs and scripts. Replace `*` with `./*` or `-- *` in every
   script that touches user-writable directories; quote every variable
   expansion (`"$f"`); run with `set -u`; use `find ... -print0 | xargs
   -0 tool --` or `find -exec tool -- {} +`.
6. Control environment and lookup. Pass an explicit minimal environment;
   drop `BASH_ENV`, `ENV`, `LD_*`, `DYLD_*`, `GIT_*`, `PYTHON*`,
   `NODE_OPTIONS`, `PERL5OPT` and proxy variables unless set by you;
   pin `PATH`.
7. Windows pass. For every process start that can run on Windows: does
   the target resolve to a `.bat`/`.cmd` (explicitly or via `PATHEXT`)?
   Is the runtime one that only documented BatBadBut? Is the target an
   ANSI program that will see best-fit conversion? Apply the fixes from
   Layer 3, and reject non-ASCII where you cannot.
8. Contain. Run converters and CLIs that handle untrusted files as an
   unprivileged user, in a sandbox or container without network, with a
   timeout and resource limits, so a missed vector is not a full
   compromise. Containment is the second line, not the fix.
9. Prove it. Build a payload suite per sink that runs the real binary in
   a temp directory and checks for a marker file rather than output:
   shell metacharacters (`; | & $( ) \` \n`), quote breakers, an
   option-shaped value for each dangerous option of that binary,
   option-shaped file names in globbed folders, environment injection,
   and on Windows `"&echo INJ>marker` against batch targets and `＂`
   against ANSI targets. Add Semgrep/CodeQL rules that fail CI on
   `shell=True`, string commands, `exec(` with interpolation and git
   calls without `--`/`--end-of-options`.

## Boundaries and failure modes

- Escaping instead of separating is the fragile path: escapers target one
  parser (`shlex.quote` is POSIX sh only; it does nothing for
  `cmd.exe`, PowerShell or a second shell layer).
- An argument array is not the end of the review. Most current
  CLI-wrapper bugs are argument injection or option-shaped stored data
  (branch names, file names, tags), which arrays do not stop.
- Allowlists that permit `-` as a first character, or that validate
  before a later decode/normalize step, reopen layer 2 or layer 3.
- Code, template and expression injection (`eval`, SSTI, OGNL),
  deserialization, path traversal and SQL injection are separate skills
  with their own grammars (see prevent-sql-injection,
  handle-untrusted-uploads-and-archives). An agent tool that runs
  shell commands on purpose needs authorization and sandboxing
  (contain-prompt-injection-in-agents), not escaping.
- Measurements here come from specific versions (Python 3.13.5 and
  3.14.5, Node 20.19.2 and 26.2.0, git 2.47.3, GNU tar 1.35, bash 5.2);
  repeating them in December 2026 with git 2.54.0 and bash 5.3 on Windows
  gave the same results. Runtimes change defaults. Re-run the probes in the tables for the
  versions you ship.

## Sources

- Su, Wassermann: "The Essence of Command Injection Attacks in Web
  Applications", POPL 2006 (syntactic definition of injection).
- MITRE 2026 CWE Top 25 and its key insights (CWE-78 rank 2).
- CISA and FBI: "Secure by Design Alert: Eliminating OS Command
  Injection Vulnerabilities", 10 July 2024 (CVE-2024-20399,
  CVE-2024-3400, CVE-2024-21887; ban list for pull-request rules).
- OWASP OS Command Injection Defense Cheat Sheet.
- RyotaK (GMO Flatt Security): "BatBadBut: You can't securely execute
  commands on Windows", 9 April 2024 (root cause, escaping recipe,
  runtime status table); Node.js April 2024 security release
  (CVE-2024-27980, EINVAL) and July 2024 follow-up (CVE-2024-36138); Rust
  security advisory CVE-2024-24576 (1.77.2); PHP GHSA-pc52-254m-w9w7.
- Orange Tsai, splitline (DEVCORE): "WorstFit: Unveiling Hidden
  Transformers in Windows ANSI!", Black Hat Europe 2024 / January 2025,
  and worst.fit tracking list (CVE-2024-4577, CVE-2024-45720,
  CVE-2024-8067); Microsoft: "Use UTF-8 code pages in Windows apps"
  (`activeCodePage`, Windows 1903 and later).
- SonarSource: Argument Injection Vectors and its remediation page
  (end-of-options, `./` prefix, elFinder CVE-2021-32682).
- GitHub advisory GHSA-hcpj-qp55-gfph (GitPython CVE-2022-24439).
- Juranic (DefenseCode): "Back to the Future: Unix Wildcards Gone Wild",
  2014 (tar/rsync/chown wildcard injection).
- Node.js deprecation DEP0190 (args with `shell: true`).
- asdfgh1445/ctf-super-hub `strix-rce` SKILL.md, read as a counterexample:
  an attacker payload checklist with no defence mechanism.
