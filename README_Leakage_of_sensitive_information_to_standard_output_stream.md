Here is the triage guide. As your mentor, I want you to remember that SAST tools are excellent at pattern matching but terrible at understanding *intent*. This guide is designed to help you bridge that gap.

***

# Leakage of sensitive information to standard output stream Triage Guide

## 1. Vulnerability 101
**What is it?**
This vulnerability occurs when an application explicitly writes sensitive data (such as passwords, API keys, session tokens, or PII) to the standard output (`stdout`) or standard error (`stderr`) streams. In code, this looks like `System.out.println()`, `console.log()`, `fmt.Println()`, or `print()`.

**Why is it dangerous?**
While printing to the console is standard practice during local debugging, in a production environment, these streams are usually captured by log aggregation systems (like Splunk, ELK, or Datadog).

If sensitive data is printed:
1.  **Persistence:** Secrets are stored in plain text in log files, potentially forever.
2.  **Access Control:** Many developers and support staff have access to logs, but they should *not* have access to production secrets or user PII.
3.  **Leakage:** If an attacker gains read access to the server or the logging dashboard, they can harvest valid credentials.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, look at the **file path** and **file type**. SAST tools often flag harmless test data. Use this checklist to categorize the risk:

*   **Production Code (High Priority)**
    *   [ ] Does the file live in `src/`, `lib/`, `app/`, or `pkg/`?
    *   [ ] Is this code deployed to a server or distributed to end-users?
    *   *Verdict:* If checked, proceed to Step 3 immediately.

*   **CI/CD Pipeline Scripts (Medium-High Priority)**
    *   [ ] Is the file a shell script (`.sh`), Makefile, or workflow definition (`.github/workflows`, `.gitlab-ci.yml`)?
    *   *Risk:* If a script prints an environment variable (e.g., `echo $AWS_KEY`), that secret will appear in the build logs. Build logs are often visible to the entire engineering organization or, in open-source projects, the public.
    *   *Verdict:* Treat as real. Verify if the variable being echoed is actually a secret.

*   **Test/Training Data (Likely False Positive)**
    *   [ ] Does the path contain `test/`, `spec/`, `mock/`, or `fixtures/`?
    *   [ ] Is the code asserting that a value was printed? (e.g., `assert(log.contains("password"))`)?
    *   *Verdict:* Usually Safe. We expect test files to print mock "secrets" (like "123456"). Mark as **False Positive** unless the test is printing *real* production credentials loaded from the environment.

## 3. Step-by-Step Triage Logic
If the context indicates this is production code or a pipeline script, follow these logical steps to verify the finding.

1.  **Identify the Sink:** Locate the highlighted line of code. Is it actually printing to output?
    *   *Examples:* `print(x)`, `logger.info(x)`, `fmt.Printf(x)`.
    *   *Note:* If the code is logging to a secure, encrypted audit trail specifically designed for sensitive events, this might be intentional (but still risky).

2.  **Trace the Variable (The Source):** Look at the variable being printed. trace it back to its origin.
    *   *Scenario A:* `print("Starting application...")` -> **False Positive**. The data is static and generic.
    *   *Scenario B:* `print(e.getMessage())` -> **Needs Review**. Generic error messages are usually fine, but ensure the exception doesn't contain connection strings or query parameters.
    *   *Scenario C:* `print(user.password)` or `echo $API_TOKEN` -> **True Positive**.

3.  **Check for Sanitization/Redaction:**
    *   Does the code explicitly mask the data before printing?
    *   *Example:* `print("Token: " + token[-4:])` (Printing only the last 4 characters).
    *   *Verdict:* If masked, it is likely **Safe/Mitigated**.

4.  **Assess Data Sensitivity:**
    *   Is the data *truly* sensitive?
    *   *Internal IDs (UUIDs):* Generally Low risk (often informational).
    *   *Hashes:* Medium risk (can be cracked).
    *   *Credentials/PII:* Critical risk.

## 4. Remediation Advice
If you confirm the code is vulnerable, advise the developer to take one of the following actions:

**1. Remove the Statement (Best for Debug Code)**
If the `print` statement was left over from a debugging session, simply delete it.
```python
# VULNERABLE
print(f"Debug: User password is {password}") 

# FIX
# (Delete the line entirely)
```

**2. Use a Logging Framework with Levels**
Replace standard output prints with a proper logging library that can be configured to ignore DEBUG levels in production.
```java
// VULNERABLE
System.out.println("User token: " + token);

// FIX
Logger logger = LoggerFactory.getLogger(MyClass.class);
logger.debug("User token: {}", token); // Ensure DEBUG level is disabled in Prod
```

**3. Redact Sensitive Data**
If you must log the object structure, mask the sensitive fields.
```javascript
// VULNERABLE
console.log(userData); 

// FIX
const safeLog = { ...userData, password: "***REDACTED***" };
console.log(safeLog);
```

## 5. References
*   **CWE-532:** [Insertion of Sensitive Information into Log File](https://cwe.mitre.org/data/definitions/532.html)
*   **OWASP Cheat Sheet:** [Logging and Monitoring - Data to Exclude](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Vocabulary_Cheat_Sheet.html#data-to-exclude)
*   **CWE-209:** [Generation of Error Message Containing Sensitive Information](https://cwe.mitre.org/data/definitions/209.html)