# Command injection tables

## Process-start APIs by layer

| Runtime | Goes through a shell | Array, no shell | Notes |
| --- | --- | --- | --- |
| Python | `os.system`, `os.popen`, `subprocess.*(..., shell=True)` | `subprocess.run([...])` | a string without `shell=True` is one program name on POSIX; on Windows the list is joined with `list2cmdline` |
| Node.js | `exec`, `execSync`, `spawn`/`execFile` with `shell: true` | `execFile`, `spawn` without `shell` | args with `shell: true` are concatenated unescaped (DEP0190); batch targets without `shell` raise `EINVAL` since CVE-2024-27980 |
| Go | `exec.Command("sh", "-c", s)` | `exec.Command(prog, args...)` | Windows: name without extension may resolve to `.bat` via `PATHEXT` (BatBadBut, documented only) |
| Java | `Runtime.exec(String)` tokenizes on spaces, no shell; `sh -c` explicit | `ProcessBuilder(List)` | Windows batch quoting: "won't fix" |
| Rust | `Command::new("sh").arg("-c")` | `Command::new(prog).args(...)` | batch arguments escaped or refused since 1.77.2 (CVE-2024-24576) |
| PHP | `system`, `exec`, `shell_exec`, backticks, `passthru`, `proc_open(string)` | `proc_open(array)` (PHP 7.4+) | `escapeshellarg` targets the platform shell only |
| Ruby | `system(string)`, backticks, `%x{}`, `IO.popen(string)`, `Open3` with one string | `system(prog, *args)`, `Open3.capture2(prog, *args)` | single-string form with metacharacters uses `/bin/sh` |

## Measured probes

Box: Debian, Python 3.13.5, Node 20.19.2, git 2.47.3, GNU tar 1.35, bash
5.2.37. Windows test machine: Python 3.14.5, Node 26.2.0. Each
probe checks for a marker file created by the injected command.

| Probe | Result |
| --- | --- |
| Python `subprocess.run(f"echo {v}", shell=True)`, `v = "x; touch M"` | injected |
| Python `subprocess.run(["echo", v])` | not injected |
| Python `shell=True` with `shlex.quote(v)`, `v = "x'; touch M; '"` | not injected |
| `shell=True` with `"..."` around `v = "$(touch M)"` | injected |
| `sh -c` inside `sh -c`, quoted once | injected |
| `sh -c` inside `sh -c`, quoted once per layer | not injected |
| Node `execSync(\`echo ${v}\`)` | injected |
| Node `execFile("echo", [v])` | not injected |
| Node `spawnSync("echo", [v], {shell: true})` | injected |
| `git ls-remote "--upload-pack=touch M" main` (Python array and Node `execFile`) | injected |
| `git ls-remote -- "--upload-pack=touch M"` | refused: "strange pathname ... blocked" |
| `git clone "ext::sh -c touch% M"` default config | refused: "transport 'ext' not allowed" |
| same with `-c protocol.ext.allow=always` | injected |
| `git diff "--output=F" HEAD` (ref slot) | file F written |
| `git diff --end-of-options "--output=F"` | refused, no file |
| `git rev-parse --verify --end-of-options "--output=x^{commit}"` | "Needed a single revision", exit 128 |
| `tar cf x.tar *` with files `--checkpoint=1`, `--checkpoint-action=exec=sh s.sh` | `s.sh` executed |
| `tar cf x.tar ./*` | not executed |
| `tar cf x.tar -- <names>` (array) | not executed |
| `rm *` with a file named `-rf` next to a directory | directory deleted |
| `find DIR -fprint M` where `-fprint` came from user input | file M written |
| bash script started with `BASH_ENV=/tmp/evil.sh` | `evil.sh` ran |
| same script with minimal environment | did not run |
| Windows Python 3.14.5 `subprocess.run(["t.bat", '"&echo INJ>pwn.txt'])` | injected (`pwn.txt` created) |
| Windows Node 26.2.0 `spawnSync("t.bat", [...])` without `shell` | `EINVAL`, not run |
| Windows Node 26.2.0 `spawnSync` with `shell: true` and args | DEP0190 warning printed |

## Option-position fixes by parser

| Target | Separator | Notes |
| --- | --- | --- |
| GNU/POSIX tools (tar, rm, cp, mv, grep, sed, ssh host arg) | `--` | put it before the first user operand |
| git paths | `--` | `--` separates pathspecs |
| git revisions | `--end-of-options` (git 2.24+) | or resolve with `rev-parse --verify -q --end-of-options` and pass the hash |
| git URLs | `--` plus `GIT_ALLOW_PROTOCOL=https:ssh` | never accept `ext::`, `fd::`, `file://` from users |
| zip and other custom parsers | none | prefix paths with `./` or make absolute (elFinder CVE-2021-32682 fix) |
| find | none for expressions | user data only as the argument of `-name`/`-path`, never as an expression token |
| curl, wget | `--` for URLs | check scheme yourself; `-K`/`--config` and `-o` are file primitives |
| Windows programs | no general rule | each program parses its own command line; ANSI programs see best-fit conversion |

## Dangerous options (SonarSource vectors and tool docs)

| Program | Options and forms that run commands or write files |
| --- | --- |
| git | `--upload-pack`, `--receive-pack`, `-u`, `--exec`, `-c core.sshCommand=`, `-c core.pager=`, `--output=`, `ext::` URLs, `--config-env` |
| ssh / scp | `-oProxyCommand=`, `-oLocalCommand=`, `-F file` |
| tar | `--checkpoint-action=exec=`, `--use-compress-program=`, `-I`, `--to-command=` |
| find | `-exec`, `-execdir`, `-ok`, `-fprint`, `-fprintf`, `-delete` |
| zip | `-TT` / `--unzip-command`, `-T` |
| rsync | `-e` / `--rsh`, `--rsync-path` |
| curl | `-o`, `-K` / `--config`, `-T` |
| sendmail | `-X logfile`, `-C config` |
| chrome / chromium | `--gpu-launcher=`, `--renderer-cmd-prefix=`, `--utility-cmd-prefix=` |
| psql | `-o '\|cmd'` (output piped into a command), `-c`, `-f`, `\!` meta-command in scripts |

## Environment variables that inject code

| Variable | Effect |
| --- | --- |
| `BASH_ENV`, `ENV` | file sourced by non-interactive bash / POSIX sh |
| `LD_PRELOAD`, `LD_LIBRARY_PATH`, `DYLD_INSERT_LIBRARIES` | library loaded into the child |
| `PATH`, `PATHEXT` (Windows) | which program a bare name resolves to |
| `GIT_SSH_COMMAND`, `GIT_SSH`, `GIT_EXTERNAL_DIFF`, `GIT_PAGER`, `GIT_CONFIG_*` | git runs these commands |
| `PYTHONSTARTUP`, `PYTHONPATH`, `NODE_OPTIONS`, `PERL5OPT`, `RUBYOPT` | interpreter loads code or flags |
| `http_proxy`, `https_proxy` | traffic redirection (not code, but data exposure) |
| any value under vulnerable bash | Shellshock CVE-2014-6271 |

## Windows batch escaping (RyotaK, BatBadBut)

Only when user data must reach a `.bat`/`.cmd` argument and the runtime
does not escape for `cmd.exe`:

1. Disable the runtime's backslash quoting (pass a raw command line).
2. For each argument: replace `%` with `%%cd:~,%`; double backslashes
   that precede `"`; replace `"` with `""`; remove newlines; wrap in
   double quotes.
3. Invoke `cmd.exe /V:OFF /E:ON /c` so delayed expansion is off and
   extensions (needed by step 2) are on.

RyotaK notes the recipe passed his tests but is not proven complete;
passing data through a file or stdin is safer.

## Sources

See the Sources section of SKILL.md.
