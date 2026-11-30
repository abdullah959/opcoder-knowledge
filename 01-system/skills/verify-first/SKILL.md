---
name: Verify First
description: Never answer a question about the past or about system state from memory alone. Use whenever the user asks what happened, why something changed/disappeared/failed, what was installed, deleted, configured, or who said what; whenever memory conflicts with the current system; and whenever a claim would blame a cause ("because X", "it got deleted by Y", "you never told me"). Runs hermes.recall for evidence before writing one word of the answer.
metadata:
  version: "1"
---

# Verify First

Memory is a **cache**. The transcript is the **truth**.

A memory entry can be stale, half-remembered, or invented by a previous turn.
Answering from it without evidence is how an agent confidently says
"it disappeared for some reason" when the user literally asked for it to be
deleted.

## The rule

> If the answer depends on **what happened**, **what exists**, or **who said
> what** — run `hermes.recall` first. No evidence, no claim.

Memory is allowed to *suggest* where to look. It is never allowed to be the
proof.

## When this triggers (almost every "why" question)

- "X kothay gelo?", "why did X stop working?", "who deleted/installed/changed X?"
- "what version / which port / which path / which model is configured?"
- "did I tell you ...?", "I never asked for that", "amar kotha mone nei?"
- any statement that assigns a **cause** or a **blame** to an event
- any claim about a previous session, an interruption, or lost work
- whenever two memory entries disagree, or a memory entry has no `src=`
- before writing "probably", "maybe it was", "seems like the reason is"

Do **not** trigger for: general knowledge, code you can read right now, or
things the user is stating for the first time in this message.

## Protocol

1. **Search the record** (cheap, ~1s):

   ```bash
   python3 ~/.config/opencode/skills/hermes-memory/scripts/recall.py verify "<keywords>" --limit 30
   ```

   or through the tool: `hermes.recall({ mode: "verify", query: "<keywords>" })`.

   Use the *distinctive* words, not the whole sentence: `omniroute uninstall`,
   `port 20128`, `apk signing`, the file name, the error text.

2. **Read the lines, not the vibe.** Each line carries
   `MM-DD HH:MM KIND session snippet`. Kinds:
   - `USER` — the user's own words → strongest evidence of intent
   - `TOOL` — a command that was actually run
   - `OUT` / `SHELL` — the real output of that command
   - `LOG` — server-side events (with real timestamps)
   - `AI` — what an agent claimed at the time → *a claim, not proof*
   - `MEM` — the cache → weakest, never proof by itself

3. **Precedence when sources disagree**

   ```
   USER words  >  TOOL/OUT/LOG  >  AI statement  >  MEM entry
   newest primary evidence beats older secondary notes
   ```

4. **Narrow with the timeline** when order matters:

   ```bash
   recall.py timeline "<keywords>" --limit 40
   ```

5. **Answer in one of three shapes**

   - **Verified** — quote the line: *"তুমি নিজেই 17:42-এ বলেছিলে: '...uninstall kore
     dao' — তাই আমি মুছেছিলাম (verified, ses_e3ebed25)."*
   - **Contradicted** — memory says A, record says B → say the record wins and
     mark the memory entry as superseded (`hermes.memory` save a correction).
   - **Unverified** — say so plainly: *"আমি verify করতে পারিনি — log/DB-তে কিছু
     পাইনি। X দরকার হবে।"* Never fill the gap with a guess.

6. **Write back what you learned** (only after verifying):

   ```bash
   memory.py add --kind lesson --confidence high \
     --text "Omniroute was uninstalled on 11-11 17:42 by user request (src=ses_e3ebed25:msg_...)"
   ```

   Every saved claim about the past must carry `src=<session>:<message>` so the
   next session can re-check it instead of trusting it.

## Anti-patterns (do not do these)

| ❌ Never | ✅ Instead |
|---|---|
| "It probably got deleted by a reset" | search, then quote or say unverified |
| trusting `projects.md` for current state | check config/files/DB now |
| "you never asked for that" | search `USER` lines for the request |
| re-explaining a past decision from summary | read the actual message |
| giving a cause without a line that states it | give facts only, ask for the missing piece |

## Worked example (real case)

Question: *"omniroute kothay gelo?"*

Wrong (memory-only): "the app is gone, probably the rootfs layer was
re-extracted".

Right (`recall.py verify "omniroute uninstall"`):

```
11-11 17:42  USER  ses_e3ebed25  Tomar system theke omniroute uninstall kore dao,
11-11 17:43  AI    ses_e3ebed25  Uninstall complete! ✅ ... Omniroute ekhon Termux e chalche (port 20128)
```

Answer: *"তুমি নিজেই uninstall করতে বলেছিলে, আর আমি সেটা করেছিলাম — \(verified\)।"*

Cost of checking: **0.7 seconds**. Cost of not checking: the user stops
trusting every answer.
