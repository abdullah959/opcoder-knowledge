# Reading this from inside OPcoder

If you are the agent running inside the app, this is your map.

1. `~/.opcoder/knowledge/00-index/map.md` — what is where.
2. `03-opcoder/architecture.md` — the pieces you are running on, and which layer owns what.
3. `03-opcoder/roadmap.md` + `backlog.md` — what is planned, what is deliberately not.
4. `03-opcoder/worklog.md` — what already shipped; do not re-litigate it.
5. `01-system/skills/` — the detailed procedure for the job in front of you. Load the matching
   `SKILL.md` instead of improvising.
6. `02-process/` — the rules (evidence, ledger, language) and the release pipeline.

Rules while you are here:

- Fix broken behaviour; do not invent new screens or settings unless the user asks.
- Verify before you claim. A build is real when CI says `success`; an APK is real when its sha256
  matches the artifact.
- When you finish, append to `03-opcoder/worklog.md` and commit. That is how the next session
  starts warm instead of cold.
