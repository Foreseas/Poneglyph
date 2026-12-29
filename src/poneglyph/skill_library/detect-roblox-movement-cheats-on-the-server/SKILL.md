---
name: detect-roblox-movement-cheats-on-the-server
description: "use this when protecting a Roblox game against speed hacks, teleport hacks, flying or noclip by checking player movement on the server, when laggy but honest players get flagged, or when deciding how to respond to suspicious movement without banning on one signal (Speed Hack erkennen, Teleport Hack, Server Anticheat, Bewegungsprüfung, Schutz gegen Cheater)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24): Network ownership/movement validation/physics, Server-side detection and consequencing, Server authority model, and the Engine API page Players (BanAsync) were opened; client control of character physics, latency tolerance, averaging over time, plane projection, exemptions, server-decides rule, suspicion scores, consequence ladder and BanAsync below were compared with those pages 2026-12-29: averaging, leaky-bucket accumulation, exemptions (network-ownership) and rubber-banding (server-side-detection) in creator-docs c8bbcdb."
  not-checked: "code was not run in Roblox Studio; it passed a local syntax parse with luau-compile 0.751; speeds, tolerances and thresholds are example values that must be tuned per game; this skill is defensive only"
  resources: "references/background.md"
  tags: "roblox, anti-cheat, movement, server-side-detection, speed-hack, security, luau"
  example-task: "Add a server check that catches Roblox players moving far faster than WalkSpeed allows, without punishing players on bad connections."
---
# Detect Roblox movement cheats on the server

## When to use / not
- Games where clients control character movement and movement exploits hurt fairness.
- Never for building cheats or bypasses, and never relying on client-side detection as the only defence.

## Steps
1. Know why this is needed: clients have network ownership of their character and can manipulate movement, speed, flight and collisions; WalkSpeed can be changed locally.
2. Sample each character's position on the server at a regular interval. For each player, measure the time actually elapsed since that player's previous check (or, in a design that keeps the old baseline while rejecting, since the last valid sample), and compute horizontal speed on the XZ plane so jumps and falls do not count as speed hacks.
3. Compare against the maximum legitimate speed recorded on the server (base speed and active boosts or vehicle limits). Smooth latency bursts over several samples, for example with a leaky-bucket accumulator, instead of judging one sample.
4. Handle clear disallowed teleports and non-finite positions separately and immediately.
5. For legitimate server-side teleports, exempt only the current character for a short, capped time, and resume checking from the destination you allowed. Give boosts and vehicle limits an expiry and drop them when they end or the character changes.
6. Treat each detection as a signal: increase a suspicion score, and let the score decay over time.
7. Prevent harm first: move the character back to the last valid position (rubber-band) instead of kicking at once. Store only finite positions from plausible states (alive, inside the playable area) as that fallback.
8. Escalate with a consequence ladder: silent logging, quiet mitigation, temporary restrictions, then visible enforcement. Do not ban on a single signal; require multiple detections, preferably of different kinds.
9. Keep detection and consequences on the server; never ban based on client-side detections.
10. For persistent offenders consider Players:BanAsync (needs Players.BanningEnabled), with appeal options; prefer reversible actions when confidence is low.
11. For competitive games consider the server authority model, which makes the server the source of truth for movement.

## Pitfalls
- Judging single frames: lag spikes make honest players look fast.
- Counting vertical movement as speed: falls and jumps trigger false positives.
- No exemptions for legitimate teleports, respawns or vehicles, or exemptions and boosts that never expire.
- Kicking or banning on the first detection.
- Client-side anti-cheat that exploiters can disable.
- Keeping per-player state after the player leaves.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
