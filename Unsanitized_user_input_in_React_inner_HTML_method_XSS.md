Here is the triage process document. As your mentor, I have designed this to help you think through the risk rather than just checking boxes. Read through the logic carefully; understanding *how* React handles the DOM is key to mastering this finding.

***

# Unsanitized user input in React inner HTML method (XSS) Triage Guide

## 1. Vulnerability 101
React is famous for being "secure by default." When you render a variable in React using standard JSX (e.g., `<div>{userInput}</div>`), React automatically escapes the content. This means if a user tries to inject a script, React converts it to plain text, rendering it harmless.

However, React provides an escape hatch called `dangerouslySetInnerHTML`. As the name suggests, this method bypasses React's protection and renders raw HTML directly into the Document Object Model (DOM).

**Why is this dangerous?**
If an application accepts data from an untrusted source (like a user comment, URL parameter, or third-party API) and feeds it directly into `dangerouslySetInnerHTML`, an attacker can inject malicious JavaScript. This is known as **Cross-Site Scripting (XSS)**. If that script executes in a victim's browser, the attacker can steal session cookies, impersonate the user, or deface the application.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into code tracing, look at the **file path** and **repository context**. Not all occurrences pose a security risk. Use this checklist to categorize the finding:

*   **Production Code (High Priority):**
    *   Files located in `src/`, `components/`, `pages/`, or `app/`.
    *   Code that is bundled and deployed to a user-facing web application.
    *   *Action:* Proceed immediately to Step 3.

*   **CI/CD Pipeline Scripts (Review for Supply Chain/Internal Risks):**
    *   While React is rarely used in shell scripts, you may find this in internal dashboards or build reports generated via Node.js/React.
    *   *Action:* Determine who accesses this output. If it's an internal-only dashboard displaying git commit messages or external PR data, it is still a valid XSS risk (Internal XSS), though slightly lower severity than public-facing code.

*   **Test/Training Data (False Positive):**
    *   Files inside `__tests__`, `spec/`, `stories/` (Storybook), or `fixtures/`.
    *   Files named `mockData.js` or similar.
    *   Chatbot training datasets (JSON/CSV) that look like HTML but are not executable code.
    *   *Action:* Mark as **False Positive** or **Won't Fix**. XSS cannot trigger inside a static unit test file or mock data fixture.

## 3. Step-by-Step Triage Logic
If the code is in **Production**, follow this logical flow to confirm vulnerability.

1.  **Locate the Sink:** Find the usage of `dangerouslySetInnerHTML`. It usually looks like this:
    ```javascript
    <div dangerouslySetInnerHTML={{ __html: variableName }} />
    ```

2.  **Identify the Source (Trace the Variable):** Look at `variableName`. Where did it come from?
    *   **Hardcoded String:** Is it strictly static text? (e.g., `const variableName = "<b>Bold</b>";`).
        *   *Verdict:* **False Positive**. (Safe).
    *   **User Input:** Does it come from `props`, `state`, URL parameters (`useParams`), or a form input?
        *   *Verdict:* **Potential True Positive**.
    *   **API Response:** Does it come from a fetch request to a backend?
        *   *Verdict:* **Potential True Positive** (unless the backend is strictly trusted to return clean HTML).

3.  **Check for Sanitization (The "Filter" Check):**
    Trace the variable from Source to Sink. Is the data cleaned before it enters the `dangerouslySetInnerHTML` prop?
    *   Look for libraries like **DOMPurify**.
    *   *Example of Safe Code:*
        ```javascript
        import DOMPurify from 'dompurify';
        // ...
        const cleanHTML = DOMPurify.sanitize(dirtyInput);
        <div dangerouslySetInnerHTML={{ __html: cleanHTML }} />
        ```
    *   *Verdict:* If DOMPurify (or a similar reputable library) is used correctly, mark as **False Positive** (Mitigated).

4.  **Check for "Home-brewed" Regex:**
    *   Is the developer trying to clean the HTML using standard `.replace(/<script>/g, "")`?
    *   *Verdict:* **True Positive**. Custom Regex is almost always bypassable. Treat this as vulnerable.

5.  **Final Determination:**
    *   If the data originates from an untrusted source AND flows into the sink WITHOUT a robust sanitization library → **True Positive**.

## 4. Remediation Advice
When advising developers, prioritize avoiding the method entirely. If they must use it, they must sanitize the data.

**Option A: The Best Fix (Avoid Raw HTML)**
Refactor the code to use standard React rendering. React will handle the escaping automatically.
```javascript
// Vulnerable
<div dangerouslySetInnerHTML={{ __html: userInput }} />

// Fixed
<div>{userInput}</div>
```

**Option B: The Necessary Evil (Sanitization)**
If the application *must* render HTML (e.g., a rich text editor or a CMS content block), you must sanitize the input using a battle-tested library like **DOMPurify** before rendering it.

**Recommended Code Change:**
```javascript
import DOMPurify from 'dompurify';

function SafeComponent({ htmlContent }) {
  const sanitizedContent = DOMPurify.sanitize(htmlContent);
  return <div dangerouslySetInnerHTML={{ __html: sanitizedContent }} />;
}
```

## 5. References
*   **React Documentation:** [dangerouslySetInnerHTML](https://react.dev/reference/react-dom/components/common#dangerouslysetinnerhtml)
*   **OWASP:** [Cross Site Scripting (XSS) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
*   **CWE-79:** [Improper Neutralization of Input During Web Page Generation ('Cross-site Scripting')](https://cwe.mitre.org/data/definitions/79.html)
*   **NPM:** [DOMPurify Library](https://www.npmjs.com/package/dompurify)