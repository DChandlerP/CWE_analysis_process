Here is the Triage Guide for the **Missing TLS validation** policy, written as a Markdown document.

***

# Missing TLS validation Triage Guide

## 1. Vulnerability 101
**What is it?**
When an application communicates with another service over HTTPS, the server presents a digital "ID card" (an SSL/TLS certificate) to prove it is who it says it is. "Missing TLS validation" occurs when your code explicitly tells the application to ignore that ID card and trust the server blindly.

In code, this usually looks like setting a flag to `False` (e.g., `verify=False` in Python) or creating a "TrustManager" that accepts everything.

**Why is it dangerous?**
If you disable validation, you are vulnerable to **Man-in-the-Middle (MitM)** attacks. An attacker sitting on the network (e.g., a compromised router, a malicious Wi-Fi hotspot, or an intruder inside the corporate network) can intercept the connection. Because the application isn't checking the certificate, the attacker can present a fake certificate, decrypt your traffic, steal credentials, modify data, and re-encrypt it without the application ever knowing.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code, look at the file path and the repository context. This determines the urgency.

### Checklist:
*   [ ] **Production Code (High Priority):**
    *   Is this a backend service, API client, or mobile application?
    *   Does this file handle real user data or authentication tokens?
    *   *Verdict:* If checked, this is a Critical/High finding. Production code should almost never disable TLS.
*   [ ] **CI/CD Pipeline Scripts (Medium/High Priority):**
    *   Is this a build script (e.g., Jenkinsfile, GitHub Action, shell script) fetching artifacts or binaries?
    *   *Verdict:* Evaluate carefully. If a build script downloads a dependency with TLS disabled, an attacker could swap the dependency for malware. This is a Supply Chain risk.
*   [ ] **Test/Training Data (Low Priority / False Positive):**
    *   Is the file located in `tests/`, `fixtures/`, or `mock/` directories?
    *   Is this code connecting to a mock server on `localhost` for unit testing?
    *   *Verdict:* Often a **False Positive** or **Won't Fix**. We often disable TLS in unit tests because setting up valid certs for a disposable local test server is unnecessary overhead.

## 3. Step-by-Step Triage Logic
Follow these steps to verify if the code is actually vulnerable.

1.  **Locate the "Kill Switch":**
    *   Identify the exact line flagged by the scanner. Look for keywords like:
        *   **Python (Requests):** `verify=False`
        *   **Node.js:** `rejectUnauthorized: false` or `process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0'`
        *   **Go:** `InsecureSkipVerify: true`
        *   **Java:** A custom `X509TrustManager` that implements empty `checkClientTrusted` or `checkServerTrusted` methods.
        *   **C#:** `ServerCertificateCustomValidationCallback` returning `true`.

2.  **Determine the Destination (The URL):**
    *   Look at where the request is going.
    *   **External URL (e.g., `api.google.com`):** Critical. Must be fixed.
    *   **Internal URL (e.g., `192.168.x.x` or `internal-service`):** High. Zero Trust principles dictate we verify internal traffic too.
    *   **Localhost (`127.0.0.1`):** Low risk. If the traffic never leaves the machine, MitM is unlikely unless the machine is already compromised.

3.  **Check for Conditional Wrappers:**
    *   Is the vulnerable code wrapped in logic that prevents it from running in production?
    *   *Example:*
        ```python
        # This is acceptable (marked as safe)
        if os.environ.get('ENV') == 'development':
            requests.get(url, verify=False)
        else:
            requests.get(url) # secure by default
        ```
    *   If there is *no* check, and this runs in production, it is a **True Positive**.

4.  **Verify Configuration vs. Hardcoding:**
    *   Is the "Insecure" flag set via a variable passed from a config file?
    *   If yes, check the production configuration files (e.g., `prod.yaml` or Helm charts). If production config enables verification, the code finding might be technically safe but bad practice.

## 4. Remediation Advice
The goal is to enable certificate validation.

**Preferred Fix:**
Remove the code that disables verification. Most modern HTTP libraries verify certificates by default.
*   *Bad:* `requests.get('https://example.com', verify=False)`
*   *Good:* `requests.get('https://example.com')`

**The "Internal Certificate" Fix:**
Developers often disable TLS because they use a private, internal Certificate Authority (CA) that isn't recognized by the public internet. Instead of disabling TLS, they should **supply the path to the internal CA bundle.**

*   *Python Example:*
    ```python
    # Point to the internal CA bundle instead of False
    requests.get('https://internal-api.com', verify='/path/to/internal-ca-bundle.pem')
    ```

**Node.js Example:**
Instead of setting `rejectUnauthorized: false`, load the CA explicitly:
```javascript
const https = require('https');
const fs = require('fs');

const options = {
  hostname: 'internal-api.com',
  port: 443,
  method: 'GET',
  ca: fs.readFileSync('path/to/internal-ca-crt.pem') // Secure solution
};
```

## 5. References
*   **CWE-295:** Improper Certificate Validation
*   **OWASP Top 10 (A02:2021):** Cryptographic Failures
*   **Python Requests Docs:** [SSL Cert Verification](https://requests.readthedocs.io/en/latest/user/advanced/#ssl-cert-verification)