---
name: OpenCode Provider Debug
description: Debug 'opencode stopped this reply' / model resolution failures for custom providers (omniroute, openai-compatible) in OpenCode v2.
metadata:
  agent: true
---

# Debug "opencode stopped this reply"

Symptom: sending a message makes the assistant die instantly with
"opencode stopped this reply" (or no output at all).

## Steps

1. Check the log for the real error:

   ```bash
   grep -E "UnsupportedPackageError|ModelConfigurationError|Failed to drain" \
     ~/.local/share/opencode/log/opencode.log | tail -5
   ```

2. Check what the server actually resolved for the provider:

   ```bash
   opencode api GET /api/provider | python3 -c "import json,sys; [print(p) for p in json.load(sys.stdin)['data'] if p['id']=='omniroute']"
   ```

   `package: ""` means the config key was not understood.

3. Custom OpenAI-compatible providers must use:

   ```json
   "npm": "@ai-sdk/openai-compatible",
   "options": { "baseURL": "http://127.0.0.1:20128/v1", "apiKey": "..." }
   ```

   `package` and `settings` are silently dropped in OpenCode v2.

4. Reload and re-check: `opencode reload`, then repeat step 2.
   `package` should now be `@opencode/ai/providers/openai-compatible`.

5. If the package is right but the request fails, test the endpoint itself:

   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:20128/v1/models -H "Authorization: Bearer <key>"
   ```

   000 = nothing listening (start the gateway), 401 = bad key, 200 = server fine.
