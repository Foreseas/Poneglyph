---
name: choose-open-source-licenses-for-projects
description: "use this when choosing an open-source licence for a new public repository or checking licence obligations when publishing code: comparing permissive (MIT, Apache-2.0) vs weak/strong copyleft (MPL-2.0, LGPL-3.0, GPL-3.0, AGPL-3.0), understanding patent grants, adding LICENSE and SPDX identifiers properly, and checking dependency licence compatibility. Not formal legal advice."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "legal, open-source, licensing, spdx, mit, apache-2, gpl"
  example-task: "Choose between MIT, Apache-2.0 and GPL-3.0 for a new CLI library and add LICENSE and SPDX headers."
---

# Choose open-source licenses for projects

## Decision guide (common OSI-approved licences)
1. **Simple & maximally permissive → MIT** (or BSD-2-Clause): anyone can use, modify and sell with attribution; very short; no explicit patent grant.
2. **Permissive + explicit patent grant → Apache-2.0**: great for libraries/tools adopted by enterprises; includes patent grant and retaliation clause + requires preserving `NOTICE` files.
3. **Weak copyleft → MPL-2.0 or LGPL-3.0**: MPL-2.0 applies file-level copyleft; **LGPL-3.0** applies library-level copyleft (proprietary apps may link to an LGPL library if users can relink/replace the library and modifications to the library itself remain LGPL).
4. **Strong copyleft → GPL-3.0** (or **AGPL-3.0** for network SaaS): distributed derivatives must stay under the same licence; under **AGPL-3.0 § 13**, users interacting remotely over a network with a modified version must be offered the Corresponding Source.
5. **Non-software docs/media**: use **CC BY 4.0** or **CC0 1.0** (Creative Commons recommends against CC licences for software code).

## Implementation checklist
- Place the **verbatim** licence text in a root `LICENSE` file (do not invent or edit licence clauses!).
- Set the `license` field in `package.json` / `pyproject.toml` / `Cargo.toml` using the exact **SPDX ID** (`MIT`, `Apache-2.0`, `GPL-3.0-only`).
- Check your **dependencies' licences** before releasing (e.g. bundling a GPL library into an MIT app can impose GPL obligations on the combined distribution).
- For multi-contributor projects, clarify inbound=outbound (e.g. DCO `Signed-off-by` or CLA) in `CONTRIBUTING.md`.

## Pitfalls
- Leaving a public repo with **no** `LICENSE` file (by default copyright law, nobody has permission to use or copy it!).
- Mixing Apache-2.0 with GPL-2.0-only (incompatible; Apache-2.0 is compatible with GPL-3.0).

## Output
Recommended SPDX licence with rationale, root `LICENSE` setup steps, and dependency-compatibility check.

## Common failure cases
- Existing repo with many contributors wants to change licence: requires permission from every copyright holder.

See `references/background.md` for background notes, example prompt, and sources.
