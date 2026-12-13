# Windows Python builds in `actions/setup-python`

A Python version can exist and still have no Windows build that
`actions/setup-python` can install. The same release number can be published in
more than one Windows distribution, and they do not carry the same patch
releases: `uv` has a Windows build of 3.10.20, while the `actions/python-versions`
release feed that setup-python reads stops at 3.10.11. A workflow that names
`3.10` therefore does not run the newest 3.10, and a workflow that names a later
patch fails before the tests start.

This page records which builds exist, how the numbers were measured, and what to
pin.

## How `setup-python` resolves a version

1. An exact spec such as `3.10.11` is looked for in the runner's tool cache and,
   if absent, in `versions-manifest.json`.
2. A loose spec such as `3.10` is matched against the manifest candidates
   **highest first**; the first candidate that satisfies the spec *and* has a
   `win32` file wins.
3. If no candidate has a `win32` file, the step fails with
   `The version '...' with architecture 'x64' was not found`.

Step 2 is the trap: `3.10` is a moving target. Which patch it resolves to is a
property of the manifest on the day of the run, not of this file. An exact pin is
the only form where the number in the workflow is the number that runs.

## Highest Windows build per minor version

Measured from `actions/python-versions` `versions-manifest.json`
(264 entries, sha256 `fed4236f97902ffec4ba84618ad69dda292055eb0480d9441df2ae7ea8915509`,
fetched 2026-10-28). Only final releases are counted; pre-releases are ignored.

| Minor | Final releases | Newest final | Newest with a win32 build |
| ----- | -------------- | ------------ | ------------------------- |
| 3.10  | 23             | 3.10.22      | **3.10.11**               |
| 3.11  | 19             | 3.11.18      | **3.11.9**                |
| 3.12  | 17             | 3.12.16      | **3.12.10**               |
| 3.13  | 19             | 3.13.18      | **3.13.17**               |
| 3.14  | 11             | 3.14.10      | 3.14.10                   |
| 3.15  | 3              | 3.15.2       | 3.15.2                    |

The gap is not specific to 3.10. For 3.11 the last nine releases have no Windows
build, for 3.12 the last six, for 3.13 the last one. Older lines stopped earlier
and harder: 3.7 at 3.7.9, 3.8 at 3.8.10, 3.9 at 3.9.13.

## Why a release number stops having a Windows build

The cause is the CPython life cycle, not the release calendar. When a branch moves
to security-only, "only security fixes are accepted and no more binaries are
released. New source-only versions can be released as needed"
([Status of Python versions](https://devguide.python.org/versions/), status key).
A branch can publish many further patch releases and have a Windows installer for
none of them.

Where that cut falls per line, measured from the manifest:

| Minor | Last win32 build | Releases after it, all without win32 |
| ----- | ---------------- | ------------------------------------ |
| 3.10  | 3.10.11          | 11 (3.10.12 - 3.10.22)               |
| 3.11  | 3.11.9           | 9 (3.11.10 - 3.11.18)                |
| 3.12  | 3.12.10          | 6 (3.12.11 - 3.12.16)                |
| 3.13  | 3.13.17          | 1 (3.13.18)                          |
| 3.14  | 3.14.10          | 0, still building binaries           |
| 3.15  | 3.15.2           | 0, still building binaries           |

Do not predict the cut from the release schedule. The manifest shows 3.13.18 with
neither a win32 nor a darwin file, although the announcements so far describe
3.13.16 as the last 3.13 maintenance release with binary installers and 3.13.17
still has one. The feed and the release notes can disagree by a release. Read the
manifest entry for the exact version you intend to pin, on the day you pin it: the
manifest itself moves, so every table in this file describes the day it was measured,
not the day you read it.

Two consequences worth keeping apart:

- `actions/setup-python` installs only what the feed has. For 3.10 that stops at
  3.10.11 no matter what has been released since.
- A third-party distributor can build the later patch. `uv` compiles CPython itself
  and does ship a Windows 3.10.20; that is the interpreter the 3.10 numbers below
  were measured on, and it is not what a GitHub runner installs through
  setup-python.

Anyone reading "pin the newest patch" as "pin whatever python.org released last"
will produce a red workflow.

For 3.10.20 specifically the manifest lists only `darwin`, `linux`, and `rhel`
files, so no Windows runner can install it:

```
3.10.20 -> darwin/x64
           linux/22.04, linux/24.04, linux/26.04 (each arm64 and x64)
           rhel-9/x64, rhel-10/x64
           no win32
```

## What Poneglyph pins, and why

`pyproject.toml` declares `requires-python = ">=3.10"`, so 3.10 is the floor a
contributor may use. CI pins **`python-version: "3.10.11"`**: the newest 3.10 with
a Windows build, and therefore the only 3.10 that is both the floor and
installable on a Windows runner.

Measured on 3.10.11, from a `git archive` export of the commit under test with no
package installed, `python -S -m unittest discover -s tests`:

- Windows, 3.10.11, uv build installed into `%TEMP%` so the profile stays clean:
  201 tests, 9 skipped, exit 0, 33.6 s
- Windows, 3.14.5 at
  `%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe`: 201 tests, 9 skipped,
  exit 0, 28.4 s
- Linux, 3.13.5: 201 tests, 4 skipped, exit 0

Each figure is from a run of that exact interpreter; none is carried over from a
neighbouring version.

The 9 Windows skips all report `creating symbolic links is unavailable on this
host`. The 4 Linux skips report `junctions exist only on Windows`. Same suite,
two host capabilities missing, so the skip counts differ by platform and neither
is a failure. A run with fewer skips than these numbers is fine; more is not.

## Reproducing the numbers

```
curl -sS -o versions-manifest.json \
  https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json

python3 - <<'PY'
import json, re
entries = json.load(open("versions-manifest.json"))
for e in entries:
    version = e["version"]
    if not re.fullmatch(r"3\.10\.\d+", version):
        continue
    win = [f["filename"] for f in e["files"] if f["platform"] == "win32"]
    print(version, win or "no win32 build")
PY
```

To measure a specific build, install it somewhere disposable and run the suite
against an export, so nothing in the developer's profile changes:

```
uv python install 3.10.11 --install-dir %TEMP%\uvpy31011
git archive --format=tar -o %TEMP%\pg-t31011.tar <commit>
mkdir %TEMP%\pg-t31011
tar --force-local -xf %TEMP%\pg-t31011.tar -C %TEMP%\pg-t31011
cd %TEMP%\pg-t31011 && %TEMP%\uvpy31011\cpython-3.10.11-*\python.exe -S -m unittest discover -s tests
```

`--force-local` keeps GNU tar on Windows from reading the drive letter as a
remote host. `UV_PYTHON_INSTALL_DIR` can replace `--install-dir` when the
platform build of uv does not have that option.

Every test module inserts the repository's `src/` directory into `sys.path`, as an
absolute path resolved from the test file's own location, so `-S` (no site
packages) works and proves the suite needs no installed copy of the package.

## When bumping the CI interpreter

1. Read the table above, and do not assume the newest patch has a Windows build. Then
   read the manifest itself on the day you pin: the table here is a snapshot.
2. Pin the exact patch in `python-version`.
3. Put the same number in the job `name` and in the header comment.
4. Measure that exact build on the target OS before writing the number into the
   comment, and state how it was measured. A number without its provenance is a
   claim, not a measurement.
