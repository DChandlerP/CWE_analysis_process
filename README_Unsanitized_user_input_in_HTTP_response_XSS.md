Here is the triage process document. Remember, as you go through this, do not just click "Dismiss" or "Confirm" based on a quick glance. Follow the logic. SAST tools are great at finding patterns, but they lack the human understanding of context. That is where you come in.

***

# Unsanitized user input in HTTP response (XSS) Triage Guide

## 1. Vulnerability 101

**What is it?**
Cross-Site Scripting (XSS) occurs when an application takes untrusted data (like a search term, username, or URL parameter) and includes it in a web page (the HTTP response) without validation or escaping.

**Plain English Analogy:**
Imagine a name tag printer at a conference. If I type my name as "Bob," it prints "Bob." But if the printer is vulnerable to XSS, and I type my name as `<script>alert('hack')</script>`, the printer doesn't print the text; it actually runs that command.

**Why is it dangerous?**
When the victim's browser sees this malicious script, it executes it, believing it is legitimate code from your website. This allows attackers to:
*   Steal session cookies (account takeover).
*   Redirect users to phishing sites.
*   Deface the website.
*   Perform actions on behalf of the user without their consent.

## 2. Context Evaluation (The "Is it Real?" Check)

Before diving into the code flow, look at **where** the file lives. Context dictates risk. Use this checklist to categorize the finding:

### ☐ Production Code (High Priority)
*   **Location:** Source directories (e.g., `/src`, `/app`, `/lib`, `/controllers`).
*   **Action:** Proceed to **Section 3** immediately. This code likely handles real user traffic.

### ☐ CI/CD Pipeline Scripts (Medium/Low Priority)
*   **Location:** `.github/workflows`, `Jenkinsfile`, `/scripts/deploy`.
*   **Analysis:** If a script echoes a variable (e.g., `echo $BRANCH_NAME`), SAST might flag it as XSS.
*   **Action:** Check if the output is rendered in a web dashboard (e.g., a Jenkins HTML report). If it's just console logs, this is likely a **False Positive** or Low Risk.

### ☐ Test/Training Data (False Positive)
*   **Location:** `/tests`, `/spec`, `/fixtures`, `/mocks`, `/docs`, or AI training datasets (JSON/CSV files).
*   **Analysis:** Test files often deliberately contain "unsanitized" strings to verify that the application catches them.
*   **Action:** If the vulnerable code exists *only* inside a test function or a mock server used strictly for development, mark as **False Positive** or **Won't Fix (Test Logic)**.

## 3. Step-by-Step Triage Logic

If you determined the code is **Production**, follow these steps to verify exploitability.

### Step 1: Identify the Source (The Input)
Trace the variable backwards. Does it come from an external, untrusted source?
*   *Common Sources:* `req.query`, `req.body`, `req.params`, `$_GET`, `$_POST`, `argv`.
*   *Decision:* If the data is hardcoded (e.g., `const msg = "Welcome"`), it is **False Positive**. If it comes from a user, proceed.

### Step 2: Identify the Sink (The Output)
Where is the data being sent?
*   *Dangerous Sinks:* `res.send()`, `res.write()`, `echo`, `print`, `render()`.
*   *Decision:* Does the variable enter the sink directly?

### Step 3: Check the Content-Type Header (Crucial)
This is the most common reason for False Positives in modern APIs. XSS requires the browser to interpret the response as HTML.
*   Look at the controller logic. Is the response returning JSON?
    *   *Example:* `res.json({ error: userInput })` or Content-Type: `application/json`.
*   *Decision:*
    *   If **JSON**: The browser will treat the `<script>` tag as data, not code. Mark as **Mitigated (Content-Type)** or **False Positive**.
    *   If **HTML**: (e.g., `res.send("<h1>" + userInput + "</h1>")`). Proceed to Step 4.

### Step 4: Check for Sanitization or Framework Protection
Is there a cleaning mechanism between Source and Sink?
*   **Explicit Sanitization:** Look for functions like `DOMPurify.sanitize()`, `htmlspecialchars()`, or `escapeHtml()`.
*   **Framework Auto-Escaping:** Modern frameworks (React, Vue, Angular, Jinja2, Razor) automatically escape variables placed in templates (e.g., `<div>{{ user_input }}</div>` is safe).
*   **The Danger Zone:** Look for flags that disable protection, such as:
    *   React: `dangerouslySetInnerHTML`
    *   Vue: `v-html`
    *   Jinja2: `| safe`
*   *Decision:* If protection is bypassed or missing, this is a **True Positive**.

## 4. Remediation Advice

If you have confirmed this is a True Positive, provide the developer with the following advice:

**1. Context-Sensitive Encoding (Best Practice)**
Convert special characters into their HTML entity equivalents before rendering.
*   `<` becomes `&lt;`
*   `>` becomes `&gt;`
*   `"` becomes `&quot;`

**2. Use Framework Capabilities**
Do not concatenate strings to build HTML. Use the framework's template engine.
*   *Bad:* `res.send('<div>' + input + '</div>')`
*   *Good:* `res.render('profile', { username: input })`

**3. Set Content-Type Correctly**
If the endpoint is an API, ensure the header is explicitly set to `application/json`.

**4. Defense in Depth: Content Security Policy (CSP)**
Implement a CSP header that restricts where scripts can load from and prohibits inline scripts.
*   *Example:* `Content-Security-Policy: default-src 'self';`

## 5. References

*   **OWASP:** [Cross Site Scripting (XSS) Overview](https://owasp.org/www-community/attacks/xss/)
*   **CWE:** [CWE-79: Improper Neutralization of Input During Web Page Generation](https://cwe.mitre.org/data/definitions/79.html)
*   **Cheatsheet:** [OWASP XSS Prevention Cheatsheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)