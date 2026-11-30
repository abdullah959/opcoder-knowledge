# Skills index

32 skills live in `01-system/skills/<name>/SKILL.md` (text only, no binaries). Two more are built
into the harness and have no folder: `opencode` (how OpenCode itself works: config, agents, MCP,
providers, SDK) and `report` (file a bug report with diagnostics).

**Load one, not all.** Open the matching `SKILL.md`, follow it, close it.

## OPcoder itself

| Skill | Load when |
|---|---|
| `opcoder-project` | anything about the app: source layout, build, branding, Pro features, providers, what belongs in the clone |
| `opcoder-ui` | brand tokens, logo, accent colour, copy text, mobile layout checks, hub sheet, onboarding |
| `android-apk-release` | a build or release must happen: workflow, keystore, versioning, R8/Gradle failures |
| `proot-rootfs` | installer, layer download/extract, symlinks, proot binds, a rootfs that will not boot |

## The phone

| Skill | Load when |
|---|---|
| `android-device` | notification, alarm, toast, clipboard, open URL, device info, share/save/pick a file from inside the app |

## Correctness

| Skill | Load when |
|---|---|
| `systematic-debugging` | any bug, failing test or unexpected behaviour — before proposing a fix |
| `verification-before-completion` | about to say "done", "fixed", "passing", or to commit/PR |
| `verify-first` | any question about the past or current state ("what happened", "why is it gone") |
| `test-driven-development` | implementing a feature or bugfix |
| `receiving-code-review` | review feedback arrives, especially if it looks wrong |
| `requesting-code-review` | finishing a feature, before merging |

## Design and UI

| Skill | Load when |
|---|---|
| `impeccable` | design, redesign, polish, critique, harden or animate an interface |
| `frontend-design` | the look must not read as a template; aesthetic direction, typography |
| `ui-styling` | shadcn/ui, Tailwind, design systems, dark mode, accessible components |
| `ui-ux-pro-max` | searchable UI/UX intelligence: styles, palettes, font pairs, UX rules, charts |
| `design` | brand identity, logo, banners, icons, social images, HTML presentations |
| `design-system` | token architecture, component specs, brand-compliant slides |
| `brand` | voice, messaging, consistency of branded content |
| `theme-factory` | apply or generate a theme for slides, docs, landing pages |

## Process and planning

| Skill | Load when |
|---|---|
| `brainstorming` | before any creative work: a feature, a component, a plan |
| `writing-plans` | a spec exists and the work needs steps before code |
| `executing-plans` | running a written plan in this session |
| `dispatching-parallel-agents` | two or more independent tasks that can run at once |
| `using-git-worktrees` | work needs isolation from the current checkout |

## Memory and meta

| Skill | Load when |
|---|---|
| `hermes-memory` | session start, a preference/correction/fact is revealed, resuming interrupted work, end of a work block |
| `skill-creator` | create, edit, evaluate or optimise a skill |
| `teach` | the user wants to actually understand a piece of work |

## Building for the web and for agents

| Skill | Load when |
|---|---|
| `web-artifacts-builder` | a multi-component HTML artifact with state or routing |
| `webapp-testing` | drive a local web app with Playwright, screenshot it, read its console |
| `mcp-builder` | write an MCP server (Python FastMCP or Node SDK) |

## Reverse engineering

| Skill | Load when |
|---|---|
| `reverse-engineer-anything` | open a shipped artifact (APK, native binary, Electron app, firmware, live web app) and explain what it does. Skip for ordinary source-repo reading |

## Cheat sheet

- A shipped APK says nothing about its source: `reverse-engineer-anything`, not `opcoder-project`.
- A clean build proves compilation, not behaviour: `verification-before-completion` first.
- A new screen is not a bug fix: `brainstorming`, then ask the user.
