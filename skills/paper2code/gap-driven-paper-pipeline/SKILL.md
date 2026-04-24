---
name: gap-driven-paper-pipeline
description: Read project docs, identify gaps, search papers, batch-convert to code, create unified bridge.py. Trigger when user says "补强"、"找论文补"、"gap analysis"、"batch paper2code" or asks to evaluate a project's documentation for missing components and find academic papers to fill gaps.
---

# gap-driven-paper-pipeline

Higher-level orchestration on top of `paper2code` skill. Produces a multi-paper codebase with unified bridge.

## Stage 1 — Gap Analysis

1. Read ALL docs in project's `docs/` directory
2. List each doc: filename, claimed coverage, missing coverage
3. Identify gaps: concepts referenced but not implemented, math/physics cited but not formalized, related domains not explored
4. Write `GAP_REPORT.md`:
   - Gap ID → description → candidate paper keywords
   - Priority (high/medium/low)
   - Domain tags (crypto, market microstructure, statistical physics, ML, etc.)

## Stage 2 — Multi-Platform Paper Search

Search in this order:
1. **arXiv API** — direct API call, never delegated search
   - Query format: `all:term1+AND+all:term2` (no parens, left-to-right OR/AND precedence)
   - If multi-term query unreliable: search by paper ID directly
   - Mixed OR/AND has left-to-right precedence — prefer explicit AND chains
2. **X/Twitter** — search for paper announcements, implementations, discussions
3. **LinkedIn** — search for practitioner write-ups, industry applications
4. **Web search** — look for full PDFs (not just abstracts) on:
   - Semantic Scholar, Papers With Code
   - Author personal pages / GitHub repos
   - Conference proceedings (NeurIPS, ICML, AAAI, ICAIF)
   - SSRN for finance papers

For each gap, find 1-3 candidate papers. Record: title, authors, ID, URL, abstract snippet.

## Stage 3 — Batch paper2code

For each selected paper, run paper2code skill (with ar5iv fallback if pip times out).

Output structure:
```
{project}_paper2code/
  paper1_module/
    __init__.py
    core.py
    tests/
    README.md
  paper2_module/
    ...
  bridge.py          ← unified import interface
  GAPS_FILLED.md     ← mapping: gap ID → paper → module
```

## Bridge Pattern (bridge.py)

Unified interface for importing all paper implementations:

```python
"""
bridge.py — Unified import for paper2code outputs.

Usage:
    from bridge import load_module
    mod = load_module("paper-slug")
    result = mod.compute(...)

Or direct imports work too:
    from paper1_module.core import SomeClass
"""

import importlib.util
import sys
from pathlib import Path

_BASE = Path(__file__).parent

# Auto-discover paper modules
_modules = {}
for d in _BASE.iterdir():
    if d.is_dir() and (d / "__init__.py").exists() and d.name != "__pycache__":
        _modules[d.name] = d

def load_module(name: str):
    """Load a paper module by directory name."""
    if name not in _modules:
        available = ", ".join(sorted(_modules))
        raise ImportError(f"Module '{name}' not found. Available: {available}")
    d = _modules[name]
    spec = importlib.util.spec_from_file_location(
        f"{name}.core", str(d / "core.py")
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"{name}.core"] = mod
    spec.loader.exec_module(mod)
    return mod

def list_modules():
    """List all available paper modules."""
    return sorted(_modules.keys())

def find_paper(gap_keyword: str):
    """Search README.md files for a keyword across all modules."""
    results = []
    for name, d in _modules.items():
        readme = d / "README.md"
        if readme.exists():
            text = readme.read_text(encoding="utf-8")
            if gap_keyword.lower() in text.lower():
                results.append(name)
    return results
```

Key design decisions:
- Use `importlib.util.spec_from_file_location` — avoids `__init__.py` side effects, works even if module names have hyphens
- Auto-discover: just drop a new paper2code output directory, bridge finds it
- Each module has its own README with paper citation, gap mapping, and usage examples

## Stage 4 — Verification

For each module:
1. `pytest` passes (at least smoke test)
2. README cites paper ID, section, equation numbers
3. GAPS_FILLED.md maps gap → paper → module → key equations

Cross-module verification:
- Test that bridge.py can load all modules
- Test that `list_modules()` returns expected set
- Spot-check one computation against paper's example if available

## Pitfalls

- **ar5iv formula distortion**: Math heavily broken in HTML fallback. Supplement from abstract intro + GitHub + standard references.
- **Module name conflicts**: Avoid names like `utils`, `core` at bridge level — use paper slugs.
- **Import order**: Some papers may share dependencies (numpy, torch). No special ordering needed if each module is self-contained.
- **Batch timeout**: Don't run all paper2code in one terminal call. Do one at a time, verify output before proceeding.
