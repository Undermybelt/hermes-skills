#!/usr/bin/env python3
"""
羊了个羊：扫描棋盘 + 决策引擎
用法：在 browser-harness 会话中调用 scan_and_decide()

关键：每次只点一个 tile，等 0.5s，重新扫描。不要批量点击。
"""
import subprocess, json, os, collections

HARNESS_DIR = os.path.expanduser("~/Developer/browser-harness")

SCAN_JS = """
    var tiles = document.querySelectorAll('.tile');
    var all = [];
    for (var i = 0; i < tiles.length; i++) {
        var t = tiles[i];
        var rect = t.getBoundingClientRect();
        all.push({
            e: t.textContent.trim(),
            x: Math.round(rect.x),
            y: Math.round(rect.y),
            z: parseInt(window.getComputedStyle(t).zIndex) || 0,
            c: t.classList.contains('is-covered') ? 1 : 0
        });
    }
    JSON.stringify(all);
"""

def run_harness(code):
    """Run JS code in browser-harness, return stdout."""
    proc = subprocess.run(
        ['uv', 'run', 'browser-harness'],
        input=code, capture_output=True, text=True,
        cwd=HARNESS_DIR, timeout=30
    )
    return proc.stdout.strip()

def scan_board():
    """Get all tiles with emoji, position, z-index, covered status."""
    raw = run_harness(f'import json\nresult = js("""{SCAN_JS}""")\nprint(result)')
    return json.loads(raw)

def get_slot():
    """Get current slot contents as list of emoji."""
    raw = run_harness('result = js("document.querySelector(\\".slots-row\\").textContent.trim()")\nprint(result)')
    # Use regex to split emoji properly
    import re
    return re.findall(r'[\U0001F300-\U0001F9FF]|[\u2600-\u26FF]|[\u2700-\u27BF]', raw)

def build_stacks(tiles):
    """Group tiles by position, sort by z descending."""
    groups = {}
    for t in tiles:
        key = (t['x'], t['y'])
        if key not in groups:
            groups[key] = []
        groups[key].append(t)
    return {pos: sorted(group, key=lambda t: -t['z']) for pos, group in groups.items()}

def find_board_3match(uncovered):
    """Find 3 uncovered tiles of the same emoji (click 3 tiles to 三消 directly)."""
    counts = collections.Counter(t['e'] for t in uncovered)
    for emoji, count in counts.items():
        if count >= 3:
            return [t for t in uncovered if t['e'] == emoji][:3]
    return None

def find_slot_match(clickable, slot):
    """Find a clickable tile that completes a 3-match with slot."""
    slot_counts = collections.Counter(slot)
    for e, count in slot_counts.items():
        if count == 2:
            for t in clickable:
                if t['e'] == e:
                    return t
    return None

def find_reveal_match(clickable, stacks, slot):
    """Find a clickable tile whose underneath tile enables a future 3-match."""
    slot_counts = collections.Counter(slot)
    board_counts = collections.Counter(t['e'] for t in clickable)

    for t in clickable:
        pos = (t['x'], t['y'])
        stack = stacks.get(pos, [])
        if len(stack) < 2:
            continue
        next_e = stack[1]['e']
        # If next layer tile + slot tile + another = 3-match potential
        if slot_counts.get(next_e, 0) >= 1 or board_counts.get(next_e, 0) >= 2:
            return t
    return None

def decide(all_tiles, slot):
    """
    Main decision. Returns dict with action and target.

    Priority:
    1. 3 uncovered tiles of same emoji → click all 3 (board 三消)
    2. Clickable tile matches slot pair → click (slot 三消)
    3. Underneath tile enables future match → click (explore)
    4. Slot < 4/7 → click tile with most underneath (safe explore)
    5. Slot 5+/7 → use powerup
    """
    stacks = build_stacks(all_tiles)
    uncovered = [t for t in all_tiles if t['c'] == 0]
    slot_len = len(slot)

    # Priority 1: Board 3-match (3 uncovered of same emoji)
    match3 = find_board_3match(uncovered)
    if match3:
        return {
            'action': 'board_3match',
            'targets': [{'x': t['x'], 'y': t['y'], 'e': t['e']} for t in match3],
            'reason': f'board 3-match: {match3[0]["e"]}'
        }

    # Priority 2: Slot 3-match
    move = find_slot_match(uncovered, slot)
    if move:
        return {'action': 'click', 'x': move['x'], 'y': move['y'],
                'e': move['e'], 'reason': 'slot 3-match'}

    # Priority 3: Reveal useful underneath
    if slot_len <= 5:
        move = find_reveal_match(uncovered, stacks, slot)
        if move:
            return {'action': 'click', 'x': move['x'], 'y': move['y'],
                    'e': move['e'], 'reason': 'reveal useful tile'}

    # Priority 4: Safe explore (slot not tight)
    if slot_len <= 4 and uncovered:
        best = max(uncovered, key=lambda t: len(stacks.get((t['x'], t['y']), [])) - 1)
        return {'action': 'click', 'x': best['x'], 'y': best['y'],
                'e': best['e'], 'reason': 'safe explore'}

    # Priority 5: Powerup
    if slot_len >= 6:
        return {'action': 'powerup', 'type': 'remove', 'reason': 'slot nearly full'}
    elif slot_len >= 5:
        return {'action': 'powerup', 'type': 'shuffle', 'reason': 'no good moves'}

    # Last resort
    if uncovered:
        t = uncovered[0]
        return {'action': 'click', 'x': t['x'], 'y': t['y'],
                'e': t['e'], 'reason': 'last resort'}

    return {'action': 'none', 'reason': 'no clickable tiles'}


if __name__ == '__main__':
    tiles = scan_board()
    slot = get_slot()
    uncovered = [t for t in tiles if t['c'] == 0]

    print(f"Total: {len(tiles)}, Uncovered: {len(uncovered)}, Slot: {''.join(slot)} ({len(slot)}/7)")

    emoji_counts = collections.Counter(t['e'] for t in uncovered)
    print(f"Uncovered emojis: {dict(emoji_counts)}")

    decision = decide(tiles, slot)
    print(f"Decision: {decision}")
