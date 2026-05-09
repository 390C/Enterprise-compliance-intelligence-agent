**title:** Secure Software Development Guidelines  
**category:** security process  
**sources:** [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf]  
**last_updated:** 2026‑05‑02  

# Secure Software Development Guidelines

## Summary  
The **Secure Software Development Guidelines** for Bharat Heavy Electricals Limited (BHEL) are intended to raise developer awareness about avoiding common web application vulnerabilities. The document is prepared by the CDT/ERP Team, reviewed by Subrata Rajak, GM (ERP), approved by C Venkat Rao, ED (CAPEX, SS&P and CDT), and issued by Ajay Kumar Bagati, AGM (CDT) [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.1].

## Details

### 1 Purpose & Scope  
- **Objective:** Raise awareness about best practices to avoid common web application vulnerabilities and enable developers to prevent security loopholes in applications and protect them from threats later [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.2].  
- **Scope:** The guidelines are a concise listing for the development stage and not an exhaustive OWASP reference; appendix resources may be consulted for detailed information [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.2].

### 2 Threat Landscape  
- Web applications are accessible 24/7 and often expose backend databases to attacks such as SQL injection, XSS, broken authentication, directory traversal, and information leakage [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.3].  
- Firewalls and SSL do not protect against application‑level hacking because the web interface must remain publicly reachable; port 80/443 are always open, exposing crafted requests and hostile code to the organization [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.3].

### 3 Common OWASP Vulnerabilities (as of document)  
1. SQL Injection  
2. Cross‑Site Scripting (XSS)  
3. Broken Authentication & Session Management  
4. Insecure Direct Object References  
5. Information Leakage & Improper Error Handling  
6. Insecure Cryptographic Storage  
7. Failure to Restrict URL Access  
8. Invalidated Redirects and Forwards [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.3].

### 4 Minimum Controls Before Deployment  

| Control | Description |
|---------|-------------|
| **Security Headers** (X‑Content‑Type‑Options, X‑XSS‑Protection, X‑Frame‑Options, CSP, HSTS, Referrer‑Policy, Cache‑Control, Permission‑Policy) | Mitigate clickjacking, MIME sniffing, and other header‑based attacks [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.4]. |
| **Allowed HTTP Methods** | Disallow OPTIONS method; restrict to safe methods only [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.4]. |
| **Path Traversal Restriction** | Prevent directory traversal attacks by validating paths [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.4]. |
| **SSL/TLS Cipher Strength** | Avoid CBC ciphers; use TLS 1.2/1.3 [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.4]. |
| **MFA/2FA** | Implement multi‑factor authentication for user accounts [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.5]. |
| **CAPTCHA** | Add captcha to prevent automated attacks [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.5]. |
| **Input Sanitization** | Validate and escape inputs to avoid SQL injection & XSS [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.5]. |
| **Error Handling** | Sanitize error messages; use custom error pages [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.5]. |
| **Technology Updates** | Keep libraries & frameworks up to date [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidains).pdf, p.5]. |
| **Cookie Secure/HTTPOnly Flags** | Protect session cookies from JavaScript access [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.5].

## Related Questions  
- explain secure software development guidelines  
- what is the purpose of ISMS‑02‑AA‑005?  

Return complete article.**title:** Secure Software Development Guidelines  
**category:** security process  
**sources:** [ISMS‑02-AA-005(SecureSoftwareDevtGuidelines).pdf]  
**last_updated:** 2026‑05‑02  

# Secure Software Development Guidelines

## Summary  
The **Secure Software Development Guidelines** for Bharat Heavy Electricals Limited (BHEL) are intended to raise developer awareness about avoiding common web application vulnerabilities. The document is prepared by the CDT/ERP Team, reviewed by Subrata Rajak, GM (ERP), approved by C Venkat Rao, ED (CAPEX, SS&P and CDT), and issued by Ajay Kumar Bagati, AGM (CDT) [ISMS‑02‑AA-005(SecureSoftwareDevtGuidelines).pdf, p.1].

## Details

### 1 Purpose & Scope  
- **Objective**: Raise awareness about best practices to avoid common web application vulnerabilities and enable developers to prevent security loopholes in applications, protecting them from threats later [ISMS‑02‑AA-005(SecureSoftwareDevtGuidelines).pdf, p.2].  
- **Scope**: The guidelines are a short and concise listing for the development stage and not an exhaustive OWASP reference; appendix resources may be consulted for detailed information [ISMS‑02‑AA-005(SecureSoftwareDevtGuidelines).pdf, p.2].

### 2 Threat Landscape  
- Web applications are accessible 24/7 and often expose backend databases to attacks such as SQL injection, Cross Site Scripting (XSS), broken authentication, directory traversal, and parameter manipulation [ISMS‑02‑AA-005(SecureSoftwareDevtGuidelines).pdf, p.3].  
- Firewalls and SSL provide no protection against web application hacking because the web interface must remain publicly reachable; ports 80/443 are always open, exposing crafted requests and hostile code to the organization [ISMS‑02-AA-005(SecureSoftwareDevtGuidelines).pdf, p.3].

### 3 Common OWASP Vulnerabilities (as of document)  
1. SQL Injection  
2. Cross‑Site Scripting (XSS)  
3. Broken Authentication & Session Management  
4. Insecure Direct Object References  
5. Information Leakage & Improper Error Handling  
6. Insecure Cryptographic Storage  
7. Failure to Restrict URL Access  
8. Parameter Manipulation (URL, Cookie, HTTP headers, web Forms)  
9. Directory Traversal Attacks  
10. Authentication Attacks  
11. Directory Enumeration and other exploits [ISMS‑02‑AA-005(SecureSoftwareDevtGuidelines).pdf, p.3].

### 4 Minimum Controls Before Deployment  

| Control | Description |
|---------|-------------|
| **Security Headers** (X‑Content‑Type‑Options, X‑XSS‑Protection, X‑Frame‑Options, CSP, HSTS, Referrer‑Policy, Cache‑Control, Permission‑Policy) | Mitigate clickjacking, MIME sniffing and other header‑based attacks [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.4]. |
| **Allowed HTTP Methods** | Restrict to safe methods only; OPTIONS disallowed [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf, p.4]. |
| **Input Sanitization** | Validate and escape inputs to avoid SQL injection & XSS [ISMS‑02‑AA-005(SecureSoftwareDevtGuidains).pdf, p.5]. |
| **Error Handling** | Sanitize error messages; use custom pages [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidains).pdf, p.5]. |

We need citations for all factual sentences.**Corrected Article (Principle 2)**

```yaml
title: Secure Software Development Guidelines  
category: security process  
sources: [ISMS‑02‑AA‑005(SecureSoftwareDevtGuidelines).pdf]  
last_updated: 2026‑05‑02  
keywords: secure software development, awareness, web application best practices  
related_questions: ... natural questions added  
```

**Full article**

# Secure Software Development Guidelines

## Summary
The **Secure Software Development Guidelines** for Bharat Heavy Electricals Limited (BHEL) are