# Hermes Skill Router

This is the public routing catalog for the skills in this repository.
For an exhaustive machine-readable list, use `routing/skill-index.json`; for human scanning, use `routing/skill-index.md`.

## Routing Policy

1. For any external repo, URL, MCP, plugin, installer, credential, wallet, browser-session, or production-system task, load a security-review skill first.
2. Prefer project-specific and domain-specific skills over broad generic skills.
3. If no exact route is obvious, search `routing/skill-index.json` first, then `routing/skill-index.md`.
4. If a new durable skill is added, update both routing indexes in the same change.
5. Do not invent a route alias that is not present in the index; use `original_path_key` as the stable fallback route.

## Category Summary

| Category | Skills |
|---|---:|
| `red-teaming` | 757 |
| `community` | 494 |
| `software-development` | 65 |
| `aegis` | 22 |
| `research` | 18 |
| `devops` | 17 |
| `creative` | 8 |
| `productivity` | 6 |
| `apple` | 5 |
| `autonomous-ai-agents` | 5 |
| `github` | 5 |
| `mlops` | 5 |
| `data-science` | 4 |
| `mcp` | 3 |
| `social-media` | 2 |
| `diagramming` | 1 |
| `finance` | 1 |
| `gaming` | 1 |
| `ict-engine` | 1 |
| `media` | 1 |
| `smart-home` | 1 |

## High-Value Route Families

- Hermes / skills / routing / governance / MCP -> search `software-development`, `mcp`, and `autonomous-ai-agents` routes.
- Security research / audit / forensics / malware / cloud security -> search `red-teaming` routes.
- Research papers / literature / source intake -> search `research`, `paper2code`, and related community routes.
- Coding process / plans / TDD / debugging / review -> search `software-development`, `aegis`, and community engineering routes.
- Finance / markets / modeling -> search `finance`, `data-science`, and finance community routes.
- Browser, desktop, automation, and devops tools -> search `devops`, `apple`, `mcp`, and `productivity` routes.

## Maintenance Rule

After any skill add/remove/rename, regenerate this router and both indexes with:

```bash
python3 scripts/sync_publishable_from_runtime.py --apply
python3 scripts/validate_skills.py
```

Do not publish local runtime-only paths, credentials, virtualenvs, vendored `.git` trees, or generated dependency artifacts.
