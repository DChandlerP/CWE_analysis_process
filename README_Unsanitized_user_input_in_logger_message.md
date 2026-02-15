Here is the triage guide tailored to your requirements.

***

# Unsanitized user input in logger message Triage Guide

## 1. Vulnerability 101
**What is this?**
This vulnerability is commonly known as **Log Injection** or **Log Forging**. It occurs when an application takes data from an untrusted source (like a user's HTTP request) and writes it directly into a log file without cleaning it first.

**Why is it dangerous?**
Think of a log file as a timeline of truth for the application. If an attacker can write into this file, they can rewrite history.

The most common attack vector involves sending "Carriage Return" (`\r`) or "Line Feed" (`\n`) characters. If the logging system doesn't strip these out, the attacker can:
1.  **Fake Log Entries:** They can input data that creates a new line in the log file, making it look like a legitimate system event occurred (e.g., "User Admin logged in success").
2.  **Corrupt Logs:** They can render log files unreadable by automated parsers (SIEM tools).
3.  **Mask Attacks:** By flooding the logs or faking timestamps, they can hide evidence of malicious activity.

## 2. Context Evaluation (The "Is it Real?" Check)
Before you dive into the code, you need to determine where this file lives. We do not want to waste engineering time fixing vulnerability scanners running on test data.

**Use this checklist to categorize the file:**

*   **Production Code (Priority: Fix)**
    *   [ ] Is the file located in core source directories (e.g., `/src/main`, `/lib`, `/app`)?
    *   [ ] Is this code deployed to a live environment where it handles real user traffic?
    *   [ ] Is the logger recording security-critical events (login attempts, payment failures)?

*   **CI/CD Pipeline Scripts (Priority: Review)**
    *   [ ] Is the file a build script (e.g., `.github/workflows`, `Jenkinsfile`, `/scripts`)?
    *   *Note:* While lower risk, log injection here can mess up build logs or hide supply chain attacks. Review these, but prioritize production code first.

*   **Test/Training Data (Priority: False Positive / Won't Fix)**
    *   [ ] Is the file in a test directory (e.g., `/test`, `/spec`, `/__tests__`)?
    *   [ ] Is this a fixture or mock data file?
    *   [ ] Is this AI/Chatbot training data (e.g., `.json` or `.csv` datasets)?
    *   *Action:* If it falls here, mark as **False Positive** or **Won't Fix**. We often *intentionally* put bad data in tests to see if the app handles it.

## 3. Step-by-Step Triage Logic
If you have determined the code is **Production**, follow these logical steps to confirm the vulnerability.

1.  **Identify the Source:**
    *   Look at the variable being logged. Where does it come from?
    *   Is it direct user input (e.g., `req.getParameter("username")`, headers, cookies, API payloads)?
    *   *If the data originates from a hardcoded string or a trusted internal database ID, this is likely Not Vulnerable.*

2.  **Identify the Sink:**
    *   Look at the logging statement (e.g., `logger.info()`, `console.log()`, `System.out.println()`).
    *   Does the logging framework automatically handle sanitization? (Most modern frameworks like standard JSON loggers handle this, but plain text loggers usually do not).

3.  **Check for String Concatenation (The Red Flag):**
    *   Look for code like: `logger.info("Login failed for: " + userInput);`
    *   This is the most common pattern for Log Injection. It implies the raw string is being appended directly.

4.  **Check for Sanitization:**
    *   Trace the variable between the Source and the Sink.
    *   Is there a function call like `replace('\n', '_')` or an encoding function (e.g., `ESAPI.encoder().encodeForHTML()`)?
    *   *If the input is validated against a strict allow-list (e.g., "only alphanumeric characters allowed"), it is Not Vulnerable.*

5.  **Verdict:**
    *   **Vulnerable:** User input enters the logs via string concatenation or unparameterized methods with no character replacement.
    *   **Not Vulnerable:** Input is sanitized, validated strictly, or the logging configuration outputs JSON (where newlines are escaped automatically).

## 4. Remediation Advice
The goal is to ensure that user input is treated as data, not as log formatting instructions.

**Primary Fix: Allow-list Validation**
Ensure the input meets expected formats (e.g., email address regex, alphanumeric only) before logging it.

**Secondary Fix: Sanitization (Replace Newlines)**
If you must log raw input, strip out CRLF characters.
*   *Example logic:* `input.replaceAll("[\r\n]", "_")`

**Tertiary Fix: Safe Logging Practices**
Avoid string concatenation. Use parameterized logging (if supported by the language/framework) *and* ensure the logging configuration escapes newlines.
*   *Bad:* `log.info("User input: " + input);`
*   *Better:* `log.info("User input: {}", input);` (Check framework documentation to ensure `{}` handles escaping).

## 5. References
*   **CWE-117:** [Improper Output Neutralization for Logs](https://cwe.mitre.org/data/definitions/117.html)
*   **OWASP:** [Log Injection](https://owasp.org/www-community/attacks/Log_Injection)