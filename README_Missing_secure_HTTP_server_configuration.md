Here is the triage guide. As your mentor, I want you to pay special attention to **Section 3, Step 3**. This particular finding is famous for generating "Technical True Positives" that are actually "Operational False Positives" because of how modern cloud infrastructure works (e.g., TLS termination at the Load Balancer).

***

# Missing secure HTTP server configuration Triage Guide

## 1. Vulnerability 101
**What is this?**
This policy flags code where an application starts a web server (using frameworks like Node.js Express, Go `net/http`, or Python Flask) that is configured to accept connections over unencrypted **HTTP** instead of encrypted **HTTPS**.

**Why is it dangerous?**
Think of HTTP as sending a postcard through the mail; anyone handling the mail can read the message. HTTPS is like sending a letter in a locked, tamper-proof briefcase.

If a server uses plain HTTP:
1.  **Man-in-the-Middle (MitM) Attacks:** Attackers on the same network (e.g., public Wi-Fi) can intercept the traffic.
2.  **Data Theft:** Sensitive data (passwords, API keys, session tokens, PII) is transmitted in cleartext.
3.  **Integrity Loss:** Attackers can modify the data being sent to the user (injecting malware or phishing links) without the user knowing.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, look at the **file path** and **repository purpose**. SAST tools scan everything; humans must filter for relevance.

### Checklist:
*   [ ] **Production Code (High Priority):**
    *   Files located in `src/`, `cmd/`, `app/`, or root directories of microservices.
    *   Configuration files (e.g., `nginx.conf`, `application.yaml`) meant for deployment.
    *   *Action:* Move to Step 3 immediately.

*   [ ] **CI/CD Pipeline Scripts (Medium Priority):**
    *   Files inside `.github/`, `.gitlab-ci/`, or build scripts (e.g., `build.sh`).
    *   *Context:* Sometimes build scripts spin up temporary HTTP servers to host artifacts locally during the build process.
    *   *Action:* Usually a **False Positive** if the server is killed immediately after the build, but verify it doesn't expose secrets to the build logs.

*   [ ] **Test/Training Data (Low Priority / False Positive):**
    *   Files in `tests/`, `spec/`, `__mocks__/`, or `fixtures/`.
    *   Code explicitly named `mock_server.py` or similar.
    *   *Context:* It is standard practice to spin up a plain HTTP server on `localhost` for unit/integration testing. We do not require TLS certificates for ephemeral test runners.
    *   *Action:* Mark as **False Positive** (Reason: Test Logic).

## 3. Step-by-Step Triage Logic
If you determined this is **Production Code**, follow this logic path to validate the finding.

**Step 1: Identify the Protocol**
Look at the highlighted line of code. Is it explicitly initiating HTTP?
*   *Go:* `http.ListenAndServe(":80", ...)` (Vulnerable) vs `http.ListenAndServeTLS(...)` (Secure).
*   *Node:* `http.createServer(...)` (Vulnerable) vs `https.createServer(...)` (Secure).
*   *Python:* `app.run(ssl_context=None)` (Vulnerable).

**Step 2: Check for Variable Configuration**
Does the code use a hardcoded protocol, or does it accept a configuration object?
*   *Scenario:* The code says `server.listen(config.port)`.
*   *Logic:* Trace `config.port`. If it defaults to 80 or 8080 without SSL settings, the finding stands. If the code *supports* SSL but the config isn't loaded yet, this might be a configuration issue rather than a code issue.

**Step 3: The "TLS Termination" Check (Crucial Step)**
This is the most common reason for marking this as "Risk Accepted" or "Mitigated."
*   **Question:** Does this application sit behind a Load Balancer (AWS ALB), Reverse Proxy (Nginx), or Kubernetes Ingress Controller?
*   **Logic:** In modern cloud environments, TLS is often "Terminated" at the entry point (the Load Balancer). The Load Balancer handles the HTTPS encryption with the client, decrypts the traffic, and sends it to the application server over plain HTTP within the private, isolated VPC.
*   **Verdict:**
    *   If the app is directly exposed to the internet (e.g., an EC2 instance with a public IP): **True Positive**.
    *   If the app is inside a private VPC behind an ALB/Ingress handling TLS: **Mitigated / Risk Accepted**. (Note: Zero Trust architectures may still require mTLS here, but generic HTTP is often acceptable).

**Step 4: Check for Localhost restrictions**
Does the server bind strictly to `127.0.0.1` or `localhost`?
*   If yes, and it is a client-side tool (like a CLI that opens a browser window), the risk is significantly lower (CVSS score drops), though still technically insecure.

## 4. Remediation Advice
If the finding is valid and the application needs to handle its own security (not relying on a Load Balancer), advise the developer to implement TLS.

**General Recommendation:**
"Configure the server to use TLS (HTTPS) by providing valid SSL certificates and private keys. Disable cleartext HTTP listeners or redirect them to HTTPS."

**Language Specific Examples:**

*   **Go:**
    ```go
    // Insecure
    // log.Fatal(http.ListenAndServe(":8080", nil))

    // Secure
    log.Fatal(http.ListenAndServeTLS(":443", "cert.pem", "key.pem", nil))
    ```

*   **Node.js (Express):**
    ```javascript
    const https = require('https');
    const fs = require('fs');
    
    const options = {
      key: fs.readFileSync('key.pem'),
      cert: fs.readFileSync('cert.pem')
    };
    
    https.createServer(options, app).listen(443);
    ```

**Infrastructure Recommendation (If applicable):**
"If this service is intended to run behind a Load Balancer or Reverse Proxy, ensure that the upstream infrastructure is configured to terminate TLS and that the network ACLs/Security Groups prevent direct access to this HTTP port from the public internet."

## 5. References
*   **OWASP Top 10 - A02:2021:** Cryptographic Failures.
*   **CWE-319:** Cleartext Transmission of Sensitive Information.
*   **Google Web Fundamentals:** [Why HTTPS Matters](https://developers.google.com/web/fundamentals/security/encrypt-in-transit/why-https)
*   **Mozilla SSL Configuration Generator:** [Generic Configs](https://ssl-config.mozilla.org/)