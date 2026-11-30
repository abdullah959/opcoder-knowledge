# Map

Read in this order when you know nothing yet.

| Path | What it answers |
| --- | --- |
| `README.md` | what this repo is, and the public/private split |
| `00-index/map.md` | this file |
| `01-system/agent-profile.md` | which harness and model the agent runs on, and the house rules it follows |
| `01-system/tools.md` | every tool the agent can call, grouped by what it is for |
| `01-system/mcp-servers.md` | the ten MCP servers, their commands and what each one is good at |
| `01-system/providers.md` | model providers and the model families behind them |
| `01-system/skills/<name>/SKILL.md` | 32 skills: the detailed how-to for each recurring job |
| `01-system/commands/impeccable.md` | the slash command that loads the UI craft rules |
| `02-process/how-i-work.md` | verification rules, evidence habits, language |
| `02-process/opcoder-build-pipeline.md` | how a commit becomes an installed APK, end to end |
| `02-process/memory.md` | how long-term memory works and what is stored |
| `02-process/publishing-this-repo.md` | how this repo is regenerated, scanned and pushed |
| `02-process/plans/` | archived plans of record, one file per version |
| `04-knowledge/how-opcoder-reads-this.md` | the read order for an agent inside the app |
| `03-opcoder/architecture.md` | what the app is made of: proot, runtime, WebView, bridges |
| `03-opcoder/roadmap.md` | where 0.3.32 stands and what 0.3.33 is |
| `03-opcoder/worklog.md` | dated history, per release and per unfinished task |
| `03-opcoder/backlog.md` | ideas parked on purpose |
| `03-opcoder/self-knowledge.md` | how OPcoder reads this repo from inside itself |

## Quick facts

- App: `app.opcoder` — a native Android shell around the OpenCode/OpenChamber web UI.
- Builder: GitHub Actions only. No local Android SDK exists on the build machine.
- Latest shipped version: **0.3.32** (versionCode 38).
- Release binaries live in `abdullah959/opcoder-releases`, never in the source repo.
- The signing key is permanent: every APK installs over the previous one with data intact.
