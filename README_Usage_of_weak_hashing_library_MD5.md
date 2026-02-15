Hello! As we discuss this finding, remember: my job is not just to tell you *what* to fix, but to teach you *how* to think about the risk. MD5 findings are very common, and a large portion of them are actually acceptable risks or false positives depending on the context.

Here is the triage process document. Please save this to our internal knowledge base.

***

# Usage of weak hashing library (MD5) Triage Guide

**Policy Name:** Usage of weak hashing library (MD5)
**Default Severity:** Medium

## 1. Vulnerability 101
MD5 (Message Digest Algorithm 5) is a cryptographic hash function that takes input data and creates a fixed-size string of characters (a "fingerprint").

**Why is it dangerous?**
Think of MD5 as a fingerprint scanner that is easily fooled. It is considered "broken" by modern standards for two main reasons:
1.  **Collision Vulnerabilities:** Attackers can intentionally create two different files (e.g., a benign contract and a malicious script) that result in the exact same MD5 hash. This breaks data integrity checks.
2.  **Speed:** MD5 is mathematically too simple and fast to compute. This makes it incredibly easy for attackers to "brute-force" or crack hashed passwords using modern hardware.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, look at the **file path** and **file type**. We need to determine if a vulnerability here actually exposes the organization to risk.

Use this checklist to categorize the finding:

*   **Production Code:** (Priority: **High**)
    *   Is this file part of the application logic deployed to customers or internal servers?
    *   Examples: `src/auth/`, `backend/utils/`, `lib/crypto/`.
    *   *Action:* Proceed immediately to Step 3.

*   **CI/CD Pipeline Scripts:** (Priority: **Medium/High**)
    *   Is this a script used to build, package, or deploy the app?
    *   Examples: `deploy.sh`, `Makefile`, `.github/workflows/`.
    *   *Risk:* If MD5 is used here to verify the integrity of a downloaded library, an attacker could supply a malicious library with a matching hash (collision).
    *   *Action:* Triage carefully.

*   **Test/Training Data:** (Priority: **Low / False Positive**)
    *   Is the code explicitly for testing?
    *   Examples: `tests/`, `spec/`, `fixtures/`, `mock_data/`.
    *   *Context:* Developers often use MD5 in unit tests to verify that a function returns a deterministic output, or within test fixtures for legacy systems.
    *   *Action:* Usually marked as **Won't Fix** or **False Positive**, unless the test code is actually deployed to production.

## 3. Step-by-Step Triage Logic
Once you have confirmed the code is relevant (Production or Pipeline), follow these logical steps to determine the true severity.

1.  **Identify the Data Being Hashed**
    *   Look at the variable passed into the MD5 function.
    *   **Is it a Password?** -> **CRITICAL**. Stop here. This is a major security flaw.
    *   **Is it a Security Token/API Key?** -> **HIGH**.
    *   **Is it a File (for Integrity)?** -> **MEDIUM**. If this validates a software update or a library, it must be upgraded.
    *   **Is it a File (for ID generation)?** -> **LOW/ACCEPTABLE**. If MD5 is used simply to generate a unique filename (e.g., caching an image based on its content) and not for security verification, this is often acceptable.

2.  **Check for "Non-Cryptographic" Usage**
    *   Some external services *require* MD5.
    *   **Gravatar:** Uses MD5 hashes of email addresses to fetch profile pictures. This is an unavoidable industry standard for that specific service.
    *   **ETags/Cache-Control:** Web servers often use MD5 to track if a file has changed for browser caching.
    *   *Verdict:* If the usage is strictly for caching or formatting data for a third-party API that requires MD5 (and not for securing data), mark as **Acceptable Risk**.

3.  **Check for Legacy Compatibility**
    *   Is this code communicating with a legacy system (e.g., a 15-year-old mainframe) that strictly requires MD5?
    *   *Verdict:* If yes, this cannot be "fixed" without replacing the legacy system. Mark as **Acceptable Risk** but ensure it is documented.

4.  **Verify the Import**
    *   Ensure the code is actually *using* the library. Sometimes imports are flagged even if the function is never called.

## 4. Remediation Advice
If the triage confirms this is a valid security risk, provide the following advice to the developer:

**General Data Integrity (Files, checksums, signatures):**
> "Replace MD5 with a secure hashing algorithm such as **SHA-256** or **SHA-3**. These algorithms are currently resistant to collision attacks."

**Password Storage:**
> "Do not use general-purpose hashes like MD5, SHA-1, or even SHA-256 for passwords. You must use a specialized Work-Factor algorithm designed to be slow, such as **Argon2id**, **bcrypt**, or **PBKDF2**."

**If it is a Non-Security Use Case (e.g., internal file naming):**
> "While MD5 is acceptable for non-security unique ID generation, we recommend switching to **SHA-256** to prevent SAST noise and future confusion."

## 5. References
*   **OWASP Top 10 - Cryptographic Failures:** [A02:2021 – Cryptographic Failures](https://owasp.org/Top10/A02_2021-Cryptographic_Failures/)
*   **CWE Definition:** [CWE-327: Use of a Broken or Risky Cryptographic Algorithm](https://cwe.mitre.org/data/definitions/327.html)
*   **CWE Specific:** [CWE-328: Use of Weak Hash](https://cwe.mitre.org/data/definitions/328.html)