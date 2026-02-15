Here is the triage process document tailored for the **Usage of weak hashing library (CRC32)** policy.

***

# Usage of weak hashing library (CRC32) Triage Guide

## 1. Vulnerability 101
**What is it?**
CRC32 (Cyclic Redundancy Check) is a checksum algorithm, **not** a cryptographic hash function. It was designed to detect accidental changes to raw data (like network noise corrupted a packet), not to protect against malicious tampering.

**Why is it dangerous?**
CRC32 is extremely fast, but it is also extremely weak.
1.  **High Collision Rate:** It is very easy to find two different inputs that produce the same CRC32 hash.
2.  **Predictability:** An attacker can easily modify a file or input in a specific way so that the CRC32 hash remains unchanged, or force the hash to match a target value.

If a developer uses CRC32 for **security purposes** (like hashing passwords, verifying digital signatures, or ensuring a file hasn't been hacked), the system is vulnerable to spoofing and integrity bypasses.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, determine where the file lives. Not every use of CRC32 is a security vulnerability; sometimes it's just a utility. Use this checklist to prioritize:

*   **Production Code (High Priority):**
    *   [ ] Does this file handle authentication, authorization, or sensitive data processing?
    *   [ ] Is this a core utility library used by the entire application?
    *   *Verdict:* If checked, proceed to **Step 3** immediately.

*   **CI/CD Pipeline Scripts (Medium Priority):**
    *   [ ] Is the script checking the integrity of a downloaded security tool or dependency?
    *   [ ] Is it just checking if a file transfer completed successfully?
    *   *Verdict:* If it is verifying a security artifact (like a signed binary), treat as **High Priority**. If it is a quick check for transfer errors, this is likely an **Accepted Risk**.

*   **Test/Training Data (Low Priority / False Positive):**
    *   [ ] Is the file located in a `/test/`, `/spec/`, or `/fixtures/` directory?
    *   [ ] Is the code simply testing that a CRC32 function works?
    *   [ ] Is this being used to generate random-looking but non-secure data for a localized chatbot or UI demo?
    *   *Verdict:* Usually a **False Positive**. We generally do not patch test code unless it leaks credentials.

## 3. Step-by-Step Triage Logic
Follow these steps to determine if the finding is a true vulnerability.

1.  **Identify the Intent:**
    Look at the variable name or the function wrapping the CRC32 call.
    *   *Suspicious:* `passwordHash`, `signature`, `auth_token`, `integrity_check`, `file_fingerprint`.
    *   *Benign:* `cache_key`, `bucket_index`, `zip_entry`, `etag`, `short_id`.

2.  **Determine the "Threat Model":**
    Ask: *Who are we trying to stop?*
    *   **Accidental Corruption:** If the code is meant to detect if a hard drive flipped a bit or a network packet dropped, CRC32 is **acceptable** (Not a Vulnerability).
    *   **Malicious Actor:** If the code is meant to detect if a hacker modified a file, or to hide a password, CRC32 is **vulnerable** (True Positive).

3.  **Trace the Usage (The "Security Sink" Check):**
    *   **Is it used for Hashing Secrets?**
        *   *Scenario:* `hash = crc32(password)`
        *   *Result:* **CRITICAL**. This is a plaintext equivalent.
    *   **Is it used for Integrity Verification?**
        *   *Scenario:* `if crc32(downloaded_file) != trusted_hash: raise Error`
        *   *Result:* **True Positive**. An attacker can swap the file and pad it to match the hash.
    *   **Is it used for Object Storage / Caching?**
        *   *Scenario:* `cache_map[crc32(filename)] = file_data`
        *   *Result:* **False Positive / Info**. This is likely done for performance (hash map keys). While collisions are annoying here, they usually aren't a security flaw unless it causes a Denial of Service.

4.  **Check for Legacy Constraints:**
    *   Is the code interacting with a legacy file format (like ZIP, GZIP, or PNG) that *requires* a CRC32 field by definition?
    *   *Result:* **Accepted Risk**. We cannot change the file format specification. Mark as "Won't Fix" or "By Design."

## 4. Remediation Advice
If you confirm this is a True Positive (used for security), advise the following:

**For Password Storage:**
> "Do not use general-purpose hashes for passwords. Switch to a dedicated work-factor algorithm like **Argon2id**, **Bcrypt**, or **PBKDF2**."

**For Integrity Checks / Signatures:**
> "CRC32 is not collision-resistant. Switch to a secure cryptographic hash function like **SHA-256** or **SHA-3**. If you need to verify the sender's identity, use **HMAC-SHA256**."

**For Non-Security (Performance) use cases:**
> "Ensure this hash is not relied upon for security decisions. If collision resistance is required for system stability, consider switching to non-cryptographic hashes with lower collision rates like **xxHash** or **MurmurHash**, though this is not a strict security requirement."

## 5. References
*   **CWE-328:** Use of Weak Hash (Reversible One-Way Hash) - [Link](https://cwe.mitre.org/data/definitions/328.html)
*   **CWE-327:** Use of a Broken or Risky Cryptographic Algorithm - [Link](https://cwe.mitre.org/data/definitions/327.html)
*   **OWASP:** Cryptographic Failures - [Link](https://owasp.org/Top10/A02_2021-Cryptographic_Failures/)
*   **Google Project Zero:** The dangers of CRC32 in security contexts - [Link](https://googleprojectzero.blogspot.com/2012/03/collisions-and-collisions.html)