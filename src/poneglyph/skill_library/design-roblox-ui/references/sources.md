# Sources

Roblox Creator Hub documentation, read 2026-12-24:

- [User interface overview](https://create.roblox.com/docs/ui)
- [Position and size UI objects](https://create.roblox.com/docs/ui/position-and-size)
- [Size modifiers and constraints](https://create.roblox.com/docs/ui/size-modifiers)
- [UI appearance modifiers](https://create.roblox.com/docs/ui/appearance-modifiers)
- [List and flex layouts](https://create.roblox.com/docs/ui/list-flex-layouts)
- [Text and image buttons](https://create.roblox.com/docs/ui/buttons)
- [Text input fields](https://create.roblox.com/docs/ui/text-input)
- [UI styling](https://create.roblox.com/docs/ui/styling)
- [Performance optimization — improve](https://create.roblox.com/docs/performance-optimization/improve)
  for UI stroke and asset notes

Open-source examples inspected on 2026-12-24:

- [Skekdog/Imperium](https://github.com/Skekdog/Imperium),
  `src/ReplicatedStorage/Game/AssetManagerUI.client.luau`
- [thegamerbay/simple-roblox-game](https://github.com/thegamerbay/simple-roblox-game),
  `src/StarterPlayer/StarterPlayerScripts/Modules/ClientShop.lua`
- [ReRand/RENTED_old_rbx](https://github.com/ReRand/RENTED_old_rbx), branch `v2`,
  `arc/Game/StarterGui` tree

Roblox UI has changed over time; properties such as `UIShadow` and the
`StyleSheet`/`StyleLink` styling system may require a reasonably current Studio
client. Verify availability in the target project before depending on them.
