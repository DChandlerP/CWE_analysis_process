Here is the triage guide as requested. Remember, as you review these findings, you are looking for the point where data becomes code.

***

# Unsanitized user input in format string detected Triage Guide

## 1. Vulnerability 101
**What is this?**
A Format String Vulnerability occurs when an application accepts input from a user and passes it directly to a formatting function (like `printf` in C/C++, `String.format` in Java, or `fmt.Printf` in Go) as the *format template* rather than as data.

**Why is it dangerous?**
In many languages (especially C/C++), formatting functions look for special characters (like `%s`, `%x`, or `%n`) to determine how to display data. If a user inputs these characters and the code treats them as commands, the user can force the application to:
1.  **Crash:** By accessing invalid memory addresses (Denial of Service).
2.  **Leak Data:** By reading values off the stack that were not intended to be displayed (Information Disclosure).
3.  **Execute Code:** In severe cases (specifically in C/C++ using `%n`), an attacker can write data to arbitrary memory addresses, leading to full system compromise.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into code analysis, determine the environment where this code resides. Use this checklist to prioritize your effort:

*   **Production Code (High Priority):**
    *   Does this file handle live user traffic, API requests, or external file parsing?
    *   Is this a backend service written in C, C++, or Go? (These are highest risk).
    *   *Action:* Proceed to Step 3 immediately.

*   **CI/CD Pipeline Scripts (Medium Priority):**
    *   Is this a build script printing commit messages or branch names?
    *   *Risk:* If an attacker can create a branch name like `%x%x%x`, they might crash the build agent or leak environment variables from the build logs.
    *   *Action:* Verify if the input (e.g., git commit hash/message) is trusted.

*   **Test/Training Data (Low Priority / False Positive):**
    *   Is the file located in `tests/`, `fixtures/`, `mock/`, or `examples/`?
    *   Is this a JSON/YAML file used to train a chatbot or LLM? (SAST often flags text containing `%s` in training datasets erroneously).
    *   *Action:* If the code is not executable or acts only as a test fixture, mark as **False Positive** or **Won't Fix**.

## 3. Step-by-Step Triage Logic
Follow these steps to trace the data flow and confirm the vulnerability.

1.  **Identify the Sink:** Locate the highlighted line of code. Look for functions like `printf`, `fprintf`, `sprintf`, `syslog`, `String.format`, or `fmt.Printf`.
2.  **Check the Argument Position:**
    *   **Vulnerable Pattern:** Is the *first* argument (the format string) a variable?
        *   Example: `printf(userInput);`
    *   **Safe Pattern:** Is the *first* argument a hardcoded string, and the variable follows it?
        *   Example: `printf("User said: %s", userInput);`
    *   *Decision:* If it matches the **Safe Pattern**, mark as **False Positive**. If it matches the **Vulnerable Pattern**, proceed to step 3.
3.  **Trace the Source:** Where does the variable come from?
    *   Is it hardcoded upstream (e.g., `const msg = "Hello";`)? -> **False Positive**.
    *   Does it come from an HTTP request, database, command-line argument, or user upload? -> **True Positive**.
4.  **Check for Sanitization:**
    *   Is there logic ensuring the input contains no formatting characters (e.g., `%`) before it reaches the sink?
    *   *Note:* Allow-listing (validating input matches a strict pattern) is preferred over block-listing characters.
5.  **Language Specific Check:**
    *   **Python:** `print(f"{user_input}")` is generally safe from memory corruption but might be an injection risk if inside an `eval()`.
    *   **C/C++:** Any variable format string is a critical risk.
    *   **Java/Go:** Less likely to allow memory overwrites, but highly likely to cause crashes (DoS) or information leaks.

## 4. Remediation Advice
The Golden Rule of formatting: **Never use user input as the format string.**

**Standard Fix:**
Rewrite the code to use a constant format string (usually `"%s"`) and pass the user input as an argument.

**Vulnerable Code (Do not do this):**
```c
// C Example
char *user_input = get_input();
printf(user_input); 
```

**Fixed Code (Do this):**
```c
// C Example
char *user_input = get_input();
printf("%s", user_input); 
```

**Java Example Fix:**
*   Change `System.out.printf(userInput);`
*   To `System.out.printf("%s", userInput);` or simply `System.out.println(userInput);`

## 5. References
*   **CWE-134:** [Use of Externally-Controlled Format String](https://cwe.mitre.org/data/definitions/134.html)
*   **OWASP:** [Format String Attack](https://owasp.org/www-community/attacks/Format_string_attack)
*   **SEI CERT C Coding Standard:** [FIO30-C. Exclude user input from format strings](https://wiki.sei.cmu.edu/confluence/display/c/FIO30-C.+Exclude+user+input+from+format+strings)