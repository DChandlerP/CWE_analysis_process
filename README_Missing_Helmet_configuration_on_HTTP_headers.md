# Missing Helmet configuration on HTTP headers Triage Guide

## 1. Vulnerability 101

**What is it?**
When a web browser requests a page from a server, the server responds with content (HTML/JSON) and metadata called **HTTP Headers**. These headers tell the browser how to behave—for example, whether to allow the page to be embedded in an `<iframe>`, or whether to enforce HTTPS.

Node.js frameworks (like Express.js) do not set these security headers by default. Furthermore, they often include headers that leak information, such as `X-Powered-By: Express`, which tells attackers exactly what software stack you are running.

**Why is it dangerous?**
"Helmet" is a middleware package that automatically sets these headers to secure defaults. Without Helmet (or manual header configuration), the application is vulnerable to:
*   **Clickjacking:** Attackers can embed your site in an invisible frame to trick users into clicking buttons.
*   **Reconnaissance:** Leaked version headers help attackers match known exploits to your specific server version.
*   **Protocol Downgrade:** Without HSTS headers, users are susceptible to Man-in-the-Middle (MITM) attacks.
*   **Cross-Site Scripting (XSS):** While Helmet isn't a silver bullet for XSS, headers like X-XSS-Protection provide a layer of defense in older browsers.

---

## 2. Context Evaluation (The "Is it Real?" Check)

Before we dig into the code, we must determine if the file flagged actually serves live traffic. SAST tools often flag *any* file that looks like an Express server, even if it's just a test.

**Checklist:**

*   **Production Code (High Priority):**
    *   Is this the main entry point of the application (e.g., `app.js`, `server.js`, `index.js`)?
    *   Is this file deployed as a web service or API?
    *   *Verdict:* **True Positive.** Proceed to Triage Logic.

*   **CI/CD Pipeline Scripts (Low Priority / Supply Chain):**
    *   Is this a script used only during build time (e.g., a local dev server script in `scripts/start-dev.js`)?
    *   Does this server expose itself to the public internet? Usually, build scripts run on localhost inside a container.
    *   *Verdict:* **Likely Informational.** Unless this script spins up a permanent dashboard exposed to the web, this is usually acceptable risk.

*   **Test/Training Data (False Positive):**
    *   Is the file located in `test/`, `spec/`, or `__mocks__/`?
    *   Is the code setting up a temporary server just to run unit tests (e.g., using `supertest`)?
    *   *Verdict:* **False Positive.** We do not need security headers on ephemeral servers created solely for running unit tests. Mark as "Won't Fix" or "Not Applicable."

---

## 3. Step-by-Step Triage Logic

Once you have confirmed this is a production file, use the following logic to verify if the vulnerability exists.

1.  **Identify the Framework:**
    *   Verify the code is actually using a Node.js web framework (Express, Connect, or Koa).
    *   *Check:* Look for `const express = require('express')` or `import express from 'express'`.
    *   *If not a web server:* If this is just a script processing files without listening on a port, Helmet is irrelevant. Mark as **False Positive**.

2.  **Locate the App Initialization:**
    *   Find where the app is defined (e.g., `const app = express();`).

3.  **Search for Helmet Implementation:**
    *   Search the file for `helmet`.
    *   *Look for:* `app.use(helmet())`.
    *   *Note:* It might be imported under a different name, though this is rare. Look at the `require` statements.

4.  **Verify Scope and Placement:**
    *   **Placement:** Is `app.use(helmet())` placed *early* in the middleware chain? It should ideally be one of the first things initialized.
    *   **Scope:** Is it applied globally (`app.use`) or only on specific routes? Global is the standard requirement.

5.  **Check for Manual Configuration (Alternative Fixes):**
    *   Sometimes developers set headers manually instead of using Helmet.
    *   Search for `res.setHeader` or `app.disable('x-powered-by')`.
    *   *Analysis:* If they are manually setting strict HSTS, CSP, and frame-options, the risk is technically mitigated. However, using Helmet is preferred for maintainability.
    *   *Verdict:* If manual headers are comprehensive, this is **Mitigated**. If only one header is set (e.g., only hiding `x-powered-by`), the finding is valid.

---

## 4. Remediation Advice

To fix this issue, the developer should install the `helmet` package and apply it as global middleware in the application entry point.

**Step 1: Install the package**
```bash
npm install helmet --save
```

**Step 2: Apply in code (Express.js example)**

```javascript
const express = require('express');
const helmet = require('helmet'); // Import Helmet

const app = express();

// Use Helmet!
// This should be added near the top of your middleware stack
app.use(helmet()); 

app.get('/', (req, res) => {
  res.send('Secure headers are now active!');
});

app.listen(3000);
```

**Note on Configuration:**
The default `helmet()` configuration is sufficient for most applications. However, if the application loads external scripts or images, the Content Security Policy (CSP) module within Helmet may block them. In that case, the developer may need to configure the CSP specifically rather than removing Helmet entirely.

---

## 5. References

*   **Helmet.js Official Documentation:** [https://helmetjs.github.io/](https://helmetjs.github.io/)
*   **Express.js Security Best Practices:** [https://expressjs.com/en/advanced/best-practice-security.html#use-helmet](https://expressjs.com/en/advanced/best-practice-security.html#use-helmet)
*   **OWASP Secure Headers Project:** [https://owasp.org/www-project-secure-headers/](https://owasp.org/www-project-secure-headers/)