---
name: ict-engine-pda-timed-bbn-integration
description: >
  Use when extending ict-engine from static ICT/PDA concepts to timed state-machine semantics,
  then wiring those timed PDA summaries into factor explanations, analyze output, pre-bayes filters,
  workflow status, and BBN trade evidence while keeping cargo check/test green.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ict-engine, pda, bbn, pre-bayes, rust, trading, state-machine]
    related_skills: [systematic-debugging, ict-engine-workflow-handoff-and-blocking-truth]
---

# ict-engine PDA timed BBN integration

何时用：
- 用户要把 Pine/ICT 概念从静态标注，升级为带时效的 PDA/支撑阻力状态机。
- 目标是把 timed PDA 真接进因子、BBN、analyze、pre-bayes、workflow-status，而非只做 schema。
- 典型概念：FVG/iFVG/BPR/liq pool/EQH-EQL/OTE/NDOG/NWOG/ORG/SFP。

## 核心结论

Pine 脚本适合抽“定义”，不适合直接当“实时真相”。
在 ict-engine 里，应把多数 ICT 概念统一成：
- 一个 price band
- 一个 direction
- 一个 lifecycle state
- 一套 invalidation rule
- 一套 inverse transition

然后把其摘要喂给：
- factor explanation
- analyze human output
- pre-bayes filter
- workflow snapshots/status
- BBN trade evidence

## 推荐落地顺序

1. 先加状态机类型到 `src/types.rs`
   - `PriceLevelBand`
   - `PdaLifecycleState`
   - `PdaInvalidationRule`
   - `PdaInverseMode`
   - `PdaConceptKind`
   - `PdaStateTransition`
   - `TimedPdaState`

2. 在 `src/ict/pda_state.rs` 实现核心状态机
   - `initial_timed_pda_state(...)`
   - `update_timed_pda_state(...)`
   - `timed_state_from_fvg(...)`
   - `timed_state_from_liquidity_pool(...)`
   - `timed_state_from_equal_hl(...)`
   - `timed_state_from_ote(...)`
   - `timed_state_from_named_band(...)`
   - `build_core_timed_pda_states(...)`

3. 一开始不要为每个概念写完全独立算法。
   先统一到 price band + state machine，再逐步细化规则。

4. 然后把 timed summary 接到：
   - `src/factor_lab/factor_definition.rs`
   - `src/analyze/human_output.rs`
   - `src/bbn/evidence.rs`
   - `src/bbn/trading/update.rs`
   - `src/main.rs` 的 analyze/backtest/pre-bayes/workflow-status 路径

5. 每改一步，都跑：
   - `cargo fmt`
   - `cargo check`
   - 定向 `cargo test`
   - 最后 `cargo test`
   - graphify rebuild

## 高价值实现模式

### 1. 统一生命周期

推荐状态：
- `Active`
- `Touched`
- `Mitigated`
- `Invalidated`
- `Inversed`
- `Expired`

不要只存 open/closed。要存变迁历史 `transitions`。

### 2. 先做通用引擎，再做概念专属规则表

不要一开始把所有概念硬编码到 `update_timed_pda_state` 分支里。
更稳的做法：
- 写一个 `PdaRuleSpec`
- 写一个 `pda_rule_spec(concept)`

可复用模式：
- `FairValueGap` -> `FullFill` + `FlipNeedsConfirmation`
- `InversionFairValueGap` -> `CloseThrough` + `FlipSameBand`
- `BalancedPriceRange` -> `BodyAcceptance` + `FlipNeedsConfirmation`
- `LiquidityPool` / `EqualHighsLows` -> `WickThrough` + `FlipNeedsConfirmation`
- `OptimalTradeEntry` -> `CloseThrough` + `None`
- `Ndog` / `Nwog` / `OpenRangeGap` -> `CloseThrough` + `FlipSameBand`
- `SwingFailurePattern` -> `StructureBreak` + `FlipSameBand`

### 3. BBN 侧不要重新设计一套节点，先从 evidence override 开始

实践中更稳的办法不是立刻改网络拓扑，而是先加：
- `trade_evidence_with_timed_pda_summary(...)`

做法：
1. 先调用 `trade_evidence_from_labels(...)`
2. 用 `summarize_timed_pda_states(...)` 汇总 timed PDA
3. 再按摘要覆写 `entry_quality` 的 hard evidence

这样可以：
- 快速见效
- 少改 topology/CPT
- 先验证 timed PDA 是否真改善 outcome

### 4. Analyze / pre-bayes / workflow-status 要同时接摘要字段

只把 timed PDA 接进 BBN 不够。
还要把它接到用户和 agent 都会看的面上：

#### `AnalyzeIctSummary`
加：
- `active_pda_count`
- `inversed_pda_count`
- `stale_pda_count`
- `nearest_active_pda`
- `nearest_inversed_pda`

#### `PreBayesEvidenceFilter`
也加同样 5 个字段。
原因：pre-bayes-status JSON 直接读它，最稳。

#### `WorkflowPhaseSnapshot`
不要在 status command 里假设有 `pre_bayes_evidence_filter` 整对象。
此 repo 的 `latest_analyze` 是 `WorkflowPhaseSnapshot`，所以要把这些字段平铺进去：
- `pre_bayes_active_pda_count`
- `pre_bayes_inversed_pda_count`
- `pre_bayes_stale_pda_count`
- `pre_bayes_nearest_active_pda`
- `pre_bayes_nearest_inversed_pda`

否则会出现：
- `phase.pre_bayes_evidence_filter` field not found

### 5. `build_pre_bayes_evidence_filter(...)` 改签名时，要一次修完所有调用点

本次高频坑：
新增参数后，容易只修主 analyze 路径，漏掉：
- expansion pipeline helper
- factor pipeline debug helper
- tests

安全做法：改签名后，立刻全 repo 搜：
- `build_pre_bayes_evidence_filter(`
然后逐个修。

### 6. 大文件 main.rs 容易被 read_file 行号污染

若曾用 `read_file` 的输出直接回写文件，可能把 `123|` 行号写进源码。
出现 `expected item, found '1'` 之类错误时，先检查文件首行是否被污染。
必要时用脚本剥离 `^\s*\d+\|` 前缀。

### 7. 当新的 helper 需要 `&[(&str, &str)]`，而现有数据是 `BTreeMap<String, String>`

不要直接硬塞引用类型。
先做：
- `.iter().map(|(k,v)| (k.as_str(), v.as_str())).collect::<Vec<_>>()`

### 8. 测试要用网络中的真实 state labels，而不是你脑中的标签

实测坑：
- `entry_quality` 的真实 states 是 `high/medium/low`
- 若测试里断言 `good/ok/poor`，会错

写测试前先读 `bbn/trading/topology.rs`。

## 推荐测试集

至少保留这些：
- `fvg_state_inverses_after_full_fill`
- `fvg_state_expires_when_not_revisited`
- `core_timed_states_include_pool_and_ote_variants`
- `pda_rule_spec_is_concept_specific`
- `summarizes_timed_pda_states_counts`
- `test_trade_evidence_with_timed_pda_summary_overrides_entry_quality`

## 本任务中的非显然教训

1. 用户说“Pine 概念定义明确，但标注可能过时”，正确落点不是清洗 label，而是改成状态机。
3. 把时效性信息平铺进 snapshot structs，比在 status command 里临时拼接更稳。
4. 若模块提取后符号/模块名发生变化（如 `technical_price` -> `technical_price_section`），要立刻清扫 `src/main.rs` 与相关 re-export/import surface；否则漂移会表现为旧路径 unresolved import，而非真正逻辑错误。
5. 先做 evidence override，再决定是否改 BBN topology，是更低风险路径。
6. main.rs 巨大时，签名变化要一次性全局修，不然错误会在很远的 helper/test 才爆。
7. 漂移修复到编译通过后，要顺手清理 recovery 期间遗留的 unused imports；否则仓虽绿，仍留下噪音，影响后续 drift triage。

## 验证命令

```bash
cargo fmt
cargo check
cargo test pda_rule_spec_is_concept_specific -- --nocapture
cargo test test_trade_evidence_with_timed_pda_summary_overrides_entry_quality -- --nocapture
cargo test -- --nocapture
python3 -c "from graphify.watch import _rebuild_code; from pathlib import Path; _rebuild_code(Path('.'))"
```

## 结束判据

以下都满足才算完：
- `cargo check` 绿
- 全量 `cargo test` 绿
- graphify 已重建
- timed PDA 已进入 analyze 输出
- timed PDA 已进入 pre-bayes-status / workflow-status
- timed PDA 已进入 BBN trade evidence 主链
- 至少一组概念专属 invalidation/inverse 规则表已落地
