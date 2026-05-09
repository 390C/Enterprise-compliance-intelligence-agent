# Source: ISMS-02-AA-005(SecureSoftwareDevtGuidelines).pdf
Extracted: 2026-04-15
Pages: 10
---


## Page 1

Internal 
 
 
DOC NO.: 
ISMS-02-AA-005 
 
REV NO.:   03 
EFF DATE: 
21st Oct 2024 
PREPARED BY 
 
CDT/ERP Team 
 
REVIEWED BY 
 
Subrata Rajak, 
GM (ERP) 
APPROVED BY 
 
C Venkat Rao, 
ED (CAPEX, SS&P and CDT) 
 
 
 
DATE OF ISSUE: 
21st Oct 2024 
ISSUED BY: 
Ajay Kumar Bagati,  
AGM (CDT) 
 
 
 
 
 
 
BHARAT HEAVY ELECTRICALS LIMITED 
 
VERSION: 2.0 
 
 
 
 
 
 
 
 
  
Secure Software Development Guidelines 
 


## Page 2

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 1 of 10 
 
Internal 
 
Preface 
 
As developer generally we think that the security is not our concern or area and we don’t look into this. 
They are generally not aware of Web Application related Security Issues and sometimes they are in 
hurry to fulfill the requirements of the customers and develop the applications without following any 
Standard practices. There is also the predominant thinking that web applications vulnerability does not 
have the capability of inflicting major damage. Firewalls and SSL provide no protection against web 
application hacking, simply because access to the website has to be made public. Port 80 or 443 is 
used by all HTTP/https traffic and therefore always has to be left open, thus exposing the organization 
to security threats from crafted requests, hostile mobile code, and inappropriate web content.  Web 
applications often have direct access to backend data such as customer databases and, hence, control 
valuable data and are much more difficult to secure. Most web applications are custom-made and, 
therefore, involve a lesser degree of testing than off-the-shelf software.  Consequently, custom 
applications are more susceptible to attack. Security & Restrictions are always inconvenient. 
 
Objective   
 
To raise awareness about the various best practices through which common web application 
vulnerabilities can be avoided and mitigated. This will enable the developers to prevent security 
loopholes in applications and will help in protecting their applications form common threats and 
additional fixing efforts later. 
 
Scope  
 
The document intends to be a short and concise listing of the best practices to be followed while 
application development stage, so that the commonly known vulnerabilities (as enumerated by OWASP 
from time to time) are avoided in the application. This document is not a treatise on various OWASP 
vulnerabilities. For detailed information, the resources listed in appendix may be referred. The 
document is meant for awareness and guidance purpose to the developers. The developer may 
suitably follow the guidelines as required/applicable. 
Why Secure Web Applications 
 
Website security is a top concern for the organization. Increasingly, hackers are concentrating their 
efforts on web-based applications –forms, login pages, dynamic content, etc., accessible 24/7 from 
anywhere in the world. Insecure web applications provide easy access to backend corporate databases 
and also allow hackers to perform illegal activities using the attacked sites. A victim’s website can be 
used to launch criminal activities such as hosting phishing sites or to transfer illicit content, while 
abusing the website’s bandwidth and making its owner liable for these unlawful acts. Hackers already 
have a wide collection of attacks that they regularly launch against organizations including SQL 
Injection, Cross Site Scripting, Directory Traversal Attacks, Parameter Manipulation (e.g., URL, Cookie, 
HTTP headers, web Forms), Authentication Attacks, Directory Enumeration and other exploits.  
 
Web applications –forms, login pages, dynamic content, and other bespoke applications are designed 
to allow website visitors to retrieve and submit dynamic content including varying levels of personal 


## Page 3

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 2 of 10 
 
Internal 
and sensitive data. If these web applications are not secure, then organization’s entire database of 
sensitive information is at serious risk.  
  
Factors that lead to such exposure  
 
• 
Websites and related web applications must be available 24 hours a day, 7 days a week to 
provide the required service to customers, employees, suppliers and other stakeholders.  
• 
Firewalls and SSL provide no protection against web application hacking, simply because 
access to the website has to be made public.    
• 
Web applications often have direct access to backend data such as customer databases 
and, hence, control valuable data and are much more difficult to secure.  
• 
Most web applications are custom-made and, therefore, involve a lesser degree of testing 
than off-the-shelf software.  Consequently, custom applications are more susceptible to 
attack.  
Common Web Application Vulnerabilities 
1) SQL Injection 
2) Cross-Site Scripting (XSS) 
3) Broken Authentication and Session Management 
4) Insecure Direct Object References 
5) Cross-Site Request Forgery (CSRF) 
6) Information Leakage and Improper Error Handling 
7) Insecure Cryptographic Storage 
8) Failure to Restrict URL Access 
9) Invalidated Redirects and Forwards  
 
 
 *This listing is not comprehensive and based on the OWASP common list of vulnerabilities, which 
change from year to year and needs to be referred during development. 
 
Following are some minimum controls which should at least be implemented before making any 
application live: 
 
1. Security Headers (X-Content-Type-Options, X-XSS-Protection, X-Frame-Options, Content-
Security-Policy, Strict-Transport-Security, Referrer-Policy, Cache-Control, Permission-Policy) 
2. Allowed HTTP Methods (OPTIONS method should not be allowed) 
3. Restriction for path traversal 
4. SSL Weak cipher and TLS (Avoid using CBC ciphers, upgrade to TLS 1.2 or 1.3) 
5. MFA/2FA implementation 
6. Captcha Implementation 
7. Input sanitization (To prevent SQL injection, XSS, etc) 
8. Error Handling (Includes web page as well as Authentication failure message) 
9. Update technology versions on timely basis 
10. Cookie Attributes (Set Secure and HTTPOnly flags) 


## Page 4

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 3 of 10 
 
Internal 
11. Restrict internal apps/pages to be accessible only to concerned group of people. 
12. Avoid disclosing sensitive information (like Server IPs, User ID / Password, Technology stack, 
etc) 
13. Implement Rate Limiting 
 
Prevention of SQL Injection 
 
Input validation: validate user inputs  
 
All user supplied inputs should be validating before using: 
 
• 
Length check (minimum maximum length)  
• 
Range check if a numeric 
• 
Data-type (string, integer etc.).  
• 
Null allowed/Not 
• 
Identify allowable characters: If it's well-structured data, like dates, social security numbers, 
zip codes, e-mail addresses, etc. then the developer should be able to define a very strong 
validation pattern. 
• 
Specific legal values(enumeration) 
. 
 
Strong parameterized query API 
 
▪ 
Use of Prepared Statements.  
▪ 
Use of Stored Procedure. 
                     
 
AVOID dynamic SQL, like  
Sql=sql+”lastname like ‘”+lastname+”’”; 
 
Escaping all User Supplied Input: Escape all user supplied input using the proper escaping 
scheme for the database you are using Construct your own Oracle Encoder or use OWASP ESAPI 
Encoders. 
               
Avoid Information leakage and improper exception handling: Sensitive data should not be 
given to hacker usually while exception handling. 
▪ 
Sanitize error messages. 
▪ 
Do not display stack traces in case of exception. 
▪ 
Use of user defined error pages 
 
Execute with least DB user privilege 
▪ 
AVOID using “root” or “dba” accounts to access the database for web applications. 
▪ 
Create a new login/user specifically for each application and deny access to all objects that 
are unnecessary to be used by the applications. 
 


## Page 5

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 4 of 10 
 
Internal 
Prevention of XSS 
• 
Proper Input validation as discussed above 
• 
Filtering user input. User input includes things stored in GET Query strings, POST data, 
Cookies, URLs etc. Use white-listing (what is allowed), reject if invalid, instead of filtering 
out black-list (what is not allowed). 
• 
Html output escaping : 
▪ Global escaping 
 
• 
Using HTTP-only cookies (cookies not accessible via JavaScript) 
▪ Introduced with Servlet 3  
 
                  cookie.setHttponly (true); 
▪ Since tomcat 6.0.20 for session cookies  
 
                <context useHttpOnly=”true”> 
 
                  
▪ Manual workaround 
 
 
                String sessionid = request.getSession().getId(); 
 
                response.setHeader("SET-COOKIE", "JSESSIONID=" + sessionid + "; 
HttpOnly"); 
 
• 
Do not embed content from other sites unless you really trust them. 
 
• 
A script must never evaluate something passed as a parameter to the page. 
 
 
 
Prevention of Broken Authentication and Session Management 
• 
Password Strength - passwords should have restrictions that require a minimum size and 
complexity for the password. Complexity typically requires the use of minimum combinations of 
alphabetic, numeric, and/or non-alphanumeric characters in a user’s password (e.g., at least 
one of each). Users should be required to change their password periodically. Users should be 
prevented from reusing previous passwords.  
• 
Password Change Controls - A single password change mechanism should be used wherever 
users are allowed to change a password, regardless of the situation. Users should always be 
required to provide both their old and new password when changing their password (like all 
account information). If forgotten passwords are emailed to users, the system should require 
the user to reauthenticate whenever the user is changing their e-mail address, otherwise an 
attacker who temporarily has access to their session (e.g., by walking up to their computer while 
they are logged in) can simply change their e-mail address and request a ‘forgotten’ password 
be mailed to them.  
• 
Protecting Credentials in Transit - The only effective technique is to encrypt the entire login 
transaction using something like SSL. Simple transformations of the password such as hashing 
it on the client prior to transmission provide little protection as the hashed version can simply 


## Page 6

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 5 of 10 
 
Internal 
be intercepted and retransmitted even though the actual plaintext password might not be 
known.  
• 
Session ID Protection – Ideally, a user’s entire session should be protected via SSL. If this is 
done, then the session ID (e.g., session cookie) cannot be grabbed off the network, which is 
the biggest risk of exposure for a session ID. If SSL is not viable for performance or other 
reasons then session IDs themselves must be protected in other ways. First, they should never 
be included in the URL as they can be cached by the browser, sent in the referrer header, or 
accidentally forwarded to a ‘friend’. Session IDs should be long, complicated, random numbers 
that cannot be easily guessed. Session IDs can also be changed frequently during a session to 
reduce how long a session ID is valid. Session IDs must be changed when switching to SSL, 
authenticating, or other major transitions. Session IDs chosen by a user should never be 
accepted.  
• 
Browser Caching – Authentication and session data should never be submitted as part of a 
GET, POST should always be used instead. Authentication pages should be marked with all 
varieties of the no cache tag to prevent someone from using the back button in a user’s browser 
to back up to the login page and resubmit the previously typed in credentials. Many browsers 
now support the AUTOCOMPLETE=OFF flag to prevent storing of credentials in auto complete 
caches. 
Prevention of Insecure Direct Object Reference 
 
• 
Include/library files should be kept out of the Web root 
 
• 
Avoid exposing your private object references to users whenever possible, such as primary 
keys or filenames The best solution is to use an index value or a reference map to prevent 
parameter manipulation attacks 
 
• 
Validate any private object references extensively with an "accept known good" approach  
 
• 
Verify authorization to all referenced objects 
Prevention of CSRF 
• 
Ensure that no XSS vulnerability exists 
 
• 
Re-authenticate for every access of user sensitive data 
 
• 
Strong Session Management  
 
• 
Pass unique IDs in form submission (Application session management should not be 
relying only on information which is known by the browser. When a user requests a page, a 
unique token is generated by server and stored as hidden field in form. When the page is 
submitted server can compare the token it has saved and submitted by user) 
• 
Use of CAPCHA   
  


## Page 7

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 6 of 10 
 
Internal 
• 
Proper use of GET and POST HTTP Methods: 
▪ Use GET if: The interaction is more like a question (i.e., it is a safe operation such 
as a query, read operation, or lookup).  
▪ Use POST if: 
1. The interaction is more like an order, or  
2. The interaction changes the state of the resource in a way that the user would 
perceive (e.g., a subscription to a service), or  
3. The user is held accountable for the results of the interaction 
    
 Information Leakage and Improper Error Handling 
Information leakage and improper error handling happen when web applications do not limit the 
amount of information they return to their users. A classic example of improper error handling 
is when an application doesn’t sanitize SQL error messages that are returned to the user. Upon 
receiving a SQL error message an attacker will immediately identify a place for identifying 
injection flaws. 
The main purpose is, getting error messages from the web application. The more information 
these messages have, the more possibilities the attacker will have to hack the website. Of 
course, to get error messages, the user will force susceptible situations where errors may occur. 
Applications frequently generate error messages and display them to users. Many times these 
error messages are quite useful to attackers, as they reveal implementation details or 
information that is useful in exploiting vulnerability. There are several common examples of this:  
• 
Detailed error handling, where inducing an error displays too much information, such as 
stack traces, failed SQL statements, or other debugging information. 
• 
Functions that produce different results based upon different inputs. For example, supplying 
the same username but different passwords to a login function should produce the same 
text for no such user, and bad password. However, many systems produce different error 
codes. 
Sometimes, web applications may leak information about internal working, processes on the 
system, functions and API's, and they can even violate privacy policies. This is an important 
lack of security, but showing detailed error bugs or debug code is as well. Attackers may use 
this code and info to find out where the system is weak and how to access to it.  
ERROR:  unterminated quoted string at or near "'''" 
‘ORA-1289p: value too large for column tablename.column (actual 16, maximum 15)’ 
Error: - select utitle, uname, username, passwd from web_users where username = 
'archwr' and passwd = '1' or '1'=1111' prob: java.sql.SQLException: ORA-01756: quoted 
string not properly terminated 


## Page 8

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 7 of 10 
 
Internal 
Insecure Cryptographic Storage 
 
Protecting sensitive data with cryptography has become a key part of most web applications. 
Simply failing to encrypt sensitive data is very widespread. Applications that do encrypt 
frequently contain poorly designed cryptography, either using inappropriate ciphers or making 
serious mistakes using strong ciphers. These flaws can lead to disclosure of sensitive data and 
compliance violations. 
Basic Flaws: In this the most common problems are:  
• 
Not encrypting sensitive data  
• 
Using home grown algorithms  
• 
Insecure use of strong algorithms  
• 
Continued use of proven weak algorithms (MD5, SHA-1, RC3, RC4, etc…)  
• 
Hard coding keys, and storing keys in unprotected stores  
(The organization as of now are not dealing with cryptography and its algorithms. The 
vulnerability mitigation measures pertaining to it are not application in our current 
development profile). 
Failure to Restrict URL Access 
• 
Attacker, who is an authorized system user, simply changes the URL to a privileged page. 
Is access granted? Anonymous users could access private pages that aren’t protected. Use 
authentication for protected web pages. 
 
 Example:-http://example.com/app/getappInfo 
 
    
  http://example.com/app/admin_getappInfo 
 
• 
Use single sign on / strong session management 
Invalidated Redirects and Forwards 
 
• 
Avoid using redirects and forwards. 
 
• 
If used, don’t involve user parameters in calculating the destination. This can usually be 
done. 
 
• 
If destination parameters can’t be avoided, ensure that the supplied value is valid, and 
authorized for the user. It is recommended that any such destination parameters be a 
mapping value, rather than the actual URL or portion of the URL, and that server side code 
translate this mapping to the target URL. 
 
• 
Avoid executing command with user supplied data 


## Page 9

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 8 of 10 
 
Internal 
Testing using Web Application Scanning Tool 
Web Application scanning tool (Eg. Paros, ZAP, W3af, Burp Suite etc.) identifies security vulnerabilities 
during internal testing process. It will review the source code and detect potential security issues that 
needs to be addressed.  
 
References: 
          
1) OWASP : https://www.owasp.org  ,  
2) OWASP top 10: https://www.owasp.org/index.php/Category:OWASP_Top_Ten_Project 
3) OWASP: http://en.wikipedia.org/wiki/OWASP 
 
 
 
 
 
 
*************************************End********************************* 
 
 


## Page 10

 
 
 
 
 
SECURE SOFTWARE DEVELOPMENT GUIDELINES 
Doc. No.: ISMS-02-AA-005 
Version: 2.0, Rev. No.:  03 
Page 9 of 10 
 
Internal 
 
RECORD OF REVISIONS 
Sl. 
Date 
Version 
Revision 
Detail 
1.  
16.03.2015 
2.0 
00 
Document created as per ISO standard  
2.  
18.07.2018 
2.0 
01 
Document revised wrt consolidation of ISMS certificate across 
Delhi NCR based offices  
3.  
20.12.2018 
2.0 
02 
Document revised wrt consolidation of ISMS certificate across 
Delhi NCR based offices & Haridwar  
4.  
21.10.2024 
2.0 
03 
Document reviewed and updated as per latest OWASP 
guidelines.  
 
 
 
