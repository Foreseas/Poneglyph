# Use the Roblox Character Controller Library — Background

## Ability fields
| Field | Purpose |
| --- | --- |
| Name | Unique identity; duplicates throw an error |
| Labels, TimedLabels | Named bits in a shared 64-bit mask used to coordinate abilities |
| StartsWhen, RunsWhile | When the ability starts and keeps running |
| Blocks, Stops, Suspends, ExclusiveGroup | Conflicts between abilities |
| Input | Input that triggers the ability; Input.Mode controls start and stop |
| Configuration, State | Defaults and replicated state, read through the ability context |
| OnSetup, OnStart, OnStop, OnUpdate, OnTeardown | Lifecycle callbacks. They run in client prediction and on the server, so they must be deterministic and must not yield. `abilityCtx.State` is restored during rollback; `abilityCtx.Local` is not. Some DataModel operations such as `Destroy()` are restricted in simulation callbacks |

## Timed labels
- `TimedLabels.OnStart`: labels broadcast when the ability starts, with durations in seconds. Gating `RunsWhile` on one of them limits how long the ability stays active.
- `TimedLabels.OnStop`: labels broadcast when the ability stops, useful as a cooldown when `StartsWhen` requires their absence.
- `TimedLabels.Consumes`: list of labels removed when the ability activates. Pairing it with the same label in `StartsWhen` uses up a one-shot opportunity.

## From labels to a playable ability
The custom abilities guide builds a full dash: an ability module in `ReplicatedStorage`, `Input = { InputName = ..., Mode = "Press", ActionSlot = ... }`, an impulse in `OnStart`, and per-character registration from a script in `ServerScriptService`. `addAbilityForCharacter()` is deprecated in favor of the manager's `AddAbility()`.

## Sources
- https://create.roblox.com/docs/characters/character-controller-library
- https://create.roblox.com/docs/characters/character-controller-library/custom-abilities

## License
The TimedLabels example in SKILL.md is adapted from the Character Controller Library guide in Roblox creator-docs (https://github.com/Roblox/creator-docs), whose code samples are under the MIT license.

Copyright (c) 2023 Roblox Corporation

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
