# Worklog

Newest first. Every shipped version has the facts that can be checked again.

## 2026-12-02 — "Skills from MCP servers" root cause: an old engine, not a failed save

Verified end to end on the phone (`192.168.0.167:8022`), app 0.3.33, web UI 2.8.2. This corrects
the 2026-12-01 entry below, whose "why the save fails" was unverified and turned out to be wrong.

- The save was working all along. `PUT /api/config/skill-mcp {"enabled":true}` answered
  `{"success":true,"changed":true}`, and the raw `/root/.config/opencode/opencode.json` gained
  `"experimental": {"mcp_skills": true}`.
- The failure was on read-back: `/api/config` reported `experimental: null` for that same file.
  The Skills switch is drawn from `/api/config` (`l.experimental?.mcp_skills === true`), so it
  rendered unchecked while the file on disk was correct. That is the "mark comes back off".
- Cause: the engine under the UI was OpenCode **2.2.7**, six weeks behind the **2.8.2** web UI. A
  byte scan of the whole 253,873,144-byte `/root/.opencode/bin/opencode` found `mcp_skills` and
  `mcp_events` nowhere (all 31 x 8 MiB ranges fetched, zero hits). A 2.2.7 config serializer does
  not know the key, so it drops it from the document the API returns.
- Fix, using the web UI's own upgrade route — no new OPcoder UI and no Kotlin change:
  `POST /api/opencode/upgrade` answered `{"success":true}` in 38 s. The binary grew to
  270,060,536 bytes, and the same full scan found `mcp_skills` at offset 121,627,172 and `2.4.3`
  at 123,541,328.
- After `POST /api/config/reload` (it drops connections, then recovers), `/api/opencode/version`
  is 2.4.3 and `/api/config` returns `{"mcp_skills": true}`.
- Round trip verified both directions: `enabled:false` -> `mcp_skills: false`, `enabled:true` ->
  `mcp_skills: true`; `/api/config` mirrors each immediately.
- Browser check on the phone's Settings -> Skills pane (Playwright over the SSH tunnel), after two
  service restarts (`startedAt 2026-12-02T16:06:59Z` and `2026-12-02T16:25:34Z`): the switch stays
  `aria-checked="true"`. Screenshot: `screenshots/2026-12-02-phone-skills-mcp-on.png`.
- The remaining risk is version drift, not the switch: the fix lives in app data (the upgraded
  engine binary). `LayerCatalog` still ships the OpenChamber 2.1.0 layer and an older engine, so a
  runtime reset or reinstall rolls both back and breaks the switch again. 0.3.34 item 0 now covers
  the engine as well as the web UI.

## 2026-12-01 — "Skills from MCP servers": what the switch does

- The OpenChamber 2.8.2 Settings → Skills sidebar contains one switch with the label
  "Skills from MCP servers" and the help text: "Lets connected MCP servers offer skills to agents.
  A server that offers skills stops adding its own instructions to the prompt. Experimental in
  OpenCode." (`settings.skills.sidebar.mcpSkills`/`mcpSkillsInfo` in the web bundle).
- It is not a per-skill bookmark. It writes `experimental.mcp_skills` into the user's
  `opencode.json` through `PUT /api/config/skill-mcp`; the web code reads the value back from
  `/api/config` and **reverts the switch if the save fails**. That is why a mark can appear and
  then unmark itself.
- Upstream, MCP skills are experimental behind this flag; PR anomalyco/opencode#66731 adds an
  approval prompt once per skill version (a changed file makes a new hash and asks again), and
  #65188 adds per-session MCP/skill switches on the new-session page.
- OPcoder has no `mcp_skills` reference in its own Kotlin: it relies on the web UI and the user
  config at `/root/.config/opencode/opencode.json`. Why the save fails on the phone is **not
  verified**: WiFi changed again (local IP 192.168.0.165), no SSH host answered on port 8022 in
  the local /24. The agent machine's own config has `experimental.mcp_skills: true`.

## 2026-12-01 — on-device check (phone back on a new LAN IP)

- Termux sshd answers at `192.168.97.59:8022`; the old `192.168.32.13` is gone after the Wi-Fi
  change and `/root/.phone-target` now holds the new address. Android 15 denies Termux
  `/proc/net/tcp` and `/Android/data`, so ports had to be probed over HTTP.
- Installed app: `pm path app.opcoder` → base.apk, 13,026,620 bytes, sha256
  `7411f29c474ad94e6006d09d674033366decfaeef4a397876df0a2aa02fb843b` — byte-identical to the
  0.3.33 release asset. The phone runs 0.3.33.
- **Corrects the sidebar entry above:** the APK still ships the 2.1.0 download layer, but the live
  runtime is not 2.1.0. `http://127.0.0.1:4096/api/version` (OPcoder's default agent port,
  `OpCoder.DEFAULT_AGENT_PORT`) answers `openchamberVersion: 2.8.2`, started 10:41Z today. The
  in-app upgrade was applied, so the 2.6–2.8.2 sidebar features are present on the phone. The real
  risk is the opposite one: a fresh install or runtime reset lays down 2.1.0 and takes them away.
- Therefore moving `LayerCatalog.OPENCHAMBER` to a 2.8.x layer, or running the update right after
  install, outranks the cosmetic items in the 0.3.34 plan. 2.8.2 runs on this rootfs's Node 22.23.2
  even though the package declares `node >=24.14.0`.
- Not verified from Termux: the opencode CLI version inside the app runtime and free space of the
  private 3 GB rootfs.

## 2026-11-21 — 0.3.33 shipped

- Released from `01e3762` (CI run `44932810547`, success). APK `OPcoder-0.3.33.apk`, 13,026,620
  bytes, sha256 `7411f29c474ad94e6006d09d674033366decfaeef4a397876df0a2aa02fb843b`, matching the
  GitHub asset digest. Package `app.opcoder`, versionCode 39 / 0.3.33, minSdk 32, targetSdk 36.
- Signer certificate SHA-256 is `ef285c479ad9266c632d762b73be2b36a3d59ce6acfdc8ef07831cedf1a9e218`,
  identical to 0.3.32, so it installs over the previous build without losing app data.
- What it changed: external sign-in links open Chrome, the `/auth/callback`, `/oauth/callback` and
  `/callback` routes exist again, `singleTask` brings the browser back to the chat, and a dead
  WebView renderer is rebuilt in place instead of showing a white screen.
- What it did **not** include, and still needs 0.3.34: knowledge auto-sync, the accent-colour
  preference, release notes generated from this worklog, and emoji replaced by line art. The
  shipped dex still pins the OpenChamber 2.1.0 layer, so the 2.2.0–2.8.2 sidebar work is absent.

## 2026-12-01 — the sidebar: what upstream shipped, what OPcoder runs

- Read the upstream notes, not a summary of them: OpenChamber `CHANGELOG.md` on `main` and the
  GitHub releases for `openchamber/openchamber`, plus OpenCode `CHANGELOG.md` for v2.4.3.
  Sidebar work is the biggest theme of the last six weeks: 2.6.0 (build your own sections, group
  projects), 2.7.0 (folders in every list, Move to folder on every row), 2.7.1 (Pages section,
  multi-select In work), 2.8.1 (date headings, hide subagents, pinned/subagent options),
  2.8.2 (waiting sessions move up and get a mark, collapsed projects show activity, agents file
  sessions into folders). OpenCode v2.4.3 adds an Automations view reachable from the sidebar.
- Verified on the machine the agent itself runs on: `/api/version` answers
  `openchamberVersion 2.8.2`, the CLI is `opencode v2.4.3`, Node is v22.23.2. So every sidebar
  item above is present there, and 2.8.2 answers on Node 22 even though the package declares
  `node >=24.14.0` — the declaration is a warning, not an install gate.
- Verified for the app: the newest release is `v0.3.33` (2026-11-21), asset
  `OPcoder-0.3.33.apk`, 13,026,620 bytes, sha256
  `7411f29c474ad94e6006d09d674033366decfaeef4a397876df0a2aa02fb843b`. Its
  `LayerCatalog.kt` still pins `arm64-v8a-openchamber.7z` from
  `v2026.10.02-openchamber-2.1.0`, so the chat UI inside OPcoder is 2.1.0 and none of the
  2.2.0–2.8.2 sidebar work is in the shipped APK.
- The app is not stuck there: Hub → Check engine versions reads `/api/version`, compares it with
  `registry.npmjs.org/@openchamber%2fweb/latest` (2.8.2 today), and Upgrade runs
  `openchamber update` inside the rootfs. What the phone actually runs could not be confirmed —
  `ssh` to `192.168.32.13:8022` timed out, so treat the phone number as unknown until it is
  reachable.

## 2026-11-30 — completeness audit of the copy

- Compared the source skills directory with the published tree file by file: 78 files absent, all
  accounted for — 54 fonts, 1 PDF, 2 `*.bak`, 1 prebuilt binary, and the 20 memory files that live
  in the private repository. No skill lost a file it needs.
- Added `ui-styling/canvas-fonts/` (54 `.ttf` + 27 OFL licences, 5.6 MB) so the canvas designs do
  not fall back to substitute fonts. Added `01-system/skills/EXCLUDED.md` naming the three
  deliberate exclusions and what each costs.
- Fixed two documentation slips found during the audit: the README no longer points at a
  non-existent `05-memory/` folder, and the map lists the folders in reading order.
- Checked 239 path references inside the docs; every missing one was a placeholder
  (`<name>/SKILL.md`), a file inside the app source, or a private memory file — no broken pointer
  to a file in this repository.
- Counts cross-checked against the tool that produced them: 32 skills, 10 MCP servers, 5 providers.

## 2026-11-30 — instructions the app can actually follow

- Added `START-HERE.md` (root): who the agent inside the app is, five non-negotiable rules, the read
  order, where everything lives, how to reach Termux, and how to close a task. `AGENTS.md` at the
  root points to it, so any harness finds it first.
- New `05-playbook/`: `next-tasks.md` (0.3.33 with acceptance criteria), `termux-phone.md` (Termux
  from the build machine over SSH and from inside the app on `127.0.0.1:8022`, plus every failure
  mode), `github-without-gh.md`, `skills-index.md` (which of the 32 skills to load, and when).
- New `tools/kb`: `sync`, `status`, `log`, `push`, `export` in plain bash over `git`. No GitHub CLI.
  The token, when one exists, goes to an askpass helper — never into a URL, `ps` or an error
  message; without a token it writes a patch to `~/.opcoder/outbox` instead of failing.
- Verified locally: `bash -n` clean; `kb sync` cloned the public repo into a clean `HOME`; `kb log`
  inserted a dated section above the previous entry; `kb push` without a token produced
  `.patch` + `.bundle`; a deliberately invalid token failed with "Authentication failed" and the
  token string appeared 0 times in the output; `git ls-remote` through the askpass helper returned
  `refs/heads/main` for the real repository.
- Reason for the helper: the app's rootfs has `git` but no `gh`, and the agent inside the app
  reported it could not publish. Reading never needed a credential; writing needs a token, which
  `gh` would need too. Nothing here depends on `gh` any more.

## 2026-11-30 — the system itself published to GitHub

- `abdullah959/opcoder-knowledge` (public) created and pushed: 384 files, 8.6 MB, 32 `SKILL.md`.
  Contains `00-index`, `01-system` (profile, tools, 10 MCP servers, 5 providers, skills, commands),
  `02-process` (rules, build pipeline, memory, publishing, archived plans), `03-opcoder`
  (architecture, roadmap, backlog, worklog, releases, self-knowledge) and `04-knowledge`.
- `abdullah959/opcoder-brain` (private) created and pushed: 404 files, same tree plus `04-memory`
  (`USER`, `profile`, `preferences`, `projects`, `lessons`, `MEMORY`, `DIGEST`, `TASKS`,
  `journal/2026-11`, `archive/`).
- Secret scan run over both trees before the push: one live value found in `TASKS.md` and in
  `journal/2026-11.md` (an OmniRoute key recorded inside a task title) and replaced with
  `sk-REDACTED-omniroute-key`. Every other hit was a documentation example.
- Verified from the remote, not the working tree: public clone works with no credential and has no
  `04-memory`; private reports `private: true`; the pushed `TASKS.md` contains the redaction marker
  and none of the original value.
- Not done yet: the app-side half — `AgentService` cloning the public repo into
  `/root/.opcoder/knowledge` at start, and the pointer block in the runtime's `AGENTS.md`. That is
  the first item of 0.3.33, not part of this publication.

## 2026-11-16 — 0.3.32 shipped

- Source commit `87ee400` on `main` (fixes on top of `a70c9db`).
- CI run `43797016582` — `completed success`.
- APK `OPcoder-0.3.32.apk`, 13,024,132 bytes,
  sha256 `1e964696c7457bba76f14f3badedbcb1ae85135292b7b7d0c6e6fc338102e2a7`.
- Released in `opcoder-releases` tag `v0.3.32`; the downloaded asset's sha256 equals the CI hash.
- Signer certificate SHA-256 `ef285c479ad9266c632d762b73be2b36a3d59ce6acfdc8ef07831cedf1a9e218`
  — identical to 0.3.31, so it installs over it with data intact.
- Verified inside the APK: `Computer` panel title, 40 px FAB, reduced shadows, outside-tap handler,
  one Browser row + ✕, `OPcoder Hub`, protection dialog strings, `background_protect`,
  `OPcoder:turn`, `Finished turns`, `Turn finished`, Providers / MCP servers / Skills rows.

### Known gaps at that moment

- Release notes describe haptics only; the panel/hub/notification work is undocumented there.
- Emoji still appear in the tunnel buttons (`⚡ Start Public Tunnel`, `📋 Copy Link`) and in a few
  Settings rows; the rule is line art only.
- Not installed on the device at the time of writing — the phone was not reachable over SSH.

## 2026-11-15 — first 0.3.32 attempt failed

- Commit `a70c9db` failed `:app:compileReleaseKotlin` with four groups of errors: haptics type
  mismatches (`Waveform` vs `Preset`), `IntArray?.orEmpty()`, a missing `track()` helper, and
  `GradientDrawable.setColor` receiving a hex string.
- Fixed in `87ee400` (substitute table, mixed fallbacks, track helper, dot colour).

## 2026-11-13 — 0.3.31 shipped

- CI `43501712035`, run on `198e654`. The panel stopped floating over dialogs and the reasoning
  panel gained a fallback to the newest chats.
