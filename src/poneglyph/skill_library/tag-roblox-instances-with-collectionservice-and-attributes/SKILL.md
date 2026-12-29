---
name: tag-roblox-instances-with-collectionservice-and-attributes
description: "use this when many Roblox instances should share behaviour without a script in each one, or when instances need custom per-instance settings — CollectionService tags, AddTag, RemoveTag, HasTag, GetTagged, GetInstanceAddedSignal and GetInstanceRemovedSignal, tag replication and streaming caveats, and instance attributes with SetAttribute, GetAttribute, GetAttributes, GetAttributeChangedSignal and AttributeChanged, including attribute name and type limits (Tags, Attribute, CollectionService, Instanzen markieren, eigene Eigenschaften, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: scripting/attributes, studio/properties, physics/network-ownership and the CollectionService and Instance references (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; tag replication, streaming and attribute change events not observed in Studio"
  resources: "references/background.md"
  tags: "roblox, collectionservice, tags, attributes, instances, scripting"
  example-task: "In Roblox, make every part tagged DamageZone hurt players, with the damage amount set per part through a Damage attribute."
---
# Tag Roblox instances with CollectionService and attributes

## When to use / not
- Use when the same behaviour applies to many instances and one central script driven by a tag is better than a copy of a script in each instance.
- Use when instances need custom data such as prices, damage or flags, set in Studio or by scripts, and when code must react to tag or attribute changes.
- Not for deciding where scripts and modules live in the game tree (see `organize-roblox-scripts-and-modules`, which recommends tags over scripts attached in `Workspace`).
- Not for tuning how instances stream in and out on clients (see `configure-roblox-instance-streaming`).
- Not for cleaning up leaked connections in general (see `find-and-fix-roblox-memory-leaks`).
- Never add or change tags on the client and expect them to survive; the server replicates all tags of an instance together and overwrites client-side tag changes.
- Never store secrets or unfiltered player text in attributes; attribute values replicate to clients.

## Steps
1. **Tag instances:** add tags in Studio (Properties window, Tags section) or at runtime with `CollectionService:AddTag(instance, tag)` or `instance:AddTag(tag)`. Adding an existing tag does nothing. Tags replicate from server to client and are saved with the place.
2. **Check and list tags:** `CollectionService:HasTag(instance, tag)` or `instance:HasTag(tag)` for one tag; `GetTags(instance)` lists all tags but is inefficient for checking a single tag. `GetTagged(tag)` returns tagged descendants of the DataModel in no guaranteed order.
3. **Handle present and future instances:** connect `CollectionService:GetInstanceAddedSignal(tag)`, then loop over `GetTagged(tag)` for instances that already exist. The added signal fires when the tag is assigned inside the DataModel or when a tagged instance becomes a descendant of the DataModel.
4. **Clean up:** connect `GetInstanceRemovedSignal(tag)` and disconnect connections or clear tables for that instance. The removed signal also fires when a tagged instance leaves the DataModel, including client stream-out.
5. **Know the tag-level events:** `CollectionService.TagAdded` and `TagRemoved` fire once per tag lifetime (first use / last use), deferred, not once per instance. To replace deprecated APIs, first apply a tag to the intended objects, then use `GetTagged(tag)` instead of `GetCollection(class)` and `GetInstanceAddedSignal(tag)`/`GetInstanceRemovedSignal(tag)` instead of `ItemAdded`/`ItemRemoved`.
6. **Add attributes:** create them in Studio or with `instance:SetAttribute(name, value)`; setting `nil` deletes the attribute. Read with `GetAttribute(name)` (`nil` if unset) or `GetAttributes()`.
7. **Respect attribute limits:** names use alphanumeric characters plus periods, hyphens, slashes and underscores, no spaces, at most 100 characters, and must not start with `RBX`. Supported values include string, boolean, number, `UDim`, `UDim2`, `BrickColor`, `Color3`, `Vector2`, `Vector3`, `CFrame`, `NumberSequence`, `ColorSequence`, `NumberRange`, `Rect` and `Font`; unsupported types throw.
8. **React to attribute changes:** `instance.AttributeChanged` passes the changed attribute name; `instance:GetAttributeChangedSignal(name)` fires only for one attribute and passes nothing.
9. **Do not rely on replication order:** object changes can reach the client before or after a remote event fired after them; detect changes with the change signals instead. Changes of the same type, such as two attribute changes, generally arrive in order.

## Pitfalls
- Connecting only to the added signal and missing instances that were tagged before the script ran.
- Leaving `Touched` or other connections alive after a tag is removed.
- Treating client stream-out as a real removal and discarding state that is needed when the instance streams back in.
- Using attribute names with spaces or a leading `RBX`.
- Replacing deprecated `GetCollection(class)` with `GetTagged(tag)` without first tagging the objects.
- Acting on `Touched` without a server-side overlap check and a per-target cooldown; several body parts can fire it at once.

```luau
--!strict
local CollectionService = game:GetService("CollectionService")
for _, door in CollectionService:GetTagged("Door") do
	print(door:GetFullName(), door:GetAttribute("Locked"))
end
```

Background, full code example and sources: [references/background.md](references/background.md).
