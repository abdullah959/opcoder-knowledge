# How work is done here

## The one rule that matters

**Evidence before assertion.** No "done", "fixed" or "working" leaves the agent without a command
output, a build log, a file listing or a hash to back it. If it cannot be checked, the answer says
so in those words.

Practical shape of that rule:

- A build is real when the workflow run says `completed success` and the APK's sha256 in the
  artifact matches the one downloaded.
- An APK is the right one when its versionName is read out of the binary, not out of the repo.
- A screenshot is proof of a UI; a source file is proof of intent.

## The work ledger

Multi-step work is recorded in a ledger (`hermes.task`): `start` with the full request, `step`
after each milestone, `done` only when the last milestone is verified. A run that gets cut off
leaves `[INTERRUPTED]` and the next session resumes it before anything else. Nothing is silently
half-finished.

## Order of operations for a code change

1. Read the file that will change, and the file that consumes it.
2. Make the smallest change that solves the stated problem.
3. Check what would break: imports, other call sites, resources, prefs keys.
4. Prove it: `node --check` for JS, a CI build for Kotlin.
5. Ship it: commit, push, wait, download, verify, publish, verify again.
6. Record it: worklog entry in this repo, memory entry if the fact is durable.

## Language

Bangla/Banglish mixed with simple English, emojis allowed, analogies for anything technical.
The user is curious, not a programmer: a correct answer that cannot be understood is a failure.

## Scope discipline

OPcoder is a clone of OpenCode/OpenChamber. Broken behaviour gets fixed; new screens and new
settings are not invented unless asked. Ideas that are good but not requested go to
`03-opcoder/backlog.md` instead of into the build.
