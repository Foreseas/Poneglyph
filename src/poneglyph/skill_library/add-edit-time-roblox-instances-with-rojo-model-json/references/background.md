# Add edit-time Roblox instances with Rojo model JSON — Background

## Documented facts
- `$path`: the path on the filesystem to pull files from into the project; paths are relative to the folder containing the project file. Optional if `$className` is specified.
- All other fields in an instance description are turned into instances whose name is the key; these values are also instance descriptions.
- `$properties`: properties to apply to the instance.
- Files ending in `.model.json` describe simple models. They are designed to be hand-written and are useful for instances like RemoteEvent. The docs example uses `ClassName`, `Children`, `Name` and `Properties`.
- Rojo source (`json_model.rs`): the struct uses camelCase field names (`className`, `properties`, `children`, `name`) and accepts `ClassName`, `Properties`, `Children`, `Name` as aliases. So both spellings parse; the docs spelling is used in the skill. Reference: master branch of rojo-rbx/rojo.

## Reproducible walkthrough
1. Create an empty folder with the two files from the example. Before building, parse both files with a JSON parser and confirm that no key at any depth is an empty string.
2. Run `rojo build -o test.rbxlx` and open the file in Studio. Expect one `Baseplate` part under `Workspace`.
3. In a real project, compare the running game against the file: if a play test shows two parts at the same place, remove the runtime builder.
4. If a build fails, keep the exact error. A crash such as a stack overflow in a toolchain step has no single documented cause here, so check empty keys, missing paths and the tool version one at a time before assuming a cause.

## Review notes
- Concurrency: edit the project file from one process at a time; a running `rojo serve` picks up file changes.
- Rights: file edits happen on the developer machine; nothing here runs on clients.

## Sources
- https://rojo.space/docs/v7/project-format/
- https://rojo.space/docs/v7/sync-details/
- https://github.com/rojo-rbx/rojo/blob/master/src/snapshot_middleware/json_model.rs
- https://github.com/rojo-rbx/rojo/blob/master/src/cli/build.rs
