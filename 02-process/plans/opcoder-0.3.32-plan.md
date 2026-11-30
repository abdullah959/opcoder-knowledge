# OPcoder 0.3.32+ — confirmed plan & backlog

Confirmed by user (2026-11-14):
- Panel name: **Computer**  (button icon = computer line art)
- Hub name: **OPcoder Hub** (keep)
- Approved new feature: **turn-complete notification**
- Everything else: noted here as backlog, not built yet.

## Steps

- [x] Plan written and confirmed (names + notification approved)
- [ ] 0.3.32 — panel fix + names
- [ ] 0.3.33 — turn-complete notification
- [ ] 0.3.34 — background protection rebuild (first hub row + wake lock)
- [ ] 0.3.35 — accent colours
- [ ] 0.3.36 — haptics redesign
- [ ] 0.3.37 — wiring: Providers / MCP / Skills rows, tunnel QR, update checker
- [ ] 0.3.38 — tools: opcoder-device, opcoder-term, browser v2

---

## 0.3.32 — panel (`assets/opcoder/agent-live.js` only)

| Issue | Fix |
|---|---|
| tap outside does not close | capture-phase `pointerdown` on document; ignore if target inside panel / on FAB / on the trigger pill |
| shadow too heavy | panel `0 18px 46px/.42` -> `0 6px 18px/.24`; FAB `0 8px 22px/.36` -> `0 4px 10px/.22` |
| pulse icon on FAB | computer line art: monitor rect 3,4 18x12 + stand 12,17 v2 + base 8.5,20 h7, stroke 1.5 currentColor |
| browser row has 3 buttons | single "Browser" label + small x (15px) |
| panel close must not kill browser | x calls `OPcoderApp.closeBrowser()` only; panel close is separate |
| title | "Computer" + status subtitle, line-art icons only |

Panic switch: if `agent-live.js` breaks, `window.__opcoderAgentPanel` guard and try/catch keep
the official UI untouched.

## 0.3.34 — hub + background protection (`ui/HubSheet.kt`)

- header: `OPcoder Hub` / `Android runtime & remote access`
- row 1 = flat list item: gold icon + "Background activity protection" + status dot + chevron
- detail dialog: real switch bound to `PowerManager.isIgnoringBatteryOptimizations`,
  green ready / amber pending, 2-step checklist, explanation, battery-settings button
- copy from `docs/UI-COPY-DECK.md` (`background_task_*`), not invented
- runtime: `PARTIAL_WAKE_LOCK` in `AgentService` while a turn runs, release on idle / awaiting input
- row order unchanged: header -> protection -> Pro card -> tunnel -> Quick Actions -> System & Settings -> footer

## 0.3.33 — turn-complete notification (APPROVED)

`core/Notifications.kt` today: LOW importance channels only, no turn-done event.

- new channel `turn_finished` (DEFAULT, no sound duplication), group `agent`
- trigger: agent turn transitions running -> idle **and** app not in foreground
  (foreground = `ActivityLifecycleCallbacks` counter > 0)
- title: session title; body: first line of the final assistant message, trimmed to ~120 chars
- tap: `MainActivity` + `opcoder://session/<id>` (MainActivity already routes deep links via URL)
- actions: **Open** + **Stop** (Stop only while running, on the running notification)
- long-running turn (> 3 min, screen off): update the same notification with the current tool name
  ("running tests...") instead of posting a new one
- cancel the notification when the user opens that session
- respect existing POST_NOTIFICATIONS permission flow; if denied, silently skip (no toast loop)
- do not double-haptic: notification uses its own channel, haptics stay in-app only

## 0.3.35 — accent colours

- Appearance screen: 8 presets (`#DA7C47` `#EDB449` `#3FB6A8` `#4A8FE7` `#9B7BE8` `#E86A9A`
  `#76AD4F` `#DA5B4A`) + custom hex field
- persist `accent_hex` in `opcoder_settings`; `Ui.sync()` derives `ACCENT`, `ON_ACCENT` by luminance
- web: inject `--primary-base/--primary/--primary-hover/--ring`; re-inject on theme switch
  (MutationObserver on `<html>`) because the official theme engine overwrites inline vars
- official 46 themes stay; we only override the primary colour

## 0.3.36 — haptics

- peak amplitudes 1.0 -> 0.3-0.5, 1-2 primitives per event, `MIN_GAP_MS` 40-60
- map: tap tick / toggle tick+click / open rise / send single click (fix current double) /
  stop thud / done soft tick / error double tick
- Settings: intensity Off / Soft / Standard (default Soft)

## 0.3.37 — wiring already-existing things

1. Providers / MCP / Skills activities exist in the manifest with **no call sites** -> add hub rows
2. tunnel "QR / Details" does nothing, `ic_qr_code` exists -> real QR of the tunnel URL
3. self-update checker against `abdullah959/opcoder-releases` -> footer badge when newer

## 0.3.38 — agent tools (MCP)

- `opcoder-device`: device info, clipboard get/set, notify, toast, open URL, share file (low risk)
- `opcoder-term`: one persistent proot shell session (cwd/env survives between calls)
- browser v2: console log + network log + screenshot history on top of `opcoder-browser`

---

## Backlog ideas (not approved, thinking only)

| Idea | Why it matters | Effort |
|---|---|---|
| Needs-input / permission notification | agent asks permission while phone is locked -> turn stalls forever | low (same channel work) |
| OPcoder update checker | you build by hand today; release repo exists | low |
| Draft persistence + offline queue | WebView reload loses a typed prompt; network blip loses it too | low |
| Long-press FAB = Stop | no new UI, big usability win | very low |
| Storage meter in hub (rootfs used/free) | 3 GB runtime, storage anxiety | low |
| Provider "Test connection" | broken key currently only fails mid-turn | med |
| Battery guard (<20%, not charging) | warn before starting a long turn | low |
| Diagnostics bundle from "Send feedback" | logcat tail + crash log + version in one share | low |
| Continue on desktop (tunnel deep link) | hand a session to the PC in one tap | low |
| Per-session token/cost meter | data + battery awareness | med |
| Turn timer + token count in panel | small, fits existing panel | very low |
| Voice dictation | keyboard voice key covers most of it; no new button needed | skip for now |

## Verification checklist (every release)

- APK installs over the previous build, `/root` + 3 GB runtime intact
- FAB visible, green dot on a chat, hidden on non-chat screens and over dialogs
- panel opens, tap outside closes, browser survives panel close
- hub opens, protection is row 1, switch mirrors the real system state
- notification appears once per finished turn, tap opens the right session
- accent persists across restart; haptics fire once per event
