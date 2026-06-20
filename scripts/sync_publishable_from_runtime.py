#!/usr/bin/env python3
"""Sync publishable local Hermes runtime skills into this repository.

The local runtime is the source of truth, but this script writes a public-safe
repository shape: no local absolute paths in generated routing indexes, no
archives, no virtualenvs, no vendored git repos, and no obvious credential or
binary dependency artifacts.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from collections import Counter
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
REPO_SKILLS = REPO_ROOT / "skills"
ROUTING_DIR = REPO_ROOT / "routing"

SKIP_DIRS = {
    ".archive",
    ".curator_backups",
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "node_modules",
    "site-packages",
    "venv",
}

SKIP_FILE_NAMES = {
    ".DS_Store",
    ".env",
    ".python-version",
}

SKIP_SUFFIXES = {
    ".db",
    ".dylib",
    ".gz",
    ".key",
    ".o",
    ".otf",
    ".pack",
    ".pem",
    ".pyc",
    ".pyo",
    ".so",
    ".sqlite",
    ".tar",
    ".ttc",
    ".ttf",
    ".zip",
}

EXCLUDE_SKILL_PREFIXES = (
    "identity/",
    "reward-ops/",
    "web3/",
    "autonomous-ai-agents/agenthansa",
    "autonomous-ai-agents/agnthn",
    "autonomous-ai-agents/bmoney",
)

SANITIZE_PATTERNS = [
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AKIA_EXAMPLE_REDACTED"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{36,}\b"), "ghp_EXAMPLE_REDACTED"),
    (re.compile(r"\bsk-[A-Za-z0-9]{32,}\b"), "sk-EXAMPLE-REDACTED"),
    (re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"), "sk-ant-EXAMPLE-REDACTED"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"), "xoxb-EXAMPLE-REDACTED"),
    (re.compile(r"-----BEGIN (RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----"), "-----BEGIN REDACTED PRIVATE KEY-----"),
    (re.compile(r"-----END (RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----"), "-----END REDACTED PRIVATE KEY-----"),
]


def runtime_paths() -> tuple[Path, Path]:
    home = Path.home()
    return home / ".hermes" / "skills", home / ".hermes" / "routing" / "skill-index.json"


def has_skipped_part(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def is_publishable_entry(entry: dict[str, Any], skills_root: Path) -> bool:
    key = str(entry.get("original_path_key") or "").strip("/")
    if not key:
        return False
    if key.startswith(EXCLUDE_SKILL_PREFIXES):
        return False
    key_path = Path(key)
    if has_skipped_part(key_path):
        return False
    source = skills_root / key / "SKILL.md"
    return source.exists()


def should_skip_file(path: Path) -> bool:
    if path.name in SKIP_FILE_NAMES:
        return True
    if path.name.startswith(".env."):
        return True
    if path.suffix.lower() in SKIP_SUFFIXES:
        return True
    return False


def sanitized_text(path: Path) -> str | None:
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:4096]:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    text = text.replace(str(Path.home()), "~")
    for pattern, replacement in SANITIZE_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def copy_skill_dir(source: Path, dest: Path) -> tuple[int, int]:
    copied = 0
    skipped = 0
    dest.mkdir(parents=True, exist_ok=True)

    for item in source.rglob("*"):
        rel = item.relative_to(source)
        if has_skipped_part(rel):
            skipped += 1
            continue
        if item.is_symlink():
            skipped += 1
            continue
        if item.is_dir():
            (dest / rel).mkdir(parents=True, exist_ok=True)
            continue
        if should_skip_file(item):
            skipped += 1
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        text = sanitized_text(item)
        if text is None:
            shutil.copy2(item, target)
        else:
            target.write_text(text, encoding="utf-8")
        copied += 1

    return copied, skipped


def public_index_entry(entry: dict[str, Any]) -> dict[str, Any]:
    key = str(entry["original_path_key"]).strip("/")
    return {
        "name": entry.get("name") or key,
        "description": entry.get("description") or "",
        "path": f"skills/{key}/SKILL.md",
        "original_path_key": key,
        "category": key.split("/", 1)[0],
        "security_review": bool(entry.get("security_review", True)),
        "triggers": entry.get("triggers") or [],
    }


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_index_md(path: Path, entries: list[dict[str, Any]]) -> None:
    lines = [
        "# Hermes Skill Index",
        "",
        "Generated from the local Hermes runtime by `scripts/sync_publishable_from_runtime.py`.",
        "Paths are repository-relative and safe to publish.",
        "",
        f"Total active published skills: {len(entries)}",
        "",
        "| Route | Path | Description |",
        "|---|---|---|",
    ]
    for entry in entries:
        desc = " ".join(str(entry.get("description") or "").split())
        if len(desc) > 160:
            desc = desc[:157] + "..."
        lines.append(f"| `{entry['name']}` | `{entry['path']}` | {desc} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_router_md(path: Path, entries: list[dict[str, Any]], category_counts: Counter[str]) -> None:
    top_categories = category_counts.most_common()
    lines = [
        "# Hermes Skill Router",
        "",
        "This is the public routing catalog for the skills in this repository.",
        "For an exhaustive machine-readable list, use `routing/skill-index.json`; for human scanning, use `routing/skill-index.md`.",
        "",
        "## Routing Policy",
        "",
        "1. For any external repo, URL, MCP, plugin, installer, credential, wallet, browser-session, or production-system task, load a security-review skill first.",
        "2. Prefer project-specific and domain-specific skills over broad generic skills.",
        "3. If no exact route is obvious, search `routing/skill-index.json` first, then `routing/skill-index.md`.",
        "4. If a new durable skill is added, update both routing indexes in the same change.",
        "5. Do not invent a route alias that is not present in the index; use `original_path_key` as the stable fallback route.",
        "",
        "## Category Summary",
        "",
        "| Category | Skills |",
        "|---|---:|",
    ]
    for category, count in top_categories:
        lines.append(f"| `{category}` | {count} |")

    lines.extend(
        [
            "",
            "## High-Value Route Families",
            "",
            "- Hermes / skills / routing / governance / MCP -> search `software-development`, `mcp`, and `autonomous-ai-agents` routes.",
            "- Security research / audit / forensics / malware / cloud security -> search `red-teaming` routes.",
            "- Research papers / literature / source intake -> search `research`, `paper2code`, and related community routes.",
            "- Coding process / plans / TDD / debugging / review -> search `software-development`, `aegis`, and community engineering routes.",
            "- Finance / markets / modeling -> search `finance`, `data-science`, and finance community routes.",
            "- Browser, desktop, automation, and devops tools -> search `devops`, `apple`, `mcp`, and `productivity` routes.",
            "",
            "## Maintenance Rule",
            "",
            "After any skill add/remove/rename, regenerate this router and both indexes with:",
            "",
            "```bash",
            "python3 scripts/sync_publishable_from_runtime.py --apply",
            "python3 scripts/validate_skills.py",
            "```",
            "",
            "Do not publish local runtime-only paths, credentials, virtualenvs, vendored `.git` trees, or generated dependency artifacts.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_routing_readme(path: Path) -> None:
    path.write_text(
        "\n".join(
            [
                "# Routing Artifacts",
                "",
                "These files are generated public routing artifacts for the skills in this repository.",
                "",
                "- `skill-router.md` is the compact routing policy.",
                "- `skill-index.json` is the machine-readable exhaustive index.",
                "- `skill-index.md` is the human-readable exhaustive index.",
                "",
                "The local Hermes runtime may have a richer `project-router.md` with host-specific paths. Do not publish that file verbatim unless it has been sanitized.",
                "",
            ]
        ),
        encoding="utf-8",
    )


def sync(apply: bool) -> dict[str, Any]:
    skills_root, runtime_index_path = runtime_paths()
    entries = json.loads(runtime_index_path.read_text(encoding="utf-8"))
    publishable = [entry for entry in entries if is_publishable_entry(entry, skills_root)]
    publishable.sort(key=lambda entry: str(entry["original_path_key"]))

    if not apply:
        return {
            "apply": False,
            "runtime_entries": len(entries),
            "publishable_entries": len(publishable),
            "categories": dict(Counter(str(e["original_path_key"]).split("/", 1)[0] for e in publishable).most_common()),
        }

    if REPO_SKILLS.exists():
        shutil.rmtree(REPO_SKILLS)
    REPO_SKILLS.mkdir(parents=True)
    ROUTING_DIR.mkdir(parents=True, exist_ok=True)

    total_copied = 0
    total_skipped = 0
    public_entries: list[dict[str, Any]] = []

    for entry in publishable:
        key = str(entry["original_path_key"]).strip("/")
        source_dir = skills_root / key
        dest_dir = REPO_SKILLS / key
        copied, skipped = copy_skill_dir(source_dir, dest_dir)
        total_copied += copied
        total_skipped += skipped
        public_entries.append(public_index_entry(entry))

    category_counts: Counter[str] = Counter(entry["category"] for entry in public_entries)
    write_json(ROUTING_DIR / "skill-index.json", public_entries)
    write_index_md(ROUTING_DIR / "skill-index.md", public_entries)
    write_router_md(ROUTING_DIR / "skill-router.md", public_entries, category_counts)
    write_routing_readme(ROUTING_DIR / "README.md")

    return {
        "apply": True,
        "runtime_entries": len(entries),
        "publishable_entries": len(public_entries),
        "copied_files": total_copied,
        "skipped_items": total_skipped,
        "categories": dict(category_counts.most_common()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write repository files")
    parser.add_argument("--json", action="store_true", help="emit JSON summary")
    args = parser.parse_args()

    summary = sync(apply=args.apply)
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print("Hermes publishable sync")
        for key, value in summary.items():
            print(f"{key}: {value}")
        if not args.apply:
            print("Dry run only. Re-run with --apply to write files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
