---
name: customize-roblox-characters-and-avatars
description: "use this when changing how Roblox player characters or NPC humanoids look — setting global avatar presets in Studio Avatar Settings, building a HumanoidDescription from the current character with Humanoid:GetAppliedDescription, from a user with Players:GetHumanoidDescriptionFromUserIdAsync or from an outfit with GetHumanoidDescriptionFromOutfitIdAsync, changing scales, accessories, clothing, body parts, colors and animations, applying it with Humanoid:ApplyDescriptionAsync or ApplyDescriptionResetAsync, and spawning with Player:LoadCharacterWithHumanoidDescriptionAsync (Avatar, Aussehen, Charakter anpassen, HumanoidDescription, Kleidung, Accessoires, R15)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): characters/appearance (Avatar Settings global presets, HumanoidDescription properties, scales do not affect R6, use up-to-date description from GetAppliedDescription, create from character, outfit or user, SetAccessories, ApplyDescription, all players, all spawning characters with CharacterAutoLoads false, layered accessories on non-R15 need WrapTarget/WrapLayer and Weld), reference/engine/classes/Humanoid (ApplyDescriptionAsync, ApplyDescription superseded, ApplyDescriptionResetAsync after external changes, GetAppliedDescription returns a copy), reference/engine/classes/Players (GetHumanoidDescriptionFromUserId and FromOutfitId superseded by Async versions), reference/engine/classes/Player (LoadCharacterWithHumanoidDescription superseded by Async), reference/engine/classes/HumanoidDescription (properties, SetAccessories). 2026-12-29: HumanoidDescription.GraphicTShirt asset type and Players.CharacterAutoLoads respawn behaviour (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; applied appearances were not viewed in Studio"
  resources: "references/background.md"
  tags: "roblox, avatar, character, appearance, humanoiddescription, accessories, r15"
  example-task: "Give every spawning Roblox player a team helmet accessory while keeping the rest of their own avatar, using HumanoidDescription on the server."
---
# Customize Roblox characters and avatars

## When to use / not
- Use when a game should change player avatars or NPC humanoids: adding genre accessories, changing clothing or body colors, or applying an outfit.
- Use when an applied look overwrites the player's avatar, changes do not show, or a description is out of date.
- Not for importing custom rigs, models or animations from Blender.
- Not for playing or creating character animations.
- Never apply appearance changes from the client and expect the server or other players to accept them as authoritative.

## Steps
1. **Global presets:** Studio's **File** > **Avatar Settings** sets global character properties for all joining player characters, such as clothing, accessories, body parts, collision and animations. For specific characters, including NPCs, modify appearance manually.
2. **Start from an existing description:** use an up-to-date `HumanoidDescription` of that specific humanoid from `Humanoid:GetAppliedDescription()`, which returns a copy. Other starting points are `Players:GetHumanoidDescriptionFromUserIdAsync(userId)` and `Players:GetHumanoidDescriptionFromOutfitIdAsync(outfitId)`. The guide still shows `ApplyDescription`, `GetHumanoidDescriptionFromUserId`, `GetHumanoidDescriptionFromOutfitId` and `LoadCharacterWithHumanoidDescription`; the reference marks these as superseded by the Async versions.
3. **Modify properties:** set scales (`HeightScale`, `WidthScale`, `HeadScale`, `BodyTypeScale`, `ProportionScale`; these do not affect R6), accessory asset IDs, classic clothing (`Shirt`, `Pants`, `GraphicTShirt`), body parts, body colors and animation IDs. For layered or bulk accessory changes use `HumanoidDescription:SetAccessories()`.
4. **Apply to one character:** `Humanoid:ApplyDescriptionAsync(description)` makes the character match the description. It assumes only this method changes the appearance; if the character was changed by other means between calls, use `Humanoid:ApplyDescriptionResetAsync()`, which always makes the character reflect the description.
5. **Spawn with a description:** set `Players.CharacterAutoLoads = false` and call `player:LoadCharacterWithHumanoidDescriptionAsync(description)` for each player, including on join. With auto-loading off, characters do not respawn either, so your code must also trigger the reload after death, for example after `Players.RespawnTime`.
6. **Keep the player's own avatar:** serialize edits per character so only one runs at a time. Inside that turn, read `GetAppliedDescription()`, change only the needed properties without yielding, and apply it. Make every script that edits appearances go through the same serializer.
7. **Layered accessories on non-R15:** the body needs `WrapTarget`, the accessory `WrapLayer`, and the cages need matching UV maps. If the target is not R15 or has no Humanoid, add a `Weld` linking the accessory MeshPart to the model.

## Pitfalls
- Applying a fresh empty `HumanoidDescription`, which drops the player's own look.
- Using an outdated description instead of `GetAppliedDescription()`.
- Changing character assets directly while also changing the HumanoidDescription, which can lead to undefined behavior.
- Expecting scale values to change R6 characters.
- Using the superseded non-Async methods in new code.

The example in the background routes all edits through one queue per humanoid and covers players who joined before the script started.

Background, outfit example and sources: [references/background.md](references/background.md).
