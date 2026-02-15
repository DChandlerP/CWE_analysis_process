Here is the triage process document tailored for the "Permissive origin in postMessage" policy.

***

# Permissive origin in postMessage Triage Guide

## 1. Vulnerability 101
**What is it?**
Modern web applications often need to communicate between different windows, tabs, or iframes (e.g., a parent page talking to an embedded YouTube video or a payment widget). The browser API `window.postMessage(message, targetOrigin)` handles this.

The second argument, `targetOrigin`, acts as a security check. It specifies **exactly who** is allowed to receive the data.

**Why is it dangerous?**
When a developer sets the `targetOrigin` to the wildcard `'*'`, they are essentially saying, "I don't care who receives this message."

If the application sends sensitive data (like authentication tokens, PII, or internal IDs) using `'*'`, a malicious attacker can embed your application in an iframe on their own site, listen for that message, and steal the data. It is the digital equivalent of shouting a password in a crowded room rather than whispering it to a specific person.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into code analysis, determine the environment. `postMessage` is a browser-side API, so context is crucial.

**Checklist:**

*   [ ] **Production Code (High Priority):**
    *   Look for Front-end JavaScript/TypeScript files (`.js`, `.ts`, `.jsx`, `.tsx`, `.vue`, `.html`).
    *   If this code runs in the user's browser, the finding is likely **Relevant**.

*   [ ] **CI/CD Pipeline & Build Scripts:**
    *   Look for scripts in `.github/`, `scripts/`, or build configurations.
    *   While rare, if `postMessage` appears here (e.g., in a Puppeteer/Selenium script used for deployment checks), it is usually **Low Risk** unless it interacts with production endpoints during the build.

*   [ ] **Test/Training Data (False Positive Candidate):**
    *   Look for file paths containing `test`, `spec`, `mock`, `fixtures`, or `__tests__`.
    *   **Verdict:** Developers often use `'*'` in unit tests to avoid setting up complex domain mocking. Unless these tests run against a live production environment with real user data, these are **False Positives** or **Won't Fix**.

## 3. Step-by-Step Triage Logic
Follow these steps to determine the actual severity of the finding.

1.  **Locate the Call Site**
    Find the line of code flagged by Cycode. It usually looks like:
    `otherWindow.postMessage(payload, '*');`

2.  **Analyze the Target Origin (The Second Argument)**
    *   Is it explicitly `'*'`? -> **Proceed.**
    *   Is it a variable? (e.g., `postMessage(data, target)`) -> Trace the variable `target`.
        *   Does it resolve to `'*'`? -> **Proceed.**
        *   Does it resolve to `window.location.href` or a specific domain? -> **False Positive** (The tool misidentified the variable).

3.  **Analyze the Payload (The "Data" Argument)**
    Look at the *first* argument (the message being sent).
    *   **High Risk:** Does it contain sensitive data? (Auth tokens, Session IDs, PII, User Secrets, Redux state containing user info).
    *   **Medium Risk:** Does it trigger an action? (e.g., `{ action: "delete_account" }`).
    *   **Low/Accepted Risk:** Is the data public or purely UI-related? (e.g., "resize_height", "widget_ready", or public text).
        *   *Note:* If the data is completely harmless, this may be an **Accepted Risk**, but it is still a violation of best practices.

4.  **Check for "Handshake" Logic**
    Sometimes developers use `'*'` for an initial "Hello" handshake to establish communication, but send no data.
    *   If the message is purely `{ type: "init" }` with no payload, reduce severity to **Low**.

5.  **Final Verdict Calculation**
    *   `Target='*'` + `Sensitive Data` = **True Positive (High/Medium)**.
    *   `Target='*'` + `Harmless Data` = **True Positive (Low/Info)**.
    *   `Target='https://specific.com'` = **False Positive**.

## 4. Remediation Advice
Do not use the wildcard `'*'` when sending messages unless the data is explicitly public and meant for everyone.

**Preferred Fix:**
Specify the exact URI of the intended receiver.

```javascript
// VULNERABLE
window.postMessage(secretData, '*');

// SECURE
window.postMessage(secretData, 'https://trusted-partner.com');
```

**Dynamic Fix:**
If the target is dynamic, validate it against an allow-list before sending:

```javascript
const allowedOrigins = ['https://site-a.com', 'https://site-b.com'];
if (allowedOrigins.includes(targetOrigin)) {
    window.postMessage(data, targetOrigin);
}
```

## 5. References
*   **MDN Web Docs:** [Window.postMessage() Security Concerns](https://developer.mozilla.org/en-US/docs/Web/API/Window/postMessage#security_concerns)
*   **OWASP:** [HTML5 Security Cheat Sheet - Cross Origin Communication](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html#cross-origin-communication)
*   **CWE-345:** [Insufficient Verification of Data Authenticity](https://cwe.mitre.org/data/definitions/345.html)