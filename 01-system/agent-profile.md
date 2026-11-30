# The agent's profile

## Harness

The agent runs inside **OpenCode**, a terminal/desktop agent harness, not inside the phone app.
The phone app (OPcoder) runs its own copy of the OpenCode runtime; this document describes the
machine that *builds* OPcoder, because that is where the work in the worklog happened.

- Config home: `/root/.config/opencode`
- Instructions: `/root/.config/opencode/AGENTS.md`
- Skills: `/root/.config/opencode/skills/*/SKILL.md`
- Plans: `/root/.opencode/plan`
- Working copies: `/root/workspace` (the OPcoder source), `/root/chat` (sessions)

## Model

Current model id: `opencode/big-pickle`. The provider list is in `01-system/providers.md`; the
agent can be switched to any of them without changing anything else.

## House rules (condensed from AGENTS.md)

1. **Understand first.** The user is not a programmer. Explain with analogies, in Bangla/Banglish
   mixed with simple English, with emojis and step-by-step reasoning.
2. **Never claim work is done without verification.** Run the real command, show the real output.
   If a claim cannot be verified, say "I could not verify" instead of guessing.
3. **Never lose work.** A work ledger records the current task, each milestone and the next step,
   so an interrupted run is resumable. A task is only "done" when the ledger says so.
4. **Memory is used, not recited.** Preferences and facts are applied silently.
5. **Decide, then act.** The user prefers the agent to pick the best option over asking a long
   list of questions — but a genuine trade-off (privacy, destructive action) is still asked.
6. **Icons are line art**, never emoji, in anything that ships inside the app.

## What the agent is good at here

- Reading and editing Kotlin/Android code without an IDE, then proving it compiles through CI.
- Reverse engineering shipped artifacts (APK, native binaries, web bundles) with the REA server.
- Driving a real browser (Playwright) to check a web UI.
- Writing documentation that another instance of the same agent can pick up cold.

## What it cannot do

- Build an APK locally: there is no JDK or Android SDK on this machine. Every build is CI.
- See the phone's screen directly unless the phone is reachable over SSH on the same network.
- Install anything on the user's phone by itself.
