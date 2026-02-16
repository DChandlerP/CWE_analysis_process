Here is the triage guide formatted as requested. As your mentor, I have structured this to help you move beyond just "spotting" the issue to understanding the *risk* associated with it.

***

# Usage of insecure SMTP connection Triage Guide

## 1. Vulnerability 101
SMTP (Simple Mail Transfer Protocol) is the standard protocol for sending emails. By default, standard SMTP operates in "cleartext." This means that if an application sends an email without enabling encryption (like TLS or SSL), the communication is readable by anyone positioned between your server and the email server.

**Why is this dangerous?**
Imagine writing a letter, putting your username and password on the front, and handing it to a chain of strangers to deliver. Without encryption:
1.  **Credential Theft:** Attackers can intercept the username and password used to authenticate with the mail server.
2.  **Data Leakage:** The contents of the emails (password reset links, financial reports, PII) can be read by a Man-in-the-Middle (MitM).

## 2. Context Evaluation (The "Is it Real?" Check)
Before diving into the code logic, look at the **file path** and **filename**. The environment determines the risk level. Use this checklist:

*   **Production Code:** (High priority)
    *   File locations: `src/`, `lib/`, `app/`, `backend/`, `services/`.
    *   *Verdict:* If this code runs in a live environment and sends real emails, it is a critical finding.
*   **CI/CD Pipeline Scripts:** (Review for supply chain risks)
    *   File locations: `.github/workflows`, `.gitlab-ci.yml`, `scripts/deploy`, `jenkins/`.
    *   *Verdict:* Investigate. If the script sends notifications using production credentials or contains sensitive build logs, it must be secured.
*   **Test/Training Data:** (Low priority / False Positive)
    *   File locations: `tests/`, `spec/`, `fixtures/`, `examples/`, `docs/`.
    *   *Verdict:* **False Positive.** Developers often disable TLS in unit tests to connect to "dummy" local mail servers (like Mailhog) or to simplify test setups. This code does not handle real user data.

## 3. Step-by-Step Triage Logic
Once you have confirmed the code is intended for production, follow these steps to verify if the connection is truly insecure.

1.  **Identify the Protocol/Port:**
    *   Look for the port number in the code or configuration variables.
    *   **Port 25:** Standard insecure SMTP. (High Risk).
    *   **Port 465:** Usually implies implicit SSL/TLS. (Likely Secure).
    *   **Port 587:** Usually implies `STARTTLS`. (Likely Secure, *if* the upgrade command is called).
    
2.  **Check for Encryption Flags:**
    *   Analyze the initialization of the SMTP client. Look for boolean flags related to security.
    *   *Examples:* `secure: false`, `use_tls=False`, `ignoreTLS: true`.
    *   If a flag explicitly disables security, this is a **True Positive**.

3.  **Look for the "Upgrade" Command (STARTTLS):**
    *   If the code connects via Port 25 or 587, it starts unencrypted.
    *   Check if the code calls a method immediately after connection to upgrade the security.
    *   *Python Example:* `server.starttls()`
    *   *Java Example:* `props.put("mail.smtp.starttls.enable", "true");`
    *   If these commands are **missing**, the connection remains insecure.

4.  **Trace Configuration Variables:**
    *   Does the code read from a config file (e.g., `config.smtp_secure`)?
    *   If the code *allows* an insecure connection based on an Environment Variable (e.g., `if (process.env.SMTP_SECURE === false)`), mark it as a **True Positive**. We must default to secure settings.

5.  **Check for Localhost Exceptions:**
    *   Is the hostname hardcoded to `localhost` or `127.0.0.1`?
    *   While technically unencrypted, traffic staying entirely within the local machine loopback interface is generally considered acceptable risk *if* the mail relay is on the same machine. However, if you are unsure if the relay is local, flag it for review.

## 4. Remediation Advice
To fix this vulnerability, the application must enforce encryption for all outbound mail.

1.  **Use STARTTLS (Recommended):** Connect via port 587 and issue the `STARTTLS` command immediately after connection to upgrade the stream to an encrypted channel.
2.  **Use Implicit SSL/TLS:** Connect via port 465, which wraps the connection in SSL from the very start.
3.  **Disable Insecure Fallbacks:** Ensure the client is configured to fail the connection if the server certificate is invalid or if encryption cannot be established. Do not allow downgrades to cleartext.

## 5. References
*   **CWE-319:** [Cleartext Transmission of Sensitive Information](https://cwe.mitre.org/data/definitions/319.html)
*   **CWE-200:** [Exposure of Sensitive Information to an Unauthorized Actor](https://cwe.mitre.org/data/definitions/200.html)
*   **OWASP Transport Layer Protection:** [Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html)