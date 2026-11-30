# Memory

Three layers, each with a different job.

| Layer | Where | Lifetime |
| --- | --- | --- |
| Work ledger | `hermes.task` | one task; survives interruption, cleared when done |
| Curated facts | `memory/*.md` + the memory MCP graph | long; capped and pruned |
| Transcript | `opencode.db` | the full record; the source of truth for "what happened" |

## Rules

- Preferences, corrections and durable project facts are written down the moment they are said.
- Nothing is invented: if it is not in the files, the agent asks.
- No secrets are ever stored.
- The digest is pruned on a schedule, so memory stays small and relevant.
- Recalled memory is applied silently; it is not read out loud unless asked.

## Files (full versions live in the private repo)

- `profile.md` — who the user is
- `preferences.md` — how they want answers and work done
- `projects.md` — facts per project (OPcoder, OmniRoute, Termux, …)
- `lessons.md` — mistakes not to repeat
- `journal/YYYY-MM.md` — dated one-liners
- `DIGEST.md` — the pruned, current summary
