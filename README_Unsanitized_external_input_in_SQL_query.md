Here is the triage guide designed for the "Unsanitized external input in SQL query" policy.

***

# Unsanitized external input in SQL query Triage Guide

## 1. Vulnerability 101

**What is it?**
This vulnerability is commonly known as **SQL Injection (SQLi)**. It occurs when an application takes data provided by a user (external input) and effectively "glues" it directly into a database command string without cleaning it first.

Think of a SQL query as a sentence structure. If you allow a user to insert words into that sentence without checking them, they can change the meaning of the sentence entirely.

**Why is it dangerous?**
This is a **Critical** severity issue because it allows an attacker to interact directly with your database.
*   **Data Theft:** Attackers can read sensitive data (passwords, PII, financial records).
*   **Data Corruption:** They can modify or delete data.
*   **Authentication Bypass:** They can log in as an administrator without a password.
*   **Command Execution:** In some configurations, they can even execute commands on the underlying server.

## 2. Context Evaluation (The "Is it Real?" Check)

Before diving into code tracing, look at the **filename** and **path**. Not all SQL strings are dangerous; it depends on *where* and *how* the code is used.

Use this checklist to categorize the finding:

*   **[ ] Production Code (High Priority)**
    *   **Files:** Controllers, API endpoints, Data Access Objects (DAOs), Repository layers, Backend logic files (e.g., `.py`, `.js`, `.java`, `.go`, `.php`).
    *   **Verdict:** If this code handles live user traffic, this requires immediate investigation.

*   **[ ] CI/CD & Migration Scripts (Supply Chain Risk)**
    *   **Files:** Database migration scripts (e.g., Flyway, Liquibase, `.sql` files), deployment scripts, internal CLI tools.
    *   **Verdict:** Review these carefully. While external users usually can't hit these directly, if these scripts take input from environment variables or build parameters, an attacker with repository access could inject malicious SQL during deployment.

*   **[ ] Test & Training Data (Likely False Positive)**
    *   **Files:** `test_*.py`, `*.spec.js`, `fixtures/`, `mock_data/`, `chatbot_training_data/`.
    *   **Verdict:** These are usually **False Positives** or **Won't Fix**. Hardcoded SQL injection strings in test files are often there on purpose to test the application's security defenses. If the file is only used for testing logic and is never deployed to production, mark it as Safe/Test Data.

## 3. Step-by-Step Triage Logic

If the context determines the code is Production or Critical Infrastructure, follow this logic flow to confirm the vulnerability:

1.  **Identify the Sink (The Execution Point)**
    *   Locate the exact line flagged by Cycode. Look for the function that executes the query (e.g., `execute()`, `query()`, `raw()`, `db.run()`).
    *   Is the query being constructed using string concatenation (`+`) or interpolation (e.g., f-strings in Python `f"SELECT... {var}"`, template literals in JS `` `SELECT... ${var}` ``)?
    *   *If Yes:* Proceed to step 2.
    *   *If No (It uses placeholders like `?`, `$1`, or `%s`):* This is likely **Safe/False Positive**.

2.  **Identify the Source (The Input)**
    *   Trace the variable being inserted into the string back to its origin.
    *   Does it come from an external source? (e.g., HTTP Request parameters, headers, cookies, API inputs, or user-uploaded files).
    *   *Note:* Even if the data comes from your own database, if that data was originally entered by a user and not sanitized, it is still "tainted" (Second-Order SQLi).

3.  **Trace the Path (Taint Analysis)**
    *   Follow the variable from Source to Sink.
    *   Is there any validation logic that forces the input to be an **Integer** or **Boolean**? (Casting to `int` renders SQLi impossible).
    *   Is there any sanitization function applied? (e.g., `mysqli_real_escape_string`—though note that these are often implemented incorrectly).

4.  **Determine Exploitability**
    *   **Vulnerable:** Input arrives from an external source $\rightarrow$ Is concatenated into a string $\rightarrow$ Is executed by the DB.
    *   **Not Vulnerable:** Input is hardcoded, input is cast to a safe type (int/bool), or input is used in a specific library function designed to handle raw SQL safely (rare).

## 4. Remediation Advice

To fix this issue, you must separate the **code** (the SQL command) from the **data** (the user input).

**The Golden Rule: Use Parameterized Queries (Prepared Statements).**

Do not attempt to "clean" the input using Regex or string replacement functions; these are easily bypassed.

**Bad Pattern (String Concatenation):**
```python
# VULNERABLE
query = "SELECT * FROM users WHERE username = '" + user_input + "'"
cursor.execute(query)
```

**Good Pattern (Parameterized Query):**
```python
# SECURE
# The database driver handles the escaping automatically.
query = "SELECT * FROM users WHERE username = %s"
cursor.execute(query, (user_input,))
```

**Alternative: Use an ORM**
If the application uses an ORM (like Sequelize, TypeORM, Hibernate, or Django ORM), use the built-in query methods rather than raw SQL strings.
*   *Safe:* `User.objects.filter(username=user_input)`
*   *Unsafe:* `User.objects.raw(f"SELECT * FROM users WHERE username = {user_input}")`

## 5. References

*   **CWE-89:** [Improper Neutralization of Special Elements used in an SQL Command ('SQL Injection')](https://cwe.mitre.org/data/definitions/89.html)
*   **OWASP Top 10:** [A03:2021 – Injection](https://owasp.org/Top10/A03_2021-Injection/)
*   **Cheat Sheet:** [OWASP SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)