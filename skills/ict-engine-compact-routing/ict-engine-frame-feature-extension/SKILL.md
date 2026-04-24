---
name: ict-engine-frame-feature-extension
description: Add new physics features to ICT engine's FrameFeatures pipeline
triggers:
  - new FrameFeatures fields
  - add frame physics feature
  - extend frame feature pipeline
---

# ICT Engine Frame Feature Extension

Minimal integration points for adding new physics features to the ICT engine pipeline.

## Integration Points (in order)

1. **`FrameFeatures` struct** — `src/config.rs:23`
   - Add new pub fields with doc comments

2. **`build_frame_features`** — `src/config.rs:49`
   - Compute features after OU block, before `build_observations`
   - Return in `Ok(FrameFeatures { ... })` at end

3. **Trace functions** — `src/config.rs`
   - `raw_market_regime_trace` (~line 349)
   - `raw_liquidity_context_trace` (~line 382)
   - Add `format!("key={:.4}", frame.field)` to evidence vec

4. **Interpretation** — `src/application/belief/pipeline_shared.rs`
   - `summarize_frame_physics_trace` (~line 254)
   - Extract from `frame_physics_trace.get("key").copied()`
   - Add human-readable notes

5. **Tests** — `src/config.rs` (test module at bottom)
   - Extend `test_build_frame_features_emits_finite_physics_features`
   - Add dedicated test for new feature behavior

## Common Field Name Pitfalls

```rust
// LiquiditySweep — NOT sweep_price
last_sweep.pool_price
last_sweep.sweep_bar
last_sweep.return_bar
last_sweep.sweep_direction

// FairValueGap — NOT end_bar, high, low
last_fvg.start_bar  // NOT end_bar
last_fvg.top        // NOT high
last_fvg.bottom     // NOT low
last_fvg.direction
last_fvg.filled
```

## Pythagorean Distance Pattern

Combine price displacement (dx in bps) and time displacement (dy in bars):
```rust
let price_delta_bps = ((latest_close - ref_price) / latest_close * 10_000.0).abs();
let bars_since = candles.len().saturating_sub(event_bar_idx) as f64;
let pythagorean_dist = (price_delta_bps.powi(2) + bars_since.powi(2)).sqrt();
```

## Verification

```bash
cargo fmt --all
cargo check
cargo test --lib config::  # frame feature tests
cargo test --lib pipeline_shared
```
