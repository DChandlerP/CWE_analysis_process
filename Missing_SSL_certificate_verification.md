Here is the triage process document tailored for the "Missing SSL certificate verification" policy, written with the persona of a Senior Application Security Researcher mentoring a Junior.

***

# Missing SSL certificate verification Triage Guide

## 1. Vulnerability 101
**What is this?**
Secure Sockets Layer (SSL) and Transport Layer Security (TLS) are the protocols that encrypt traffic between a client (your code) and a server. When your code connects to a server via HTTPS, two things happen:
1.  **Encryption:** The data is scrambled so no one can read it.
2.  **Verification:** Your code checks the server's ID card (Certificate) to ensure it is actually talking to the intended server, not an imposter.

This vulnerability occurs when developers explicitly tell the code to **skip step 2**. They usually do this to bypass errors caused by self-signed certificates during development.

**Why is it dangerous?**
If you disable verification, encryption becomes useless against an active attacker. A "Man-in-the-Middle" (MitM) attacker can intercept the connection, pretend to be the server, decrypt your traffic, steal API keys, modify data, or inject malicious code—and your application will happily accept it because you told it not to check the server's identity.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, look at the **file path** and **file name**. Context dictates priority. Use this checklist to categorize the asset:

*   **Production Code (High Priority):**
    *   **Files:** Controllers, API clients, Backend services, Authentication modules.
    *   **Risk:** Real user data or production secrets are traversing the network. If this flag is present, it allows attackers to intercept live traffic.
    *   **Action:** Triage immediately.

*   **CI/CD Pipeline Scripts (High Priority - Supply Chain Risk):**
    *   **Files:** `Jenkinsfile`, `.github/workflows`, `setup.py`, `deployment.yaml`, Dockerfiles.
    *   **Risk:** If a build script downloads dependencies or binaries with SSL verification disabled, an attacker can inject malicious code into your software supply chain.
    *   **Action:** Triage as a security risk.

*   **Test/Training Data (Low Priority / False Positive):**
    *   **Files:** `tests/`, `spec/`, `fixtures/`, `mock_server.py`.
    *   **Context:** Unit tests often run against a local "mock" server that doesn't have a valid certificate. Disabling SSL here is often intentional to make the test pass.
    *   **AI/ML Context:** Training datasets for chatbots often contain scraped code snippets. If the finding is inside a JSON, CSV, or text file used for training, it is not executable code.
    *   **Action:** Mark as **False Positive** or **Won't Fix** (unless the test interacts with a real external production endpoint).

## 3. Step-by-Step Triage Logic
Follow this logical flow to determine if the code is vulnerable.

1.  **Identify the "Kill Switch":**
    Locate the specific line flagged by Cycode. Look for boolean flags set to false or "skip" commands. Common examples:
    *   Python (Requests): `verify=False`
    *   Node.js: `rejectUnauthorized: false`
    *   Go: `InsecureSkipVerify: true`
    *   Java: `TrustAllStrategy` or `NoopHostnameVerifier`

2.  **Determine the Destination (The URL):**
    Look at the URL being requested in the function call.
    *   **Is it `localhost` or `127.0.0.1`?** -> **False Positive**. (Interception on the loopback interface is generally not a remote threat model).
    *   **Is it a hardcoded internal IP (e.g., `192.168.x.x`)?** -> **True Positive** (but lower severity). Internal networks are still hostile; MitM is possible by insiders.
    *   **Is it a variable or user input?** -> **Critical True Positive**. We have no control over where this connects; verification is mandatory.

3.  **Check for Environment Conditionals:**
    Does the code wrap the insecure setting in a logic block?
    *   *Example:* `if (process.env.NODE_ENV === 'development') { ... }`
    *   If the code ensures this **only** runs in dev, reduce severity to Low/Info, but recommend a safer approach.
    *   If there is no check, and this code goes to Prod, it is **Vulnerable**.

4.  **Look for "Why":**
    Read adjacent comments.
    *   If the comment says "TODO: Fix this before commit" -> **Vulnerable**.
    *   If the comment says "Legacy server uses self-signed cert" -> **Vulnerable** (See remediation).

## 4. Remediation Advice
Never simply tell a developer to "Delete the line" without understanding why they added it. They usually added it because the code broke.

**Preferred Fix (Standard):**
Remove the flag or set it to true. Let the library verify the standard Certificate Authorities (CAs).
*   *Python:* Remove `verify=False`.
*   *Node:* Remove `rejectUnauthorized: false`.

**Fix for Self-Signed/Private Certificates (Intranet):**
If the developer is connecting to an internal server with a private certificate, do **not** disable verification. Instead, point the code to the specific Certificate Authority (CA) bundle that signed the internal cert.

*   *Python Example:*
    ```python
    # BAD
    requests.get('https://internal-api.com', verify=False)

    # GOOD
    requests.get('https://internal-api.com', verify='/path/to/internal-ca-bundle.pem')
    ```

**Fix for Development/Testing:**
If this is absolutely required for local development, ensure it is impossible to trigger in production by using strict environment variables.

## 5. References
*   **CWE-295:** Improper Certificate Validation (The parent weakness).
*   **OWASP Top 10 (2021):** A07:2021 – Identification and Authentication Failures (formerly Cryptographic Failures).
*   **Python Requests Docs:** [SSL Cert Verification](https://requests.readthedocs.io/en/latest/user/advanced/#ssl-cert-verification)