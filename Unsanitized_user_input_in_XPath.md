Here is the triage guide as requested. Remember, as a Senior Researcher, your goal is to help the Junior Researcher understand *why* they are looking at this, not just *what* to do.

***

# Unsanitized user input in XPath Triage Guide

## 1. Vulnerability 101
**What is it?**
Think of XPath as "SQL for XML files." Just as SQL is used to query databases, XPath (XML Path Language) is used to locate specific pieces of information within an XML document.

**Why is it dangerous?**
This vulnerability, often called **XPath Injection**, occurs when an application takes data from a user (like a username or a search term) and pastes it directly into an XPath query string without cleaning it first.

If a malicious user inputs specific characters (like `'` or `]`), they can alter the logic of the query. This can lead to:
1.  **Authentication Bypass:** Logging in without a password.
2.  **Data Exfiltration:** Accessing parts of the XML document they shouldn't see (like other users' data).
3.  **Logic Manipulation:** Changing the application flow based on XML parsing results.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, determining **where** the file lives is the most efficient way to prioritize your time. Use the following checklist to categorize the finding:

*   **Production Code (High Priority):**
    *   [ ] Does the file reside in `src/main`, `app/`, `lib/`, or `controllers/` directories?
    *   [ ] Is this code part of a web application, API endpoint, or authentication service?
    *   [ ] Is the application processing XML data inputs (e.g., SOAP endpoints, XML file uploads, SAML processing)?
    *   *Action:* **Triaging this is mandatory.**

*   **CI/CD Pipeline Scripts (Review for Supply Chain Risk):**
    *   [ ] Is the file a build script (e.g., `Jenkinsfile`, `.github/workflows`, generic `.sh` or `.py` scripts in a `scripts/` folder)?
    *   [ ] Is the script parsing configuration files (e.g., `pom.xml`, `config.xml`)?
    *   *Action:* **Contextual Review.** Usually, these scripts parse trusted config files controlled by developers. However, if the script parses data from external Pull Requests or untrusted artifacts, it could be a vulnerability. If it only parses your own `pom.xml`, it is likely a **False Positive/Acceptable Risk**.

*   **Test/Training Data (False Positives):**
    *   [ ] Is the file located in `test/`, `spec/`, `fixtures/`, or `mock/`?
    *   [ ] Is the code generating mock XML data for unit tests?
    *   [ ] Is this a training dataset for a chatbot or ML model?
    *   *Action:* **Mark as False Positive (Test Code).** Vulnerabilities here generally cannot be exploited in a deployed environment.

## 3. Step-by-Step Triage Logic
If the file is **Production Code**, follow these steps to verify exploitability:

1.  **Identify the Sink:** Locate the line flagged by the SAST tool. Look for XPath execution methods.
    *   *Examples (Java/Python):* `xpath.compile()`, `xpath.evaluate()`, `node.selectSingleNode()`, `tree.xpath()`.
    
2.  **Identify the "Smoking Gun" (String Concatenation):**
    *   Look at how the query string is constructed.
    *   **Vulnerable:** `String expression = "/users/user[@name='" + userInput + "']";`
    *   **Vulnerable (f-string/interpolation):** `expression = f"/items/item[@id='{user_id}']"`
    *   **Safe:** The query is static, or it uses variable binding/resolvers (see Remediation).

3.  **Trace the Input (The Source):**
    *   Where does the variable being concatenated come from?
    *   **True Positive:** It comes from an HTTP request parameter, URL argument, cookie, API payload, or database result.
    *   **False Positive:** It is a hardcoded string, a boolean flag, or strictly typed integer generated internally by the system.

4.  **Check for Sanitization:**
    *   Is there a validation function run against the input before it reaches the XPath query?
    *   Does it strictly allow-list characters (e.g., `only alphanumeric`)?
    *   *Note:* Mere "escaping" is often insufficient for XPath depending on the context. Variable binding is preferred.

5.  **Final Verdict:**
    *   **Exploitable:** User input -> String Concatenation -> XPath Sink.

## 4. Remediation Advice
When communicating with developers, avoid simply saying "sanitize your input." Give them the architectural fix.

**The Golden Rule:** Do not build XPath queries using string concatenation.

**Preferred Fix: Use Parameterized Queries (Variable Resolvers)**
Just like SQL Prepared Statements, modern XPath engines allow you to bind variables. The engine handles the escaping automatically.

*Example (Java):*
```java
// BAD (Vulnerable)
String query = "//user[@name='" + username + "']";
XPathExpression expr = xpath.compile(query);

// GOOD (Remediation)
// Define a variable resolver to map specific inputs to variables
XPathExpression expr = xpath.compile("//user[@name=$username]");
SimpleVariableContext context = new SimpleVariableContext();
context.setVariableValue("username", username);
expr.setVariableContext(context);
```

**Alternative Fix: Strict Input Validation**
If the language or library does not support variable binding, strict allow-listing is required. Ensure the input contains **only** safe characters (e.g., `a-z`, `0-9`) before inserting it into the query.

## 5. References
*   **CWE-643:** [Improper Neutralization of Data within XPath Expressions ('XPath Injection')](https://cwe.mitre.org/data/definitions/643.html)
*   **OWASP:** [OWASP Injection Flaws General Info](https://owasp.org/www-community/attacks/xPath_Injection)
*   **CodeQL Query Help:** [XPath Injection examples](https://codeql.github.com/codeql-query-help/java/java-xpath-injection/)