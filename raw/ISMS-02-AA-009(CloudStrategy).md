# Source: ISMS-02-AA-009(CloudStrategy).pdf
Extracted: 2026-04-15
Pages: 15
---


## Page 1

 
 
DOC NO.:  
ISMS-02-AA-009 
 
REV NO.:   01 
EFF DATE: 21st Oct 2024 
 
PREPARED BY 
 
Inter-unit CFT 
 
 
REVIEWED BY 
 
Arvind Kumar Gupta,  
GM (CDT) 
 
APPROVED BY 
 
C V Rao 
ED (CAPEX, SS&P and CDT)  
 
 
 
 
DATE OF ISSUE: 
 
21st Oct 2024 
 
ISSUED BY: 
 
Ajay Kumar Bagati,  
AGM (CDT) 
 
 
 
 
BHARAT HEAVY ELECTRICALS LIMITED 
 
VERSION: 1.0 
 
 
 
 
CLOUD STRATEGY 
 


## Page 2

 
Contents 
1. 
Introduction 
................................................................................................................................................. 1 
1.1 
Why Cloud ............................................................................................................................................... 1 
2. 
Cloud Deployment Models .......................................................................................................................... 1 
2.1 
Private Cloud ........................................................................................................................................... 1 
2.2 
Public Cloud ............................................................................................................................................. 2 
2.3 
Hybrid Cloud ............................................................................................................................................ 2 
3. 
Cloud Service Models .................................................................................................................................. 3 
3.1 
Infrastructure as a service (IaaS) ............................................................................................................. 3 
3.2 
Platform as a service (PaaS) .................................................................................................................... 4 
3.3 
Software as a service (SaaS) .................................................................................................................... 4 
4. 
Journey to the cloud for BHEL: the roadmap .............................................................................................. 5 
4.1 
Identify Critical Business Applications / Services .................................................................................... 5 
4.2 
Carry out the Business Impact Analysis (BIA). ......................................................................................... 6 
5. 
Application Migration Steps ........................................................................................................................ 7 
5.1 
Assess the Application ............................................................................................................................. 7 
5.2 
Assess Application Readiness for Cloud .................................................................................................. 7 
5.3 
Identify the Right Cloud Environment ..................................................................................................... 7 
5.4 
Identify the Right Cloud Service Provider and Make the Move .............................................................. 8 
5.5 
Transition / Exit Plan 
.............................................................................................................................. 10 
5.6 
Guidance on Security for Adoption of Cloud in BHEL 
............................................................................ 10 
6. 
Review of Cloud Strategy .......................................................................................................................... 12 
 
 
 


## Page 3

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 1 of 14 
 
Internal 
 
       Page 1 of 14 
 
1. Introduction  
1.1 Why Cloud 
For nearly half a century, the economics of enterprise computing remained relatively constant. 
Enterprises purchased computing equipment and software from vendors and housed them in their 
own datacenters. 
 
And, of course, data centers incur significant expenses in operations: for everything from facilities 
maintenance and electricity to cooling, physical security, network security, the servers themselves, 
software licenses, storage networking, human resource costs and so on. 
Once functioning, the day-to-day processes of a data center can be complex, expensive and time-
consuming.  A new application requires hardware (server, network, storage) to run, and all these must 
be procured and provisioned, which can take days, weeks or longer – delaying time for the application 
to actually generate the value toward its original goal. 
Cloud has seen enormous growth in recent years in India and around the globe. Majority of the 
enterprises are shifting from physical IT infrastructure to cloud, given the benefits it offers - higher 
scalability, better customer service delivery, optimized business processes, shorter procurement cycle 
and lower customer acquisition costs. Largely, the cloud demand is driven by following factors:  
• 
Lower IT infrastructure and data storage costs  
• 
Upsurge in demand for remote workspace  
• 
Requirement of highly flexible, scalable, and reliable IT infrastructure, which enable high 
automation and agility  
• 
one-stop solution to get IT infrastructure from anywhere 
2. Cloud Deployment Models 
2.1 Private Cloud 
Private cloud (also known as an internal cloud or corporate cloud) is a cloud computing environment 
in which all hardware and software resources are dedicated exclusively to, and accessible only by, a 
single customer. Private cloud combines many of the benefits of cloud computing—including 
elasticity, scalability, and ease of service delivery—with the access control, security, and resource 
customization of on-premises infrastructure. 
 
Specific advantages of private cloud include the following: 
 
a) Full control over hardware and software choices.  
b) Freedom to customize hardware and software in any way.  
c) Greater visibility into security and access control, because all workloads run behind the 
customers’ own firewall. 
d) Fully enforced compliance with regulatory standards.  
 


## Page 4

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 2 of 14 
 
Internal 
 
       Page 2 of 14 
 
The chief disadvantage of private cloud is the higher cost, which can include the cost of purchasing 
and installing new hardware and software and the cost of managing it (which may involve hiring 
additional IT staff.) Another disadvantage is somewhat limited flexibility—once an organization 
invests in hardware and software for its private cloud, adding capacity or new capabilities requires 
additional purchases. 
 
2.2 Public Cloud 
Public cloud is a multi-tenant cloud environment, where the same computing resources are shared 
among multiple customers—sometimes hundreds or thousands of them. In public cloud, an 
independent cloud services provider owns and maintains the infrastructure, and access to resources 
is offered on a subscription basis or via pay-per-use pricing.  
 
Public cloud sacrifices much of the control and security of private cloud, but provides significant 
benefits in exchange: 
 
a) Greater elasticity and scalability: With public cloud, a customer can add capacity in response to 
unexpended surges in traffic, without purchasing and installing new hardware. 
b) Lower cost of entry: Most customers can begin using public cloud services without adding physical 
compute resources of their own. 
c) Faster access to the latest technologies: In many cases, economies of scale enable cloud providers 
to offer the latest hardware and software faster than customers could if they had to purchase and 
install them themselves. 
 
2.3 Hybrid Cloud 
A hybrid cloud integrates public and private cloud infrastructures. In this model, the two types of 
cloud are joined together into a single, flexible infrastructure, and the enterprise can choose the 
optimal cloud environment for each individual application or workload. To make best use of this type 
of cloud computing, an enterprise must rely on technologies and orchestration tools that allow it to 
move workloads seamlessly across the two environments in order to meet performance, cost, 
compliance, and security requirements. 
 
A hybrid cloud can enable an ideal division of labor—an enterprise can keep sensitive data and 
applications that can’t easily be migrated to the cloud in its on-premises data center, while using the 
public cloud for access to applications and any additional platform, storage, or compute capacity it 
might need.  
 
 
 
 


## Page 5

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 3 of 14 
 
Internal 
 
       Page 3 of 14 
 
3. Cloud Service Models 
3.1 Infrastructure as a service (IaaS) 
 
 
 
Figure - 1 
IaaS, or infrastructure-as-a-service, provides on-demand access to cloud-hosted compute, network, 
and storage resources on a pay-as-you-go basis. IaaS is for customers who want in-house control over 
their applications and platform but want to scale and shrink infrastructure resources as-needed—
instead of paying the high price of building and managing an on-premises data center with the 
capacity to accommodate highly variable or ‘spiky’ workloads. 
With this model, only the server hardware and a small amount of software (the hypervisor) is rented 
to host the application’s virtual machine (VM), where the VM consists of the operating system, 
associated system software, and the application itself. IaaS means that VMs are simply moved from 
on-premises to the cloud. 
In other words, you supply and maintain the pieces highlighted in blue in Figure – 1 above. This is the 
easiest and fastest migration strategy- it offers many benefits, including cost savings. However, it still 
means that organization will need to perform tasks such as patch management, updates, and 
upgrades. Nevertheless, IaaS is one of the most common cloud deployment patterns to date because 
it reduces the time between purchasing and deployment to almost nothing. Additionally, because it 
is the most similar to how IT operates today, it provides an easy onboarding ramp for your current IT 
culture and processes.  
 
 
 
 
 
 
 
 


## Page 6

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 4 of 14 
 
Internal 
 
       Page 4 of 14 
 
 
 
 
3.2 Platform as a service (PaaS) 
 
  
Figure - 2 
PaaS, or platform-as-a-service, provides a complete, fully-managed cloud-hosted platform—
hardware, software, development tools and infrastructure—via internet connection for customers 
who want to develop their own applications. PaaS enables software development teams to build, test, 
deploy, run, update and scale applications more quickly and inexpensively than they could if they had 
to build out and manage their own platform on-premises. 
The cloud provider maintains all system software, removing the burden of upgrades and patches from 
the IT department. In a PaaS deployment model (Figure – 2 above), all that the enterprise needs to 
focus on is deploying its code on the PaaS machines- the cloud provider ensures that operating 
systems, database software, integration software, and other features are maintained, kept up to date, 
and achieve a high SLA. 
 
Note that in Figure – 2 above the pieces in blue—the parts that the user must supply and maintain—
consist only of the application. PaaS provides IT departments with important benefits, most important 
among them being the cost savings associated with reduced or eliminated maintenance of system 
software and other rote functions. However, PaaS usually implies some redesign of the application in 
order to take best advantage of the model. 
 
3.3 Software as a service (SaaS) 
SaaS, or software-as-a-service, is application software hosted on the cloud and used over an internet 
connection via a web browser, mobile app or thin client. The SaaS provider is responsible for 
operating, managing and maintaining the software and the infrastructure on which it runs. The 
customer simply creates an account, pays a fee, and gets to work. 
 


## Page 7

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 5 of 14 
 
Internal 
 
       Page 5 of 14 
 
SaaS applications require little to no management and zero maintenance from the customer. The SaaS 
vendor is responsible for 
 
a) Provisioning, managing and maintaining all the servers, networking equipment, storage hardware 
and operating software required to run the application. 
b) Applying feature fixes and security patches as needed. 
c) Providing load balancing, redundant infrastructure, data backup, cloud security and disaster 
recovery services to prevent outages and meet the performance, availability and data protection 
standards specified in the Service Level Agreement (SLA). 
d)  
 
 
Figure – 3 : Shared Responsibility model of the cloud  
In the Figure – 3 above, the services in blue are provided by the customer, and the services in orange, 
from the cloud. 
4. Journey to the cloud for BHEL: the roadmap  
4.1 Identify Critical Business Applications / Services 
a) Attach a Business value to all the Business Applications / Services for segregating the systems into 
Critical & Non-Critical applications. 
b) The business value is determined on the basis of significance of Confidentiality, Integrity and 
Availability with respect to these Business Applications / Services.  
c) At a broad level, an information security incident may lead to 12 types of consequences (derived 
from ISO/IEC 27005:2022). In the context of our organization, these 12 consequences summarize 


## Page 8

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 6 of 14 
 
Internal 
 
       Page 6 of 14 
 
to the following five parameters which are used to calculate the business value of Business 
Applications / Services:  
i. 
Impact on Operations / Business  
ii. 
Impact on Company’s Image  
iii. 
Impact on Internal Interested Parties (employees, management, etc.) I 
iv. 
Impact on External Interested Parties (customers / vendors / Strategic Partners / Ministry, 
etc.)  
v. 
Impact on Legal or Regulatory Requirements 
 
4.2 Carry out the Business Impact Analysis (BIA). 
4.2.1 
The impact of any incident on the above 5 parameters for each Business Applications / 
Services is calculated on a scale of 1 to 5 as stated below: 
Impact on 
services 
Description 
1 
Very Low 
 2 
Low 
3 
Medium 
4 
High 
5 
Very High 
 
4.2.2 
The business value of each service is taken as the highest average value in CIA 
parameters. The Business Applications / Services having business value of 3 or above are 
defined as Critical Business Applications / Services. 
 
4.2.3 
Based on the business value of the application, the local DTG may estimate the IT 
infrastructure (compute, storage, network, security, etc.)  requirement for the 
deployment of the application. If the infrastructure is available in the Unit or centralized 
data centers of BHEL (Hyderabad and Haridwar), the application may be hosted on 
premises. 
 
4.2.4 
If the IT infrastructure required for the deployment of the application is not available in 
the Unit or centralized data centers of BHEL, the local DTG may estimate the expenditure 
required to create such an infrastructure on premises, time required and manpower 
efforts. Similarly, the expenditure and time required to host the application on cloud 
shall be assessed. Based on this comparison, the local DTG may take suitable decision 


## Page 9

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 7 of 14 
 
Internal 
 
       Page 7 of 14 
 
whether hosting the application on premises or hosting it on cloud is economic and time 
saving. 
 
4.2.5 
Further, based on the criticality of the application, local DTG and application owner may 
choose the level of security (firewalls, encryption during transit & at rest, IPS, secure 
access, multi factor authentication, etc.) required for hosting the application on cloud. 
The same shall be made part of RFP. 
 
4.2.6 
However, in case of certain services, applications and technologies that are available on 
cloud only, the same may be availed by the units from the cloud service provider/OEM 
of that applications/services. The comparison with the on prem model is not desirable 
in that case. 
5. Application Migration Steps 
5.1 Assess the Application  
Some of the factors to guide in assessing the suitability of applications migrating to cloud are listed 
below:  
a) Create inventory of the applications. 
b) Identify application architecture and technologies.  
c) Identify applications that are running on legacy platforms and require support. 
d) Identify application dependencies on any other application or hardware or platform for it to run 
successfully. 
e) Identify applications having critical data. 
f) Identify applications which are required to perform at the desired level in the event of changes of 
workload, like a sudden spike in web traffic, sudden burst/peak in application accessibility. 
Identify their peaks w.r.t. CPU & memory usage.  
g) Identify security requirement of the application such as hardcoding of IPs, logically separate 
network, encryption, etc. 
h) Identify network requirement of the applications that are required to move large amount of data. 
i) 
Identify new Initiative/applications/business processes that can be taken to the cloud. 
5.2 Assess Application Readiness for Cloud 
When assessing the application for cloud readiness, following considerations need to be taken. 
 
a) Whether the applications can be moved to cloud without making any significant changes 
b) Whether the applications can be moved to cloud after making significant changes 
c) New Initiative/applications/business processes requirement that can be taken to the cloud. 
5.3 Identify the Right Cloud Environment 
There are basically three cloud service models. Based on the requirement, BHEL may adopt the cloud 
service models as under:  


## Page 10

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 8 of 14 
 
Internal 
 
       Page 8 of 14 
 
a) Infrastructure as a Service (IaaS) 
b) Platform as a Service (PaaS) 
c) Software as a Service (SaaS) 
5.4 Identify the Right Cloud Service Provider and Make the Move 
Choose from of the three cloud service models that suits the requirement. Next BHEL needs to identify 
a Cloud Service Provider (CSP). While selecting a CSP, the following factors to be considered: 
5.4.1 
Certifications & Standards 
Providers shall comply with recognized standards and security frameworks to demonstrate 
an adherence to industry best practices and standards like IT Act, ISO 27001, Digital Personal 
Data Protection Bill/Act, MeitY empanelment, etc. The proof of the compliance shall be 
provided as and when required by BHEL. 
 
5.4.2 
Technologies 
The platform and technologies provided by the cloud service provider shall be as per BHEL 
workload requirements. 
 
5.4.3 
Data Governance 
Cloud service providers should be transparent about their data center locations. The location 
where data resides should be within geographical boundaries of India, and should be subject 
to Indian laws. Data sovereignty should be part of the datacenter selection process. 
 
5.4.4 
Scalability and Elasticity 
Different applications have different resource requirement. Cloud providers should offer both 
elastic and scalable solutions.  
 
The scalability, elasticity, on-demand availability and assignment of resources for different 
types of applications should be identified, estimated and specified in RFP  
 
Where traffic or workload demands sudden increase in resources or gradual increase over 
time, scalable cloud solution is suitable. This will enable BHEL to respond appropriately and 
cost-effectively to increase resources and improve performance. 
 
Where the resources grow or shrink dynamically in response to changing workload demands, 
like applications which are active only for a certain time period and face sudden spike in web 
traffic, such as recruitment site, appraisal system, etc., elastic cloud solution is most 
appropriate for such workloads.  
 
5.4.5 
SLAs and Uptime 
The cloud provider should provide the contractual service-level agreements and uptime (such 
as availability of cloud resources, network links at DC & DR, RPO, RTO, etc.) as defined by 
BHEL.  


## Page 11

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 9 of 14 
 
Internal 
 
       Page 9 of 14 
 
 
The RPO and RTO should be defined by BHEL based on the application requirements, criticality 
of data, etc. The same should clearly be spelled out in the RFP. 
 
5.4.6 
Security and Compliance 
In the constantly evolving security landscape, maintaining security and integrity of data and 
applications has become a big concern for the organizations. As a result, Governments and 
industry have created regulations, standards and best practices to mitigate the security risks. 
 
The cloud provider should ensure compliance with country and local regulations as well as 
with industry standards. In addition, how the cloud provider helps to maintain the security of 
the applications and data should be examined. Determining the level of physical security of 
cloud data centers, requirement of encryption and strong authentication, authorization, 
event logging and audit trails should be made part of RFP.  
 
Adherence to security standards like ISO/IEC 27001, BCP plan, regular vulnerability 
assessments, risk treatment, penetration testing, etc., are some of the measures that should 
be implemented by CSPs and made part of RFP for the selection of CSP. 
 
Some of the criteria for selecting CSP, and desirable controls that should be put in place by a 
CSP for ensuring data and application security are as under. These may be suitably 
incorporated in the RFP. 
 
a) The CSP should be MeitY empaneled. 
b) CSP should have physical and perimeter security in place to prevent unauthorized access 
to the datacenter.  
c) Entry to cloud datacenters should be access controlled. Only authorized personnel should 
be allowed to enter in datacenter. 
d) The cloud datacenters should be under video surveillance 24x7. The backup of recording 
shall be done and retained as per policy. 
e) Necessary hardening measures should be taken for all the servers and shall be patched 
for new vulnerabilities. 
f) All the servers shall have up-to-date antivirus software. 
g) All the servers shall have the latest OS updates / patches. 
h) CSP should have a Business Continuity Plan (BCP)/DR to ensure protection against 
environmental threats including floods, earthquakes, lightning, fire, natural disasters, civil 
unrest or other threats that could disrupt operations of a data center. 
i) 
CSP shall have IT infrastructure security to prevent damage, loss, compromise or theft of 
assets. 
j) 
CSP shall execute preventive maintenance of all data center equipment in order to avoid 
disruption of services due to equipment failures. 


## Page 12

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 10 of 14 
 
Internal 
 
       Page 10 of 14 
 
k) CSP shall do safe disposal or reuse of any data center equipment, in particular any devices 
that might contain critical data. Before disposal or reuse, all the storage devices should 
be formatted. 
l) 
CSP shall carry out regular backup of stored data, should have redundancy of equipment, 
as well as continuity plans for handling situations leading to equipment failure. 
m) Periodic restoration of data from backup should be carried out to ensure effectiveness of 
data backup process. 
5.5 Transition / Exit Plan 
5.5.1 
Proper transition / exit plan should be there to safeguard BHEL’s interest in the following 
situations:  
a) Switch over to other service provider on expiry of the contract 
b) Switch over to other service provider in case of poor performance/service by the vendor 
c) Contractual dispute with the service provider 
d) Bankruptcy of the service provider 
5.5.2 
In a transition / exit plan, the following factors, not limited to, shall be taken care: 
a) It should be clearly defined that BHEL is the owner of the data and that the cloud service 
provider should only use the data for providing the services. 
b) Backup all of information/data to ensure that nothing is lost during a data transfer. 
c) The cloud service provider should be provided a reasonable transition period after the 
termination of agreement so that BHEL has sufficient time to transfer the data, 
applications and relevant configuration data. 
d) The cloud service provider should provide necessary handholding and transition support 
to ensure the continuity and performance of the services.  
e) The cloud service provider should hand over the data whenever the agreement expires 
or is terminated.  
f) The cloud service provider should provide support in migration of the VMs, data, content 
and any other assets to the new environment or on other cloud service provider’s 
offerings as provided by BHEL to enable successful deployment and running of the 
services. 
g) The data should be delivered in a readable format (such as CSV, XLS, XML etc.) and on the 
medium provided by BHEL.  
h) The cloud service provider should erase all the data within an agreed period after expiry 
or termination of the agreement.  
5.6 Guidance on Security for Adoption of Cloud in BHEL 
5.6.1 
NDA needs to be signed by the service provider for data privacy and non-disclosure of 
information. 
5.6.2 
To ensure that data/information/business process receives an appropriate level of 
protection, the data/information/ business process may be classified based on their 


## Page 13

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 11 of 14 
 
Internal 
 
       Page 11 of 14 
 
criticality (Publicly available information, Internally available within BHEL and Restricted 
/ Confidential information). 
5.6.3 
Access to systems and applications shall be controlled and secured. Unauthorized access 
is not permitted.  
5.6.4 
The System specification shall clearly reflect the access rights to be given to the users or 
the types or users provisioned in the Business Applications / mobile apps.  
5.6.5 
User registration form for services other than business applications / mobile apps shall 
have details of the users for the basic authentication.  
5.6.6 
All web-based applications shall be accessible through Secure Socket Layer (SSL) protocol 
/ https. 
5.6.7 
To protect the confidentiality, authenticity and/or integrity of information, the data may 
be encrypted in transit and at rest.  
5.6.8 
For protecting data at rest & sensitive data such as OS level passwords, etc. shall be 
encrypted. 
5.6.9 
Use secure Virtual Private Network to access Cloud infrastructure and services. 
5.6.10 Use preferably, separate virtual networks and user accounts to access the cloud in order 
to reduce security risks. 
5.6.11 All computers connected to cloud via VPN or any other technology must use properly 
configured and the most up-to-date anti-virus software, OS Patches. This includes all 
personally owned computers / tabs / laptops or any other mobile device, provided or not 
provided by BHEL. 
5.6.12 Use IP Whitelisting to allow connections from certain IPs and deny all others where 
applicable. 
5.6.13 Use multi-factor authentication, wherever options are available. 
5.6.14 Install updated Anti-virus software on the system and ensure periodic patching is 
performed. 
5.6.15 Perform periodic vulnerability assessment (VA) and penetration testing (PT) to check for 
any existing vulnerabilities and ensure the same are patched up. 
5.6.16 Ensure Operating System Hardening is performed on the system. 
5.6.17 All logs of critical system shall be monitored and analyzed for the intrusion and attacks. 
5.6.18 Regularly monitor network traffic logs. 
5.6.19 All the logs generated by various information systems are protected and only 
administrator has rights to view and analyze the logs. 
5.6.20 All the event logs recording user activities, exceptions and fault events are recorded and 
retained. 
5.6.21 All critical servers shall log successful and rejected logon attempts. 
5.6.22 All start up and stopped services shall be logged. 
5.6.23 For logging onto various services: 
a) All successful and failed login access to server shall be logged along with login name, 
terminal identity or location, date and time. 


## Page 14

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 12 of 14 
 
Internal 
 
       Page 12 of 14 
 
b) Appropriate limited access permission shall be configured on file 
system/partition/directory to restrict unauthorized access. 
5.6.24 A general notice warning shall be displayed while terminal log-on process. The logon 
banner needs to clearly state the following: 
a) Unauthorized access is prohibited 
b) Usage of this system is being monitored and disciplinary action would be taken for 
any misuse 
c) The terminal log-on banner shall not provide any help or there should not be any 
cached credential which would help unauthorized user. 
d) The log-on information shall be validated only on completion of all input data. In 
case of error, the system should not indicate which part of data is correct or 
incorrect. 
5.6.25 On successful terminal log-on following information shall be displayed: 
a) Date and time of the previous successful log-on 
b) Details of any unsuccessful log-on attempts since last successful log-on. 
5.6.26 System Administrator shall implement the inactive or idle terminal time-out on server to 
prevent unauthorized access. The time-out should terminate the terminal or session after 
5 minutes of inactivity. 
5.6.27 The user rights for business applications / mobile apps and other services are reviewed 
regularly and the same is recorded. 
5.6.28 The system administrators should log-in with their own unique user-id and password. It 
may be ensured that they do not log in using root or admin. These logs should be 
protected and reviewed at least once in a year. 
5.6.29 Ensure regular backup of the data as per the data retention policy of BHEL. In case of 
critical applications, if required, a copy of weekly/monthly/quarterly backup be obtained 
from the service provider and kept at BHEL premises. 
5.6.30 Source code on each application/mobile app lies with the respective system developer 
and the same is backed up. 
6. Review of Cloud Strategy 
The review of cloud strategy document shall be done once in every 2 years or as and when required 
by an inter unit committee and approved by Head CDT. 
 
 
 
************************End************************** 
 
 


## Page 15

 
 
 
CLOUD STRATEGY 
Doc. No.: ISMS-02-AA-009 
Version: 1.0, Rev. No.:  01 
Page 13 of 14 
 
Internal 
 
       Page 13 of 14 
 
RECORD OF REVISIONS 
S. No. Date 
Version 
Revision 
Detail 
1.  
05.08.2023 
1.0 
00 
Cloud Strategy Created  
2.  
21.10.2024 
1.0 
01 
Document revised w.r.t. ISO/IEC 27001: 2022 version 
– Identifying critical Business Applications / Services 
and carrying out BIA 
 
