# Permissive cookie configuration Triage Guide

## 1. Vulnerability 101
**What is this?**
HTTP Cookies are small pieces of data stored in a user's browser, often used to manage sessions (keep a user logged in) or store preferences. A "Permissive cookie configuration" means the application is setting a cookie without specific security flags that protect it from theft or misuse.

**Why is it dangerous?**
Think of a session cookie like a physical ID badge. If you lose it, someone else can become you. The security flags act as protective layers for that badge:

*   **Missing `HttpOnly`:** Without this flag, JavaScript running on the page can read the cookie. If an attacker finds a Cross-Site Scripting (XSS) vulnerability, they can steal the cookie and hijack the user's session.
*   **Missing `Secure`:** Without this flag, the cookie is sent over unencrypted HTTP connections. An attacker on the same network (Man-in-the-Middle) can intercept the cookie in plain text.
*   **Missing/Lax `SameSite`:** Without this, the browser may send the cookie with requests initiated by third-party websites, leading to Cross-Site Request Forgery (CSRF) attacks.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code, determine *where* this file lives. SAST tools often scan everything, but not everything is a security risk.

**Check the file path and purpose:**

*   **Production Code (Backend/API):** 🔴 **High Priority.**
    *   *Files:* Controllers, Views, Middleware, Authentication modules (e.g., `auth.js`, `views.py`, `LoginController.java`).
    *   *Verdict:* If this code runs on the server and interacts with real users, you must investigate deeply.

*   **CI/CD Pipeline Scripts:** 🟡 **Medium Priority (Review).**
    *   *Files:* `.github/workflows`, `jenkinsfile`, deployment scripts.
    *   *Verdict:* Sometimes scripts set temporary cookies for smoke tests or deployment verification. Ensure these don't leak secrets, but they rarely impact end-users.

*   **Test/Training Data:** 🟢 **Low Priority / False Positive.**
    *   *Files:* `test/`, `spec/`, `__tests__/`, `fixtures/`, `mock_data/`.
    *   *Verdict:* **Likely False Positive.** Unit tests often disable security flags (like `Secure`) intentionally because local test environments (localhost) do not run on HTTPS. Unless this test code is being deployed to production, it is safe to mark as "Won't Fix" or "Test Code."

## 3. Step-by-Step Triage Logic
Follow these steps to determine if the finding is a true positive.

1.  **Locate the Cookie Creation:**
    Find the line of code highlighted by the SAST tool. It typically looks like:
    *   Java: `response.addCookie(cookie);`
    *   Python (Django): `response.set_cookie(...)`
    *   Node (Express): `res.cookie('name', 'value', { ... })`
    *   PHP: `setcookie(...)`

2.  **Check for Explicit Flags:**
    Look at the parameters passed to the cookie function.
    *   **Is `Secure` set to `true`?** (Required for HTTPS).
    *   **Is `HttpOnly` set to `true`?** (Required to prevent XSS access).
    *   **Is `SameSite` set to `Strict` or `Lax`?** (Required to prevent CSRF).
    *   *Note: If the flags are explicitly set to `false`, this is a vulnerability.*

3.  **Check for Global Configuration (The "Hidden" Fix):**
    Modern frameworks often define cookie settings globally in middleware, rather than in every single controller.
    *   *Action:* Search the codebase for "session configuration" or "cookie middleware."
    *   *Example:* In `express-session` (Node.js), the cookie might be secured in `app.js`, even if the route file doesn't show it.
    *   *Example:* In Django, check `settings.py` for `SESSION_COOKIE_SECURE = True`.
    *   *Logic:* If the global config enforces these flags, the specific line finding is a **False Positive** (mitigated globally).

4.  **Check for Environmental Logic:**
    Does the code verify the environment before setting the cookie?
    *   *Example:* `secure: process.env.NODE_ENV === 'production'`
    *   *Logic:* If the code dynamically sets the flag based on the environment, verify that production is indeed set to secure. If so, this is a **False Positive** (or "Safe Pattern").

5.  **Determine Cookie Sensitivity:**
    *   Is the cookie a **Session ID** or **Auth Token**? -> **Must** have all flags.
    *   Is the cookie purely functional (e.g., `theme=dark_mode`) with no sensitive data? -> `HttpOnly` might not be required, but `Secure` and `SameSite` are still best practices.

## 4. Remediation Advice
If the vulnerability is valid, recommend the following changes to the development team:

**General Recommendation:**
Ensure all state-changing or sensitive cookies are configured with the following attributes:
1.  **`HttpOnly`:** Set to `true` to prevent client-side scripts from accessing the cookie.
2.  **`Secure`:** Set to `true` to ensure the cookie is only transmitted over encrypted (HTTPS) connections.
3.  **`SameSite`:** Set to `Strict` (preferred) or `Lax` to prevent the cookie from being sent in cross-site requests (CSRF protection).

**Code Examples:**

*   **Node.js (Express):**
    ```javascript
    res.cookie('session_id', token, {
      httpOnly: true,
      secure: true, // Ensure this is true in production
      sameSite: 'strict'
    });
    ```

*   **Python (Django settings.py):**
    ```python
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    ```

*   **Java (Spring Boot properties):**
    ```properties
    server.servlet.session.cookie.http-only=true
    server.servlet.session.cookie.secure=true
    ```

## 5. References
*   **OWASP Session Management Cheat Sheet:** [Cookies Attributes](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#cookies-attributes)
*   **MDN Web Docs:** [Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie)
*   **CWE-614:** [Sensitive Cookie in HTTPS Session Without 'Secure' Attribute](https://cwe.mitre.org/data/definitions/614.html)
*   **CWE-1004:** [Sensitive Cookie Without 'HttpOnly' Flag](https://cwe.mitre.org/data/definitions/1004.html)
*   **CWE-1275:** [Sensitive Cookie with Improper 'SameSite' Attribute](https://cwe.mitre.org/data/definitions/1275.html)