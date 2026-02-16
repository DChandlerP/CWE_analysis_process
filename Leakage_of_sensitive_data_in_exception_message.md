Here is the triage guide for the "Leakage of sensitive data in exception message" policy.

***

# Leakage of sensitive data in exception message Triage Guide

## 1. Vulnerability 101
**What is this?**
This vulnerability occurs when an application catches an error or encounters an invalid state, and then constructs an Exception message that includes sensitive information.

**Why is it dangerous?**
When an Exception is thrown, the message string is often written to:
1.  **System Logs:** Logs are frequently aggregated in third-party tools (like Splunk or Datadog) or stored in plain text. If a developer logs `throw new Exception("Login failed for password: " + userPassword)`, that password is now permanently recorded in the logs.
2.  **User Interface:** In some configurations (especially "Debug" modes), the exception message and stack trace are displayed directly to the end-user in the web browser.

**The Risk:**
If an attacker triggers this error, they can read the logs (if they have access) or the screen to harvest PII, database connection strings, authentication tokens, or internal system paths.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, look at the **file path** and **file name**. Context changes the risk level significantly. Use this checklist:

*   **[ ] Production Code (Backend/API/Auth)**
    *   *Location:* `src/main`, `app/controllers`, `lib/auth`, etc.
    *   *Verdict:* **High Priority.** If this code runs on live servers, the data leakage is real.
*   **[ ] Client-Side Code (Mobile/Web)**
    *   *Location:* `src/client`, `app/ui`, Android/iOS directories.
    *   *Verdict:* **Medium Priority.** While the log stays on the user's device (console), it might expose internal logic or API keys embedded in the app to a malicious user inspecting their own traffic.
*   **[ ] CI/CD & DevOps Scripts**
    *   *Location:* `.github/workflows`, `jenkins`, `terraform`, `scripts/deploy`.
    *   *Verdict:* **Review Carefully.** If a deployment script throws an exception containing an AWS Key or Deployment Token, and that log is visible in the CI/CD console, it is a supply chain risk.
*   **[ ] Test Code & Fixtures**
    *   *Location:* `src/test`, `tests/`, `spec/`, `__mocks__`.
    *   *Verdict:* **False Positive (Usually).** Tests often deliberately trigger exceptions with dummy data (e.g., `throw new Error("mock-password")`) to verify error handling. Unless the test uses *real* production secrets (which is a separate issue), you can usually mark this as "Won't Fix" or "Not Exploitable."

## 3. Step-by-Step Triage Logic
Follow these steps to determine if the finding is a true positive.

1.  **Identify the "Tainted" Variable**
    *   Look at the line flagged by the scanner.
    *   Example: `throw new RuntimeException("Invalid token: " + accessToken);`
    *   Identify the variable being concatenated (here: `accessToken`).

2.  **Verify Sensitivity (The "Is it Secret?" Test)**
    *   Trace the variable backward. What data does it hold?
    *   **True Positive:** Passwords, API keys, Session IDs, Credit Card numbers, SSNs, PII (Email, Phone).
    *   **False Positive:** IDs (e.g., `userId`, `productId`), specific error codes, generic usernames, or non-sensitive configuration values.
    *   *Note:* Leaking a User ID is often acceptable for debugging; leaking a Session ID is not.

3.  **Trace the Sink (Where does the Exception go?)**
    *   Does the code catch this exception and log it?
    *   Does the framework automatically bubble this exception up to a global error handler?
    *   *Crucial Check:* Look for a global exception handler. Does it sanitize messages before logging? (e.g., does it hash the output or redact patterns looking like credit cards?) If yes, the risk is mitigated (Severity: Low/Info).

4.  **Check for existing Redaction**
    *   Look at the line itself. Is the developer already masking the data?
    *   *Safe:* `throw new Exception("Invalid credit card ending in " + ccNumber.substring(12));`
    *   *Unsafe:* `throw new Exception("Invalid credit card: " + ccNumber);`

5.  **Determine the Verdict**
    *   **True Positive:** The variable contains sensitive data, it is concatenated into the exception string, and there is no evidence of automatic redaction in the logging layer.
    *   **False Positive:** The variable is not sensitive (e.g., a file name or a boolean flag) OR the code is clearly a unit test using mock data.

## 4. Remediation Advice
When communicating with developers, provide specific, actionable advice.

**The Golden Rule:** Never include the *value* of a sensitive variable in an exception message or log.

**Recommended Fixes:**

1.  **Log the Event, Not the Data:**
    Instead of logging the secret, log the *fact* that an error occurred with that secret type.
    *   *Bad:* `throw new Exception("Bad API Key: " + apiKey);`
    *   *Good:* `throw new Exception("Invalid API Key provided.");`

2.  **Use Context Identifiers:**
    If you need to debug specific requests, use a safe correlation ID or a non-sensitive identifier.
    *   *Good:* `throw new Exception("Payment failed for Transaction ID: " + transactionId);`

3.  **Redaction/Masking:**
    If you must log part of the data for identification, strictly mask it.
    *   *Good:* `throw new Exception("Login failed for user: " + email);` (Acceptable in some contexts, but ensure PII logs are protected).
    *   *Better:* `throw new Exception("Login failed for user ID: " + user.getNonSensitiveId());`

## 5. References
*   **CWE-209:** Generation of Error Message Containing Sensitive Information
    *   [Link to CWE-209](https://cwe.mitre.org/data/definitions/209.html)
*   **CWE-532:** Insertion of Sensitive Information into Log File
    *   [Link to CWE-532](https://cwe.mitre.org/data/definitions/532.html)
*   **OWASP Cheat Sheet:** Logging and Monitoring
    *   [OWASP Logging Guide](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Vocabulary_Cheat_Sheet.html)