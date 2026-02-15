Here is the triage process document for the "Usage of insecure HTTP connection" policy, written with the guidance and structure requested.

***

# Usage of insecure HTTP connection Triage Guide

## 1. Vulnerability 101
**What is this?**
When an application uses the `http://` protocol instead of `https://`, it is transmitting data in cleartext. Think of this like sending a postcard through the mail rather than a sealed letter. Anyone handling that postcard (routers, ISPs, malicious actors on a public Wi-Fi) can read exactly what is written on it.

**Why is it dangerous?**
It exposes the application to two primary risks:
1.  **Confidentiality Loss:** Attackers can "sniff" the network traffic to steal sensitive data like API keys, session tokens, passwords, or PII (Personally Identifiable Information).
2.  **Integrity Loss (Man-in-the-Middle):** Because the connection is not authenticated, an attacker can intercept the request and modify the response. They could inject malicious scripts or redirect the user to a phishing site without the application realizing anything changed.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, we must determine if this finding is relevant to our security posture based on *where* the file lives. Use the following checklist:

*   **Production Code:** (Priority: **High**)
    *   Does this file live in `src/`, `lib/`, `app/`, or `api/`?
    *   Is this code deployed to a server or distributed to end-users?
    *   *Verdict:* If yes, this is likely a **True Positive** requiring immediate remediation.

*   **CI/CD Pipeline Scripts:** (Priority: **High/Critical**)
    *   Does this live in `.github/workflows`, `Jenkinsfile`, `Dockerfile`, or build scripts?
    *   *Risk:* If the script downloads dependencies or binaries using HTTP (e.g., `wget http://package.zip`), an attacker could intercept that download and replace the package with malware. This is a Supply Chain risk.
    *   *Verdict:* Treat as **True Positive**.

*   **Test/Training Data:** (Priority: **Low/False Positive**)
    *   Does this live in `tests/`, `spec/`, or `fixtures/`?
    *   Is this a JSON/CSV file used to train a chatbot or ML model?
    *   *Context:* Test files often mock external services using HTTP, or datasets (like Common Crawl) simply contain lists of URLs as strings.
    *   *Verdict:* If the code never actually initiates a network connection to the URL, mark as **False Positive** or **Won't Fix (Test Logic)**.

## 3. Step-by-Step Triage Logic
Follow these steps to verify if the code is genuinely exploitable.

1.  **Identify the URL Host**
    *   Look at the URL found by the scanner.
    *   Is it `http://localhost`, `http://127.0.0.1`, or an internal Docker service name (e.g., `http://backend-service`)?
    *   *Analysis:* Connections strictly within the loopback interface (localhost) or a secured private VPC *might* be acceptable, though HTTPS is still best practice. If it connects to the open internet, proceed to Step 2.

2.  **Verify Usage (Code vs. Comment)**
    *   Is the `http://` string inside a comment block or documentation?
        *   *Result:* **False Positive**.
    *   Is the string simply a unique identifier (like an XML namespace: `xmlns="http://www.w3.org/..."`)?
        *   *Result:* **False Positive**. These are identifiers, not network locations.

3.  **Check for "Upgrade" Mechanisms**
    *   Does the application have a global configuration that forces TLS?
    *   *Example:* Some HTTP clients are configured to automatically upgrade requests to HTTPS, or the URL might be a placeholder variable that gets overwritten by environment variables at runtime.
    *   *Action:* Check how the variable holding the URL is used. If it is passed to a network client (e.g., `axios.get(url)`, `requests.post(url)`), it is vulnerable.

4.  **Analyze the Data Being Transmitted**
    *   What is being sent or received over this connection?
    *   Is it downloading executable code? (Critical Severity)
    *   Is it sending credentials/tokens? (Critical Severity)
    *   Is it downloading public, non-sensitive images? (Medium/Low Severity, but still flags as a vulnerability).

5.  **Confirm the Fix Feasibility**
    *   Visit the URL in your browser using `https://`.
    *   Does the remote server support HTTPS?
    *   *If yes:* The fix is simple.
    *   *If no:* The finding is valid, but the remediation requires coordination with the owner of that external endpoint or finding a secure alternative.

## 4. Remediation Advice
The goal is to ensure all data in transit is encrypted via TLS (Transport Layer Security).

**Preferred Fix:**
Simply change the protocol scheme from `http` to `https`.

*Vulnerable Code:*
```javascript
const apiUrl = "http://api.example.com/v1/users";
```

*Secure Code:*
```javascript
const apiUrl = "https://api.example.com/v1/users";
```

**Conditional Fixes:**
*   **For CI/CD:** Ensure you are verifying checksums (SHA256) if you must download over HTTP, but upgrading to HTTPS is always preferred.
*   **For Local Development:** If the alert points to `http://localhost`, ensure this configuration does not leak into Production. Use environment variables to differentiate:
    *   `API_URL = process.env.NODE_ENV === 'production' ? 'https://prod.api' : 'http://localhost:3000'`

## 5. References
*   **CWE-319:** Cleartext Transmission of Sensitive Information
*   **OWASP Top 10 (2021):** A02: Cryptographic Failures
*   **OWASP Guide:** [Transport Layer Protection Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html)