---
name: obscura
description: "Headless browser for web scraping and AI agent automation — Rust-based, lightweight, stealthy, with anti-detection and Puppeteer/Playwright compatibility. Use when you need to scrape websites, render JavaScript, extract data, or automate browser tasks without Chrome."
version: 1.0.0
author: h4ckf0r0day
license: Apache-2.0
metadata:
  hermes:
    tags: [web-scraping, headless-browser, automation, puppeteer, playwright, cdp, rust, stealth]
    related_skills: [dogfood, browser]
---

# Obscura — Headless Browser for Web Scraping

A lightweight, stealthy headless browser engine written in Rust for web scraping and AI agent automation. Runs real JavaScript via V8, supports Chrome DevTools Protocol (CDP), and acts as a drop-in replacement for headless Chrome with Puppeteer and Playwright.

**Key advantages over headless Chrome:** 30 MB memory (vs 200+ MB), instant startup, built-in anti-detection, and 70 MB binary size.

## When to Use This Skill

Trigger when the user:
- Wants to scrape a website or extract data from web pages
- Needs to render JavaScript-heavy pages (SPAs, dynamic content)
- Asks about headless browsing, web automation, or browser scraping
- Wants to use Puppeteer or Playwright without installing Chrome
- Needs stealth/anti-detection capabilities for scraping
- Wants to scrape multiple URLs in parallel
- Mentions CDP (Chrome DevTools Protocol) server

## Installation

### Option A: Download binary (recommended)

```bash
# macOS Apple Silicon
curl -LO https://github.com/h4ckf0r0day/obscura/releases/latest/download/obscura-aarch64-macos.tar.gz
tar xzf obscura-aarch64-macos.tar.gz
chmod +x obscura
sudo mv obscura /usr/local/bin/

# macOS Intel
curl -LO https://github.com/h4ckf0r0day/obscura/releases/latest/download/obscura-x86_64-macos.tar.gz
tar xzf obscura-x86_64-macos.tar.gz
chmod +x obscura
sudo mv obscura /usr/local/bin/

# Linux x86_64
curl -LO https://github.com/h4ckf0r0day/obscura/releases/latest/download/obscura-x86_64-linux.tar.gz
tar xzf obscura-x86_64-linux.tar.gz
chmod +x obscura
sudo mv obscura /usr/local/bin/
```

### Option B: Build from source

Requires Rust 1.75+:

```bash
git clone https://github.com/h4ckf0r0day/obscura.git
cd obscura
cargo build --release
# With stealth mode (anti-detection + tracker blocking)
cargo build --release --features stealth
sudo cp target/release/obscura /usr/local/bin/
```

## Quick Start

### Fetch a single page

```bash
# Get page title
obscura fetch https://example.com --eval "document.title"

# Extract all links
obscura fetch https://example.com --dump links

# Render JavaScript and dump HTML
obscura fetch https://news.ycombinator.com --dump html

# Wait for dynamic content
obscura fetch https://example.com --wait-until networkidle0
```

### Scrape multiple URLs in parallel

```bash
obscura scrape url1 url2 url3 \
  --concurrency 25 \
  --eval "document.querySelector('h1').textContent" \
  --format json
```

### Start CDP server for Puppeteer/Playwright

```bash
# Basic
obscura serve --port 9222

# With stealth mode
obscura serve --port 9222 --stealth
```

## Puppeteer Integration

```bash
npm install puppeteer-core
```

```javascript
import puppeteer from 'puppeteer-core';

const browser = await puppeteer.connect({
  browserWSEndpoint: 'ws://127.0.0.1:9222/devtools/browser',
});

const page = await browser.newPage();
await page.goto('https://news.ycombinator.com');

const stories = await page.evaluate(() =>
  Array.from(document.querySelectorAll('.titleline > a'))
    .map(a => ({ title: a.textContent, url: a.href }))
);
console.log(stories);

await browser.disconnect();
```

## Playwright Integration

```bash
npm install playwright-core
```

```javascript
import { chromium } from 'playwright-core';

const browser = await chromium.connectOverCDP({
  endpointURL: 'ws://127.0.0.1:9222',
});

const page = await browser.newContext().then(ctx => ctx.newPage());
await page.goto('https://en.wikipedia.org/wiki/Web_scraping');
console.log(await page.title());

await browser.close();
```

## Stealth Mode

Enable with `--stealth` or `--features stealth` at build time.

**Anti-fingerprinting features:**
- Per-session fingerprint randomization (GPU, screen, canvas, audio, battery)
- Realistic `navigator.userAgentData`
- `event.isTrusted = true` for dispatched events
- `navigator.webdriver = undefined` (matches real Chrome)
- Native function masking

**Tracker blocking:**
- 3,520 domains blocked
- Blocks analytics, ads, telemetry, fingerprinting scripts
- Prevents trackers from loading entirely

## CLI Reference

### `obscura fetch <URL>`

| Flag | Default | Description |
|------|---------|-------------|
| `--dump` | `html` | Output: `html`, `text`, or `links` |
| `--eval` | — | JavaScript expression to evaluate |
| `--wait-until` | `load` | Wait: `load`, `domcontentloaded`, `networkidle0` |
| `--selector` | — | Wait for CSS selector |
| `--stealth` | off | Anti-detection mode |
| `--quiet` | off | Suppress banner |

### `obscura scrape <URL...>`

| Flag | Default | Description |
|------|---------|-------------|
| `--concurrency` | `10` | Parallel workers |
| `--eval` | — | JS expression per page |
| `--format` | `json` | Output: `json` or `text` |

### `obscura serve`

| Flag | Default | Description |
|------|---------|-------------|
| `--port` | `9222` | WebSocket port |
| `--proxy` | — | HTTP/SOCKS5 proxy URL |
| `--stealth` | off | Anti-detection + tracker blocking |
| `--workers` | `1` | Parallel worker processes |
| `--obey-robots` | off | Respect robots.txt |

## Common Use Cases

1. **Scrape static content:** `obscura fetch URL --dump text`
2. **Extract data from JS-rendered page:** `obscura fetch URL --eval "document.querySelectorAll(...)"`
3. **Scrape multiple pages:** `obscura scrape URL1 URL2 --concurrency 20`
4. **Automate with Puppeteer:** Start CDP server, connect via puppeteer-core
5. **Stealth scraping:** Add `--stealth` flag to any command

## Pitfalls

1. **V8 compilation takes ~5 min on first build** — cached after that
2. **Stealth mode requires `--features stealth` at build time** — binary download includes it by default
3. **CDP server must be running** before connecting Puppeteer/Playwright
4. **`--wait-until networkidle0`** needed for SPA pages with async data loading
5. **Memory usage scales with concurrency** — each worker uses ~30 MB
6. **Some sites block headless browsers** — stealth mode helps but not guaranteed
7. **robots.txt compliance** — use `--obey-robots` flag when needed

## Source

- GitHub: [h4ckf0r0day/obscura](https://github.com/h4ckf0r0day/obscura)
- License: Apache-2.0