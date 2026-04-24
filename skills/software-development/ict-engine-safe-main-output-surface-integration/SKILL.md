---
name: ict-engine-safe-main-output-surface-integration
description: Safely integrate new application/reporting/reflection/backtest surfaces into ict-engine main.rs outputs without breaking the repo. Use when extending output wiring in a large monolithic main.rs with repeated println!/JSON blocks.
---

# ict-engine safe main output surface integration

## 何时用
- 在 `ict-engine` 中，要把新 `application/*` surface 接入 `src/main.rs` 输出
- 目标是把 analyze/backtest/research/live 等命令输出改成组合 JSON 或 helper 驱动输出
- `main.rs` 很大，存在大量重复 `println!("{}", serde_json::to_string_pretty(...))` 或相似块
- 任务容易因“文本替换误命中多个相似块”导致回滚

## 核心经验
此仓中，最危险的不是业务逻辑，而是：
- `main.rs` 体量极大
- 相似输出块很多
- 用宽匹配 patch 或整文件读回重写，极易误伤

实践证明，最稳路径是：
1. 先把 canonical surface 放进 `application/*`
2. 若主链需要接线，先新增一个本地 helper（唯一名字）
3. 再让目标 command 只改成调用 helper
4. 每次只改一个输出点
5. 每次都 `cargo fmt --all && cargo check -q && cargo test -q`

## 已验证反模式
### 1. 宽字符串替换 main.rs
- 直接把 `build_expansion_factor_pipeline_report(` 全局替换成别名调用
- 直接替换通用 `println!("{}", serde_json::to_string_pretty(&report)?);`

后果：
- 多处命中
- 参数顺序被交换
- 大文件被污染
- 回滚成本高

### 2. 用 read_file 内容整文件回写
在 Hermes 中 `read_file()` 返回带 `LINE_NUM|` 前缀内容。
若把其结果直接写回文件，会把行号写进源码，导致编译损坏。

结论：
- 不要用 `read_file` 结果做整文件 rewrite
- 若必须做程序化改写，先用 `terminal`/真实文件读取；但在本仓优先不用整文件改写

### 2b. 用 `execute_code` + `hermes_tools.read_file` 读已读文件后整文件回写
本轮又验证一类危险路径：
- 文件此前已被 `read_file` 读过
- 之后在 `execute_code` 里再次调用 `hermes_tools.read_file(...)`
- 返回的 `content` 可能不是源码本体，而是缓存提示：
  - `File unchanged since last read. The content from the earlier read_file result in this conversation is still current — refer to that instead of re-reading.`
- 若把这段提示当源码再 `write_file` 回去，会直接污染文件首行并导致编译损坏

结论：
- 不要把 `execute_code` 中 `hermes_tools.read_file(...)["content"]` 当作可安全回写的原始文件内容
- 若必须脚本化改写，优先在脚本内直接 `Path(...).read_text()` 读取真实文件，再做最小替换
- 对 `src/main.rs` 这类大文件，仍以局部 `patch`、必要时 `git restore --source=HEAD -- src/main.rs`，再配合 `cargo check` 列迁移清单为先

### 3. 同时把多个新 surfaces 接到一个复杂输出点
如一次性把：
- reporting 三视图
- reflection bundle
- source snapshot
- freshness gate
都塞进一个复杂 command 尾部

结论：
- 先一类一刀
- 先最小组合，再扩展

## 推荐做法

### 路线 A：先做 application surface
优先新增：
- `application/reporting/*`
- `application/reflection/*`
- `application/backtest/*`
- `application/data_sources/*`
- `application/decision_freshness.rs`
- `application/factor_lifecycle/*`
- `application/belief/*policy/shadow*`

先让这些模块独立通过编译和测试。

### 路线 B：主链接线时，先建本地 helper
在 `main.rs` 中，针对每条输出链：
- `emit_analyze_output(...)`
- `emit_analyze_live_output(...)`
- `emit_update_output(...)`
- 其他类似 helper

规则：
- helper 名必须唯一
- helper 内做 surface 组合
- 原 command 只替换成 `emit_xxx_output(&report)`
- 若要补“真实反思链”，优先复用 `application/reflection::build_reflection_bundle(...)`，不要临时手拼散字段到主输出末尾

这样 patch 唯一，风险最低。

### workflow-status / analyze agent-surface 薄面收口经验
当发布前审查指出 agent 解析成本过高时，不要只新增 `--agent` 开关名而继续复用 `compact` 或保留自由摘要句；要把 agent 面做成真正单层 automation surface。

本仓已验证更稳做法：

1. `workflow-status --agent` 不要继续复用 `compact_workflow_status_view(...)`
   - 单独新增 `agent_workflow_status_view(snapshot, persisted_scorecards)`
   - 只保留：
     - `symbol`
     - `generated_at`
     - `focus_phase`
     - `focus_reason`
     - `latest_phase`
     - `latest_phase_summary`
     - `blocking_status`
     - `blocking_reason`
     - `hard_block_active`
     - `next_command`
     - `next_command_source`
     - `pending_actions` top 3
     - `risk_flags` top 3
     - `top_disagreement`
     - `top_actionable`
     - `ensemble`
   - 不再输出：
     - `recommended_next_command`
     - `disagreements` 全列表
     - 与 compact 重复的宽面字段
2. `emit_workflow_status_output(...)` 中把 `Compact` 与 `Agent` 分支拆开
   - `Compact` 继续走 `compact_workflow_status_view(...)`
   - `Agent` 改走新 helper
3. 给主文件补最小回归：
   - 断言 agent 面存在 `next_command`
   - 断言 agent 面不存在 `recommended_next_command`
   - 断言 agent 面不存在 `disagreements`
   - 断言 agent 面存在 `top_disagreement`

已验证测试：
- `cargo test test_workflow_status_agent_view_is_thinner_than_compact -- --nocapture`

4. `analyze --agent` 也不要保留自由摘要句 `summary`
   - `AgentGuidanceReport` 去掉 `summary`
   - 改成机械字段面：
     - `direction`
     - `entry_state`
     - `pre_bayes_gate`
     - `next_command`
     - `decision`
     - `evidence`
     - `risks`
     - `recommended_next_actions`
5. `decision` 优先承载 `decision_hint`
   - 比 workflow reason 更接近真正执行线索
   - 比自然语言 summary 更适合 agent
6. 只改 `build_agent_guidance_report(...)` 签名与两处调用点：
   - `emit_analyze_output(...)`
   - `emit_analyze_live_output(...)`
7. 顶层 JSON/agent 面接线完成后，README 要同步明确：
   - `workflow-status --agent` 比 `--compact` 更薄
   - `analyze --agent` 仅保留 execution surface 所需字段

已验证测试：
- `cargo test agent_guidance_has_next_actions -- --nocapture`
- `cargo check`

经验规则：
- 对 agent 面，删自由摘要优先于继续润色摘要文案
- `decision_hint` 可长，但应仍是机器可消费的单字段；不要再叠一层 summary 包装
- `compact` 允许偏综述；`agent` 必须偏执行
- `Agent` 分支与 `Compact` 分支一旦语义不同，就应拆 helper，而非共享一个 view 后靠下游猜字段

### analyze/reporting human-surface 收口经验
当发布前要把 `analyze --human` 收成更像交易台摘要的三行面时，最稳做法是：
1. 不改五段主体结构，先只补顶部三行：
   - `summary_line`
   - `action_line`
   - `next_action_line`
2. 在 `src/application/reporting/human_report.rs` 让 builder 显式接三条可选首部行：
   - `build_human_analyze_report(summary_line, action_line, next_action_line, ...)`
3. 在 `main.rs` 只做极小 helper：
   - `human_direction_bias_label(Direction) -> "Bull bias" | "Bear bias" | "Neutral bias"`
   - `human_action_line(&[FactorIterationPrompt]) -> "Action: TUNE structure_ict"` 这类单行
4. 精确补两处接线：
   - `emit_analyze_output(...)`
   - `emit_analyze_live_output(...)`
5. 不要改动下方五段分析正文；只在顶部摘要层收口

已验证可复用格式：
```text
NQ | Bull bias | Entry: medium | Gate: observe_only | Quality: 0.244
Action: TUNE structure_ict
Next: cargo run -- factor-research --symbol NQ --data <15m.json> --factor structure_ict
```

规则：
- `Direction::{Bull,Bear,Neutral}` 不要直接 `{:?}` 暴露给 human 面；用自然词组映射
- `Action:` 优先来自 `factor_iteration_queue` 的首个非 keep 项
- 若队列为空，回退到 `Action: OBSERVE no_factor_change`
- 先补/更测试，再改调用点

对应验证：
- `cargo test human_report_renders_summary_lines_first -- --nocapture`

### analyze 输出面脱敏经验
本仓已验证：`workflow-status` 已走 `redact_local_paths_in_value(...)`，但 `analyze` 若仍直接 `println!(serde_json::to_string_pretty(...))`，会重新泄露本机绝对路径。

稳做法：
1. `Json` / `Compact` / `Agent` 三面统一改走：
   - `print_redacted_json(&full_output)`
   - `print_redacted_json(&compact_report)`
   - `print_redacted_json(&agent_report)`
2. `Human` 面不要直接 `println!(human_report.render())`
   - 改为 `println!("{}", redact_local_paths(&human_report.render()))`
3. 这样 `analyze` 与 `workflow-status` 的路径卫生规则一致

结论：
- 新输出面一旦接入，别只验证 schema/可读性；必须同时核验是否绕过既有 redaction helper
- 发布前若用户明确指出 `workflow-status` 泄露路径，通常 `analyze` 同类 surface 也应同轮补齐，而不是只修一条命令
- 对 `workflow-status`，不要只靠人工 smoke 判断已脱敏；补一个主文件回归更稳：用 `sample_human_workflow_snapshot()` 构造含 `/tmp/...` 历史路径的 human view，执行 `redact_local_paths_in_value(&mut value)` 后断言 JSON 字符串含 `<local-path>` 且不再含原始 `/tmp/a.json`、`/tmp/b.json`。这样可直接守住 `--phase human` / `human-next` 这一条容易被忽略的发布面。

### update 输出接线经验
`update_command` 适合采用：
1. 新增 `emit_update_output(report: &UpdateReport) -> Result<()>`
2. 用 `report.agent_prompts.prompts` 抽取反思 evidence
3. 用 `report.recommended_next_command` 生成 `next_candidates`
4. 直接复用：
   - objective = `report.agent_prompts.workflow`
   - expected_regime = `report.workflow_state.phase`
   - expected_direction = `report.agent_action_plan.items.first().map(|item| item.title.clone())`
   - realized_outcome = `report.realized_outcome`
5. helper 输出外层组合 JSON：
```rust
serde_json::json!({
    "report": report,
    "reflection_bundle": reflection_bundle,
})
```
6. 原 `update_command` 末尾只保留：
```rust
emit_update_output(&report)
```

注意：
- `UpdateReport` 当前无 `prompt_workflow` 字段；应取 `report.agent_prompts.workflow`
- `AgentActionPlan` 当前无 `primary_action` 字段；首选 `items.first().map(|item| item.title.clone())`
- `recommended_next_command` 可能为空；允许 `next_candidates` 为空数组，不必强造假值
- 当 repo 中还有其他未提交改动时，提交此类接线修复应优先只 `git add` 目标文件（如 `src/main.rs`）并单独 commit，避免把无关格式化/半迁移改动卷入同一提交
- 做 smoke test 时，可先用独立临时状态目录（如 `/tmp/ict-engine-smoke-state`）验证 `workflow-status` 空状态是否正常，再造最小 JSON candles 跑 `train`/`analyze`
- 此仓 `analyze`/`train` 至少需要 29 根 candle 才能建特征；过短样本会直接报 `need at least 29 candles to build features`，不是接线失败
- 若要验证 update 端到端，不必等真实市场数据；可先用 80 根以上合成 candles 跑 `train -> analyze -> factor-research -> update`，并检查 `reflection_bundle` 是否实出

### 历史数据选择与硬门禁经验
当 repo 需要“记住历史数据路径”但用户又要求每次都重新确认选哪份数据时，推荐做法不是删除路径，而是把路径保留在推荐面上，并把复用动作改成硬门禁。

已验证做法：
1. 扩展 `RecommendedCommand`，新增：
   - `user_data_selection_required: bool`
   - `user_data_selection_prompt: String`
   - `recorded_data_paths: Vec<String>`
2. 在 `CommandContext` 中增加 `user_data_selection_required: bool`
3. `command_recommendations()` 内先汇总历史路径：
   - analyze file 模式：收集 `data_htf/data_mtf/data_ltf`
   - analyze live 模式：收集 persisted `htf/mtf/ltf/spot` path
   - 再补 `research_data` / `paired_data`
4. 对 `research` / `backtest`：
   - 即便已有历史路径和可执行 command，若 `user_data_selection_required=true`，也强制：
     - `ready = false`
     - `missing_inputs += ["user_selected_historical_data"]`
     - `user_data_selection_required = true`
     - `user_data_selection_prompt = "Before using historical data for SYMBOL again, ask the user which dataset to use. recorded_paths=..."`
     - `recorded_data_paths = ...`
5. `render_recommended_command()` 对这类命令输出：
```text
ask-user: <prompt> | blocked until user_selected_historical_data | then <command>
```

结论：
- 这会把“先问用户”从软提醒升为硬门禁
- 同时不会丢失历史路径，仍可审计、展示、回放
- smoke test 应断言：
  - `research.ready == false`
  - `backtest.ready == false`
  - `missing_inputs` 含 `user_selected_historical_data`
  - `recorded_data_paths` 含之前实际用过的路径

### data_fingerprint 漂移排查经验
若 `factor-research` 对同一份历史数据报：
- `comparison_class = different_data_fingerprint`

先查 fingerprint 计算而非先怀疑数据本体。

本仓已验证根因：
- `analyze` 与 `factor-research` 若对同一 candles 使用不同 `source_tag` 传给 `data_fingerprint(...)`
- 即使 candles 完全相同，也会产生不同指纹

排查法：
1. 读 `dataset_comparability()`，确认它先比 `previous.provenance.data_fingerprint == current.data_fingerprint`
2. 读各 command 的 `run_provenance(...)` 调用
3. 查传给 `data_fingerprint(...)` 的 `source_tag`
4. 若同一数据跨 phase 需要判定“同数据”，则应统一 tag

本仓已验证修法：
- 将 `factor-research` 的 fingerprint source tag 从 `"factor-research"` 改成与 analyze 对齐的 `"analyze"`
- 修后同一份数据会从：
  - `different_data_fingerprint`
  变为
  - `same_data_different_config` 或 `same_data_same_config`

重要：
- 若修后结果为 `same_data_different_config`，这通常不是 bug，而是说明数据已对齐，但 research 与 analyze 的 config hash 本就不同
- 不要为了追求 `same_data_same_config` 再错误抹平真正的配置差异

### human-safe workflow triage surface 经验
当 `workflow-status` 的原始 JSON 对贡献者/维护者过重、过内部化时，不必删原 surface；应并行加一个 human-safe triage 面。

### 新增经验：hard-block truth 必须上推到 human-next triage 与 analyze ensemble artifact
当 repo 已有 workflow blocking truth（如 `snapshot.blocking_truth.status/reason/next_command`）且 CLI 顶层已据此阻断推荐动作时，不要让 artifact 层继续输出“看似可执行”的普通下一步。

本仓已验证更稳做法：
1. 先统一 hard-block 判定集合，至少含：
   - `blocked`
   - `bridge_needs_confirmation`
   - `validated_regressing`
   - `credibility_gate_blocked`
2. CLI 顶层 `what_you_should_do_now`：
   - 若命中 hard block，优先取 `blocking_truth.next_command`
   - 不再取 `recommended_next_command`
3. analyze / ensemble artifact 层不要自行重算 phase 历史；优先直接消费：
   - `report.supporting.workflow_snapshot.blocking_truth`
4. 给 `AnalyzeEnsembleVoteInput` 这类 artifact adapter 显式加字段：
   - `hard_blocked: bool`
   - `hard_block_reason: Option<String>`
   - `hard_block_command: Option<String>`
5. stub / artifact builder 内统一规则：
   - hard blocked 时，`recommended_command = hard_block_command`
   - `human_next_triage` 必须自描述，至少含：
     - `hard_blocked=true|false`
     - `hard_block_reason=...`（若 blocked）
     - `command=...`
6. 非 blocked 路径也显式写：
   - `hard_blocked=false`
   防止下游只看字符串时歧义

关键排错经验：
- 不要试图从 `WorkflowSnapshot` 读取不存在的 `phase_history` 或 `current_phase` 来重建 blocking truth。
- 本仓已验证：`WorkflowSnapshot` 没有这些字段；应直接读取已持久化的 `blocking_truth`。
- 若强行重算，容易引入编译错误和口径漂移。

推荐测试：
- `cargo test workflow_status_human_view -- --nocapture`
- `cargo test ensemble_vote -- --nocapture`
- `cargo test test_emit_analyze_output_includes_executor_scorecard_summary -- --nocapture`

结论：
- hard block 不是 CLI 层专属 UI 逻辑；它应成为 CLI 顶层、human-next triage、analyze/ensemble artifact 三处共享的同一事实面。
- 只要顶层已阻断，artifact 层也必须显式写出 `hard_blocked=true` 与阻断 command，避免下游 agent 被“普通 recommended_command”误导。

### ensemble vote 接线与持久化经验
当在 `ict-engine` 中新增 `ensemble_vote` 这类“已计算、需审计、需回放”的并行决策面时，最稳路径不是先改 `main.rs` 大块逻辑，也不是先接真实 CatBoost/XGBoost 依赖；而是按以下顺序走。

已验证稳路径：
1. 先在 `application/orchestration/*` 增 typed artifact：
   - `PosteriorAuditArtifact`
   - `EnsembleVoteArtifact`
   - 输入 adapter（如 `AnalyzeEnsembleVoteInput`）
2. 先用 stub / placeholder executor 产出稳定 schema，再接输出面：
   - analyze JSON 输出加 `ensemble_vote`
   - factor-research JSON 输出加 `ensemble_vote`
   - `ReflectionBundle` 增 ensemble 摘要字段
3. 再补 state 持久化：
   - `ENSEMBLE_VOTE_FILE`
   - `ENSEMBLE_VOTE_HISTORY_FILE`
   - `EnsembleVoteRecord`
   - persistence helper：load/save/append history
4. 再把 artifact 记入 ledger：
   - `artifact_kind = "ensemble_vote"`
   - quality score 可先由 `confidence + consensus_strength` 的简式规则给出
5. 最后才把 workflow snapshot 接上：
   - `latest_ensemble_vote`
   - `recent_ensemble_votes`
   - `artifact_history_summary.ensemble_vote_entries`
6. 完成后再给 `workflow-status` 增 phase alias：
   - `ensemble-vote`
   - `ensemble-vote-history`
   - human / human-next 面再并行补 `ensemble_consensus`

经验规则：
- 若目标是“先让面可见、可审计、可回放”，优先 stub voting，不先接外部 ML crate。
- `analyze` 与 `research` 都应各自产生并落盘 `ensemble_vote`；不要只停留在 stdout surface。
- `workflow-status` 的 phase 路由加新面时，优先只加 `match` 分支，不改默认面。
- 这类新 artifact 最好复用现有 `ArtifactLedgerEntry`，不要另造旁路账本。
- `main.rs` 大文件接线时，先局部 helper，再最小 JSON 增字段；不要广替换重复输出块。
- 若 repo 当前 `cargo check` 失败，先修基线漂移，再继续新面接线；本仓已验证 `PreBayesEvidenceFilter` 字段漂移会阻断后续 ensemble 工作。
- 做回归测试时，最值钱的是断言四件事：
  1. `ensemble_vote.json` 落盘
  2. `snapshot.latest_ensemble_vote` 存在
  3. `workflow-status --phase ensemble-vote(-history)` 可读
  4. `workflow-status --phase human-next` 含 `ensemble_consensus`

已验证补测方向：
- `test_run_factor_research_persists_rankings_and_run_record`：追加断言 research ensemble 落盘 + snapshot 有值
- `test_analyze_command_persists_analyze_run`：追加断言 analyze ensemble 落盘 + snapshot 有值
- `test_workflow_status_command_reads_snapshot`：追加调用 `ensemble-vote` / `ensemble-vote-history`
- `test_workflow_status_human_view_exposes_candidates`：追加断言 `ensemble_consensus`

### file-backed staged policy、特征条件 leaf、双执行器 voting 与 scorecard 闭环经验
当要把 staged orchestration 从 placeholder policy 推进到可配置 executor，但仍不想引入真实 CatBoost/XGBoost runtime 时，最稳做法是：
1. 先保留 `PolicyEngine` trait 不变
2. 让 `CatBoostCompatiblePolicyEngine` 支持：
   - `load_default_or_placeholder()`
   - 默认读 repo 内 sample policy JSON
   - 失败时回退 `placeholder()`
3. 再新增第二份 policy 文件（如 `xgboost_policy.sample.json`），但可继续复用同一兼容读取器
4. 在 ensemble 层中：
   - 各自加载 file-backed executor
   - 各自产出 `PolicyDecisionArtifact`
   - 转成 `EnsembleExecutorDecision`
   - 最后做 weighted voting

已验证规则：
- sample policy 文件应至少提供：
  - `artifact_version`
  - `model_family`
  - `leaf_outputs`
- 初期无需真实 tree traversal；只要 leaf outputs 能驱动：
  - `leaf_id`
  - `recommended_command`
  - `confidence_band`
即可形成稳定 surface。
- staged analyze 路径可直接把 `placeholder()` 替成 `load_default_or_placeholder()`，先实现 file-backed 优先。

#### 新增经验：不要只按 qualification/action 宽匹配 leaf
当 file-backed policy 已进入第二阶段，若仍只按：
- `qualification`
- `action`
选 leaf，会导致 sample policy 虽可运行，但无法代表真实条件路由。

本仓已验证更稳做法：
1. 给 `CatBoostLeafOutput` 增可选条件字段：
   - `gating_status`
   - `selected_direction`
   - `factor_alignment`
   - `selected_entry_quality`
2. `infer()` 时先按这些条件过滤；任一已声明条件不满足，则不命中 leaf
3. 仅当 leaf 未声明某条件时，才对该维度放宽
4. 若无 leaf 命中，再回退默认逻辑

结论：
- 这样 sample policy 已可模拟“基于 feature 的叶子选择”，比只看 action/qualification 稳得多
- 也为后续真实训练产物格式留了演化空间

### history-weighted voting 经验
当双执行器已跑通后，不要长期把 voting 权重硬编码在代码里。
本仓已验证可行过渡法：
1. 先从 artifact ledger 中读取历史 `ensemble_vote` 条目
2. 优先从每条 `EnsembleVoteRecord` 的 `executor_scorecards` 中提取执行器表现
3. 再用 ledger 上的：
   - `quality_score`
   - `consumed_outcome`
   - `consumption_regrade_status`
   作为补充偏置
4. 归一化得出 executor weights
5. 若无历史、不可读、或总分无效，则回退默认权重

已验证实现经验：
- 千万不要把 ledger 路径写死成 `state/NQ/artifact_ledger.json`
- 应由输入带入：
  - `symbol`
  - `state_dir`
- 因此 `AnalyzeEnsembleVoteInput` 需要增加：
  - `state_dir: Option<String>`
- stdout-only / human surface 场景可传 `None`，安全回退默认权重
- analyze/research 的持久化路径应传真实 `state_dir`

已验证 outcome 偏置法：
- `validated_positive` / `win` -> 正向加分
- `validated_negative` / `loss` -> 负向减分
- 再与 `quality_score` 合并后做归一化

### executor scorecard 显式回写经验
若只靠 ledger 文本痕迹估权，长期会变脆。
本仓已验证更稳路径：
1. 定义 `EnsembleExecutorScorecard`
2. 让 `EnsembleVoteRecord` 持有：
   - `executor_scorecards`
3. 让 `ExecutionCandidateArtifact` 也预留：
   - `executor_scorecards`
4. 让 `UpdateRunRecord` 显式持有：
   - `ensemble_executor_scorecards`
5. 新增 helper：
   - `latest_ensemble_vote_for_source_run(...)`
   - `apply_update_outcome_to_executor_scorecards(...)`
6. `update` 消费 analyze/execution artifact 后：
   - 抓对应 source run 的 latest ensemble vote
   - 按 outcome 增量更新每个 executor 的：
     - `wins`
     - `losses`
     - `breakevens`
     - `validated_positive`
     - `validated_negative`
     - `cumulative_quality_score`
     - `last_outcome`
     - `last_updated_at`
   - 再写入 `UpdateRunRecord`

结论：
- 这让 executor-level feedback 从“间接推断”升级为“显式状态”
- 后续若要把 scorecard 独立成专门 state 文件，再抽离即可；先把闭环跑通更重要

### 新增经验：独立 scorecard state、source 标记、canonical loader
当 executor scorecards 已被多个面消费（analyze/research stdout、workflow-status、human-next、update、history weighting）时，不要继续把 `EnsembleVoteRecord.executor_scorecards` 当唯一事实源。

本仓已验证更稳升级序：
1. 先新增独立 state 文件：
   - `ensemble_executor_scorecards.json`
2. 再新增 persistence：
   - `load_ensemble_executor_scorecards(...)`
   - `save_ensemble_executor_scorecards(...)`
3. `persist_ensemble_vote_record(...)` 时同步写：
   - `ensemble_vote.json`
   - `ensemble_vote_history.json`
   - `ensemble_executor_scorecards.json`
4. 给 `EnsembleVoteRecord` 保留兼容镜像：
   - `executor_scorecards`
   - `executor_scorecards_source: Option<String>`
5. 新增 canonical loader，统一业务读取顺序：
   - 先读 `ensemble_executor_scorecards.json`
   - 若空，再退 `latest_ensemble_vote` / `ensemble_vote_history` 中镜像字段
6. 新增统一 resolver helper：
   - `resolved_vote_scorecards(...)`
   - 所有 surface（human、`workflow-status --phase ensemble-vote`、`ensemble-vote-history`）只调 resolver，不手写 fallback
7. 所有外显面都带：
   - `executor_scorecard_source = persisted | fallback`

已验证规则：
- `ensemble-vote` 与 `ensemble-vote-history` phase 不应直接 `serde_json::to_value(&snapshot.latest_ensemble_vote)`；应先补 resolved scorecards 与 source 再输出。
- `workflow_status_human_view(...)` 应接收 persisted scorecards 参数，优先展示独立 state，而非直接读 vote 镜像字段。
- update 路径不要手写：
  - 先 `load_ensemble_executor_scorecards`
  - 再 `latest_ensemble_vote_for_source_run`
  的散逻辑；应统一改走 `load_canonical_executor_scorecards(...)`。
- weighting 路径也应统一改走 canonical loader；仅在 truly no scorecards 时才回退 ledger 文本/历史痕迹。
- `EnsembleVoteRecord.executor_scorecards` 现在应视为 compatibility mirror，不是 canonical truth；注释要写明。

已验证补测方向：
- source resolver：
  - `test_executor_scorecard_surface_marks_fallback_and_persisted`
  - `test_ensemble_vote_history_view_uses_resolved_scorecard_source`
- canonical loader：
  - `test_load_canonical_executor_scorecards_falls_back_to_vote_record`
- human surface：
  - persisted scorecards 应覆盖 sample vote 镜像，并断言 `executor_scorecard_source == "persisted"`

结论：
- 当一个字段既要“兼容旧记录”，又要“成为多 surface 输入”，最稳做法不是立刻删镜像，而是：
  - 先抽独立 canonical state
  - 再统一 resolver / canonical loader
  - 再给所有 surface 加 source 标记
  - 最后才考虑正式废弃镜像字段
- 这套顺序已在 `ict-engine` 验证可持续、低漂移、便于渐进迁移。
结论：
- 对这类并行决策面，最稳是“typed artifact -> output surface -> persistence -> ledger -> snapshot -> workflow-status -> file-backed policy -> feature-conditioned leaf routing -> dual-executor weighted voting -> history/outcome-aware reweighting -> explicit executor scorecards updated by `update`”。
- 先 stub 审计面，后 file-backed executor，再后 history 权重，再后 scorecard 闭环，能显著降低 `main.rs` 与状态 schema 同时漂移的风险。

本仓已验证做法：
1. 保留原 `workflow-status` 默认完整 snapshot，不破坏 agent/调试面
2. 在 `workflow_status_command()` 中增加 phase 别名：
   - `human`
   - `human-next`
   - `human-next-action`
3. 单独实现 `workflow_status_human_view(&WorkflowSnapshot) -> serde_json::Value`
4. 单独实现 `humanize_workflow_command(&str) -> String`
5. human-safe 面只暴露：
   - `current_status`
   - `what_you_should_do_now`
   - `latest_stage`
   - `pending_actions`
   - `risk_flags`
   - `historical_data_candidates`

经验规则：
- human-safe 面不要硬编码某一自然语言；保持语言中性，交给上层 agent 依用户语言适配
- 若 `recommended_next_command` 是数据选择硬门禁：
  - 将 `ask-user: ... | blocked until user_selected_historical_data | then ...`
    解释成更可读的一句话
  - 但不要丢掉原始 runnable command 的语义
- `historical_data_candidates` 不要依赖不存在的 `WorkflowPhaseSnapshot.recommended_commands`
  - 本仓 `WorkflowPhaseSnapshot` 没有该字段
  - 可优先从 `latest_update.multi_timeframe_summary` 中解析 `path=` 候选
- 这种 human-safe 面的价值在于 triage，不在于替代默认原始 snapshot
- 新增此类 helper 时，先跑一次 `cargo check` 再继续扩展测试辅助 struct；若主文件出现截断/未闭合，应先恢复基线，勿在坏文件上继续叠加功能改动
- 对 `main.rs` 这类超大文件，优先局部 `patch`，不要用大块 V4A patch 同时动 import、helper、测试样例、CLI 参数；容易把已有截断/格式漂移放大成结构性损坏

已验证测试：
- `test_humanize_workflow_command_for_user_data_gate`
- `test_workflow_status_human_view_exposes_candidates`

已验证 smoke：
```bash
cargo run -- workflow-status --symbol NQ --state-dir /tmp/ict-engine-ab-state --phase human-next
```
应返回：
- `current_status.focus_phase`
- `what_you_should_do_now`
- `historical_data_candidates`

结论：
- 对贡献者/维护者，先看 `human-next`，需要深挖时再看原始 `workflow-status`
- 这是典型的“并行 surface”，不是替换 surface

### 路线 C：每次只改一个输出点
推荐顺序：
1. backtest_command
2. factor_backtest_command
3. expansion_sop 默认输出
4. factor_research_command 非 mutation 分支
5. analyze_command
6. analyze_live_command
7. 最后才碰 update/更复杂主链

## 已验证最稳接线模式

### 模式 1：外层组合 JSON，不改原 report struct
不要给大 struct 硬插新字段。
优先：
```rust
println!(
    "{}",
    serde_json::to_string_pretty(&serde_json::json!({
        "report": report,
        "compact_backtest_report": compact_report,
    }))?
);
```

适用：
- `ExpansionSopReport`
- 大型 report struct
- 一改就会波及 serde/构造点的 struct

### 模式 2：helper + surface
如：
- `emit_analyze_output`：接 compact/agent/human/belief shadow/policy lineage
- `emit_analyze_live_output`：接 source_snapshot/freshness/reporting/shadow policy

### builder input struct 收口经验
当目标是压 `clippy::too_many_arguments`，且 builder 已被 `main.rs` 与多个 adapter/test 调用时，最稳改法不是直接大改调用面，而是先把 builder 收口成 input struct。

本仓已验证稳路径：
1. 在 builder 所在模块新增 `*Input`：
   - 如 `BacktestRequestInput`
   - `BacktestResultArtifactInput`
   - `PriorArtifactInput`
   - `PostmortemArtifactInput`
   - `ReflectionBundleInput`
2. `build_*` 改为只收一个 input struct
3. 先改最邻近的 adapter / test / `main.rs` 调用点，不做全局替换
4. 立刻补父级 `application/*/mod.rs` 的 `pub use`
   - 否则 sibling adapter 或 `main.rs` 很容易因新 `*Input` 不可见而编译失败
5. 在 `main.rs` 接线阶段，优先用全限定路径：
   - `ict_engine::application::backtest::BacktestResultArtifactInput`
   - `ict_engine::application::reflection::ReflectionBundleInput`
   这样可避免同轮再扩 import 面，降低大文件误伤风险
6. 每完成一类 builder，就跑该 builder 对应的最小单测，再跑 `cargo check`

关键经验：
- 不要先追整仓 `cargo clippy -D warnings` 全绿；此仓已有大量历史 clippy backlog。
- 更稳验收是：
  - `cargo fmt`
  - 目标 builder/adapter 单测通过
  - `cargo check` 通过
  - 再把剩余 clippy 红项单列汇报，避免把 unrelated debt 误报成这轮改动失败
- 若 patch 只改了 builder 签名，却漏改 `mod.rs` re-export，最常见症状是：
  - 新 input struct 在 sibling module 中 unresolved
  - `main.rs` 只能被迫写很长实现路径或直接编译失败

### 新增经验：input-struct 迁移把 `main.rs` 搞脏后，先回正，再让编译器列迁移清单
当 `clippy::too_many_arguments` 驱动的一批 builder / adapter 被改成 `*Input` struct 后，`src/main.rs` 很容易因旧调用面过多而被误改坏。此时最稳路线不是继续在坏文件上补洞，而是：

1. 若 `main.rs` 已出现大块误替换、结构污染或 diff 明显超出预期，先：
```bash
git restore --source=HEAD -- src/main.rs
```
2. 立刻跑：
```bash
cargo check
```
3. 把 `cargo check` 报出的旧调用点当成权威迁移清单，逐点改，不再做宽替换。

本仓已验证高频残留面包括：
- `build_backtest_result_artifact(...)` -> `BacktestResultArtifactInput { ... }`
- `build_reflection_bundle(...)` -> `ReflectionBundleInput { ... }`
- `build_pre_bayes_entry_quality_bridge(...)` -> `PreBayesEntryQualityBridgeInput { ... }`
- `build_staged_artifacts(...)` -> `StagedArtifactsInput { ... }`
- `build_factor_pipeline_debug_report_v2(...)`
  - 优先改成 `AdaptFactorPipelineDebugReportInput { ... }`
  - 不要在 `main.rs` 继续手抄 13 参数 mapping block
  - 迁移后再搜一轮残留调用（含 report builders / fixtures / tests），避免只改主路径漏掉第二处旧式 13 参数调用
- `AgentPrompt::new(...)` -> `AgentPromptInput { ... }`
  - 先清这种最浅表 constructor 迁移，再跑 `cargo check` 让后续更深层 adapter/input struct 清单浮出

实战规则：
- 先让应用层 builder/input struct 改造落稳，再修 `main.rs` 调用面。
- `main.rs` 调用面要按“调用族”成组清：
  1. backtest result
  2. reflection bundle
  3. pre-bayes entry-quality bridge
  4. staged artifacts
  5. factor pipeline debug report
- 每清一族就 `cargo check`；不要等全部改完再验证。
- 若 `main.rs` 是在尝试大块 patch 时被污染，恢复后宁可重新逐点 patch，也不要继续复用那次大 patch。

结论：
- 对超大 `main.rs`，`git restore` + `cargo check` 常比“继续在坏 diff 上抢修”更快、更稳。
- 编译器报错列表就是最便宜、最可信的迁移路线图。

### 新增经验：旧 builder 调用清完后，先做最小 import 清理；勿整段重写 `belief::{...}`
当 `main.rs` 已把 `build_factor_pipeline_debug_report_v2(...)`、`build_pre_bayes_entry_quality_bridge(...)` 等旧调用改成新 input-struct / adapter API 后，往往会出现一轮“旧 import 已无用”的清理冲动。此时最危险的不是逻辑，而是 import spine 漂移。

本仓已验证高风险模式：
- 为删除旧的 debug-report 类型别名与旧 builder alias，直接重写整段：
  - `use ict_engine::application::belief::{ ... }`
- 结果顺手删掉了仍在别处使用的：
  - `infer_market_from_symbol`
  - `historical_market_jump_objective_weight`
  - `build_expansion_factor_pipeline_report_with_registry as build_expansion_factor_pipeline_report_with_registry_v2`
- 随后 `cargo check` 不再报旧调用签名错，而改报一串 `E0425 cannot find function ... in this scope`

更稳做法：
1. 先完成调用面迁移，再跑一次 `cargo check`
2. 若只剩 unused-import warning，清理 import 时只删已确认无用的具体 symbol：
   - 旧 `build_factor_pipeline_debug_report as ...`
   - 旧 `debug_report::{ Expansion* as ... }`
3. 不要顺手重排/重写整个 `belief::{...}` import 组
4. 每次 import 清理后立刻再跑：
```bash
cargo fmt && cargo check
```
5. 若出现 `cannot find function ... in this scope`，优先判断是 import 被删，不要误判为实现层回退
6. 若 `PreBayesEntryQualityBridgeInput` 需要 `entry_quality_states`，取 `entry_quality_node.states.clone()`；不要对 `Node` 本体误用 `.to_vec()`

实战规则：
- 对 `main.rs` 顶部长 import 组，优先做“删一项、查一次”的最小改动。
- 删除旧 alias 时，保留同域但仍在远处使用的 helper/import；不要因当前编辑点只看到局部而整段收口。
- 当 `cargo check` 从“参数数目不匹配”切换成“找不到函数”时，通常说明调用族已基本迁完，下一步该修 import spine，而不是重改业务逻辑。

结论：
- 大型 `main.rs` 的后期收尾，常常不是业务问题，而是 import surgery。
- import 清理要比调用面迁移更保守；否则很易把已完成的迁移重新打回红态。

## 生命周期相关经验
若要把 lifecycle 接入大报表：
- 不要先改 struct 字段
- 先外层 JSON 包装加入 `factor_lifecycle`
- 只有当构造点很少、类型稳定时，才考虑把字段下沉进 struct

## 新增经验：在 ict-engine 把 command surface 从 `main.rs` 抽到 `src/commands/*` 之前，先做 lib surface 一致性体检
本轮又验证一类高风险路径：
- `main.rs` 已基本回绿
- 于是尝试把 `workflow_status` / `artifact_status` / `pre_bayes` / `factor_pipeline_debug` 迁到 `src/commands/*`
- 再把 `pub mod commands;` 接入 `src/lib.rs`
- 结果不是 command 代码本身出错，而是立刻暴露一层“库表面与主程序表面不一致”的旧漂移：
  - `src/application/belief/mod.rs` 声明了 `logic_family`，但文件不存在
  - `application/orchestration` 的 re-export 与实际 helper 不一致
  - 某些 helper 在 `main.rs` 可用，但不适合作为 `lib.rs` 下新模块的稳定依赖
  - `pipeline_shared` / debug report / state type / planner enum 的签名与字段面彼此不完全对齐

结论：
- 不要因为 `main.rs` 能编过，就直接假定 `lib.rs` surface 足够稳定，可承接新 `commands` 模块。
- 在 ict-engine 里，`main.rs` 可能暂时自洽，但库模块图、re-export、缺失文件、类型字段面未必同步。

### 正确顺序
1. 先做“库表面一致性体检”，至少检查：
   - `src/lib.rs` 的 `pub mod` 是否都存在真实文件
   - `src/application/*/mod.rs` 的 `pub use` 是否与实现文件一致
   - 被新 command 模块依赖的 helper，是否真在库侧可见，而非只存在 `main.rs`
   - debug/report/state/planner 相关 type 字段面是否对齐
2. 若此步不绿，不要继续 command extraction。
3. 先修 repo consistency / drift：
   - 缺文件补齐或删声明
   - re-export 对齐
   - 旧签名/字段面统一
4. 待 `lib.rs` surface 自洽后，再把 command 从 `main.rs` 迁到 `src/commands/*`

### 实战判断信号
若你刚接入 `src/commands/*`，`cargo check` 立刻报出：
- module file not found
- unresolved import from `application::*`
- 新模块引用不到 `main.rs` 中 helper
- state/type 字段与 command helper 假设不符

这通常不是“新 command 写坏了”，而是：
- 仓内原本存在 main-only surface / lib-only drift / 半回退状态

### 推荐动作
- 立刻停抽离
- 撤掉 `lib.rs` 中新 `pub mod commands;`
- 先做一轮 drift reconciliation
- 只在 repo consistency 绿后，重新开始 main.rs command extraction

## BBN 相关经验
`policy_lineage_surface` 和 `shadow_policy_surface` 最稳的接线位置：
- analyze 输出 helper
- analyze live 输出 helper
不要先在不拥有 canonical belief packet 的路径强接。

若路径拿不到：
- `canonical_belief_report`
- `PreBayesPolicyRecord history`

则先别接，先补 helper/adapter。

## 新增经验：execution-first surface 应先做 domain/application 模块，再做 report/reflection 薄接线
当 `ict-engine` 要把 execution 从概念升格为 first-class surface（如 `ExecutionArtifact`、`execution_edge_share`、`execution_readiness`）时，最稳路径不是先在 `main.rs` 拼字段，而是：

1. 先建模块：
- `src/domain/execution/mod.rs`
- `src/domain/execution/types.rs`
- `src/domain/execution/score.rs`
- `src/application/execution/mod.rs`
- `src/application/execution/artifact.rs`

2. domain 层只放稳定对象与纯函数：
- `ExecutionFeatures`
- `ExecutionArtifact`
- `execution_edge_split(...)`
- `execution_readiness(...)`

3. application 层提供唯一 builder：
- `build_execution_artifact(...)`
- 让 `main.rs` 只传现成 signal/probability/filter/frame 值，不在 `main.rs` 内计算太多 execution 逻辑

4. report surface 先加 `Option<ExecutionArtifact>`，不要一次改所有输出 schema
- 例如 `AnalyzeSupporting.execution_artifact: Option<ExecutionArtifact>`
- 这样旧调用点只需补一个最小初始化，serde 面也更安全

5. reflection surface 先加 summary 字段，而不是先持久化全套 ledger
- `execution_edge_share`
- `prediction_edge_share`
- `execution_readiness`
- `execution_summary`
- `prediction_summary`

6. research reflection adapter 可先用已有 report 字段生成 execution artifact 的近似版
- 先让 execution/prediction split 出现在 `ReflectionBundle`
- 再下一轮补 artifact ledger / workflow snapshot 持久化

7. `main.rs` 接线时，把 execution artifact 建在 provenance 已可用、decision/filter/frame 特征都已就位的位置
- 本仓已验证更稳锚点：`analyze_provenance` 之后，`AnalyzeSupporting` 组装之前
- 不要在变量名尚未稳定的更早区域强接，否则容易误用不存在的局部名（如误把 `decision` 写成 `decision_snapshot`）

8. Rust 模块命名注意：
- 若使用 `src/domain/execution/mod.rs`，不要再同时创建 `src/domain/execution.rs`
- 否则会触发 module 双路径冲突

9. 这类 surface 首轮验收以最小闭环为准：
```bash
cargo fmt --all
cargo check
cargo test application::reflection -- --nocapture
```
- 不要首轮就追求 ledger 持久化、workflow-status、CLI 全面改写

结论：
- execution-first 改造应遵循“domain pure object -> application builder -> report optional field -> reflection summary -> persistence later”顺序
- 这样既符合用户“不要塞进 main.rs、保持模块化”的要求，也最不容易把 monolithic `main.rs` 再次拖回失控状态

### 新增经验：execution-first workflow 接线要先抽 application helper，再只让 analyze phase 吃真值，其余 phase 先保持 defaults
当 execution surface 已进入：
- `ExecutionArtifact`
- `AnalyzeSupporting.execution_artifact`
- `AnalyzeRunRecord.execution_*`
- `WorkflowPhaseSnapshot.execution_*`

下一步最容易犯的错，是直接在 `main.rs` 的所有 `workflow_phase_snapshot_from_*` 中手填 execution 字段，结果把 train/research/backtest/update 一起拖进字段漂移和 compile storm。

本仓已验证更稳顺序：
1. 先新增：
   - `src/application/execution/workflow.rs`
2. 先收 3 个最小 helper：
   - `apply_execution_fields_to_workflow_phase(...)`
   - `apply_analyze_run_execution_fields(...)`
   - `execution_phase_summary_suffix(...)`
3. 先只让 `workflow_phase_snapshot_from_analyze_run(...)` 真吃 execution 字段
   - analyze run 已经拥有真实 `execution_edge_share` / `prediction_edge_share` / `execution_readiness` / `execution_gate_status`
   - 因此只在 analyze phase 注入真值最安全
4. train / research / backtest / update 先统一保留：
   - `execution_* = None`
   - 不要为了“所有 phase 都统一”而发明 fake score
5. 如果要给 workflow human summary 加 execution headline，优先：
   - 保留旧 `phase_summary`
   - 再 `format!("{}{}", old_summary, execution_phase_summary_suffix(&phase))`
   - 不要在多个 phase 里重复拼 execution 文案
6. 只在 analyze phase 验证通过后，再决定 research/backtest 是否需要 derived execution summary

高风险反模式：
- 对 `objective_market_credibility_shrink: None` 一类公共尾块做 `replace_all=true`
  - 本仓已验证这会同时误伤多个 `WorkflowPhaseSnapshot` 构造器甚至其他不相关 struct 尾块
- 在 `main.rs` 与 `src/analyze_report_shell.rs` 并存同名 `AnalyzeSupporting` 时，只改一边
  - 本仓已验证 bin 侧仍用 `main.rs` 本地 struct；若只改 lib 侧，会出现“字段明明已加但编译仍报 unknown field”
- 将 analyze phase 的 execution 字段误复制到 `TrainRunRecord` / `ResearchRunRecord` / `BacktestRunRecord`
  - 这些记录未必有 execution 字段，直接复制会报 `unknown field`

实战规则：
- workflow execution 接线先做 `analyze` 单相真值闭环
- 其余 phase 一律默认 None，直到存在可信 derived source
- 统一文案后缀必须收在 `application/execution/workflow.rs`，不要散在 `main.rs`
- 若 `cargo check` 报 execution 字段缺失，先确认当前被使用的是 `main.rs` 本地 struct 还是 lib surface，别只看一个文件

推荐验收：
```bash
cargo fmt --all
cargo check
cargo test application::execution -- --nocapture
cargo test application::reflection -- --nocapture
```

## 必做验证
每一刀后都跑：
```bash
cargo fmt --all
cargo check -q
cargo test -q
```

若失败：
- 立即局部回滚该文件
- 不要带着半迁移继续下一刀

### 新增经验：先修基线漂移，再接新 surface
若接线过程中 `cargo check` 报出的主错并非来自本次 surface 本身，而是既有 schema / 签名漂移，先修基线，再继续接线。

本仓已验证两类高频前置漂移：
1. `PreBayesEvidenceFilter` 字段漂移
   - 新逻辑引用了 `entry_logic_id` / `logic_family`
   - 但 `state/types.rs` 中 struct 未同步包含这两个字段
   - 症状会同时出现在：
     - `application/belief/logic_family.rs`
     - `bbn/adapters/legacy_pre_bayes.rs`
     - `bbn/engine/exact.rs`
     - `bbn/trading/update.rs`
     - `config.rs`
   - 最稳修法：先在 `PreBayesEvidenceFilter` 结构体中补回字段，并加 `#[serde(default)]`

2. orchestration helper 签名漂移
   - `build_staged_artifacts(...)` 新增参数后，`main.rs` 老调用点仍按旧签名传参
   - 本仓已验证最稳修法：
     - 在 `main.rs` 先补 import
       - `CatBoostCompatiblePolicyEngine`
     - 调用点先用 `CatBoostCompatiblePolicyEngine::placeholder()` 补足 `&dyn PolicyEngine`
     - 同时传入 `recommended_command`
   - 先用 placeholder 让 staged surface 复绿，再做真正 policy/ensemble 接线

结论：
- 对 `ict-engine`，新增 ensemble / policy / reflection surface 前，先查：
  - state struct 是否已含新字段
  - helper 签名是否已变
  - `main.rs` import 是否与当前模块导出一致
- 基线未绿时，不要继续叠加新的 JSON/output wiring

## 停止条件
若出现任一：
- 连续两次回滚
- 同一段输出块因相似文本多次误命中
- 需要改大 struct 才能继续接线

则停止接线，改为：
1. 新增唯一 helper
2. 或新增专用 adapter/surface
3. 或转 backlog 规划，不继续硬改

## 可复用原则
- 先 application surface，后 main 接线
- 先 helper，后 command 调 helper
- 外层组合 JSON 胜过改大 report struct
- 一次只改一处输出点
- 重复块绝不做宽匹配替换
- 回滚要快，不留半迁移状态
