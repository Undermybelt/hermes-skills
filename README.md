# Hermes Agent Skills

A comprehensive collection of 900+ skills for [Hermes Agent](https://github.com/nousresearch/hermes-agent) — an AI agent framework for coding, automation, security research, and productivity.

## Overview

This repository contains skills organized by category, covering:

- **Software Development**: Code review, debugging, testing, architecture, CI/CD
- **Security Research**: Red teaming, penetration testing, forensics, malware analysis
- **Data Science**: ML training, inference, evaluation, model management
- **Productivity**: Document creation, email, calendar, note-taking
- **Creative**: ASCII art, diagrams, animations, design systems
- **Research**: Paper discovery, literature review, academic tools
- **Automation**: Browser control, smart home, social media, gaming
- **DevOps**: Container management, deployment, monitoring, infrastructure

## Installation

```bash
# Clone to your Hermes skills directory
git clone https://github.com/Undermybelt/hermes-skills.git
cp -r hermes-skills/skills/* ~/.hermes/skills/
```

## Categories

| Category | Skills | Description |
|----------|--------|-------------|
| `software-development/` | 50+ | Coding, debugging, testing, architecture |
| `red-teaming/` | 750+ | Security research, pentesting, forensics |
| `mlops/` | 30+ | ML training, inference, evaluation |
| `productivity/` | 20+ | Documents, email, calendar, notes |
| `creative/` | 15+ | Art, diagrams, animations |
| `research/` | 10+ | Papers, literature review |
| `autonomous-ai-agents/` | 10+ | Agent platforms, automation |
| `social-media/` | 3+ | X/Twitter and social platform workflows |
| `apple/` | 10+ | macOS, iOS, iMessage, Shortcuts |
| `github/` | 10+ | PR workflow, code review, issues |
| `mcp/` | 5+ | Model Context Protocol tools |

## Key Features

- **Battle-tested**: Each skill has been used and refined in real workflows
- **Security-scanned**: No API keys, tokens, or credentials in skill files
- **Well-documented**: Each skill includes triggers, steps, pitfalls, and verification
- **Composable**: Skills can be combined for complex workflows

## Skill Format

Each skill follows a standard format:

```markdown
---
name: skill-name
description: What this skill does
tags: [tag1, tag2]
---

## Triggers
When to load this skill

## Steps
1. Do this
2. Do that

## Pitfalls
- Watch out for X
- Avoid Y

## Verification
How to verify it worked
```

## Contributing

1. Fork this repository
2. Create a skill following the format above
3. Submit a pull request

## License

MIT

## Acknowledgments

- [Hermes Agent](https://github.com/nousresearch/hermes-agent) — The AI agent framework
- [Anthropic Cybersecurity Skills](https://github.com/anthropics/cybersecurity-skills) — Security research skills
- Community contributions and feedback
