Here is the triage guide for the **Unsanitized user input in redirect** policy.

As we discussed, SAST tools are great at finding patterns, but they lack context. Your job is to bridge that gap. Use this guide to verify if the code is actually dangerous or just "noisy."

***

# Unsanitized user input in redirect Triage Guide

## 1. Vulnerability 101
**Also known as:** Open Redirect, CWE-601.

**What is it?**
This vulnerability occurs when an application accepts a user-controlled input (like a URL parameter) and uses it directly to redirect the user's browser to a new location without verifying the destination.

**Why is it dangerous?**
While this doesn't usually allow an attacker to hack the server directly, it allows them to weaponize your domain's reputation.
*   **Phishing:** Attackers craft a link like `https://trusted-site.com/login?redirect=https://evil-site.com`. The user sees `trusted-site.com`, clicks it, gets redirected to the attacker's fake login page, and inputs their credentials.
*   **XSS (rarely):** If the redirect input allows the `javascript:` protocol, this can escalate to Cross-Site Scripting.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the logic, look at the **file path** and **file type**. SAST scans everything; we only care about code that processes untrusted data.

### 📋 Checklist:
*   **[ ] Production Code (High Priority)**
    *   **Locations:** Controllers, API route handlers, Server-Side Rendering (SSR) logic, Middleware.
    *   **Action:** Proceed to Section 3 immediately.
*   **[ ] Client-Side Logic (Medium Priority)**
    *   **Locations:** JavaScript front-end frameworks (React, Vue, etc.) using `window.location`.
    *   **Action:** Verify if the input comes from the URL (DOM-based Open Redirect).
*   **[ ] CI/CD & Build Scripts (Low Priority)**
    *   **Locations:** `.github/workflows`, `scripts/deploy.sh`, `Makefile`.
    *   **Action:** Unless this script takes arguments from a public webhook, this is likely a **False Positive**.
*   **[ ] Test & Training Data (False Positive)**
    *   **Locations:** `tests/`, `spec/`, `__mocks__`, `fixtures/`, or JSON files used for chatbot training.
    *   **Action:** Mark as **False Positive**. We often mock redirects in tests; this is not exploitable.

## 3. Step-by-Step Triage Logic
If the file is production code, follow these steps to prove exploitability.

### Step 1: Identify the "Source"
Find where the data enters the application.
*   **Look for:** `req.query.url`, `$_GET['next']`, `params[:redirect_to]`, or `window.location.search`.
*   **Question:** Can an external user manipulate this variable?

### Step 2: Identify the "Sink"
Find the function performing the redirect.
*   **Look for:**
    *   Java/Spring: `response.sendRedirect(...)`
    *   Node/Express: `res.redirect(...)`
    *   PHP: `header("Location: ...")`
    *   Python/Django: `HttpResponseRedirect(...)`
    *   Client-side: `window.location = ...` or `window.location.href = ...`

### Step 3: Trace the Data Flow (Taint Analysis)
Follow the variable from Source to Sink.
*   **The Check:** Does the code modify or validate the input before the sink?
*   **Vulnerable Example:**
    ```javascript
    // Vulnerable: Input goes straight to sink
    const target = req.query.next;
    res.redirect(target);
    ```

### Step 4: Check for Partial Validation (The "Relative Path" Check)
Does the developer try to force the path to be local?
*   **Safe-ish:** `res.redirect("https://mysite.com" + input)` — The host is hardcoded.
*   **Often Vulnerable:** `res.redirect("/" + input)`
    *   *Mentor Note:* This looks safe because it prepends a slash. However, if the attacker inputs `/evil.com`, the result is `//evil.com`, which browsers treat as a protocol-relative URL (redirecting to evil.com).
    *   **Verdict:** If there is no check for double slashes (`//`) or backslashes (`\`), it is likely **True Positive**.

### Step 5: Check for Whitelisting
Does the code compare the input against a specific list of allowed values?
*   **Example:** `if (allowedRoutes.includes(input)) { redirect(input) }`
*   **Verdict:** If a whitelist exists, mark as **False Positive** (or "Mitigated").

## 4. Remediation Advice
If you confirm the vulnerability, provide the developer with one of these solutions, in order of preference.

### Option A: Indirect Object References (Best Practice)
Do not pass URLs in parameters. Pass an ID or a token.
*   *Bad:* `?redirect=dashboard.html`
*   *Good:* `?action=dashboard` (Server maps "dashboard" to `/user/home/dashboard.html`)

### Option B: Strict Allowlisting
If you must accept a URL, validate it against a hardcoded list of safe domains or paths.
```javascript
const validRedirects = ["/home", "/login", "/settings"];
if (validRedirects.includes(userInput)) {
    res.redirect(userInput);
} else {
    res.redirect("/"); // Default safe fallback
}
```

### Option C: Force Local Redirects (Caution Required)
If you need to accept any local path, ensure it starts with a single `/` and does **not** start with `//` or `/\`.

## 5. References
*   **OWASP:** [Unvalidated Redirects and Forwards](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)
*   **CWE-601:** [URL Redirection to Untrusted Site](https://cwe.mitre.org/data/definitions/601.html)
*   **PortSwigger:** [Open Redirection Explained](https://portswigger.net/web-security/open-redirection)