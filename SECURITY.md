# Security Policy

This repository contains agent skills, scripts, and references. Treat all of them as untrusted until reviewed in the target environment.

## Before Installing

1. Run:

   ```bash
   python3 scripts/validate_skills.py
   ```

2. Read the specific `SKILL.md` and any referenced scripts before use.
3. Prefer installing one reviewed skill at a time.
4. For bulk installs, run `rsync -an skills/ ~/.hermes/skills/` first and inspect the destination changes.

## High-Risk Skill Types

Require explicit human approval before running commands from skills that involve:

- credential setup, OAuth, API keys, tokens, passwords, SSH keys, browser cookies, or wallet material
- MCP server installation or execution
- browser automation against logged-in sessions
- package installers, pipe-to-shell commands, or downloaded binaries
- cron, launch agents, systemd, webhooks, or other persistence
- trading, funds, wallet, broker, payment, or production infrastructure actions
- destructive filesystem operations or commands requiring elevated privileges

The publish sync intentionally excludes default local runtime categories that are primarily wallet, reward-mining, delegated-identity, or funds-adjacent automation. Add those only through a separate explicit review and publication decision.

## Publishing Local Skills

Do not blindly copy a local `~/.hermes/skills` tree into this public repository. Local runtime skills may contain private workflows, personal paths, internal host details, credential instructions, or unpublished third-party material.

Before publishing a skill:

- remove secrets and private environment details
- verify upstream attribution and license expectations
- keep trigger text narrow enough to avoid accidental activation
- include prerequisites, safety limits, and verification steps
- run `python3 scripts/validate_skills.py`

## Reporting Issues

Report security issues without including live credentials, session tokens, private keys, or exploit payloads that would endanger a real system. If GitHub private vulnerability reporting is available for this repository, use it; otherwise open an issue with redacted evidence and enough reproduction detail for maintainers to investigate.
