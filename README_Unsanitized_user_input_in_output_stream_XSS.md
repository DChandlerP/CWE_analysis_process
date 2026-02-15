Here is the triage guide drafted in the requested format.

***

# Unsanitized user input in output stream (XSS) Triage Guide

## 1. Vulnerability 101
**What is it?**
Cross-Site Scripting (XSS) happens when an application takes untrusted data (like a search term, username, or URL parameter) and sends it to a web browser without validating or encoding it first.

Think of it like this: The browser expects the application to send it **HTML** to display. If an attacker sends a **JavaScript** payload disguised as data, and the application simply echoes it back, the browser gets confused. It executes the attacker's script thinking it is legitimate code provided by the website.

**Why is it dangerous?**
If an attacker can force a user’s browser to execute malicious JavaScript, they can:
*   Steal session cookies (account takeover).
*   Redirect the user to a phishing site.
*   Perform actions on the site on behalf of the user (e.g., forced posts, changing passwords).
*   Modify the content of the page (defacement).

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, we must determine if the file identified by the scanner is relevant to the application's security posture. SAST tools often flag *any* output of data, even in files that never reach a user.

Use this checklist to categorize the finding:

*   **Production Code (Priority: Critical)**
    *   **Files to check:** Web controllers, API route handlers, frontend components (React/Vue/Angular), HTML templates (Jinja2, ERB, EJS), or server-side rendering logic.
    *   **Action:** Proceed immediately to Section 3. These are the files that handle real user traffic.

*   **CI/CD Pipeline & Build Scripts (Priority: Medium/Review)**
    *   **Files to check:** `.github/workflows`, `Jenkinsfile`, output scripts in build folders, or internal CLI tools.
    *   **Action:** Evaluate if an external attacker can influence the input. If a build script echoes a git commit message (which an attacker can write), it might be a supply chain risk, but it is not a standard web XSS.

*   **Test/Training Data (Priority: Low/False Positive)**
    *   **Files to check:** Files inside folders named `tests/`, `spec/`, `fixtures/`, `mock_data/`, or datasets used for training chatbots/ML models.
    *   **Action:** Usually a **False Positive**. Code in test files often intentionally uses "dangerous" patterns to verify the application handles them correctly. Unless this test code is deployed to a live web server, mark as `Won't Fix` or `Not Exploitable`.

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow this logical path to verify the vulnerability.

1.  **Identify the Source (Input):**
    *   Where does the data come from? Look for `request.query`, `params`, `body`, database results, or external API calls.
    *   *If the data is hardcoded (e.g., `var x = "static string"`), this is a False Positive.*

2.  **Trace the Data Flow (Taint Analysis):**
    *   Follow the variable from the **Source**.
    *   Does it pass through a sanitization function (e.g., `DOMPurify.sanitize()`)?
    *   Does it pass through a validation check that rejects special characters (like `< > " '`)?
    *   *If the data is strictly validated or sanitized before use, this is likely a False Positive.*

3.  **Identify the Sink (Output):**
    *   Where is the data being output?
    *   **Dangerous Sinks (High Risk):** `innerHTML`, `outerHTML`, `document.write()`, `response.send(unencoded_string)`, or specific framework bypasses like `dangerouslySetInnerHTML` (React) or `v-html` (Vue).
    *   **Safe Sinks (Low Risk):** `innerText`, `textContent`, or standard variable binding in modern frameworks (e.g., `{variable}` in React).

4.  **Check Framework Protections:**
    *   Most modern frameworks (React, Angular, Vue, Django, Rails) **automatically encode** output by default.
    *   **The Critical Question:** Did the developer explicitly disable protection?
        *   *Example:* In React, `{user_input}` is safe. `<div dangerouslySetInnerHTML={{__html: user_input}} />` is **Vulnerable**.
        *   *Example:* In Rails, `<%= user_input %>` is safe. `<%= user_input.html_safe %>` or `<%== user_input %>` is **Vulnerable**.

5.  **Determine the Context:**
    *   **HTML Body:** Output between tags (`<div>[HERE]</div>`). Requires standard HTML entity encoding.
    *   **Attribute:** Output inside a tag (`<div class="[HERE]">`). Requires attribute encoding.
    *   **JavaScript:** Output inside a script block (`<script>var x = '[HERE]';</script>`). This is highly dangerous and requires rigorous escaping.

**Verdict:** If the data comes from an untrusted source, does *not* undergo sanitization, and lands in a dangerous Sink (or a protection bypass), mark as **True Positive**.

## 4. Remediation Advice
The fix depends on the context, but "Context-Aware Encoding" is the gold standard.

1.  **Use Framework Defaults:**
    *   Stop using functions that bypass security.
    *   *React:* Use `{data}` instead of `dangerouslySetInnerHTML`.
    *   *Vue:* Use `{{ data }}` instead of `v-html`.
    *   *Plain JS:* Use `.textContent` or `.innerText` instead of `.innerHTML`.

2.  **Sanitization (If HTML is required):**
    *   If the business requirement demands that users submit rich text (bold, italics, etc.), you cannot simply encode the data. You must **sanitize** it.
    *   Use a proven library like **DOMPurify** (JavaScript) or **Bleach** (Python).
    *   *Never write a Regex to strip script tags. It will fail.*

3.  **Content Security Policy (CSP):**
    *   Implement a strict CSP header to restrict where scripts can load from and disable inline script execution. This is a defense-in-depth measure, not a fix for the code itself.

## 5. References
*   **OWASP Top 10:** [A03:2021 – Injection](https://owasp.org/Top10/A03_2021-Injection/)
*   **CWE Definition:** [CWE-79: Improper Neutralization of Input During Web Page Generation](https://cwe.mitre.org/data/definitions/79.html)
*   **Prevention Guide:** [OWASP XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)