Here is the triage guide for the **Unsanitized user input in 'echo' function (XSS)** policy.

***

# Unsanitized user input in 'echo' function (XSS) Triage Guide

## 1. Vulnerability 101
**What is this?**
This vulnerability occurs when an application takes data provided by a user (like a search term, username, or URL parameter) and prints it directly to a web page using a print function (typically `echo` in PHP or similar constructs in other languages) without "cleaning" it first.

**Why is it dangerous?**
Web browsers trust the code sent by the server. If an attacker inputs JavaScript code (e.g., `<script>alert(1)</script>`) and the server `echo`s that back to the browser, the browser will execute the attacker's script. This is known as **Cross-Site Scripting (XSS)**.

**The Impact:**
*   **Session Hijacking:** Attackers can steal session cookies and take over user accounts.
*   **Redirection:** Users can be redirected to phishing sites.
*   **Defacement:** The content of the page can be altered.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, we must determine **where** this file lives. SAST tools scan everything, but XSS only matters if the output is rendered in a web browser.

Use this checklist to categorize the finding:

*   [ ] **Production Code (Web Context):** **(PRIORITY: HIGH)**
    *   Is this a `.php`, `.phtml`, or template file used in the live application?
    *   Is the output intended to be viewed by a user in a browser?
    *   *Action:* Move to Section 3 immediately.

*   [ ] **CLI / CI/CD Scripts:** **(PRIORITY: LOW / NOT APPLICABLE)**
    *   Is this a command-line script (e.g., `cron` job, build script, installer)?
    *   Does `echo` output to a terminal console or a log file rather than a web page?
    *   *Analysis:* XSS does not exist in a terminal console. Unless this log is viewed in a vulnerable web-based log viewer, this is likely a **False Positive** or "Won't Fix."

*   [ ] **Test / Training Data:** **(PRIORITY: LOW / FALSE POSITIVE)**
    *   Is the file located in `tests/`, `spec/`, or `fixtures/`?
    *   Is this code used to generate mock data for unit tests?
    *   *Analysis:* Vulnerabilities in test files usually cannot be exploited by an external attacker. Mark as **False Positive** (Label: Testing Artifact).

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow these steps to verify the vulnerability.

1.  **Identify the Source (The Input):**
    *   Look at the variable inside the `echo` statement (e.g., `echo $name;`).
    *   Trace `$name` backwards. Does it come from:
        *   `$_GET`, `$_POST`, `$_REQUEST`, `$_COOKIE`? (Direct User Input)
        *   A database query result? (Stored Input)
        *   An API response?
    *   *If the variable is hardcoded string (e.g., `echo "Hello World";`), it is safe. Mark as False Positive.*

2.  **Identify the Sink (The Output):**
    *   Confirm the code uses `echo`, `print`, `printf`, or `<?=`.
    *   **Crucial Check:** Is the content-type of this page explicitly set to `application/json` or `text/plain`?
        *   If the browser treats the page as raw text or JSON, scripts generally won't execute (though edge cases exist).
        *   If it is `text/html` (default), proceed.

3.  **Check for Sanitization (The Filter):**
    *   Between the **Source** and the **Sink**, does the data pass through a cleaning function?
    *   **Safe Functions (True Negative):**
        *   `htmlspecialchars($var)`
        *   `htmlentities($var)`
        *   `strip_tags($var)` (Depending on implementation, but usually reduces risk)
    *   **Ineffective Functions (Still Vulnerable):**
        *   `addslashes()` (Prevents SQL Injection, NOT XSS)
        *   `str_replace("script", "", $var)` (Easily bypassed)

4.  **Verify Reachability:**
    *   Can an external user actually trigger this code path?
    *   Example: If the code is inside `if (false) { echo $input; }`, it is dead code and cannot be exploited.

**Decision Matrix:**
*   Input comes from user + Output is HTML + No Sanitization = **True Positive**
*   Input is hardcoded or trusted (system config) = **False Positive**
*   Output is sanitised via `htmlspecialchars` = **False Positive (Code flows safely)**

## 4. Remediation Advice
If the finding is a True Positive, advise the development team to apply **Output Encoding**.

**The Golden Rule:**
Never trust user input. Always encode data right before it is rendered to the user.

**Recommended Fix (PHP Example):**
Wrap the variable in `htmlspecialchars()` using the correct quote style and character set.

*Vulnerable Code:*
```php
echo "Hello " . $_GET['name'];
```

*Secure Code:*
```php
// ENT_QUOTES ensures single and double quotes are encoded
// 'UTF-8' ensures correct character encoding
echo "Hello " . htmlspecialchars($_GET['name'], ENT_QUOTES, 'UTF-8');
```

**Alternative (Modern Frameworks):**
If they are using a template engine (like Twig for PHP, Blade for Laravel, or React/Vue on the frontend), advise them to use the engine's default printing syntax (e.g., `{{ variable }}`), which usually handles auto-escaping by default.

## 5. References
*   **CWE-79:** [Improper Neutralization of Input During Web Page Generation ('Cross-site Scripting')](https://cwe.mitre.org/data/definitions/79.html)
*   **OWASP Cheat Sheet:** [Cross Site Scripting Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
*   **PHP Documentation:** [htmlspecialchars](https://www.php.net/manual/en/function.htmlspecialchars.php)