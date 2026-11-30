# Evidence map: what a sponsor bank's due diligence asks to see

Banks must vet fintech partners under the Interagency Guidance on Third-Party Relationships (Fed, FDIC, OCC, June 2023). There is no single standard questionnaire. Each bank uses its own, but they cluster into the areas below. `scripts/evidence.py` builds the index from this map; the dashboard's Evidence tab uses the same grouping.

| Area | Controls (FD) | Evidence a bank typically asks for | Policy draft |
|---|---|---|---|
| Governance and compliance management | FD-32, FD-08, FD-09, FD-12, FD-62, FD-63, FD-70 | Compliance owner, written programs, restriction enforcement, licensing/partner map, state registrations | `security-program.md` |
| BSA/AML and sanctions | FD-06, FD-07, FD-08, FD-11, FD-65, FD-66 | AML program, KYC/CIP flow, sanctions screening records, monitoring rules, alert metrics, SAR confidentiality | `aml-program.md` |
| Consumer compliance | FD-03, FD-04, FD-05, FD-10, FD-14, FD-15, FD-23, FD-24, FD-25, FD-26, FD-33, FD-58, FD-59, FD-67, FD-68, FD-69, FD-71, FD-72 | Marketing approvals and claims register, dispute procedure and metrics, disclosures, consent records, adverse-action notices, fair-lending testing | `dispute-procedure.md`, `claims-register.md` |
| Information security and privacy | FD-19, FD-20, FD-21, FD-22, FD-34, FD-35, FD-37, FD-38, FD-40, FD-60, FD-64 | Security program, encryption, access control, MFA, audit logs, pen-test/SOC 2 if any, incident response | `security-program.md` |
| Third parties and data | FD-12, FD-13, FD-21 | Vendor inventory, contracts with security and deletion terms, reviews, data map | `vendor-management.md` |
| Financial records and resilience | FD-01, FD-02, FD-16, FD-17, FD-18, FD-31, FD-39, FD-61 | Ledger design, daily reconciliation and breaks, wind-down plan, backups and recovery tests | `wind-down-plan.md` |

Status for each control: **In place** (verified evidence with location), **Gap** (open finding), **Decision** (accepted risk or not applicable, with owner and reason), **Needs evidence** (nothing seen yet; supply a document or code).
