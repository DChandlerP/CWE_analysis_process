Here is the triage guide for the **Unsanitized user input in file path** policy.

---

# Unsanitized user input in file path Triage Guide

## 1. Vulnerability 101
**What is this?**
Also known as "Path Traversal" or "Directory Traversal," this vulnerability occurs when an application uses data provided by a user to construct a file path for reading or writing.

**Why is it dangerous?**
Imagine your application is intended to read files only from a `/images/` folder. If the code takes a filename directly from a user (e.g., `?file=profile.png`), a malicious user could input `../../etc/passwd` (on Linux) or `..\..\windows\win.ini` (on Windows).

The `../` characters tell the operating system to step *back* up the directory tree. This allows the attacker to escape the intended directory and access sensitive system files, configuration files, or source code. If the application writes files, this could allow an attacker to overwrite critical system files, leading to Remote Code Execution (RCE).

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into code tracing, you must determine if the file location warrants a security investigation. SAST tools often flag *any* file operation, even harmless ones.

Use this checklist to categorize the finding:

*   **Production Code (High Priority):**
    *   [ ] Does this file live in `src/`, `app/`, `lib/`, `controllers/`, or API route handlers?
    *   [ ] Is this code deployed to a live server where external users interact with it?
    *   *Verdict:* If yes, proceed to **Section 3** immediately.

*   **CI/CD Pipeline Scripts (Medium/Review Priority):**
    *   [ ] Is this a `.github/workflow`, `Jenkinsfile`, or a script inside a `scripts/deploy` folder?
    *   [ ] Does the input come from a Pull Request title, branch name, or an artifact controlled by a contributor?
    *   *Verdict:* This is a **Supply Chain Risk**. If an attacker can modify the input (e.g., via a PR) to traverse paths during the build, they might exfiltrate secrets from your build server. Review needed.

*   **Test/Training Data (Low Priority / False Positive):**
    *   [ ] Does the file live in `tests/`, `spec/`, `__tests__/`, or `fixtures/`?
    *   [ ] Is this code part of a local data seeding script or custom chatbot training data (`dataset/`, `corpus/`) that is processed offline by developers only?
    *   *Verdict:* Usually **False Positive**. Vulnerabilities in test files are generally not exploitable because they do not run on the production server exposing an interface to attackers. You can usually dismiss these unless the test data is somehow exposed publicly.

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow this logical flow to confirm the vulnerability.

1.  **Identify the "Source" (The User Input):**
    *   Look at the variable flagged by Cycode.
    *   Trace it backward. Does it originate from an untrusted source?
    *   *Examples:* HTTP Query parameters (`req.query`), JSON body, HTTP Headers, URL path parameters, or database results (if the DB is populated by users).

2.  **Identify the "Sink" (The File Operation):**
    *   Where is this variable finally used?
    *   *Examples:* `fs.readFile()`, `open()`, `include()`, `new File()`, `ZipFile()`.

3.  **Trace the Path:**
    *   Does the data flow from **Source** to **Sink**?
    *   Is the user input concatenated directly into a path string?
        *   *Vulnerable:* `var path = "/var/www/data/" + userInput;`
        *   *Vulnerable:* `f string: open(f"/data/{user_input}")`

4.  **Check for Sanitization (The Critical Step):**
    *   Does the code validate or clean the input *before* it hits the Sink?
    *   **Bad Sanitization (Still Vulnerable):** simple "replace" functions like `.replace('../', '')` (Attackers can bypass this with `....//`).
    *   **Good Sanitization (Not Vulnerable):**
        *   Does it use `basename()`? (Strips directory info, leaving only the filename).
        *   Does it cast the input to an Integer or UUID? (Impossible to traverse directories with just numbers).
        *   Is there an "Allow-list" checking if the input matches a specific set of allowed filenames?

5.  **Final Verification:**
    *   If there is a path from Source to Sink **AND** there is no robust sanitization = **True Positive**.

## 4. Remediation Advice
If you confirm this is a True Positive, provide the following advice to the developer:

**1. Indirect Object References (Best Practice)**
Do not use user input directly in file paths. Instead, map user input (like an ID) to a server-side filename.
*   *Bad:* `GET /download?file=report.pdf`
*   *Good:* `GET /download?id=123` (Server looks up ID 123 -> `report.pdf`).

**2. Validate against an Allow-list**
If the filenames are known, ensure the input matches one of them exactly.
```python
allowed_files = ["profile.png", "header.png"]
if user_input not in allowed_files:
    raise SecurityException("Invalid file")
```

**3. Canonicalize and Check Prefix (If dynamic paths are required)**
Resolve the path to its absolute location and check that it starts with the intended directory.
*   **Python Example:**
    ```python
    import os
    base_dir = os.path.abspath("/safe/directory")
    # Join the path
    requested_path = os.path.abspath(os.path.join(base_dir, user_input))
    # Check if the result still starts with the base_dir
    if not requested_path.startswith(base_dir):
        raise ValueError("Path traversal attempted")
    ```
*   **Node.js Example:** Use `path.basename(userInput)` to strip any directory characters before joining.

## 5. References
*   **OWASP:** [Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)
*   **CWE-22:** [Improper Limitation of a Pathname to a Restricted Directory ('Path Traversal')](https://cwe.mitre.org/data/definitions/22.html)
*   **CWE-73:** [External Control of File Name or Path](https://cwe.mitre.org/data/definitions/73.html)