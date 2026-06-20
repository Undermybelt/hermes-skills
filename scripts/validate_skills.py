#!/usr/bin/env python3
"""Validate the Hermes skills collection without executing skill code."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

IGNORED_PARTS = {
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

SCRIPT_SUFFIXES = {".bash", ".js", ".mjs", ".py", ".sh", ".ts", ".tsx"}

SECRET_PATTERNS = [
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{36,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

RISK_PATTERNS = [
    ("package_install", re.compile(r"\b(?:pip|uv pip|npm|pnpm|yarn|cargo) install\b")),
    ("pipe_to_shell", re.compile(r"\b(?:curl|wget)\b.*\|\s*(?:sh|bash)\b")),
    ("privileged_command", re.compile(r"\b(?:sudo|chmod\s+777|chmod\s+\+s|chown\s+root)\b")),
    ("persistence", re.compile(r"\b(?:crontab|launchctl|LaunchAgents|systemd|autostart)\b")),
    ("home_config_write", re.compile(r"~/(?:\.hermes|\.config|\.ssh|\.aws|\.gnupg|Library/)")),
    ("credential_setup", re.compile(r"\b(?:API_KEY|TOKEN|SECRET|PASSWORD|client_secret|privateKey|mnemonic)\b", re.IGNORECASE)),
    ("dynamic_execution", re.compile(r"\b(?:eval|exec|subprocess|child_process|os\.system)\b")),
]


def is_ignored(path: Path) -> bool:
    return any(part in IGNORED_PARTS for part in path.parts)


def iter_repo_files() -> Iterable[Path]:
    for path in REPO_ROOT.rglob("*"):
        if is_ignored(path.relative_to(REPO_ROOT)):
            continue
        if path.is_file():
            yield path


def is_binary(path: Path) -> bool:
    try:
        return b"\0" in path.read_bytes()[:4096]
    except OSError:
        return False


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def parse_frontmatter(path: Path) -> dict[str, str] | None:
    text = read_text(path)
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None

    end = None
    for idx, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = idx
            break
    if end is None:
        return None

    fields: dict[str, str] = {}
    for line in lines[1:end]:
        if line.startswith((" ", "\t", "-")):
            continue
        match = re.match(r"^([A-Za-z0-9_.-]+):\s*(.*)$", line)
        if match:
            fields[match.group(1)] = match.group(2).strip()
    return fields


def collect_skill_issues() -> tuple[dict[str, object], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not SKILLS_DIR.is_dir():
        return {"skill_count": 0}, [f"missing skills directory: {SKILLS_DIR}"], warnings

    skill_files = sorted(SKILLS_DIR.rglob("SKILL.md"))
    names: list[tuple[str, Path]] = []
    category_counts: Counter[str] = Counter()

    for skill_file in skill_files:
        rel = skill_file.relative_to(REPO_ROOT)
        category_counts[skill_file.relative_to(SKILLS_DIR).parts[0]] += 1

        fields = parse_frontmatter(skill_file)
        if fields is None:
            errors.append(f"{rel}: missing YAML-style frontmatter")
            continue

        name = fields.get("name", "").strip()
        description = fields.get("description", "").strip()
        if not name:
            errors.append(f"{rel}: missing frontmatter field 'name'")
        else:
            names.append((name, skill_file))
        if not description:
            errors.append(f"{rel}: missing frontmatter field 'description'")

    by_name: defaultdict[str, list[Path]] = defaultdict(list)
    for name, path in names:
        by_name[name].append(path)
    for name, paths in sorted(by_name.items()):
        if len(paths) > 1:
            joined = ", ".join(str(p.relative_to(REPO_ROOT)) for p in paths)
            warnings.append(f"duplicate skill name '{name}': {joined}")

    nested_git = sorted(p for p in SKILLS_DIR.rglob(".git") if p.is_dir())
    for path in nested_git:
        errors.append(f"embedded git repository under skills: {path.relative_to(REPO_ROOT)}")

    summary = {
        "skill_count": len(skill_files),
        "unique_skill_names": len(by_name),
        "categories": dict(sorted(category_counts.items())),
    }
    return summary, errors, warnings


def collect_routing_issues() -> tuple[dict[str, object], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    index_path = REPO_ROOT / "routing" / "skill-index.json"
    if not index_path.exists():
        return {"routing_index_entries": 0}, errors, warnings

    try:
        entries = json.loads(read_text(index_path))
    except json.JSONDecodeError as exc:
        return {"routing_index_entries": 0}, [f"routing/skill-index.json: invalid JSON: {exc}"], warnings

    if not isinstance(entries, list):
        return {"routing_index_entries": 0}, ["routing/skill-index.json: root must be a list"], warnings

    skill_keys = {
        p.parent.relative_to(SKILLS_DIR).as_posix()
        for p in SKILLS_DIR.rglob("SKILL.md")
        if not is_ignored(p.relative_to(REPO_ROOT))
    }
    indexed_keys: set[str] = set()
    names: Counter[str] = Counter()

    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"routing/skill-index.json[{idx}]: entry must be an object")
            continue
        name = str(entry.get("name") or "").strip()
        key = str(entry.get("original_path_key") or "").strip("/")
        path_value = str(entry.get("path") or "")
        if not name:
            errors.append(f"routing/skill-index.json[{idx}]: missing name")
        else:
            names[name] += 1
        if not key:
            errors.append(f"routing/skill-index.json[{idx}]: missing original_path_key")
            continue
        indexed_keys.add(key)
        expected_path = f"skills/{key}/SKILL.md"
        if path_value != expected_path:
            errors.append(f"{name or key}: path must be {expected_path}, got {path_value}")
        if Path(path_value).is_absolute():
            errors.append(f"{name or key}: path must not be absolute")
        if not (REPO_ROOT / expected_path).exists():
            errors.append(f"{name or key}: indexed skill path does not exist: {expected_path}")

    for name, count in sorted(names.items()):
        if count > 1:
            errors.append(f"routing/skill-index.json: duplicate route name '{name}'")

    missing = sorted(skill_keys - indexed_keys)
    stale = sorted(indexed_keys - skill_keys)
    if missing:
        errors.append(f"routing/skill-index.json: missing {len(missing)} skills; first={missing[:5]}")
    if stale:
        errors.append(f"routing/skill-index.json: stale {len(stale)} skills; first={stale[:5]}")

    return {
        "routing_index_entries": len(entries),
        "routing_missing": len(missing),
        "routing_stale": len(stale),
    }, errors, warnings


def collect_repo_risks(max_details: int) -> tuple[dict[str, object], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    risk_counts: Counter[str] = Counter()
    secret_counts: Counter[str] = Counter()
    executable_files: list[str] = []
    script_like_files: list[str] = []
    large_files: list[str] = []

    for path in sorted(iter_repo_files()):
        rel = path.relative_to(REPO_ROOT)
        if path.suffix in SCRIPT_SUFFIXES or "scripts" in path.parts:
            script_like_files.append(str(rel))
        if os.access(path, os.X_OK):
            executable_files.append(str(rel))
        try:
            if path.stat().st_size > 1_000_000:
                large_files.append(str(rel))
        except OSError:
            pass

        if is_binary(path):
            continue
        text = read_text(path)
        for label, pattern in SECRET_PATTERNS:
            matches = pattern.findall(text)
            if matches:
                secret_counts[label] += len(matches)
                errors.append(f"{rel}: possible literal secret matched {label}")
        if rel == Path("scripts/validate_skills.py"):
            continue
        for label, pattern in RISK_PATTERNS:
            matches = pattern.findall(text)
            if matches:
                risk_counts[label] += len(matches)
                if len(warnings) < max_details:
                    warnings.append(f"{rel}: contains {label} pattern")

    for rel in large_files[:max_details]:
        warnings.append(f"{rel}: file is larger than 1 MB")

    summary = {
        "script_like_file_count": len(script_like_files),
        "executable_file_count": len(executable_files),
        "large_file_count": len(large_files),
        "risk_pattern_counts": dict(sorted(risk_counts.items())),
        "secret_pattern_counts": dict(sorted(secret_counts.items())),
    }
    return summary, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--max-warning-details", type=int, default=40)
    args = parser.parse_args()

    skill_summary, skill_errors, skill_warnings = collect_skill_issues()
    routing_summary, routing_errors, routing_warnings = collect_routing_issues()
    risk_summary, risk_errors, risk_warnings = collect_repo_risks(args.max_warning_details)

    errors = skill_errors + routing_errors + risk_errors
    warnings = skill_warnings + routing_warnings + risk_warnings
    summary = {
        **skill_summary,
        **routing_summary,
        **risk_summary,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "strict": args.strict,
    }

    if args.json:
        print(json.dumps({"summary": summary, "errors": errors, "warnings": warnings}, indent=2, sort_keys=True))
    else:
        print("Hermes skills validation")
        for key, value in summary.items():
            print(f"{key}: {value}")
        if errors:
            print("\nErrors:")
            for item in errors:
                print(f"- {item}")
        if warnings:
            print("\nWarnings:")
            for item in warnings:
                print(f"- {item}")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
