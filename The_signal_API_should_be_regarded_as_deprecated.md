Here is the triage guide for the `signal()` API policy.

As we discussed, when you see "Medium" severity findings involving deprecated APIs, it usually means the code functions, but it is fragile or insecure by design. With C/C++, relying on old standards is often the root cause of race conditions that attackers can exploit later.

***

# The signal() API should be regarded as deprecated Triage Guide

## 1. Vulnerability 101
The `signal()` function is the oldest method in C and C++ for handling asynchronous system events (signals), such as a user pressing `Ctrl+C` or the operating system demanding a process stop.

**Why is it dangerous?**
The behavior of `signal()` varies significantly across different versions of UNIX and Linux. It suffers from portability issues and, more importantly, **race conditions**.
1.  **Poor Portability:** On some systems, after a signal is handled, the handler resets to default. You have to re-register the handler *inside* the handler, creating a brief window where the signal is unhandled.
2.  **Race Conditions:** `signal()` does not allow you to block other signals while the current one is executing. This can lead to a situation where a signal interrupts critical operations (or itself), potentially corrupting memory or crashing the application.

We prefer the modern replacement, `sigaction()`, which provides consistent behavior and allows us to mask (block) other signals safely.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the syntax, look at the file path and purpose. Deprecated APIs are technical debt, but their urgency depends on where they live.

### Checklist:
*   **Production Code (High Priority):**
    *   Is this file part of the core application binary, daemon, or embedded firmware?
    *   Files ending in `.c`, `.cpp`, `.cc`, or headers `.h` included in the build.
    *   *Verdict:* **True Positive.** These must be refactored to ensure system stability and security.
*   **CI/CD Pipeline Scripts (Medium Priority):**
    *   Is this a helper C program compiled only to test the build environment?
    *   *Verdict:* **Review.** If the script is critical for release, fix it. If it’s a throwaway diagnostic tool, it may be acceptable risk (mark as Won't Fix or Low).
*   **Test/Training Data (Low Priority / False Positive):**
    *   Is the file located in `tests/`, `fixtures/`, or a third-party library vendor folder (e.g., `vendor/legacy_lib/`)?
    *   Is this a "Hello World" or tutorial file (e.g., `examples/signal_test.c`)?
    *   *Verdict:* **False Positive / Won't Fix.** We generally do not refactor vendor code or unit test fixtures unless they are causing crashes in the test pipeline.

## 3. Step-by-Step Triage Logic
Follow these steps to determine if the code requires remediation.

1.  **Verify Language & Function:**
    *   Ensure the code is actually C or C++. (Note: Python also has a `signal` library, but this policy specifically targets the C API deprecation).
    *   Confirm the call is actually the system function `signal(...)` and not a custom function with the same name.

2.  **Analyze the Handler Intent:**
    *   Look at the second argument: `signal(SIGINT, handler_function);`
    *   **Scenario A:** The argument is `SIG_IGN` (Ignore) or `SIG_DFL` (Default).
        *   *Risk:* Low. While `sigaction` is still preferred, setting a signal to "Ignore" using `signal()` is generally portable and safe enough for non-critical tools.
    *   **Scenario B:** The argument is a custom function (e.g., `handle_quit`).
        *   *Risk:* **Medium/High.** This is where the danger lies. If that custom function modifies global variables or performs I/O, the inconsistencies of `signal()` implementation across OS versions make this a valid finding.

3.  **Check for "One-Shot" Behavior:**
    *   Does the code logic rely on the signal handler remaining active permanently?
    *   If the code is running on a System V-derived legacy OS (or older Linux kernels), `signal()` might reset to default after one use. If the developer didn't account for this, the application will crash on the second signal.
    *   *Action:* If intended for cross-platform use, this is a **True Positive**.

4.  **Confirm Lack of Blocking:**
    *   Does the handler modify data structures that are also used by the main program loop?
    *   Since `signal()` doesn't block other interrupts, a race condition here can corrupt that data.
    *   *Action:* **True Positive**.

## 4. Remediation Advice
The industry standard is to replace `signal()` with `sigaction()`. This is part of the POSIX standard and allows precise control over signal behavior.

**Vulnerable Code:**
```c
#include <signal.h>

void my_handler(int signum) {
    // Handle signal
}

int main() {
    // Non-portable, prone to race conditions
    signal(SIGINT, my_handler); 
    return 0;
}
```

**Secure Fix:**
```c
#include <signal.h>
#include <string.h>

void my_handler(int signum) {
    // Handle signal
}

int main() {
    struct sigaction sa;
    
    // Clear the struct to ensure no garbage values
    memset(&sa, 0, sizeof(sa));
    
    sa.sa_handler = my_handler;
    
    // Ideally, use sa_sigaction for access to context info if needed, 
    // but sa_handler mimics the simple signal() logic.
    
    // Block other signals while this one runs (prevent race conditions)
    sigfillset(&sa.sa_mask); 
    
    // Use sigaction instead of signal
    sigaction(SIGINT, &sa, NULL);
    
    return 0;
}
```

## 5. References
*   **CWE-676:** Use of Potentially Dangerous Function
*   **SEI CERT C Coding Standard (SIG30-C):** Call to signal() inside a signal handler
*   **Man Pages:** [sigaction(2)](https://man7.org/linux/man-pages/man2/sigaction.2.html) - explains the flags and portability improvements.