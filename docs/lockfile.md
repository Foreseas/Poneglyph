# Lockfile

[Back to the README](../README.md)

`poneglyph lock` writes a lockfile with a content hash for every skill of the configured sources. `poneglyph lock --check` compares the current files with that lockfile and reports drift. Search, the index and MCP do not read the lockfile.

```sh
poneglyph lock                       # write <config dir>/poneglyph.lock.json
poneglyph lock --out skills.lock.json
poneglyph lock --check               # exit 0 in sync, 1 drift, 2 lockfile missing or unreadable
poneglyph lock --check --json
```

The config directory is `PONEGLYPH_CONFIG_DIR`, else `$XDG_CONFIG_HOME/poneglyph`, else `~/.config/poneglyph`. `--out PATH` chooses another location for writing and for checking.

## Format

```json
{
  "lockfile_version": 1,
  "generator": "poneglyph 0.2.6",
  "sources": [{"name": "library", "kind": "skill", "present": true}],
  "entries": [
    {"source": "library", "key": "store-and-verify-passwords",
     "path": "store-and-verify-passwords", "kind": "skill",
     "sha256": "<64 hex characters>"}
  ]
}
```

| Field | Meaning |
| --- | --- |
| `lockfile_version` | Format version of the lockfile (currently 1). |
| `generator` | The Poneglyph version that wrote the file. |
| `sources` | Each configured source: `name`, `kind` and whether its directory `present` existed. |
| `entries[].source` | Source name. |
| `entries[].key` | Skill folder name, or the relative path for a plain file. |
| `entries[].path` | Path relative to the source directory, always with `/` separators. |
| `entries[].kind` | `skill` for a folder with `SKILL.md`, `file` for any other indexed file. |
| `entries[].sha256` | Content hash, see below. |

The file is written with sorted keys, entries sorted by source and path, and LF line endings. It has no timestamps, so the same sources always give byte-identical output.

## Hash

- A skill is hashed over every regular file below its folder, including supporting files. Symbolic links and linked folders are skipped.
- Files are sorted by their path relative to the skill folder. For each file the hash takes the relative path, the byte length and the content.
- In UTF-8 text files, `CRLF` and `CR` line endings become `LF`, so a checkout on Windows and one on Linux give the same hash. Binary files are hashed unchanged.
- A plain file (for example a Markdown note in a knowledge source) is hashed the same way, on its own.

## Check

`--check` reports entries that were `added`, `removed` or `changed` since the lockfile was written, and sources that were added or removed. With `--json` it prints `in_sync`, the three lists, `sources_added` and `sources_removed`; a changed entry also shows `locked_sha256`. Exit code: 0 in sync, 1 drift, 2 the lockfile is missing, unreadable or has an unsupported version, or a source cannot be hashed completely (an unreadable file or folder, or a skill folder with more than 5000 files). Writing a lockfile fails the same way and keeps the previous file.
