---
name: provider-403-ua-fix
description: Fix HTTP 403 blocks from custom API providers (WAF/Cloudflare) that reject SDK User-Agent headers.
---

# Provider 403 UA Fix

## Symptom
- curl to relay endpoint works (200), but Hermes/OpenClaw gets `403 Your request was blocked`.
- SDK sends `User-Agent: Anthropic/JS x.x.x` or `User-Agent: OpenAI/JS x.x.x` — WAF blocks it.

## Root Cause
Official SDKs set their own UA header. Many relay providers behind Cloudflare/WAF block these patterns.

## Fix Locations

### Code-level (runtime resolution — preferred)
1. **run_agent.py** — `else` branch in the explicit-creds provider chain (line ~998):
   - Generic custom endpoints: always set `User-Agent: Mozilla/5.0` as default.

2. **agent/anthropic_adapter.py** — `_is_third_party_anthropic_endpoint` branch (line ~290):
   - Same default UA override.

3. **hermes_cli/runtime_provider.py** — `_get_named_custom_provider()`:
   - Passes `headers` from config entry to runtime config dict.

4. **hermes_cli/config.py** — `_normalize_custom_provider_entry()`:
   - Merges config-level headers with defaults.

### config.yaml (manual, per-provider)
Add to any custom provider entry:
```yaml
custom_providers:
  my-relay:
    baseUrl: https://relay.example.com
    apiKey: sk-xxx
    headers:
      User-Agent: "Mozilla/5.0"
```

### DO NOT touch these
- **hermes_cli/main.py `_save_custom_provider`**: adding `raw_headers` param here caused `NameError: name 'rh' is not defined`. Leave this function signature unchanged — header config belongs in config.yaml or runtime resolution, not the CLI save flow.

## Verification
```bash
# Blocked:
curl -H "User-Agent: Anthropic/JS 0.73.0" ... https://relay.example.com/v1/messages

# Works:
curl -H "User-Agent: Mozilla/5.0" ... https://relay.example.com/v1/messages
```

## Notes
- `setdefault` preserves explicit headers from config (e.g. `headers: {User-Agent: "Custom/1.0"}`).
- Only applies to custom/third-party endpoints, not OpenRouter/Copilot/Kimi/Qwen (they have their own headers).
