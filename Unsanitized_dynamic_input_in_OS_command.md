Here is the triage guide drafted specifically for the "Unsanitized dynamic input in OS command" policy.

***

# Unsanitized dynamic input in OS command Triage Guide

## 1. Vulnerability 101

**What is this?**
In plain English, this vulnerability is known as **OS Command Injection**. It happens when an application takes data provided by a user (like a username, a filename, or a search term) and pastes it directly into a system command line instruction without checking if the data is safe.

**Why is it dangerous?**
It is one of the most dangerous vulnerabilities in software (RCE - Remote Code Execution).
Imagine a robot that follows your voice commands. You tell it: "Say hello to **Bob**."
If the robot is vulnerable, an attacker could say: "Say hello to **Bob; then set the house on fire.**"
Instead of just saying hello, the robot executes the malicious command.

In a web application, this allows an attacker to take full control of the server, steal all data, delete databases, or use the server to attack others.

## 2. Context Evaluation (The "Is it Real?" Check)

Before diving into the complex code logic, we need to understand **where** this code lives. SAST tools scan everything, but not everything is a security risk.

Use this checklist to categorize the finding:

*   **Production Code (Web/API/Backend/Desktop App)**
    *   *Definition:* Source code that is compiled/interpreted and deployed to a live environment where users interact with it.
    *   *Action:* **High Priority.** Proceed immediately to Step 3.
*   **CI/CD Pipeline & Build Scripts**
    *   *Definition:* Shell scripts (`.sh`), Makefiles, Dockerfiles, or CI configurations (GitHub Actions, Jenkins) used to build the software.
    *   *Action:* **Medium Priority (Supply Chain Risk).** While this isn't usually reachable by an external web user, verify if a developer could modify this input via a Pull Request to compromise the build server.
*   **Test Code / Mock Data / Training Data**
    *   *Definition:* Files located in folders named `tests/`, `spec/`, `fixtures/`, or huge JSON/CSV files used for training AI models.
    *   *Action:* **Likely False Positive.**
        *   Check: Is this code actually deployed?
        *   Check: Does the test use hardcoded strings? (e.g., `assert(system("echo hello") == 0)`).
        *   If yes, mark as **False Positive** (Reason: "Test code not reachable in production").

## 3. Step-by-Step Triage Logic

If the context determines the code is relevant, follow these logical steps to verify vulnerability:

1.  **Identify the "Sink" (The Execution Point)**
    *   Look at the line flagged by Cycode.
    *   Is it calling a function that executes OS commands?
    *   *Examples:* `os.system()`, `subprocess.Popen(shell=True)`, `child_process.exec()`, `Runtime.getRuntime().exec()`.
    *   *Decision:* If the function does not execute OS commands, mark as **False Positive**.

2.  **Identify the Source (The Input)**
    *   Trace the variable being passed to the Sink backward. Where did it come from?
    *   **External Source (Vulnerable):** HTTP parameters, Headers, Cookies, Database results (second-order injection), File uploads.
    *   **Hardcoded Source (Safe):** String literals (e.g., `cmd = "ls -la"`).
    *   *Decision:* If the input is purely hardcoded and unchangeable by a user/admin, mark as **False Positive**.

3.  **Analyze Data Flow (The Connection)**
    *   Does the user input get concatenated (glued) directly into the command string?
    *   *Vulnerable Pattern:* `"ping " + userInput` or `f"ping {userInput}"`.
    *   *Decision:* If string concatenation is used to build the command with user input, this is likely **True Positive**.

4.  **Check for Sanitization (The Filter)**
    *   Is there code *between* the Source and the Sink that cleans the data?
    *   **Bad Sanitization:** "Blacklisting" specific characters (e.g., removing `;`). Hackers can almost always bypass these (using `|`, `&`, `$()`, etc.).
    *   **Good Sanitization:** "Whitelisting" (e.g., regex ensuring the input contains *only* alphanumeric characters `^[a-zA-Z0-9]+$`).
    *   *Decision:* If there is no validation, or only "Bad Sanitization," confirm as **True Positive**.

5.  **Check for Parameterization (The Safe Mode)**
    *   Is the code using an array/list format to pass arguments?
    *   *Safe Pattern:* `subprocess.run(["ls", "-l", userInput])` (Note: `shell=False` is implied or set).
    *   *Vulnerable Pattern:* `subprocess.run("ls -l " + userInput, shell=True)`.
    *   *Decision:* If the arguments are separated in a list/array and shell interpretation is disabled, mark as **False Positive** (or "Safe Pattern").

## 4. Remediation Advice

When advising developers on fixing this, propose solutions in this order of preference:

1.  **Avoid OS Commands Entirely (Best Practice)**
    *   Use native language libraries instead of shelling out.
    *   *Example:* Instead of running `rm -rf`, use Python's `shutil.rmtree()`. Instead of `mkdir`, use `fs.mkdir()`.

2.  **Disable Shell Interpretation (The Standard Fix)**
    *   If you *must* use an OS command, prevent the interpreter (bash/cmd) from parsing special characters.
    *   **Python:** Use `subprocess.run(["cmd", "arg1", input_var], shell=False)`.
    *   **Node.js:** Use `child_process.execFile()` instead of `exec()`.
    *   **Go:** Use `exec.Command("cmd", "arg1")`.

3.  **Strict Allow-listing (Last Resort)**
    *   If you must use shell features (like pipes `|`), you strictly validate the input against a regex that only permits safe characters (usually just alphanumeric). Never try to block-list "bad" characters; you will miss one.

## 5. References

*   **OWASP Top 10:** [A03:2021 – Injection](https://owasp.org/Top10/A03_2021-Injection/)
*   **CWE Definition:** [CWE-78: Improper Neutralization of Special Elements used in an OS Command](https://cwe.mitre.org/data/definitions/78.html)
*   **OWASP Cheat Sheet:** [OS Command Injection Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)