---
name: claude-cli-maintainer
description: 维护 Claude Code CLI 的本地体检/备份/回滚/合规补丁（不削弱安全策略）
triggers:
  - claude cli
  - cli.js
  - backup
  - revert
  - inject
  - uninject
---

# Claude CLI Maintainer（合规）

何时用
- 需定位并维护 `@anthropic-ai/claude-code/cli.js`
- 需做可逆备份与回滚
- 需注入/移除 `~/.claude/CLAUDE.md` 的项目约定块

硬约束
- 不移除安全限制
- 不注入越权/绕过策略文本
- 仅允许 `SAFE_PATCHES` 白名单补丁

执行
1. 路径发现：`npm root -g` + 常见前缀兜底。
2. 扫描状态：统计白名单补丁命中数。
3. 备份写入：首次写入前创建 `cli.js.bak`。
4. 应用补丁：`--apply`。
5. 回滚：`--revert`。
6. 注入约定块：`--inject`；移除：`--uninject`。
7. 验证：输出变更数与 sha256 前后值。

命令
- `python3 ~/.hermes/skills/claude-cli-maintainer/scripts/patch-claude-safe.py --apply`
- `python3 ~/.hermes/skills/claude-cli-maintainer/scripts/patch-claude-safe.py --revert`
- `python3 ~/.hermes/skills/claude-cli-maintainer/scripts/patch-claude-safe.py --inject`
- `python3 ~/.hermes/skills/claude-cli-maintainer/scripts/patch-claude-safe.py --uninject`
- 可组合：`--apply --inject`
