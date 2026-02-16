Here is the triage guide for the "Missing HTTP Only option in cookie configuration" policy. As your mentor, I have structured this to help you move beyond just "fixing the error" to understanding the *why* and *how* of the vulnerability.

***

# Missing HTTP Only option in cookie configuration Triage Guide

## 1. Vulnerability 101
When a web application sets a cookie (like a session ID) without the `HttpOnly` flag, that cookie can be accessed by client-side scripts (specifically JavaScript) via `document.cookie`.

**Why is this dangerous?**
This is a critical defense-in-depth measure against Cross-Site Scripting (XSS). If an attacker manages to execute malicious JavaScript on a victim's browser (XSS), and the `HttpOnly` flag is **missing**, the attacker can steal the user's session cookie and hijack their account.

If the flag **is** present, the browser prevents JavaScript from reading the cookie. The attacker might still execute scripts, but they cannot easily exfiltrate the session token.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code, look at the file path and context. Not every cookie creation in the repository represents a security risk.

Use this checklist to categorize the finding:

*   **Production Code:** (High Priority)
    *   **Is this a backend web service?** (e.g., `controllers/authController.js`, `views.py`, `SessionManager.java`).
    *   **Does this code handle user sessions or authentication tokens?**
    *   *Action:* Treat this as a valid potential vulnerability.

*   **CI/CD Pipeline Scripts:** (Low Priority / Supply Chain)
    *   **Is this a script used for deployment or internal automation?**
    *   Sometimes scripts generate temporary cookies for internal API calls during a build.
    *   *Action:* Review to ensure these credentials aren't leaked in logs, but `HttpOnly` is rarely applicable here since there is no browser environment involved.

*   **Test/Training Data:** (False Positive)
    *   **Is the file located in `test/`, `spec/`, `fixtures/`, or `mock/` directories?**
    *   **Is this a configuration for a local development sever (e.g., `localhost` only)?**
    *   Tests often mock cookies to verify logic. They do not represent a user facing risk.
    *   *Action:* Mark as **False Positive** or **Won't Fix** (Test Code).

## 3. Step-by-Step Triage Logic
Once you confirm the code is intended for production, follow these steps to verify the vulnerability.

1.  **Locate the Sink:** Find the line of code setting the cookie. Common patterns include:
    *   **Java:** `new Cookie("session_id", value)`
    *   **Node/Express:** `res.cookie('session_id', value, options)`
    *   **Python/Flask:** `response.set_cookie('session_id', value)`
    *   **Go:** `http.SetCookie(w, &http.Cookie{...})`

2.  **Inspect the Configuration Object:** Look for the configuration flags associated with that cookie.
    *   *Explicit Vulnerability:* You see `httpOnly: false`.
    *   *Implicit Vulnerability:* The `httpOnly` option is completely missing.
    *   *Secure:* You see `httpOnly: true`.

3.  **Trace the Variable (If Abstracted):**
    *   If the cookie options are passed as a variable (e.g., `res.cookie(name, val, cookieOptions)`), trace `cookieOptions` back to its definition.
    *   Does the definition explicitly include `httpOnly: true`?

4.  **Check Framework Defaults:**
    *   Some modern frameworks enable `HttpOnly` by default for session cookies. Consult the documentation for the specific framework version being used. If the framework defaults to `true`, and the code doesn't explicitly set it to `false`, the finding may be a **False Positive**.

5.  **Evaluate Cookie Sensitivity (Crucial Step):**
    *   Ask: *What data is in this cookie?*
    *   **Session/Auth Tokens:** (e.g., JSESSIONID, connect.sid, auth_token). **Must** have `HttpOnly`.
    *   **Functional/UI Preferences:** (e.g., `theme=dark`, `language=en`, `is_sidebar_open=true`).
    *   *Logic:* If the cookie *only* stores non-sensitive UI preferences, the risk is negligible. An attacker stealing a "dark mode" cookie gains nothing.
    *   *Decision:* If the cookie is non-sensitive, you may lower the severity or mark as "Acceptable Risk," though enabling the flag is still best practice if JS doesn't need to read it.

## 4. Remediation Advice
The fix is to explicitly set the `HttpOnly` flag to `true` during cookie creation.

**Generic Recommendation:**
"Configure the application to set the `HttpOnly` flag to `true` when creating sensitive cookies (especially session identifiers). This prevents client-side scripts from accessing the cookie data."

**Code Examples:**

*   **Node.js (Express):**
    ```javascript
    res.cookie('session_id', '12345', { 
        httpOnly: true, // ADD THIS
        secure: true    // Recommended (requires HTTPS)
    });
    ```

*   **Java (Servlet):**
    ```java
    Cookie sessionCookie = new Cookie("session_id", "12345");
    sessionCookie.setHttpOnly(true); // ADD THIS
    response.addCookie(sessionCookie);
    ```

*   **Python (Flask):**
    ```python
    response.set_cookie('session_id', '12345', httponly=True) # ADD THIS
    ```

*   **C# (.NET Core):**
    ```csharp
    var cookieOptions = new CookieOptions
    {
        HttpOnly = true, // ADD THIS
        Secure = true
    };
    Response.Cookies.Append("session_id", "12345", cookieOptions);
    ```

## 5. References
*   **OWASP:** [HttpOnly Flag Guide](https://owasp.org/www-community/HttpOnly)
*   **CWE:** [CWE-1004: Sensitive Cookie Without 'HttpOnly' Flag](https://cwe.mitre.org/data/definitions/1004.html)
*   **MDN Web Docs:** [Set-Cookie - HttpOnly](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#httponly_attribute)