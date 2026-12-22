# {{company}} Written Information Security Program — DRAFT

*Prepared {{date}} by Fintech Doctor from a code review. A starting point, not a finished policy: review with counsel and your sponsor bank before adopting.*

## 1. Owner
Qualified individual responsible for this program (16 CFR 314.4(a)): **{{owner}}**

## 2. Scope
Systems in scope: {{platforms}}. Customer information handled: {{data_types}}.

## 3. Risk assessment
Reviewed at least yearly and after material changes. Current open risks from the latest exam:
{{gaps}}

## 4. Safeguards in place
{{controls}}

## 5. Access and authentication
- Access to customer data is limited to staff who need it; reviewed quarterly.
- MFA is required for anyone accessing customer information (314.4(c)(5)).

## 6. Encryption and data handling
- Customer information is encrypted in transit and at rest (314.4(c)(3)).
- Sensitive values are masked in the UI and never logged.
- Customer information is disposed of no later than two years after last use unless retention is required (314.4(c)(6)).

## 7. Service providers
Vendors handling customer information are selected for their safeguards, bound by contract, and reassessed periodically (314.4(f)). See the vendor management policy.

## 8. Monitoring and testing
Continuous monitoring, or yearly penetration testing plus vulnerability scans every six months (314.4(d)).

## 9. Incident response
Detect, contain, notify. Deadlines: FTC within 30 days for unencrypted data on 500+ customers (314.4(j)); state breach laws (often 30–60 days); sponsor-bank contract deadlines. On-call owner: **{{owner}}**.

## 10. Reporting
The qualified individual reports to leadership at least yearly (314.4(i)).
