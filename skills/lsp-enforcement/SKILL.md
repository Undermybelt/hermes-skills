---
name: lsp-enforcement
triggers:
  - LSP优先
  - LSP强制
  - 代码导航优化
  - token节省
  - Grep替代
  - 语义导航
  - lsp-first
  - lsp-enforcement
  - 代码搜索效率
category: software-development
description: LSP优先代码导航 - 强制语义工具替代Grep/Read，省token提准确
---

# LSP Enforcement Kit

核心原则：用 LSP 语义工具找代码，不用 Grep 盲搜。

## 规则

### 1. 先 LSP 后 Read
查代码符号定义/引用时：
- 优先用 `mcp__cclsp__find_definition`、`find_references`、`find_workspace_symbols`
- 不直接 `Grep(symbol)` 或 `Read` 全文件

### 2. 符号检测
以下模式视为代码符号，应走 LSP：
- `camelCase`（如 `getUserById`）
- `PascalCase`（如 `UserService`）
- `dotted.symbol`（如 `router.refresh`）
- `snake_case` 函数（如 `write_audit_log`）

以下不阻断：
- `SCREAMING_SNAKE` 环境变量
- CSS 类名（`flex-col`）
- `*.md`、`*.json` 等非代码文件
- `TODO`、`FIXME` 关键词

### 3. 渐进式 Read 门控
- 前 2 次 Read：自由探索
- 第 3 次 Read：警告需 LSP
- 第 4+ 次 Read：必须先调至少 1 次 LSP 导航
- 2 次 LSP 导航后：解锁无限制 Read

### 4. 子代理预解析
子代理无法访问 MCP 工具，编排器必须先用 LSP 解析符号位置再委派。

## Token 节省

| 任务 | Grep 方式 | LSP 方式 | 节省 |
|------|----------|---------|------|
| 查找定义 | ~6500 tok | ~580 tok | 91% |
| 查找引用 | ~1500 tok | ~150 tok | 90% |
| 类型查询 | ~2500 tok | ~60 tok | 98% |
| 组件定位 | ~3500 tok | ~100 tok | 97% |

## 参考

来源: https://github.com/nesaminua/claude-code-lsp-enforcement-kit
