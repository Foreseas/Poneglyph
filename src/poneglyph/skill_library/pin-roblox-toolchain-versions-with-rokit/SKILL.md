---
name: pin-roblox-toolchain-versions-with-rokit
description: "use this when a Roblox project uses external tools such as Rojo, Wally, Lune, Selene or StyLua and team members or CI machines run different versions, when Rojo fails to sync or behaves differently on different machines, or when setting up a reproducible toolchain with a rokit.toml file and rokit install (Rokit, Toolchain-Manager, Werkzeugversionen festlegen, Rojo Version, rokit.toml, Versionskonflikt)."
metadata:
  version: "1.0.0"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-28 (markdown versions): projects/external-tools (Rokit solves differing tool versions with a rokit.toml listing each tool and its version, rokit install sets up the same versions on every machine, Rokit is more akin to nvm than npm, tools are not maintained by Roblox), projects/rojo (toolchain manager uses a configuration file with repositories and versions, example rokit.toml with rojo-rbx/rojo, upliftgames/wally and lune-org/lune entries, global and per-project rokit.toml, explicit version bump then upgrade, test and downgrade, troubleshooting: pin versions in rokit.toml and run rokit install, rojo plugin install)."
  not-checked: "code was not run in Roblox Studio; no Rokit command was executed; the TOML example was compared with the docs example only"
  resources: "references/background.md"
  tags: "roblox, rokit, toolchain, rojo, wally, version-pinning, external-tools"
  example-task: "Pin Rojo and Wally versions for a Rojo project so every team member and CI uses the same versions."
---
# Pin Roblox toolchain versions with Rokit

## When to use / not
- Use when a Roblox project relies on external tools (Rojo, Wally, Lune and similar) and the team needs the same tool versions on every machine.
- Use when Rojo fails to sync or behaves differently on different machines, which can mean team members run different Rojo or plugin versions.
- Not for managing Luau packages inside the project; that is the job of a package manager such as Wally.
- Not for projects edited only in Studio, where no external toolchain is needed.
- Never store tool binaries with unpinned versions in place of the shared `rokit.toml` list.

## Steps
1. **Understand the role:** Rokit is a toolchain manager. It manages the baseline development environment rather than the packages within the project, so it is more akin to nvm than npm. The tools it installs are not maintained by Roblox and can change or stop working at any time.
2. **Create `rokit.toml`:** list each tool under `[tools]` as `name = "owner/repo@version"`, for example `rojo = "rojo-rbx/rojo@7.7.1"`. Use the versions your project needs.
3. **Install:** run `rokit install`. It sets up the versions listed in `rokit.toml` on the machine. Commit `rokit.toml` so every team member and CI uses the same list.
4. **Use per-project files:** besides a global `rokit.toml`, Rokit supports per-project files, so different projects can use different versions of Rojo, Wally or any other tool while the team stays on the same versions within each project.
5. **Upgrade deliberately:** when a tool releases a new version, explicitly bump the version number in the `.toml` file, use Rokit to perform the upgrade, test the new version, and downgrade if it causes problems.
6. **Install the Rojo plugin:** after installing Rojo with Rokit, install the Rojo plugin for Studio from the Creator Store or locally with `rojo plugin install`.
7. **Troubleshoot:** if Rojo fails to sync or behaves differently on different machines, pin versions in `rokit.toml` and run `rokit install`.

## Pitfalls
- Letting each team member download tool binaries manually, which risks different versions.
- Treating Rokit like a package manager for Luau libraries; it manages tools, not project packages.
- Upgrading a tool version without testing, or without a way to downgrade.
- Forgetting to commit `rokit.toml`, so CI or new team members install other versions.

```toml
# rokit.toml: pin the external tools used by this project.
[tools]
rojo = "rojo-rbx/rojo@7.7.1"
wally = "upliftgames/wally@0.3.2"
lune = "lune-org/lune@0.10.4"
```

Background and sources: [references/background.md](references/background.md).
