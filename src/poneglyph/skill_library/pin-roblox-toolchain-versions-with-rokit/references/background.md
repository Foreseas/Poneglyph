# Pin Roblox toolchain versions with Rokit — Background

## Why pin
Different team members using different versions of the same tool causes hard-to-diagnose problems. A toolchain manager like Rokit solves this with a `rokit.toml` file that lists each tool and its version, so that `rokit install` sets up the same versions on every machine.

The goal described in the docs: contributors clone a repository, install Rokit, run a few commands, and have the same development environment as the rest of the team.

## Scope
- Rokit manages the baseline development environment, not the packages within the project (more akin to nvm than npm; the docs note the comparison is not perfect).
- Wally is a popular package manager for community Luau packages and can be installed through Rokit, just like Rojo.
- Rokit supports a global `rokit.toml` and per-project files.
- Third-party tools sync changes back to Studio rather than replacing it; you can stop using them at any time.

## Upgrades
When a tool releases a new version, explicitly bump the version number in the `.toml` file, use Rokit to perform the upgrade, test the new version, and downgrade if it causes any problems. For commands and installation instructions, the Rojo page refers to the Rokit documentation (external, not maintained by Roblox).

## Rojo troubleshooting related to versions
| Problem | Fix |
| --- | --- |
| Rojo fails to sync, or behaves differently on different machines. | Team members are on different Rojo or plugin versions. Pin versions in `rokit.toml` and run `rokit install`. |

## Sources
- https://create.roblox.com/docs/projects/external-tools
- https://create.roblox.com/docs/projects/rojo
