Here is the triage guide. As your mentor, I’ve drafted this to help you build a mental model for how Command Injection works and how to filter out noise from actual critical risks.

***

# Unsanitized user input in OS command Triage Guide

## 1. Vulnerability 101
**What is it?**
This vulnerability, formally known as **OS Command Injection**, occurs when an application takes data from an untrusted source (like a user form, HTTP header, or API parameter) and passes it directly to a system shell command without validation.

**Plain English Analogy:**
Imagine you call a receptionist and ask them to write down a message for a colleague. Instead of just writing the message, the receptionist follows any instruction you give them. If you say, "Tell Bob hello, and then pull the fire alarm," the receptionist pulls the alarm.

**Why is it dangerous?**
This is often a **Critical** severity issue. If an attacker can inject OS commands, they can usually achieve **Remote Code Execution (RCE)**. This means they can:
*   Read or delete files on the server.
*   Steal environment variables (AWS keys, DB passwords).
*   Pivot to other servers in the internal network.
*   Install malware or crypto miners.

## 2. Context Evaluation (The "Is it Real?" Check)
Before you dive into the code flow, look at the **filename** and **file path**. SAST tools scan everything; your job is to prioritize based on where the code runs.

**Checklist:**

*   **[ ] Is this Production Code? (High Priority)**
    *   *Indicators:* `src/`, `app/`, `lib/`, `controllers/`, `services/`.
    *   *Action:* Treat as Critical. Immediate triage required.

*   **[ ] Is this CI/CD or Build Script? (Supply Chain Risk)**
    *   *Indicators:* `.github/workflows`, `Jenkinsfile`, `Makefile`, `deploy.sh`, `terraform/`.
    *   *Action:* Verify where the input comes from. If the input is controlled by a developer (internal) it is lower risk. If the input comes from a Pull Request title or external webhook, it is **Critical** (this creates a "Poisoned Pipeline" attack vector).

*   **[ ] Is this Test or Training Data? (Likely False Positive)**
    *   *Indicators:* `tests/`, `spec/`, `fixtures/`, `examples/`, `mock/`, files ending in `_test.py` or `.spec.js`.
    *   *Context:* Test files often execute shell commands to set up or tear down test environments (e.g., `rm -rf /tmp/test_db`).
    *   *Action:* Mark as **False Positive** or **Won't Fix** unless the test infrastructure itself exposes a service to the internet.

## 3. Step-by-Step Triage Logic
If the file is in **Production** or a risky **CI/CD** script, follow this logic flow to confirm the vulnerability.

1.  **Identify the Sink (The Execution Point):**
    Look at the highlighted line. Is it actually executing a shell command?
    *   *Examples:* `os.system()`, `subprocess.Popen(shell=True)`, `exec()`, `Runtime.getRuntime().exec()`.
    *   *Note:* If the function is just logging the string or printing it, it is not Command Injection.

2.  **Trace the Source (The Input):**
    Where does the variable inside the sink come from? Trace it backward.
    *   *Risky Sources:* HTTP Request parameters (`req.query`), API inputs, Form data, Database results (second-order injection), or File uploads.
    *   *Safe Sources:* Hardcoded strings, internal configuration constants not accessible by users.

3.  **Analyze the Data Flow (Taint Analysis):**
    Does the data go from **Source** to **Sink** without being cleaned?
    *   *Vulnerable:* `cmd = "ping " + user_input; os.system(cmd)`
    *   *Safe (Parameterization):* `subprocess.run(["ping", user_input])` (Here, the OS treats the input as a string, not a command).

4.  **Check for Sanitization/Validation:**
    Did the developer try to fix it before the sink?
    *   *Weak Sanitization:* Removing spaces or the word "script." (Attackers can bypass this easily).
    *   *Strong Validation:* Comparing against a strict allowlist (e.g., `if user_input not in ["option1", "option2"]: return error`).

5.  **Final Verdict:**
    *   **True Positive:** User input reaches a shell command execution function, and the command is constructed via string concatenation/interpolation.
    *   **False Positive:** The input is hardcoded, strictly allow-listed, or the function does not actually execute system commands.

## 4. Remediation Advice
When you communicate this to the developer, specific advice is better than generic advice.

**Preferred Fix: Avoid the Shell Entirely**
Use language-specific libraries instead of OS commands.
*   *Bad:* `os.system("rm " + filename)`
*   *Good:* `os.remove(filename)` (Python)
*   *Bad:* `exec("tar -cvf " + file)`
*   *Good:* Use a `TarFile` or `Zip` library.

**Alternative Fix: Parameterization (If you MUST use the shell)**
Pass arguments as a list/array, not a string. This prevents the OS from interpreting special characters (like `;`, `|`, `&&`) as commands.
*   *Vulnerable (Python):*
    ```python
    subprocess.call("grep " + search_term + " file.txt", shell=True)
    ```
*   *Secure (Python):*
    ```python
    # shell=False is usually default, but good to be explicit
    subprocess.call(["grep", search_term, "file.txt"], shell=False)
    ```

**Last Resort: Strict Allowlisting**
If the command must be dynamic, validate the input against a strict list of allowed values (Regular Expressions usually fail here).

## 5. References
*   **CWE-78:** [Improper Neutralization of Special Elements used in an OS Command ('OS Command Injection')](https://cwe.mitre.org/data/definitions/78.html)
*   **OWASP:** [Command Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)
*   **PortSwigger/Web Security Academy:** [OS Command Injection Examples](https://portswigger.net/web-security/os-command-injection)