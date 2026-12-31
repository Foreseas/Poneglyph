---
name: build-roblox-turn-based-and-card-games
description: "Build a turn-based, board or card game in Roblox: the match as a state machine on the server, actions checked against the rules before they change anything, hidden cards sent only to their owner, turn timers and players who are away, reconnecting to a running match, shuffling, a computer opponent, and the client playing back events as animations. Use for card battles, board games, tactics and auto-battlers."
metadata:
  version: "1.0.0"
  tags: "roblox-turn-based, roblox, card-game, board-game, tactics, match-state, hidden-information, deck"
  requires: "code-reading, code-editing"
  example-task: "Build a two-player card battle in Roblox with decks, hands the opponent cannot see, mana and a turn timer."
  basis: "General game development practice; Roblox Creator Docs (state of 2026-12-31) for the engine parts"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox turn-based and card games

A turn-based game is a rule book and a table. The server is the only one who holds the rule book; clients are players who say what they want to do and watch what happens. Because nothing depends on reflexes, delay is no problem, and every cheat is a rule check that was forgotten.

**The rule book is the person's.** Which game it is (cards, a board, tactics, an auto-battler), its pieces, resources, phases, win condition and number of players come from their request; if they named a known game, follow its rules, not this page's example. The sample uses the words of a card battle (hand, deck, mana) only to have something to show. Keep the method (plain data, checked actions, filtered events) and replace every field and name. A computer opponent, a collection, packs and ranked queues are extras to build when asked. If a rule is missing, ask or choose the simplest reading and say so.

## The match is plain data

Keep the whole match in one table on the server, with no instances in it.

```lua
-- Example shape for a card battle. Keep the fields this game's rules need and name them in its terms.
export type Match = {
	id: string,
	players: { number }, -- user ids in seat order
	turn: number, -- index into players
	phase: "Draw" | "Main" | "End" | "Finished",
	turnEndsAt: number,
	hands: { [number]: { string } }, -- per user id: card instance ids
	decks: { [number]: { string } },
	board: { [string]: any },
	mana: { [number]: number },
	log: { any },
	rng: Random,
}
```

- Card **definitions** (name, cost, effect) are shared data. Card **instances** in a match have their own ids, so that two copies of the same card are different things.
- Rules are pure functions: `canPlay(match, userId, action)` returns true or a reason; `apply(match, action)` changes the match and returns a list of events. No yields inside.
- Pure data and pure functions can be tested without Studio's 3D world: play a thousand random matches in a test and check that none breaks a rule or never ends.

## Actions

The client sends an action such as `{ type = "PlayCard", card = "c17", target = "u3" }` (in a board game: a move from one square to another). The server:

1. Finds the sender's match and seat. Not in a match: ignore.
2. Checks the turn and phase.
3. Checks the action against the rules. For a card: it is in this player's hand, the cost can be paid, the target is legal.
4. Applies it, appends the events to the log.
5. Sends each player the events they are allowed to see.

Refuse with a short reason code that the client can show ("Not your turn", "Cannot pay the cost"). Never fix up an illegal action into a legal one.

## Hidden information

For a game with hidden information: the opponent's hand, the order of the decks and face-down cards must not exist on the wrong client. A game where everything is open, such as most board games, can skip the filtering but not the rule checks.

- Do not put the match into attributes or shared instances. Send events with remotes, filtered per receiver: the owner sees which card they drew, the opponent sees only "opponent drew a card".
- The client of a player never receives ids that reveal what a hidden card is. Give hidden cards neutral instance ids.
- Spectators get the public view only, or a delayed one.
- Random results are rolled on the server at the moment they happen, never ahead of time where a later bug could leak them.

## Shuffle and chance

```lua
local function shuffle(list: { string }, rng: Random)
	for index = #list, 2, -1 do
		local other = rng:NextInteger(1, index)
		list[index], list[other] = list[other], list[index]
	end
end
```

One `Random` per match. If you store its seed with the list of actions, any match can be replayed exactly, which is the best tool for finding rule bugs and for judging reports.

## Time

- Each turn has a deadline on the server clock. The client shows the countdown from `turnEndsAt` and the shared server time.
- At the deadline the server ends the turn itself: pass, or a default action. A loop over all matches once a second is enough; no timer per match.
- A player who lets the timer run out several turns in a row gets shorter turns and then forfeits. Otherwise one idle player holds the other for minutes.
- Simultaneous turns (both choose, then both reveal) remove waiting: collect both choices, resolve when both are in or the timer ends.

## Leaving and coming back

- A disconnect does not end the match at once. Keep the seat for a while; a minute or two suits a short match.
- On rejoin, the server sends the player their full current view: board, own hand, counts of hidden things, whose turn, time left. The client must be able to build the whole table from this one message.
- Across servers: either end the match as a forfeit when the server is left, or keep running matches in a shared store and send the player back to the right server. For short matches forfeit is fine.
- Against a leaver, offer the win at once or let a computer player take over.

## The client plays events

The server's answer is a list such as `{ CardPlayed, DamageDealt, UnitDied, TurnChanged }`. The client puts them into a queue and plays one after the other with animation and sound, then shows the new state.

- Input is blocked while the queue plays, or queued behind it.
- After the queue, the client compares its picture with the state counts the server sent. If they differ, it asks for the full view again.
- Fast mode and skip for players who have seen it often.
- Cards in the hand: large, readable, dragged or tapped to play, with the legal targets highlighted. The client may know the rules to grey out illegal moves; the server still checks.

## Computer opponent

If the game should be playable alone or needs a stand-in for leavers:

- Start with: list all legal actions, score each with simple rules, take the best with a little randomness. That is enough for a tutorial and for filling queues.
- It uses the same `canPlay` and `apply` as players, so it cannot cheat by accident.
- Give it a thinking delay; an instant answer feels wrong.

## Matches and collection

- Pair players through a queue in the lobby; a match can run on the same server as others, since each is only a table. A table in the world where two players sit down is the friendliest way to start one.
- If players build decks: they are lists of card ids in the player's save, checked on the server against the collection and the deck rules before a match.
- If the game has a collection: new cards from play and from packs. Packs bought with Robux are paid random items with their rules: odds shown, policy check.
- Balance by data: win rate per card and per first or second seat from the logs. Change numbers in a config, not in code.

## Sources

- Roblox Creator Docs: [Random](https://create.roblox.com/docs/reference/engine/datatypes/Random),
  [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote),
  [Workspace](https://create.roblox.com/docs/reference/engine/classes/Workspace) (GetServerTimeNow),
  [Paid random items](https://create.roblox.com/docs/production/monetization/paid-random-items)
