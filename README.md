# OPcoder Brain

Everything the agent that builds OPcoder knows: its tools, its skills, how it works, how a
release is made, and what happened in each version.

Two repositories share this content:

| Repository | Visibility | Contains |
| --- | --- | --- |
| `abdullah959/opcoder-knowledge` | public | this tree — skills, tools, process, OPcoder documentation, worklog |
| `abdullah959/opcoder-brain` | private | the same tree **plus** the personal memory files (profile, preferences, lessons, journal) |

The public one exists because OPcoder on the phone can clone it without any credential and read
it while working. The private one is the full record and is only pushed from the build machine.

## Layout

```
START-HERE.md        the one file an agent reads first
AGENTS.md            short pointer to START-HERE.md
00-index/            where everything is
01-system/           the agent's own equipment: profile, tools, MCP servers, providers,
                     skills, commands
02-process/          how work is done: rules, build pipeline, memory, plan archive
03-opcoder/          the product: architecture, roadmap, worklog, backlog, releases,
                     self-knowledge
04-knowledge/        how an agent inside OPcoder reads this repository
05-playbook/         phone/Termux access, no-gh publishing, skills index, current tasks
tools/kb             git-only helper: sync, status, log, push, export
04-memory/           (private repo only) the user's memory files
```

## How this stays current

Nothing here is written by hand in the GitHub web UI — the user does not use it. The agent on the
build machine regenerates the tree, commits it and pushes it after every work block, so the
worklog is the history and this repository is always one commit behind reality at worst.

`03-opcoder/worklog.md` is append-only: a dated entry per shipped version and per unfinished piece
of work. If a session is interrupted, the entry says so, and the next session starts from it.
