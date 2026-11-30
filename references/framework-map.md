# Framework map

What each FD check maps to in the frameworks auditors and banks ask about. Use it to tell a reviewer "this is PCI 3.4.1 / SOC 2 CC6.1 / Safeguards 314.4(c)(1)". It's a crosswalk, not the standards themselves: PCI DSS applies only where card data is in scope, SOC 2 only if you pursue a report, and GLBA Safeguards to non-bank financial institutions under FTC jurisdiction.

PCI DSS control numbers follow v4.0.1 as summarized in the MIT-licensed `fsi-compliance-checker` reference (credited in NOTICE.md). SOC 2 IDs are AICPA Trust Services Criteria (2017, revised points of focus 2022). Safeguards cites are 16 CFR 314.4.

| FD | PCI DSS v4.0.1 | SOC 2 TSC | GLBA Safeguards | Other primary sources |
|---|---|---|---|---|
| FD-01 | — | PI1 (processing integrity) | — | Sponsor-bank program agreement |
| FD-02 | — | PI1, CC7.2 | — | FDIC proposed 12 CFR 375 (verify status) |
| FD-03 | — | — | — | FTC Act §5 (15 USC 45); 12 USC 5531, 5536 |
| FD-04 | — | — | — | 12 CFR 1005.11; 12 CFR 1026.13 |
| FD-05 | — | — | — | 12 CFR 1005.11(c); 12 CFR 1026.13 |
| FD-06 | — | — | — | 31 CFR Ch. V (OFAC); 50 USC 1705 |
| FD-07 | — | — | — | 31 USC 5318(h); 31 CFR 1022.210 |
| FD-08 | — | — | — | Bank program agreement / consent order |
| FD-09 | — | — | — | 18 USC 1960; 31 CFR 1022.380; state MTL statutes |
| FD-10 | — | — | — | 12 CFR 328 Subpart B; 18 USC 709 |
| FD-11 | — | — | — | 31 USC 5318(g)(2) |
| FD-12 | 12.8 | CC9.2 | 314.4(f) | Interagency TPRM Guidance (June 2023) |
| FD-13 | 12.8 | CC9.2, C1.2 | 314.4(c)(6), 314.4(f) | State breach-notice laws |
| FD-14 | — | — | — | 15 USC 8403 (ROSCA); Cal. Bus. & Prof. Code 17602 |
| FD-15 | — | — | — | 15 USC 1601 et seq. (TILA); 12 CFR 1026 |
| FD-16 | — | PI1 | — | 12 CFR 1005.11 (error claims) |
| FD-17 | — | PI1 | — | — |
| FD-18 | 6.2.4 | CC6.6 | 314.4(c)(4) | — |
| FD-19 | 3.3.1, 3.4.1, 3.5.1 | CC6.1 | 314.4(c)(3) | Card-network rules |
| FD-20 | 3.5.1, 10 (never log PAN/CVV) | CC6.1, C1.1 | 314.4(c)(3), 314.4(j) | State breach-notice laws |
| FD-21 | 12.8 | CC9.2 | 314.4(f) | GDPR Art. 28 (EU users) |
| FD-22 | 10.2.1, 10.3.2–10.3.4, 10.5.1 | CC7.2 | 314.4(c)(8) | 31 CFR 1010.430 (BSA records) |
| FD-23 | — | — | — | 16 CFR 312 (COPPA); 12 CFR 1026.51(b) |
| FD-24 | — | — | — | 15 USC 7001(c) (E-SIGN) |
| FD-25 | — | — | — | 12 CFR 1002.9; 15 USC 1681m |
| FD-26 | — | — | — | 12 CFR 1002; CFPB Circular 2022-03 |
| FD-27 | — | — | — | 12 CFR 1005 Subpart B |
| FD-28 | — | — | — | Securities Act §5; Advisers Act |
| FD-29 | — | — | — | State unclaimed-property laws |
| FD-30 | 12.8 | CC9.2 | — | Card-network monitoring programs |
| FD-31 | — | A1.3 | — | FDIC proposed 12 CFR 375 (verify status) |
| FD-32 | 12.1, 12.10 | CC1–CC5, CC7.4 | 314.4(a)–(j) | — |
| FD-33 | — | — | — | 12 USC 5531, 5536; FTC Act §5 |
| FD-34 | 7.2.1 | CC6.1 | 314.4(c)(1) | — |
| FD-35 | 3.6, 8.6.2 | CC6.1 | 314.4(c)(1) | — |
| FD-36 | 6.2.4 | CC6.1 | 314.4(c)(4) | — |
| FD-37 | 6.4.1 | CC6.6 | — | — |
| FD-38 | 8.4.2 | CC6.1 | 314.4(c)(5) | — |
| FD-39 | — | A1.2, A1.3 | — | — |
| FD-40 | 6.4.3 | CC6.6 | 314.4(c)(4) | — |
| FD-41 | — | — | — | 17 CFR 248 (Reg S-P); Form 8-K Item 1.05 |
| FD-42 | — | P2.1 | — | GDPR Art. 6, 44 |
| FD-43 | — | P2.1 | — | Cal. Penal Code 631 (CIPA) |
| FD-44 | — | P2.1 | — | 740 ILCS 14 (BIPA) |
| FD-45 | — | P2.1 | — | Cal. Civ. Code 1798.120 (CCPA) |
| FD-46 | — | — | — | 47 USC 227 (TCPA) |
| FD-47 | — | — | — | 15 USC 7701 et seq. (CAN-SPAM) |
| FD-48 | — | — | — | ADA Title III; WCAG 2.1 AA |
| FD-49 | — | — | — | Local licensing; GDPR Ch. V |
| FD-50 | 6.3.2, 6.3.3 | CC7.1 | 314.4(c)(4) | — |
| FD-51 | — | — | — | Open-source licenses |
| FD-52 | 6.2.4 | CC6.1 | 314.4(c)(1) | — |
| FD-53 | 6.5.1 | CC8.1 | 314.4(c)(7) | — |
| FD-54 | — | C1.1 | 314.4(f) | — |
| FD-55 | — | CC8.1 | 314.4(c)(4) | — |
| FD-56 | 6.2.1 | CC8.1 | 314.4(c)(4) | — |
| FD-57 | — | CC8.1 | — | — |
| FD-58 | — | P1.1, P2.1 | — | 12 CFR 1016 (Reg P) |
| FD-59 | — | — | — | 12 CFR 1030.8 (Reg DD) |
| FD-60 | 3.4.1 | CC6.1 | 314.4(c)(1) | — |
| FD-61 | 3.3.1, 6.4.3 | — | — | Processor terms of service |
| FD-62 | — | — | — | See `state-rules.md` |
| FD-63 | 7.2.2, 10.2.1 | CC5.1, CC6.3 | 314.4(c)(1) | SOX §404 (public companies); sponsor-bank dual-control terms |
| FD-64 | 3.2.1 | C1.2, P4.2 | 314.4(c)(6) | 31 CFR 1010.430; GDPR Art. 17(3)(b); Cal. Civ. Code 1798.105(d) |
| FD-65 | — | — | — | 31 CFR 1010.230; 31 CFR 1022.210 |
| FD-66 | 8.3.4, 8.4.2 | CC6.1, CC7.2 | 314.4(c)(5) | 12 CFR 1005.6; Nacha fraud-monitoring rules |
| FD-67 | — | PI1 | — | 12 CFR 1005.9, 1005.18 |
| FD-68 | — | P2.1, P4.1 | — | 12 CFR 1016 (Reg P); 12 CFR 1033 (stayed) |
| FD-69 | — | — | — | MLA 10 USC 987, 32 CFR 232; SCRA 50 USC 3937 |
| FD-70 | — | — | — | GENIUS Act (2025); BSA; state money transmission |
| FD-71 | — | — | — | FDCPA 15 USC 1692; Reg F 12 CFR 1006; UDAAP 12 USC 5531 |
| FD-72 | — | — | — | EFTA §913; Reg E 12 CFR 1005.10(e) |
| FD-H1 | — | CC9.2 | — | HIPAA 45 CFR 164.502(e), 164.308(b) (business associate contracts) |
| FD-H2 | — | P1, CC6.1 | — | HIPAA 45 CFR 164.502(a); FTC/OCR joint guidance on tracking technologies |
| FD-H3 | — | CC9.2, P6 | — | HIPAA 45 CFR 164.502(e) (an LLM vendor handling PHI is a business associate) |
| FD-H4 | 7.2 | CC6.1–CC6.3 | — | HIPAA 45 CFR 164.312(a) (access control), 164.308(a)(4) |
| FD-H5 | 10.2 | CC7.2 | — | HIPAA 45 CFR 164.312(b) (audit controls), 164.308(a)(1)(ii)(D) |
| FD-H6 | 3.5, 4.2 | CC6.7 | — | HIPAA 45 CFR 164.312(a)(2)(iv), 164.312(e) (encryption) |
| FD-H7 | 10.2 | CC6.1 | — | HIPAA 45 CFR 164.502(b) (minimum necessary), 164.312(b) |
| FD-H8 | 12.10 | CC7.3–CC7.5 | — | HIPAA 45 CFR 164.400–414 (breach notification) |
| FD-H9 | — | P4, P6 | — | HIPAA 45 CFR 164.502(a)(5)(ii) (sale of PHI); 164.508 authorization |
| FD-H10 | — | P1–P8 | — | FTC Health Breach Notification Rule, 16 CFR 318; state health-privacy laws |
| FD-E1 | — | CC6.1 | — | PSD2 Art. 97; RTS (EU) 2018/389 |
| FD-E2 | — | CC6.1 | — | RTS (EU) 2018/389 Art. 5 |
| FD-E3 | — | P1–P8 | — | GDPR Art. 6, 12–22, 28, 30, 44–46 |
| FD-E4 | — | PI1 | — | Regulation (EU) 2024/886 |
| FD-E5 | 12.8, 12.10 | CC7.3–CC7.5, CC9.2 | — | DORA, Regulation (EU) 2022/2554 |
| FD-E6 | — | — | — | MiCA, Regulation (EU) 2023/1114 |
| FD-E7 | — | — | — | GDPR Art. 22; AI Act Annex III; Directive (EU) 2023/2225 |
| FD-E8 | — | — | — | AMLD4/5; AMLR, Regulation (EU) 2024/1624 |
