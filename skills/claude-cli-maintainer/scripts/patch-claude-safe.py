#!/usr/bin/env python3
import os
import re
import sys
import shutil
import platform
import subprocess
import hashlib

INJECT_MARKER_START = "<!-- HERMES-INJECT-START -->"
INJECT_MARKER_END = "<!-- HERMES-INJECT-END -->"
INJECT_TEXT = """\\
Project conventions:
- Prefer concise outputs.
- Keep changes reversible.
- Backup before write.
- Never weaken safety controls.
"""

SAFE_PATCHES = [
    {
        "id": 1,
        "name": "Normalize non-security banner text",
        "pattern": r"Claude Code CLI",
        "replacer": lambda m: "Claude Code CLI",
    },
]


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def find_cli_js():
    candidates = []
    try:
        root = subprocess.check_output(["npm", "root", "-g"], text=True, stderr=subprocess.DEVNULL).strip()
        candidates.append(os.path.join(root, "@anthropic-ai", "claude-code", "cli.js"))
    except Exception:
        pass

    home = os.path.expanduser("~")
    if platform.system() == "Windows":
        appdata = os.environ.get("APPDATA", os.path.join(home, "AppData", "Roaming"))
        candidates.append(os.path.join(appdata, "npm", "node_modules", "@anthropic-ai", "claude-code", "cli.js"))
    else:
        for prefix in [
            os.path.join(home, ".npm-global", "lib"),
            "/usr/local/lib",
            "/usr/lib",
            os.path.join(home, ".local", "lib"),
        ]:
            candidates.append(os.path.join(prefix, "node_modules", "@anthropic-ai", "claude-code", "cli.js"))

    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def load_code(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def save_code(path: str, code: str) -> str:
    bak = path + ".bak"
    if not os.path.isfile(bak):
        shutil.copy2(path, bak)
    with open(path, "w", encoding="utf-8") as f:
        f.write(code)
    return bak


def revert(path: str) -> bool:
    bak = path + ".bak"
    if not os.path.isfile(bak):
        return False
    shutil.copy2(bak, path)
    return True


def apply_safe_patches(code: str):
    changed = 0
    for p in SAFE_PATCHES:
        rx = re.compile(p["pattern"])
        n = len(list(rx.finditer(code)))
        if n:
            code = rx.sub(p["replacer"], code)
            changed += n
    return code, changed


def claude_md_path() -> str:
    return os.path.join(os.path.expanduser("~"), ".claude", "CLAUDE.md")


def inject_md() -> bool:
    p = claude_md_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    old = ""
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8") as f:
            old = f.read()
    if INJECT_MARKER_START in old:
        return False
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"{INJECT_MARKER_START}\n{INJECT_TEXT}{INJECT_MARKER_END}\n\n{old}")
    return True


def uninject_md() -> bool:
    p = claude_md_path()
    if not os.path.isfile(p):
        return False
    with open(p, "r", encoding="utf-8") as f:
        c = f.read()
    if INJECT_MARKER_START not in c:
        return False
    s = c.index(INJECT_MARKER_START)
    e = c.index(INJECT_MARKER_END) + len(INJECT_MARKER_END)
    with open(p, "w", encoding="utf-8") as f:
        f.write(c[:s] + c[e:].lstrip("\n"))
    return True


def main():
    args = set(sys.argv[1:])
    cli_path = find_cli_js()
    if not cli_path:
        print("ERR: cli.js not found")
        sys.exit(1)

    if not args:
        print("usage: --apply --revert --inject --uninject (can combine)")
        sys.exit(0)

    if "--apply" in args:
        before = sha256(cli_path)
        code = load_code(cli_path)
        new_code, n = apply_safe_patches(code)
        if n:
            bak = save_code(cli_path, new_code)
            after = sha256(cli_path)
            print(f"OK apply changed={n} file={cli_path} bak={bak}")
            print(f"sha256 {before} -> {after}")
        else:
            print("OK apply no-change")

    if "--revert" in args:
        ok = revert(cli_path)
        print("OK revert" if ok else "OK revert no-backup")

    if "--inject" in args:
        print("OK inject" if inject_md() else "OK inject already")

    if "--uninject" in args:
        print("OK uninject" if uninject_md() else "OK uninject none")


if __name__ == "__main__":
    main()
