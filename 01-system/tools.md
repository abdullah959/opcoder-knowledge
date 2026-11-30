# Tools

Grouped by what the agent reaches for. Names are the exact tool names in the harness.

## Reading and searching

| Tool | Use |
| --- | --- |
| `read` | one file, or a directory listing, with line numbers |
| `glob` | find files by pattern (`src/**/*.kt`) |
| `grep` | find text inside files, with `include` and literal modes |
| `webfetch` | pull a URL as markdown, text or html |
| `websearch` | current information from the web |
| `search` (Code Mode) | discover a tool that is not in the visible catalog |

## Changing files

| Tool | Use |
| --- | --- |
| `write` | create or replace a whole file |
| `edit` | exact-string replacement inside a file; the primary editing tool |
| `shell` | run a command; supports background jobs and timeouts |

## Being an agent

| Tool | Use |
| --- | --- |
| `execute` (Code Mode) | run JavaScript that calls MCP tools and `fetch`, for scripting and fan-out |
| `subagent` | spawn a child agent (`explore`, `general`) with its own context |
| `question` | ask the user a quick choice |
| `skill` | load a skill's instructions into the current conversation |
| `openchamber` | sessions, worktrees, projects, PR watching, file panel |
| `openchamber_knowledge` | project notes, todos and plans |
| `openchamber_render` | draw a page inline in chat (mockups, visual choices) |
| `openchamber_web` | drive the user's real browser: open, snapshot, click, type, capture |
| `openchamber_secret` | ask for a secret on a private card |
| `openchamber_notify` | notify the user outside the chat |
| `openchamber_schedule` | scheduled prompts |
| `hermes.task` | the interruption-safe work ledger |
| `hermes.recall` | verify "what happened" against the transcript |
| `hermes.skill` | procedural memory: create/patch/archive skills |

## Code Mode

`execute` runs JavaScript in a sandbox with no filesystem and no timers. Everything external goes
through `tools`. It is the right tool for: calling ten things at once, looping over API results,
and composing an answer out of several MCP calls.
