# Providers and models

Five provider entries. Keys are never stored here; the harness injects them.

| Provider | Transport | Base URL | Model families |
| --- | --- | --- | --- |
| `opencode` | built in | — | `big-pickle`, `deepseek-v4.1-flash-free` |
| `omniroute` | `@ai-sdk/openai-compatible` | `http://127.0.0.1:20128/v1` | `auto/best-*`, `auto/pro-*`, claude/gemini aliases |
| `zenfree` | `@ai-sdk/openai-compatible` | `http://127.0.0.1:8790/v1` | free tier: big-pickle, mimo, deepseek flash, nemotron, … |
| `coarena` | `@ai-sdk/openai-compatible` | `https://coarena.ai/api/v1` | claude / gemini / kimi / grok / glm / qwen family names |
| `kilo` | `@ai-sdk/openai-compatible` | `https://api.kilo.ai/api/gateway/v1` | `kilo-auto/free`, vendor `:free` models |

## Why this matters for OPcoder

The phone build ships its own provider configuration (`opencode.json` inside the app runtime).
The same shape applies: `provider.<id>.npm` plus `provider.<id>.options` (`baseURL`, `apiKey`).
There is no `package` or `settings` key in OpenCode v2 — that is a v1 habit and it silently does
nothing.

OmniRoute runs inside Termux and keeps its state in
`.../proot-distro/containers/ubuntu/rootfs/root/.omniroute`. If the app is restarted without that
data directory, the route list comes back empty.
