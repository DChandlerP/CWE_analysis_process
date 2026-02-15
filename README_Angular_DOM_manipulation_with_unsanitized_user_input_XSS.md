Here is the triage guide. As your mentor, I want you to pay close attention to Section 3—Angular is secure by default, so when this alert triggers, it usually means a developer explicitly tried to bypass safety mechanisms.

***

# Angular DOM manipulation with unsanitized user input (XSS) Triage Guide

## 1. Vulnerability 101
Angular is designed to be "secure by default." When you bind data to a template (e.g., `{{ variable }}`), Angular treats it as unsafe and automatically sanitizes it to prevent code execution.

However, this vulnerability appears when a developer intentionally bypasses that protection or modifies the Document Object Model (DOM) directly. If an attacker controls the data entering that bypassed area, they can inject malicious scripts. This is **Cross-Site Scripting (XSS)**.

**Why is it dangerous?**
If successful, an attacker can execute arbitrary JavaScript in the victim's browser. This allows them to steal session cookies (account takeover), redirect the user to phishing sites, or perform actions on the application on behalf of the victim.

## 2. Context Evaluation (The "Is it Real?" Check)
Before analyzing the code logic, determine the file's purpose. SAST tools often flag test files or build scripts which pose no security risk to the final application.

Use this checklist to classify the finding:

*   [ ] **Production Code (High Priority):**
    *   File extensions: `.ts` (TypeScript) or `.html` (Templates).
    *   Location: usually inside `src/app/`, `src/libs/`, or component directories.
    *   **Action:** Proceed to Step 3 immediately.

*   [ ] **Test Code (False Positive):**
    *   File extensions: `.spec.ts` or `test.ts`.
    *   Location: `__tests__` directories or next to components.
    *   Context: Look for usage of `TestBed` or generic mock data strings.
    *   **Action:** Mark as **False Positive** (Test Code). XSS in a unit test cannot hurt a user.

*   [ ] **Build/CI Scripts (Low Priority / Contextual):**
    *   Location: `scripts/`, `tools/`, or root directory config files.
    *   Context: These scripts run on the build server, not the user's browser.
    *   **Action:** Review for supply chain risks, but this is usually **Not Exploitable** regarding Client-Side XSS.

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow these steps to verify the vulnerability.

1.  **Identify the Sink (The Dangerous Function)**
    Look for where the data is being rendered. In Angular, common dangerous sinks include:
    *   **`[innerHTML]="..."`**: Binding HTML directly.
    *   **`ElementRef.nativeElement.innerHTML = ...`**: Direct DOM manipulation (bypassing Angular entirely).
    *   **`DomSanitizer.bypassSecurityTrustHtml(...)`**: Explicitly telling Angular "Trust me, this is safe."
    *   **`document.write()`** or **`document.getElementById()...`**: Vanilla JS DOM manipulation inside an Angular component.

2.  **Trace the Source (The Input)**
    Where does the variable assigned to the sink come from?
    *   **User Input:** URL parameters, form inputs, API responses (database content), cookies. -> **High Risk.**
    *   **Hardcoded String:** `const html = '<b>Bold</b>';` -> **False Positive.**
    *   **Internal Constant:** Data defined entirely within the frontend code that the user cannot influence. -> **False Positive.**

3.  **Check for Sanitization**
    Does the data pass through a cleaner before hitting the sink?
    *   **No Sanitization:** The raw input goes straight to `innerHTML` or `bypassSecurityTrustHtml`. -> **True Positive.**
    *   **Angular Default:** The developer uses standard interpolation `{{ user_input }}`. -> **False Positive** (Angular handles this automatically).
    *   **Custom/Library Sanitization:** The developer uses a library like `DOMPurify.sanitize(input)` *before* passing it to the sink. -> **False Positive** (Safe if implemented correctly).

4.  **Verify the Bypass Context**
    If you see `bypassSecurityTrust...`, ask: "Is this strictly necessary?"
    *   If they are bypassing security just to render a bold string or a link, it is a misuse of the framework and should be flagged.

## 4. Remediation Advice
When communicating with the developer, avoid simply saying "fix it." Provide these specific Angular-centric solutions:

**Option A: Use Default Binding (Preferred)**
If the content is text, do not use `innerHTML`. Use standard interpolation.
```html
<!-- Secure -->
<p>{{ userInput }}</p>
```

**Option B: Sanitize before Bypassing (If HTML is required)**
If the application *must* render HTML (e.g., a rich text editor output), use a dedicated sanitization library like **DOMPurify** before marking it as trusted.

```typescript
import { SecurityContext } from '@angular/core';
import DOMPurify from 'dompurify';

// ... inside component
const cleanHTML = DOMPurify.sanitize(dirtyInput);
this.trustedHtml = this.sanitizer.bypassSecurityTrustHtml(cleanHTML);
```

**Option C: Avoid Direct DOM Access**
Avoid using `ElementRef` to set `innerHTML`. It bypasses Angular's lifecycle and security checks. Use Angular templates instead.

## 5. References
*   **Angular Security Guide:** [Angular - Security](https://angular.io/guide/security#xss) (The official documentation on XSS prevention).
*   **OWASP XSS:** [Cross Site Scripting (XSS)](https://owasp.org/www-community/attacks/xss/)
*   **CWE-79:** [Improper Neutralization of Input During Web Page Generation](https://cwe.mitre.org/data/definitions/79.html)
*   **CWE-116:** [Improper Encoding or Escaping of Output](https://cwe.mitre.org/data/definitions/116.html)