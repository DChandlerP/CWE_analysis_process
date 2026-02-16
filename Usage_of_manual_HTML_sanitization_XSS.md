Here is the triage guide as requested. Remember, when you see "Manual Sanitization," it usually means a developer tried to outsmart a hacker using Regular Expressions. 99% of the time, the hacker wins.

***

# Usage of Manual HTML Sanitization (XSS) Triage Guide

## 1. Vulnerability 101
**What is this?**
Cross-Site Scripting (XSS) occurs when an application includes untrusted data in a web page without proper validation or escaping. This allows the execution of malicious scripts in the victim’s browser.

**The specific issue here:**
This finding identifies code where a developer is attempting to "clean" or sanitize input manually—usually by using string replacement functions (e.g., `replace('<', '')`) or custom Regular Expressions—instead of using an established, battle-tested security library.

**Why is it dangerous?**
Browsers are incredibly complex. There are hundreds of ways to execute JavaScript (e.g., `onload`, `onerror`, `javascript:` protocol, hex encoding). It is nearly impossible for a single developer to manually write a filter that catches every possible evasion technique. If the manual logic fails, an attacker can hijack user sessions, deface websites, or redirect users to malicious sites.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code, check the file path and purpose. SAST tools often flag test data that *contains* XSS payloads intended for testing.

**Use this checklist to categorize the finding:**

*   [ ] **Test / Spec Files:** (e.g., `*test.js`, `*_spec.py`, `fixtures/`)
    *   **Verdict:** **False Positive.**
    *   *Reasoning:* These files often contain strings like `<script>alert(1)</script>` specifically to verify that the *real* security controls work.
*   [ ] **Training / Mock Data:** (e.g., `mock_data.json`, `chatbot_intents.yml`)
    *   **Verdict:** **False Positive.**
    *   *Reasoning:* Static data used to train bots or seed databases often resembles malicious input but is not executable code.
*   [ ] **Build / CI Scripts:** (e.g., `webpack.config.js`, `deploy.sh`)
    *   **Verdict:** **Low/Informational.**
    *   *Reasoning:* Unless this script generates an HTML report that is viewed by an admin, XSS is rarely relevant here.
*   [ ] **Production Code:** (e.g., Controllers, Views, Utilities, Helpers)
    *   **Verdict:** **True Positive (High Priority).**
    *   *Reasoning:* If this code processes user input and renders it to a browser, it is a critical risk.

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow these steps to validate the vulnerability.

1.  **Identify the "Sanitization" Logic:**
    Look at the flagged line. Is the developer using a simple replace function?
    *   *Example (Vulnerable):* `const safeInput = userInput.replace(/<script>/g, "");`
    *   *Why:* This only removes `<script>`. It misses `<img onerror=...>` or `<a href="javascript:...">`.
    *   *Example (Vulnerable):* `input.replaceAll("<", "&lt;")`
    *   *Why:* This is better, but if the context is inside an attribute (e.g., `<div class="${input}">`), simply escaping `<` is insufficient.

2.  **Trace the Source (Input):**
    Where does the variable come from?
    *   Is it user input (query param, form body, header)? -> **High Risk.**
    *   Is it from a database (which may contain user input)? -> **High Risk.**
    *   Is it a hardcoded string or internal system constant? -> **Low Risk.**

3.  **Trace the Sink (Output):**
    Where does the "cleaned" string go?
    *   Does it enter a "Dangerous Sink" that renders raw HTML?
        *   JavaScript: `.innerHTML`, `outerHTML`, `document.write()`, React's `dangerouslySetInnerHTML`, Vue's `v-html`.
    *   If the manual sanitization is applied, but the data is subsequently passed to a *secure* sink (like `.innerText` or `.textContent`), the risk is mitigated, but the code smell remains.

4.  **Evaluate the "Filter" Strength:**
    If the developer is using a Regex, try to mentally bypass it.
    *   Did they forget case sensitivity? (`<SCRIPT>` vs `<script>`)
    *   Did they forget attributes? (`onload`, `onerror`, `onmouseover`)
    *   Did they allow dangerous schemes? (`javascript:alert(1)`)
    *   *Mentor Note:* If you can think of *one* way to bypass it, mark it as Vulnerable. Do not try to fix their Regex for them.

## 4. Remediation Advice
**The Golden Rule:** Never write your own sanitizer.

**Recommended Fix:**
Replace the manual string manipulation logic with a standard, maintained library dedicated to HTML sanitization.

*   **For JavaScript/Node.js:**
    Use **DOMPurify**.
    ```javascript
    import DOMPurify from 'dompurify';
    // Instead of input.replace(...)
    const clean = DOMPurify.sanitize(dirtyInput);
    ```

*   **For Python:**
    Use **Bleach** (or the newer Rust-based **nh3**).
    ```python
    import bleach
    clean_html = bleach.clean(dirty_input)
    ```

*   **For Java:**
    Use the **OWASP Java Encoder** or **OWASP Java HTML Sanitizer**.

*   **For Modern Frameworks (React, Vue, Angular):**
    Rely on the framework's auto-escaping.
    *   *React:* Use `{variable}` instead of `dangerouslySetInnerHTML`.
    *   *Vue:* Use `{{ variable }}` instead of `v-html`.

## 5. References
*   **OWASP Top 10:** [A03:2021 – Injection](https://owasp.org/Top10/A03_2021-Injection/)
*   **OWASP Cheat Sheet:** [XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
*   **CWE-79:** [Improper Neutralization of Input During Web Page Generation ('Cross-site Scripting')](https://cwe.mitre.org/data/definitions/79.html)
*   **CWE-116:** [Improper Encoding or Escaping of Output](https://cwe.mitre.org/data/definitions/116.html)