# What is not in this folder, and why

Every skill is here as its real files, with three deliberate exceptions. Nothing else was dropped
silently — if a skill misbehaves, check this list before assuming the copy is broken.

| Not copied | Where it lives | Why | What it costs |
|---|---|---|---|
| `impeccable/scripts/bin/linux-arm64/impeccable` (19 MB) | `/root/.config/opencode/skills/impeccable/scripts/bin/` on the build machine | a prebuilt binary; a repository is for source and instructions, and a 19 MB blob would be downloaded by every clone | the skill's local browser tooling has to be installed on the machine that uses it; the skill text still works |
| `theme-factory/theme-showcase.pdf` (124 KB) | same place | a rendered sample of the themes, not an input to anything | regenerate from the theme files |
| `hermes-memory/memory/**` | `04-memory/` in `abdullah959/opcoder-brain` (private) | personal memory, journal and the work ledger — must not be public | nothing; the private repository is the full copy |
| `*.bak` files | same place | editor backups of memory files | nothing |

Included on purpose, although they are binary: `ui-styling/canvas-fonts/` (54 `.ttf` + their OFL
licences, 5.6 MB). The canvas designs use those fonts by name; without them the skill renders
substitutes. They are data, not executables.
