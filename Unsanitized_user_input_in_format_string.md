Here is the triage guide as requested. Remember, as you review these findings, you are looking for the data flow: **Source** (User Input) to **Sink** (Format Function).

***

# Unsanitized user input in format string Triage Guide

## 1. Vulnerability 101
**What is it?**
A Format String Vulnerability occurs when an application takes input from a user (like a username, a search query, or a log entry) and passes it directly to a function that expects a specific "format" to structure its output.

In languages like C or C++, functions like `printf` look for special characters (like `%s`, `%d`, `%x`, or `%n`) to decide how to display data. If a user inputs these characters and the code doesn't expect them, the user can trick the program into treating their input as commands rather than just text.

**Why is it dangerous?**
This is a High severity issue because it allows an attacker to interact with the computer's memory directly.
1.  **Information Leak:** An attacker can use `%x` to read data from the memory stack (potentially revealing passwords or keys).
2.  **Crash (DoS):** An attacker can try to access memory that doesn't exist, causing the application to crash.
3.  **Remote Code Execution (RCE):** In severe cases (using `%n`), an attacker can write data to memory, potentially hijacking the program to run malicious code.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, check *where* this code lives. We prioritize actual security risks over bad practice in non-critical files.

**Check the file path and purpose:**

*   **[ ] Production Code (High Priority)**
    *   Does this file run in the live application?
    *   Examples: API controllers, backend services, embedded firmware, logging utilities, or CLI tools used by customers/admins.
    *   *Action:* Proceed immediately to Step 3.

*   **[ ] CI/CD Pipeline Scripts (Medium/Review)**
    *   Is this a script used only during the build process?
    *   *Risk:* Supply Chain. If an attacker can manipulate input (e.g., a Pull Request title) that gets logged by this script during a build, they might exploit the build server.
    *   *Action:* Triage, but note the context is the build environment, not the production app.

*   **[ ] Test/Training Data (False Positive)**
    *   Is this a unit test, a mock file, or a fixture?
    *   Examples: `tests/`, `spec/`, `fixtures/`, or huge JSON/Text files used to train chatbots or ML models.
    *   *Action:* Mark as **Not Exploitable / False Positive**. We do not fix vulnerabilities in test code unless it runs in a privileged environment.

## 3. Step-by-Step Triage Logic
Follow this logical flow to verify the finding.

1.  **Identify the Sink (The Function)**
    *   Locate the function highlighted by the SAST tool. Common sinks include:
        *   C/C++: `printf`, `fprintf`, `sprintf`, `snprintf`, `syslog`, `vprintf`.
        *   Python: `logging` calls (if formatted improperly), extremely rare `eval` based formatting.
        *   Java: `System.out.format`, `String.format` (less severe, usually just crashes, but still a bug).

2.  **Analyze the Arguments**
    *   Look at the **first argument** inside the function.
    *   **Safe Pattern:** `printf("%s", user_input);`
        *   Here, the first argument is a hardcoded string (`"%s"`). The user input is treated strictly as data. **(False Positive)**.
    *   **Vulnerable Pattern:** `printf(user_input);`
        *   Here, the user input *becomes* the format string. The computer will try to parse `%` characters inside `user_input`. **(Potential True Positive)**.

3.  **Trace the Source (Taint Analysis)**
    *   If you found a "Vulnerable Pattern" in Step 2, you must find where that variable comes from.
    *   **Scenario A (Hardcoded):** `char *msg = "Hello World"; printf(msg);`
        *   The variable is constant. The user cannot change it. **(False Positive / Code Smell)**.
    *   **Scenario B (User Controlled):**
        *   Does the variable come from an HTTP request?
        *   Command line argument (`argv`)?
        *   File read?
        *   Database result?
    *   If the user controls the string content, this is a **True Positive**.

4.  **Check for Sanitization**
    *   Did the developer try to "clean" the input before using it?
    *   *Note:* It is very difficult to manually sanitize format strings correctly. Unless they are using a strict allow-list of characters (e.g., alphanumeric only), "sanitization" attempts usually fail. If the user input is used as the format string, it is almost always vulnerable.

## 4. Remediation Advice
When verifying a True Positive, provide the developer with the following fix instructions.

**The Golden Rule:**
Never use user input as the *format string* (the first argument). Always use a format specifier.

**Vulnerable Code (Do Not Use):**
```c
// If user_input is "%x %x", this leaks memory
printf(user_input); 
```

**Secure Fix:**
```c
// The input is forced to be treated as a string literal
printf("%s", user_input); 
```

**For Logging (Best Practice):**
If using a logging library (like `syslog`), do not concatenate strings into the format argument.
```c
// Secure
syslog(LOG_INFO, "User login attempt: %s", username);
```

## 5. References
*   **CWE-134:** Use of Externally-Controlled Format String (The definitive definition).
*   **OWASP:** [Format String Attack](https://owasp.org/www-community/attacks/Format_string_attack)
*   **SEI CERT C Coding Standard:** [FIO30-C. Exclude user input from format strings](https://wiki.sei.cmu.edu/confluence/display/c/FIO30-C.+Exclude+user+input+from+format+strings)