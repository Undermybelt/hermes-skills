---
name: ict-engine-factor-research-scripting
description: "Patterns and pitfalls for scripting ict-engine factor-research batch runs — state isolation, scoring function anatomy, dead-weight detection, gradient search, and result aggregation."
tags: [ict-engine, factor-research, autoresearch, scripting, python, optimization]
triggers:
  - factor-research batch/grid/sweep scripts
  - factor-autoresearch parallel cluster runs
  - parsing ict-engine JSON output in Python
  - Latin Hypercube or grid search over factor params
  - baseline contamination or suspicious repeated deltas
  - scoring function analysis or dead metric detection
  - parameter search plateau — what to try next
---

# ict-engine Factor Research Scripting

## Critical Pitfall: JSON Output Parsing

ict-engine `factor-research` emits a **single top-level JSON object** to stdout. The `factor_mutation_evaluation` field is nested inside this root object.

**WRONG** — `rfind('{')` grabs a nested sub-object (e.g. `parameter_overrides`), missing `score_delta`:
```python
# BUG: finds last '{', gets inner object
last_brace = text.rfind('{')
```

**CORRECT** — `find('{')` gets the outermost/root JSON:
```python
def extract_json(text):
    first_brace = text.find('{')
    if first_brace == -1:
        return None
    depth = 0
    for ci, ch in enumerate(text[first_brace:]):
        if ch == '{': depth += 1
        elif ch == '}': depth -= 1
        if depth == 0:
            try:
                return json.loads(text[first_brace:first_brace + ci + 1])
            except Exception:
                return None
    return None
```

Then access evaluation:
```python
payload = extract_json(proc.stdout)
if payload and payload.get('factor_mutation_evaluation'):
    ev = payload['factor_mutation_evaluation']
    score_delta = ev.get('score_delta')
    accepted = ev.get('accepted')
```

## Execution Patterns

### Phase 1+2 Parallel
- Phase 1 (local search) and Phase 2 (cluster jump) are independent — run simultaneously.
- Phase 1: `ProcessPoolExecutor(max_workers=4)` for ~20 Latin Hypercube samples.
- Phase 2: `ProcessPoolExecutor(max_workers=4)` for 4 cluster autoresearch sessions.
- Each cluster needs its own `--state-dir` to prevent cross-contamination.

### Key CLI flags
- `evaluate_expansion_preview: false` in mutation spec — disables extra bridge/pre_bayes gate, isolates pure parameter sensitivity.
- `--ensemble` — enables ensemble scoring.
- `--emit-mutation-evaluation` — ensures JSON output includes `factor_mutation_evaluation`.
- `factor-autoresearch`: `--iterations 3 --max-cluster-fail-streak 2` per cluster.

### Result Recovery
If JSON parsing was broken but runs completed, logs are saved in `state_*/runs/run_NNN.log`. Re-parse from logs without re-running the engine:
```python
for r in results:
    log = (OUTDIR / f'run_{r["i"]:03d}.log').read_text()
    payload = extract_json(log)
    # re-extract score_delta, accepted, reason from payload
```

### Data paths (NQ)
```
DATA_BASE = '~/Downloads/Tomac/ict-cleaned-mtf'
# --data (default 15m), --data-1m, --data-5m, --data-15m, --data-1h, --data-4h, --data-1d
```

## Critical Pitfall: Shared state_dir Baseline Contamination

When multiple runs share the same `--state-dir`, each accepted run updates the baseline. Subsequent runs compare against the shifted baseline, producing **fake positive deltas** that look like improvements but are artifacts of cumulative drift.

**Symptom**: A run hits a positive delta, then ALL subsequent runs lock to the same delta value (e.g. +0.0130 repeated 10 times).

**Root cause**: Accepted mutations get promoted into the learning state. The next run's "before" score is the post-promotion baseline, not the original.

**Fix**: Give each run its own isolated state_dir:
```python
def run_one(args):
    i, overrides, desc = args
    run_state = PHASE_DIR / f'state_run_{i:03d}'  # ISOLATED per run
    run_state.mkdir(parents=True, exist_ok=True)
    # ...
    cmd = [..., '--state-dir', str(run_state), ...]
```

**When shared state_dir is OK**: Only for sequential hill-climbing where you WANT cumulative promotion (e.g. autoresearch iterations within a single cluster). Never for grid/sweep comparisons.

## Critical Pitfall: Dead Scoring Weight from Null Expansion Metrics

The `mechanical_mutation_score` for `ExpansionManipulation` objective allocates 35% of weight to metrics that are **null by default**:
- `expansion_balanced_accuracy` (0.20 weight) → null = 0
- `expansion_directional_accuracy` (0.10 weight) → null = 0
- `expansion_selected_win_probability` (0.05 weight) → null = 0
- `pre_bayes_bridge_probability_gap` (0.03 weight) → null = 0

These are only populated when `evaluate_expansion_preview: true` in the mutation spec. With `false`, the effective score is just `composite * 0.60 + mtf_alignment * 0.04 + mtf_entry * 0.03 + bias * 0.02`.

**Implication**: Before tuning parameters, first check if the scoring function has dead weight. Enabling expansion_preview unlocks 35% of the optimization surface — a bigger lever than any parameter change.

## Critical Pitfall: Hardcoded expansion preview scoring can fake a parameter optimum

A live repo finding from ict-engine:
- the mutation-evaluation expansion preview path initially called:
  - `expansion_factor_scores_for_market(registry, candles, 20, 1.5)`
- i.e. the preview score used hardcoded `lookback=20` and `atr_multiplier/threshold=1.5`
  regardless of mutation overrides.

Consequence:
- any parameter search over `lookback` / `expansion_threshold` was partially judged against a fixed `(20, 1.5)` scoring surface
- defaults naturally looked best
- gradient experiments could appear self-confirming even when the mutation parameters were not actually being scored fairly

Required fix pattern:
```rust
let expansion_lookback = registry
    .get(best_factor)
    .map(|f| f.parameter("lookback", 20.0) as usize)
    .unwrap_or(20);
let expansion_atr_mult = registry
    .get(best_factor)
    .map(|f| f.parameter("expansion_threshold", 1.5))
    .unwrap_or(1.5);
let score = expansion_factor_scores_for_market(
    registry,
    candles,
    expansion_lookback,
    expansion_atr_mult,
)?;
```

Lesson:
- when adding a preview/evaluation path, ensure the scorer uses the mutated parameters, not repo defaults.
- otherwise the search surface is biased toward defaults and parameter studies become misleading.

## Default Parameters (from source code)

The actual defaults in `factor_definition.rs` differ from values used in earlier search runs:
```
structure_ict defaults:
  lookback: 20.0
  expansion_threshold: 1.5
  sweep_atr_multiplier: 0.45
  sweep_return_bars: 6.0
  sweep_recency_bars: 4.0
  sweep_weight: 0.18
  unconfirmed_sweep_weight: 0.04
  opposing_sweep_penalty: 0.10
  post_sweep_displacement_weight: 0.12
```
Always verify defaults from source before designing search grids.

## Scoring Function Anatomy

```
ExpansionManipulation:
  composite * 0.60 + expansion_ba * 0.20 + expansion_da * 0.10
  + expansion_wp * 0.05 + bridge_gap_score * 0.03
  + mtf_alignment * 0.04 + mtf_entry * 0.03
  - divergence_count * 0.05 + direction_bias_bonus * 0.02

Generic:
  composite * 0.55 + aggregate_return * 0.20 + expansion_ba * 0.15
  + expansion_wp * 0.10 + mtf_alignment * 0.08 + mtf_entry * 0.04
  - divergence_count * 0.05 + direction_bias_bonus * 0.03
```

Generic adds `aggregate_return * 0.20` but it's deeply negative (~-0.40), so it hurts the score. Prefer ExpansionManipulation unless aggregate_return can be flipped positive.

## Iterative Search Strategy (Proven Pattern)

### Phase 1: Gradient Discovery with Isolated Runs
1. **Broad grid** (~9-16 runs): Cover the space with isolated state_dirs. Use `composite_after` (not `score_delta`) for ranking since all runs share the same clean baseline.
2. **Gradient analysis**: Check if the best values are at grid boundaries. If both axes are monotonically improving at the edge, the peak is outside the grid — extend it.
3. **Turning point detection**: Look for where the gradient reverses. Example: expansion 1.40→1.45→1.50 improves but 1.50→1.60 drops → peak near 1.50.

### Phase 2: Refinement Around Peak
1. **Fine grid** around the turning point with 0.5× step sizes.
2. **Secondary param perturbation**: At the best center, perturb one param at a time.

### Phase 3: Unlock Dead Scoring Weight
Before concluding parameter search is exhausted, check if the scoring function has null/dead metrics. Enabling `evaluate_expansion_preview: true` can unlock more optimization surface than any parameter change.

### Phase 4: Stop when the true bottleneck is structural, not parametric
A key experiential finding from ict-engine:
- after enabling expansion preview and fixing the hardcoded scorer, the default `structure_ict` baseline still remained best
- isolated sweeps showed no mutation beating baseline even when expansion metrics were active
- cluster-jump experiments (`displacement_fvg`, `mss_bos`, `premium_discount_ote`, `smt`) also failed to beat the baseline defaults

Interpretation:
- the parameter surface was exhausted
- further gains were blocked by `evidence_quality_score`, `pre_bayes_gate_status`, `objective_market_credibility_shrink`, and `bridge_gap`, not by `lookback/threshold` knobs.

At this point, stop more parameter sweeps and switch to:
1. evidence/gate/bridge experiments
2. policy tuning for pre-bayes thresholds/penalties
3. structural changes to the factor or evidence path

## Additional Pitfall: cross_market_smt paired-data bugs can masquerade as factor weakness

In `cross_market_smt` experiments, paired YM data triggered an index-out-of-bounds panic. Root cause was not `smt/correlation.rs` itself but unsafe assumptions in `evaluate_cross_market_smt(...)` about aligned series lengths.

Safe repair pattern:
- after slicing paired windows, re-align `primary_closes` / `pair_closes` with `min_len`
- require `aligned_len >= 3` before returns/correlation
- re-align returns too
- use `safe_lookback = lookback.min(aligned_len.saturating_sub(1))`
- if `safe_lookback < 2`, skip divergence and emit a low-confidence neutral signal

This kind of bug should be fixed before drawing conclusions about the factor family.

## Additional Pitfall: window-level pair-quality diagnostics must not accidentally reapply full-history gating

A later live `ict-engine` finding in the same `cross_market_smt` path:
- reviewer correctly flagged that `valid_but_flat` window diagnostics were still reporting full-series lengths
- naive fix was to pass the current window lengths into `paired_market_quality_report(...)`
- that immediately broke behavior: every lookback window of length ~21 became `invalid_due_to_pair_quality` because the helper's minimum-history gate (`aligned_length < 32`) fired on the window itself
- result: the flat-window regression test still failed, but now for a different reason than before

Root cause:
- one helper was serving two distinct semantics:
  1. global/history-level admissibility gate (`is there enough aligned history overall?`)
  2. window-level diagnostic rendering (`for this lookback slice, what lengths/flatness should we report?`)
- feeding window lengths into the global gate conflates those layers

Safe repair pattern:
1. keep the top-level/full-history `pair_quality` gate based on the aligned history series
2. if you introduce a separate window helper for explanation/flatness (for example `paired_market_window_quality_report(...)`), inspect its actual contract before changing tests:
   - does it take full-history lengths plus window closes?
   - or does it derive all lengths purely from the current window slice?
3. do not assume a ~21-bar window should become `valid_but_flat`.
   - if the helper still enforces `aligned_length < 32` on the values it computes, then a 21-bar sample is supposed to stay `invalid_due_to_pair_quality`
   - in that case, the correct repair may be to fix the test expectation, not to keep forcing the sample toward `valid_but_flat`
4. only expect `valid_but_flat` when the helper contract and thresholds actually permit a valid window before flatness is applied
5. regression-test both layers:
   - global low-overlap / low-history still yields `invalid_due_to_pair_quality`
   - flatness only upgrades `valid -> valid_but_flat`, never `invalid -> valid_but_flat`
   - tests assert the real helper semantics rather than an imagined status transition

Heuristic:
- if a fix meant to improve diagnostic semantics suddenly changes the trading/action outcome or gate status, you probably mixed up a display-layer summary with an eligibility-layer gate.
- for ICT-engine factor paths, separate `can this factor run?` from `how should this specific window be described?`.
- when a failing regression keeps resisting index/sample tweaking, inspect whether the expected state is actually reachable under the current helper thresholds before changing more code.

## Direction Evaluation Framework

When parameter search plateaus, score alternative directions before proceeding:
1. **Dead scoring weight** (unlock null metrics) — highest ROI, lowest effort
2. **Objective function switch** (Generic vs ExpansionManipulation) — check if alternative weights help
3. **Other factor tuning** (trend_momentum, volatility_mean_reversion) — only if they can overtake the top factor
4. **Ensemble/structural changes** — indirect effect on scoring, high effort
5. **Evidence / gate / bridge tuning** — use when the scorer is active but defaults remain best

## Public wrapper UX for archived experiment scripts

A release-facing lesson from `ict-engine`:
- public wrapper scripts may look like normal CLI entrypoints while the archived backends have **no stable argparse/help surface**
- blindly forwarding `--run -- --help` to such a backend can accidentally launch a long experiment instead of showing help
- this was observed live with cluster-search: the advertised help path started parallel autoresearch work and ran for minutes

Safe wrapper pattern:
1. default invocation prints wrapper help only
2. `--run` is the only path that executes the backend
3. `--target` prints a relative backend path, not a noisy absolute host path
4. add a non-executing `--backend-help` mode that prints:
   - backend file name
   - what it is for
   - that it may read/write state and may take minutes
   - that the backend does not expose a stable public argparse surface
5. if user passes `--run -- --help`, intercept it in the wrapper and print backend summary instead of forwarding into execution

Recommended wrapper wording:
- do **not** promise "backend help" unless the backend truly implements it
- say forwarded args "may be ignored" when the archived script does not parse argv
- explicitly warn that `--run` can trigger long-running jobs and state writes

Release-doc implication:
- in README / first-run docs, separate:
  - public safe wrappers (`search_local.py`, `search_cluster.py`, `evaluate_bottleneck.py`)
  - standalone utilities (`research_verdict.py`, `evidence_quality_breakdown.py`)
- verify every documented example against the live CLI surface before release
- especially re-check examples for flags like `--state-dir` on commands that may not actually support them

## Repo Location
`~/projects-ict-engine/ict-engine/`
Scripts: `scripts/factor_*.py`
Prompts: `prompts/factor_*.md`
Factor definitions: `src/factor_lab/factor_definition.rs`
Scoring function: `src/main.rs` line ~13760 (`mechanical_mutation_score`)
Objective parsing: `src/application/decision_utils.rs`
