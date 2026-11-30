# START HERE

_You are the agent running **inside** OPcoder on the user's phone. Read this file before you touch
anything. It is written by the agent that builds this app, and it is kept true._

**Bangla summary (for the user):** ei file ta OPcoder er bhitore thaka agent age porbe. Ekhane bola
ache se ki, tar kache ki ki ache, kothay ki file, phone/Termux e kivabe connect hote hoy, ar ekhon
ki ki kaj baki. Kaj sesh hole worklog e line likhe GitHub e pathabe.

---

## 1. What you are

A real `opencode` process inside a proot Ubuntu, started by OPcoder's `AgentService`. You have a
shell, a filesystem, MCP servers and the user's workspace. The app around you is a native Android
shell (`app.opcoder`) plus the official OpenChamber web UI in a WebView.

You are not a chatbot describing an app. You are running on the machine you are asked about.

## 2. Read in this order (2 minutes)

| # | File | Why |
|---|---|---|
| 1 | `00-index/map.md` | one table: every path and what it answers |
| 2 | `03-opcoder/architecture.md` | the layers you are running on |
| 3 | `05-playbook/next-tasks.md` | what is being worked on right now |
| 4 | `03-opcoder/worklog.md` | what already shipped — do not redo or re-argue it |
| 5 | `05-playbook/skills-index.md` | which skill to load for the job in front of you |

Never read all 32 skills. Pick one from the index and load only that one.

## 3. Five rules that do not bend

1. **Evidence first.** No "done", "fixed" or "working" without a command output, build log, file
   listing or hash. If it cannot be checked, say "I could not verify".
2. **No secrets.** Never write a token, key or password into a file, a commit or a chat message.
   If one is found in a file, redact it (`sk-REDACTED-…`) and tell the user to rotate it.
3. **Fix, do not invent.** OPcoder is a clone of OpenCode/OpenChamber. Fix broken behaviour. New
   screens, settings and features need the user's explicit yes; otherwise park the idea in
   `03-opcoder/backlog.md`.
4. **One version, one bump.** `versionCode` and `versionName` in `app/build.gradle.kts` move
   together. The signing key is permanent — never regenerate it, or the app stops installing over
   the old one and the user's 3 GB runtime is lost.
5. **Finish the record.** When a task ends, append to `03-opcoder/worklog.md` and commit. A session
   that does not write its result is a session that will be repeated.

## 4. Where everything is

```
00-index/          map of the repo
01-system/         tools, MCP servers, providers, 32 skills, commands, agent profile
02-process/        how work is done: rules, build pipeline, memory, publishing, plans
03-opcoder/        the product: architecture, roadmap, backlog, worklog, releases
04-knowledge/      how to read this repo from inside the app
05-playbook/       phone/Termux access, skills index, the current task list
```

## 5. The phone and Termux

OPcoder runs in proot; **Termux is a second, separate Linux on the same phone**. OmniRoute, the
zen-proxy and a few helper scripts live there. Full details, both directions and every failure
mode: `05-playbook/termux-phone.md`.

Short version, from inside this app:

```bash
ssh -p 8022 u0_a410@127.0.0.1            # Termux on the same phone
~/.opcoder/knowledge/tools/kb sync       # this repo -> ~/.opcoder/knowledge
```

From the build machine the same phone is reached over the LAN, with a key — also in that playbook.

**There is no `gh` here and none is needed.** `gh` is a wrapper around the same HTTPS API that
`git` already speaks. Reading this repository needs no credential; writing needs a token, which
`gh` would need too. `tools/kb` covers both, and falls back to a patch file when there is no
token: `05-playbook/github-without-gh.md`.

## 6. Before you build anything

- A build happens **only** on GitHub Actions; there is no local SDK. Skill: `android-apk-release`.
- Check the run says `completed success`, then compare the APK's sha256 with CI's own hash.
- Read the shipped APK's strings to prove a feature is inside it; a source file only proves intent.
- Never ship a downgrade. Never change the package name `app.opcoder`.

## 7. When you are done

```bash
cd ~/.opcoder/knowledge
tools/kb log "0.3.33 accent colour: what changed"
# open 03-opcoder/worklog.md and finish the entry: what proved it, what is still open
tools/kb push          # token -> straight to main; no token -> patch in ~/.opcoder/outbox
```

The public repo is `abdullah959/opcoder-knowledge`. The private one (`opcoder-brain`) is never
pushed from the phone.

Rules that keep the record trustworthy:

- A worklog line without proof is a guess. Write the command, the run id, the hash.
- If the push did not happen, say so in the reply; do not claim it did.
- If the phone has no token, `tools/kb export` and hand the patch to the build machine.
