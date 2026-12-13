# Layer map

Fill one row per layer. A row without a distinct risk is a candidate for
deletion, not a safety margin.

| Layer | Where | Risk it covers | Test that proves it |
| --- | --- | --- | --- |
| Boundary parse | Entry point that first receives the raw value | Malformed outside input | Bad raw value cannot produce the precise type |
| Bypass guard | Deserializer, fixture factory, mock, alternate constructor | Paths that never call the boundary | Build through the bypass path; construction fails |
| Effect precondition | Immediately before the irreversible operation | Any path that still reaches the effect with a wrong value | Call the effect directly with a wrong value; it refuses |
| Context guard | Same effect, only in test or dev mode | Tests touching real files, repos, or services | Run in test mode against a non-sandbox target; it refuses |
| Instrumentation | Just before the effect | Unknown future escapes | Log line shows value, working directory, and caller stack |

## Worked example

Bug: a test passed an empty project directory. The empty string travelled
`test setup -> Project.create(name, "") -> WorkspaceManager.create("") ->
gitInit("")`, and `git init` ran in the process working directory, which was
the source repository.

Validator-only fix: check `dir !== ""` in `Project.create`. Mocks and a
second constructor still reach `gitInit` with the empty value.

Parser fix plus guards:

```ts
// Boundary: the only way to obtain a WorkspaceDir.
export class WorkspaceDir {
  private constructor(readonly path: string) {}
  static parse(raw: string): WorkspaceDir {
    if (!raw || raw.trim() === "") throw new Error("workspace dir: must not be empty");
    const abs = resolve(raw);
    if (!existsSync(abs) || !statSync(abs).isDirectory())
      throw new Error(`workspace dir: not an existing directory: ${abs}`);
    return new WorkspaceDir(abs);
  }
}

// Downstream requires the precise type; no string overload remains.
function createWorkspace(dir: WorkspaceDir) { /* ... */ }

// Effect precondition, context guard, and instrumentation at the side effect.
async function gitInit(dir: WorkspaceDir) {
  if (process.env.NODE_ENV === "test" && !dir.path.startsWith(resolve(tmpdir())))
    throw new Error(`refusing git init outside temp dir in tests: ${dir.path}`);
  logger.debug("git init", { dir: dir.path, cwd: process.cwd(), stack: new Error().stack });
  // ...
}
```

Layer tests: `WorkspaceDir.parse("")` throws; the test fixture factory now
calls `WorkspaceDir.parse` and fails on an empty value; `gitInit` with a
non-temp directory in test mode refuses; the original failing test no longer
creates a repository in the source tree.

Sources: Alexis King, "Parse, don't validate" (2019); obra/superpowers
systematic-debugging, defense-in-depth.
