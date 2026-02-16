Here is the triage guide for the **Possible CLRF injection detected** policy.

*Note: While the policy name provided is "CLRF", the industry standard acronym is **CRLF** (Carriage Return Line Feed). I will use the standard terminology in the explanations below.*

***

# Possible CLRF injection detected Triage Guide

## 1. Vulnerability 101
**What is it?**
CRLF stands for **C**arriage **R**eturn (`\r`, ASCII 13) and **L**ine **F**eed (`\n`, ASCII 10). These invisible characters tell a computer: "End this line and start a new one."

CRLF Injection occurs when an attacker manages to insert these characters into an input field (like a URL parameter or a form field) that your application then blindly writes to a system log or an HTTP response header.

**Why is it dangerous?**
It allows an attacker to "break out" of the intended data structure.
1.  **Log Forging (Common):** If an attacker inputs `UserLogin: Success\n[ADMIN] UserRoot logged in`, they can fake log entries. This blinds security teams and ruins audit trails.
2.  **HTTP Response Splitting (Critical):** If the input goes into an HTTP Header, the attacker can use a CRLF to end the headers and inject their own malicious HTML content or redirect users to phishing sites.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, look at the **file path** and **component usage**. SAST tools often flag string manipulation that isn't actually risky.

**Checklist:**

*   **[ ] Is this Production Code?** (Priority: **High**)
    *   Look for: Controllers, API endpoints, Logging utilities, or Middleware.
    *   *Action:* Proceed to Step 3 immediately.
*   **[ ] Is this CI/CD Pipeline Scripting?** (Priority: **Medium/Low**)
    *   Look for: `.sh`, `.py` scripts used in GitHub Actions or Jenkins.
    *   *Action:* Check if the script processes untrusted external input (like PR titles) and prints them to build logs. If yes, it's a valid but lower-severity log injection risk.
*   **[ ] Is this Test or Training Data?** (Priority: **Lowest/Ignore**)
    *   Look for: `src/test/`, `fixtures/`, `mock_data`, `chatbot_training.json`.
    *   *Action:* Often **False Positive**. If the code is simply asserting that a CRLF character exists, or if the "injection" is hardcoded into a unit test to verify a fix, you can mark this as "Won't Fix" or "False Positive."

## 3. Step-by-Step Triage Logic
If the file is Production Code, follow these steps to verify exploitability.

1.  **Identify the Source (The Input)**
    *   Trace the variable flagged by Cycode backwards.
    *   Does it come from an untrusted source? (e.g., `request.getParameter()`, API payloads, Database results populated by users).
    *   *If the string is hardcoded or generated internally by the system (e.g., a timestamp), it is **False Positive**.*

2.  **Identify the Sink (The Output)**
    *   Where is the data being written?
        *   **Logging Library** (e.g., `logger.info(input)`): This is **Log Forging**.
        *   **HTTP Headers** (e.g., `response.setHeader("X-Custom", input)`): This is **HTTP Response Splitting**.
    *   *If the data is simply being written to a database or parsed as JSON, this specific policy might be a False Positive (though other injection risks may apply).*

3.  **Check for Sanitization**
    *   Look at the code between the Source and the Sink.
    *   Is there logic that explicitly removes or encodes newlines?
        *   Example (Python): `input.replace('\n', '').replace('\r', '')`
        *   Example (Java): `StringUtils.normalizeSpace(input)`
    *   *If the input is sanitized before use, mark as **Fixed** or **Mitigated**.*

4.  **Evaluate Framework Protections**
    *   **For HTTP Headers:** Modern frameworks (Spring Boot newer versions, Flask, Django, Express) often throw an error automatically if you try to put a newline character into a header.
    *   *Research the specific framework version used in the `package.json` or `pom.xml`. If the framework prevents this natively, the risk is Mitigated.*

5.  **Determine Severity**
    *   **Log Injection:** Usually Medium/Low severity.
    *   **Header Injection:** High severity (can lead to XSS or Cache Poisoning).

## 4. Remediation Advice
The goal is to neutralize the special characters (`\r` and `\n`) before the data reaches the sink.

**Preferred Fix: Encoding or Replacement**
Do not trust the input. Strip the dangerous characters.

*   **Java Example:**
    ```java
    // Bad
    response.setHeader("Location", userSuppliedUrl);
    
    // Good (Strip CR and LF)
    String safeUrl = userSuppliedUrl.replaceAll("[\r\n]", "");
    response.setHeader("Location", safeUrl);
    ```

*   **Python Example:**
    ```python
    # Bad
    logging.info("User input: " + user_input)

    # Good
    safe_input = user_input.replace('\n', '_').replace('\r', '_')
    logging.info("User input: " + safe_input)
    ```

**Alternative:**
Use safe libraries or wrappers (like OWASP ESAPI) that handle output encoding automatically.

## 5. References
*   **OWASP Overview:** [OWASP HTTP Response Splitting](https://owasp.org/www-community/attacks/HTTP_Response_Splitting)
*   **CWE-93:** [Improper Neutralization of CRLF Sequences ('CRLF Injection')](https://cwe.mitre.org/data/definitions/93.html)
*   **CWE-117:** [Improper Output Neutralization for Logs](https://cwe.mitre.org/data/definitions/117.html)