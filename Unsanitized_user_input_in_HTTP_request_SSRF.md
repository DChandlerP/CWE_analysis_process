Here is the triage process document. As your mentor, I have structured this to help you move from "alert fatigue" to "risk hunter." Read the logical steps carefully; SSRF is often context-dependent.

***

# Unsanitized user input in HTTP request (SSRF) Triage Guide

## 1. Vulnerability 101
Server-Side Request Forgery (SSRF) occurs when a web application acts as a proxy for an attacker. Instead of the server fetching a resource it *should* (like a specific image or webhook), it fetches a URL provided by the user.

**Why is it dangerous?**
Imagine the application server is a person inside a secure building. An outsider (the attacker) cannot enter the building, but they can ask the server to go check things for them.
*   **Cloud Metadata Theft:** Attackers can ask the server to access cloud instance metadata (e.g., `http://169.254.169.254/`) to steal AWS/Azure credentials.
*   **Internal Network Access:** Attackers can access internal dashboards, databases, or intranets (e.g., `http://localhost:8080/admin`) that are not exposed to the public internet.
*   **Port Scanning:** Attackers can map out your internal network infrastructure.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, determine the purpose of the file flagged by Cycode. SAST tools scan text files, not running applications, so they cannot distinguish between a production API and a test fixture.

Check the file path and purpose against this list:

*   [ ] **Production Code (High Priority):**
    *   **Indicators:** Located in `src/`, `lib/`, `controllers/`, or `api/`.
    *   **Action:** Proceed immediately to Section 3. This is live code handling real traffic.

*   [ ] **CI/CD Pipeline Scripts (Medium/High Priority):**
    *   **Indicators:** Located in `.github/workflows`, `.gitlab-ci.yml`, `scripts/deploy.sh`.
    *   **Action:** Evaluate if an external user can influence variables used in `curl` or `wget` commands. If this script runs on Pull Requests from forks, this is a valid supply chain risk.

*   [ ] **Test/Training Data (Low Priority / False Positive):**
    *   **Indicators:** Located in `tests/`, `spec/`, `__mocks__`, `fixtures/`, or JSONL files used for LLM training.
    *   **Context:** Test files often mock HTTP requests or intentionally pass bad URLs to test error handling.
    *   **Action:** Mark as **False Positive** or **Won't Fix** (Internal Testing). *Note: Ensure this is not a utility script used by developers against prod.*

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow this algorithm to verify the vulnerability.

1.  **Identify the Sink (The HTTP Request):**
    *   Locate the line of code flagged. Look for functions that make network calls, such as: `fetch()`, `axios.get()`, `requests.get()` (Python), `http.Get()` (Go), or `curl` execution.
    *   *Question:* Is this actually making a network request?

2.  **Trace the Source (The Input):**
    *   Look at the URL being requested. Is it a variable or a hardcoded string?
    *   **If Hardcoded:** (e.g., `axios.get("https://api.google.com")`) -> **False Positive**.
    *   **If Variable:** Trace that variable backwards. Does it come from:
        *   HTTP Query Parameters (`req.query.url`)?
        *   POST Body (`req.body.target`)?
        *   HTTP Headers (`User-Agent`, `Referer`)?
    *   *Question:* Can an external user control the string content of this variable?

3.  **Analyze Validation (The Defense):**
    *   Between the Source and the Sink, is there any code that sanitizes or validates the input?
    *   **Strict Allowlist (Secure):** Does the code check if the domain is *exactly* `trusted-site.com`?
    *   **Weak Regex/Blacklist (Vulnerable):** Does it try to block "localhost" or "127.0.0.1"? (This is easily bypassed using decimal IPs, octal IPs, or DNS rebinding).
    *   **No Validation (Vulnerable):** The user input is concatenated directly into the URL string.

4.  **Determine Partial vs. Full Control:**
    *   **Full Control:** User controls the whole URL (`http://attacker-input`). -> **Critical SSRF**.
    *   **Partial Control:** User controls the path only (`https://api.mysite.com/v1/user/${input}`). -> **Path Traversal / Limited SSRF**. (Still an issue, but severity may be lower depending on the target host).

## 4. Remediation Advice
If you confirm the finding is a true positive, advise the development team to implement one of the following fixes (in order of preference):

1.  **Strict Allowlisting (Recommended):**
    *   Maintain a strict list of allowed domains or URLs.
    *   *Example:* "If the input URL host is not `api.partner.com`, reject the request."

2.  **Input Type Validation:**
    *   If the user needs to select a webhook, have them send an ID (e.g., `webhook_id=5`) rather than a raw URL. Map that ID to a URL on the server side.

3.  **Network Layer Defense (Defense in Depth):**
    *   Ensure the application server is firewalled (Egress Filtering). It should not be allowed to initiate connections to internal networks or metadata services (e.g., block `169.254.169.254` at the OS or AWS Security Group level).

4.  **Disable Redirection:**
    *   Configure the HTTP client to disable automatic redirects. Attackers often use a valid external URL that redirects to an internal IP to bypass validation.

## 5. References
*   **OWASP:** [Server Side Request Forgery (SSRF)](https://owasp.org/www-community/attacks/Server_Side_Request_Forgery)
*   **CWE:** [CWE-918: Server-Side Request Forgery (SSRF)](https://cwe.mitre.org/data/definitions/918.html)
*   **PortSwigger:** [SSRF Explained & Prevention](https://portswigger.net/web-security/ssrf)
*   **Cheatsheet:** [SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)