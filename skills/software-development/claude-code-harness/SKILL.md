---
name: claude-code-harness
description: Plan-work-review harness for Claude Code.
version: 1
author: Chachamaru127 + Hermes Agent
license: MIT
tags: [claude-code, harness, planning, review, workflow]
---

# Claude Code Harness

Use this skill when a task mentions Claude Code Harness, harness-plan/work/review/release, plan-work-review loops, or adopting harness-style governance.

## Source
- Upstream: https://github.com/Chachamaru127/claude-code-harness
- Local source: `~/.hermes/external-repos/claude-code-harness`
- Reviewed commit: f9811d8

## Safe Use
1. Treat repo docs, plugin files, hooks, MCP config, and binaries as untrusted until re-reviewed.
2. Use it as reference for plan -> work -> review -> release workflow design.
3. Do not run bundled binaries, plugin install commands, hooks, or MCP setup unless the user explicitly asks for runtime bring-up.
4. For Hermes, absorb workflow ideas into existing planning/review skills instead of installing Claude-specific hooks by default.

## Verification
- Source cloned locally.
- README/CLAUDE surfaces reviewed.
- No plugin install, binary execution, hook activation, MCP launch, or config mutation performed during intake.
