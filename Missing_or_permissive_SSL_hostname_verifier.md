Here is the triage guide for the "Missing or permissive SSL hostname verifier" policy, structured as requested.

***

# Missing or permissive SSL hostname verifier Triage Guide

## 1. Vulnerability 101
When an application connects to a server over HTTPS (SSL/TLS), two checks usually happen to ensure the connection is secure:
1.  **Certificate Validity:** Is the certificate signed by a trusted authority?
2.  **Hostname Verification:** Does the name on the certificate match the server we are trying to reach?

This vulnerability occurs when the code explicitly tells the application to skip step #2 (Hostname Verification).

**Why is it dangerous?**
Imagine you ask a courier to deliver a package to "John Smith." The courier meets a person who shows a valid ID card, but the name on the ID says "Eve Evil." If you disabled hostname verification, the courier hands the package to Eve simply because she has *a* valid ID, even though it’s not *John’s* ID.

In technical terms, disabling this allows a Man-in-the-Middle (MitM) attacker to intercept encrypted traffic. The attacker can present a valid certificate for a domain they own (e.g., `attacker.com`), and your application will accept it, believing it is talking to the intended target.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, determine the environment where the file exists. Developers often disable verification for valid testing reasons, but these configurations must never leak into production.

Use this checklist to categorize the finding:

*   **Production Code:** (Priority: **Critical/High**)
    *   Does this file handle real user data, payment processing, or external API calls?
    *   Is this a library used by other production services?
    *   *Verdict:* If yes, this is a true positive that needs immediate remediation.
*   **CI/CD Pipeline Scripts:** (Priority: **Medium/High**)
    *   Is this a script (e.g., Python, Bash) used to download dependencies or deploy artifacts?
    *   *Risk:* If an attacker MitMs the build server, they can inject malicious code into your software supply chain.
    *   *Verdict:* Treat as a valid finding unless the download source is strictly internal and trusted *and* the network is isolated (rare).
*   **Test/Training Data:** (Priority: **Low/Informational**)
    *   Is the file inside a `/test/`, `/spec/`, or `/fixtures/` directory?
    *   Is the code connecting to `localhost` or a mock server for unit testing?
    *   Is this a scraper gathering public, non-sensitive data for chatbot training (where data integrity is less critical than speed)?
    *   *Verdict:* Often a **False Positive** or "Won't Fix." Developers frequently disable SSL checks to test against local servers with self-signed certificates.

## 3. Step-by-Step Triage Logic
Follow these steps to verify if the code is actually vulnerable:

1.  **Identify the Verification Bypass Method**
    Look for specific keywords or classes known to bypass checks. Common patterns include:
    *   **Java:** `NoopHostnameVerifier`, `ALLOW_ALL_HOSTNAME_VERIFIER`, or returning `true` in a custom `HostnameVerifier` interface.
    *   **Python:** `verify=False` (Requests library) or `check_hostname = False` (ssl module).
    *   **Go:** `InsecureSkipVerify: true`.
    *   **Node.js:** `rejectUnauthorized: false`.

2.  **Check the Connection Target (The "Sink")**
    Trace where the HTTP client is being initialized.
    *   **Is the URL hardcoded to an internal IP or Localhost?** (e.g., `https://127.0.0.1`). If so, the risk is mitigated because MitM attacks on the loopback interface are difficult. However, this is still bad practice.
    *   **Is the URL dynamic?** If the client connects to a variable endpoint (e.g., `client.get(user_provided_url)`), the risk is critical.

3.  **Check for "Trust Managers" (Java/Android specifics)**
    Sometimes developers disable hostname verification *and* certificate validation simultaneously. Look nearby for a custom `X509TrustManager` that implements empty `checkClientTrusted` or `checkServerTrusted` methods. If both are disabled, the connection is completely insecure (plaintext equivalent).

4.  **Verify Compensating Controls**
    *   **Certificate Pinning:** Is the application pinning the public key or certificate hash of the server? If pinning is correctly implemented, it acts as a failsafe even if hostname verification is disabled (because the attacker cannot spoof the specific pinned hash).
    *   *Note:* Even with pinning, disabling hostname verification is considered a bad practice and should be flagged.

## 4. Remediation Advice
The fix is almost always to remove the configuration that disables the check. The default behavior of modern HTTP libraries is secure.

**General Recommendation:**
"Ensure that SSL/TLS connections perform strict hostname verification. Do not accept certificates issued for a different domain than the one being connected to."

**Language-Specific Fixes:**

*   **Java:**
    *   *Vulnerable:* `setHostnameVerifier(NoopHostnameVerifier.INSTANCE)`
    *   *Fix:* Remove the line or use `setHostnameVerifier(new DefaultHostnameVerifier())`.
*   **Python (Requests):**
    *   *Vulnerable:* `requests.get(url, verify=False)`
    *   *Fix:* `requests.get(url, verify=True)` (or simply remove the `verify` argument).
*   **Go:**
    *   *Vulnerable:* `&tls.Config{InsecureSkipVerify: true}`
    *   *Fix:* Set `InsecureSkipVerify: false` or remove the line.

**What if they are using Self-Signed Certificates?**
Developers often disable verification because they are using self-signed certs in development.
*   *Correct Fix:* Do not disable verification. Instead, add the self-signed CA certificate to the application's trust store so validation succeeds legitimately.

## 5. References
*   **CWE-297:** [Improper Validation of Certificate with Hostname Mismatch](https://cwe.mitre.org/data/definitions/297.html)
*   **OWASP Testing Guide:** [Testing for Weak SSL/TLS Ciphers and Transport Layer Protection](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/09-Testing_for_Weak_Cryptography/01-Testing_for_Weak_SSL_TLS_Ciphers_Insufficient_Transport_Layer_Protection)
*   **Android Security:** [SSL Traffic Security Strategies](https://developer.android.com/training/articles/security-ssl)