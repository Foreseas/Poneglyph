---
name: set-linux-file-permissions
description: "use this when a service gets Permission denied or newly created shared files have the wrong owner, group or mode. Diagnose parent traversal, umask, setgid directories, ACL masks and atomic replacement."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "linux-permissions, ownership, umask, setgid, posix-acl"
  example-task: "Allow one service to publish reports and a second service to read them without letting the reader replace files."
---

# Set Linux file permissions for shared service data

## When to use

Define who may traverse, list, read, modify and remove each object. Check the actual process credentials and mount. Network ACLs, mandatory access controls and service sandboxes may impose additional restrictions.

## Prerequisites

Use Linux with POSIX ACL support, GNU tools, getfacl, setfacl and authorized ownership changes. Example assumes a trusted parent, new directory, writer account `publisher`, group `readers`, member `reader` and optional non-member `auditor`.

## Decision table

| Situation | Action |
| --- | --- |
| Known filename, no listing | Require search `x` on every parent and read `r` on the file. Directory `r` allows listing names. |
| One writer, many readers | Writer owns the directory, reader group gets `r-x` on directories and `r--` on files. Setgid passes on the group. |
| Additional named user | Set an access ACL for existing objects and a default ACL for future children. |
| Reader can remove read-only files | Inspect the containing directory's write and search rights. File mode alone cannot prevent unlink or rename. |

## Steps / commands

1. Inspect before changing anything. Set `file` to a failing path and `pid` to the worker in the correct namespace.

```sh
namei -l "$file"
stat -c '%A %a %U:%G %n' -- "$file"
getfacl -p -- "$file" "$(dirname "$file")"
grep -E '^(Uid|Gid|Groups|Umask):' "/proc/$pid/status"
id reader
```

2. Use a fresh directory under a trusted, non-writable parent with no inherited grants. Record existing modes and ACLs before modifying any established tree. Inspect the new directory for unexpected ACLs.

```sh
dir=/srv/reports
sudo mkdir -m 0700 -- "$dir" || exit 1
sudo chown publisher:readers -- "$dir" || exit 1
sudo chmod 2750 -- "$dir" || exit 1
getfacl -p -- "$dir"
```

3. Set `umask 0027` in the writer's launcher or `UMask=0027` in its systemd service. Without a default ACL, a requested `0666` becomes `0640` and `0777` becomes `0750` before directory setgid inheritance.
4. If the auditor also needs read access, preview then apply an ACL to the new directory. A default ACL supplies inherited entries limited by the mode the creator requests.

```sh
acl='u:auditor:r-x,m::r-x,d:u::rwx,d:u:auditor:r-x,d:g::r-x,d:m::r-x,d:o::---'
sudo setfacl --test -m "$acl" "$dir"
sudo setfacl -m "$acl" "$dir"
```

5. Create a fresh file as the writer using `sudo -u publisher sh -c 'umask 027; set -C; printf "ok\n" > "$1"' sh "$dir/probe"`. Inspect with `getfacl -e "$dir/probe"`. Test again with the real service's publish path.

## Pitfalls

- The ACL mask caps named users, named groups and the owning group. Group mode bits reflect that mask on extended ACLs. A later `chmod g-w` changes effective grants.
- A default ACL replaces the usual umask calculation. An explicit `0600` request still excludes group access. Rename preserves the existing inode's permissions. Create temporary files in the destination and set final rights before publication.

## Result format and failure cases

See [references/background.md](references/background.md).

## Sources

- [Linux ACL inheritance and mask](https://man7.org/linux/man-pages/man5/acl.5.html)
- [Linux umask rules](https://man7.org/linux/man-pages/man2/umask.2.html)
- [Path traversal](https://man7.org/linux/man-pages/man7/path_resolution.7.html)
- [setfacl preview and mask calculation](https://man7.org/linux/man-pages/man1/setfacl.1.html)
- [Inode mode and setgid](https://man7.org/linux/man-pages/man7/inode.7.html)
- [systemd UMask](https://man7.org/linux/man-pages/man5/systemd.exec.5.html)
