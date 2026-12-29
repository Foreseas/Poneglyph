# Update Rojo with Rokit and connect Studio — Background

## Documented facts
- Rokit is Rojo's toolchain manager. To install the latest release of Rojo: `rokit add rojo-rbx/rojo`, then `rokit install`.
- Once the Rojo server is installed, `rojo plugin install` installs or upgrades the Rojo plugin from the command line. Rojo has a separate plugin for each major version.
- Live sync: make sure the plugin is installed, start the live sync server with `rojo serve`, which prints "Rojo server listening" with address and port (example port 34872). In Studio press the Rojo plugin toolbar button, then Connect. File changes then sync into Studio.
- `servePort`: the port `rojo serve` listens on; default 34872; `--port` overrides it.
- Rokit `rokit install --no-trust-check`: "Skip checking if tools have been trusted before. It is recommended to only use this on CI machines." Without the flag, untrusted tools go through a trust prompt. `rokit trust` marks tools as trusted.

## Sources
- https://rojo.space/docs/v7/getting-started/installation/
- https://rojo.space/docs/v7/getting-started/new-game/
- https://rojo.space/docs/v7/project-format/
- https://github.com/rojo-rbx/rokit/blob/main/src/cli/install.rs
- https://github.com/rojo-rbx/rokit/blob/main/src/cli/trust.rs
- https://github.com/rojo-rbx/rojo/releases/tag/v7.8.1
- https://github.com/rojo-rbx/rojo/blob/master/src/cli/build.rs
