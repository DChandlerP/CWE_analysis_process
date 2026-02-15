Here is the triage process document. As your mentor, I have structured this to help you move beyond just "flagging" an issue to understanding the *why* and *how* of the architecture.

***

# Usage of insecure websocket connection Triage Guide

## 1. Vulnerability 101

**What is it?**
WebSockets allow for full-duplex communication channels over a single TCP connection (think real-time chat apps or live stock tickers). Just like HTTP has a secure counterpart (HTTPS), the WebSocket protocol (`ws://`) has a secure counterpart (`wss://`).

**Why is it dangerous?**
When a developer uses the `ws://` scheme, the connection is **unencrypted**.
1.  **Confidentiality Loss:** Anyone on the same network (like a public coffee shop Wi-Fi) can sniff the traffic and read every message sent back and forth.
2.  **Integrity Loss:** Attackers can perform Man-in-the-Middle (MitM) attacks, intercepting the connection and injecting malicious data or commands without the client or server knowing.

**The Golden Rule:** If it travels over the internet, it must be encrypted (`wss://`).

## 2. Context Evaluation (The "Is it Real?" Check)

Before diving into the code logic, we must determine the **intent** of the file. SAST tools search for text patterns; they don't understand architectural context. Use this checklist to categorize the finding:

*   **Production Code:** (High Priority)
    *   Does this file belong to the core application logic (frontend clients, backend services, mobile apps)?
    *   Is this a configuration file (e.g., `.env`, `config.js`) used in deployment?
    *   *Action:* **Triaged as True Positive.** Proceed to Step 3.

*   **CI/CD Pipeline Scripts:** (Medium Priority / Review)
    *   Is this a script used to check if a service is "up" (health check) inside a private build agent?
    *   *Action:* Often acceptable if the traffic never leaves the ephemeral build container. If it contacts an external server, treat as Production.

*   **Test/Training Data:** (Low Priority / False Positive)
    *   Is the file located in `tests/`, `spec/`, `fixtures/`, or `__mocks__/`?
    *   Is the URL strictly for a local mock server (e.g., `ws://localhost` or `ws://127.0.0.1` inside a test setup)?
    *   *Action:* **Triaged as False Positive** or **Won't Fix**. We do not want to break builds because a unit test checks if the parser handles `ws://` strings correctly.

## 3. Step-by-Step Triage Logic

If the code falls under **Production Code**, follow these steps to verify the vulnerability:

1.  **Identify the Scheme:**
    *   Look at the flagged line. Is the string hardcoded as `ws://`?
    *   *Example:* `const socket = new WebSocket('ws://api.example.com');` -> **VULNERABLE**.

2.  **Check for Variable Interpolation:**
    *   Is the scheme strictly defined, or is it a variable?
    *   *Example:* `const url = '${protocol}://api.example.com';`
    *   If the `protocol` variable defaults to 'ws' or is user-controlled, it is **VULNERABLE**.

3.  **Analyze the Destination (The Localhost Exception):**
    *   Does the connection point to `localhost`, `127.0.0.1`, or an internal Docker bridge alias?
    *   *Logic:* Loopback traffic (traffic that stays inside the machine) cannot be sniffed by external network attackers.
    *   *Verdict:* While technically unencrypted, the risk is negligible. Mark as **Acceptable Risk** or **Info**, depending on your organization's strictness.

4.  **Check for "Internal-Only" VPC Traffic (Backend-to-Backend):**
    *   Is this a microservice talking to another microservice *strictly* inside a private VPC (Virtual Private Cloud) where mTLS or a Service Mesh (like Istio) handles encryption at the infrastructure layer?
    *   *Verdict:* This is an architectural decision. If the code says `ws://` but the infrastructure wraps it in a secure tunnel, it might be a **False Positive** regarding exploitability, but it is technically bad coding practice. **Consult with the lead developer.**

5.  **Look for Commented Out Code:**
    *   Is the `ws://` string inside a `//` or `/* */` block?
    *   *Verdict:* **False Positive**. SAST parsers sometimes fail to ignore comments.

## 4. Remediation Advice

When advising developers on the fix, be specific:

**The Immediate Fix:**
Replace the unencrypted scheme with the encrypted scheme.
*   Change `ws://` to `wss://`.

**The Robust Fix (Configuration Management):**
Avoid hardcoding protocols. Use environment variables that enforce security in production.
```javascript
// BAD
const socket = new WebSocket('ws://api.my-app.com');

// GOOD
const protocol = process.env.WS_PROTOCOL || 'wss'; // Default to secure
const socket = new WebSocket(`${protocol}://api.my-app.com`);
```

**Infrastructure Prerequisite:**
Remind the developer that simply changing the code to `wss://` requires the WebSocket server to have a valid SSL/TLS certificate configured.

## 5. References

*   **CWE-319:** [Cleartext Transmission of Sensitive Information](https://cwe.mitre.org/data/definitions/319.html)
*   **OWASP Testing Guide:** [Testing for WebSockets Security](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/11-Client-side_Testing/10-Testing_WebSockets)
*   **RFC 6455:** [The WebSocket Protocol (Security Model)](https://datatracker.ietf.org/doc/html/rfc6455#section-10)