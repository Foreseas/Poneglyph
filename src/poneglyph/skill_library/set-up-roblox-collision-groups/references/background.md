# Set up Roblox collision groups — Background

## Collision filtering
Collision filtering defines which physical parts collide with others: through collision groups for many objects, or part-to-part with a `NoCollisionConstraint`.

## Groups
- `Workspace` stores its own configurable collision groups; a `WorldModel` can opt to use its own for queries.
- The **Default** group cannot be renamed or deleted. All `BasePart`s belong to it unless assigned elsewhere.
- Under default configuration, objects in all groups collide with each other.
- Parts in non-colliding groups pass through each other completely, even if both have collision enabled.

## Studio editor
**Window** > **3D** > **Collision Groups**. If the place has a `WorldModel`, a dropdown selects which world to configure. **Add Group**, enter a name, press Enter. Rename by clicking the field or the rename button. Uncheck a box in list or table view to stop collisions between two groups. Select parts and click ⊕ on a group row to assign them.

## Scripting API (WorldRoot)
| Method | Purpose |
| --- | --- |
| `RegisterCollisionGroup(name)` | Register a new group. |
| `CollisionGroupSetCollidable(a, b, collidable)` | Enable or disable collisions between two groups. |
| `CollisionGroupsAreCollidable(a, b)` | Read whether two groups collide. |
| `GetRegisteredCollisionGroups()` | List registered groups. |
| `IsCollisionGroupRegistered(name)` | Check a group. |
| `RenameCollisionGroup(name, newName)` | Rename a group. |
| `UnregisterCollisionGroup(name)` | Remove a group. |

Assignment: `part.CollisionGroup = "Name"`, using a name previously registered with `RegisterCollisionGroup`.

Race warning: since scripts are not guaranteed to execute in any particular order, register collision groups in a single script.

## StudioSelectable
Studio tools use collision filtering to decide which objects can be selected by clicking in the 3D viewport. Objects whose group does not collide with **StudioSelectable** are ignored, for example large transparent checkpoint parts. For plugins, set `RaycastParams.CollisionGroup = "StudioSelectable"`; the docs example also sets `BruteForceAllSlow = true` so parts with `CanQuery` false can be selected.

## NoCollisionConstraint
Prevents collisions between two specific parts without groups. No collision groups or configuration scripts are required, so models with custom filtering are easy to share. Connected parts do not collide with each other but still collide with other objects.

## Characters
Player characters collide with each other by default, which can let players jump on top of each other. The documented pattern registers a `Characters` group, makes it non-collidable with itself, and assigns every `BasePart` descendant of each character, including descendants added later via `DescendantAdded`.

## Sources
- https://create.roblox.com/docs/workspace/collisions
- https://create.roblox.com/docs/reference/engine/classes/WorldRoot
- https://create.roblox.com/docs/physics/constraints/no-collision
