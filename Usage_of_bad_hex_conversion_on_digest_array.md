Here is the triage process document for the "Usage of bad hex conversion on digest array" policy.

***

# Usage of bad hex conversion on digest array Triage Guide

## 1. Vulnerability 101
**What is this?**
This issue typically occurs in Java applications when developers attempt to manually convert a cryptographic hash (a byte array) into a human-readable Hex String.

When using `MessageDigest` (like SHA-256 or MD5), the output is raw bytes. A common mistake is iterating over these bytes and converting them using `Integer.toHexString(0xFF & b)`.

**Why is it dangerous?**
The method `Integer.toHexString` does not add leading zeros.
*   **Correct behavior:** The byte `0x05` should become the string `"05"`.
*   **The Bug:** `Integer.toHexString` converts `0x05` to just `"5"`.

**The Consequence:**
If the hash contains bytes with values less than 16 (which is statistically likely), the resulting Hex String will be missing characters. This alters the hash completely.
*   **Integrity Failure:** If you compare this string against a stored hash or a signature, the verification will fail.
*   **Security Risk:** While primarily a functional bug, relying on malformed hashes can weaken cryptographic entropy or break authentication flows that rely on checksum validation.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, determine where the code lives. The urgency depends heavily on the file type.

### Context Checklist:
*   **Production Code:** (e.g., `src/main/java/...`, Auth Controllers, Utility Classes)
    *   **Priority: High.** If this code handles passwords, API keys, or file integrity checks, it is likely broken and needs fixing immediately.
*   **CI/CD Pipeline Scripts:** (e.g., Groovy scripts, build tools)
    *   **Priority: Medium.** Check if this script verifies the integrity of downloaded artifacts. If the hash conversion is bad, the script might fail valid artifacts or pass invalid ones (if the check is implemented poorly).
*   **Test/Training Data:** (e.g., `src/test/...`, `*Test.java`, fixtures)
    *   **Priority: Low / False Positive.** Developers often write quick hash printers in unit tests to debug output. If the result isn't being used for a security assertion (i.e., it's just `System.out.println`), mark this as **Won't Fix** or **False Positive**.

## 3. Step-by-Step Triage Logic
Follow these steps to verify if the finding is a true positive.

1.  **Locate the Loop:**
    Find the code block iterating over a byte array (usually named `digest`, `hash`, or `bytes`).
    
2.  **Identify the Conversion Method:**
    Look for the specific call: `Integer.toHexString(...)`.
    *   *Example of Vulnerable Code:*
        ```java
        StringBuffer hexString = new StringBuffer();
        for (int i = 0; i < hash.length; i++) {
            hexString.append(Integer.toHexString(0xFF & hash[i])); // BAD
        }
        ```

3.  **Check for Manual Padding (The False Positive Check):**
    Does the developer manually handle the leading zero?
    *   *Example of Safe Code (False Positive for this policy):*
        ```java
        String hex = Integer.toHexString(0xff & hash[i]);
        if(hex.length() == 1) hexString.append('0'); // They fixed it manually
        hexString.append(hex);
        ```
    *   **Logic:** If you see an `if` statement checking length or appending "0", the vulnerability is mitigated. Mark as **False Positive**.

4.  **Trace the Output:**
    Where does the resulting String go?
    *   **Sink:** Is it returned to a user? Stored in a database? Used in a comparison (`.equals()`)?
    *   **Decision:** If the malformed string is used for *any* logic, it is a **True Positive**.

## 4. Remediation Advice
Do not try to fix the manual loop logic; it is prone to error. Replace the manual conversion with a standard library or modern Java formatting.

**Option A: Modern Java (Java 17+)**
Use the `HexFormat` class.
```java
import java.util.HexFormat;
// ...
String hex = HexFormat.of().formatHex(digestBytes);
```

**Option B: String Formatting (Standard Java)**
Use `String.format` to ensure two characters are always printed.
```java
StringBuilder hexString = new StringBuilder();
for (byte b : digestBytes) {
    hexString.append(String.format("%02x", b));
}
```

**Option C: Trusted Libraries (Recommended)**
If the project uses Apache Commons Codec or Guava, use them.
```java
// Apache Commons Codec
String hex = org.apache.commons.codec.binary.Hex.encodeHexString(digestBytes);
```

## 5. References
*   **CWE-704:** Incorrect Type Conversion or Cast (General category for data loss during conversion).
*   **StackOverflow:** [How to convert a byte array to a hex string in Java?](https://stackoverflow.com/questions/9655181/how-to-convert-a-byte-array-to-a-hex-string-in-java) (See discussion on the `Integer.toHexString` pitfall).
*   **Java Documentation:** [HexFormat (Java SE 17)](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/HexFormat.html)