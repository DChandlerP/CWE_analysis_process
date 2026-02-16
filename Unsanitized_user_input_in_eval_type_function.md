Here is the triage guide based on the Cycode policy provided. As your mentor, I have structured this to help you move past the "alert fatigue" and focus on the flow of data.

***

# Unsanitized user input in 'eval' type function Triage Guide

## 1. Vulnerability 101
In most programming languages (Python, JavaScript, Ruby, PHP, etc.), functions like `eval()`, `exec()`, or equivalent "dynamic execution" methods allow the program to treat a string of text as actual code and execute it immediately.

**Why is it dangerous?**
If an attacker can manipulate the string going into that function, they are no longer just using the application—they are **programming** it. This usually leads to **Remote Code Execution (RCE)**.
*   **Plain English:** It is like handing a stranger a notepad, asking them to write down instructions, and then your computer blindly obeying those instructions—even if the stranger writes "Delete all files" or "Send all passwords to me."

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code flow, look at the **filepath** and **repository context**. `eval` is dangerous, but legitimate use cases exist in testing and build environments. Use this checklist to categorize the finding:

*   **Production Code:** (High Priority 🚨)
    *   *File examples:* `src/`, `app/`, `api/`, `lib/`, `controllers/`.
    *   *Action:* Treat as a potential Critical incident. If this code runs on a server accessible by users, it is an immediate threat.
*   **CI/CD Pipeline Scripts:** (Medium-High Priority ⚠️)
    *   *File examples:* `.github/workflows`, `Jenkinsfile`, `Makefile`, `scripts/deploy.py`.
    *   *Action:* Review closely. While not directly user-facing, if an attacker can trigger a build (e.g., via a Pull Request) and inject code here, they can compromise our build server or leak secrets.
*   **Test/Training Data:** (Low Priority / False Positive 🟢)
    *   *File examples:* `tests/`, `spec/`, `fixtures/`, `__mocks__/`, or generic AI training datasets (e.g., `corpus.json`).
    *   *Action:* These are often False Positives. If `eval` is used to test a parser or execute a specific test case within a contained environment, it is likely safe. **However**, ensure the test framework itself isn't exposed to the public internet.

## 3. Step-by-Step Triage Logic
If the file is **Production Code** or a **Pipeline Script**, follow these logical steps to confirm the exploitability:

1.  **Identify the Sink:** Locate the `eval()` (or equivalent like `exec`, `setTimeout` with string, `Function()`) highlighted by the scanner.
2.  **Trace the Source (Taint Analysis):** Look at the variable inside the `eval`. follow it backward.
    *   **Hardcoded?** If the input is a constant string (e.g., `eval("2 + 2")`) or purely internal configuration that a user cannot touch, mark as **False Positive (Safe Usage)**.
    *   **User Input?** Does the data come from HTTP headers, URL parameters, JSON body, database results (second-order injection), or external files?
3.  **Check for Sanitization (The Trap):**
    *   *Mentorship Note:* You cannot "sanitize" input for `eval` safely using blocklists (e.g., removing `;` or `rm`). The language syntax is too flexible.
    *   **Validation:** Is there strict input validation (e.g., `parseInt()` or a strict Regex allow-list)? If yes, it *might* be mitigated, but it requires senior review.
    *   **No Validation:** If the user input flows directly into `eval` without strict casting/validation, mark as **True Positive**.
4.  **Determine Impact:**
    *   Can you see a path where a user could inject a system command (e.g., `import os; os.system('whoami')`)?

## 4. Remediation Advice
When communicating with developers, be firm but helpful. The goal is to remove the functionality, not just patch it.

**Preferred Fix: Refactor to Remove `eval`**
`eval` is almost never necessary. Suggest specific alternatives based on what the developer is trying to do:
*   **Mathematical operations:** Use a math parser library (e.g., `math.js`) instead of evaluating the string.
*   **JSON Parsing:** Use standard JSON parsers (e.g., `JSON.parse()` in JS or `json.loads()` in Python).
*   **Dynamic Property Access:** Use bracket notation (e.g., `obj[userInput]` instead of `eval('obj.' + userInput)`).

**Alternate Fix: Strict Validation (Last Resort)**
If `eval` is absolutely unavoidable (rare), the input must be strictly validated against a tight allow-list (e.g., "Input must be only digits"). **Do not try to sanitize bad characters; only allow known good characters.**

## 5. References
*   **OWASP Injection:** [OWASP Top 10 - A03:2021-Injection](https://owasp.org/Top10/A03_2021-Injection/)
*   **CWE-95:** [Improper Neutralization of Directives in Dynamically Evaluated Code ('Eval Injection')](https://cwe.mitre.org/data/definitions/95.html)
*   **CWE-94:** [Improper Control of Generation of Code ('Code Injection')](https://cwe.mitre.org/data/definitions/94.html)
*   **MDN Web Docs:** [Never use eval()!](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/eval#never_use_eval!)