Here is the triage guide for the "Unsanitized user input in HTTP send file request" policy. As your mentor, I’ve structured this to help you move from "tool says bad" to "I understand the risk."

***

# Unsanitized user input in HTTP send file request Triage Guide

## 1. Vulnerability 101
**What is this?**
This vulnerability is commonly known as **Path Traversal** (or Directory Traversal). Imagine a web application that allows users to download a document based on a parameter, like `?file=report.pdf`. The application takes that input and joins it with a base directory to open the file.

**Why is it dangerous?**
If the application does not "sanitize" (clean/verify) that input, a malicious user can input characters like `../` (dot-dot-slash) to escape the intended directory.

Instead of asking for `report.pdf`, an attacker might ask for `../../../../etc/passwd` (on Linux) or `..\..\windows\win.ini` (on Windows). If the code executes this blindly, the server will send sensitive system files, configuration data, or source code back to the attacker.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, look at the file path and repository context. SAST tools often flag anything that looks like `open(variable)` inside a web handler. We need to determine if this code is actually facing a threat.

### Context Checklist:

*   **[ ] Production Code (Critical)**
    *   Does this file live in `src/`, `app/`, `controllers/`, or `api/` directories?
    *   Is this part of the actual application deployed to a server?
    *   *Action:* **Prioritize this.** This is where real attacks happen.

*   **[ ] CI/CD Pipeline Scripts (Medium/Low)**
    *   Is this a Python/Bash script used in GitHub Actions, Jenkins, or deployment logic?
    *   Does the input come from an environment variable or a developer-controlled commit?
    *   *Action:* **Review for Supply Chain Risk.** While less likely to be exploited by an external user, ensure a malicious pull request couldn't use this script to exfiltrate secrets during a build.

*   **[ ] Test/Training Data (False Positive)**
    *   Is the file inside `tests/`, `spec/`, `fixtures/`, or `examples/`?
    *   Is this a script used to train a custom chatbot (e.g., loading local `.txt` files for vectorization)?
    *   *Action:* **Mark as Won't Fix / False Positive.** Test code often simulates a server or reads local mock files. Unless this test server is deployed to the internet (rare), it is not a vulnerability.

## 3. Step-by-Step Triage Logic
If you determined the code is **Production**, follow this logical flow to confirm the vulnerability.

1.  **Identify the Source (The Input)**
    *   Look for where the data enters the application.
    *   Examples: `req.query.filename`, `flask.request.args.get('file')`, `$_GET['doc']`.
    *   *Question:* Is the variable controlled by an external user?

2.  **Trace the Data Flow**
    *   Follow the variable from the Source.
    *   Does it get concatenated with other strings? (e.g., `base_path + user_input`)
    *   *Question:* Does the variable reach the "Sink" (the function sending the file, like `res.sendFile`, `flask.send_file`, or `fs.createReadStream`)?

3.  **Check for Validation (The Guard Rails)**
    *   **The Wrong Way:** Does the code simply replace `../` with an empty string? (Attackers can bypass this with `....//`).
    *   **The Right Way:** Does the code use `basename()` (strips path info) or check if the resolved path starts with the allowed directory?
    *   *Question:* Is there *effective* sanitization between the Source and the Sink?

4.  **Confirm the Sink**
    *   Is the function actually returning the file content to the user?
    *   Sometimes SAST flags code that just *logs* the filename or checks if a file *exists* (boolean return). While checking existence of arbitrary files is a minor risk (Information Disclosure), it is not as severe as sending the file content.

**Verdict Guide:**
*   **Vulnerable:** User input $\rightarrow$ No Validation/Weak Validation $\rightarrow$ File Sent to User.
*   **Safe:** User input $\rightarrow$ `basename()` or Canonical Path Check $\rightarrow$ File Sent to User.
*   **Safe:** User input determines an ID $\rightarrow$ ID mapped to hardcoded path $\rightarrow$ File Sent to User.

## 4. Remediation Advice
If the code is vulnerable, advise the developer to use one of the following strategies, ranked from best to acceptable.

**Option 1: Indirect Reference (Best Practice)**
Do not use user input to construct file paths. Instead, use a database ID or a token mapped to the file.
*   *User sends:* `?id=123`
*   *Server lookup:* `123` -> `/data/safe_dir/report.pdf`

**Option 2: Strict Allowlisting**
If the number of files is small, check the input against a list of known good filenames.
```python
if filename not in ['report.pdf', 'summary.txt']:
    raise Error("Invalid file")
```

**Option 3: Canonical Path Validation (Standard Fix)**
If you must allow dynamic filenames, you **must** resolve the path and check it against the base directory.

*Example (Python):*
```python
import os
from flask import abort

def safe_send(user_filename):
    base_dir = os.path.abspath("/var/www/uploads")
    # 1. Join the path
    requested_path = os.path.join(base_dir, user_filename)
    # 2. Resolve the absolute path (removes ../)
    real_path = os.path.realpath(requested_path)
    
    # 3. Check if the resolved path still starts with the base_dir
    if not real_path.startswith(base_dir):
        abort(403) # Attempted Traversal
        
    return send_file(real_path)
```

## 5. References
*   **OWASP:** [Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)
*   **CWE-22:** [Improper Limitation of a Pathname to a Restricted Directory ('Path Traversal')](https://cwe.mitre.org/data/definitions/22.html)
*   **CWE-73:** [External Control of File Name or Path](https://cwe.mitre.org/data/definitions/73.html)