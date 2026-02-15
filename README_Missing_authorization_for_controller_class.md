Here is the triage guide formatted as requested.

***

# Missing authorization for controller class Triage Guide

## 1. Vulnerability 101
**What is it?**
Think of a "Controller" class as a door to a specific room in an application (like an API endpoint that deletes users or views financial data). This vulnerability means the SAST scanner found a door that doesn't have a "Keep Out" sign or a lock on it. It appears that any user—even an anonymous one—can access the functions inside this class.

**Why is it dangerous?**
If a controller lacks authorization checks, it leads to **Broken Access Control**.
*   **Vertical Privilege Escalation:** A standard user can access admin functions.
*   **Information Disclosure:** An unauthenticated user can view sensitive data.
*   **Data Integrity Loss:** Unauthorized users might be able to create, update, or delete records.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, verify where this file lives. SAST scanners often flag test files that are intentionally insecure. Use this checklist:

*   **[ ] Production Code (High Priority)**
    *   Does the file live in standard source paths? (e.g., `src/main/java`, `app/controllers`, `api/routes`).
    *   Does the class define an API endpoint accessible over the network?
    *   *Action:* Proceed to **Step 3**.

*   **[ ] CI/CD Pipeline Scripts (Review for Supply Chain Risks)**
    *   Is this a standalone script used for internal automation or deployment?
    *   Does it expose an endpoint that acts as a webhook?
    *   *Action:* If it is an internal tool exposed to the internet, treat as Production. If it runs locally within a transient build container, lower the priority.

*   **[ ] Test/Training Data (False Positive Candidate)**
    *   Does the file path contain `test`, `spec`, `mock`, `fixtures`, or `demo`?
    *   Is this a "Mock Controller" created specifically to test logic without the friction of login screens?
    *   *Action:* **Mark as False Positive (Won't Fix)**. We do not require authorization on unit tests.

## 3. Step-by-Step Triage Logic
If the file is Production Code, follow these steps to verify the vulnerability. SAST tools often miss "invisible" security layers.

1.  **Check for Class-Level Annotations:**
    Look at the top of the class definition. Are there annotations that enforce security?
    *   *Spring Boot:* `@PreAuthorize`, `@Secured`, or custom security annotations.
    *   *ASP.NET Core:* `[Authorize]`.
    *   *NestJS:* `@UseGuards(AuthGuard)`.
    *   *Result:* If present, verify the role is correct (e.g., `ROLE_ADMIN`). If correct, this is a **False Positive**.

2.  **Check for Base Class Inheritance:**
    Does the controller extend a parent class? (e.g., `public class AdminController extends SecureBaseController`).
    *   Go to the definition of the parent class (`SecureBaseController`).
    *   Does the parent class have the authorization logic/annotations mentioned in Step 1?
    *   *Result:* If the parent handles it, the child inherits it. This is a **False Positive**.

3.  **Check Global/Middleware Configuration (The "Invisible" Fix):**
    Many modern frameworks handle security in a separate configuration file, not in the controller itself.
    *   Search the codebase for security configs (e.g., `SecurityFilterChain` in Java, `Startup.cs` in C#).
    *   Look for URL pattern matching (e.g., `.requestMatchers("/api/admin/**").hasRole("ADMIN")`).
    *   *Result:* If the URL path of the flagged controller is covered by a global "Deny All" or specific role requirement in the config, this is a **False Positive**.

4.  **Verify Public Intent:**
    Is this endpoint *supposed* to be public?
    *   Examples: Login pages, Registration endpoints, Health checks (`/health`), Public documentation.
    *   *Result:* If the business logic requires this to be public, mark as **False Positive (Intentional)** or **Accept Risk**.

5.  **Confirm the Vulnerability:**
    If there are no annotations, no parent security, no global config covering this route, and the data is sensitive:
    *   *Result:* **True Positive**. Proceed to Remediation.

## 4. Remediation Advice
The goal is to ensure explicitly defined access control. We prefer **Deny By Default**.

**Recommended Fix:**
Apply authorization checks at the **Class Level** so that all methods within the controller are protected by default. If specific methods need to be public, override them individually.

**Example (Spring Boot):**
```java
// VULNERABLE
@RestController
@RequestMapping("/api/sensitive")
public class SensitiveController { ... }

// FIXED
@RestController
@RequestMapping("/api/sensitive")
@PreAuthorize("hasRole('USER')") // Applies to all methods inside
public class SensitiveController { ... }
```

**Example (ASP.NET Core):**
```csharp
// VULNERABLE
public class AccountController : Controller { ... }

// FIXED
[Authorize] // Requires authenticated user for all actions
public class AccountController : Controller { ... }
```

## 5. References
*   **OWASP Top 10:** [A01:2021 – Broken Access Control](https://owasp.org/Top10/A01_2021-Broken_Access_Control/)
*   **CWE-862:** [Missing Authorization](https://cwe.mitre.org/data/definitions/862.html)
*   **CWE-285:** [Improper Authorization](https://cwe.mitre.org/data/definitions/285.html)
*   **Cheat Sheet:** [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)