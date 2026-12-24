# Rojo-first workflow and a test plan

## Tooling

Store code as files and sync it into Studio with Rojo. A `default.project.json` maps
folders to `ServerScriptService`, `ReplicatedStorage`, `StarterPlayer`, and so on. Keep
generated or binary Studio content (models, images, audio) as assets referenced by ID
or synced models; keep scripts and layout in the repository.

Common companion tools:

- **Aftman** or **Rokit** to pin tool versions from a repository config.
- **Wally** for Luau packages, with `wally.toml` and a lockfile.
- **Selene** for linting Luau; run it before committing.
- **TestEZ** for in-engine module specs, with a test runner script under the project.
- Optional **Open Cloud Luau Execution API** to run tests on Roblox infrastructure in CI.
  It needs an API key, test place/universe IDs, and the relevant API permissions.

Do not add a tool or framework just because it is popular. Knit, for example, is useful
for an existing Knit codebase but is archived; Matter is an ECS library and only helps
when an entity/component model actually fits the game.

## Local loop

1. Start the Rojo server from the project.
2. Connect the Rojo Studio plugin to the local server.
3. Playtest with one client for the happy path and at least two clients for shared
   state. Use Studio's server/client view to inspect both sides.
4. Run the lint and test commands defined in the project. Do not invent new commands
   if the repository already pins its toolchain.
5. Publish to a separate test place before touching production. If using Open Cloud
   deployments, keep test and production universe/place IDs distinct.

## Test plan for a Roblox feature

**Pure rules.** Given deterministic inputs, rules return expected results and reject
bad types, negative or non-finite numbers, out-of-range quantities, missing items, and
insufficient balances. These tests should not need `Instance` or services.

**Server service.** With a fake or real profile, an accepted action mutates state once
and emits one change. A repeated or invalid request mutates nothing. A player leaving
mid-operation does not error or leave a stale table entry.

**Remote boundary.** A valid client request succeeds. A request with a wrong type, a
spoofed instance, a value out of range, `NaN`, a huge string, or a rapid burst is
rejected or throttled without changing server state. Remember that the first argument
on `OnServerEvent`/`OnServerInvoke` is always the calling `Player`; never accept it from
the payload.

**Persistence.** Successful load, failed load, failed save, retry, leave/rejoin, server
shutdown, and a purchase granted on one server while the player is on another. Verify a
failed load cannot be saved over real data, and a purchase cannot be granted twice.

**Presentation.** Phone, tablet, desktop, keyboard, touch, and gamepad where supported.
Long localized text, small viewports, safe zones around default controls, and focus
navigation through menus. Verify the UI survives a respawn and does not duplicate.

**Performance.** On a representative low-end device, compare frame rate, server
heartbeat, memory over a session, and join time before and after. Studio device
emulation is useful for layout and input, not for accurate memory numbers, because
server and client share the machine.

## Release checklist

- No hard-coded Studio-local paths or `HttpService` secrets in replicated code.
- API keys live in CI/secret storage, never in the place.
- Test place and production place are separate; Open Cloud calls target the right one.
- Published game has real data-store access; Studio play may not persist unless API
  access is enabled or the experience is published.
- `StreamingEnabled` is set in Studio, not from a script.
- Error paths shown in the UI; user is not stuck on a spinner forever.
