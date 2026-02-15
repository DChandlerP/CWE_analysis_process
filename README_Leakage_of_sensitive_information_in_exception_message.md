Hello. As a Senior Researcher, I’m glad you are looking to understand the "why" behind this alert, not just the "how to fix it."

Information leaks in exceptions are subtle. They rarely let a hacker take over a system immediately, but they are the breadcrumbs that lead to a major breach. A hacker uses these errors to map our internal architecture.

Below is the standard operating procedure (SOP) for triaging this specific Cycode policy.

***

# Leakage of sensitive information in exception message Triage Guide

## 1. Vulnerability 101
**What is this?**
This vulnerability occurs when an application encounters an error (an exception) and reveals too much detail about that error to the user or an insecure log. Instead of showing a polite "Something went wrong" page, the application outputs the raw "Stack Trace" or specific system error messages.

**Why is it dangerous?**
Think of this as "giving the attacker a blueprint."
1.  **Reconnaissance:** It reveals file paths, installed library versions, and database structure (SQL syntax errors).
2.  **Data Leakage:** Sometimes, the exception message includes the specific data that caused the crash—which could be a password, an API key, or PII (Personal Identifiable Information).

**Severity Note:** While Cycode defaults this to **Low**, if the exception leaks a hardcoded secret or a user's session token, you should manually upgrade the severity to **High**.

## 2. Context Evaluation (The "Is it Real?" Check)
Before analyzing the code logic, determine where the file lives. Context dictates risk. Use this checklist:

*   **Production Code (Web/API/Backend):** \[ **High Priority** ]
    *   *Look for:* Controllers, API Handlers, Service layers, Middleware.
    *   *Risk:* Real users (and attackers) trigger these errors. If the output goes to the HTTP response, it is a True Positive.
*   **CI/CD Pipeline Scripts:** \[ **Medium Priority - Supply Chain Risk** ]
    *   *Look for:* `.github/workflows`, `Jenkinsfile`, deployment scripts.
    *   *Risk:* If a deployment script fails and prints environment variables (secrets) to the build logs, this is a valid finding.
*   **Test/Training Data:** \[ **Low Priority / False Positive** ]
    *   *Look for:* `src/test/`, `_test.py`, `fixtures/`, `mock_data/`.
    *   *Risk:* Tests often intentionally provoke exceptions to ensure the system handles them. Unless the test logs real production secrets (which it shouldn't have anyway), mark as **False Positive** (Won't Fix).
*   **CLI Tools / Internal Scripts:** \[ **Low Priority** ]
    *   *Look for:* Admin migration scripts or local dev tools.
    *   *Risk:* If the tool is only run by a trusted admin on a secure machine, seeing a stack trace is actually helpful for debugging. Usually **Accepted Risk**.

## 3. Step-by-Step Triage Logic
Follow this logical flow to verify the finding.

1.  **Identify the Exception Object:**
    *   Locate the `catch` block (or `except` block).
    *   Identify the variable holding the exception (usually `e`, `ex`, or `error`).

2.  **Identify the Sink (Where does it go?):**
    *   **HTTP Response (Critical):** Is the exception message passed directly to the user?
        *   *Example:* `return new ResponseEntity(e.getMessage(), HttpStatus.INTERNAL_SERVER_ERROR);`
        *   *Verdict:* **True Positive.**
    *   **Standard Output/Console (Context Dependent):**
        *   *Example:* `System.out.println(e.printStackTrace());`
        *   *Verdict:* If this is a server application, this log might be aggregated into a viewing platform (like Splunk or Datadog) that too many people have access to. Generally treated as a **True Positive (Weak)** or Code Smell.
    *   **Secure Logger (Safe):**
        *   *Example:* `logger.error("Error processing request", e);`
        *   *Verdict:* If the logger is configured correctly (logs stored securely, not returned to user), this is standard practice. Mark as **False Positive** (unless the exception contains PII).

3.  **Analyze the Data Content:**
    *   Look at what is inside the exception.
    *   Does the code manually append sensitive variables to the error message?
        *   *Vulnerable:* `throw new Exception("Login failed for password: " + password);`
    *   Is it a database exception? (SQL exceptions often leak table names).

4.  **Determine Reachability:**
    *   Can an external user trigger this path?
    *   If the code is in a `private` utility method only used by a trusted internal process, the risk is lower.

## 4. Remediation Advice
When communicating with developers, avoid simply saying "don't do this." Give them the architectural pattern.

**The Golden Rule:**
Never show raw exception data to the end-user.

**Recommended Fix:**
1.  **Catch the Exception:** Intercept the error.
2.  **Log it Internally:** Write the stack trace to a secure, server-side log file for developers to review.
3.  **Sanitize the Output:** Return a generic error message to the user.

**Code Example (Java/Spring):**

*Vulnerable Code:*
```java
catch (SQLException e) {
    // BAD: Returning the raw SQL error to the user
    return new ResponseEntity("Database error: " + e.getMessage(), HttpStatus.INTERNAL_SERVER_ERROR);
}
```

*Secure Code:*
```java
catch (SQLException e) {
    // GOOD: Log the specific error internally with a correlation ID
    String errorId = UUID.randomUUID().toString();
    logger.error("Error ID: " + errorId + " - Exception: ", e);
    
    // GOOD: Show the user a generic message and the ID for support
    return new ResponseEntity("An internal error occurred. Ref: " + errorId, HttpStatus.INTERNAL_SERVER_ERROR);
}
```

## 5. References
*   **CWE-209:** Generation of Error Message Containing Sensitive Information
*   **CWE-200:** Exposure of Sensitive Information to an Unauthorized Actor
*   **OWASP Proactive Controls:** C10: Handle All Errors and Exceptions (Ensure error messages do not leak data).