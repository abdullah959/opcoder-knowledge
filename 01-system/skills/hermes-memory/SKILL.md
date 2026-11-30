---
name: Hermes Memory
description: Hermes-style memory (5 planes: capped facts, transcript recall, verification, skills, reflexion) and self-learning for this user. Use at the start of a session to recall who they are and how they want answers, whenever they reveal a preference, correction, or project fact ("remember", "forget", "as usual", "you know me", "amar preference"), when resuming interrupted work, and at the end of a working day to consolidate and evolve the skill.
metadata:
  version: "5"
---

# Hermes Memory

Five memory planes (Hermes-Agent design), one notebook:

1. **Fact memory** — `memory/USER.md` (cap 1,375 chars) and `memory/MEMORY.md`
   (cap 2,200 chars): small, curated, injected into every turn. When a write
   would exceed a cap it **fails and returns the current entries** so the agent
   consolidates itself — nothing is silently deleted (`scripts/facts.py`).
2. **Session recall** — the transcript database is the truth. `scripts/recall.py`
   searches `opencode.db`, shell outputs and the server log and returns
   timestamped evidence lines with session ids.
3. **External providers** — not used on this phone (no embeddings; FTS5 + LIKE
   is enough and costs no storage).
4. **Compression** — OpenCode v2 compacts long sessions itself; its summary
   stays in the transcript and is searchable like everything else.
5. **Skills** — procedural memory in `~/.config/opencode/skills/*/SKILL.md`,
   loaded only when needed (`scripts/skills.py`, `hermes.skill`).

The plugin (`~/.config/opencode/plugins/hermes-memory`) runs inside OpenCode:

- reads every mid-run message with **cheap deterministic patterns only** (stop / pause / status /
  ordinary) and picks the delivery mode: `steer`, `queue_task`, `cancel` or `pause`. It makes **no
  model calls** and posts **no chat message at all** — a mid-run message is steered into the running
  turn, whose reply is the one answer the user sees. It does not even post the confirmed
  cancel/pause: `ctx.session.synthetic()` is admitted by the runtime as an input item (delivery
  `steer`), so the agent *answers* it and the user gets a second reply for the same stop. The
  interrupt is recorded in the task file and logged; the user's own message is the only input,
- keeps **no queue of its own** — OpenCode's inbox holds messages, `steer` is the runtime checkpoint,
- tracks one task record per task id in `memory/.state/tasks/<taskID>.json`
  (status, current step, checkpoint, action log),
- injects facts, the work ledger, `<hermes-resume>` and `<hermes-queue>`,
- queues *corrections* as "verify me" hints instead of writing blind memories,
- records interruptions and session history,
- exposes `hermes.memory`, `hermes.recall`, `hermes.skill`, `hermes.task`.

**Golden rule:** memory is a cache, the transcript is truth. Verify, then answer;
write after learning, never invent.

```bash
HS="$HOME/.config/opencode/skills/hermes-memory"
M="python3 $HS/scripts/memory.py"
R="python3 $HS/scripts/recall.py"
F="python3 $HS/scripts/facts.py"
K="python3 $HS/scripts/skills.py"
S="python3 $HS/scripts/sessions.py"
```

## 0. Verify before answering

Any question about the past, about current state, or about who said what goes
through `hermes.recall` (or `$R verify "<keywords>"`) **first**. Quote the line
or say it is unverified. Kinds: `USER` > `TOOL/OUT/LOG` > `AI` > `MEM`.
See the `verify-first` skill for the full protocol.

## 1. Recall

The plugin already injects a compact digest on every request. Read more when the
task is personal, project-related, or starts with "you know me":

```bash
$M recall --brief     # digest: profile, prefs, projects, lessons, tasks
$M task list          # unfinished / interrupted work
$S list --days 7      # past sessions
$S show <sessionID>   # one past conversation
```

Apply what you read **silently**. Never open with "according to my memory".
If a stored preference conflicts with the live instruction, the live one wins —
then update the store (§3). Never claim to remember something that is not in the
files; say it is not written down and ask.

## 2. Capture

| Moment | Command / tool |
| --- | --- |
| Preference, style, rule for how to work | `hermes_memory save kind=pref` |
| Correction, or something that worked/failed | `kind=lesson` |
| Stable fact about them, setup, goals | `kind=profile` / `project` |
| Notable event today | `kind=journal` |

```bash
$M add --kind pref --confidence high --tags tone,language \
  --text "Wants Bangla-English mix with emojis, plain language, detail"
$M add --kind lesson --confidence high --tags rea \
  --text "Explain what tool output means before pasting it"
```

Rules:

- One idea per entry; understandable in six months without the transcript.
- `high` = said twice or stated firmly, `med` = once, `low` = inference.
- Duplicates merge automatically (`x2`, `x3`); never hand-dedupe.
- Never store passwords, keys, tokens, private keys, or full file contents.
- Never overwrite the user's own prose in `memory/*.md`; append through the script.

## 3. Correcting and forgetting

- Wrong memory → save the corrected version plus a `lesson` naming the old belief.
- "Forget that" → `$M search "..."`, remove just that bullet, confirm what went.
- Ambiguous → ask one short question before saving.

## 4. Never lose work (interrupt protocol)

How it works, layer by layer:

1. **One controller** (`interruption.ts`) classifies the message and decides:
   - **status** — answered right away in a side note (`⚡ Quick answer`); the running
     turn keeps going and is told not to repeat the answer.
   - **change** — saved as a pending change and steered into the running turn at the
     next step boundary; task id, step and action log are preserved.
   - **new task** — gets its own task record and waits in OpenCode's inbox; the running
     task is never overwritten.
   - **stop / pause** — asks the runtime to interrupt. A stop is only called
     *cancelled* after the runtime confirms it; before that the report says
     "requested, not confirmed". If a blocking tool is mid-call, the stop is applied
     at the next safe checkpoint (before the next tool starts).
     A control command must be a **short imperative aimed at the agent** ("stop",
     "thamo", "kaj thamiye dao", "pause"). A message that only *mentions* stopping is
     not an order and must never kill a turn: describing the bug
     ("agent kaj thamiye ditesilo"), asking about it ("kaj bondho hoye jacche keno"),
     or negating it ("chere dao na") all keep the work running. An unconfirmed
     control is dropped after 10 minutes, and a stop while nothing is running leaves
     no pending control behind (both used to kill the *next* turn at its first tool
     call — that was the "agent stops by itself" bug).
   - **ambiguous** — one short clarifying question, no guessing.
   Delivery values are only `steer` and `queue` (the API has no other value); the
   plugin keeps **no queue of its own**, so a 72-message pile-up cannot happen again.
2. **Task state** (`memory/.state/tasks/<taskID>.json`): status
   (`queued/running/paused/completed/cancelled/failed`), current step, checkpoint,
   action log (tool + status + time), pending changes, and `answered` message ids.
3. **Checkpoints and idempotency:** tool hooks (`execute.before` / `execute.after`)
   save the step and the action log. On resume, `renderResumeText` lists what is
   already done, so a deploy/write/payment is not repeated.
4. **Shared ledger** (`memory/TASKS.md`): a human-readable mirror of the task records,
   with optional `· id: <taskID>` links; legacy words `open/done/parked/interrupted`
   still parse.
5. **Recovery:** a task still `running` after 30 minutes (app closed) becomes
   `failed` (resumable), never `cancelled`. A turn interrupted by nobody's request
   also becomes `failed`, not `cancelled`.
6. **Injection:** every model request carries `<hermes-queue>` (current task + step +
   queued task). `<hermes-resume>` appears **only when the user explicitly asked to
   resume** — an old interrupted entry can never hijack a new request again.

Your habits:

- `hermes_task start` before multi-step work, `hermes_task step` after each milestone.
- Read `<hermes-resume>` first thing. Say one short line that you are resuming, then
  continue from `NEXT` — never redo finished parts.
- If the user clearly changed direction: `hermes_task park`, say so, then switch.
- If two things are pending: state which one you continue and why.
- `done` only when it is genuinely finished. Never silently drop work, never pretend
  an interruption did not happen. Never claim "cancelled" before the runtime confirms.

## 5. Self-evolution ladder

1. First correction → `lesson`.
2. Same correction again → matching `pref` becomes `high` (merging does this).
3. Third time, or a durable workflow change → edit this file, then:

   ```bash
   $M changelog --note "promoted queue-delivery into a hard rule"
   ```

   `changelog` bumps `metadata.version` and appends to `CHANGELOG.md`.

Guardrails: one change at a time, keep this file under ~250 lines, rewrite rules
instead of deleting them, and ask before structural rewrites. Verify with `$M doctor`.

## 6. Session memory

Past conversations are readable, so memory can cover sessions that already ended:

```bash
$S list --days 3                                   # what happened lately
$S search "backup" --days 14                       # find an old topic
$S import --days 3 --max-sessions 5                # dump to memory/session-imports/
```

`import` writes raw transcripts. Then **mine** them: read the file, and save only
durable facts with `add` (`profile`, `pref`, `project`, `lesson`). Raw transcripts
stay out of the digest so the injected context stays small.

## 7. Daily consolidation

At the end of a work block, or on "update yourself" / "nijeke update koro":

```bash
$M add --kind journal --text "what was built, decided, learned (2-4 lines)"
$M task list          # anything unfinished should be parked or kept open
$M prune --days 90    # archive stale low-confidence entries
$M recall --write     # refresh memory/DIGEST.md
$M stats
```

Then evolve (§5) only if a real pattern emerged.

## 8. Failure modes

- Reciting memory unprompted, or making it feel like surveillance.
- Saving everything; the store must stay readable on one screen.
- Treating an old memory as stronger than the user's live words.
- Starting a new task while an unfinished one silently disappears.
- Hand-editing files in bulk instead of using the scripts.

## Quick reference

```text
memory/profile.md          who they are, how they learn, setup
memory/preferences.md      how to answer and work
memory/projects.md         current goals and threads
memory/lessons.md          corrections and what worked
memory/TASKS.md            open / queued / interrupted / parked / done work
memory/.state/runs/        per-session run + waiting-prompt state
memory/sessions.md         one line per session (plugin-written)
memory/journal/YYYY-MM.md  dated log
memory/session-imports/    raw session dumps, mined then ignored
memory/DIGEST.md           generated fast-read summary
CHANGELOG.md               history of skill self-updates
```

`memory.py`: `init · add · search · recall · task · stats · prune · changelog · doctor`
`sessions.py`: `list · show · import · search`
