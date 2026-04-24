# arXiv Paper Extraction Fallbacks

## When pip install fails (sandbox/restricted env)

Skip pymupdf4llm/pdfplumber. Use:

1. `curl -sL "https://ar5iv.labs.arxiv.org/html/{ARXIV_ID}" -o /tmp/paper.html`
2. Parse with Python stdlib `html.parser` (no deps needed)

## Browser MathML OCR (equations)

When HTML parser mangles math notation, extract LaTeX via browser:

1. `browser_navigate` to `https://ar5iv.labs.arxiv.org/html/{id}`
2. List sections: `Array.from(document.querySelectorAll('h2, h3')).map(h => h.textContent.trim())`
3. Extract ALL equations: 
   ```js
   JSON.stringify(Array.from(document.querySelectorAll('annotation[encoding="application/x-tex"]')).map(m => m.textContent))
   ```
4. Extract equations from a specific section:
   ```js
   const h3s = Array.from(document.querySelectorAll('h3'));
   const target = h3s.find(h => h.textContent.includes('SECTION_NAME'));
   // Walk siblings: target.nextElementSibling, collect annotation elements
   ```
5. Extract algorithm pseudo-code:
   ```js
   const bodyText = document.body.innerText;
   bodyText.substring(bodyText.indexOf('Algorithm N'), bodyText.indexOf('Algorithm N') + 2000);
   ```

**Key CSS selector**: `annotation[encoding="application/x-tex"]` — LaTeX source in every MathML block on ar5iv.

## Python HTML text extraction (no deps)

```python
from html.parser import HTMLParser

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.skip = False
        self.skip_tags = {'script', 'style', 'nav', 'footer'}
    def handle_starttag(self, tag, attrs):
        if tag in self.skip_tags: self.skip = True
    def handle_endtag(self, tag):
        if tag in self.skip_tags: self.skip = False
    def handle_data(self, data):
        if not self.skip and data.strip():
            self.text.append(data.strip())

with open('/tmp/paper.html') as f:
    html = f.read()
p = TextExtractor()
p.feed(html)
text = '\n'.join(p.text)
```

## arXiv API search (avoiding physics pollution)

When searching for finance papers via arXiv API, **always** add category filters.
Without them, queries like "regime switching hidden markov" return astrophysics/physics papers.

```
# GOOD — finance-only
curl -s "https://export.arxiv.org/api/query?search_query=all:ising+AND+all:financial+AND+cat:q-fin.ST&start=0&max_results=5"

# BAD — returns physics/astronomy (arXiv treats unqualified terms broadly)
curl -s "https://export.arxiv.org/api/query?search_query=all:regime+switching+hidden+markov&start=0&max_results=5"
```

Finance categories:
- `q-fin.ST` — Statistical Finance (regime detection, time series)
- `q-fin.TR` — Trading and Market Microstructure (execution, costs)
- `q-fin.RM` — Risk Management (VaR, stress testing)
- `q-fin.PM` — Portfolio Management
- `q-fin.CP` — Computational Finance
- `q-fin.MF` — Mathematical Finance (stochastic processes, SDEs)
- `q-fin.GN` — General Finance

For known paper IDs, bypass search entirely:
```
curl -s "https://export.arxiv.org/api/query?search_query=id:2602.19419" | grep -E '<title>|<summary>'
```

## Multi-paper batch conversion

When converting multiple papers in one session for a single project:
1. Write `research-gaps-and-paper-synthesis.md` first (before any code)
2. Each paper gets its own `paper2code/{slug}/` directory
3. Run tests immediately after each module to catch unit errors early
4. Common pitfall: formula unit mismatches when porting between papers
   - Example: Kyle breakeven uses C_ratio = C_trans / Risk_pct (not C_trans / 100)
   - Always verify against paper's own numerical example before writing tests

## Loading multiple paper implementations without __init__.py conflicts

When a project imports modules from multiple paper2code subdirectories, `__init__.py`
side effects (especially torch imports) can block loading. Use `importlib.util` to
load individual modules directly:

```python
import importlib.util
from pathlib import Path

def _load_module(name: str, subdir: str, filename: str):
    """Load a module from paper2code subdir without __init__.py side effects."""
    mod_path = Path("paper2code") / subdir / "src" / filename
    spec = importlib.util.spec_from_file_location(name, mod_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

# Usage: load individual modules from different paper dirs
_friction = _load_module("friction_barrier", "red_queens_trap", "friction_barrier.py")
_kelly = _load_module("kelly", "wasserstein_kelly", "kelly.py")
```

This avoids:
- Relative import errors from `__init__.py`
- Heavy dependency pulls (torch, jax) when only needing lightweight modules
- Name collisions between `src/` directories across papers

## scipy fallback (for betaln/gammaln)

```python
try:
    from scipy.special import betaln
except ImportError:
    import math
    def betaln(a, b):
        return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
```