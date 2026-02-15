Here is the triage process document you requested.

As your mentor, I have structured this to help you move past the "alert fatigue" and focus on the data flow. Remember: SAST tools are great at finding patterns, but only humans can understand **intent** and **context**.

***

# Unsanitized dynamic input in regular expression Triage Guide

## 1. Vulnerability 101
**What is it?**
This vulnerability occurs when an application builds a Regular Expression (Regex) pattern using data that an outside user controls, without first "cleaning" (escaping) that data.

**Why is it dangerous?**
Regex engines are powerful, but they can be fragile. If an attacker can inject specific characters into your regex pattern, two things can happen:
1.  **Regex Denial of Service (ReDoS):** The attacker provides a string designed to force the regex engine into "catastrophic backtracking." This causes the CPU to spike to 100%, causing the server to hang or crash. This is the most common outcome.
2.  **Logic Bypass:** The attacker changes the logic of the search. For example, if a regex is used to validate a token, the attacker might inject a wildcard (`.*`) to make any token valid.

## 2. Context Evaluation (The "Is it Real?" Check)
Before tracing variables, look at the filename and directory. Context determines the urgency.

### Checklist:
*   [ ] **Test/Training Data (False Positive / Won't Fix)**
    *   **Indicators:** Files inside directories named `tests`, `spec`, `__mocks__`, `fixtures`.
    *   **Scenario:** A unit test meant to check if the regex engine fails gracefully when given bad input.
    *   **Decision:** Mark as **False Positive** or **Won't Fix**. We do not fix vulnerabilities in test suites unless they are executed in a production environment.

*   [ ] **AI/Chatbot Data (Likely False Positive)**
    *   **Indicators:** JSON or YAML files containing "intents," "utterances," or bot training sets.
    *   **Scenario:** These files often contain string representations of regexes used to train NLP models. They are treated as data, not executable code.
    *   **Decision:** Mark as **False Positive** unless there is a custom parser executing these strings as regex in real-time.

*   [ ] **CI/CD Pipeline Scripts (Medium Priority)**
    *   **Indicators:** `.github/workflows`, `Jenkinsfile`, or Python/Shell scripts used for building/deploying.
    *   **Scenario:** A script parses a git commit message or version tag using a regex.
    *   **Decision:** Investigate. If an attacker can control the commit message (e.g., via a Pull Request) and crash the build server (ReDoS), this is a valid Supply Chain risk.

*   [ ] **Production Code (High Priority)**
    *   **Indicators:** Core application logic (controllers, services, util libraries).
    *   **Decision:** Proceed immediately to **Step 3**.

## 3. Step-by-Step Triage Logic
Follow these steps to determine if the finding is a true positive.

1.  **Identify the Source (The Input):**
    *   Look at the variable being inserted into the regex (e.g., `new RegExp(userInput)`).
    *   Trace `userInput` backwards. Does it come from:
        *   An HTTP Request (Body, Query Param, Header)? -> **High Risk**
        *   A Database field? -> **Medium Risk** (Stored XSS equivalent)
        *   A Config file or Environment Variable? -> **Low Risk** (requires admin access to change)

2.  **Identify the Sink (The Execution):**
    *   Is the data actually being compiled into a Regex object?
    *   *JavaScript:* `new RegExp(variable)`
    *   *Python:* `re.compile(variable)` or `re.search(variable, ...)`
    *   *Java:* `Pattern.compile(variable)`
    *   **Note:** If the code is just doing a string comparison (e.g., `variable.includes(...)`), this is a False Positive.

3.  **Check for Sanitization (The Escaping):**
    *   Between the Source and the Sink, is the variable passed through a function that escapes special characters?
    *   Look for helper functions like `_.escapeRegExp(input)` (Lodash) or `re.escape(input)` (Python).
    *   **If Yes:** The finding is a **False Positive** (the code is safe).
    *   **If No:** The finding is potentially **Vulnerable**.

4.  **Verify the Impact (The "So What?"):**
    *   If the variable is concatenated into the regex, can the user break the syntax?
    *   *Example:* Code: `new RegExp("User: " + input)`
    *   If I send input `.*`, the regex becomes `User: .*`, which matches everything.
    *   If logic relies on this match for security, or if the regex engine is susceptible to ReDoS, confirm as **True Positive**.

## 4. Remediation Advice
If you confirm the vulnerability, provide the following advice to the developer:

**The Golden Rule:** Avoid creating regular expressions from dynamic user input whenever possible.

**If it is unavoidable:**
1.  **Escape the Input:** You must escape all special regex characters in the user input before compiling the pattern.
    *   *JavaScript (using lodash):* `const safePattern = _.escapeRegExp(userInput);`
    *   *Python:* `safe_pattern = re.escape(user_input)`
    *   *Java:* `Pattern.quote(userInput)`
2.  **Enforce Timeouts:** Ensure the regex execution has a strict timeout to prevent ReDoS from hanging the server.
    *   *Note:* Many default regex engines (like standard JavaScript) do not support timeouts natively and require third-party libraries (like `re2`) or careful process management.

## 5. References
*   **OWASP:** [Regular Expression Denial of Service - ReDoS](https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS)
*   **CWE-1333:** [Inefficient Regular Expression Complexity](https://cwe.mitre.org/data/definitions/1333.html)
*   **Defensive Coding:** [Safe Regex Practices (Cheatsheet)](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html#validating-free-form-text)