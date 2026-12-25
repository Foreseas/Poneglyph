---
name: develop-roblox-games-with-ai-agents
description: "Build a whole Roblox game with an AI agent: order from idea to release, Studio MCP server and Script Sync, small playable steps, own playtests with screenshots and output, protecting the user's place, generated assets and handing over to the person. Use when an agent works in Studio or plans a complete Roblox game."
metadata:
  version: "1.0.0"
  tags: "roblox-ai-development, roblox, studio-mcp, script-sync, agent-workflow, roadmap"
  requires: ""
  example-task: "You are connected to Roblox Studio through MCP. Build a small game with me from idea to release."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "numbers that are marked as starting points"
---

# Develop Roblox games with AI agents

An agent quickly writes much code that nobody has played. The method against it: small steps, and each one is **played** before the next begins.

## Set up

- **Studio MCP server** is part of Studio (Assistant window, menu, *Manage MCP Servers*). It lets the agent read the tree, edit scripts, run Luau, start tests, press keys and take pictures.
- **Files and history:** Script Sync (beta) or Rojo keeps scripts as files in a Git repository. Choose one source of truth. If files are synchronized, change the files, not the script in Studio, or one side overwrites the other.
- What is only in the place (map, interface, models) is not in Git. Save the place before larger changes.

## Before the first change

1. List open Studio windows and choose the right one by its name. If it is not clear, ask. Several are often open.
2. Look at the tree and existing systems. Continue the project's way of working instead of placing a second one beside it.
3. Write the plan in one file: idea in one sentence, core loop, what counts as finished, list of steps. Let the person approve it.
4. Never delete or replace things you did not create without asking. Do not publish; that is the person's decision.

## Order

| Step | Finished when |
| --- | --- |
| 1. Core action with grey blocks | it is fun for 30 seconds without a reward |
| 2. Core loop with one reward and one purchase | the loop can be played three times |
| 3. Saving | leaving and rejoining keeps everything |
| 4. First minutes | a new player understands it without help |
| 5. Second area, more content as data | new content needs no new code |
| 6. Feedback, sound, light, interface | it feels good on a phone |
| 7. Reasons to return | goals for today, this week and later |
| 8. Shop | purchases are confirmed exactly once |
| 9. Load, cheating, devices | checklist passed |
| 10. Release | the person publishes |

Do not begin with the shop, the menu or a framework.

## Each step

1. Small change. Server decides, client shows.
2. Start the test and **play yourself:** walk there with `character_navigation`, press keys, take a picture.
3. Read the output of client **and** server. A test without errors in the output is the minimum, not proof.
4. Look at the picture honestly: is it readable, does something overlap, would you know what to do?
5. Stop the test. Changes made during the test disappear, so make them again in edit mode.
6. Commit with one sentence on what a player notices.

`execute_luau` runs in the chosen data model (edit, client, server). In edit mode it changes the place for real, so inspect first and then change. Use it for checking and building maps, not for hiding game logic outside of scripts.

## What agents get wrong

- **Invented or old API names.** Look into the reference before use, especially with services that have changed recently (teleport, audio, input, chat).
- **Trusting the client:** prices, damage or rewards from a remote call.
- **Everything in one script,** or fifty modules for three functions.
- **Numbers spread in code.** Put them in one config module, so that the person can balance the game.
- **Foreign models** from the toolbox: read their scripts first. They may contain back doors.
- **Generated models and pictures:** check size, number of triangles, collision and style, and ask before spending money or uploading.
- **"Finished" without playing.** Say exactly what you tested and what you could not test: real phones, several real players, purchases, live data stores.

## Questions for the person

Only a person can judge fun, humour and style. After each playable step ask one concrete question: "Is the jump too floating?" instead of "How do you like it?". Suggest two versions they can try, rather than describing them.

## Sources

- Roblox Creator Docs: [Studio MCP server](https://create.roblox.com/docs/studio/mcp),
  [Build with a coding harness](https://create.roblox.com/docs/ai/coding-harness),
  [File-based workflows](https://create.roblox.com/docs/projects/file-based-workflows)
- Working rules for agents in a game project: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
