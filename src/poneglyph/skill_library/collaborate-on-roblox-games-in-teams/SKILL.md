---
name: collaborate-on-roblox-games-in-teams
description: "Work on one Roblox game as a team without overwriting each other: group ownership and roles, Team Create, live scripting or drafts, comments, packages for shared assets, version history and rollback, a test place before the live place, who may publish, and paying collaborators. Use when a second person joins a project, when changes get lost, or before a team's first release."
metadata:
  version: "1.0.0"
  tags: "roblox-team-create, roblox, collaboration, group-game, packages, version-history, drafts, team-workflow"
  requires: ""
  example-task: "Three of us work on a Roblox game and keep breaking each other's scripts. Set up a workflow."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "the workflow was not tried with a real team for this skill"
---

# Collaborate on Roblox games in teams

Studio lets several people edit the same place at the same time. That removes merge work for builders and creates new ways to break things. A small set of rules keeps it calm.

## Own the game as a group

- Create the game under a **group**, not under one person's account. A user-owned game can give edit rights only to friends, the earnings land on one account, and if that person leaves, the game leaves too.
- Roles in the group decide who may edit all games or single ones, who sees analytics, who may publish and who may spend group funds. Give each role the least it needs.
- Keep the owner account safe: two-step verification, and a second trusted person with a high role.
- An existing personal game can be moved to a group; do it before it has grown, not during a launch week.
- Adding collaborators through Team Create has age requirements for the accounts; check the current rule if somebody cannot be added.

## Editing together

Team Create saves to the cloud by itself every few minutes. There is no "my copy".

- **Building:** everybody sees each other's selection in their colour. Agree on areas ("you take the town, I take the cave") and say in chat before large moves.
- **Scripts:** choose one mode for the team.

| Live scripting (default) | Drafts mode |
| --- | --- |
| everybody types into the same script, like a shared document | each person edits a private draft and commits it |
| good for pairs and small teams who talk | good when several people touch code, close to source control |
| a half-typed line can break the next play test of somebody else | others get only committed, working code |

In drafts mode, commit small and often, read the comparison before committing, and merge when the icon shows that somebody else changed the same script.

- **Comments** pin a note to a spot in the 3D view: tasks, questions, feedback. Resolve them when done.
- **Collaborative testing** lets the team test the committed state together inside Studio.
- If the code team wants Git, pull requests and CI, put the code on disk with Rojo and keep the world in Team Create. Then nobody edits those scripts in Studio.

## Shared pieces: packages

Turn things that are used in many places into **packages**: the lamp model used 300 times, the UI kit, the shared code modules of a multi-place game.

- A change is published once and every copy can update, also in other places of the game. Auto-update is a setting per copy.
- Do not edit a package copy locally "just here"; either publish the change or it is lost on the next update.
- Version numbers let you go back when an update breaks something.

## Places: never test in production

A game (universe) has a start place and can have more places.

- Keep a **test game**: a copy of the universe under the same group, private to the team. New features and risky changes go there first. It has its own data stores, so tests never touch real saves.
- In the live game, publish from a known good state at a planned time, not as a side effect of somebody saving.
- Decide who may publish: one or two people. They read the list of changes since the last release and play the test place first.
- Write a line per release: date, what changed, who published. When a bug appears, that list says where to look.

## When something breaks

- **Version history** keeps saved versions of each place. The owner can open an old version or make it the current one. Know where this is before you need it.
- **Script history** (right-click a script) shows every commit of that script with comparison.
- **Activity history** lists changes to game settings and who made them.
- A rollback of the place does not roll back player data. A bug that damaged saves needs its own repair; restoring the place only stops the bleeding.
- After restoring, running servers still run the broken version. Restart them from the Creator Hub, or use the option that moves players to new servers.

## Habits that prevent most trouble

- One owner per system. Others ask before changing it.
- Names and folders by agreement: where server code lives, where shared modules live, how remotes are named.
- No free models or plugins without a second person reading the scripts.
- No secrets in scripts; use the secrets store, because every editor can read every script.
- A short written "how we work" in the place or the group's chat. New members read it before they get edit rights.
- When a collaborator leaves: remove the role the same day, replace shared keys, check installed plugins.

## Money

Group games pay into group funds. Recurring payouts split earnings by percentage; one-time payouts pay for a finished job. Write down the split before the game earns anything, including what happens when somebody stops working on it.

## Sources

- Roblox Creator Docs: [Collaboration](https://create.roblox.com/docs/projects/collaboration),
  [Groups (teams)](https://create.roblox.com/docs/projects/groups),
  [Packages](https://create.roblox.com/docs/projects/assets/packages),
  [Version History](https://create.roblox.com/docs/projects/version-history),
  [Rojo](https://create.roblox.com/docs/projects/rojo)
