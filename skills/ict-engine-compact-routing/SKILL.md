---
name: ict-engine-compact-routing
description: Route agents to low-token ict-engine compact surfaces first; use compact snapshot, compact_router.py, and compact CLI commands before any full workflow/artifact reads.
---

# ict-engine compact routing

何时用：
- 在 ict-engine 上做状态判断、下一步决策、pre-bayes 检查、market fork 检查、artifact gate 检查时。
- 目标是压低 token/cache 消耗。

原则：
1. 先 compact，后 full。
2. 先读 compact_snapshot.json 或走 scripts/compact_router.py。
3. 不直接读 workflow_snapshot.json、research_runs.json、artifact_ledger.json 全量内容，除非 compact 不足。
4. 不展开 prompt pack / full lineage / full diff，除非用户明确要深挖。

优先调用顺序：
1. 先确认当前仓 CLI 是否仍支持 compact_router 指向的子命令：
   cargo run --quiet -- --help
2. 若支持，再走：
   python3 scripts/compact_router.py next-action <SYMBOL> <STATE_DIR>
   python3 scripts/compact_router.py research-compact <SYMBOL> <STATE_DIR>
   python3 scripts/compact_router.py market-fork-status <SYMBOL> <STATE_DIR>
   python3 scripts/compact_router.py pre-bayes-compact <SYMBOL> <STATE_DIR>
   python3 scripts/compact_router.py artifact-gate-compact <SYMBOL> <STATE_DIR>
3. 若 `scripts/compact_router.py` 存在但返回 `unrecognized subcommand`，视为脚本/skill 已落后于仓内 CLI；不要继续重复调用。
4. 回退到实际存在的最小命令面或直接读小型状态文件，例如：
   - `state*/batch_results*.json`
   - 最新单个 `state*/batch_runs*/run_*.log`
   - `cargo run -- factor-pipeline-debug --symbol <SYMBOL> --data <DATA> --factor structure_ict --objective expansion_manipulation --compact`
5. 若需 sample 级诊断：
   cargo run -- factor-pipeline-debug --symbol <SYMBOL> --data <DATA> --factor structure_ict --objective expansion_manipulation --compact

返回纪律：
- 只回最小决策面。
- 只在 compact 输出不足时升级到重命令。
- 若要升级，优先单个 section，不做全量展开。

禁忌：
- 不先 grep/读大 JSON 再总结。
- 不把完整 workflow snapshot 塞进模型上下文。
- 不把 artifact ledger 全量 history 当作默认输入。
