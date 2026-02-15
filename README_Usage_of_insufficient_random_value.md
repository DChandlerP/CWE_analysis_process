# Usage of insufficient random value Triage Guide

## 1. Vulnerability 101

**What is it?**
Computers are deterministic machines—they are designed to follow instructions precisely. Generating a truly "random" number is actually quite difficult for them. Most standard programming libraries provide what we call **Pseudo-Random Number Generators (PRNGs)**. These functions (like `Math.random()` in JavaScript, `random()` in Python, or `rand()` in C) rely on a mathematical formula and a "seed" (often the current time).

**Why is it dangerous?**
Because PRNGs use a formula, their output is **predictable**. If an attacker knows the algorithm and can guess the seed (or observe enough previous outputs), they can predict every future number the program will generate.

If you use these predictable numbers for security purposes—like generating password reset tokens, session IDs, or encryption keys—an attacker can guess those values and hijack user accounts or decrypt sensitive data.

## 2. Context Evaluation (The "Is it Real?" Check)

Before you dive into the code logic, you must determine **where** this code lives. The severity of this finding depends entirely on the environment.

**Checklist:**

*   **Production Code:** (Priority: **High**)
    *   Is this file part of the application backend, authentication service, or business logic?
    *   *Verdict:* Treat this seriously. We must verify if the random value touches security features.

*   **CI/CD Pipeline Scripts:** (Priority: **Medium/Low**)
    *   Is this a Python or Bash script used only during the build process?
    *   *Verdict:* Generally lower risk, unless the script generates secrets (like API keys) that get baked into the final build.

*   **Test/Training Data:** (Priority: **False Positive**)
    *   Is the file located in a `/test/`, `/spec/`, `/fixtures/`, or `/mock/` directory?
    *   Is the code generating dummy data for a chatbot or ML model?
    *   *Verdict:* **False Positive.** It is perfectly acceptable to use standard random generators to shuffle test execution order or generate dummy user IDs for unit tests. These values are never used to secure real user data.

## 3. Step-by-Step Triage Logic

Once you have confirmed the code is destined for production, follow this logic flow to determine if it is a vulnerability.

1.  **Identify the Generator:**
    *   Locate the flagged line. Confirm it is using a standard PRNG (e.g., `java.util.Random`, `System.Random`, `Math.random()`, `rand()`).

2.  **Trace the Variable Usage (The "What is it for?" test):**
    *   Look at the variable storing the random value. Where does it go next?
    *   **Case A: Security-Sensitive Context (True Positive)**
        *   Is it used for a **Password** or **API Key**?
        *   Is it used for a **Session ID** or **Auth Token**?
        *   Is it used for a **CSRF Token**?
        *   Is it used as a **Nonce** or **Salt** in cryptography?
        *   Is it used to generate a **UUID** that must be unguessable (e.g., a magic link for email verification)?
        *   *Action:* Mark as **Confirmed Vulnerability**.

    *   **Case B: Benign Functionality (False Positive / Risk Accepted)**
        *   Is it used for **Load Balancing** (e.g., picking a random server)?
        *   Is it used for **UX/UI** (e.g., "Show a random tip of the day" or "Jittering" an animation)?
        *   Is it used for **A/B Testing** assignment?
        *   Is it used for **Monte Carlo simulations** or statistical sampling?
        *   *Action:* Mark as **False Positive** or **Won't Fix**. Note in the triage comment: *"Randomness used for non-security logic (UX/Statistics), predictability poses no risk."*

3.  **Check for Custom Seeding:**
    *   Sometimes developers try to "fix" weak randomness by adding complex seeds.
    *   *Rule of Thumb:* If they are still using the standard library (e.g., `new Random(complex_seed)`), it is **still vulnerable**. Do not accept custom seeding as a valid remediation for cryptographic requirements.

## 4. Remediation Advice

To fix this, the developer must switch from a **PRNG** to a **CSPRNG** (Cryptographically Secure Pseudo-Random Number Generator).

**General Recommendation:**
"Replace the standard random number generator with the language's specific cryptographic library. Do not attempt to write your own random number generator."

**Language-Specific Quick Fixes:**

*   **Java:** Use `java.security.SecureRandom` instead of `java.util.Random`.
*   **Python:** Use the `secrets` module (e.g., `secrets.token_hex()`) instead of the `random` module.
*   **Node.js/JavaScript:** Use `crypto.randomBytes()` or `window.crypto.getRandomValues()` instead of `Math.random()`.
*   **C#/.NET:** Use `System.Security.Cryptography.RandomNumberGenerator` instead of `System.Random`.
*   **Go:** Use `crypto/rand` instead of `math/rand`.

## 5. References

*   **CWE-330:** Use of Insufficiently Random Values
*   **CWE-338:** Use of Cryptographically Weak Pseudo-Random Number Generator (PRNG)
*   **OWASP Top 10:** Broken Access Control (often covers predictable tokens)
*   **OWASP Cheat Sheet:** [Cryptographic Storage Cheat Sheet - Secure Random Number Generation](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html#secure-random-number-generation)