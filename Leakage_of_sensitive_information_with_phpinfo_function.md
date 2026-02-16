Here is the triage guide. Remember, as we analyze these findings, our goal isn't just to close the ticket—it’s to understand the *risk* the code poses to the organization. Take your time and follow the logic below.

***

# Leakage of sensitive information with 'phpinfo' function Triage Guide

## 1. Vulnerability 101
**What is this?**
`phpinfo()` is a built-in PHP function used by developers for debugging. When executed, it generates a long, detailed HTML page containing configuration information about the PHP environment, the server, the operating system, and loaded extensions.

**Why is it dangerous?**
While useful for a developer setting up a server, this page is a goldmine for attackers during the **Reconnaissance** phase of an attack. It reveals:
*   **Exact Versions:** PHP and OS versions (allowing attackers to look up specific CVEs/exploits for that version).
*   **Paths:** Absolute file paths on the server (useful for Path Traversal attacks).
*   **Configuration:** `php.ini` settings (revealing weak security configurations).
*   **Environment Variables:** Occasionally, API keys or database credentials stored in environment variables are displayed in this output.

In short: It provides an attacker with a precise map of the target system.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, look at the **file path** and the **repository type**. Context is king. Use this checklist to categorize the finding:

*   **Production Code (High Priority):**
    *   Does the file live in a standard source directory (e.g., `/src/`, `/public/`, `/www/`, `/app/`)?
    *   Is this a controller or a utility file that gets deployed to the live web server?
    *   *Verdict:* **True Positive.** Investigate immediately.

*   **CI/CD Pipeline & Build Scripts:**
    *   Is the file inside a `.github/`, `scripts/`, or `build/` directory?
    *   *Analysis:* These scripts run during the build process. While `phpinfo()` here won't expose data to the public web, it might leak secrets into **build logs** (e.g., Jenkins/GitHub Actions logs) which are readable by many employees.
    *   *Verdict:* **Medium Priority.** Flag for review to prevent log leakage.

*   **Test/Training Data:**
    *   Is the file located in `/tests/`, `/fixtures/`, `/spec/`, or `/mock/`?
    *   Is this a "Hello World" or "Learning PHP" repository that is never deployed?
    *   *Analysis:* Developers often use `phpinfo()` in unit tests to verify the test environment's configuration. If these files are strictly excluded from production builds (via `.dockerignore` or build scripts), the risk is negligible.
    *   *Verdict:* **False Positive** (if deployment exclusion is verified) or **Won't Fix**.

## 3. Step-by-Step Triage Logic
If the file appears to be **Production Code**, use this logic to confirm the vulnerability.

1.  **Locate the Call:**
    *   Find the line containing `phpinfo()`.
    *   *Note:* It might look like `phpinfo(INFO_MODULES)` or similar parameters. It is all the same risk.

2.  **Check for "Dead Code":**
    *   Is the function call commented out? (e.g., `// phpinfo();` or `/* phpinfo(); */`).
    *   Is it inside a function that is defined but never called anywhere in the application?
    *   *If yes:* It is technically safe, but bad practice (Code Smell). Mark as **Low/Informational**.

3.  **Check for Authorization/Gatekeeping:**
    *   Is the call wrapped in a strict permission check?
    *   *Example:*
        ```php
        if (User::isAdmin() && $_SERVER['REMOTE_ADDR'] === '10.0.0.5') {
            phpinfo();
        }
        ```
    *   *Analysis:* If it requires Admin privileges AND is restricted by IP, the risk is mitigated but not eliminated. If it is publicly accessible (no auth), it is **Critical**.

4.  **Check for Debug Flags:**
    *   Is the call wrapped in a debug conditional?
    *   *Example:* `if (getenv('APP_ENV') === 'local') { phpinfo(); }`
    *   *Analysis:* Verify that `APP_ENV` is actually set to `production` on the live server. If there is a risk of the flag being accidentally enabled in production, this is still a **Medium/High** finding.

5.  **Verify Output Destination:**
    *   Is the output being captured into a variable or file rather than echoed to the user?
    *   *Example:* `ob_start(); phpinfo(); $info = ob_get_clean();`
    *   *Analysis:* If the application captures the info to write it to a secure, internal-only admin log, this is acceptable behavior (though still risky). If it echoes it to the browser, it is a vulnerability.

## 4. Remediation Advice
When communicating with the developer, suggest the following fixes in this order of preference:

1.  **Removal (Best):**
    *   Simply delete the `phpinfo()` call. Debugging code should not exist in production repositories.

2.  **Hardening (If strictly necessary for Admins):**
    *   Wrap the function in strong authentication (Admin only) and potential IP-allowlisting.
    *   Ensure it is never reachable by unauthenticated users.

3.  **Server Configuration (Defense in Depth):**
    *   Disable the function at the server level by adding it to the `disable_functions` directive in the `php.ini` file:
        ```ini
        disable_functions = phpinfo, system, exec, ...
        ```

## 5. References
*   **CWE-200:** Exposure of Sensitive Information to an Unauthorized Actor
*   **OWASP Top 10:** Security Misconfiguration / Identification and Authentication Failures
*   **PHP Documentation:** [phpinfo manual](https://www.php.net/manual/en/function.phpinfo.php)