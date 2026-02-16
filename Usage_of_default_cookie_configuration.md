Here is the Triage Guide for the **Usage of default cookie configuration** policy.

As we discussed, SAST tools often flag code because a configuration is *missing*, assuming the default behavior is insecure. In the world of web cookies, this is almost always true. Your job is to verify if the context justifies the risk.

***

# Usage of default cookie configuration Triage Guide

## 1. Vulnerability 101
**What is this?**
When a web application creates a "cookie" (a small piece of data stored in the user's browser), it can attach specific security instructions (flags) to it. If the developer uses the default configuration, these security flags are usually turned **off**.

**Why is it dangerous?**
A cookie without security flags is like leaving your house key under the doormat.
*   **Missing `HttpOnly`:** Malicious JavaScript (via an XSS attack) can read the cookie contents. If this is a session token, the attacker can take over the user's account.
*   **Missing `Secure`:** The browser will send the cookie over unencrypted HTTP connections. Anyone monitoring the network (like in a coffee shop) can steal the cookie.
*   **Missing `SameSite`:** The browser might send the cookie when the user clicks a link from a malicious website, leading to Cross-Site Request Forgery (CSRF).

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code, check where the file lives. Not all cookies are created equal, and not all code runs in production.

**Use this checklist to categorize the finding:**

*   **Production Code (Backend/Web Server):**
    *   *Location:* `src/`, `lib/`, `controllers/`, `middleware/`.
    *   *Priority:* **High**. If this handles user sessions or sensitive data, it must be fixed.
*   **CI/CD Pipeline Scripts:**
    *   *Location:* `.github/workflows`, `jenkins/`, `scripts/deploy.js`.
    *   *Assessment:* **Low/Review**. Pipelines rarely set browser cookies. If they do (e.g., for a temporary deployment dashboard), ensure it's internal only.
*   **Test/Training Data:**
    *   *Location:* `tests/`, `spec/`, `__mocks__/`, `fixtures/`.
    *   *Assessment:* **False Positive**. Code here typically mimics a browser or server for testing purposes. Security flags often break unit tests (e.g., requiring HTTPS for the `Secure` flag in a local test environment). Mark as **Not Exploitable**.

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow these steps to verify the vulnerability:

1.  **Locate the "Sink" (Where the cookie is created):**
    *   Look for the specific line setting the cookie.
    *   *Examples:* `res.cookie()` (Express), `http.SetCookie` (Go), `response.set_cookie` (Python/Flask/Django).

2.  **Check for Explicit Flags:**
    *   Does the code explicitly set the security flags?
    *   *Look for:* `httpOnly: true`, `secure: true`, `sameSite: 'strict'` (or `'lax'`).
    *   *Verdict:* If these are present and set to secure values, mark as **False Positive** (the tool missed them). If missing, proceed.

3.  **Check for Global Configuration (Middleware):**
    *   Modern frameworks often set cookie defaults globally rather than per-cookie.
    *   Search the codebase for session middleware configuration (e.g., `express-session`, `cookie-session`).
    *   *Verdict:* If the global config enforces `HttpOnly` and `Secure`, the individual cookie setting might inherit these. Verify inheritance in the framework docs. If inherited, mark as **False Positive** (Mitigated).

4.  **Analyze the "Sensitivity" of the Cookie:**
    *   What data is inside the cookie?
    *   *Session ID / Auth Token:* **Critical**. Must have all flags.
    *   *Functional Data (e.g., `theme=dark_mode`):* **Low Risk**. Stealing a user's theme preference via XSS is rarely a security incident. However, `Secure` is still best practice.

5.  **Check Environment Variables:**
    *   Is the `Secure` flag toggled by an environment variable?
    *   *Example:* `secure: process.env.NODE_ENV === 'production'`
    *   *Verdict:* This is a safe pattern. The SAST tool usually flags this because it cannot resolve the variable. If you see this logic, mark as **False Positive** (Safe Pattern).

## 4. Remediation Advice
If the finding is valid, advise the developer to explicitly enable standard security flags.

**Standard Fix:**
Ensure the cookie configuration includes:
1.  **`HttpOnly`**: Set to `true` (Prevent JavaScript access).
2.  **`Secure`**: Set to `true` (Send only over HTTPS). *Note: This requires the server to run on HTTPS.*
3.  **`SameSite`**: Set to `Lax` or `Strict` (Prevent CSRF).

**Example (Node.js/Express):**
```javascript
// VULNERABLE
res.cookie('session_id', token); 

// FIXED
res.cookie('session_id', token, {
  httpOnly: true,
  secure: true, // Ensure the app is running on HTTPS
  sameSite: 'strict'
});
```

## 5. References
*   **OWASP:** [Session Management Cheat Sheet - Cookies](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#cookies)
*   **MDN Web Docs:** [Using HTTP Cookies](https://developer.mozilla.org/en-US/docs/Web/HTTP/Cookies#restrict_access_to_cookies)
*   **CWE-1004:** [Sensitive Cookie Without 'HttpOnly' Flag](https://cwe.mitre.org/data/definitions/1004.html)
*   **CWE-614:** [Sensitive Cookie in HTTPS Session Without 'Secure' Attribute](https://cwe.mitre.org/data/definitions/614.html)