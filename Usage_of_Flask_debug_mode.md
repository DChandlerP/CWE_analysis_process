Here is the triage process document for the **Usage of Flask debug mode** policy, structured as requested.

***

# Usage of Flask debug mode Triage Guide

## 1. Vulnerability 101
**What is this?**
Flask is a popular Python web framework. It comes with a built-in debugger that is incredibly useful during local development. When `debug` mode is enabled, the server reloads code on changes and provides an interactive debugger in the browser if an unhandled exception occurs.

**Why is it dangerous?**
If this mode is enabled in a production environment, it exposes the application to two massive risks:
1.  **Information Disclosure:** The interactive traceback reveals source code snippets, local variable values, and server configuration details (potentially including API keys or database credentials).
2.  **Remote Code Execution (RCE):** The Werkzeug debugger (which Flask uses) allows users to execute arbitrary Python code directly from the browser to "debug" the error. While modern versions use a PIN, this is meant for developer protection, not production security. If an attacker can bypass the PIN or access the console, they own the server.

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, look at the **file path** and **filename**. Context determines if this is a critical vulnerability or a safe configuration for testing.

Use this checklist to categorize the finding:

*   **Production Code (High Priority):**
    *   [ ] Is the file an entry point for the application? (e.g., `app.py`, `main.py`, `wsgi.py`, `server.py`).
    *   [ ] Is the file located in the root directory or a primary `src/` folder?
    *   **Verdict:** If yes, treat this as a potential True Positive.

*   **CI/CD Pipeline Scripts (Medium Priority):**
    *   [ ] Is this a script used exclusively to spin up a temporary instance for integration testing? (e.g., `.github/workflows/run_tests.py`).
    *   **Verdict:** Review required. While likely safe because the instance is ephemeral and internal, we should still ensure these scripts aren't accidentally deployed to production containers.

*   **Test/Training Data (Low Priority / False Positive):**
    *   [ ] Is the file located in a `tests/` directory?
    *   [ ] Is this a "fixture" file meant to simulate a server for unit tests?
    *   [ ] Is this part of documentation or example code (e.g., `examples/hello_world.py`)?
    *   **Verdict:** Usually a **False Positive** or "Won't Fix". We generally allow debug mode inside test suites because they run locally or in isolated sandboxes.

## 3. Step-by-Step Triage Logic
Once you have determined the file is relevant (Production or CI/CD), follow these steps to verify if the code is actually vulnerable.

1.  **Locate the `app.run()` call:**
    Find the line where the application starts. Look for arguments passed to this function.

2.  **Check for Hardcoded "True":**
    *   Does the code explicitly state `app.run(debug=True)`?
    *   **If Yes:** This is a **True Positive**. Even if it is wrapped in an `if __name__ == "__main__":` block, hardcoding it is bad practice because a developer might accidentally run this script directly in production.

3.  **Trace Variable Assignments:**
    *   Does the code look like `app.run(debug=debug_setting)`?
    *   Trace `debug_setting` backwards.
    *   Is it set via an environment variable? (e.g., `debug_setting = os.getenv('FLASK_DEBUG')`).
    *   **If Yes:** Check the default value. `os.getenv('FLASK_DEBUG', True)` is insecure by default. `os.getenv('FLASK_DEBUG', False)` is secure code, provided the production environment variables are configured correctly.

4.  **Check the Execution Block (The WSGI Check):**
    *   Is the `app.run()` call inside `if __name__ == "__main__":`?
    *   **Nuance:** In a robust production environment, we usually use a WSGI server (like Gunicorn or uWSGI) which imports the `app` object but *ignores* the `if __name__ == "__main__":` block.
    *   **Decision:**
        *   If the code is hardcoded `debug=True` *inside* the main block, it is a **policy violation** (bad practice), but might not be exploitable if deployed via Gunicorn.
        *   If `app.debug = True` is set globally (outside the main block), it is a **Critical Vulnerability** as Gunicorn will inherit it.

5.  **Look for Configuration Objects:**
    *   Sometimes it appears as `app.config['DEBUG'] = True`.
    *   Or loading from a class: `app.config.from_object('config.DevelopmentConfig')`.
    *   Verify which configuration class is loaded in production.

## 4. Remediation Advice
The goal is to decouple configuration from code. Debug mode should never be hardcoded.

**The Fix:**
Remove hardcoded boolean values and rely on Environment Variables.

**Insecure Code:**
```python
if __name__ == "__main__":
    app.run(debug=True) # Dangerous
```

**Secure Code (Option 1 - Boolean toggle):**
```python
import os

if __name__ == "__main__":
    # Defaults to False if the variable is missing
    is_debug = os.environ.get('FLASK_DEBUG', 'false').lower() in ['true', '1', 't']
    app.run(debug=is_debug)
```

**Secure Code (Option 2 - Flask CLI):**
Modern Flask applications prefer not to use `app.run()` in the code at all. Instead, leave the file clean and run the app using the command line:
```bash
# In Dev
export FLASK_DEBUG=1
flask run

# In Prod
export FLASK_DEBUG=0
# utilize gunicorn or uwsgi
```

## 5. References
*   **CWE-489:** Active Debug Code - [Link](https://cwe.mitre.org/data/definitions/489.html)
*   **CWE-215:** Information Exposure Through Debug Information - [Link](https://cwe.mitre.org/data/definitions/215.html)
*   **Flask Documentation:** Configuration and Debug Mode - [Link](https://flask.palletsprojects.com/en/2.3.x/config/#debug-mode)
*   **Werkzeug Debugger:** Risks of the interactive debugger - [Link](https://werkzeug.palletsprojects.com/en/2.3.x/debug/)