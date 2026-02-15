Here is the triage guide as requested. Remember, as we review these findings, our goal is to distinguish between sloppy debugging practices and actual security risks that compromise user data.

***

# Leakage of sensitive information in logger message Triage Guide

## 1. Vulnerability 101
**What is this?**
Developers often use logging statements (like `print()`, `console.log()`, or `logger.info()`) to debug their code or track the flow of an application. This vulnerability occurs when a developer instructs the application to write sensitive data—such as passwords, API keys, session tokens, or Personally Identifiable Information (PII)—directly into these logs.

**Why is it dangerous?**
While application databases are usually heavily encrypted and access-controlled, **logs are often treated with less security**.
*   Logs might be stored in plain text files on a server.
*   Logs are often shipped to third-party aggregation services (like Splunk, Datadog, or ELK stacks) where many developers have read access.
*   If an attacker gains access to the logging system (or a developer's workstation), they can harvest these credentials or user data without ever touching the production database.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, look at the **file path** and **file name**. Context determines the risk level.

Use this checklist to categorize the finding:

*   **Production Code (High Priority):**
    *   *Files:* Controllers, Services, API handlers, Authentication logic, Utilities.
    *   *Risk:* High. These logs will end up in production monitoring systems.
    *   *Action:* Triage immediately.

*   **CI/CD Pipeline Scripts (Medium Priority):**
    *   *Files:* `.github/workflows`, `Jenkinsfile`, setup scripts, deploy scripts.
    *   *Risk:* Supply Chain. If a script prints an environment variable like `AWS_SECRET_KEY` during a build, that secret is exposed in the build logs, which are often visible to all developers.
    *   *Action:* Verify if the logged variable contains a secret.

*   **Test/Training Data (Low Priority / False Positive):**
    *   *Files:* `tests/`, `spec/`, `fixtures/`, `mock_data/`, or machine learning datasets.
    *   *Context:* Test files often use hardcoded, fake credentials (e.g., `password="123456"`) to test login functions.
    *   *Risk:* Negligible, unless the developer has hardcoded *real* production credentials into a test file (which is a separate "Hardcoded Secret" vulnerability).
    *   *Action:* Mark as **False Positive** if the data is clearly mock data.

## 3. Step-by-Step Triage Logic
Follow these steps to determine if the code is actually vulnerable:

1.  **Identify the Variable:** Look at the logging statement identified by the scanner.
    *   *Example:* `logger.info("User login failed: " + userRequest);`
    *   *Target:* We are investigating the `userRequest` variable.

2.  **Trace the Source (Data Flow Analysis):** where does this variable come from?
    *   Is it an object containing the entire HTTP request body? (High risk: likely contains passwords/tokens).
    *   Is it a specific variable named `password`, `token`, `ssn`, or `credit_card`? (High risk).
    *   Is it a variable named `id`, `status`, or `timestamp`? (Low risk).

3.  **Check for "Object Dumping":**
    *   Developers often verify data by printing an entire object (e.g., `JSON.stringify(userObject)`).
    *   Even if the variable is named `user`, inspect the class definition. Does the `user` object contain a `password` hash or `authToken` field? If the logger prints the *whole* object, the secret is leaked.

4.  **Look for Sanitization:**
    *   Does the code pass the data through a masking function before logging?
    *   *Safe:* `logger.info("User login failed", mask(userRequest));`
    *   *Unsafe:* `logger.info("User login failed", userRequest);`

5.  **Verify the Data Type:**
    *   If the variable is a system exception or error stack trace, does that stack trace include the values of parameters? (Some frameworks dump parameter values on crash).

**Decision Criteria:**
*   **True Positive:** The code logs a variable that definitely or likely contains PII, credentials, or tokens without masking.
*   **False Positive:** The code logs a variable with a suspicious name (like `accessToken`) but context shows it is a boolean, a meaningless ID, or it is inside a test file using mock data.

## 4. Remediation Advice
When communicating with the developer, suggest these fixes:

1.  **Remove the Log:** The best fix is to simply delete the logging statement if it was left over from debugging.
2.  **Log Identifiers, Not Data:** Instead of logging the data causing the error, log the ID associated with it.
    *   *Bad:* `logger.error("Failed to process payment for card: " + creditCardNumber)`
    *   *Good:* `logger.error("Failed to process payment for transaction ID: " + transactionId)`
3.  **Mask/Redact:** If the log is necessary, strictly whitelist safe fields or use a masking function.
    *   *Example:* Replace the sensitive string with `********` or only log the last 4 characters.
4.  **Use Structured Logging Filters:** Configure the logging framework (e.g., Log4j, Winston) to globally redact specific keys like `password` or `token` automatically.

## 5. References
*   **CWE-532:** Insertion of Sensitive Information into Log File
*   **OWASP Top 10 (A09:2021):** Security Logging and Monitoring Failures
*   **OWASP Cheat Sheet:** [Logging Vocabulary Cheat Sheet - Data Privacy](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Vocabulary_Cheat_Sheet.html)