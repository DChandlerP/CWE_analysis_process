Here is the triage guide. As your mentor, I want you to pay close attention to Section 3. The most common mistake junior researchers make with this vulnerability is flagging *every* instance of `Math.random()`. We only care if that randomness protects something sensitive.

***

# Usage of weak Pseudo-Random Number Generator (PRNG) Triage Guide

## 1. Vulnerability 101
Computers are deterministic—they are built to follow instructions, not to be unpredictable. Because of this, standard random number functions (like `Math.random()` in JS, `random()` in Python, or `rand()` in C) are actually **Pseudo-Random**.

These functions use mathematical formulas (algorithms) initialized by a "seed" value (often the current timestamp). If an attacker can guess the seed or observe enough output from the generator, they can mathematically predict **every future number** that generator will create.

**Why is this dangerous?**
If you use a predictable generator to create:
*   Password reset tokens
*   Session IDs
*   Cryptographic keys
*   Multi-Factor Authentication (MFA) codes

...an attacker can predict those values and bypass your authentication or encryption, effectively taking over accounts or decrypting private data.

## 2. Context Evaluation (The "Is it Real?" Check)
Before analyzing the code logic, look at the **file path and purpose**. We do not want to block a build because a unit test uses `Math.random` to generate a dummy username.

Use this checklist to categorize the file:

*   **Production Code (High Priority):**
    *   [ ] Does the file handle Authentication, Authorization, Cryptography, or Payment logic?
    *   [ ] Is this a utility helper file (e.g., `utils/stringGenerator.js`) used by backend services?
    *   *Action:* Move to Step 3 immediately.

*   **CI/CD & DevOps Scripts (Medium/Low Priority):**
    *   [ ] Is this a Terraform, Kubernetes, or Docker setup script?
    *   [ ] Is the randomness used to generate temporary resource names (e.g., `bucket-name-xyz123`) to avoid collisions?
    *   *Action:* Usually a **False Positive** or "Won't Fix" (Accepted Risk), as predictable bucket names rarely lead to compromise unless they are meant to be secret URLs.

*   **Test/Training Data (False Positive):**
    *   [ ] Is the file inside a `test/`, `spec/`, `mock/`, or `fixtures/` directory?
    *   [ ] Is this a seeding script for a local database?
    *   [ ] Is this logic for an AI/Chatbot selecting a random greeting from a list (e.g., "Hello" vs "Hi")?
    *   *Action:* Mark as **False Positive** (Not Exploitable). Tests often *require* weak/fixed-seed randomness so that bugs can be reproduced reliably.

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow this logic to confirm the vulnerability.

1.  **Identify the Source:** Locate the function flagged by Cycode (e.g., `java.util.Random`, `Math.random()`, Python `random`).
2.  **Trace the Sink (The Usage):** Variable tracking is key. What happens to the random number?
    *   *Scenario A:* It generates a CSRF token, API Key, password, or encryption salt.
        *   **Verdict: True Positive (Critical).**
    *   *Scenario B:* It selects a random background color for the UI or sorts a list of featured products randomly.
        *   **Verdict: False Positive (Functional Use Only).** Predictability here causes no security impact.
    *   *Scenario C:* It implements "Jitter" (adding random delays to API retries to prevent server overload).
        *   **Verdict: False Positive.** Weak randomness is acceptable for load balancing.
3.  **Check for "Home-brewed" Seeding:**
    *   Does the code attempt to make the weak generator "stronger" by multiplying it by `Date.now()`?
    *   **Verdict: True Positive.** This is still cryptographically weak and predictable.
4.  **Verify the Library:**
    *   Is the developer actually using a Cryptographically Secure (CSPRNG) library, but the scanner misidentified it? (e.g., Python's `secrets` module is safe; `random` is not).

## 4. Remediation Advice
The fix is **not** to write your own random algorithm. The fix is to switch libraries. You must recommend using a **Cryptographically Secure Pseudo-Random Number Generator (CSPRNG)**.

These libraries draw entropy from the Operating System (mouse movements, thermal noise, etc.) rather than a mathematical formula.

**Specific Recommendations by Language:**

*   **Java:** Replace `java.util.Random` with `java.security.SecureRandom`.
*   **Python:** Replace `import random` with `import secrets`.
*   **Node.js/JavaScript:** Replace `Math.random()` with `crypto.randomBytes()` or `window.crypto.getRandomValues()`.
*   **C# / .NET:** Use `System.Security.Cryptography.RandomNumberGenerator`.
*   **Golang:** Use `crypto/rand` (do not use `math/rand`).

## 5. References
*   **CWE-330:** Use of Insufficiently Random Values (The dictionary definition of this flaw).
*   **OWASP Top 10 - Cryptographic Failures:** Explains why weak crypto logic leads to breaches.
*   **NIST SP 800-90A:** (Advanced) Official standard for random number generation.