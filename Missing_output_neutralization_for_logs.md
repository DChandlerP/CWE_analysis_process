Here is the triage process document tailored for the "Missing output neutralization for logs" policy.

***

# Missing output neutralization for logs Triage Guide

## 1. Vulnerability 101
**What is it?**
"Missing output neutralization for logs" (often called Log Injection) occurs when an application takes untrusted data—like a user's input, HTTP headers, or API parameters—and writes it directly into a log file without "cleaning" it first.

**Why is it dangerous?**
If an attacker can control what gets written to your logs, they can exploit the fact that logs are usually line-based (text files separated by newlines).
*   **Log Forging:** An attacker can insert newline characters (`\n` or `\r`) followed by fake log entries. For example, they could inject a line saying `[INFO] Admin user logged in successfully`, allowing them to cover their tracks or frame someone else.
*   **Log Corruption:** Injecting binary data or malformed characters can crash log viewing tools or break SIEM (Security Information and Event Management) parsers.
*   **XSS:** If your logs are viewed via a web dashboard, injecting HTML/JavaScript scripts into the logs could attack the administrator viewing them.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, we must determine if the file in question actually presents a risk to the organization. SAST scanners often flag *any* print statement or logging function, regardless of where it lives.

**Use this checklist to categorize the finding:**

*   **[ ] Production Code (High Priority)**
    *   Files located in `src/`, `lib/`, `controllers/`, or `api/`.
    *   Code that runs on the actual server or application handling real user traffic.
    *   *Action:* Proceed immediately to Step 3.

*   **[ ] CI/CD Pipeline Scripts (Review Required)**
    *   Shell scripts, Python automation, or Makefiles used during the build process.
    *   *Risk:* Low to Medium. While log injection here is harder to exploit, if an attacker can poison the build logs (e.g., via a Pull Request title), they might hide malicious build steps.
    *   *Action:* Triage if the input comes from an external source (like a git commit message). Otherwise, mark as Low Priority.

*   **[ ] Test/Training Data (False Positive)**
    *   Files located in `tests/`, `spec/`, `__mocks__/`, or `fixtures/`.
    *   Code meant to seed databases, train chatbots, or validate logic.
    *   *Reasoning:* These files run in isolated environments with controlled data. They are not exposed to external attackers.
    *   *Action:* **Mark as False Positive / Won't Fix.**

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow these steps to verify validity:

1.  **Identify the Source (The Input)**
    *   Look at the variable being logged. Trace it backward.
    *   Does it come from an external source? (e.g., `req.body`, `$_GET`, `args[]`, database results from user columns).
    *   *If the data is hardcoded or comes from a trusted internal config:* **False Positive.**
    *   *If the data comes from a user/external system:* **Proceed.**

2.  **Identify the Sink (The Log)**
    *   Where is the data being written?
    *   Common sinks: `System.out.println`, `console.log`, `logger.info()`, `logging.debug()`.
    *   *Note:* `console.log` in client-side JavaScript (Frontend) is usually considered "Info Disclosure" rather than Log Injection, as it runs in the user's browser, not the server logs. However, if those logs are shipped to a remote server, it is a valid finding.

3.  **Check for Sanitization or Structured Logging**
    *   **The Sanitization Check:** Is there code that explicitly removes `\n` (newline) and `\r` (carriage return) characters before logging?
    *   **The Structured Logging Check (Crucial):** Is the application using a JSON logger (e.g., Log4j 2 with JSON layout, Bunyan, Zap)?
        *   *If yes:* JSON loggers automatically treat the input as a data field, escaping dangerous characters. This neutralizes the vulnerability. **False Positive (Mitigated).**
    *   **The String Concatenation Check:** Is the code doing something like `log.info("User input: " + userInput)`?
        *   *If yes:* This is likely **Vulnerable.**

4.  **Verdict Determination**
    *   **True Positive:** Untrusted input + String concatenation logging + No CRLF removal.
    *   **False Positive:** Input is trusted/internal OR Logging is structured (JSON) OR Logs are strictly local/client-side and never aggregated.

## 4. Remediation Advice
If the finding is a **True Positive**, advise the developer to use one of the following fixes:

**Option A: Use Structured Logging (Recommended)**
Instead of concatenating strings, pass the data as a structured object/parameter. The logging library handles the escaping.
*   *Vulnerable:* `logger.info("Login failed for user: " + username);`
*   *Secure:* `logger.info("Login failed", { user: username });`

**Option B: Sanitize the Input**
If structured logging isn't possible, manually remove or encode CRLF characters.
*   *Java Example:* `String safeLog = ESAPI.encoder().encodeForHTML(userInput);`
*   *Generic Example:* Replace `\n` and `\r` with `_` (underscores) or `[newline]`.

## 5. References
*   **CWE-117:** [Improper Output Neutralization for Logs](https://cwe.mitre.org/data/definitions/117.html)
*   **OWASP:** [Log Injection](https://owasp.org/www-community/attacks/Log_Injection)
*   **CAPEC-93:** [Log Injection (Attack Pattern)](https://capec.mitre.org/data/definitions/93.html)