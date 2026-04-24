---
name: hermes-config-optimizer
triggers:
  - Hermes配置优化
  - 路由文件精简
  - token节省
  - 触发词中文化
  - memory压缩
  - 技能路由优化
  - 配置瘦身
  - config-optimize
  - hermes-optimize
category: software-development
description: Hermes配置优化 - 精简路由文件、添加中文触发词、压缩memory，减少token消耗
---

# Hermes 配置优化

优化 Hermes 配置以减少 token 消耗，提高中文触发效率。

## 优化流程

### 1. 备份当前配置
```bash
cp -r ~/.hermes/routing ~/.hermes/routing-backup-$(date +%Y%m%d-%H%M%S)
```

### 2. 路由文件整合

**检查重复**:
- `unified-index.md` 与 `skill-index.md` 通常重叠 30-40%
- 删除 `unified-index.md` 和 `unified-index.json`

**精简 skill-router.md**:
- 移除行号标记（如 `28|`, `29|`）
- 合并相似触发词
- 使用更紧凑的格式
- 目标：从 13KB+ 压缩到 6-8KB

**验证**:
```bash
ls -la ~/.hermes/routing/*.md
du -sh ~/.hermes/routing/*.md
```

### 3. 触发词中文化

**识别纯英文触发词**:
```python
# 找出只有英文触发词的 skill
import re
pattern = r'\|\s*`([^`]+)`\s*\|[^|]*\|[^|]*\|\s*([^|]+)\s*\|'
# 检查是否有中文字符
has_chinese = bool(re.search(r'[\u4e00-\u9fff]', triggers))
```

**添加中文等价词**:
- `findmy` → `查找设备, 定位, 找手机`
- `codex` → `代码生成, AI编程, 代码代理`
- `excalidraw` → `手绘图, 流程图, 白板`
- `github-auth` → `GitHub认证, gh登录, git凭据`

### 4. Memory 压缩

**USER.md 优化**:
- 合并分段符（§）：9 个 → 3-4 个
- 合并相似偏好
- 移除冗余修饰词
- 保持文言极简风格

**目标**:
- USER.md: 1900 bytes → 1200 bytes
- MEMORY.md: 保持简洁（< 500 bytes）

### 5. Skills 清理（可选）

**检查使用频率**:
```bash
find ~/.hermes/skills -name "SKILL.md" | wc -l
```

**分类处理**:
- 保留：在 skill-index.md 中列出的
- 审查：有 SKILL.md 但未列出的
- 归档：没有 SKILL.md 的目录

## 预期收益

| 优化项 | 优化前 | 优化后 | 节省 |
|--------|--------|--------|------|
| routing 文件 | 90KB+ | 50-60KB | 30-40% |
| skill-router.md | 13KB | 6-8KB | 50%+ |
| 英文触发词 | 30+ 个 | <15 个 | 50%+ |
| USER.md | 1900 bytes | 1200 bytes | 37% |

**Token 节省**: 每次对话约 2000-3000 tokens

## 验证步骤

1. 检查文件大小
2. 验证触发词匹配
3. 测试路由功能
4. 监控 token 使用量

## 风险

- 删除 unified-index.md 可能导致某些路由失效
- 添加的中文触发词可能不被用户使用
- 需要备份以便回滚
