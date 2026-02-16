Here is the triage guide. As your mentor, I want to emphasize that while this finding is marked "Critical," it is often a False Positive in globalized applications. However, when it is a True Positive, it is essentially a backdoor. Treat it with extreme caution until proven innocent.

***

# Invisible bidirectional Unicode characters Triage Guide

## 1. Vulnerability 101
**What is it?**
This vulnerability is widely known as the **"Trojan Source"** attack.

Computers and humans read text differently. You read visually; compilers read logically. The Unicode standard includes invisible control characters designed to handle languages that read Right-to-Left (like Arabic or Hebrew). These are called "Bidirectional" or "Bidi" characters.

Attackers can insert these invisible characters into source code to make a line of code look like a comment (to the human reviewer) while the compiler treats it as executable code. Conversely, they can make executable code look like it is inside a string literal.

**Why is it dangerous?**
It destroys the trust model of Code Review. A developer can approve a Pull Request that looks perfectly safe (e.g., `if access_level != "user"`) but actually executes malicious logic because the invisible characters reordered the tokens the compiler sees. It is a highly effective method for planting backdoors.

## 2. Context Evaluation (The "Is it Real?" Check)
Before panic sets in, we must determine **where** this file lives. The presence of Bidi characters is not illegal; it is only dangerous when used to obfuscate logic.

Use this checklist to categorize the risk:

*   **Production Code (Logic Files):** `[CRITICAL]`
    *   Files ending in `.js`, `.go`, `.py`, `.c`, `.java`, etc.
    *   **Action:** If Bidi characters appear here—and the code is not specifically handling Arabic/Hebrew text strings—this is likely an attack or a dangerous copy-paste error.
*   **CI/CD Pipeline Scripts:** `[HIGH]`
    *   Files like `.github/workflows`, `Jenkinsfile`, or `Dockerfile`.
    *   **Action:** Treat this as a potential supply chain attack. An attacker might be hiding a command that exfiltrates secrets during the build process.
*   **Test/Training Data:** `[LOW / FALSE POSITIVE]`
    *   Files located in `tests/`, `fixtures/`, or NLP training datasets.
    *   **Reasoning:** Security unit tests often include these characters specifically to ensure the application *doesn't* crash when processing them. Chatbots trained on multi-lingual data will also legitimately contain these characters.
    *   **Action:** Verify it is strictly data, not executable code.
*   **Localization/Translation Files:** `[INFO / FALSE POSITIVE]`
    *   Files like `en.json`, `ar.json`, `he.po`.
    *   **Reasoning:** Legitimate use. These files are meant to display text to users in Right-to-Left languages.

## 3. Step-by-Step Triage Logic
Follow these steps to verify if the finding is a vulnerability.

1.  **Reveal the Invisible**
    *   Do not trust your standard IDE view. Most IDEs render the text exactly how the attacker wants you to see it.
    *   Open the file in a hex editor, or use a command line tool (like `cat -v` or `vim` with `:set list`) to reveal non-printing characters.
    *   *Look for:* `U+202A` through `U+202E` (LRE, RLE, PDF, LRO, RLO).

2.  **Analyze the "Visual vs. Logical" Discrepancy**
    *   Look at the code surrounding the finding.
    *   **The Comment Check:** Does the Bidi character appear right before or inside a comment?
        *   *Scenario:* `/* ... */` or `//`.
        *   *Risk:* The attacker might be using a Right-to-Left Override (RLO) to force the closing comment token to visually move, making code *after* the comment look like it is *inside* the comment.
    *   **The String Check:** Does the character appear inside a string variable?
        *   *Risk:* Does the string contain code syntax (like `"; return;` )? They may be trying to break out of the string literal.

3.  **Determine Intent**
    *   **Legitimate:** Is the text actually a sentence in Arabic, Hebrew, or Farsi? If yes, and it's inside a localization string, mark as **False Positive**.
    *   **Suspicious:** Is the text English (Latin script)? There is almost zero legitimate reason for Bidi characters to exist within English source code logic.

4.  **Verify the Source (Blame Check)**
    *   Check `git blame` or the commit history.
    *   Did this come from a trusted developer? (Even trusted devs copy-paste code from StackOverflow that may contain hidden formatting characters).
    *   Did this come from an external contributor or a new dependency? If so, escalate immediately.

## 4. Remediation Advice
If you confirm this is not a localization file or a specific test fixture:

1.  **Delete and Retype:**
    The safest fix is to manually delete the entire line of code and retype it manually (do not copy-paste). This ensures hidden characters are removed.

2.  **Use Escape Sequences (If necessary):**
    If the code *must* contain these characters (e.g., a string variable that needs to output a specific Unicode byte), use the visible escape sequence instead of the raw character.
    *   *Bad:* `String s = "‮";` (The character is invisible/raw)
    *   *Good:* `String s = "\u202E";` (The intent is clear to reviewers)

3.  **Linting:**
    Add a linter rule to your CI pipeline (e.g., ESLint `no-irregular-whitespace` or similar rules for other languages) to block raw Bidi characters from being committed in the future.

## 5. References
*   **Trojan Source (The main paper):** [https://trojansource.codes/](https://trojansource.codes/)
*   **CVE-2021-42574:** The specific identifier for Bidi attacks in source code compilers.
*   **CWE-912:** Hidden Functionality.
*   **VS Code Advisory:** Many modern editors now highlight these characters with a warning by default due to this vulnerability.