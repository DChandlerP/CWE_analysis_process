Here is the triage guide designed for your Junior Researcher.

***

# Leakage of information in logger message Triage Guide

## 1. Vulnerability 101
**What is this?**
This vulnerability occurs when an application writes sensitive data—such as passwords, API keys, session tokens, or Personally Identifiable Information (PII)—directly into log files.

**Why is it dangerous?**
Think of logs as the "diary" of the application. While databases are usually heavily encrypted and guarded, log files are often stored in plain text, aggregated into third-party monitoring tools (like Splunk, Datadog, or ELK), and accessible to a wide range of developers and system administrators.

If an attacker gains access to the logging system (or if a developer casually scrolls through logs), they can harvest these credentials to take over user accounts or escalate privileges within the system.

**Severity Note:** While Cycode flags this as **Info** by default (due to the difficulty of distinguishing between a sensitive "token" and a harmless "parser token"), a confirmed instance of credential logging effectively becomes a **High** or **Critical** vulnerability.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, look at the **file path** and **file type**. We need to determine if this code actually runs in an environment where real data is at risk.

Use this checklist to categorize the finding:

*   **[ ] Production Code (High Priority)**
    *   **Locations:** `src/`, `lib/`, `app/`, `controllers/`, `services/`.
    *   **Verdict:** If this code runs on the live server, any logged data is real user data or real secrets. **Proceed to Triage Logic immediately.**

*   **[ ] CI/CD Pipeline Scripts (Medium-High Priority)**
    *   **Locations:** `.github/workflows/`, `Jenkinsfile`, `.gitlab-ci.yml`, `deploy/`.
    *   **Verdict:** If a deployment script prints environment variables for debugging (e.g., `echo $AWS_SECRET_KEY`), the secret appears in the build logs. This is a valid finding.

*   **[ ] Test/Training Data (False Positive Candidate)**
    *   **Locations:** `tests/`, `spec/`, `fixtures/`, `mock/`, `examples/`.
    *   **Verdict:**
        *   If the code logs a hardcoded string like `"test_password_123"`, it is likely a **False Positive** (Safe).
        *   *Exception:* If the test code imports a *real* production secret and logs it, it is a valid finding.

## 3. Step-by-Step Triage Logic
Follow these steps to prove the vulnerability exists.

1.  **Identify the Variable:** Look at the line of code flagged.
    *   *Example:* `logger.info("User login failed for: " + password);`
    *   Identify the variable being printed (e.g., `password`).

2.  **Analyze the Variable Name:** Does the variable name imply sensitivity?
    *   **High Risk:** `password`, `secret`, `key`, `token`, `auth`, `ssn`, `credit_card`.
    *   **Ambiguous (Requires Investigation):** `data`, `payload`, `context`, `user_obj`, `request`.
    *   **Low Risk:** `color`, `width`, `status`, `parser_token`, `guid`.

3.  **Trace the Source (Data Flow Analysis):**
    *   Go backwards from the log statement. Where is this data coming from?
    *   Is it coming directly from an HTTP Request Body? (Likely sensitive).
    *   Is it coming from a database query for a user profile? (Likely contains PII).
    *   Is it a configuration object? (Likely contains keys).

4.  **Check for Sanitization/Redaction:**
    *   Look for functions wrapping the variable before logging.
    *   *Safe Example:* `logger.info("User login failed", safeLogger.sanitize(userRequest));`
    *   *Safe Example:* `logger.info("Token: " + token[-4:]);` (Only logging the last 4 chars).

5.  **Check the Log Level:**
    *   Is this `logger.debug()` or `logger.info()`?
    *   While `debug` logs are often turned off in production, many organizations accidentally leave them on, or enable them during incidents. Treat `debug` logs containing credentials as valid findings, though perhaps slightly lower priority than `info` or `error` logs.

**Decision Matrix:**
*   If the data is sensitive AND enters the log without redaction -> **True Positive.**
*   If the data is harmless (e.g., a parsing token) -> **False Positive.**
*   If the code is purely for local testing with mock data -> **False Positive (Won't Fix).**

## 4. Remediation Advice
When communicating with developers, provide specific guidance on how to fix the code without losing debug capabilities.

**Option A: Remove the Log (Best)**
If the data isn't necessary for debugging, simply remove the logging statement.

**Option B: Redaction / Masking (Standard)**
Replace the sensitive value with asterisks or a hash.

*   *Vulnerable:*
    ```python
    logger.info(f"Processing payment for card: {credit_card_number}")
    ```
*   *Secure:*
    ```python
    # Log only the last 4 digits
    masked_card = f"****-****-****-{credit_card_number[-4:]}"
    logger.info(f"Processing payment for card: {masked_card}")
    ```

**Option C: Object Filtering (Advanced)**
If logging a whole object (like a User object), ensure the `toString()` method or a specialized serializer excludes sensitive fields.

## 5. References
*   **CWE-532:** Insertion of Sensitive Information into Log File
    *   [https://cwe.mitre.org/data/definitions/532.html](https://cwe.mitre.org/data/definitions/532.html)
*   **OWASP Logging Cheat Sheet:**
    *   [https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude)