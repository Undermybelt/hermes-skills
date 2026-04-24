---
name: gap-driven-repo-implementation
description: Identify project gaps, search GitHub for reference implementations, translate/adapt to target language, integrate with tests
---

# Gap-Driven Repo Implementation

Use when: project has conceptual gaps, need to find and adapt existing implementations rather than write from scratch.

## Workflow

1. **Gap Analysis**
   - Review available project docs
   - Map existing capabilities vs. stated goals
   - List missing modules with one-line descriptions

2. **GitHub Search** (parallel queries)
   - Use curl to GitHub API: `https://api.github.com/search/repositories?q=...&sort=stars&order=desc&per_page=5`
   - Save JSON to temp files, parse with Python
   - Search strategies:
     - Exact concept terms: `"hidden semi markov regime python"`
     - Broader combo: `"hmm regime detection python finance"`
     - Related methods: `"wasserstein clustering python"`, `"particle filter regime"`
   - Check repo structure via API
   - Download key files via raw.githubusercontent.com

3. **Repo Evaluation Criteria**
   - Stars (4+ for academic, 10+ for production)
   - Has README + working code + ideally paper/PDF
   - Code quality: type hints, docstrings, tests
   - License compatibility (Apache 2.0 / MIT preferred)
   - Can core logic be isolated from framework deps?

4. **Translation to Target Language**
   - Extract pure algorithmic core
   - Strip framework deps, reimplement minimal equivalents
   - Map source language patterns to target idioms
   - For Rust: use enums/structs properly, avoid dynamic typing

5. **Integration**
   - Create module directory with types.rs, engine.rs, mod.rs
   - Write tests for each public function
   - Register in lib.rs
   - Document formulas in module docstrings

6. **Test-Driven Fixes**
   - Run tests after each module
   - Fix compilation errors before moving on
   - If assertion too strict, relax to essential properties

## Pitfalls

- Don't clone large repos — use raw.githubusercontent.com for individual files
- GitHub API may return 0 results with overly specific queries — try broader terms
- Python code often has implicit deps — identify and reimplement from scratch
- Strict mathematical properties may not hold in approximations

## Example

ict-engine: Found gaps in regime duration, multi-scale resonance, liquidity.
Searched GitHub, found wess_hmm (Wasserstein+HMM) and MSM_python.
Ported to Rust: 12 files, 285 tests passing, 3 new modules.
Output: GAP_REMEDIATION_PLAN.md with formulas and integration plan.
