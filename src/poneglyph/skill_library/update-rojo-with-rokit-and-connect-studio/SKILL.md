---
name: update-rojo-with-rokit-and-connect-studio
description: "use this when a Rojo project pinned in rokit.toml must move to a newer Rojo release (for example 7.7.x to 7.8.x), when the matching Rojo Studio plugin must be reinstalled, or when rojo serve must be started and connected from the Studio plugin. Covers a non-interactive rokit install that stops because a tool is not trusted (Rojo aktualisieren, rokit install, rojo plugin install, rojo serve, Connect)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: Rojo docs (getting-started/installation, getting-started/new-game, project-format), rojo/src/cli/build.rs, the v7.8.1 release, and rokit src/cli/install.rs and trust.rs."
  not-checked: "code was not run in Roblox Studio; no upgrade commands were run; plugin and server version matching within 7.x was not tested"
  resources: "references/background.md"
  tags: "roblox, rojo, rokit, studio-plugin, live-sync, toolchain"
  example-task: "Update a Roblox Rojo project from 7.7.0 to 7.8.1 with Rokit, reinstall the Studio plugin, start rojo serve and connect Studio."
---
# Update Rojo with Rokit and connect Studio

## When to use / not
- Use when a Rojo project pins Rojo in `rokit.toml` and should move to a newer release.
- Use when the Rojo Studio plugin must match a newly installed Rojo, or when `rojo serve` must be started so Studio can connect.
- Not for first-time project layout or Git setup; see a Rojo project setup skill.
- Not for pinning tools in general; see a Rokit pinning skill.
- Never skip the trust check outside controlled CI with a reviewed manifest.

## Steps
1. **Find the affected pins:** identify the `rokit.toml` files of only the projects you intend to update, and note the current version with `rojo --version`.
2. **Bump the pin:** confirm the target release exists on the official Rojo releases page, then change the entry, for example `rojo = "rojo-rbx/rojo@7.8.1"` (an example release, not necessarily the latest).
3. **Install:** run `rokit install` in each folder with a changed `rokit.toml`.
   - Before trusting a tool, verify that the entry points to the official `rojo-rbx/rojo` repository and the intended version. Then approve the prompt, or run `rokit trust rojo-rbx/rojo` followed by `rokit install` again.
   - Use `rokit install --no-trust-check` only in controlled CI where the manifest is reviewed. Rokit recommends that flag only for CI machines.
4. **Verify the CLI:** `rojo --version` must print the target version in every updated project folder.
5. **Update the plugin:** run `rojo plugin install`, which installs or upgrades the Studio plugin. Rojo has a separate plugin per major version.
6. **Load the plugin in Studio:** if Studio was already open and the plugin is missing or still old, restart Studio.
7. **Serve:** in the project folder run `rojo serve`. It keeps running and prints the listening address and port (default port 34872 unless `servePort` or `--port` says otherwise). Start it in the background if your shell would otherwise block.
8. **Connect:** in Roblox Studio open the Rojo plugin from its toolbar button and press Connect. Then change a file and check that it syncs into Studio.
9. **Rebuild:** run any compile step the project needs, then build to a named output, for example `rojo build -o build.rbxl` for a place project. Check that every command exits with 0 (`echo $?` in a POSIX shell, `$LASTEXITCODE` in PowerShell) and stop on failure.

## Pitfalls
- Updating the CLI but not the plugin, so server and plugin versions differ.
- Running `rojo serve` outside the project folder, so it serves another project or none.
- Treating a trust prompt failure as a broken install; it is a trust decision.
- Forgetting that `rojo serve` does not exit; a foreground call looks hung.

Background and sources: [references/background.md](references/background.md).
