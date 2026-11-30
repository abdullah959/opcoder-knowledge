---
name: opcoder-ui
description: OPcoder visual identity and UI verification — brand tokens, gold/black logo usage, orange chat accent, exact copy sources, mobile layout checks. Use when changing branding, icons, themes, onboarding screens, hub sheet, or any user-facing text in the OPcoder app.
---

# OPcoder UI — brand, copy, verification

## Palette (non-negotiable)

| Token | Value | Where |
|---|---|---|
| Accent / primary | `#da7c47` | chat UI — keep the original orange, do not retheme to gold |
| Gold | `#EDB449` | brand marks, Pro badges (hidden in OPcoder), icon |
| Gold gradient | `#F8D07A → #EDB449 → #B87A22` | logo only |
| Background | `#151313` | app shell |
| Deep black | `#0B0B0B` | logo plate |
| Surface | `#1C1B1A` | cards, sheets |
| Theme id | `openchamber-dark` | web UI default |

Rationale: the user picked **gold/black branding** but wants the **chat interface to look exactly
like the one they already use** — orange accents stay.

## Logo assets

Chosen mark (2026-11-08): **D · OC monogram** — gold (`#EDB449`/`#F8D07A`) "OC" + terminal
underline inside a rounded gold frame on deep-black (`#0B0B0B`) plate.

`OPcoder-branding/` (or repo `branding/`):

- `opcoder-icon.svg`, `opcoder-icon-512.png` (master)
- `android/ic_launcher_foreground.xml`, `android/ic_launcher_monochrome.xml`
- `preview.html` — opens in a browser to eyeball all sizes

Android icon rules:

- adaptive icon: 108 dp canvas, artwork inside the middle 72 dp (66% safe zone)
- monochrome layer must be a single-colour silhouette (Android 13+ themed icons)
- legacy square/round PNGs for launchers that ignore adaptive icons

Android icon rules:

- adaptive icon: 108 dp canvas, artwork inside the middle 72 dp (66% safe zone)
- monochrome layer must be a single-colour silhouette (Android 13+ themed icons)
- legacy square/round PNGs for launchers that ignore adaptive icons

## Copy

All user-facing strings come from `UI-COPY-DECK.md` (811 strings grouped by feature). Never invent
new wording for a screen that exists in the original — copy the exact string, then adapt only
where the clone genuinely differs (brand name, no billing).

OPcoder-specific removals:

- `👑 Unlock Pro · %1$s Lifetime`, `👑 Pro · %1$s / month`, price/loading/restore strings
- `Pro required`, `Upgrade to Pro`, `PRO` badges on model rows
- billing error codes (`billing_not_connected`, etc.)

OPcoder-specific additions:

- `OPcoder` wherever the app name appears
- nothing else — no "modded", no "unlocked", no author credits

## Screens to check after any UI change

1. splash / first-run
2. installer progress (download %, extract %)
3. agent starting / health wait
4. hub sheet (row order matters — see blueprint §10.5)
5. settings
6. files (single + dual pane)
7. terminal
8. web UI: chat, model picker, providers, skills, MCP

## Verification loop (do not skip)

Playwright MCP is available. Screenshot at phone size and read the result — the model cannot view
images directly, so verify structurally:

```
browser_navigate  http://127.0.0.1:<port>/
browser_resize    mobile        (390 x 844)
browser_snapshot                (text + interactive elements + console errors)
browser_capture   label=opcoder-home
```

Then assert with Pillow if a pixel check matters (no SVG rasterizer is installed; Pillow only):

```python
from PIL import Image
im = Image.open("shot.png").convert("RGB")
gold = sum(1 for p in im.getdata() if p[0] > 200 and 140 < p[1] < 200 and p[2] < 120)
print(im.size, gold)
```

Checks that catch real regressions:

- console errors on load (snapshot reports them)
- the model picker shows **no** PRO badges and never opens an upgrade dialog
- `POST /api/session/.../message` is not blocked by a `model_requires_pro` 403
- the accent in computed styles is `rgb(218, 124, 71)` for primary buttons

## Anti-patterns

- Recolouring the chat UI to gold "because the logo is gold" — the user explicitly does not want it.
- Using a templated purple/indigo AI palette.
- Writing new marketing copy instead of reusing the copy deck.
- Shipping a 1024 px PNG as the launcher icon (bloat, blurry at small sizes).
