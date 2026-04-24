---
name: ict-engine-staged-mainrs-extraction-triage
description: Staged extraction strategy for ict-engine when main.rs is too coupled for direct module moves. Use to avoid failed hard extractions by first lowering shared helpers, adapters, and facades before moving builder implementations.
---

# ict-engine staged main.rs extraction triage

## 何时用
- 在 `ict-engine` 中，想把 `src/main.rs` 里的大块逻辑抽到 `src/application/*`
- 直接抽 `workflow`、`factor_pipeline`、`analyze` 等大簇时反复失败
- 需要遵守用户偏好：先恢复全绿，再每刀可验证、可回退、保旧消费面

## 核心经验
不要先硬拔大业务簇。
在此仓中，`main.rs` 常呈现“看似是一个函数簇，实则跨多层 helper / adapter / report / state / prompt 的耦合网”。

实际验证后，以下顺序更稳：
1. 先抽 shared helper substrate
2. 再抽 debug adapter layer
3. 再抽 pipeline shared / belief shared 实现层
4. 再尝试 builder implementation 真迁移
5. `workflow` 最后做，不可先做

### 输出公共基础层先行规则
在继续抽 `workflow-status emit` 或 `analyze emit` 前，若两者同时依赖 JSON redaction / workflow phase summary / executor summary formatting，先单独抽公共输出基础层，不要把 output helpers 与 emit 迁移混在同一刀。

已验证可行落点：
- `src/application/output_foundation.rs`
- `src/application/mod.rs` 增加 `pub mod output_foundation;`

已验证可先收：
- `print_redacted_json`
- `redact_local_paths`
- `redact_local_paths_in_value`
- `short_workflow_phase_summary`
- `format_executor_summary_lines`

接线经验：
- `main.rs` 顶层可只 import 高频直接调用项，例如 `redact_local_paths_in_value` / `short_workflow_phase_summary`；低频调用可保留完整路径，避免 unused import。
- `#[cfg(test)] mod tests` 中若直接调用迁出的 helper，需要单独 import，例如 `use ict_engine::application::output_foundation::redact_local_paths;`。
- `cargo test <a> <b>` 不能一次传多个 test filter；要分开跑，或跑全量 `cargo test -q`。
- 完成后必须确认 `main.rs` 中原 helper `fn` 定义已删除，而不是只新增 application 版本。

验证：
- `cargo fmt --all`
- `cargo check -q`
- `cargo test -q`

## 已验证的错误顺序
以下路径在此仓会高概率失败并需回滚：
- 直接抽 `build_workflow_snapshot` 及 artifact helpers
- 直接抽 `build_expansion_factor_pipeline_report*`

失败原因：
- 深依赖 `main.rs` 私有 helper
- 依赖链跨：artifact lineage / trend / prompt / state snapshot / report assembly / pre-bayes helpers
- 仅搬函数定义会触发大量 unresolved imports / private helper 阻塞

## 推荐顺序

### 第 1 刀：shared belief/debug helper substrate
目标：把 belief/debug 通用实现先收进 application 层，哪怕 main.rs 体量未立降。

已验证可行落点：
- `src/application/belief/shared.rs`

适合先收：
- `build_canonical_belief_report`
- `build_canonical_belief_snapshot`
- `build_factor_pipeline_debug_report`
- `FactorPipelineDebugReport`
- debug/report 相关 support structs

验证：
- `cargo fmt`
- `cargo check`
- `cargo test`

### 第 2 刀：debug adapter layer
目标：先消 main.rs 中三处以上重复的 `ExpansionFactorPipelineReport -> FactorPipelineDebugReport` 手工映射。

适合收进：
- `src/application/belief/shared.rs` 或 `debug_report.rs`

已验证可收：
- `adapt_factor_pipeline_debug_report(...)`
- `pre_bayes_entry_quality_bridge_diff(...)`
- `max_probability_label(...)`

效果：
- main.rs 明显减少重复 mapping block
- 后续 builder 真抽离时阻力下降

### 第 3 刀：pipeline shared implementation layer
目标：把 pipeline/debug 相关真正实现中心从 facade 中分出。

已验证可行落点：
- `src/application/belief/pipeline_shared.rs`

此层应承接：
- pipeline/debug shared helpers
- canonical builder/debug surface 的真实实现

然后让这些文件退化为 facade / re-export：
- `builder.rs`
- `debug_report.rs`
- `shared.rs`
- `mod.rs`

### 第 4 刀：builder implementation 真迁移
仅当前三刀落稳后再做。

目标文件：
- `src/application/belief/pipeline_builder.rs`

真正要迁的实现体：
- `build_expansion_factor_pipeline_report`
- `build_expansion_factor_pipeline_report_with_registry`
- `build_expansion_factor_pipeline_report_from_registry`

注意：
只新建 facade 不算真迁。
完成标准必须是：
- `search_files` 在 `src/main.rs` 中不再找到这三个 `fn` 定义
- `main.rs` 改为 import 并调用 application 层实现

## 在真正 builder 真迁前，常见仍需一起带走的最小 support cluster
若只搬 builder trio 不够，通常还需一起迁：
- `effective_trade_outcome_win_probability`
- `build_pre_bayes_entry_quality_bridge`
- `raw_market_regime_trace`
- `raw_liquidity_context_trace`
- `raw_multi_timeframe_resonance_trace`
- `multi_timeframe_entry_quality_bias`
- `infer_market_from_symbol`
- `build_frame_features_for_market`
- `pre_bayes_evidence_policy`
- `build_pre_bayes_evidence_filter`

经验法则：
- 若这些 helper 仍在 `main.rs`，builder 真迁大概率仍会卡住
- 先判断哪些是 pure/shared，优先下沉
- 避免先动带状态/工作流/持久化的 helper

### 已验证的更细顺序
实践中，先后顺序应更细化为：
1. 先下沉 pure math / bias / trace helpers 到 `pipeline_shared.rs`
   - 已验证可先收：
     - `probability_map`
     - `combine_bias_vectors`
     - `apply_factor_outcome_overlay`
     - `normalize_distribution`
     - `raw_market_regime_trace`
     - `raw_liquidity_context_trace`
     - `raw_multi_timeframe_resonance_trace`
     - `multi_timeframe_entry_quality_bias`
   - 新经验：若 helper 已在 `pipeline_shared.rs`，但 `main.rs` 仍保留本地副本，不算下沉完成。
   - 完成标准应加两项：
     - 删除 `main.rs` 中对应 `fn` 定义
     - 在 `src/application/belief/mod.rs` 增补 `pub use pipeline_shared::{...};`，否则 `main.rs` 无法走稳定 facade surface，只能继续直连实现文件或报 unresolved imports
   - trace helper 还有一层坑：`main.rs` 可能已从 `ict_engine::config` 直接 import 同名函数。迁到 application surface 时，必须同步删除这些旧 import，否则会触发 `E0252` 重复导入。
   - 另一个坑：`pipeline_shared.rs` 中的 trace helper 签名，可能与 `config` 旧版 helper 不同。不能机械替换调用点，需先核对参数表再改；本次已验证 `raw_market_regime_trace` / `raw_liquidity_context_trace` 需显式传 `label`, `evidence_label`, `sweep_count`, `fvg_count`，否则会触发 `E0061` 参数数目不符。
2. 再迁最独立的 symbol/market helper
   - `infer_market_from_symbol`
   - 这是一个低风险切口，适合作为 builder 前的单独一刀
3. 再下沉 builder 前置 helper，再碰 builder trio
   - 已验证应先收：
     - `effective_trade_outcome_win_probability`
     - `build_pre_bayes_entry_quality_bridge`
   - 这两者下沉后，`build_expansion_factor_pipeline_report_with_registry` 才更适合真迁
   - 迁移时需注意：
     - `pipeline_shared.rs` 需要补入真实类型 import，而非继续用 `main.rs` 本地定义：
       - `crate::bbn::Node`
       - `crate::factor_lab::FactorDiagnostics`
       - `crate::planner::ProbabilisticDecisionSnapshot`
     - `src/application/belief/mod.rs` 也要同步 `pub use`，否则 `main.rs` 仍无法走稳定 facade surface
   - 另一个坑：若顶层 `main.rs` 删除了 `ParsedMultiTimeframeEvidence` import，测试模块仍可能直接构造该类型，需在 `#[cfg(test)] mod tests` 中单独补：
     - `use ict_engine::analyze::multi_timeframe_parse::ParsedMultiTimeframeEvidence;`
4. 不要立即迁 `pre_bayes_evidence_policy`
   - 它表面很小，但实测仍隐含依赖：
     - `env_f64`
     - `env_bool`
     - `compute_hash`
   - 若不先处理这三个底层 helper，直接迁 policy 会失败并需回滚
4. 再考虑 `build_frame_features_for_market`
5. 最后再做 builder trio 真迁

### 重要验收规则
- 新建 `pipeline_builder.rs` facade 不算 builder 已迁
- 若已将实现体搬到 `application/belief/pipeline_builder.rs`，但 `main.rs` 仍保留同名薄包装/转调函数，只能汇报为“实现体已迁、兼容包装仍在”，不可汇报为“main.rs 已去定义”
- 只有当以下搜索在 `src/main.rs` 中不再命中时，才算“真迁成功”：
  - `fn build_expansion_factor_pipeline_report\(`
  - `fn build_expansion_factor_pipeline_report_with_registry\(`
  - `fn build_expansion_factor_pipeline_report_from_registry\(`
- 若搜索仍命中，则只能说“surface 收口/兼容层完成”，不可汇报为实现体已迁
- 删除这些包装时，不可做整文件/全局字符串替换；必须逐调用点定点改名并每批次立即 `cargo check`
- 对 `main.rs` 新 application surface 接线，稳法应再分层：
  1. 先提交纯 application surfaces（builders/adapters/contracts），不要同一提交里就大改 `main.rs`
  2. 再挑“最小独立输出点”逐个接线，优先 backtest/summary 类命令，暂缓复杂 analyze/update 主链
  3. 每次只改一处 `println!` 或一个返回点，保持原 `report` 不变，只额外附加 `compact_*` / `reflection_bundle` 等 application 输出
  4. 一旦 patch 命中多处或字段不匹配，立即停止，不要硬替换
- 已验证优先接线顺序：
  1. `backtest_command` 最终输出
  2. `factor_backtest_command` 最终输出
  3. `run_expansion_sop` 非 mutation 分支输出
  4. 再考虑 analyze / factor_research
- 已验证 reflection 不能直接拿通用 `build_prior_artifact` / `build_postmortem_artifact` 生硬接 `main.rs` 大报表；应先补专用或宽松 adapter，再接线
  - 推荐先建：`application/reflection/adapter.rs`
  - 例如：`build_reflection_bundle(...) -> { prior, postmortem }`
  - adapter 输入要故意宽松，只吃最小公共字段，避免 `UpdateReport` / `ResearchReport` / `AnalyzeReport` 字段差异直接炸编译
- 新 application surface 接线还有一条验收补充：
  - 先看 `git status` 仅改预期文件
  - 再 `cargo fmt --all && cargo check -q && cargo test -q`
  - 若 `main.rs` 被误替换到结构破坏，最快回退仍是：`git checkout -- src/main.rs`
- 已验证稳妥收尾顺序：
  1. 先在 `main.rs` 顶部引入 application 层别名：
     - `build_expansion_factor_pipeline_report as build_expansion_factor_pipeline_report_v2`
     - `build_expansion_factor_pipeline_report_with_registry as build_expansion_factor_pipeline_report_with_registry_v2`
  2. 逐调用点小批替换，且同步核对参数顺序。
     - 注意：application 层 `with_registry` 签名是
       `(symbol, factor_name, candles, multi_timeframe_summary, registry)`
       不是旧包装的 `(symbol, factor_name, candles, registry, multi_timeframe_summary)`
     - 若机械只改函数名、不换参数位次，会触发 `E0308`
  3. 每改 2~3 个调用点立刻 `cargo check`
  4. 所有调用点切完后，再删 `main.rs` 中 3 个包装定义
  5. 最后跑 `cargo fmt --all && cargo check && cargo test`
- 另一个实战坑：为压 unused import 而删除顶层 `build_frame_features_for_market` import 后，`#[cfg(test)] mod tests` 里仍可能直接调用它。若测试报 `E0425`，需在测试模块单独补：
  - `use ict_engine::config::build_frame_features_for_market;`
- 若一次性替换误伤 `main.rs` 结构并出现大面积语法错误/未闭合分隔符，最快止损法是：
  - 立即 `git checkout -- src/main.rs`
  - `cargo check`
  - 回到“逐调用点、小批次、每批校验”的稳法

### 子代理治理经验
- 子代理在此类任务上常会：
  - 把 facade/导出层收口误报成实现迁移完成
  - 或偏题去迁无关 helper（如通用 math/indicator helpers）
- 因此关键迁移必须人工复核：
  - 复查目标文件是否真的含实现体
  - 复查 `main.rs` 是否还保留原始 `fn` 定义
  - 不能只看 `cargo check/test` 绿就宣布完成

### 已验证的更稳推进法：先 application surfaces，再单点接线
当用户额外要求同时满足：轻量化、agent 友好、token 友好、引导友好、历史回测路径、prior/反思、以及无痛迭代 BBN 时，不要直接把复杂 `main.rs` 输出链一次性改到位。

更稳顺序：
1. 先新增 `src/application/` 下的 canonical surfaces（可先从骨架与 builders 开始）
   - 已验证可先建：
     - `application/reporting/*`
     - `application/reflection/*`
     - `application/backtest/*`
2. 先提交这些 surfaces，自身保持 `cargo check/test` 全绿
3. 再从 `main.rs` 里挑“最小独立输出点”做单点接线
4. 每次只改一处 `println!` / 单一输出分支，改完立刻 `cargo fmt && cargo check && cargo test`
5. 同类接线形成稳定套路后，再复制到第二、第三处
6. reflection 相关输出若字段不齐，先补 adapter，再接 `main.rs`

### 已验证的 backtest 输出接线套路
适用场景：
- 某命令已有完整 `report`
- 只需在不破坏原消费面的前提下增加 compact/application 输出

已验证稳定做法：
- 保留原始 `report`
- 额外构造 `compact_backtest_report`
- 最终输出组合 JSON：
  - `report`
  - `compact_backtest_report`

此套路已在下列类型输出点验证可行：
- `backtest_command`
- `factor_backtest_command`
- `run_expansion_sop` 的非 mutation 分支

关键经验：
- 先选输出点孤立、输入齐全、逻辑简单的命令
- 不要一上来碰 analyze 主链或 update/research 这类高耦合命令
- 先形成 2~3 处稳定样板，再推广

### reflection 接线经验
- 通用 `ReflectionBundle` adapter 本身不够时，优先新增“报告类型专用 adapter”而不是硬在 `main.rs` 里拼字段
- 已验证：`ResearchReport` 需要单独 `research_adapter.rs`
- `ResearchReport` 专用 adapter 已验证可稳定依赖的字段：
  - `report.research_objective`
  - `report.best_factor`
  - `report.multi_timeframe_summary`
  - `report.artifact_decision_summary.consumed_trend_status`
  - `report.provenance.data_fingerprint`
  - `report.recommended_next_command`
  - `report.recommended_commands.research.command`
- 已踩坑：不要假设下列字段/形状存在：
  - `report.provenance.run_id`
  - `report.recommended_commands.items`
  - `report.recommended_commands` 可直接 `Display`
- 经验法则：
  - 若 `main.rs` 接 reflection 时出现字段名不一致、推荐命令结构不一致、时间戳/运行标识不一致
  - 不要继续 patch `main.rs`
  - 先回到 `application/reflection/` 补专用 adapter
  - 先用 adapter 内部把 `CommandRecommendations` 压成 `Vec<String>` 或单个 `command` 字符串，再让 `main.rs` 只消费 `ReflectionBundle`

### analyze 输出接线经验
- 旧经验曾是：`AnalyzeReport` 定义在 `main.rs` 时，不要先在 `application/reporting/` 直接依赖它；否则会因 bin 私有类型面卡死
- 新验证后的更稳升级路线：**先把 analyze report types 升为 lib surface，再真迁 emit**
- 已验证 one-shot 可行，但有两个实战坑必须提前写死：
  1. `src/analyze_report_shell.rs` 里的 `AnalyzeSupporting` 必须补齐当前 `main.rs` 真字段面，至少包括：
     - `objective_jump_weight: Option<f64>`
     - `staged_orchestration_trace: Option<serde_json::Value>`
     否则替换到 lib surface 后会直接在构造点炸字段缺失
  2. `src/analyze_sections.rs` 必须 **re-export** 既有 analyze 类型，而不是复制一套同名 struct：
     - `pub use crate::analyze::multi_timeframe_section::AnalyzeMultiTimeframeSection;`
     - `pub use crate::analyze::technical_price_section::TechnicalPriceSection;`
     - `pub use crate::analyze::options_hedging_section::OptionsHedgingSection;`
     - `pub use crate::analyze::smt_correlation_section::SmtCorrelationSection;`
     若自己再定义同名类型，会触发经典报错：
     - `expected TechnicalPriceSection, found a different TechnicalPriceSection`
     - `expected AnalyzeMultiTimeframeSection, found a different AnalyzeMultiTimeframeSection`
  1. 新建并导出 `src/analyze_report_shell.rs`
     - 承接：
       - `AnalyzeReport`
       - `AnalyzeMeta`
       - `AnalyzeSupporting`
       - `AnalyzeBars`
       - `AnalyzeModelState`
       - `AnalyzeLabels`
       - `AnalyzeIctSummary`
       - `AnalyzeTradeOutcomeSummary`
       - `AnalyzeEntryQualitySummary`
     - `src/lib.rs` 必须同步加入：
       - `pub mod analyze_report_shell;`
  2. 新建并导出 `src/analyze_sections.rs`
     - 承接：
       - `AnalyzeSections`
       - `PriceActionSection`
       - `RegimeBayesianSection`
       - `TradePlanSection`
     - `src/lib.rs` 必须同步加入：
       - `pub mod analyze_sections;`
  3. 为避免“同名不同类型”再次炸编译，`analyze_sections.rs` 不能复制一套 `TechnicalPriceSection` / `OptionsHedgingSection` / `AnalyzeMultiTimeframeSection` / `SmtCorrelationSection`
     - 正确做法是 `pub use` 既有模块类型：
       - `crate::analyze::technical_price_section::TechnicalPriceSection`
       - `crate::analyze::options_hedging_section::OptionsHedgingSection`
       - `crate::analyze::multi_timeframe_section::AnalyzeMultiTimeframeSection`
       - `crate::analyze::smt_correlation_section::SmtCorrelationSection`
     - 否则 `main.rs` 会出现：
       - `expected TechnicalPriceSection, found a different TechnicalPriceSection`
       - `expected AnalyzeMultiTimeframeSection, found a different AnalyzeMultiTimeframeSection`
  4. `main.rs` 顶部改为从 lib surface import：
     - `use ict_engine::analyze_report_shell::{...};`
     - `use ict_engine::analyze_sections::{...};`
     - 同时删除旧本地 struct 定义
  5. 在类型面稳定后，才把下列函数真迁到 `src/application/reporting/analyze_output.rs`：
     - `build_analyze_policy_outputs`
     - `emit_analyze_output`
     - `emit_analyze_live_output`
  6. `application/reporting/mod.rs` 需同步 re-export：
     - `build_analyze_policy_outputs`
     - `emit_analyze_output`
     - `emit_analyze_live_output`
  7. `main.rs` 接线后，普通 analyze 命令应改为：
     - `emit_analyze_output(&report, output_format.as_cli_str())`
     而不是继续传 `OutputFormat`；否则会报签名不匹配
  8. 此迁移还会暴露一个连带依赖：`resolved_vote_scorecards` 若此前只在 `main.rs` 本地 helper 中可见，删 helper 后其它调用点会失联
     - 稳法：直接改为 import application surface：
       - `use ict_engine::application::orchestration::resolved_vote_scorecards;`
- 因此，analyze emit 的稳妥顺序应更新为：
  1. 先下沉 reporting bundle 构造
  2. 再升格 `AnalyzeReport` / section types 到 lib surface
  3. 再真迁 `build_analyze_policy_outputs`
  4. 再真迁 `emit_analyze_output` / `emit_analyze_live_output`
  5. 最后删 `main.rs` 旧定义与旧 helper
- 新验证稳法：先把两处 emit 共享的“reporting bundle 构造”下沉到 `src/application/reporting/analyze_output.rs`，不要急着先搬整个 `emit_analyze_*`
  - 已验证可新增：
    - `build_analyze_compact_evidence(...)`
    - `build_analyze_reporting_bundle(...) -> (CompactAnalyzeReport, AgentGuidanceReport, HumanAnalyzeReport)`
  - `main.rs` 中的 `emit_analyze_output` / `emit_analyze_live_output` 先改为只做：
    1. 准备 `AnalyzeHumanInput`
    2. 调 `build_analyze_reporting_bundle(...)`
    3. 调现有 `emit_analyze_output_envelope(...)` / `emit_analyze_live_output_envelope(...)`
  - 这样可先消两大段重复构造：
    - `objective_jump_weight -> compact_evidence`
    - compact / agent / human report 三连构造
  - 随后已验证可继续真迁到同文件：
    - `build_analyze_policy_outputs`
    - `emit_analyze_output`
    - `emit_analyze_live_output`
  - 前提不是硬搬，而是先把 `AnalyzeReport` 相关类型升格为 lib surface；否则仍会被 bin 私有类型面卡住
- `application/reporting/mod.rs` 需同步：
  - `pub mod analyze_output;`
  - `pub use analyze_output::{...};`
  否则主程序无法走稳定 re-export surface
- 迁到 `application/reporting/analyze_output.rs` 后，`main.rs` 顶部应删掉不再使用的：
  - `build_compact_analyze_report`
  - `build_agent_guidance_report`
  - `build_human_analyze_surface`
  避免 unused import 噪声
- `AnalyzeSections` 不能假设有统一 `.summary` 字段；已验证应直接取现有 narrative / labels 组装：
  - `report.analysis.price_action.narrative`
  - `report.analysis.technical_price.narrative`
  - `report.analysis.smt_correlation.narrative`
  - `report.analysis.trade_plan.narrative`
  - `report.analysis.regime_bayesian.{regime_label, liquidity_label, selected_direction}`
- 因此，analyze 人类输出的稳妥映射为：
  - 基本价格结构分析 <- `price_action.narrative`
  - 技术面价格分析 <- `technical_price.narrative`
  - SMT相关性分析 <- `smt_correlation.narrative`
  - Regime分类结合贝叶斯分析并给推测概率 <- `format!("regime={} liquidity={} direction={:?}", ...)`
  - 交易计划 <- `trade_plan.narrative`
- 已验证：先在普通 `analyze_command` 上落本地 helper，再复制到 `analyze_live_command`，成功率明显高于直接碰 live 主链
- `analyze_live_command` 还应优先走 helper 分层：
  1. helper 先只接 `SourceSnapshot`
  2. 再接 `DecisionFreshnessGate`
  3. 最后再补 reporting 三视图
  4. 若要再补 BBN 相关输出，优先接 `BeliefShadowPolicySurface`
- 此四步已全部验证可行；当前 `emit_analyze_live_output` 已稳定同时输出：
  - `source_snapshot`
  - `freshness_gate`
  - `compact_report`
  - `agent_report`
  - `human_report`
  - `belief_shadow_policy`
- 普通 `analyze_command` 也已验证可先用本地 `emit_analyze_output` helper 输出三视图与 `belief_shadow_policy`
- 若要继续冲 BBN 侧能力，不要直接在重复块内手拼 `policy_lineage`；应先本地新增一个唯一 helper，如：
  - `build_analyze_policy_outputs(report: &AnalyzeReport) -> Result<(BeliefShadowPolicySurface, BeliefPolicyLineageSurface)>`
  再让 `emit_analyze_output` / `emit_analyze_live_output` 调它
- 这样能把 5/8/10 与 2/3/4 分步抬升，且每一步都保持低回滚成本

### BBN / policy lineage 接线经验
- 已验证可先建 canonical surfaces：
  - `BeliefShadowPolicySurface`
  - `BeliefPolicyLineageSurface`
- `BeliefShadowPolicySurface` 适合直接吃：
  - `report.supporting.canonical_belief_report`
  - `load_pre_bayes_policy_history(...).last()`
- `BeliefPolicyLineageSurface` 适合吃：
  - 完整 policy history
  - 当前 gate status
- 已踩坑：不要在 `factor_research_command` 里硬接 `BeliefShadowPolicySurface`
  - 该路径拿不到现成 canonical belief packet
  - 会误以为 `agent_context_bundle` 内有 `canonical_belief_report`
  - 实测并无此字段，直接报编译错
- 正确路线：
  - 先在 analyze / analyze-live 这类已经持有 `canonical_belief_report` 的路径接
  - 再视需要通过专用 helper 向 research/update 传播
- `PreBayesPolicyRecord` 结构也有实战坑：
  - 没有 `uses_soft_evidence`
  - 没有 `evidence_quality_score`
  - 仅有 `policy` 与 `diff_from_previous`
- 因此在 shadow surface / lineage surface 中，若需要这些派生语义，应从：
  - `diff_from_previous.changed_fields`
  - `policy.version`
  派生，而不要假设 record 直接有平铺字段
- `PreBayesPolicyDiff` 当前也没有 `evidence_quality_score_delta`；若要给 surface 一个机械分数，可先用 `changed_fields.len() as f64` 作为低成本占位信号，后续再升级
- 已验证继续冲 10 分时，最稳顺序应是：
  1. 先建 / 更新 canonical surface
  2. 再在 analyze helper 中接
  3. 最后才考虑 research/update 复用

### 高风险反模式（已踩坑）
- 不要对 `main.rs` 做全文字符串替换来批量改 builder 调用名或输出块
- 已验证此法会：
  - 误改多个不相关调用点
  - 造成参数顺序颠倒
  - 严重时破坏文件结构，触发 unclosed delimiter / 截断文件
- 正确做法：
  - 用 `read_file` 精确定位窗口
  - 用 `patch` 做单点、带充分上下文的替换
  - 每改一批即验证

### 输出接线决策规则
优先级应为：
1. backtest / factor_backtest / expansion_sop 这类独立输出命令
2. factor_pipeline_debug 这类局部调试命令
3. factor_research / update 这类中耦合命令（最好先有专用 adapter）
4. analyze 主链最后做

## Stage 0：先做仓树一致化，不可跳过

在尝试继续从 `main.rs` 抽 `workflow_status / artifact_status / pre_bayes / factor_pipeline_debug` 到 `src/commands/*` 前，必须先确认 **lib crate surface 与 bin surface 自洽**。已验证：仅 `src/main.rs` / bin target 全绿，并不代表可以安全继续 extraction。

### 已验证的典型阻塞信号
若在把新模块接入 `src/lib.rs` 或 `pub mod commands;` 后立刻出现下列错误，应停止 extraction，转做一致化修复：
- `file not found for module ...`（如 `application/belief/mod.rs` 声明了 `logic_family`，但文件不存在）
- `#[path = "..."] mod tests;` 指向的测试文件缺失（如 `pipeline_shared_tests.rs`）
- `mod.rs` / `pub use` surface 与子模块真实定义不一致
  - 例如 `ensemble_vote.rs` 依赖 `EnsembleDecision` / `EnsembleHardBlockArtifact` / `build_*surface`，但 `application/orchestration/mod.rs` 当前并未导出或子模块已漂移
- helper 已在 `main.rs` / tests 中按新签名调用，但 application 层真实函数仍是旧签名
  - 本次已验证：`adapt_factor_pipeline_debug_report` 实际仍是多参数签名，不是 input-struct 签名
- 类型面漂移
  - 本次已验证：`types::Symbol` 只有 `NQ/ES/YM`，但 `planner/trade_plan.rs` 仍假设存在 `GC/CL`
  - `StrategyRecommendation` 字段面与 `bbn/adapters/legacy_pre_bayes.rs` 构造面不一致
  - `bootstrap_particle_summary()` 调用与定义参数面不一致

### 一致化修复顺序
在任何 command extraction 前，先按此顺序处理：
1. `src/lib.rs` 与各 `mod.rs` 的模块声明自洽
   - 删除失效 `pub mod ...`
   - 或补回缺失文件
2. `#[cfg(test)]` / `#[path = ...]` 测试模块自洽
   - 删除失效路径引用
   - 或补回最小测试文件
3. re-export surface 自洽
   - 先让 `application/*/mod.rs` 与子模块真实定义一致
   - 不要让新 extraction 建立在 broken re-export 面之上
4. helper / adapter 签名统一
   - 先确认唯一正式签名，再改所有调用点
5. 类型面统一
   - `Symbol` / `StrategyRecommendation` / temporal helper 等基础类型先一致
6. 只在以下三项都通过后，才恢复 extraction：
   - `cargo check`
   - `cargo clippy --all-targets --all-features -- -D warnings`
   - `cargo test`

### 决策规则
- 若 `main.rs` / bin 绿，但 `lib.rs` 一接新模块就炸：问题不在 extraction 方案，而在仓树一致性。
- 此时不要继续抽 `commands/*`，否则只会把隐藏漂移面扩大。
- 正确做法是：**先做 Stage 0 repo-consistency recovery，再回到 staged extraction。**

## workflow extraction 规则
`workflow` 核心实现不可先做。

因为以下函数簇在此仓高度耦合：
- `build_workflow_snapshot`
- artifact history / trends / lineage / decision summary
- analyze post-persist path
- prompt injection
- stage snapshot builders

必须等：
- analyze/application ownership 更清
- artifact helpers 更独立
- main.rs 的 report / prompt / state 交织降低后
再做

### 例外：workflow-status report surfaces 可先抽
虽然 `build_workflow_snapshot` 本身高度耦合，但 `workflow-status` CLI 的**报告 shaping 面**（phase dispatch 分支）已被验证为安全的早期提取目标。

已验证可完整迁入 `src/application/orchestration/workflow_status.rs` 的 surfaces 包括：
- `human` / `human-next`（含 `humanize_workflow_command`、hard-block 聚合）
- `ensemble-vote`（含 `WorkflowEnsembleVoteSurface`、scorecard resolution）
- `ensemble-vote-history`（含 `WorkflowEnsembleVoteHistoryView`、`WorkflowHardBlockSummary`）
- `pending-update*` / `execution-candidate*` / `artifact-history-summary` / `artifact-factor/family-trends`
- `artifact-consumed-gate` / `artifact-factor/family-consumed-validation` / `artifact-lineage-summaries`
- `artifact-decision-summary` / `artifact-rule-break*` / `artifact-impact*`
- `artifact-review-rules` / `artifact-review-rule-sources`
- `disagreements` / `diffs`
- `pre-bayes-*` 全家（policy / policy-history / policy-diff / policy-lineage / entry-quality-bridge / soft-evidence / soft-evidence-diff）

关键经验：
- 这些分支原本在 `main.rs` 中做大量手动 JSON 组装、过滤、排序（如 hard-block reason leaderboard、artifact consumed validation 排序、impact 聚合等）
- 把它们抽成 typed adapter structs 和 builder fns 后，`main.rs` 的 phase match 分支几乎全部变成一行 adapter 调用
- 同时可把 `sample_human_workflow_snapshot` 等 fixture 与邻近测试从 `main.rs` 迁到 adapter 模块，减少 CLI 层测试负担
- 不影响 `build_workflow_snapshot` 本身的位置；只负责“已有 snapshot 如何被 CLI 渲染成 JSON”

实战坑与解法：
- `PreBayesPolicyRecord` 没有直接 `version` 字段，版本在 `policy.version` 下；适配器测试需注意字段层级
- `artifact-factor-consumed-validation` 与 `artifact-family-consumed-validation` 的排序逻辑原先在 `main.rs` 中由复杂 `consumed_validation_rank` 实现；抽入 adapter 后可简化或替换为更直接的排序键（如 `consumed_entries -> entries -> name`），同时删除 `main.rs` 死码
- 保持 JSON 输出形状不变是验收关键；adapter 层的测试应验证 typed surface 的字段值，而集成测试验证最终 JSON 不变

结论：
- `workflow-status` report surfaces 的提取可以而且应该提前做
- 它不会解锁 `build_workflow_snapshot` 的迁移，但能显著瘦身 `main.rs` 并确立 CLI -> application adapter 的边界先例

## 判断一刀是否“真成功”
必须同时满足：
1. 仓全绿：
   - `cargo fmt --all`
   - `cargo check`
   - `cargo test`
2. 实现体真搬走，而非只做 facade
3. `main.rs` 搜索命中下降
4. 外部行为不变
5. 若失败，立即 clean rollback，不留半迁移破面

## 实操建议
- 先 `search_files` 找函数定义与调用点
- 再 `read_file` 抽依赖窗口，不要全文件硬读
- 每刀只动一个层次：
  - helper
  - adapter
  - facade
  - implementation
  绝不混做
- 子代理若试抽失败，保留“失败原因”并回滚，然后改刀序

## 反模式
- 看到 `fn` 很大就直接搬
- 先抽 workflow
- 只建 `pipeline_builder.rs` facade 就宣布 builder 已迁
- 顺手夹带 clippy/算法/业务改动
- 让 repo 带着半迁移状态继续下一刀

## 验证命令
```bash
cargo fmt --all
cargo check
cargo test
```

若要确认某实现是否真的离开 `main.rs`：
```bash
search_files pattern="fn build_expansion_factor_pipeline_report\(|fn build_expansion_factor_pipeline_report_with_registry\(|fn build_expansion_factor_pipeline_report_from_registry\(" target="content" path="src" file_glob="*.rs"
```

## 适用边界
- 主要针对 `ict-engine`
- 对其他“monolithic main.rs + partial application extraction” Rust CLI 仓亦可借鉴
- 但若别的仓没有这种深耦合，不要机械套用此顺序
