Here is the triage guide for the **Missing server configuration to reduce server fingerprinting** policy, formatted as requested.

***

# Missing server configuration to reduce server fingerprinting Triage Guide

## 1. Vulnerability 101

**What is it?**
By default, most web servers and application frameworks act like over-eager greeters. When a user sends a request, the server responds not just with data, but with a "calling card" in the HTTP headers. These headers (like `Server: nginx/1.18.0` or `X-Powered-By: Express`) reveal exactly what software and version is running the application.

**Why is it dangerous?**
While knowing the server version isn't an exploit in itself, it is a critical piece of the puzzle for an attacker during the **Reconnaissance** phase.

If an attacker knows you are running a specific, outdated version of Nginx or Apache, they can search public vulnerability databases (like CVE details) to find exploits tailored exactly to your setup. Hiding this information forces attackers to guess or work harder to find an attack vector.

## 2. Context Evaluation (The "Is it Real?" Check)

Before diving into the code, determine *where* this configuration file lives. Context dictates the risk.

### Checklist:

*   **[ ] Production Code / Infrastructure as Code (IaC) (High Priority)**
    *   Is this a main configuration file (e.g., `nginx.conf`, `httpd.conf`, `web.config`)?
    *   Is this an application entry point (e.g., `app.js`, `Startup.cs`) where middleware is configured?
    *   Is this a `Dockerfile` that builds the image used in production?
    *   *Verdict:* If checked, **Triaged**. This requires remediation.

*   **[ ] CI/CD Pipeline Scripts (Medium Priority)**
    *   Is this a temporary server spun up only to run integration tests?
    *   *Verdict:* Generally **Low Risk**, but check if the configuration used here is copied into the production artifact. If the config is isolated to the pipeline runner, it may be a candidate for acceptance, but verify it is not accessible publicly.

*   **[ ] Test/Training Data (False Positive)**
    *   Is this inside a `test/` or `fixtures/` directory?
    *   Is this a mock server configuration meant only for unit testing?
    *   Is this documentation or an example config file?
    *   *Verdict:* **False Positive / Won't Fix**. Hardening mock servers used only for internal unit tests adds complexity with zero security gain.

## 3. Step-by-Step Triage Logic

Follow these steps to verify if the server is actually exposing its identity.

1.  **Identify the Technology Stack**
    *   Look at the file extension and content. Are we dealing with Nginx, Apache, Node.js (Express), ASP.NET Core, or Tomcat?

2.  **Locate the Configuration Block**
    *   Find the section where HTTP headers or global server settings are defined.
    *   **Nginx:** Look for the `http` block.
    *   **Apache:** Look for global scope or `VirtualHost`.
    *   **Node/Express:** Look for the application initialization (e.g., `const app = express()`).

3.  **Check for Explicit Disabling (The "Fix")**
    *   The scanner flagged this because it didn't see the specific line of code that turns the banners *off*. You need to verify it is truly missing.
    *   **Nginx:** Search for `server_tokens off;`. If it is missing or set to `on`, it is **Vulnerable**.
    *   **Apache:** Search for `ServerTokens Prod` and `ServerSignature Off`. If missing, it is **Vulnerable**.
    *   **Express:** Search for `app.disable('x-powered-by');`. If missing, it is **Vulnerable**.

4.  **Check for "Defense in Depth" (Mitigating Factors)**
    *   *Note: This does not make the finding a False Positive, but lowers urgency.*
    *   Is there an upstream Reverse Proxy or WAF (like Cloudflare or AWS WAF) documented in the architecture that strips these headers automatically?
    *   *Mentor Note:* Even if a WAF exists, we still recommend fixing the origin server configuration. Security controls should be applied at every layer (Defense in Depth).

## 4. Remediation Advice

The remediation depends heavily on the server technology. Here are the standard industry fixes:

### Nginx
Add the following directive to the `http` block in `nginx.conf`:
```nginx
http {
    server_tokens off;
    # ... other configurations
}
```

### Apache HTTP Server
Modify the configuration file (e.g., `httpd.conf`) to restrict information:
```apache
ServerTokens Prod
ServerSignature Off
```

### Node.js (Express Framework)
Disable the `X-Powered-By` header in your application entry file:
```javascript
const app = express();
app.disable('x-powered-by');
```

### ASP.NET Core (Kestrel)
Remove the `Server` header in `Program.cs` or `Startup.cs`:
```csharp
webBuilder.ConfigureKestrel(serverOptions =>
{
    serverOptions.AddServerHeader = false;
});
```

### PHP (php.ini)
Prevent PHP from advertising itself:
```ini
expose_php = Off
```

## 5. References

*   **OWASP Testing Guide:** [Fingerprint Web Server](https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/01-Information_Gathering/02-Fingerprint_Web_Server)
*   **CWE-200:** [Exposure of Sensitive Information to an Unauthorized Actor](https://cwe.mitre.org/data/definitions/200.html)
*   **Common Attack Pattern (CAPEC-170):** [Web Application Fingerprinting](https://capec.mitre.org/data/definitions/170.html)