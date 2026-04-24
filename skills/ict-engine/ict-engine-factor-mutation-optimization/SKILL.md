---
name: ict-engine-factor-mutation-optimization
description: Guide for optimizing factor mutation scoring in the ICT engine, including scoring architecture, bottlenecks, and known dead-ends.
tags: [ict-engine, factor-research, optimization, scoring]
---

# ICT Engine Factor Mutation Optimization

## When to use
- Tuning structure_ict or other factor parameters via `factor-research` mutations
- Investigating why mutation scores aren't improving
- Understanding the scoring pipeline for `--objective expansion_manipulation`

## Scoring Architecture (expansion_manipulation objective)

### Two-level scoring
1. **composite_score** (per-factor scorecard): Computed by objective-specific formula, NOT the generic ic/ir/return formula
2. **mechanical_mutation_score**: Combines composite_score with expansion metrics for mutation evaluation

### mechanical_mutation_score formula (ExpansionManipulation)
```
score = composite * 0.60
      + expansion_balanced_accuracy * 0.20
      + expansion_directional_accuracy * 0.10
      + expansion_selected_win_probability * 0.05
      + bridge_gap_score * 0.03
      + multi_timeframe_alignment * 0.04
      + multi_timeframe_entry_alignment * 0.03
      - divergence_count * 0.05
      + direction_bias_bonus (0.02 if not neutral)
```

### composite_score formula (expansion_manipulation objective)
```
objective_score = (ba*0.45 + da*0.20 + fit*0.15 + bridge_gap*0.10 + win_prob*0.10 + gate_adj)
                  * jump_weight * shrink_weight
```
- Defined at ~line 5476 in main.rs (scorecard.composite_score = objective_score)
- This OVERWRITES the generic ic/ir/return composite at line 5486

### Critical: shrink_weight bottleneck
- `objective_market_credibility_shrink()` in `src/application/belief/jump_model_sidecar.rs:419`
- For expansion_manipulation + futures_index: `raw_shrink = (1-credibility) * 1.28`
- `shrink_weight = (1.0 - raw_shrink).clamp(0.55, 1.0)`
- Floor is 0.55 — currently AT the floor for NQ
- Credibility needs >0.65 to escape the floor, >0.96 to avoid triggering shrink
- credibility = evidence_quality_score from pre_bayes_filter (data-driven, not param-tunable)

## Key Findings

### evaluate_expansion_preview must be true
- Without it, expansion_ba/da/wp/bridge_gap are ALL null in mutation evaluation
- This makes 35% of mechanical_mutation_score weight dead (scores as 0)
- Enabling it jumped score from 0.3678 → 0.6908 (+88%)

### Bug fix applied: expansion scoring params
- Line ~13555 in main.rs previously hardcoded `expansion_factor_scores_for_market(registry, candles, 20, 1.5)`
- Fixed to read actual mutation params from registry: `f.parameter("lookback", 20.0)` and `f.parameter("expansion_threshold", 1.5)`
- Without fix, expansion_ba/da always favored default params regardless of mutation

### Parameter tuning is exhausted for structure_ict
- Baseline defaults (lb=20, exp=1.5) are the global optimum under current objective
- 30+ parameter combinations tested across multiple phases, all scored lower
- expansion_ba/da/fit are near-saturated (>0.98)
- expansion_wp (~0.542) and bridge_gap (~0.029) have headroom but low weight (0.05, 0.03)

### Default parameters (structure_ict)
```
lookback: 20.0, expansion_threshold: 1.5, sweep_atr_multiplier: 0.45,
sweep_return_bars: 6.0, sweep_recency_bars: 4.0, sweep_weight: 0.18,
unconfirmed_sweep_weight: 0.04, opposing_sweep_penalty: 0.10,
post_sweep_displacement_weight: 0.12
```

## Remaining improvement paths (structural, not param sweeps)
1. Improve evidence_quality_score to escape shrink_weight=0.55 floor
2. Improve bridge_gap (pre_bayes_bridge_probability_gap)
3. Reduce factor uncertainty/conflicts to boost credibility

## New empirical findings from local/cluster sweeps

### Local search around run5 was misleading until runs were isolated
- Shared `state_dir` caused baseline drift / cumulative promotion contamination.
- Positive deltas in a batched sweep can be fake if earlier accepted runs updated baseline before later runs.
- Rule: for parameter-comparison studies, each candidate must use its own isolated `state_dir`.

### Best apparent local sweep region was still worse than baseline once isolated
- Isolated structure_ict grids showed defaults remain best under `expansion_manipulation`.
- Trend observed in isolated runs:
  - larger `lookback` and `expansion_threshold` improved relative ranking up to roughly `lookback=20`, `expansion_threshold=1.5`
  - but no isolated run beat the baseline composite.
- Conclusion: structure_ict parameter search is exhausted for this objective.

### Phase-1 script bug pattern: JSON extraction from logs
- If factor-research emits one top-level JSON object with nested objects, do NOT parse using `rfind('{')`.
- That only captures the last nested object (for example `next_mutation_spec_template`) and silently yields `score_delta=None` / `accepted=None` for all runs.
- Safe log parser pattern:
  - find the first `{`
  - bracket-match to the corresponding top-level closing `}`
  - parse that full slice.

### cross_market_smt route: only one path produced keep, but direct SMT focus was flat
- In autoresearch, `smt_cluster -> cross_market_smt` was the only cluster route that produced `keep` in resumed runs.
- But direct isolated `cross_market_smt` sweeps over `lookback` and paired-data mode (`none`, `es_15m`) were completely flat:
  - identical score (`0.1362`)
  - identical `gate_after=observe_only`
  - identical bridge gap (`~0.0072`)
  - zero accepted runs.
- Interpretation: direct cross_market_smt parameter sweeps are low-value without upstream fixes.

### cross_market_smt paired YM route exposed a real bug
- `paired=ym_15m` crashed with:
  - `index out of bounds: the len is 19 but the index is 19`
- Root cause was brittle series alignment / window assumptions in the cross-market factor path.
- Safe fix pattern that worked:
  1. align primary/pair close series to common min length
  2. early-return neutral/low-confidence signal when aligned length is too short
  3. align return arrays to common min length before Pearson correlation
  4. cap divergence lookback with `safe_lookback = min(lookback, len-1)` and skip divergence if `< 2`
- Add a regression test with unequal paired lengths and assert no panic.

### Policy tuning path tied; not the best next move
- Multiple pre-bayes policy configs produced the same best score.
- Treat this as evidence the path is not opening new signal separation, only shifting thresholds.
- Prefer evidence / bridge structural experiments over more policy sweeps.

## Recommended routing after these findings
1. Enable `evaluate_expansion_preview=true` for serious expansion_manipulation mutation studies.
2. Use isolated `state_dir` for any parameter comparison experiment.
3. Stop broad structure_ict lookback/expansion sweeps once defaults re-win under isolated runs.
4. Prioritize structural experiments on:
   - evidence_quality_score
   - pre_bayes gate uplift (`pass_neutralized -> pass_hard`)
   - bridge_gap expansion
5. Treat direct `cross_market_smt` sweeps as secondary until paired-series robustness and bridge behavior improve.

## Autoresearch infrastructure lessons

### factor-autoresearch is now the preferred experiment harness
Use `factor-autoresearch` / `factor-autoresearch-status` instead of ad hoc loops when comparing mutation paths.

What it now supports:
- session + attempt ledgers
- `--resume-latest`
- live snapshot file: `factor_autoresearch_live.json`
- final summary artifact: `factor_autoresearch_final.json`
- status fields:
  - `effective_status`
  - `interrupted`
  - `final_summary_exists`
  - `cluster_scoreboard`
  - `cluster_fail_streaks`
  - `best_attempt`

Important operational rule:
- a run should only be considered truly complete when final summary artifact exists and live snapshot/session state close consistently.
- do not trust chat/background wrapper completion alone.

### Input validation rules that should not be bypassed
`load_factor_mutation_spec(...)` now hard-rejects:
- `.csv`
- history-array JSON
- attempt/run artifact JSON containing keys like `evaluation`, `attempt_id`, or `session_id`
- specs missing `base_factor`

Use a single standalone spec JSON only.

### Cluster jump mapping now has real parameter surfaces
The forced jump path is no longer hint-only.
Current mapping:
- `displacement_fvg_cluster`
  - structure_ict
  - stronger `post_sweep_displacement_weight`, `sweep_weight`, lower `unconfirmed_sweep_weight`, tighter `expansion_threshold`
- `mss_bos_cluster`
  - structure_ict
  - `lookback=10`, `expansion_threshold=1.18`, `sweep_return_bars=5`, `opposing_sweep_penalty=1.25`
- `premium_discount_ote_cluster`
  - structure_ict
  - `lookback=14`, `expansion_threshold=0.92`, `sweep_recency_bars=8`, `sweep_return_bars=6`
- `smt_cluster`
  - switches `base_factor` to `cross_market_smt`
  - `lookback=24`, `sweep_atr_multiplier=0.60`, `sweep_weight=0.72`, `opposing_sweep_penalty=1.05`

Also note:
- `cluster_jump_cycle` is now persisted and incremented
- `max_cluster_fail_streak` advances cycle after repeated discards

### Structural scoring conclusion
After fixing expansion preview scoring to read mutation params instead of hardcoded `(20, 1.5)`, baseline defaults still remained the best under `expansion_manipulation`.
This means:
- broad structure_ict param sweeps are exhausted
- future gains likely require structural improvement in:
  - evidence_quality_score
  - pre_bayes gate uplift (`pass_neutralized -> pass_hard`)
  - bridge_gap
not more lookback/expansion brute force.

## Minimal physics-feature insertion point (cheap, reusable)
When trying to improve explanation quality or prepare new evidence features without destabilizing the pipeline, the lowest-risk insertion point in ict-engine is:
- `src/config.rs`
- `FrameFeatures`
- `build_frame_features(...)`
- `build_frame_features_for_market(...)`

A successful cheap feature bundle here was:
- `normalized_distance_to_range_mid_bps`
- `normalized_distance_to_projected_trend_bps`
- `ou_half_life_bars`
- `ou_reversion_speed_per_bar`
- `ou_pullback_expectation_zscore`

Implementation pattern that worked:
1. compute from candles only (no new dependency)
2. add to `FrameFeatures`
3. surface through raw frame traces first
4. wire into debug/report surfaces before touching scoring/gates
5. only after smoke visibility is confirmed should these features influence scoring

Important visibility lesson:
- adding fields to `FrameFeatures` is not enough
- `factor-pipeline-debug` only exposed them after an explicit `frame_physics_trace` field was added to pipeline report/debug structs and populated from raw traces
- if a smoke says the feature keys are `NOT_FOUND`, first inspect debug/report serialization, not the feature math

Trace-surface lesson:
- if `raw_market_regime_trace` / `raw_liquidity_context_trace` exist in more than one module layer, make sure you patch the actual one used by `pipeline_builder.rs`
- in this repo, the authoritative functions for factor-pipeline debug were in `src/application/belief/pipeline_shared.rs`, not only `src/config.rs`

Cross-market SMT bug fix worth keeping
- `cross_market_smt` paired-data path can panic on unequal aligned windows if close/return vectors are assumed equal length
- safe fix pattern:
  1. align close vectors to common min length
  2. if aligned length < 3, emit low-confidence neutral signal
  3. align return vectors again to common min length
  4. if return length < 2, emit low-confidence neutral signal
  5. use `safe_lookback = min(lookback, len-1)` and skip divergence if `< 2`
- add a regression test with unequal paired lengths and assert no panic

## Pitfalls
- Don't tune lookback/expansion_threshold expecting expansion_ba changes without the bug fix
- Don't run with evaluate_expansion_preview=false — wastes compute on dead metrics
- The generic ic/ir/return composite formula (types.rs:2572) is NOT used under expansion_manipulation objective
- Isolated state_dir per run is essential to avoid cross-contamination of learning_state
- Don't trust positive deltas from shared-state batch sweeps until re-verified in isolated state dirs
- Don't use `rfind('{')` log parsing on nested JSON output
- Don't assume paired cross-market series are aligned enough for rolling/divergence windows; guard lengths explicitly
- Don't trust `completed` unless `factor_autoresearch_final.json` exists; use `factor-autoresearch-status` to confirm `effective_status`
- Don't keep brute-forcing structure_ict params after isolated runs re-confirm baseline defaults are best
- Don't push new FrameFeatures directly into scoring/gates before proving they appear in `factor-pipeline-debug` / report surfaces
