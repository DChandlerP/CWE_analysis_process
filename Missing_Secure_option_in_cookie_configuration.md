# Missing Secure option in cookie configuration Triage Guide

## 1. Vulnerability 101
**What is it?**
When a web application creates a cookie (a small piece of data stored in the user's browser), it can assign specific attributes to that cookie. The `Secure` attribute is a safety flag that tells the browser: "Only send this cookie back to the server if the connection is encrypted (HTTPS)."

**Why is it dangerous?**
If the `Secure` option is missing or set to `false`, the browser will willingly send the cookie over an unencrypted HTTP connection.

If a hacker positions themselves between the user and the server (a Man-in-the-Middle attack, often on public Wi-Fi), they can intercept unencrypted HTTP traffic. If the cookie contains sensitive information—like a Session ID or an Authentication Token—the attacker can steal it and impersonate the user (Account Takeover).

**The Analogy:**
Sending a cookie without the `Secure` flag is like mailing a letter with your bank password written on the outside of the envelope. Anyone handling the mail can read it. Adding `Secure` puts that letter inside a locked, armored truck.

---

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code, we must determine the purpose of the file flagged by the scanner. Use the file path and name to categorize the finding.

**Checklist:**

*   **Production Code (High Priority):**
    *   Does the file live in directories like `src/`, `app/`, `controllers/`, or `middleware/`?
    *   Is this code responsible for authentication, session management, or setting user preferences?
    *   *Verdict:* If yes, proceed immediately to Step 3.

*   **CI/CD Pipeline Scripts (Review Required):**
    *   Is this a deployment script (e.g., `.github/workflows`, `jenkinsfile`)?
    *   *Note:* It is rare for CI/CD scripts to set browser cookies. However, if they are generating configuration files that will be used in production, this is valid.
    *   *Verdict:* Inspect carefully. If it's just running a `curl` command for a health check, it's likely a False Positive.

*   **Test/Training Data (False Positive Candidate):**
    *   Does the path contain `test/`, `spec/`, `mock/`, `fixtures/`, or `examples/`?
    *   Is the code explicitly setting up a "dummy" server for unit testing (e.g., using `supertest` or `pytest`)?
    *   *Verdict:* **False Positive.** In local testing environments or unit tests, HTTPS is often disabled to simplify the test run. We do not enforce the `Secure` flag on localhost test fixtures.

---

## 3. Step-by-Step Triage Logic
Follow these steps to confirm if the code is actually vulnerable.

1.  **Locate the Cookie Definition**
    *   Find the line of code flagged by the scanner.
    *   Identify the function creating the cookie (e.g., `res.cookie()`, `new Cookie()`, `set_cookie`).

2.  **Check for Hardcoded "False" or Missing Attribute**
    *   Look at the options object passed to the function.
    *   **Vulnerable:** `secure: false` is explicitly written.
    *   **Vulnerable:** The `secure` attribute is missing entirely (it defaults to `false` in almost all frameworks).
    *   **Safe:** `secure: true` is explicitly written.

3.  **Analyze Dynamic Configurations (The Tricky Part)**
    *   Developers often use variables to set this flag so it works on both Localhost (HTTP) and Production (HTTPS).
    *   Look for patterns like: `secure: process.env.NODE_ENV === 'production'` or `secure: config.is_secure`.
    *   **Action:** If you see a variable, trace it. Does the production configuration ensure this variable resolves to `true`?
    *   *Mentor Note:* If the code relies on a variable, mark it as **"Needs Review"** rather than "Confirmed Vulnerable" until you verify the production environment variables. However, if the code is `secure: false` regardless of environment, it is a bug.

4.  **Evaluate Data Sensitivity**
    *   What is inside the cookie? Look at the key/name of the cookie.
    *   **Critical:** `JSESSIONID`, `PHPSESSID`, `token`, `auth`, `jwt`, `api-key`. (Must act immediately).
    *   **Non-Critical:** `banner_closed`, `window_size`, `theme_color`.
    *   *Verdict:* If the cookie contains *only* non-sensitive UI preferences, the severity drops to **Low** or **Info**, but it is still best practice to fix it.

---

## 4. Remediation Advice
The fix is to ensure the `Secure` flag is set to `true`.

**General Recommendation:**
Set the `Secure` attribute on all cookies containing sensitive data. Ideally, use environment variables to allow `false` strictly for local development and `true` for all other environments.

**Language Specific Examples:**

*   **Node.js (Express):**
    ```javascript
    // Vulnerable
    res.cookie('session_id', '12345');

    // Secure
    res.cookie('session_id', '12345', {
      secure: true, // or: process.env.NODE_ENV === 'production'
      httpOnly: true,
      sameSite: 'strict'
    });
    ```

*   **Python (Flask):**
    ```python
    # Secure via configuration (Preferred)
    app.config.update(
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
    )
    
    # Or specific response
    response.set_cookie('key', 'value', secure=True)
    ```

*   **Java (Spring Boot):**
    In `application.properties`:
    ```properties
    server.servlet.session.cookie.secure=true
    ```

---

## 5. References
*   **CWE-614:** [Sensitive Cookie in HTTPS Session Without 'Secure' Attribute](https://cwe.mitre.org/data/definitions/614.html)
*   **OWASP Cheat Sheet:** [Session Management - Cookies Attributes](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html#cookies-attributes)
*   **MDN Web Docs:** [Set-Cookie - Secure](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#secure)