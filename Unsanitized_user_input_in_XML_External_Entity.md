Here is the triage process document tailored for a Junior Researcher, written with the precision and mentorship tone requested.

***

# Unsanitized user input in XML External Entity Triage Guide

## 1. Vulnerability 101
**What is it?**
XML External Entity (XXE) injection occurs when an application parses XML input from a user but hasn't been configured to ignore "external entities."

Think of an XML file like a document that can have references (entities). An "External Entity" is a reference that tells the XML parser: "Hey, before you read the rest of this data, go fetch the content of this file path or this URL and paste it right here."

**Why is it dangerous?**
If an attacker can manipulate the XML sent to your application, they can define a malicious external entity. When the parser processes it, the application might:
1.  **Steal Files:** Read local files on the server (e.g., `/etc/passwd`, `C:\Windows\win.ini`, or AWS keys).
2.  **Network Attacks (SSRF):** Force the server to make requests to internal systems (e.g., accessing an internal admin panel).
3.  **Denial of Service:** Expand a small entity recursively into gigabytes of data (the "Billion Laughs" attack), crashing the server.

**Note:** This is marked **Critical** because it often leads to full server compromise or sensitive data leakage.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code, look at the file path and repository. SAST tools scan text files; they don't know if code is actually running. Use this checklist to categorize the finding:

### ⬜ Production Code (High Priority)
*   **Location:** `src/main`, `app/`, `lib/`, `controllers/`.
*   **Signs:** This code handles incoming HTTP requests, parses file uploads, or processes API data.
*   **Action:** **Triage immediately.** This is the primary target for attackers.

### ⬜ CI/CD Pipeline Scripts (Medium/Supply Chain Risk)
*   **Location:** `.github/workflows`, `Jenkinsfile`, scripts in `build/` or `deploy/`.
*   **Signs:** These scripts parse XML reports (like JUnit results) or config files.
*   **Action:** **Review.** This is vulnerable if the pipeline parses XML artifacts coming from an untrusted source (e.g., a Pull Request from a fork). If the XML comes from your own trusted build process, the risk is lower.

### ⬜ Test/Training Data (Low Priority / False Positive)
*   **Location:** `tests/`, `spec/`, `fixtures/`, `examples/`, `mock_data/`.
*   **Signs:** The code is loading a static XML file to test a function (e.g., `parser.parse("malicious_sample.xml")`).
*   **Action:** **Mark as False Positive (Won't Fix).** We do not fix vulnerabilities in test code unless that test code is deployed to production. The "attacker" here is the developer writing the test.

## 3. Step-by-Step Triage Logic
If the code is in **Production**, follow these logical steps to verify vulnerability.

1.  **Identify the Source (The Input)**
    *   Trace the variable being passed into the XML parser.
    *   Does it originate from an HTTP Request Body?
    *   Is it a File Upload?
    *   Is it data retrieved from an external API?
    *   *If the XML is hardcoded or comes from a trusted internal config file, this is likely not exploitable.*

2.  **Identify the Sink (The Parser)**
    *   Locate the exact line where parsing happens. Common sinks include:
        *   **Java:** `DocumentBuilder`, `SAXParser`, `XMLInputFactory`.
        *   **Python:** `lxml`, `xml.etree.ElementTree`, `xml.dom.minidom`.
        *   **JS/Node:** `libxmljs`, `xmldom`.
        *   **.NET:** `XmlDocument`, `XmlTextReader`.

3.  **Check Parser Configuration (The "Smoking Gun")**
    *   XXE exists because external entities are enabled by default in many older parsers.
    *   Look for lines *immediately preceding* the parse command that disable these features.
    *   **Secure configurations look like this:**
        *   *Java:* `factory.setFeature(".../disallow-doctype-decl", true)` OR `factory.setExpandEntityReferences(false)`.
        *   *Python (lxml):* `resolve_entities=False`.
    *   **Vulnerable configurations:**
        *   The parser is instantiated with default settings.
        *   Explicitly enabling DTDs: `resolve_entities=True`.

4.  **Verify Data Flow**
    *   Can you trace a path from the **Source** (Step 1) to the **Sink** (Step 2) without the input being sanitized or validated?
    *   *Note on Sanitization:* Regex is rarely a valid fix for XXE. If the developer tries to `string.replace('!DOCTYPE', '')`, that is insufficient. The parser configuration must be changed.

5.  **Conclusion**
    *   **True Positive:** Input comes from a user + Parser configuration allows external entities (or uses defaults known to be insecure).
    *   **False Positive:** Input is hardcoded/trusted OR Parser is explicitly configured to disable DTDs/Entities.

## 4. Remediation Advice
Do not advise the developer to write a Regex filter. The only safe fix is to configure the XML parser to disable the execution of External Entities.

**Standard Recommendation:**
*"The XML parser is currently configured to process External Entities, which allows for XXE attacks. You should disable DTD processing or External Entity resolution."*

**Specific Guidance (Examples):**

*   **Java (DocumentBuilderFactory):**
    ```java
    DocumentBuilderFactory dbf = DocumentBuilderFactory.newInstance();
    // This is the priority fix
    dbf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true); 
    
    // If DTDs are required, disable external entities specifically:
    dbf.setFeature("http://xml.org/sax/features/external-general-entities", false);
    dbf.setFeature("http://xml.org/sax/features/external-parameter-entities", false);
    ```

*   **Python (lxml):**
    ```python
    # Set resolve_entities to False
    parser = etree.XMLParser(resolve_entities=False)
    ```

*   **.NET:**
    ```csharp
    XmlReaderSettings settings = new XmlReaderSettings();
    settings.DtdProcessing = DtdProcessing.Prohibit; // or DtdProcessing.Ignore
    ```

## 5. References
*   **OWASP Cheat Sheet:** [XML External Entity Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/XML_External_Entity_Prevention_Cheat_Sheet.html) *(Use this to find the specific code for the language you are reviewing)*
*   **CWE-611:** [Improper Restriction of XML External Entity Reference](https://cwe.mitre.org/data/definitions/611.html)
*   **PortSwigger Web Security:** [What is XXE?](https://portswigger.net/web-security/xxe) *(Great for understanding the attack mechanics)*