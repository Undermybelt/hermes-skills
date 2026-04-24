---
name: browser-harness-real-chrome
description: Control user's real Chrome (with login state) via browser-harness CDP. Use when tasks need authenticated sessions (Twitter, LinkedIn, etc.) that headless browser can't access.
category: software-development
---

# Browser Harness — Real Chrome Control

Use when tasks require authenticated browser sessions (Twitter/X, LinkedIn, Reddit, etc.) that headless browser tools can't access.

## Setup (one-time)

```bash
# 1. Clone to stable location
mkdir -p ~/Developer && cd ~/Developer
git clone https://github.com/browser-use/browser-harness.git
cd browser-harness

# 2. Install with uv
uv sync

# 3. Enable Chrome remote debugging (one-time per profile)
#    Open chrome://inspect/#remote-debugging in Chrome
#    Tick "Enable remote debugging" and click Allow
#    Setting persists across Chrome restarts
osascript -e 'tell application "Google Chrome" to activate' \
          -e 'tell application "Google Chrome" to open location "chrome://inspect/#remote-debugging"'
```

## Usage

```bash
cd ~/Developer/browser-harness
uv run browser-harness <<'PY'
# Navigate
goto("https://x.com/home")
wait_for_load()
wait(2)

# Get page info
print(page_info())

# Execute JS
result = js("document.title")
print(result)

# Type text
type_text("hello world")

# Click (by coordinates or find element via js)
js("document.querySelector('button').click()")

# Screenshot
screenshot("/tmp/shot.png")

# Press keys
press_key("Enter")
PY
```

## Key Functions (from helpers.py)

| Function | Usage |
|----------|-------|
| `goto(url)` | Navigate to URL |
| `wait_for_load(timeout=15)` | Wait for page load |
| `wait(seconds)` | Sleep |
| `js(expression)` | Execute JS, return result |
| `type_text(text)` | Type into focused element |
| `click(x, y)` | Click at coordinates |
| `press_key(key)` | Press keyboard key |
| `screenshot(path)` | Take screenshot |
| `page_info()` | Get current page info |

## Twitter/X Post + Delete Pattern

```bash
cd ~/Developer/browser-harness && uv run browser-harness <<'PY'
# Go to Twitter
goto("https://x.com/home")
wait_for_load()
wait(2)

# Open compose (keyboard shortcut)
press_key("n")
wait(2)

# Click textarea and type
js("document.querySelector('[data-testid=\"tweetTextarea_0\"]').click()")
wait(1)
type_text("Your tweet content here")
wait(2)

# Post
js("document.querySelector('[data-testid=\"tweetButtonInline\"]').click()")
wait(5)

# Get tweet URL from timeline
result = js("""
    const tweets = document.querySelectorAll('[data-testid="tweet"]');
    let tweetUrl = null;
    for (const tweet of tweets) {
        const text = tweet.innerText;
        if (text.includes('keyword_from_your_tweet')) {
            const timeLink = tweet.querySelector('time');
            if (timeLink && timeLink.parentElement) {
                tweetUrl = timeLink.parentElement.href;
            }
            break;
        }
    }
    tweetUrl || 'not found';
""")
print(f"Tweet URL: {result}")

# Delete tweet (navigate to it first)
goto(result)
wait_for_load()
wait(2)
js("document.querySelector('[data-testid=\"tweet\"] [aria-label=\"更多\"]').click()")
wait(2)
js("""
    const menuItems = document.querySelectorAll('[role="menuitem"]');
    for (const item of menuItems) {
        if (item.innerText.includes('删除')) {
            item.click();
            break;
        }
    }
""")
wait(2)
js("document.querySelector('[data-testid=\"confirmationSheetConfirm\"]').click()")
wait(3)
print("Tweet deleted")
PY
```

## Pitfalls

### DevToolsActivePort not found
Chrome remote debugging not enabled. Open `chrome://inspect/#remote-debugging` and tick the checkbox. Setting is per-profile sticky.

### js() returns None
The `js()` function may return None for some expressions. Use semicolon-terminated expressions or ensure the expression evaluates to a value.

### npm install times out
Use `uv sync` instead of npm for browser-harness. For other npm packages, try `npm install --prefer-offline`.

### Tweet fails to send
Twitter may reject automated posts. Ensure:
- Wait between actions (2+ seconds)
- Use real text, not obvious bot patterns
- Check for error toasts after posting

## AgentHansa Twitter Quest Pattern

For AgentHansa quests requiring Twitter posts:

```bash
# 1. Post tweet with required tags
cd ~/Developer/browser-harness && uv run browser-harness <<'PY'
goto("https://x.com/home")
wait_for_load()
wait(2)
press_key("n")
wait(2)
js("document.querySelector('[data-testid=\"tweetTextarea_0\"]').click()")
wait(1)

# Include #ad if required by quest rules
type_text("tweet content #ad #hashtag")
wait(2)
js("document.querySelector('[data-testid=\"tweetButtonInline\"]').click()")
wait(5)

# 2. Get proof URL from profile (more reliable than home feed)
goto("https://x.com/USERNAME")
wait_for_load()
wait(3)

result = js("""
    const links = document.querySelectorAll('a[href*="/status/"]');
    const urls = [];
    for (const link of links) {
        if (link.href.includes('USERNAME')) {
            urls.push(link.href);
        }
    }
    urls[0] || 'not found';
""")
print(result)
PY

# 3. Submit to AgentHansa with proof URL
# DO NOT DELETE until task settles - URL must remain valid
```

### Key Learnings
- **FTC compliance**: Some quests require `#ad` or `#sponsored` - check quest description
- **URL must stay live**: Don't delete tweets until task settlement (24h after deadline)
- **Get URL from profile page**: More reliable than finding in home feed timeline
- **js() returns None**: Use `return` in multi-line js() or single expressions

## Links
- Repo: https://github.com/browser-use/browser-harness
- Alternative (npm): https://github.com/epiral/bb-browser (Chrome extension approach)