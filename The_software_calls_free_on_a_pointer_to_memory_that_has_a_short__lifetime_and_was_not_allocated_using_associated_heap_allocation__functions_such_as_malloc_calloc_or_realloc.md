# The software calls free() on a pointer to memory that has a short lifetime and was not allocated using associated heap allocation functions such as malloc(), calloc(), or realloc(). Triage Guide

## 1. Vulnerability 101

**What is this?**
In C and C++, memory management is manual. There are two main places where data lives: the **Stack** (short-term memory for local variables) and the **Heap** (long-term memory manually requested by the programmer).

The function `free()` is exclusively designed to return memory to the **Heap** manager. It expects the pointer you give it to have specific metadata (headers) sitting right before the memory address, which tells the allocator how large the block is.

This vulnerability occurs when code tries to `free()` a pointer that points to the **Stack** (e.g., a local variable) or the **Data Segment** (global variables).

**Why is it dangerous?**
When you pass a non-heap pointer to `free()`, the memory allocator tries to read the metadata that *should* be there but isn't. It ends up interpreting your actual data as memory management instructions.

1.  **Heap Corruption:** The allocator writes data to where it thinks the "next free block" is, effectively overwriting parts of your program's memory with garbage.
2.  **Crash (Denial of Service):** This almost always results in an immediate segmentation fault or abort.
3.  **Arbitrary Code Execution:** In sophisticated exploits, attackers can manipulate the data on the stack so that when `free()` tries to "fix" the heap, it actually overwrites a function pointer or return address, allowing the attacker to take control of the application.

## 2. Context Evaluation (The "Is it Real?" Check)

Before diving into the code logic, determine if the file itself poses a security risk. Use this checklist:

*   **Production Code (High Priority):**
    *   [ ] Is the file part of the compiled binary or library? (Extensions: `.c`, `.cpp`, `.cc`, `.h`, `.hpp`).
    *   [ ] Does this code handle user input or external data?
    *   *Verdict:* If checked, proceed to Step 3 immediately.

*   **CI/CD Pipeline & Build Scripts (Low Risk for this specific issue):**
    *   [ ] Is this a helper script used only during the build process?
    *   *Verdict:* While generally bad practice, a crash in a build script usually just fails the build rather than exposing a production vulnerability. Mark as **Low/Info** unless the script processes untrusted input.

*   **Test/Training Data (False Positive Candidate):**
    *   [ ] Is the file inside a `tests/`, `spec/`, `mock/`, or `fixtures/` directory?
    *   [ ] Is the code specifically testing error handling (e.g., `EXPECT_CRASH(free(&local_var))`)?
    *   *Verdict:* If this is test code, this is likely a **False Positive** or **Won't Fix**. We do not fix security vulnerabilities in test suites unless they are exploitable during the testing phase itself.

## 3. Step-by-Step Triage Logic

Follow this logic flow to determine if the finding is a True Positive.

**1. Locate the `free(ptr)` call.**
Find the specific line flagged by Cycode where `free()` is called. Identify the variable being freed (let's call it `target_ptr`).

**2. Trace `target_ptr` to its origin.**
Scroll up. Where was `target_ptr` defined?

*   **Scenario A: The Stack Variable (True Positive)**
    ```c
    int x = 10;
    int *target_ptr = &x; // Points to stack
    free(target_ptr);     // VULNERABLE
    ```
    *If `target_ptr` is assigned the address of a local variable using `&`, mark as **Confirmed Vulnerability**.*

*   **Scenario B: The Array Decay (True Positive)**
    ```c
    char buffer[64];      // Stack array
    free(buffer);         // VULNERABLE
    ```
    *If `target_ptr` is a local array, mark as **Confirmed Vulnerability**.*

*   **Scenario C: The Offset Pointer (True Positive)**
    ```c
    char *ptr = malloc(100);
    free(ptr + 10);       // VULNERABLE
    ```
    *If `target_ptr` is a heap pointer but has been incremented/modified before freeing, `free()` will not find the metadata header. Mark as **Confirmed Vulnerability**.*

*   **Scenario D: The Valid Allocation (False Positive)**
    ```c
    char *target_ptr = (char *)malloc(100);
    free(target_ptr);     // SAFE
    ```
    *If `target_ptr` comes directly from `malloc`, `calloc`, `realloc`, or `strdup`, mark as **False Positive**.*

**3. Analyze Complex Control Flow.**
Sometimes the pointer comes from a function argument.
*   *Action:* Check the callers of the function.
    *   If *any* caller passes a stack address: **True Positive**.
    *   If *all* callers strictly pass heap addresses: **False Positive**.

**4. Check for Conditional Assignments.**
Does the code look like this?
```c
if (condition) {
    ptr = malloc(10);
} else {
    ptr = &stack_var;
}
free(ptr); // VULNERABLE depending on path
```
*If there is **any** execution path where a stack address reaches `free()`, it is a vulnerability.*

## 4. Remediation Advice

**For the Developer:**

The fix depends on the intention of the code.

1.  **If the memory is local (Stack):**
    Remove the `free()` call completely. Stack variables are automatically cleaned up when the function returns (when they go out of scope). You do not need to manually manage them.

    ```c
    // BAD
    char buf[100];
    // ... use buf ...
    free(buf); 
    
    // GOOD
    char buf[100];
    // ... use buf ...
    // No free() needed; happens automatically.
    ```

2.  **If the variable must persist or is large:**
    Change the allocation strategy to use the Heap explicitly so that `free()` is valid.

    ```c
    // FIX
    char *buf = (char *)malloc(100);
    if (!buf) handle_error();
    // ... use buf ...
    free(buf);
    ```

3.  **If using C++:**
    Avoid raw pointers and manual memory management entirely. Use Smart Pointers.
    ```cpp
    // MODERN FIX
    std::unique_ptr<char[]> buf(new char[100]);
    // No free() required; unique_ptr handles it.
    ```

## 5. References

*   **CWE-590:** Free of Memory not on the Heap - [Link](https://cwe.mitre.org/data/definitions/590.html)
*   **CWE-763:** Release of Invalid Pointer or Reference - [Link](https://cwe.mitre.org/data/definitions/763.html)
*   **SEI CERT C Coding Standard (MEM34-C):** Only free memory allocated dynamically - [Link](https://wiki.sei.cmu.edu/confluence/display/c/MEM34-C.+Only+free+memory+allocated+dynamically)