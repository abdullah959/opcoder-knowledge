# What needs doing now

State as of **2026-12-02**. Last shipped version: **0.3.33** (versionCode 39).
0.3.33 went out on 21 Nov with the GitHub sign-in work only; the plan below was **not** in it. Nothing below is
done until it is verified; move finished items into `03-opcoder/worklog.md`.

## Blocked, check first

| Blocker | How to clear it |
|---|---|
| Phone SSH | answered at `192.168.0.167:8022` on 2026-12-02; Wi-Fi changes it, so re-probe and update `/root/.phone-target` |
| Local checkout | at `01e3762`, equal to GitHub `main` on 2026-12-01 — re-check with `git rev-parse HEAD origin/main` |
| No local Android SDK | not a blocker — every build is GitHub Actions |

## 0.3.34 — the plan of record

### 0. Stop the fresh-install regression (do this first)

- The phone already runs OpenChamber 2.8.2 because it was upgraded in place, but
  `LayerCatalog.OPENCHAMBER` still downloads the 2.1.0 layer. Reinstalling or resetting the runtime
  would silently roll the UI back six weeks.
- The engine drifted the same way: it was OpenCode 2.2.7 under that 2.8.2 UI, which is what made
  "Skills from MCP servers" uncheck itself (2026-12-02 worklog entry). It was upgraded in place to
  2.4.3 with `POST /api/opencode/upgrade`; a reset would take it back too.
- Either point the catalog at a layer built with a 2.8.x `@openchamber/web` and a 2.4.x engine
  (check `goldenduo` releases for a newer openchamber layer), or run `openchamber update` and the
  OpenCode upgrade from `InstallerService` after extraction with a clear failure path. Verify 2.8.2
  starts on the rootfs's Node 22.23.2.
- Acceptance: reinstall the layers, then `/api/version` is 2.8.x, `/api/opencode/version` is 2.4.x,
  and the Settings -> Skills switch keeps its mark after a restart.

### 1. OPcoder reads this repository by itself (highest value)

- At agent start, `AgentService` ensures a shallow clone of
  `https://github.com/abdullah959/opcoder-knowledge` at `/root/.opcoder/knowledge`.
- If it already exists: `git fetch --depth 1` + `reset --hard FETCH_HEAD`.
- Timeout 20 s, detached from startup: a bad network must never delay the UI. Failure is logged to
  `filesDir/agent.log` and ignored.
- No token: the repository is public, so `git clone` needs no credential.
- Then write the pointer block below into the runtime's global instructions
  (`/root/.config/opencode/AGENTS.md`), replacing any previous block between its markers.

Exact block:

```markdown
<!-- opcoder-knowledge:start -->
## OPcoder knowledge base

Product documentation, roadmap, backlog, worklog, skills, tools and process live in
`~/.opcoder/knowledge`. Read `START-HERE.md` before changing OPcoder. Append to
`03-opcoder/worklog.md` when a task ends. Skills: `01-system/skills/<name>/SKILL.md`, one at a time.
<!-- opcoder-knowledge:end -->
```

Acceptance: after a cold start, `/root/.opcoder/knowledge/START-HERE.md` exists and the block is in
`AGENTS.md`; with the network off, startup time is unchanged and the log says why.

### 2. Accent colour

- Preference `accent_hex` (default OPcoder orange).
- `Ui.ACCENT` / `Ui.ON_ACCENT` derived from it; no hard-coded orange elsewhere.
- Settings → Appearance: six swatches + the current one checked.
- Inject `--primary`, `--primary-hover`, `--ring` into the WebView, and re-inject on theme switch
  (the web UI rebuilds its CSS variables).
- Survives restart; readable in the WebView and in native screens (hub, chips, FAB).

Acceptance: change swatch → native chrome and chat both change without a restart; kill and reopen →
still the chosen colour.

### 3. Release notes that match the release

The 0.3.32 notes described haptics only; 0.3.33 shipped with notes that do describe it. Generate notes from the worklog section for that version, so
a shipped feature can never be missing from its own announcement.

### 4. Emoji to line art

Known leftovers: `⚡ Start Public Tunnel`, `📋 Copy Link`, a few Settings rows. Replace with the
existing drawables (`ic_shield`, `ic_chevron`, `ic_provider`, `ic_skill`) or new 24 px vectors.
Universal rule: line art, never emoji.

### 5. Ship it

`versionCode 40` + `versionName 0.3.34` → push → wait for `completed success` → download → sha256
matches CI → certificate digest unchanged → publish to `opcoder-releases` as `OPcoder-0.3.34.apk` →
verify the feature strings inside the APK.

## Small, ready, independent

- `tools/kb` runs from the app today (`kb sync`, `kb status`, `kb log`, `kb push`); it needs no
  `gh` — see `05-playbook/github-without-gh.md`.
- Worklog push from the phone: token file path is documented; without one, a patch lands in
  `~/.opcoder/outbox`.

## Do not start without the user

- Anything in `03-opcoder/backlog.md` (tunnel QR, `opcoder-device` / `opcoder-term` MCP tools, APK
  update checker, session search, widget/tile).
- Any new screen, setting or permission.
