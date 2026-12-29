---
name: add-edit-time-roblox-instances-with-rojo-model-json
description: "use this when placing Roblox instances through Rojo model.json files; for example when world objects such as a baseplate, spawn or props are created by server code at runtime and therefore are not visible in Roblox Studio while editing, and they should become fixed instances managed by Rojo through a .model.json file referenced with $path in default.project.json. Also covers removing the old runtime creation so the object is not duplicated when the game runs (Welt-Objekte im Editor sichtbar, Rojo model.json, feste Instanzen)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: Rojo docs project-format (name, tree, $path relative to the project file folder, $className, $properties, child keys are instance names) and sync-details (.model.json format) plus Rojo source on master: src/cli/build.rs (--output or --plugin required) and json_model.rs (camelCase keys with PascalCase aliases)."
  not-checked: "no Rojo build or Studio sync was run; live-sync behaviour for model files and property coverage were not tested; the duplicate-removal and empty-key steps are practical advice"
  resources: "references/background.md"
  tags: "roblox, rojo, model-json, world-building, studio, project-format"
  example-task: "Make a baseplate that a server script creates at runtime visible in Roblox Studio by moving it into a Rojo .model.json file."
---
# Add edit-time Roblox instances with Rojo model JSON

## When to use / not
- Use when a part, spawn or other world object exists only after the game starts, because code creates it, and you want to see it in Studio.
- Use when static world objects should live in version control next to the code.
- Not for objects that must be created dynamically per player or per round; keep those in code.
- Not for complex models with meshes or binary data; export those as `.rbxm` or `.rbxmx` instead.
- Never leave both the file-based instance and the runtime creation in place, or the game gets two copies.

## Steps
1. **Find the runtime builder:** locate the code that creates the object (for example `Instance.new("Part")` in a server service) and note its name, parent, size, position and other properties.
2. **Write the model file:** create a `.model.json` file, for example `world/Baseplate.model.json`. Use the keys from the Rojo docs: `ClassName`, `Properties`, and `Children` with `Name` for child instances. Property values use the same formats as in project files.
3. **Reference it:** in `default.project.json`, add a child under the target parent, named as the instance should be named, with `"$path": "world/Baseplate.model.json"`. Paths are relative to the folder of the project file.
4. **Keep the `$` keys intact:** keys such as `$path` start with a dollar sign. When you edit JSON with a script, check the written file afterwards; double-quoted strings in many shells expand `$path` as a variable, which can leave an empty key. Check that every `$` key survived and that no key is empty.
5. **Remove the runtime creation:** delete or disable the code that created the object at startup, and remove imports that are now unused.
6. **Build:** run the compile step if there is one, then `rojo build -o test.rbxlx`, and check exit codes. `rojo build` needs an output target (`-o` or `--plugin`). Open the project JSON if Rojo reports that it cannot deserialize it.
7. **Check in Studio:** with `rojo serve` connected, or in the built place, confirm the instance exists under the expected parent with the expected size and position, and that a play test shows only one copy.

## Example
`world/Baseplate.model.json`:

```json
{
  "ClassName": "Part",
  "Properties": {
    "Anchored": true,
    "Size": [64, 2, 64],
    "Position": [0, -1, 0]
  }
}
```

`default.project.json`:

```json
{
  "name": "example",
  "tree": {
    "$className": "DataModel",
    "Workspace": {
      "$className": "Workspace",
      "Baseplate": { "$path": "world/Baseplate.model.json" }
    }
  }
}
```

## Pitfalls
- Using `$className` and `$properties` inside a `.model.json` file; those keys belong to project files. Model files use `ClassName` and `Properties`.
- A `$path` that points to a missing file or is relative to the wrong folder.
- Objects that scripts find by name or path at runtime: renaming or moving the instance breaks them.
- Anchoring and collision: a floor that code anchored must stay anchored in the file.

Background and sources: [references/background.md](references/background.md).
