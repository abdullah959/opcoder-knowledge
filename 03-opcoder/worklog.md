# Worklog

Newest first. Every shipped version has the facts that can be checked again.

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
