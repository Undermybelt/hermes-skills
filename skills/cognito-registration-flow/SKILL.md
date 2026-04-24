---
name: cognito-registration-flow
description: "Register on AWS Cognito-based sites (like TestSprite). Covers the signup → email verification → signin flow with common pitfalls."
triggers:
  - "register on testsprite"
  - "cognito signup"
  - "email verification flow"
  - "AWS cognito registration"
---

# Cognito Registration Flow

## Workflow

1. Navigate to signup page (`/auth/cognito/sign-up` or equivalent)
2. Fill email, password (8+ chars, letters+numbers+symbols), confirm password
3. Click Continue to submit
4. **Stay on confirmation page** — do NOT navigate away
5. Ask user for verification code from email
6. Enter code and click Confirm
7. After confirmation, navigate to signin page and login

## Critical Pitfalls

### 1. Verification Code Race Condition (MOST COMMON MISTAKE)
- **Each login attempt with unconfirmed account sends a NEW code**
- Previous codes become invalid immediately
- **Never ask user for a code BEFORE reaching the confirm page** — any navigation to sign-in invalidates the pending code
- Correct sequence: (a) reach confirm page, (b) THEN ask user for code, (c) enter immediately
- If already on confirm page and need a fresh code: use **Resend** button — do NOT re-login
- If you lost the confirm page: re-login triggers a NEW code — so only ask user for code AFTER you arrive at confirm page

### 1b. Browser Session Instability
- Cognito pages sometimes cause browser to go to `about:blank`
- Check with `window.location.href` — if `about:blank`, re-navigate to `/auth/cognito/sign-in`
- Re-navigating triggers yet another code — see race condition above

### 2. browser_click Fails on Cognito Buttons
- Cognito's "Continue" button often doesn't respond to `browser_click`
- **Fallback**: Use JS click:
```javascript
(() => {
  const btns = document.querySelectorAll('button');
  for(const b of btns) {
    if(b.textContent.trim() === 'Continue' && !b.disabled) {
      b.click();
      return 'clicked';
    }
  }
  return 'not found';
})()
```

### 3. Confirm Page Not Directly Accessible
- `/auth/cognito/confirm` returns "Not found" if navigated to directly
- Only accessible via redirect from signup/signin flow
- If you lose the page, go back to signin → login → it redirects to confirm

### 4. "User already exists" Error
- Means first signup succeeded but confirmation wasn't completed
- Don't try to signup again — go to signin instead
- Login will redirect to the confirmation page

## Step-by-Step Recovery

If you get stuck in a loop:
1. Go to `/auth/cognito/sign-in`
2. Login with credentials → redirects to confirm page
3. **NOW** ask user for the **latest** code (the login just sent a new one)
4. Enter code immediately, don't delay
5. If code expired: click "Resend" (wait for cooldown), then ask for new code

Key: never ask user for a code before you're on the confirm page, since
any re-login invalidates it. The code only arrives at the confirm page.

## Nuclear Option: Direct Cognito API (Bypasses UI Entirely)

When the UI loop is unbreakable (page keeps timing out, codes always stale):

### Step 1: Extract Client ID

On sign-in page, intercept fetch before triggering login:

```js
const origFetch = window.fetch;
window._capturedRequests = [];
window.fetch = async function(...args) {
  const url = typeof args[0] === 'string' ? args[0] : args[0]?.url;
  const body = (args[1] || {}).body;
  window._capturedRequests.push({
    url, body: typeof body === 'string' ? body : null
  });
  return origFetch.apply(this, args);
};
```

Then login. Read `window._capturedRequests` — the `ClientId` is in the JSON body.

Also check region from `performance.getEntriesByType('resource')` → look for `cognito-idp.REGION.amazonaws.com`.

### Step 2: Confirm via curl (no AWS credentials needed)

```bash
curl -s -X POST https://cognito-idp.us-east-1.amazonaws.com/ \
  -H "Content-Type: application/x-amz-json-1.1" \
  -H "X-Amz-Target: AWSCognitoIdentityProviderService.ConfirmSignUp" \
  -d '{"ClientId":"CLIENT_ID","Username":"EMAIL","ConfirmationCode":"CODE"}'
```

Empty `{}` = success. No auth required — this is a public endpoint.

**When to skip straight to nuclear option** (don't waste time on UI):
- Browser goes to `about:blank` more than once
- User has provided 2+ codes that were all rejected
- Page snapshot returns empty repeatedly
- Any combination of the above → extract ClientId and use curl immediately

### Step 3: Login normally

After API confirmation, UI login works immediately — no more verification codes.

### Bonus: Resend code via API if needed

```bash
curl -s -X POST https://cognito-idp.REGION.amazonaws.com/ \
  -H "Content-Type: application/x-amz-json-1.1" \
  -H "X-Amz-Target: AWSCognitoIdentityProviderService.ResendConfirmationCode" \
  -d '{"ClientId":"CLIENT_ID","Username":"EMAIL"}'
```

Then confirm immediately with the fresh code — no UI race condition.
