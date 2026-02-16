# Unsanitized use of FileUpload filename Triage Guide

## 1. Vulnerability 101

**What is it?**
When a user uploads a file to a web application, the browser sends both the file content and the file name (e.g., `vacation.jpg`). This vulnerability occurs when the application takes that filename provided by the user and uses it directly to save the file on the server’s file system.

**Why is it dangerous?**
The filename is **user input**, and users cannot be trusted. An attacker can manipulate the HTTP request to send a filename like `../../../../etc/passwd` or `../../var/www/html/shell.php`.

If the application saves the file using that name without cleaning it:
1.  **Path Traversal:** The file could be written outside the intended upload directory, overwriting critical system files.
2.  **Remote Code Execution (RCE):** The attacker could upload a script (like `.php` or `.jsp`) into a directory where the web server executes code, allowing them to take over the server.

---

## 2. Context Evaluation (The "Is it Real?" Check)

Before you dive into the code traces, you must understand **where** this code lives. Use the checklist below to categorize the risk.

### Context Checklist

*   **[ ] Production Code (Application Logic)**
    *   *Indicators:* Located in `src/`, `app/`, `controllers/`, or API route handlers.
    *   *Verdict:* **High Priority.** This is likely an exposed endpoint handling real user data. Proceed immediately to Step 3.

*   **[ ] CI/CD Pipeline & Build Scripts**
    *   *Indicators:* Located in `.github/workflows`, `scripts/deploy`, `build/`, or creates artifacts.
    *   *Verdict:* **Review Required.** While these don't usually handle external user input, they might handle artifacts from a build process. If an attacker can poison the build artifact, they can exploit this. However, this is often lower risk than a live web endpoint.

*   **[ ] Test, Training, or Mock Data**
    *   *Indicators:* Located in `tests/`, `spec/`, `__mocks__/`, `fixtures/`, or folders containing AI/Chatbot training datasets.
    *   *Verdict:* **False Positive / Low Risk.** Test files often hardcode filenames to test the upload functionality itself. Unless this test code is deployed to production (which is a configuration error), this is usually safe to dismiss.

---

## 3. Step-by-Step Triage Logic

Follow this logical flow to confirm if the finding is a true positive.

1.  **Identify the Source (Input)**
    *   Look for the variable representing the uploaded file.
    *   *Examples:* `req.files.avatar.name`, `multipartFile.getOriginalFilename()`, `input.filename`.
    *   *Question:* Is this data coming directly from the HTTP request/user input?

2.  **Trace the Variable**
    *   Follow the variable holding the filename.
    *   Does it pass through any validation functions?
    *   *Common (Weak) Validations:* Checks for file extension only (e.g., "ends with .jpg"). This does **not** prevent directory traversal (e.g., `../../evil.jpg` is still valid valid if you only check extensions).

3.  **Identify the Sink (Execution Point)**
    *   Where is the file actually written to the disk?
    *   *Examples:* `fs.writeFile(path, ...)`, `file.saveAs(...)`, `shutil.move(...)`.
    *   *Crucial Check:* Is the user-supplied filename concatenated directly into the path string?
        *   **Vulnerable:** `var savePath = "/var/www/uploads/" + userFilename;`
        *   **Vulnerable:** `path.join(__dirname, 'uploads', userFilename);` (Note: `path.join` resolves paths, so `../` will still work!)

4.  **Check for Sanitization**
    *   Does the code explicitly strip directory traversal characters or generate a new name?
    *   **Safe:** Code ignores the input name and generates a UUID/Hash (e.g., `uuid.v4() + '.jpg'`).
    *   **Safe:** Code uses a strict whitelist (alphanumeric characters only).
    *   **Unsafe:** Code uses `path.basename()` *without* further checks (safe in some languages, but often risky if implementation varies).
    *   **Unsafe:** Code replaces `../` with empty strings (can be bypassed with `....//`).

5.  **Final Verdict**
    *   If the input is user-controlled **AND** reaches the file system write operation **WITHOUT** strict sanitization or renaming → **True Positive**.

---

## 4. Remediation Advice

When communicating with developers, recommend the following fixes (in order of preference):

1.  **The Gold Standard: Rename the File**
    *   Do not use the filename provided by the user.
    *   Generate a cryptographically random filename (e.g., a UUID or GUID) and append the safe extension.
    *   Store the original filename in the database (metadata) if it is needed for display purposes later.
    *   *Example:* Upload `My Resume.pdf` → Save as `a1b2c3d4-e5f6.pdf` on disk.

2.  **Strict Whitelisting (If renaming isn't possible)**
    *   Strip all characters from the filename except alphanumeric characters (A-Z, 0-9), dots, and hyphens.
    *   Reject the request if the filename contains path separators (`/` or `\`).

3.  **Use a Safe Storage Service**
    *   Offload storage to object stores (like AWS S3 or Azure Blob Storage) which are generally not susceptible to local file system traversal attacks in the same way, provided the bucket is configured correctly (though strict naming is still best practice).

---

## 5. References

*   **OWASP Cheat Sheet:** [File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
*   **CWE-434:** [Unrestricted Upload of File with Dangerous Type](https://cwe.mitre.org/data/definitions/434.html)
*   **CWE-22:** [Improper Limitation of a Pathname to a Restricted Directory ('Path Traversal')](https://cwe.mitre.org/data/definitions/22.html)