---
name: ict-engine-workflow-handoff-and-blocking-truth
description: "For ict-engine handoff/productization work: ingest agent handoff doc, align priorities to factor-pipeline-debug and expansion_manipulation, add a single blocking-truth summary to workflow outputs, then verify with fmt/check/test and graph rebuild."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ict-engine, handoff, workflow-status, productization, rust, graphify]
    related_skills: [writing-plans, systematic-debugging, graphify-workflow]
---

# ict-engine workflow handoff and blocking truth

## Use when

Use in `~/projects-ict-engine/ict-engine` when the user provides or references a handoff prompt/doc and wants the next agent experience tightened without drifting into blind factor tuning.

Best fit when goals sound like:
- formalize `factor-pipeline-debug`
- elevate `expansion_manipulation` from research concern to SOP-tier objective
- stop blind `structure_ict` tuning until evidence says where it is blocked
- produce an agent-facing or CLI-facing "single blocking truth" instead of scattered workflow phase clues

## Core rules

1. Read the handoff doc first, usually `docs/agent_handoff_prompt.md`.
2. Do not treat prior green tests as sufficient if you changed code; rerun `cargo fmt && cargo check && cargo test`.
3. Prefer productizing evidence surfaces over tuning parameters.
4. If adding workflow summary logic, derive it from existing persisted workflow/analyze/artifact state rather than inventing new tuning knobs.
5. Do not depend on graphify in this repo. The user considers graphify redundant with Hermes/LLM-wiki capability and may want all graphify artifacts deleted.

## Practical pattern

### Additional reusable lesson: large Rust monolith migration by parallel surface

When extracting new canonical surfaces from `main.rs` in ict-engine, do not hard-switch directly from old local structs/functions to new module-owned ones.

Safer order that worked here:
1. create new `application/*` or `domain/*` module with the target builder/types
2. make the new module compile independently first
3. switch one callsite to the new module with explicit field mapping
4. rerun `cargo fmt && cargo check && cargo test`
5. only after the new callsite is green, delete the old duplicated builder/type block from `main.rs`
6. if compile breaks after partial deletion, restore required imports or finish deleting the full old block in one pass

Reason:
- partial deletion in a large Rust monolith easily leaves stale references to now-missing local structs
- duplicated names across `main.rs` and extracted modules create type-mismatch errors that look larger than they are
- explicit field-by-field mapping is safer than trying to alias structurally similar types

Migration heuristic:
- first extract canonical belief/report builders into `application/*`
- then make `main.rs` call the new builder
- then prune dead local helpers/types
- keep each cut small enough that `cargo check` pinpoints only one boundary break at a time

### 1. Ingest constraints

Read:
- `docs/agent_handoff_prompt.md`
- relevant `src/main.rs` workflow-status / agent-context code

Extract the non-negotiables:
- factor-pipeline-debug first
- `expansion_manipulation` promoted to first-class objective
- no blind `structure_ict` tuning
- final outcome must distinguish: better mutation found vs current default near local optimum

### 2. Confirm blocker from live CLI before editing

Run the real command first, not just by code inspection:

```bash
cargo run -- factor-pipeline-debug --symbol NQ --data ~/Downloads/Tomac/ict-cleaned-mtf/cleaned-15m/nq.continuous-15m.json --factor structure_ict --objective expansion_manipulation
cargo run -- workflow-status --symbol NQ --state-dir state
```

Interpretation pattern that proved useful:
- if `workflow-status` is empty/`insufficient_state`, do not invent phase conclusions from stale assumptions
- trust `factor-pipeline-debug` as the source of blocking truth when workflow state is unpopulated
- compare raw vs filtered pre-bayes labels before blaming later pipeline stages

In the observed NQ case, the blocker was not resonance or raw labels; it was bridge quality staying neutralized after `factor_alignment=mixed`.

### 3. Find the workflow aggregation seam

Search `src/main.rs` for:
- `workflow_top_actions`
- `recommended_next_command`
- `concretize_action_plan_commands`
- workflow snapshot/build functions
- pre-bayes / artifact decision summary builders

Goal: find where the repo already merges analyze/research/backtest/update state into one status object.

### 4. Add single blocking truth at the aggregation layer

Preferred design:
- create a small helper like `workflow_blocking_truth(...)`
- inputs should be existing aggregated state such as current phase snapshot, latest analyze/pre-bayes record, and artifact decision summary
- output should say:
  - blocking stage
  - blocking status
  - short reason
  - compact evidence list
  - next command

Heuristic order that worked well:
1. if pre-bayes is not hard-pass, surface analyze-stage gate as blocker
2. if pre-bayes passed but bridge evidence gap is still weak, surface bridge confirmation blocker
3. if artifact consumed trend says `validated_regressing`, surface artifact-consumption blocker
4. else fall back to current workflow phase focus
5. else emit `insufficient_state`

This keeps the CLI honest: not just “what phase exists”, but “what fact currently blocks promotion”.

### 5. Productize factor-pipeline-debug evidence, not just status text

When the blocker lives inside factor diagnostics, expose the exact boundary math in `factor-pipeline-debug` output instead of adding more prose.

A reusable upgrade that worked:
- extend the serialized diagnostics block with:
  - `support_gap`
  - `alignment_threshold`
  - `bullish_factors`
  - `bearish_factors`
  - `uncertainty_factors`
- source them directly from `FactorDiagnostics`
- then rerun the live CLI command to confirm the root cause is visible in output

This made the real issue obvious: `long_support=0.1`, `short_support=0.0`, `support_gap=0.1`, threshold `0.10`, and alignment stayed `mixed` because engine logic used strict `>` rather than `>=`.

### 6. Fix boundary cases in the engine with TDD, not by tuning factors

Once the debug surface shows a threshold-edge mismatch, stop touching `structure_ict` parameters.

Reusable pattern:
- locate the boundary logic in `src/factor_lab/engine.rs`
- extract the literal threshold into a constant such as `ALIGNMENT_SUPPORT_GAP_THRESHOLD`
- add a focused unit test in the engine module proving `support_gap == threshold` yields the intended label
- only then change the comparison from strict `>` to inclusive `>=`
- rerun the standalone `factor-pipeline-debug` command on real NQ data to verify the entire pipeline flips as expected

Observed effect in this repo after the fix:
- `alignment_label` changed from `mixed` to `bullish`
- raw/filtered pre-bayes `factor_alignment` changed to `bullish`
- `evidence_quality_score` rose from `0.6685` to `0.7685`
- `gating_status` changed from `pass_neutralized` to `pass_hard`
- `selected_entry_quality` changed from `medium` to `high`
- `uses_soft_evidence` changed from `true` to `false`

This is the key lesson: a blocked bridge may be a diagnostics threshold bug, not a weak factor or a market-label problem.

### 7. Keep legacy + canonical belief surfaces in parallel before cutover

Before replacing any existing output, add a parallel canonical belief packet path.

Reusable stable pattern proven here:
- add typed canonical packets under `src/domain/*` and `src/reporting/*`
- adapt legacy `PreBayesEvidenceFilter` / raw label traces into that packet
- create an inference registry with one primary engine and one or more shadow engines
- expose the new packet on debug/analyze JSON alongside the old fields (`shadow_belief_report`, `canonical_belief_report`)
- do not remove legacy fields yet
- compute a compact shadow summary containing:
  - top-state match rate
  - KL-like posterior gap
  - interval overlap
  - traffic-light status (`green/yellow/red`)
  - one summary line
- only consider cutover after the shadow path is repeatedly green

### 8. Use TDD on the debug surface itself

Before implementation, add or extend a focused unit test around the debug report payload. In this repo a good anchor was:
- `test_build_factor_pipeline_debug_report_contains_required_trace_fields`

Augment it to assert new serialized evidence fields exist and are populated. Then run the targeted test first, followed by `cargo check`.

### 8. Keep evidence compact and agent-usable

Good fields for evidence:
- `pre_bayes_gate_status=...`
- `bridge_probability_gap=...`
- `selected_entry_quality=...`
- first 1-3 rationale lines from the analyze record
- consumed target kinds for artifact regression blocks
- top actions from current phase when no hard blocker exists
- if debugging factor diagnostics: `support_gap`, threshold, and top contributing factors

Do not dump large blobs into the blocking summary.

### 8. Use formatter feedback as a real loop

When editing Rust with `patch`, Hermes lint feedback may show rustfmt diffs immediately. Treat that as a signal to patch line wrapping before running the full toolchain. Common fixes:
- split long `let` assignments over two lines
- wrap long `.unwrap_or_else(...)`
- reflow long `format!` argument chains


### 10. When analyze modularization is already partially done, freeze exports and productize usage first

If the repo already has stable canonical analyze subtrees such as:
- `src/analyze/human_output.rs`
- `src/analyze/series.rs`
- `src/analyze/multi_timeframe_parse.rs`
- possibly `src/analyze/multi_timeframe_section.rs`, `smt_correlation_section.rs`, `technical_price_section.rs`

then do **not** keep expanding `lib.rs` or broad crate export surfaces speculatively.

Observed safer pattern in this repo:
1. verify current safe state first with `cargo check`
2. inspect `src/lib.rs` and `src/analyze/mod.rs`
3. prefer wiring existing canonical modules into real call sites in `src/main.rs`
4. avoid adding new top-level re-exports unless truly required by multiple crates
5. only after the canonical subtree is actually used and stable should further modularization continue

Why:
- speculative export expansion caused crate-surface drift and forced rollback
- wiring stable modules into real product paths gave immediate value with lower risk
- the right next move after a safe rollback was usage integration, not more splitting

### 11. Productize analyze output explicitly with a mode flag

Once `human_output` is wired, do not leave it as an unconditional extra print. Turn it into a real product surface.

Reusable pattern that worked:
1. add a small CLI enum such as:
   - `AnalyzeOutputMode::Json`
   - `AnalyzeOutputMode::Human`
   - `AnalyzeOutputMode::Both`
2. expose `--output <json|human|both>` on both:
   - `analyze`
   - `analyze-live`
3. factor printing into one helper like `emit_analyze_report(report, output)`
4. keep default as `both` if you need to preserve machine + human visibility during transition
5. update direct unit-test calls to `analyze_command(...)` with an explicit mode, usually `AnalyzeOutputMode::Json`
6. verify CLI help text actually shows the new option and allowed values

This turns a refactor artifact into a user-facing feature and avoids more abstract module work with no product payoff.

### 13. Before editing `src/main.rs`, verify the real file surface from disk, not an assumed large-offset view

A live failure in this repo showed that a tool/read path can mislead you about `src/main.rs` size/surface if you trust a stale or synthetic large-offset read. The safe rule is:

1. confirm the real file shape first with a cheap ground-truth check
   - use `read_file("src/main.rs", offset=1, limit=...)` near the top
   - if needed, verify line count with a shell command like `wc -l src/main.rs`
2. if the observed line count and the offset you were about to read do not make sense together, stop and re-check before editing
3. do not use broad rewrite scripts against `main.rs` based on a suspicious large-offset snapshot
4. prefer small `patch` edits anchored on exact local context and run `cargo check` after each step
5. if a failed edit dirties `main.rs`/state files unexpectedly, restore the touched files immediately (for example with `git checkout -- <files>`) before resuming smaller patches

Why:
- in this repo, trusting the wrong view led to an attempted bulk rewrite against a non-matching `main.rs` surface
- quick rollback plus staged small patches was the correct recovery
- the repo stayed safe because the bad write was reverted before more edits compounded it

### 13. When extracting schema/state scaffolds from read_file output, never write line-number prefixes back into source files

A costly failure mode in this repo came from using `read_file()` output directly as rewrite input. Hermes `read_file` prefixes lines like `123|...`; if that text is written back into `.rs` files, Rust parse errors appear as:
- `expected item, found '1'`
- or large files become silently corrupted with embedded `NNN|` prefixes

Safe pattern:
1. Prefer `patch` for local edits instead of full-file rewrites when source came from `read_file`.
2. If you must rewrite from captured text, strip prefixes first with a regex like `^\s*\d+\|\s?`.
3. After any full-file rewrite of Rust sources, immediately run `cargo fmt && cargo check` before making more edits.
4. If parse errors point to column 1 and show a number before real Rust code, suspect prefixed line numbers first.

This happened while adding ICT PDA state-machine/schema files and was faster to recover by cleaning affected files, then resuming minimal patches.

### 14. For ICT concept productization, model Pine-derived PDAs as timed state machines, not static labels

### 15. For historical-data rerun UX, separate 3 concerns explicitly: recorded path, user approval, executable command

When tightening ict-engine workflow/recommendation surfaces around analyze -> research/backtest -> update, do not collapse these into one boolean.

Use three distinct layers:
1. recorded path memory
   - persist or carry forward the last known candidate dataset paths
   - expose them on recommendation/state surfaces as machine-readable fields (for example `recorded_data_paths`)
2. user-approval gate
   - if the user wants every historical rerun to be explicitly approved, represent that as a separate gate field (for example `user_data_selection_required`)
   - when this gate is active, keep the runnable command text present but mark the recommendation `ready = false`
   - add an explicit missing input token such as `user_selected_historical_data`
3. executable replay command
   - still generate the exact replay command with the recorded path so the next step is obvious once approval exists
   - render blocked recommendations in a human-readable way like:
     - `ask-user: ... | blocked until user_selected_historical_data | then <command>`

Why this matters:
- if you erase the command when approval is missing, agents lose the exact replay path
- if you keep `ready = true`, agents may rerun historical analysis without user approval
- if you store no recorded paths, users cannot make an informed choice

Implementation pattern that worked in ict-engine:
- extend `RecommendedCommand` with:
  - `user_data_selection_required: bool`
  - `user_data_selection_prompt: String`
  - `recorded_data_paths: Vec<String>`
- teach `command_recommendations()` to collect paths from:
  - analyze file inputs
  - analyze-live persisted paths
  - research/backtest paired-data paths
- when `user_data_selection_required` is active:
  - set research/backtest `ready = false` if they were otherwise runnable
  - append `user_selected_historical_data` to `missing_inputs`
  - preserve `command`
  - preserve `recorded_data_paths`
- verify at both levels:
  - targeted unit tests for recommendation rendering and readiness
  - smoke run showing `research.ready = false` / `backtest.ready = false` with the command text still present

Important testing lesson:
- do not retrofit unrelated tests to the new gate semantics
- any pre-existing test whose purpose is priority ordering or stage routing should keep its old assumptions unless that behavior truly changed
- in this repo, one regression came from changing a `recommended_next_command` priority test to use gated historical-data semantics; the correct fix was restoring the original test scenario and adding separate gate-specific assertions

Extra UX lesson from live use:
- when an agent hits missing historical data while trying to run factor research/backtest, do not stop with a chat-only "give me a path" message
- first inspect the repo workflow surfaces and expose the missing choice as a productized workflow field
- human/workflow status should include both:
  - `historical_data_candidates`: machine-readable candidate paths
  - `historical_data_request_template`: one direct prompt the agent can show the user
- candidate extraction must not rely only on `latest_update.multi_timeframe_summary`; add fallbacks from the actual gate source such as:
  - `blocking_truth.next_command` ask-user text / recorded_paths fragment
  - `recommended_commands.research.recorded_data_paths`
  - `recommended_commands.backtest.recorded_data_paths`
  - latest analyze/research/backtest multi-timeframe summaries where available
- regression test the real user failure mode: `workflow-status --phase human` must let a fresh agent know exactly which paths to offer and should render the next action as user-choice, not as an executable rerun
- if human/workflow output still says `Next step: ict-engine factor-research ...` after candidate extraction is fixed, do not keep polishing the view layer; inspect upstream `WorkflowSnapshot.blocking_truth`
- specific failure mode found live in this repo:
  - the human view correctly exposed `historical_data_candidates`, `historical_data_request_template`, `user_path_input_prompt`, and `agent_fill_path_instructions`
  - but `what_you_should_do_now` still surfaced the direct rerun command because the real snapshot had `blocking_truth.status = observe_only` and `blocking_truth.reason` lacked `user_selected_historical_data_missing`
  - therefore the remaining fix belongs in `workflow_blocking_truth(...)` / snapshot aggregation, not in `build_human_workflow_status_view(...)`
- repair rule:
  - when current or recommended command text contains the historical-data approval gate (`user_selected_historical_data`) or equivalent ask-user surface, escalate workflow-level blocking truth to a hard user-choice block
  - expected workflow-level shape:
    - `status = blocked`
    - `reason = user_selected_historical_data_missing`
    - `next_command = ask-user: ... | blocked until user_selected_historical_data | then <command>`
- if the real smoke still shows a direct `Next step: ict-engine factor-research ...` after the above fixes, inspect persisted run truth before adding more view code:
  - old `AnalyzeRunRecord` / `ResearchRunRecord` may have a bare `recommended_next_command`
  - older persisted `recommended_commands` may also lack `user_data_selection_required=true`, so a gate-aware phase snapshot migration has no signal to recover
  - in that case, choose explicitly between:
    1. state migration / JSON repair to backfill `recommended_commands.research/backtest.user_data_selection_required`, `missing_inputs`, prompt, and `recorded_data_paths`
    2. display-layer emergency fallback: if `historical_data_candidates` is non-empty and the visible next command is research/backtest, force `what_you_should_do_now` to ask for user path selection
  - prefer state migration when preserving source-of-truth semantics matters; prefer display fallback only as a UX stopgap
- concrete stopgap that worked live in this repo:
  - add `historical_data_gate_active = !historical_data_candidates.is_empty() && (top_level_command contains factor-research/factor-backtest || snapshot.recommended_next_command contains factor-research/factor-backtest)` inside `build_human_workflow_status_view(...)`
  - when active, override the human surface even if persisted `blocking_truth` is stale:
    - `current_status.blocking_status = blocked`
    - `current_status.blocking_reason = user_selected_historical_data_missing`
    - `current_status.top_level_command_source = historical_data_selection_gate`
    - `what_you_should_do_now = Ask the user to choose the historical dataset ...`
    - add `what_you_should_do_now_source = historical_data_selection_gate`
  - this is the right move when the user needs immediate correct guidance and old run JSON cannot be trusted yet
- adjacent repair that reduces future stale-state drift:
  - make `recommended_next_command(...)` gate-aware; if a stage command has `user_data_selection_required=true`, return `render_recommended_command(command)` instead of the bare executable command
  - when reconstructing `WorkflowPhaseSnapshot` from persisted runs, use a helper like `gate_aware_recommended_next_command(stored, &run.recommended_commands)` so older runs can recover ask-user surfaces when command metadata exists
- verify with targeted test plus `cargo check`, then smoke the real command:
  - `cargo test test_workflow_status_human_view_exposes_candidates -- --nocapture`
  - `cargo check`
  - `cargo run -- workflow-status --symbol NQ --state-dir state --phase human --refresh`

### 16. For factor mutation sweeps, graduate to `factor-autoresearch` when probes need keep/discard discipline

When `factor-research --emit-mutation-evaluation` is being used in repeated ICT/factor mutation probes, do not leave the process as a loose background sweep once evaluation records exist.

Reusable pattern now implemented in ict-engine:
1. use `factor-autoresearch` instead of ad-hoc Python loops when the goal is iterative mutation search
2. keep mutation attempts atomic: one candidate spec, one evaluation, one decision
3. persist session state under the target `--state-dir` as:
   - `factor_autoresearch_sessions.json`
   - `factor_autoresearch_attempts.json`
4. classify each attempt mechanically:
   - `accepted=true` -> `keep`, promote candidate as session baseline
   - otherwise -> `discard`, keep branch summary only
5. always emit compact branch summaries with:
   - `reason=...`
   - `failure_tags=a|b|c`
   - `next_focus=...`
6. inspect runs with `factor-autoresearch-status` instead of reading raw attempt JSON first
7. if resuming, prefer the latest kept baseline; if no kept attempt exists, resume from the latest attempted candidate rather than resetting to the initial spec
8. verify the command surface with:
   - `cargo test factor_autoresearch -- --nocapture`
   - `cargo fmt && cargo check`
   - one real-data smoke run on a small iteration count

External design lessons absorbed:
- from `pi-rollback`: failed branches should preserve concise lessons, not raw detour noise
- from Gemini/Codex-style rollback: session/context rollback and file/git rollback are separate concerns
- from SWE-agent/mini-SWE-agent: benchmark/evaluation loops need durable trajectories, not chat-only summaries
- from Aider: future hardening should add git/worktree checkpoints, but v0 can safely start with state-ledger checkpointing

Important caution:
- Do not call an arbitrary 100-spec sweep “autoresearch” unless it has baseline promotion, keep/discard, resumable ledgers, and failure summaries.
- If a long background process disappears, trust persisted `factor_autoresearch_*` state and status commands, not process IDs.

Additional live validation lesson from a real 5-cycle run:
- `factor-autoresearch --mutation-spec` currently expects one serialized `FactorMutationSpec` JSON object, not a `factor_mutation_runs.json` ledger array.
- If the seed comes from an earlier cycle ledger, extract the chosen run's `.mutation_spec` into a standalone temp file first (usually the last run when validating continuation behavior).
- For 4/5-cycle validation, use a fresh `--state-dir` such as `state_autoresearch_cycle_validation` so counts are attributable to the new run only.
- Verify success from persisted artifacts, not chat logs:
  - `factor_autoresearch_sessions.json` -> `attempts_total`, `kept_attempts`, `discarded_attempts`, `status`
  - `factor_autoresearch_attempts.json` -> exact candidate sequence and decisions
  - `factor_mutation_runs.json` -> emitted mutation ids / cluster rotation
- A persisted workflow snapshot may still say `user_selected_historical_data_missing`; if the command was run with an explicit `--data` path and artifacts are produced, treat that as workflow/handoff UX drift, not proof that the CLI execution was blocked.

Additional hang-diagnosis lesson from an 8-iteration A-v2 validation run:
- `factor-autoresearch` can appear alive for several minutes after compile/run startup while producing no stdout JSON, no session rows, no attempt rows, and no `--state-dir` subtree at all.
- In that failure shape, `factor-autoresearch-status --latest-only` returns empty (`attempts=[]`, `sessions=[]`, empty counts) even while the process is still running.
- If stderr shows only the compile banner plus the final `Running ... factor-autoresearch ...` line, do not assume iterations are merely slow; treat this as a likely pre-session hang before the first persistence boundary.
- Fast triage order that worked:
  1. confirm the seed spec exists and is a single JSON object
  2. poll the process briefly
  3. run `factor-autoresearch-status --latest-only`
  4. check whether the target `--state-dir` and `factor_autoresearch_attempts.json` were created at all
  5. if status is empty and no state files exist after a reasonable wait, kill the process and report exact stderr plus the likely hang location (`data load`, first evaluation, or an internal loop before session creation)
- Important reporting rule: if no session/attempt artifacts exist, report the run as failed/hung; do not summarize partial iteration counts from the requested run.

### 17. For script-family convergence, verify the public entrypoints after archiving legacy scripts

A release-closure failure found in ict-engine:
- `scripts/search_local.py`, `scripts/search_cluster.py`, and `scripts/evaluate_bottleneck.py` were declared as the new public surface
- legacy scripts were moved into `scripts/archive/` or removed
- but the public wrappers still delegated to the old filenames
- result: the repo looked converged on paper while the actual public entrypoints were broken at runtime

Rule:
- when converging script families, do not stop at renaming or archiving
- verify that every public wrapper/entrypoint points to a live target and actually starts

Safe verification order:
1. read each public entrypoint script directly
2. confirm the delegated target file exists
3. run a smoke command such as `python3 scripts/<entry>.py --help` or equivalent no-side-effect startup path
4. only then mark the script-family convergence task complete

Release-closure lesson:
- broken wrappers are product-surface regressions, not cleanup leftovers
- archive work must include entrypoint rewiring in the same task
- if a wrapper is meant to be the durable public surface, prefer either:
  - real implementation inside the public script, or
  - delegation to a stable non-archived helper/module with a verified path

### 18. For paired SMT admission gates, classify pair quality before scoring

A reusable pattern proven in ict-engine `cross_market_smt`:
- compute pair quality before correlation/divergence scoring
- return a structured report with:
  - `paired_market_quality`
  - `aligned_length`
  - `primary_length`
  - `paired_length`
  - `overlap_ratio`
  - `safe_lookback`
  - `status`
  - `reason`
- use 3 result classes:
  - `valid`
  - `invalid_due_to_pair_quality`
  - `valid_but_flat`

Implementation pattern that worked:
1. compute aligned history length from primary vs paired candles
2. compute overlap ratio against primary length
3. derive `safe_lookback = requested_lookback.min(aligned_length.saturating_sub(1))`
4. reject low-overlap / too-short pairs before correlation scoring
5. detect flat paired or primary returns and mark `valid_but_flat` instead of pretending the signal is informative
6. append the quality report to the factor explanation/debug surface so downstream tooling can inspect it mechanically
7. do not stop at embedding the quality string in factor explanations; thread paired input through the real CLI/report surface:
   - add `--paired-data` to `factor-pipeline-debug`
   - load paired candles in the command handler
   - pass `paired_candles` into the pipeline builder / `FactorContext`
   - expose `paired_market_quality_report` as structured JSON on `FactorPipelineDebugReport`
8. smoke the real command with an actual paired dataset and verify the JSON field is present, not only unit-test fixtures

Testing pattern that worked:
- add a low-overlap test expecting `status=invalid_due_to_pair_quality`
- add a flat-pair test expecting `status=valid_but_flat` only when the admission gate is already satisfied
- if a test window has `aligned_length < 32` or overlap below threshold, do not keep chasing indexes trying to force a flat verdict; the correct expectation is still `invalid_due_to_pair_quality`
- when debugging this edge, prefer asserting the helper-level `paired_market_window_quality_report(...)` semantics directly before assuming a full-series `cross_market_smt` sample should reach `valid_but_flat`
- add a focused bin-test proving the `factor-pipeline-debug` command surface accepts `--paired-data`
- add a focused report test proving `paired_market_quality_report` is serialized on the debug report
- run targeted lib/bin tests first, then `cargo check`

### 19. For cross-command comparability, fingerprint the dataset identity, not the command name

### 20. For release-hygiene CLI output, prefer ASCII section headers in terminal-facing human views

A live release-closure issue in ict-engine:
- `analyze --human` rendered section headers as mojibake in terminal output (`åºæ¬...`-style garbage)
- the payload content itself was fine; the problem was the fixed Chinese section titles in `src/application/reporting/human_report.rs`
- switching those stable headings to ASCII removed the terminal/display ambiguity immediately

Reusable rule:
- for terminal-facing public CLI views, prefer ASCII for fixed section headers unless the repo has explicitly standardized UTF-8 localized output end-to-end
- keep localized/user-specific prose optional, but make the durable headings transport-safe

Practical repair pattern that worked:
1. inspect the real human-output builder, not only the rendered CLI text
2. if mojibake appears only on section titles, patch the fixed titles first instead of rewriting the full report pipeline
3. update the corresponding human-report tests to assert the new ASCII headings
4. rerun focused tests plus one real CLI smoke command

Concrete ict-engine fix:
- `Basic price structure`
- `Technical price`
- `SMT correlation`
- `Regime + Bayesian view`
- `Trade plan`

Verification loop that worked:
- `cargo fmt -- src/application/reporting/human_report.rs && cargo test human_report -- --nocapture`
- `cargo run -- analyze --symbol DEMO --data-htf examples/demo/demo-15m.json --data-mtf examples/demo/demo-15m.json --data-ltf examples/demo/demo-15m.json --human`
- `cargo check`

### 21. For browser/CLI helper discovery in release surfaces, search PATH first and avoid user-home install conventions

A release-closure issue in ict-engine showed that helper discovery in `src/data/realtime/browser_bridge.rs` still depended on a user-home convention (`HOME/.npm-global/bin/...`).

Reusable rule:
- do not encode user-home package-manager install conventions into release CLI/runtime lookup logic
- first search the actual `PATH`
- only then use small system-prefix fallbacks if necessary
- keep the fallback list short and machine-generic (for example `/opt/homebrew/bin`, `/usr/local/bin`)

Practical repair pattern that worked:
1. replace home-directory candidate construction with `std::env::split_paths(PATH)` lookup
2. if PATH lookup succeeds, return immediately
3. otherwise try generic system prefixes only
4. rerun `cargo check`

Why this is better:
- respects user shell/tooling configuration
- avoids machine-specific assumptions
- removes release blockers caused by one developer's local npm layout

### 22. For release closure, verify path redaction with a real smoke run and ship a tiny demo dataset

A useful release-hygiene pattern proven in ict-engine:
- code inspection alone was not enough to close the local-path leak concern
- the repo already had redaction helpers, but the right verification was a real CLI smoke run with file paths
- adding a tiny synthetic demo dataset also closed the first-run usability gap at the same time

Reusable pattern:
1. confirm the output path goes through the actual redaction helpers (`print_redacted_json`, `redact_local_paths`, `redact_local_paths_in_value`)
2. run a real command that prints terminal-facing output, not just tests
3. verify the final rendered output contains no local absolute path leakage
4. add a tiny synthetic dataset under a stable public location like `examples/demo/`
5. document the smoke commands in `README.md`

Concrete ict-engine implementation that worked:
- added `examples/demo/demo-15m.json`
- added `examples/demo/README.md`
- added README smoke examples for:
  - `analyze --human`
  - `factor-pipeline-debug`
- used the demo smoke to verify only relative paths remained in output

Release-closure benefit:
- one tiny demo file can validate both first-run usability and path-redaction behavior without relying on private datasets

A real failure found in ict-engine:
- `analyze` and `factor-research` were run on the same underlying candles
- but `data_fingerprint()` included different source tags (`"analyze"` vs `"factor-research"`)
- result: false `different_data_fingerprint` drift, even though the dataset was the same

Rule:
- if comparability is meant to answer “is this the same dataset?”, do not let the command name poison the fingerprint
- fingerprint the dataset identity surface (bar count, first/last timestamp, first/last close, paired-series shape)
- if two commands should compare as the same underlying data, they must use the same fingerprint namespace

Practical fix pattern that worked:
1. inspect the actual stored `provenance.data_fingerprint` values in persisted run files
2. confirm mismatch is caused by source-tag divergence rather than candle-content divergence
3. align the source tag used by the compared commands
   - in this repo, `factor-research` had to use the same `"analyze"` tag as analyze for same-data comparison
4. rerun smoke and verify:
   - old wrong state: `different_data_fingerprint`
   - corrected state: usually `same_data_different_config` when data matches but config/hash differs
5. keep train/backtest logic separate unless they are intentionally part of the same dataset-comparison family

Important testing lesson:
- verify not only the codepath, but the persisted run artifact after the fix
- compare the exact `research_fingerprint` / `analyze_fingerprint` values and the resulting `comparison_class`

When importing ICT semantics from Pine scripts into ict-engine:
- treat Pine as concept-definition corpus, not live truth
- assume plotted PDAs/labels can be stale
- model most concepts as support/resistance variants with lifecycle transitions

Reusable lifecycle for PDA-like concepts:
- `Active`
- `Touched`
- `Mitigated`
- `Invalidated`
- `Inversed`
- `Expired`

Useful state metadata:
- `invalidation_rule`
- `inverse_mode`
- `validity_bars`
- `touch_count`
- `mitigation_progress`
- transition log with bar index + note

Practical rollout order that worked:
1. add generic timed-PDA types to `src/types.rs`
2. add reusable logic in `src/ict/pda_state.rs`
3. connect FVG first, then extend to liquidity pool / EQH-EQL / OTE / iFVG / BPR / ORG / NDOG / NWOG / SFP
4. expose compact schema files for factor and BBN routing before wiring every downstream consumer
5. verify with focused `cargo test pda_state -- --nocapture` before broader checks

Key lesson:
- solve timeliness first via lifecycle/state transitions
- only then map concepts into factor schema and BBN nodes
- avoid storing permanent PDA truths; store current state + last transition instead

When patching `src/main.rs` in ict-engine:
1. make the smallest import/signature/output patch possible
2. run `cargo fmt && cargo check` early
3. if a signature changes, immediately search and patch all unit-test callsites
4. use patch-lint errors as structural feedback — duplicated imports and missing struct bodies happened easily here
5. rerun full `cargo fmt && cargo check && cargo test`
6. if the user wants graphify removed, delete `graphify-out/` entirely and do not rebuild it

This repo’s `main.rs` is large enough that partial edits can easily leave mismatched signatures or malformed blocks unless you close the loop quickly.

```bash
cargo fmt && cargo check && cargo test
# Do not rebuild graphify in this repo unless the user explicitly restores that requirement.
```

Report exact pass counts from current run. If counts changed since prior user report, say so explicitly rather than repeating stale numbers.

## Output style for user

Keep it terse. Good pattern:
- acknowledge handoff received
- state the actual improvement made
- list verification commands/results
- restate the aligned priorities in compressed form
- offer the next concrete build step (usually formal CLI/snapshot factor-pipeline-debug)

## Pitfalls

- Do not say graphify is unavailable without checking; repo may now contain `graphify-out/` after rebuild.
- Do not stop at reading the handoff doc if the user is implicitly handing off execution context; tighten the product surface immediately if there is a clear seam.
- Do not blindly trust old test counts. Current run is source of truth.
- Do not turn the blocker summary into a second planning essay; it must stay short and operational.
