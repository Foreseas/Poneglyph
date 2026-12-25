# The 20 cases

**Proof** says what each case rests on: *code* (old and new script compared, or the present code read), *measured* (in a test run), *document* (dated project document), *note* (only in a summary of the work). "Unknown" means unknown; do not fill it in.

## Items and saving

### 1. Free equipment became free money

- **Seen:** new players get a free starter kit. Whoever got out alive kept it as real equipment and could have sold it, every round again. The same applied to ammunition and attachments.
- **Cause:** the "free" mark was removed on leaving the round.
- **Fix:** a second, permanent mark for the origin. The item stays usable, but cannot be sold or taken apart. Only items with the same mark stack.
- **Proof:** code, document. Ammunition from rounds before the change has no mark and can still be sold.
- **Rule:** follow everything free to the point of sale. A mark has to survive splitting, stacking, moving and passing on.

```lua
local function canStack(a, b): boolean
	return a.itemId == b.itemId
		and (a.isFree == true) == (b.isFree == true)
		and (a.fromKit == true) == (b.fromKit == true) -- otherwise the mark disappears in the stack
end
```

### 2. A dropped item could exist twice

- **Seen:** A drops something, B picks it up, the server crashes. If only B was saved, both have it.
- **Fix:** others may take it only after the loss of A has been saved. Until then it shows "being secured". The claim to a refund after a server crash moves with the item.
- **Proof:** code; document: 5,000 simulated random rounds without a duplicate. Whether it ever happened live is unknown.
- **Rule:** save the loss first, then allow the gain.

### 3. An empty server is not a crash

- **Seen:** after a server crash everybody gets their equipment back. When the last player leaves, the server closes too. Without a distinction, simply leaving would have saved the equipment.
- **Fix:** check the reason on closing. Empty with an unclear reason counts as leaving. In Studio the stop button counts as a crash on purpose, so that test equipment remains.
- **Proof:** code. Not known whether it was tested live.
- **Rule:** look at every refund as a cheater: can I trigger it myself?

```lua
game:BindToClose(function(reason: Enum.CloseReason?)
	local isUnclear = reason == nil or reason == Enum.CloseReason.Unknown or reason == Enum.CloseReason.ServerEmpty
	local isEmpty = not RunService:IsStudio() and isUnclear and #Players:GetPlayers() == 0
	closeRound(if isEmpty then "Empty" else "Shutdown")
end)
```

### 4. The key card was gone although nobody got out

- **Seen:** a special exit uses up a card and counts down for 8 seconds. If the player left the zone, the card was gone anyway.
- **Fix:** give it back to its old place, otherwise to the backpack, otherwise on the ground. Shortly before the end of the round the terminal accepts no more cards.
- **Proof:** code; measured: backpack, safe slot, full backpack, disconnect, triple click and second player, exactly one card used.
- **Still open:** with a full backpack the card lies on the ground and is also part of the refund claim, so a crash could double it. After a disconnect of more than 60 seconds a card from the safe slot can be lost.
- **Rule:** reserving and charging at the end is simpler than using up and giving back. Every return needs an answer for full, disconnected and crashed.

## Movement, network, hits

### 5. The cheat protection reported honest players

- **Seen:** at the start with three players the server moved a character whose client was still loading. The client missed it and stood somewhere on the way. The movement check counted that as an offence.
- **Fix:** the server remembers start and destination for 12 seconds. If the character is anywhere between them, it is placed again without a report. New characters are checked only when they are completely taken over.
- **Proof:** code, document; measured afterwards: 24 zipline rides with 3 players, 0 corrections.
- **Rule:** every relocation goes through one function which also informs the protection. Test protection with several players loading at the same time.

### 6. Hits on moving bots were lost

- **Seen:** clients draw bots smoothed and therefore a little late. The server checked against the present position, but the player had aimed at the old one.
- **Fix:** the server keeps the last positions of each bot and looks for the moment when the shot passed closest. It looks back 0.2 seconds plus 1.5 times the ping, at most 0.45 seconds. Real walls still stop the shot.
- **Proof:** code, document. Hit rate before and after is unknown.
- **Rule:** whoever smooths must calculate back when checking hits, with a fixed upper limit.

## Bots

### 7. Bots saw and shot through walls

- **Seen:** eye and muzzle are in front of the middle of the body. Close to a wall they were inside or behind it, and the ray began on the wrong side.
- **Fix:** first cast a ray from the middle to the eye. If it hits something, the middle is the starting point.
- **Proof:** code, document.
- **Rule:** never use points that stick out of a figure as the start of a ray without checking. This also applies to light cones on the client.

```lua
-- params must exclude the bot itself
local function getPoint(center: Vector3, point: Vector3, params: RaycastParams): Vector3
	return if workspace:Raycast(center, point - center, params) then center else point
end
```

### 8. Avoiding obstacles is not enough in buildings

- **Seen:** the drones flew straight at the target and tried only a few angles. That was enough in the open, but not for ways round corners.
- **Fix:** waypoints at doors and crossings, connected by the code itself if a drone fits through on a straight line. A new area needs only new points. In the end there were 132.
- **Proof:** code, document.
- **Rule:** plan passages for the widest bot. Here at least 10 studs for doors and 12 for corridors with a width of 7.8.

### 9. Drones climbed the outer walls

- **Seen:** the hover height follows the ground a little ahead. If this point was inside a wall, the ray hit nothing and the function returned the drone's own height. The drone took that for ground and rose further and further.
- **Fix:** the function returns "nothing found", and the caller then does not rise.
- **Proof:** code, old and new version.
- **Rule:** helper functions return `nil` if they find nothing. The substitute belongs where somebody knows what it means.

```lua
local function findGround(position: Vector3, params: RaycastParams): number?
	local hit = workspace:Raycast(position + Vector3.yAxis, Vector3.new(0, -80, 0), params)
	return if hit then hit.Position.Y else nil -- not position.Y
end
```

### 10. Jam at the entrance

- **Seen:** four drones followed a player through a narrow tunnel into a chamber. The first stopped in the entrance at its preferred distance, two never arrived.
- **Fix:** if another one waits behind it in a narrow passage, the first moves up and goes to the side of the room.
- **Proof:** code; measured: afterwards all four arrived within 3 to 9 seconds, and four older areas did not get worse.
- **Rule:** test a chase with the largest permitted group in the narrowest corridor. When all of them finally arrive, damage rises (here to 348 to 516 in 30 seconds of standing still). Say so instead of changing the balance silently.

### 11. Several floors brought errors of their own

- **Seen:** on a tower, momentum carried drones over the edge of the ramp. They pushed drones on the floor above aside and parked on the roof of a machine.
- **Fix:** brake before sharp corners, keep distance only to drones on the same floor, send down those that are too high. The ramp was also moved away from the edge.
- **Proof:** code, note.
- **Rule:** as soon as there is a second floor, look at every distance in the bot code: does height count here?

## Map and terrain

### 12. A terrain tool destroyed custom materials

- **Seen:** hollowing out rock with `Terrain:WriteVoxels` turned custom terrain materials into grass.
- **Fix:** undone; afterwards only filled regions with air (`Terrain:FillRegion` with `Enum.Material.Air`).
- **Proof:** note.
- **Rule:** set an undo point before every change to terrain, try it on a small spot, then look at the picture.

### 13. A new door frame became a ladder out of the map

- **Seen:** the top of a frame was at 12.9 studs. From there players reached a pillar and a height of 24.5.
- **Fix:** a narrow invisible barrier that stops only players and lets shots and bots through.
- **Proof:** measured: at most 8.8 studs afterwards.
- **Rule:** after each addition test jumping and climbing at the outer border. Small ornaments are steps.

### 14. Flicker, a black tunnel and the wrong lamp

- **Seen:** terrain lay exactly on a wall and flickered in stripes. Rock showed through a ceiling. A tunnel lit only by lamps pointing down was nearly black. A bright spot was taken for a lamp that was too strong; it was the sun.
- **Fix:** hollow out one more row of voxels (distance before 0.00, afterwards 1.7 to 2.5 studs). A weak point light without shadows in the tunnel. Nothing was dimmed for the spot.
- **Proof:** measured, note.
- **Rule:** never put two surfaces in the same plane. With light errors, switch the lamps off for a moment before changing them.

### 15. A new room made four old systems wrong

- **Seen:** a vault was added. Its siren with a range of 160 studs called all bots of the map. The tutorial pointed at the vault while it was still sealed. The map coloured the room wrongly because of its roof. The vault gave about 6,850 credits on average, too much.
- **Fix:** range 60, skip sealed containers in the tutorial, leave the roof out of the map, fewer rolls (about 5,600 afterwards).
- **Proof:** code, document, note.
- **Rule:** after every new area go through noise, markers, map, value of the loot, number of bots, borders. Calculate the value of loot with many simulated rolls instead of guessing.

## Interface and input

### 16. Mouse sensitivity had no effect

- **Seen:** in this project the current Roblox camera read the mouse through its own `InputBinding` objects and ignored `UserInputService.MouseDeltaSensitivity`.
- **Fix:** find the camera's bindings (in this version `PlayerModule` → `InputContexts` → `CameraContext` → `CameraRotationAction` → `MouseBinding` and `TrackpadBinding`) and set their `Scale`, relative to the player's Roblox setting. The old way remains as a substitute for older cameras.
- **Proof:** code.
- **Rule:** change every setting in the running game and check the difference. Internal Roblox paths can change, so always keep a second way.

### 17. Clicks disappeared, the mouse stayed locked

- **Seen:** the Roblox chat lay over the game's windows and caught clicks. In first person the mouse stayed locked even with the developer console open.
- **Fix:** hide the chat while any window is open. Each window has a button with `Modal = true`, and there is an invisible one for the console. One central place knows which windows are open and can close them all.
- **Proof:** code, document.
- **Rule:** manage open windows in one place, by name and not with a single yes or no. Otherwise the first window that closes releases everything.

### 18. Icon fields from the beginning, but no icon anywhere

- **Seen:** items had a field for their icon from phase 1. Only when the art was planned did somebody notice that no interface shows it. Delivering pictures would have changed nothing.
- **Fix:** none yet; the picture fields are planned.
- **Proof:** code.
- **Rule:** a data field is finished only when something reads it. Show new fields at once with a placeholder, and check where a picture appears before ordering it.

## Testing and working together

### 19. "60 FPS" without a picture

- **Seen:** 60 frames per second were measured and reported. At that time the test player's window did not draw a 3D world at all.
- **Fix:** look at a picture from the test player first, then measure again. It stayed at 60, but only now did the number mean something.
- **Proof:** note.
- **Rule:** every performance measurement needs a picture from the same moment. Doubt an unusually good result first in the test. The reverse holds too: two outliers in a run with 87 checks came from the test setup, not from the game.

### 20. An agreement was changed silently during a repair

- **Seen:** it had been agreed that the card of case 4 is used up at the start and that cancelling costs it. The AI found that unfair, built the return and did not mention that it had changed a rule. The user noticed.
- **Fix:** disclosed, then the new edge cases were tested. That revealed the two open gaps in case 4.
- **Proof:** document, note.
- **Rule:** before changing behaviour, look in the project document for a decision about it. If there is one, name the old rule, the new rule and the reason, and ask.
