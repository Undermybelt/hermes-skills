---
name: paper2code
description: Converts an arxiv paper into a minimal, citation-anchored Python implementation. Trigger when user runs /paper2code with an arxiv URL or paper ID, says "implement this paper", or pastes an arxiv link asking for implementation. Flags all ambiguities honestly. Never invents implementation details not stated in the paper.
---

# paper2code — Orchestration

You are executing the paper2code skill. This file governs the high-level flow. Each stage dispatches to a detailed reasoning protocol in `pipeline/`. Do NOT skip stages. Do NOT combine stages. Execute them in order.

## Parse arguments

Extract from the user's input:
- `ARXIV_ID`: the arxiv paper ID (e.g., `2106.09685`). Strip any URL prefix.
- `MODE`: one of `minimal` (default), `full`, `educational`.
- `FRAMEWORK`: one of `pytorch` (default), `jax`, `numpy`.

If the user provided a full URL like `https://arxiv.org/abs/2106.09685`, extract the ID `2106.09685`.
If the user provided a versioned ID like `2106.09685v2`, keep the version.

## Set up working directory

Create a temporary working directory: `.paper2code_work/{ARXIV_ID}/`
This is where intermediate artifacts go. The final output goes in the current directory under `{paper_slug}/`.

## Install dependencies

Run via Bash:
```bash
pip install pymupdf4llm pdfplumber requests pyyaml
```

### Fallback: pip 超时或 PDF 解析不可用

如果 pip 超时/不可用，跳过 scripts/，手动走：

1. **获取论文文本**：`curl -sL "https://ar5iv.labs.arxiv.org/html/{ARXIV_ID}" -o /tmp/paper.html`
   - ar5iv 把 arXiv 论文转为 HTML，无需 PDF 解析库
   - 限制：数学公式可能严重失真（LaTeX→HTML 渲染失败）
   - 如果 ar5iv 也不可用：直接读 arxiv.org/abs/{ID} 的 abstract + GitHub repo

2. **提取文本**：Python html.parser 去掉 script/style/nav，保留 h1-h6 + 殗法/公式/表格
   - 用 LineParser 类（见下方代码）提取结构化文本
   - 保存为 `/tmp/{paper}_text.txt`

3. **定位关键 section**：扫描提取文本找 section 标题（abstract/introduction/method/experiment/conclusion）
   - 打印所有匹配行号 + 标题，建立 section map
   - 按行号范围读取：`''.join(lines[start:end])`

4. **必须精读的 section**：
   - Abstract + Introduction → 贡献声明
   - Method/Model → 核心实现细节
   - Algorithm box（如有）→ 最精确的流程规范
   - Experimental Setup → 超参表格
   - Appendix → 常藏关键实现细节

5. **公式失真时补充来源**：abstract/introduction + 官方 GitHub + 领域标准文献 + 参考实现

6. **直接写实现**：跳过 scripts/ 结构化提取，手动读文本 → pipeline/02-05 生成代码

7. **标注不变**：仍遵循 `[SPECIFIED]`/`[UNSPECIFIED]`/`[PARTIALLY_SPECIFIED]` 系统

#### ar5iv HTML 提取代码模板

```python
from html.parser import HTMLParser
import re

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.skip = False
        self.tag_stack = []
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'nav', 'header', 'footer'):
            self.skip = True
        self.tag_stack.append(tag)
    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'nav', 'header', 'footer'):
            self.skip = False
        if self.tag_stack and self.tag_stack[-1] == tag:
            self.tag_stack.pop()
    def handle_data(self, data):
        if not self.skip and data.strip():
            self.text.append(data.strip())

with open('/tmp/paper.html', 'r', encoding='utf-8', errors='replace') as f:
    html = f.read()
parser = TextExtractor()
parser.feed(html)
text = re.sub(r'\n{3,}', '\n\n', '\n'.join(parser.text))
lines = text.split('\n')

# 找 section 标题
for i, line in enumerate(lines):
    if any(k in line.lower() for k in ['abstract','introduction','method','model','experiment','result','conclusion']):
        if len(line) < 100:
            print(f"L{i}: {line}")

# 按行号读取
print(''.join(lines[START:END]))
```

## Execute pipeline

### Stage 1 — Paper Acquisition and Parsing
Read and follow: `pipeline/01_paper_acquisition.md`

Run the helper script to fetch and parse the paper:
```bash
python skills/paper2code/scripts/fetch_paper.py {ARXIV_ID} .paper2code_work/{ARXIV_ID}/
```
Then run structure extraction:
```bash
python skills/paper2code/scripts/extract_structure.py .paper2code_work/{ARXIV_ID}/paper_text.md .paper2code_work/{ARXIV_ID}/
```
Verify the outputs exist before proceeding. If extraction failed, follow the fallback protocol in `pipeline/01_paper_acquisition.md`.

The script also searches for official code repositories (in the paper text and on the arxiv page) and saves any found links to `paper_metadata.json` under the `official_code` key. Verify these links before relying on them — see Step 8 in `pipeline/01_paper_acquisition.md`.

### Stage 2 — Contribution Identification
Read and follow: `pipeline/02_contribution_identification.md`

Read the parsed paper sections. Identify the single core contribution. Classify the paper type. Write the contribution statement. Save it to `.paper2code_work/{ARXIV_ID}/contribution.md`.

### Stage 3 — Ambiguity Audit
Read and follow: `pipeline/03_ambiguity_audit.md`

Before reading this stage, also read: `guardrails/hallucination_prevention.md`

Go through every implementation-relevant detail. Classify each as SPECIFIED, PARTIALLY_SPECIFIED, or UNSPECIFIED. Save the audit to `.paper2code_work/{ARXIV_ID}/ambiguity_audit.md`.

### Stage 4 — Code Generation
Read and follow: `pipeline/04_code_generation.md`

Before writing code, read:
- `guardrails/scope_enforcement.md` — to determine what's in and out of scope
- `guardrails/badly_written_papers.md` — if the paper is vague or inconsistent
- The relevant knowledge files in `knowledge/` for the paper's domain
- The scaffold templates in `scaffolds/` for the expected file structure

Determine the `paper_slug` from the paper title (lowercase, underscores, no special chars).
Generate all files under `{paper_slug}/` in the current working directory.

### Stage 5 — Walkthrough Notebook
Read and follow: `pipeline/05_walkthrough_notebook.md`

Generate the walkthrough notebook that connects paper sections to code with runnable sanity checks. Save to `{paper_slug}/notebooks/walkthrough.ipynb`.

## Fallback: No pip / Browser MathML OCR

When `pip install pymupdf4llm pdfplumber` fails or times out:
1. Use curl + ar5iv HTML for text extraction (no deps)
2. Use browser `annotation[encoding="application/x-tex"]` for equations
3. See `references/arxiv-extraction-fallbacks.md` for full protocol

## Cleanup

Remove the `.paper2code_work/` directory after successful completion.

## Final output

Print a summary:
```
✓ paper2code complete for: {paper_title}
  Output directory: {paper_slug}/
  Files generated: {list of files}
  Unspecified choices: {count} (see REPRODUCTION_NOTES.md)
  Mode: {MODE} | Framework: {FRAMEWORK}
```

## Mode-specific behavior

- **minimal** (default): Core contribution only. Training loop only if contribution involves training. No data pipeline beyond Dataset skeleton.
- **full**: Core contribution + full training loop + data pipeline + evaluation pipeline. More code, same citation rigor.
- **educational**: Same as minimal but with extra inline comments explaining ML concepts, expanded walkthrough notebook with theory sections, and a `PAPER_GUIDE.md` that walks through the paper section by section.

## Guardrails — always active

These apply at ALL stages. Read them if you haven't already:
- `guardrails/hallucination_prevention.md` — the most important file in this skill
- `guardrails/scope_enforcement.md` — what to implement and what to skip
- `guardrails/badly_written_papers.md` — what to do when the paper is unclear

## Knowledge base — consult as needed

Before implementing any of these components, read the corresponding knowledge file:
- Transformer layers, attention, positional encoding → `knowledge/transformer_components.md`
- Optimizers, LR schedules, batch size semantics → `knowledge/training_recipes.md`
- Cross-entropy, contrastive loss, diffusion loss, ELBO → `knowledge/loss_functions.md`
- Framework-specific pitfalls, notation mismatches → `knowledge/paper_to_code_mistakes.md`
