---
name: build-roblox-dialogue-and-npc-shops
description: "Build NPC dialogue and NPC shops in Roblox: dialogue as data with nodes, choices, conditions and effects, a typewriter text box that works on every device, quest hand-over through talking, shop lists with server-checked buying and selling, and translation. Use for talking characters, quest givers, merchants and story text."
metadata:
  version: "1.0.0"
  tags: "roblox-dialogue, roblox, npc-shop, conversation, quest-giver, merchant, typewriter"
  requires: "code-reading, code-editing"
  example-task: "Add a blacksmith NPC to my Roblox game who greets the player, offers a quest and sells swords."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game design practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox dialogue and NPC shops

Roblox players read little. A dialogue that works is short, shows who speaks, can be skipped, and ends with something to do.

Which NPCs exist, what they say, which quests and shops they open and what things cost come from the person's request and from the game's own item, quest and currency data. The tables below show the format with placeholder content. If the project already has an item table or a quest system, refer to its ids instead of defining new ones. Build a shop or quest hooks only if they were asked for.

## Dialogue as data

Write conversations as tables, not as code. Writers can then edit them, and one runner plays them all.

```lua
-- ReplicatedStorage.Dialogues.ExampleNpc (placeholder content: it shows the format, not what to write)
return {
	start = "greeting",
	nodes = {
		greeting = {
			speaker = "ExampleNpc",
			text = "DIALOGUE_EXAMPLE_GREETING", -- translation key
			choices = {
				{ text = "DIALOGUE_EXAMPLE_ASK_WORK", next = "offer", condition = "QuestNotStarted:ExampleQuest" },
				{ text = "DIALOGUE_EXAMPLE_HAND_IN", next = "thanks", condition = "QuestReady:ExampleQuest" },
				{ text = "DIALOGUE_EXAMPLE_SHOP", effect = "OpenShop:ExampleShop" },
				{ text = "DIALOGUE_BYE" },
			},
		},
		offer = {
			speaker = "ExampleNpc",
			text = "DIALOGUE_EXAMPLE_OFFER",
			choices = {
				{ text = "DIALOGUE_ACCEPT", effect = "StartQuest:ExampleQuest" },
				{ text = "DIALOGUE_LATER" },
			},
		},
		thanks = {
			speaker = "ExampleNpc",
			text = "DIALOGUE_EXAMPLE_THANKS",
			effect = "CompleteQuest:ExampleQuest",
		},
	},
}
```

- A node has a speaker, a text and either choices or one `next`. No `next` and no choices ends the talk.
- `condition` and `effect` are names of functions in a registry, with one argument after the colon. No code in the data.
- Keep texts under about 120 characters per box and three choices per node. Four is the limit on a phone.

## Who does what

| Client | Server |
| --- | --- |
| Shows the box, types the text, shows choices, camera and animation | Knows which node a player is in |
| Sends "I chose option 2" | Checks that the option exists, that its condition is true and that the player is near the NPC |
| Hides choices whose condition is false (for looks) | Runs effects: start quest, give item, open shop |

The server holds the current node per player. A client that sends "run effect CompleteQuest" directly must have no way to do so; it can only pick a visible choice of its current node.

## The box

- Start a talk with a `ProximityPrompt` on the NPC.
- If the game has no dialogue style yet, a safe default is the bottom of the screen, speaker name above the text, large font and a dark panel behind it. Otherwise match the existing interface.
- Typewriter effect with `TextLabel.MaxVisibleGraphemes`: raise it step by step. This works with rich text and with every language, unlike cutting the string.
- One tap or key finishes the line at once, the next one continues. Never force a wait.
- Choices are buttons with gamepad focus on the first one; keys 1 to 3 choose on keyboard.
- Turn the NPC's head or body towards the player and move the camera slightly; stop the player's movement only if the talk is long, and always offer a way out.
- Close the talk when the player walks away or dies.

## Shops

A shop is a list of offers plus two server functions.

```lua
-- ServerStorage.Shops.ExampleShop (placeholder items, currency, prices and requirements)
return {
	{ item = "ItemA", price = 250, currency = "Coins", requires = "Level:5" },
	{ item = "ItemB", price = 900, currency = "Coins", requires = "Quest:ExampleQuest" },
	{ item = "ItemC", price = 40, currency = "Coins", stockPerDay = 5 },
}
```

`requires` and `stockPerDay` are optional fields; leave out what the game does not use.

Buying on the server: the shop exists, the player is near it, the offer exists, requirements are met, stock is left, enough money. Then take the money and give the item in the same step without a yield between them. Selling works the other way round, with the price from the item table, never from the client.

- Show what the player cannot buy yet, greyed out with the reason. It is a goal.
- Show the difference to the equipped item ("+12 damage") instead of raw numbers.
- If items can be sold back, a sell price well below the buy price (a third is a common start) keeps buying and selling from becoming a money machine.
- Daily stock and rotating offers are optional. They give a reason to come back; store the day with the server time.

## Words

- Every text is a key in a localization table. Names and numbers go in as parameters, not glued strings.
- Never show text typed by players inside dialogue without the text filter.
- Give each NPC one trait in how it speaks. Players remember "the grumpy smith", not paragraphs of lore.

## Sources

- Roblox Creator Docs: [Proximity prompts](https://create.roblox.com/docs/ui/proximity-prompts),
  [TextLabel](https://create.roblox.com/docs/reference/engine/classes/TextLabel) (MaxVisibleGraphemes),
  [Localization](https://create.roblox.com/docs/production/localization),
  [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote)
