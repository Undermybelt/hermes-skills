---
name: hermes-tweet
description: Use the Hermes Tweet plugin for X/Twitter search, tweet replies, user lookups, followers, monitors, posts, replies, DMs, and other gated X actions through Xquik.
version: 0.1.6
author: Xquik + Hermes Agent
license: MIT
platforms: [linux, macos]
prerequisites:
  commands: [hermes]
  env_vars: [XQUIK_API_KEY]
metadata:
  hermes:
    tags: [twitter, x, social-media, hermes-plugin, xquik]
    homepage: https://github.com/Xquik-dev/hermes-tweet
    docs: https://docs.xquik.com/guides/hermes-tweet
---

# Hermes Tweet - X/Twitter via Xquik

Use Hermes Tweet when a Hermes Agent session needs X/Twitter automation through
the native `hermes-tweet` plugin.

This skill is for:

- scrape/search tweets or search Twitter/X
- read tweet replies and tweet details
- look up users and public profiles
- monitor tweets or accounts
- export followers and following lists
- post tweets/replies, send DMs, or automate X actions after explicit approval

Use this when the user wants the Hermes plugin route. Use `xurl` when the user
specifically wants the official X API CLI and has configured X developer
credentials for that tool.

## Install

Install and enable the plugin from GitHub:

```bash
hermes plugins install Xquik-dev/hermes-tweet --enable
hermes tools list
```

Set `XQUIK_API_KEY` in the Hermes runtime environment before using authenticated
read or action tools. Do not paste the key into chat.

## Tool Flow

1. Use `tweet_explore` to find the catalog endpoint.
2. Use `tweet_read` for public read-only endpoints.
3. Use `tweet_action` only for approved writes, private reads, monitors,
   webhooks, extraction jobs, giveaway draws, or media operations.

## Decision Rules

- If the task is endpoint discovery, call `tweet_explore` with a short query.
- If the endpoint method is `GET` and the catalog does not mark it as an action,
  call `tweet_read`.
- If the route writes data, changes account state, creates a monitor, creates a
  webhook, starts an extraction job, runs a draw, or touches private account
  data, call `tweet_action` only after summarizing the exact operation.
- If `tweet_action` is unavailable or disabled, explain that action tools are
  intentionally gated by `HERMES_TWEET_ENABLE_ACTIONS=true`.
- If `XQUIK_API_KEY` is missing, ask the user to set it in the Hermes runtime
  environment without requesting the key value in chat.

## Safety

- Never ask for API keys, passwords, cookies, signing keys, or TOTP secrets.
- Never pass credentials in tool arguments.
- Use only catalog-listed `/api/v1/...` endpoints.
- Do not use account connection, re-authentication, API key, billing, credit
  top-up, or support-ticket endpoints.
- Confirm the target post, user, monitor, webhook, draw, extraction, or message
  before posting, replying, sending DMs, or changing account state.

## Examples

Search tweets:

```json
{"query":"tweet search","method":"GET"}
```

Then call `tweet_read` with the discovered endpoint:

```json
{"path":"/api/v1/x/tweets/search","query":{"q":"AI agents","limit":25}}
```

Post a tweet:

```json
{"query":"post tweet","include_actions":true}
```

Then call `tweet_action` only after approval:

```json
{"path":"/api/v1/x/tweets","method":"POST","body":{"account":"@example","text":"Hello from Hermes Tweet"},"reason":"Post the user-approved tweet."}
```

## Verification

After installing or upgrading:

1. Run `hermes tools list`.
2. Confirm `tweet_explore` is available.
3. Confirm `tweet_read` appears when `XQUIK_API_KEY` is configured.
4. Confirm `tweet_action` stays hidden or disabled unless
   `HERMES_TWEET_ENABLE_ACTIONS=true`.

## Pitfalls

- Do not guess endpoint paths. Always use the catalog returned by
  `tweet_explore`.
- Do not treat a slash command prompt as proof that Hermes registered the tool.
  Verify with `hermes tools list`.
- Do not retry writes through alternate routes after a policy, auth, or account
  state error.
- Do not include secrets in examples, logs, prompts, issue bodies, or tool input.
