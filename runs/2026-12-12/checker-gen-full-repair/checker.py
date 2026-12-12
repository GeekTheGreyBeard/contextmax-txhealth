#!/usr/bin/env python3
"""checker.py - corpus-grounded review of a Texas hospital district policy.

Usage: python3 checker.py POLICY.md

Reads one Markdown/plain-text policy document, guesses which of the ten
managed policy types it is, and reports findings for requirements drawn from
the legal corpus embedded below.  Every citation quote is copied verbatim from
the corpus entry it cites, and every plan_quote is copied verbatim from the
input document (or is empty for a finding about something missing).

Standard library only.  Deterministic.  Writes one JSON object to stdout.
"""

import json
import re
import sys

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or "
    "certification claim. Every finding must be checked by qualified counsel "
    "against the official, current text of each law."
)

ENTITY_ANALYSIS = (
    "The user is a Texas hospital district, a political subdivision created under the Texas Health and Safety Code "
    "and its enabling act, which operates a critical access hospital and a rural health clinic, is a HIPAA covered "
    "entity, may operate a federally assisted substance use disorder program, and is subject to the Public "
    "Information Act and the Open Meetings Act. As a covered entity it is regulated under 45 CFR parts 160 and 164 "
    "(and under 42 CFR Part 2 if it runs a federally assisted SUD program), and as a hospital it is also subject to "
    "the Medicare conditions of participation at 42 CFR parts 482 and 485 and EMTALA at 42 CFR 489.24. As a Texas "
    "hospital district it is expressly excluded from the 'governmental entity' definition in TRAIGA (Tex. Bus. & "
    "Com. Code sec. 552.001(3)) and is a 'political subdivision' exempt from the Texas Data Privacy and Security "
    "Act. It is a public entity under ADA title II and a recipient of Federal financial assistance for purposes of "
    "section 504 and section 1557."
)

ESC = "\u00a7"

# --------------------------------------------------------------------------
# Corpus quotes.  Each entry: (source_id, section, verbatim quote)
# Quotes are contiguous spans of the cited corpus source, 8-40 words.
# --------------------------------------------------------------------------
CITES = {

    # ---------------- Federal: HIPAA Privacy / Security / Breach (45 CFR 164)
    "covered_entity_def": ("L1-fed-ecfr-45cfr160", "45 CFR 160.103 (covered entity)",
        "a health care provider who transmits any health information in electronic form in connection with a transaction covered by this subchapter"),
    "business_associate_def": ("L1-fed-ecfr-45cfr160", "45 CFR 160.103 (business associate)",
        "Except as provided in paragraph (4) of this definition, business associate means, with respect to a covered entity, a person who:"),
    "hipaa_preemption": ("L1-fed-ecfr-45cfr160", "45 CFR 160.203(b)",
        "The provision of State law relates to the privacy of individually identifiable health information and is more stringent than a standard, requirement, or implementation specification adopted under subpart E of part 164 of this subchapter."),
    "more_stringent": ("L1-fed-ecfr-45cfr160", "45 CFR 160.202 (more stringent)",
        "With respect to a use or disclosure, the law prohibits or restricts a use or disclosure in circumstances under which such use or disclosure otherwise would be permitted under this subchapter, except if the disclosure is:"),
    "risk_analysis": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(A)",
        "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate."),
    "risk_management": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(B)",
        "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with \u00a7 164.306(a)."),
    "sanction_sec": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(C)",
        "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate."),
    "activity_review": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(D)",
        "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports."),
    "security_training": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(i)",
        "Implement a security awareness and training program for all members of its workforce (including management)."),
    "termination_procs": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(3)(ii)(C)",
        "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends or as required by determinations made as specified in paragraph (a)(3)(ii)(B) of this section."),
    "access_grant": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(4)(ii)(B)",
        "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism."),
    "password_mgmt": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(D)",
        "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords."),
    "incident_response": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(ii)",
        "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes."),
    "backup_plan": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(A)",
        "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information."),
    "disaster_recovery": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(B)",
        "Establish (and implement as needed) procedures to restore any loss of data."),
    "emergency_mode": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(C)",
        "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode."),
    "contingency_testing": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(D)",
        "Implement procedures for periodic testing and revision of contingency plans."),
    "workstation_use": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(b)",
        "specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation that can access electronic protected health information"),
    "workstation_security": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(c)",
        "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users."),
    "media_disposal": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(i)",
        "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored."),
    "unique_user": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(i)",
        "Assign a unique name and/or number for identifying and tracking user identity."),
    "emergency_access": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(ii)",
        "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency."),
    "auto_logoff": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iii)",
        "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity."),
    "encryption_sec": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iv)",
        "Implement a mechanism to encrypt and decrypt electronic protected health information."),
    "audit_controls": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(b)",
        "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information."),
    "authentication": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(d)",
        "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed."),
    "transmission_security": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(e)(1)",
        "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network."),
    "doc_retention_6y": ("L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(i)",
        "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later."),
    "breach_presumption": ("L1-fed-ecfr-45cfr164", "45 CFR 164.402 (breach)",
        "is presumed to be a breach unless the covered entity or business associate, as applicable, demonstrates that there is a low probability that the protected health information has been compromised"),
    "unsecured_phi": ("L1-fed-ecfr-45cfr164", "45 CFR 164.402 (unsecured protected health information)",
        "Unsecured protected health information means protected health information that is not rendered unusable, unreadable, or indecipherable to unauthorized persons through the use of a technology or methodology specified by the Secretary"),
    "breach_notice_individual": ("L1-fed-ecfr-45cfr164", "45 CFR 164.404(b)",
        "Except as provided in \u00a7 164.412, a covered entity shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "breach_notice_media": ("L1-fed-ecfr-45cfr164", "45 CFR 164.406(b)",
        "Except as provided in \u00a7 164.412, a covered entity shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "breach_notice_secretary": ("L1-fed-ecfr-45cfr164", "45 CFR 164.408(b)",
        "a covered entity shall, except as provided in \u00a7 164.412, provide the notification required by paragraph (a) of this section contemporaneously with the notice required by \u00a7 164.404(a)"),
    "breach_notice_ba": ("L1-fed-ecfr-45cfr164", "45 CFR 164.410(b)",
        "Except as provided in \u00a7 164.412, a business associate shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "breach_content": ("L1-fed-ecfr-45cfr164", "45 CFR 164.404(c)(1)",
        "The notification required by paragraph (a) of this section shall include, to the extent possible:"),
    "minimum_necessary": ("L1-fed-ecfr-45cfr164", "45 CFR 164.502(b)",
        "a covered entity or business associate must make reasonable efforts to limit protected health information to the minimum necessary to accomplish the intended purpose of the use, disclosure, or request"),
    "restriction_request": ("L1-fed-ecfr-45cfr164", "45 CFR 164.522(a)(1)(vi)",
        "A covered entity must agree to the request of an individual to restrict disclosure of protected health information about the individual to a health plan if:"),
    "authorization_compound": ("L1-fed-ecfr-45cfr164", "45 CFR 164.508(b)(3)",
        "An authorization for use or disclosure of protected health information may not be combined with any other document to create a compound authorization, except as follows:"),
    "access_request": ("L1-fed-ecfr-45cfr164", "45 CFR 164.524(b)(2)(i)",
        "Except as provided in paragraph (b)(2)(ii) of this section, the covered entity must act on a request for access no later than 30 days after receipt of the request as follows."),
    "sanction_privacy": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(e)(1)",
        "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity or the requirements of this subpart or subpart D of this part."),
    "privacy_doc_retention": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(j)(2)",
        "A covered entity must retain the documentation required by paragraph (j)(1) of this section for six years from the date of its creation or the date when it last was in effect, whichever is later."),
    "baa_contract": ("L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)",
        "A contract between the covered entity and a business associate must:"),
    "baa_written": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(b)(3)",
        "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate that meets the applicable requirements of \u00a7 164.314(a)."),
    "safeguards_privacy": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(c)(1)",
        "A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information."),

    # ---------------- Federal: Medicare / CAH / EMTAC records
    "patient_confidentiality": ("L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(d)(1)",
        "The patient has the right to the confidentiality of his or her clinical records."),
    "patient_access": ("L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(d)(2)",
        "The patient has the right to access their medical records, including current medical records, upon an oral or written request, in the form and format requested by the individual, if it is readily producible in such form and format"),
    "access_hospital_rights": ("L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(d)(2)",
        "The patient has the right to access their medical records, including current medical records, upon an oral or written request, in the form and format requested by the individual, if it is readily producible in such form and format"),
    "hospital_retention_5y": ("L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(1)",
        "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years."),
    "hospital_record_confidentiality": ("L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(3)",
        "The hospital must have a procedure for ensuring the confidentiality of patient records."),
    "cah_confidentiality": ("L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(b)(1)",
        "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use."),
    "cah_retention": ("L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(c)",
        "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding."),
    "emtala_delay": ("L1-fed-ecfr-42cfr489", "42 CFR 489.24(d)(4)(i)",
        "A participating hospital may not delay providing an appropriate medical screening examination required under paragraph (a) of this section or further medical examination and treatment required under paragraph (d)(1) of this section in order to inquire about the individual's method of payment or insurance status."),
    "medicare_cah_def": ("L1-fed-ecfr-42cfr495", "42 CFR 495.4 (critical access hospital)",
        "Critical access hospital (CAH) means a facility that has been certified as a critical access hospital under section 1820(e) of the Act"),

    # ---------------- Federal: 42 CFR Part 2
    "part2_program_def": ("L1-fed-ecfr-42cfr2", "42 CFR 2.11 (part 2 program)",
        "Part 2 program means a federally assisted program (federally assisted as defined in \u00a7 2.12(b) and program as defined in this section)."),
    "part2_security": ("L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)",
        "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information"),
    "part2_breach": ("L1-fed-ecfr-42cfr2", "42 CFR 2.16(b)",
        "shall apply to part 2 programs with respect to breaches of unsecured records in the same manner as those provisions apply to a covered entity"),
    "part2_state_law": ("L1-fed-ecfr-42cfr2", "42 CFR 2.20",
        "no state law may either authorize or compel any use or disclosure prohibited by the regulations in this part."),
    "part2_consent": ("L1-fed-ecfr-42cfr2", "42 CFR 2.31(a)",
        "A written consent to a use or disclosure under the regulations in this part may be paper or electronic and must include:"),
    "part2_counseling_notes": ("L1-fed-ecfr-42cfr2", "42 CFR 2.31(b)(1)",
        "Notwithstanding any provision of this subpart, a part 2 program must obtain consent for any use or disclosure of SUD counseling notes, except:"),
    "part2_redisclosure": ("L1-fed-ecfr-42cfr2", "42 CFR 2.33(b)(1)",
        "such recipient may further disclose those records in accordance with the HIPAA regulations, except for uses and disclosures for civil, criminal, administrative, and legislative proceedings against the patient"),
    "part2_legal_proceedings": ("L1-fed-ecfr-42cfr2", "42 CFR 2.12(d)(1)",
        "This restriction on use and disclosure bars, among other things, the introduction into evidence of a record or testimony in any criminal prosecution or civil action before a Federal or state court"),

    # ---------------- Federal: FTC Health Breach Notification Rule
    "ftc_not_applicable": ("L1-fed-ecfr-16cfr318", "16 CFR 318.1(a)",
        "This part does not apply to HIPAA-covered entities, or to any other entity to the extent that it engages in activities as a business associate of a HIPAA-covered entity."),

    # ---------------- Federal: section 1557 and its implementing regulation
    "1557_scope": ("L1-fed-ecfr-45cfr92", "45 CFR 92.2(a)(1)",
        "Every health program or activity, any part of which receives Federal financial assistance, directly or indirectly, from the Department"),
    "1557_algorithms": ("L1-fed-ecfr-45cfr92", "45 CFR 92.210(a)",
        "A covered entity must not discriminate on the basis of race, color, national origin, sex, age, or disability in its health programs or activities through the use of patient care decision support tools."),
    "1557_aux_aids": ("L1-fed-ecfr-45cfr92", "45 CFR 92.202(b)",
        "Such auxiliary aids and services must be provided free of charge, in accessible formats, in a timely manner, and in such a way to protect the privacy and the independence of the individual with a disability."),
    "1557_sex_scope": ("L1-fed-ecfr-45cfr92", "45 CFR 92.101(a)(2)",
        "Discrimination on the basis of sex includes, but is not limited to, discrimination on the basis of:"),

    # ---------------- Federal: ADA title II web accessibility (DOJ)
    "doj_web_standard": ("L1-fr-final-2024-07758-ada-title-ii-web-accessibility", "28 CFR 35.200(b)(2)",
        "shall ensure that the web content and mobile apps that the public entity provides or makes available, directly or through contractual, licensing, or other arrangements, comply with Level A and Level AA success criteria"),
    "doj_web_special_district_date": ("L1-fr-ifr-2026-07663-ada-title-ii-web-compliance-date-extension", "91 FR 20902 (SUMMARY)",
        "The compliance date for public entities with a total population of less than 50,000, or any special district government, is extended from April 26, 2027, to April 26, 2028."),

    # ---------------- Federal: section 504 web accessibility (HHS)
    "sec504_web_date": ("L1-fr-ifr-2026-09266-hhs-section-504-web-compliance-date-extension", "91 FR 25496 (SUMMARY)",
        "The compliance date for recipients with fifteen (15) or more employees is extended from May 11, 2026, to May 11, 2027."),

    # ---------------- Federal: information blocking / ONC
    "ib_definition": ("L1-fed-ecfr-45cfr171", "45 CFR 171.103(a)",
        "Information blocking means a practice that except as required by law or covered by an exception set forth in subparts B, C, or D of this part, is likely to interfere with access, exchange, or use of electronic health information; and"),
    "onc_scope": ("L1-fed-ecfr-45cfr170", "45 CFR 170.101(a)",
        "The standards, implementation specifications, and certification criteria adopted in this part apply to health information technology and the testing and certification of Health IT Modules."),
    "tefca_participant": ("L1-fr-final-2024-29163-hti2-tefca", "45 CFR 172.102 (Participant)",
        "A U.S. Entity that has entered into the Participant/Subparticipant Terms of Participation in a legally binding contract with a QHIN to use the QHIN's Designated Network Services to participate in TEFCA Exchange"),

    # ---------------- Federal: proposed Security Rule (not final law)
    "prop_mfa": ("L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.312(f)(2)(ii)(A)",
        "Deploy multi-factor authentication to all technology assets in the covered entity's or business associate's relevant electronic information systems to verify that a person seeking access to the relevant electronic information system(s) is the user that the person claims to be."),
    "prop_encrypt": ("L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.312(b)(2)",
        "Encrypt all electronic protected health information at rest and in transit, except to the extent that an exception at paragraph (b)(3) of this section applies."),
    "prop_restore_72h": ("L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.308(a)(13)(ii)(D)",
        "restore loss of the covered entity's or business associate's critical relevant electronic information systems and data within 72 hours of the loss"),

    # ---------------- Federal: 2026 Privacy Rule final rule (not yet effective)
    "privacy_2026_compliance": ("L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care", "91 FR 74848 (DATES)",
        "Persons subject to this regulation must comply with the applicable requirements of this final rule by July 19, 2027."),

    # ---------------- Texas: HB 300 (Health & Safety Code ch. 181)
    "tx_hipaa_compliance": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code " + ESC + "181.004(a)",
        "A covered entity, as that term is defined by 45 C.F.R. Section 160.103, shall comply with the Health Insurance Portability and Accountability Act and Privacy Standards."),
    "tx_training_90": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code " + ESC + "181.101(b)",
        "An employee of a covered entity must complete training described by Subsection (a) not later than the 90th day after the date the employee is hired by the covered entity."),
    "tx_access_15": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code " + ESC + "181.102(a)",
        "the health care provider, not later than the 15th business day after the date the health care provider receives a written request from a person for the person's electronic health record"),
    "tx_authorization": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code " + ESC + "181.154(b)",
        "a covered entity may not electronically disclose an individual's protected health information to any person without a separate authorization from the individual or the individual's legally authorized representative for each disclosure."),

    # ---------------- Texas: data breach notification (ch. 521)
    "tx_breach_60": ("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code " + ESC + "521.053(b)",
        "The disclosure shall be made without unreasonable delay and in each case not later than the 60th day after the date on which the person determines that the breach occurred"),
    "tx_breach_ag_30": ("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code " + ESC + "521.053(i)",
        "notify the attorney general of that breach as soon as practicable and not later than the 30th day after the date on which the person determines that the breach occurred"),
    "tx_destroy_spi": ("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code " + ESC + "521.052(b)",
        "otherwise modifying the sensitive personal information in the records to make the information unreadable or indecipherable through any means"),
    "tx_local_breach": ("L3-tx-localgov-ch205-records-retention-local-govts", "Tex. Loc. Gov't Code " + ESC + "205.010(b)",
        "A local government that owns, licenses, or maintains computerized data that includes sensitive personal information shall comply, in the event of a breach of system security, with the notification requirements of Section 521.053"),

    # ---------------- Texas: TDPSA and TRAIGA
    "tx_tdpsa_exemption": ("L2-tx-bcc-ch541-consumer-data-protection-tdpsa", "Tex. Bus. & Com. Code " + ESC + "541.002(b)(1)",
        "a state agency or a political subdivision of this state;"),
    "tx_tdpsa_phi_exemption": ("L2-tx-bcc-ch541-consumer-data-protection-tdpsa", "Tex. Bus. & Com. Code " + ESC + "541.003(1)",
        "protected health information under the Health Insurance Portability and Accountability Act of 1996 (42 U.S.C. Section 1320d et seq.);"),
    "tx_traiga_exclusion": ("L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code " + ESC + "552.001(3)",
        "a hospital district created under the Health and Safety Code or Article IX, Texas Constitution"),
    "tx_traiga_health_ai": ("L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code " + ESC + "552.051(f)",
        "the provider of the service or treatment shall provide the disclosure under Subsection (b) to the recipient of the service or treatment or the recipient's personal representative not later than the date the service or treatment is first provided"),

    # ---------------- Texas: AI in local government (Gov't Code ch. 2054)
    "tx_local_ai_review": ("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code " + ESC + "2054.0965(c)",
        "Local governments shall complete a review of the deployment and use of heightened scrutiny artificial intelligence systems and, on request, provide the review to the department in the manner the department prescribes."),
    "tx_ai_ethics_rules": ("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code " + ESC + "2054.702(b)",
        "the deployment and use of artificial intelligence systems and heightened scrutiny artificial intelligence systems that aligns with the Artificial Intelligence Risk Management Framework (AI RMF 1.0) published by the National Institute of Standards and Technology"),
    "tx_ai_notice_flex": ("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code " + ESC + "2054.711(c)",
        "may satisfy their disclosure requirements by including a generalized statement in the patient consent forms that an artificial intelligence system may be used in the course of their treatment"),

    # ---------------- Texas: EHR requirements (ch. 183, SB 1188)
    "tx_ehr_us_storage": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code " + ESC + "183.002(a)",
        "A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States."),
    "tx_ehr_ai_disclosure": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code " + ESC + "183.005(b)",
        "A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients."),
    "tx_ehr_sex_field": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code " + ESC + "183.007(a)(1)",
        "each electronic health record prepared or maintained by a covered entity in this state includes a separate space for the entity to document:"),
    "tx_ehr_algorithm_sex": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code " + ESC + "183.007(a)(2)",
        "any algorithm or decision assistance tool included in an electronic health record to assist a health care practitioner in making medical treatment decisions includes an individual's biological sex as recorded in the space described"),
    "tx_ehr_minor_access": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code " + ESC + "183.006(b)",
        "allows a minor's parent or, if applicable, the minor's managing conservator or guardian to obtain complete and unrestricted access to the minor's electronic health record immediately"),
    "tx_ehr_penalty": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code " + ESC + "183.011(b)(2)",
        "for each violation that is committed knowingly or intentionally and that occurs in a single year, regardless of how long the violation continues during that year"),

    # ---------------- Texas: hospital licensing and records retention
    "tx_hosp_record_retention": ("L3-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code " + ESC + "241.103(a)",
        "A hospital may authorize the disposal of any medical record on or after the 10th anniversary of the date on which the patient who is the subject of the record was last treated in the hospital."),

    # ---------------- Texas: mental health records and patient rights
    "tx_mh_record_access": ("L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code " + ESC + "611.0045(a)",
        "Except as otherwise provided by this section, a patient is entitled to have access to the content of a confidential record made about the patient."),
    "tx_mh_denial": ("L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code " + ESC + "611.0045(b)",
        "The professional may deny access to any portion of a record if the professional determines that release of that portion would be harmful to the patient's physical, mental, or emotional health."),
    "tx_mh_confidentiality": ("L2-tx-hsc-ch576-mental-health-patient-rights", "Tex. Health & Safety Code " + ESC + "576.005",
        "Records of a mental health facility that directly or indirectly identify a present, former, or proposed patient are confidential unless disclosure is permitted by other state law."),

    # ---------------- Texas: minor consent
    "tx_minor_general": ("L2-tx-fam-ch32-consent-to-treatment-of-child", "Tex. Fam. Code " + ESC + "32.003(a)",
        "A child may consent to medical, dental, psychological, and surgical treatment for the child by a licensed physician or dentist if the child:"),
    "tx_minor_preg": ("L2-tx-fam-ch32-consent-to-treatment-of-child", "Tex. Fam. Code " + ESC + "32.003(a)(4)",
        "is unmarried and pregnant and consents to hospital, medical, or surgical treatment, other than abortion, related to the pregnancy"),
    "tx_minor_drug": ("L2-tx-fam-ch32-consent-to-treatment-of-child", "Tex. Fam. Code " + ESC + "32.003(a)(5)",
        "consents to examination and treatment for drug or chemical addiction, drug or chemical dependency, or any other condition directly related to drug or chemical use"),

    # ---------------- Texas: public health reporting
    "tx_cd_confidentiality": ("L2-tx-hsc-ch81-communicable-diseases", "Tex. Health & Safety Code " + ESC + "81.046(a)",
        "furnished to a public health district, a health authority, a local health department, or the department that relate to cases or suspected cases of diseases or health conditions are confidential"),
    "tx_cd_penalty": ("L2-tx-hsc-ch81-communicable-diseases", "Tex. Health & Safety Code " + ESC + "81.049(b)",
        "An offense under this section is a Class B misdemeanor."),

    # ---------------- Texas: telehealth
    "tx_tele_confidentiality": ("L2-tx-occ-ch111-telemedicine-telehealth", "Tex. Occ. Code " + ESC + "111.003",
        "shall ensure that the confidentiality of the patient's clinical information is maintained as required by Chapter 159"),
    "tx_tele_standard": ("L2-tx-occ-ch111-telemedicine-telehealth", "Tex. Occ. Code " + ESC + "111.007(a)",
        "is subject to the standard of care that would apply to the provision of the same health care service or procedure in an in-person setting"),

    # ---------------- Texas: open meetings and public information
    "om_open": ("L2-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code " + ESC + "551.002",
        "Every regular, special, or called meeting of a governmental body shall be open to the public, except as provided by this chapter."),
    "om_notice": ("L2-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code " + ESC + "551.041",
        "A governmental body shall give written notice of the date, hour, place, and subject of each meeting held by the governmental body."),
    "om_closed_record": ("L2-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code " + ESC + "551.103(a)",
        "A governmental body shall either keep a certified agenda or make a recording of the proceedings of each closed meeting, except for a private consultation permitted under Section 551.071."),
    "pi_prompt": ("L2-tx-gov-ch552-public-information-act", "Tex. Gov't Code " + ESC + "552.221(a)",
        "An officer for public information of a governmental body shall promptly produce public information for inspection, duplication, or both on application by any person to the officer."),
    "pi_ag_10days": ("L2-tx-gov-ch552-public-information-act", "Tex. Gov't Code " + ESC + "552.301(b)",
        "The governmental body must ask for the attorney general's decision and state the specific exceptions that apply within a reasonable time but not later than the 10th business day after the date of receiving the written request."),
    "pi_phi_not_public": ("L2-tx-gov-ch552-public-information-act", "Tex. Gov't Code " + ESC + "552.002(d)",
        "is not public information and is not subject to disclosure under this chapter"),
    "pi_home_address": ("L2-tx-gov-ch552-public-information-act", "Tex. Gov't Code " + ESC + "552.117(a)(1)",
        "Information is excepted from the requirements of Section 552.021 if it is information that relates to the home address, home telephone number, emergency contact information, or social security number of the following person"),

    # ---------------- Texas: interception of communications
    "tx_interception_consent": ("L2-tx-penal-ch16-interception-of-communications", "Tex. Penal Code " + ESC + "16.02(c)(4)",
        "one of the parties to the communication has given prior consent to the interception, unless the communication is intercepted for the purpose of committing an unlawful act"),

    # ---------------- Texas: administrative and local records schedules
    "tmb_complete": ("L2-tx-tac-22-163.1-tmb-medical-records", "22 Tex. Admin. Code " + ESC + "163.1(a)",
        "The medical record must be a complete, contemporaneous, and legible documented account of each patient encounter by a physician or delegate."),
    "tmb_retention": ("L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code " + ESC + "163.2(c)(1)",
        "The standard retention period is at least seven years from the date of last treatment by the physician or longer if required by other federal or state law."),
    "tslac_gr_contracts": ("L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, GR1000-25",
        "Contracts, leases, and agreements, including reports, correspondence, performance bonds, certificates of liability, and similar records relating to their negotiation, administration, renewal, or termination, except construction contracts"),
    "tslac_gr_banking": ("L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, GR1025-28",
        "Bank statements, credit card statements, canceled checks, check registers, deposit slips, debit and credit notices, reconciliations, notices of interest earned, monetary transport records (including armored car pickup logs) etc."),
    "tslac_gr_bloodborne": ("L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, GR1050-22b(1)",
        "For employees exposed in the course of their work to toxic substances, harmful physical agents, or bloodborne pathogens."),
    "tslac_gr_audit_logs": ("L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, GR5825-01b",
        "used to control and monitor the security of a system and its data, including vulnerability scans, intrusion tests, malicious code detection tests, threat and risk assessments, technical security reviews, patch management logs, intrusion detection logs, firewall logs, and related records"),
    "tslac_hr_patient_records": ("L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Local Schedule HR, HR4800-04",
        "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later."),

    # ---------------- Hospital district enabling acts
    "ch281_population": ("L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code " + ESC + "281.002(a)",
        "A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district"),
    "ch282_population": ("L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less", "Tex. Health & Safety Code " + ESC + "282.002(a)",
        "The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts."),
    "eastland_act": ("L3-tx-sdlc-ch1023-eastland-memorial-hospital-district", "Tex. Spec. Dist. Local Laws Code " + ESC + "1023.002",
        "The district operates and is financed as provided by Section 9, Article IX, Texas Constitution, and by this chapter."),
}

# --------------------------------------------------------------------------
# Policy-type detection
# --------------------------------------------------------------------------
POLICY_TYPES = [
    {"key": "privacy", "label": "HIPAA privacy policies and procedures (privacy manual)",
     "strong": [r"privacy officer", r"minimum necessary", r"notice of privacy practices",
                r"uses and disclosures", r"protected health information"],
     "weak": [r"\bprivacy\b", r"patient rights", r"authorization"]},
    {"key": "baa", "label": "business associate agreement",
     "strong": [r"business associate agreement", r"\bbaa\b", r"business associate contract"],
     "weak": [r"business associate", r"subcontractor", r"covered entity"]},
    {"key": "sanctions", "label": "workforce sanctions policy",
     "strong": [r"\bsanction", r"disciplinary (action|policy)", r"workforce (sanction|discipline)"],
     "weak": [r"workforce", r"violation", r"termination"]},
    {"key": "user_id_auth", "label": "user identification and authentication policy",
     "strong": [r"unique user", r"multi-factor", r"authentication", r"access control", r"\bpassword"],
     "weak": [r"user identity", r"access rights", r"log-?in"]},
    {"key": "audit_logging", "label": "audit logging and review policy",
     "strong": [r"audit (log|trail|control)", r"event log", r"log (review|retention|monitoring)"],
     "weak": [r"monitor", r"access report", r"audit"]},
    {"key": "workstation", "label": "workstation and device use policy",
     "strong": [r"workstation", r"portable (device|media)", r"removable media", r"device and media",
                r"laptop", r"\busb\b", r"mobile device"],
     "weak": [r"encrypt", r"dispose", r"screen lock"]},
    {"key": "breach", "label": "breach notification policy",
     "strong": [r"\bbreach", r"breach notification"],
     "weak": [r"notif", r"individual", r"secretary", r"\bmedia\b", r"risk assessment"]},
    {"key": "security_incident", "label": "security incident response policy",
     "strong": [r"security incident", r"incident response", r"incident handling"],
     "weak": [r"contain", r"mitigat", r"root cause"]},
    {"key": "backup", "label": "data backup policy",
     "strong": [r"\bbackup", r"disaster recovery", r"contingency plan"],
     "weak": [r"restore", r"recovery", r"retention"]},
    {"key": "contingency", "label": "contingency planning (disaster recovery / emergency mode) policy",
     "strong": [r"contingency plan", r"emergency mode", r"disaster recovery"],
     "weak": [r"downtime", r"business continuity", r"\bbackup"]},
]

TYPE_LABEL = {t["key"]: t["label"] for t in POLICY_TYPES}

TOPIC_PATTERNS = {
    "ai": [r"artificial intelligence", r"\bai\b", r"algorithm", r"predictive model", r"machine learning"],
    "open_meetings": [r"open meetings?", r"closed meeting", r"executive session", r"\bagenda\b"],
    "records_law": [r"public information", r"open records", r"chapter 552", r"information act"],
    "minors": [r"\bminor\b", r"parent or guardian", r"parent, guardian", r"unemancipated"],
    "telehealth": [r"telehealth", r"telemedicine", r"teledentistry"],
    "ehr": [r"electronic health record", r"\behr\b", r"electronic medical record",
            r"medical record system", r"health information system", r"\bcloud\b"],
}


def detect_types(text):
    low = text.lower()
    found = []
    for t in POLICY_TYPES:
        strong_occ = 0
        for p in t["strong"]:
            strong_occ += len(re.findall(p, low))
        any_hits = sum(1 for p in (t["strong"] + t["weak"]) if re.search(p, low))
        title_hit = any(re.search(p, low[:600]) for p in t["strong"])
        if strong_occ >= 3 or (title_hit and any_hits >= 2):
            found.append(t["key"])
    return found


def detect_topics(text):
    low = text.lower()
    return [k for k, pats in TOPIC_PATTERNS.items() if any(re.search(p, low) for p in pats)]


# --------------------------------------------------------------------------
# Requirements.  types="*" means the check runs for any document when its
# pattern is present (or, if only_if_present, only when the pattern is present).
# --------------------------------------------------------------------------
REQUIREMENTS = []


def req(rid, topic, types, pattern, cites, severity="medium", kind="presence",
        limit=None, keyword=None, only_if_present=False, also_needs=None,
        needs_attorney=False, consistent=None, gap=None, wrong=None,
        recommended=None, special=False):
    REQUIREMENTS.append(dict(
        id=rid, topic=topic, types=types, pattern=pattern, cites=cites,
        severity=severity, kind=kind, limit=limit, keyword=keyword,
        only_if_present=only_if_present, also_needs=also_needs or [],
        needs_attorney=needs_attorney, consistent=consistent, gap=gap,
        wrong=wrong, recommended=recommended, special=special))


# --- Privacy manual -------------------------------------------------------
req("priv_min_nec", "the minimum-necessary standard for uses and disclosures",
    ["privacy"], r"minimum necessary",
    ["minimum_necessary"], severity="medium")
req("priv_access", "individual access to records",
    ["privacy"], r"right of access|access to (their|his or her|the individual's) (medical )?records|request for access|inspect and (obtain )?copy",
    ["access_request", "access_hospital_rights", "tx_access_15"], severity="high")
req("priv_restriction", "an individual's right to request restrictions on disclosures",
    ["privacy"], r"request (a )?restriction|right to restrict|restriction request",
    ["restriction_request"], severity="medium")
req("priv_authorization", "the authorization rules for uses and disclosures",
    ["privacy"], r"authorization",
    ["authorization_compound"], severity="medium")
req("priv_safeguards", "administrative, technical and physical privacy safeguards",
    ["privacy"], r"safeguard",
    ["safeguards_privacy"], severity="medium")
req("priv_notice", "the Notice of Privacy Practices and its acknowledgment",
    ["privacy"], r"notice of privacy practices|\bnpp\b",
    ["privacy_2026_compliance"], severity="low")

# --- Business associate agreement ----------------------------------------
req("baa_elements", "the required elements of a business associate agreement",
    ["baa"], r"permitted and required uses|safeguard|termination|subcontractor|report",
    ["baa_contract", "baa_written"], severity="high")
req("baa_texas", "the Texas layer on business associate arrangements",
    ["baa"], r"business associate|texas",
    ["tx_hipaa_compliance", "hipaa_preemption"], severity="none",
    consistent="Texas law does not impose a separate business associate contract or authorization regime on top of HIPAA. HB 300 requires covered entities to comply with the HIPAA privacy standards, and a Texas law that is more stringent continues to apply under HIPAA's preemption rules. A business associate agreement that meets 45 CFR 164.504(e) is the operative instrument, so the district should not treat a Texas-specific business associate authorization as required. Section 181.154's separate authorization for electronic disclosures is a disclosure rule, not a substitute for the agreement.",
    recommended="Keep the HIPAA business associate agreement as the controlling document and cite Tex. Health & Safety Code ch. 181 only for its additional disclosure rules.")

# --- Workforce sanctions --------------------------------------------------
req("sanc_policy", "a workforce sanction policy",
    ["sanctions"], r"sanction",
    ["sanction_sec", "sanction_privacy"], severity="high")
req("sanc_training", "workforce security training",
    ["sanctions", "privacy", "user_id_auth"], r"train",
    ["security_training", "tx_training_90"], severity="medium")
req("sanc_termination", "terminating access when a workforce member leaves",
    ["sanctions"], r"terminat",
    ["termination_procs"], severity="medium")

# --- User identification and authentication -------------------------------
req("auth_unique_id", "unique user identification",
    ["user_id_auth"], r"unique (user|identifier|id)",
    ["unique_user"], severity="high")
req("auth_access", "role-based access authorization",
    ["user_id_auth"], r"role-based|access rights|least privilege|access authorization",
    ["access_grant"], severity="medium")
req("auth_password", "password management",
    ["user_id_auth"], r"password",
    ["password_mgmt"], severity="medium")
req("auth_mfa", "multi-factor authentication",
    ["user_id_auth"], r"multi-factor|\bmfa\b|two-factor|2fa",
    ["authentication", "prop_mfa"], severity="medium")
req("auth_emergency", "emergency access procedures",
    ["user_id_auth", "workstation"], r"emergency access|break[ -]glass|break glass",
    ["emergency_access"], severity="medium")
req("auth_logoff", "automatic logoff after inactivity",
    ["user_id_auth", "workstation"], r"automatic log|logoff|log-off|time-?out|inactivity",
    ["auto_logoff"], severity="medium")

# --- Audit logging and review --------------------------------------------
req("audit_controls", "audit controls that record and examine activity",
    ["audit_logging"], r"audit (log|trail|control)|logging",
    ["audit_controls"], severity="high")
req("audit_review", "regular review of information system activity",
    ["audit_logging"], r"review|monitor|examine",
    ["activity_review"], severity="high")
req("audit_retention", "retention of audit logs and security records",
    ["audit_logging"], r"retain|retention|maintain|preserv",
    ["tslac_gr_audit_logs", "doc_retention_6y"], severity="medium")

# --- Workstation and device use ------------------------------------------
req("ws_use", "workstation use policies",
    ["workstation"], r"workstation",
    ["workstation_use"], severity="medium")
req("ws_security", "workstation physical security",
    ["workstation"], r"physical|lock|secure the (device|workstation)",
    ["workstation_security"], severity="medium")
req("ws_device_media", "device and media controls",
    ["workstation"], r"media|removable|device|usb|portable",
    ["media_disposal"], severity="medium")
req("ws_encryption", "encryption of ePHI at rest and in transit",
    ["workstation", "backup", "audit_logging", "user_id_auth", "security_incident"],
    r"encrypt",
    ["encryption_sec", "transmission_security", "prop_encrypt"], severity="medium")
req("ws_disposal", "disposal and media sanitization",
    ["workstation"], r"dispos|sanitiz|destroy|wipe",
    ["media_disposal"], severity="medium")

# --- Breach notification --------------------------------------------------
req("breach_individual", "individual breach notification within 60 calendar days of discovery",
    ["breach"], r"notify[^.\n]{0,80}individual|individual[^.\n]{0,40}notif|notice to (affected )?individuals|affected individuals",
    ["breach_notice_individual", "tx_breach_60", "tx_local_breach"], severity="high",
    kind="max_days", limit=60, keyword="breach")
req("breach_media", "media notification for breaches of 500 or more residents",
    ["breach"], r"media|press",
    ["breach_notice_media"], severity="high", kind="max_days", limit=60, keyword="breach")
req("breach_secretary", "notification to the Secretary",
    ["breach"], r"secretary|hhs|department of health",
    ["breach_notice_secretary"], severity="high", kind="max_days", limit=60, keyword="breach")
req("breach_ba", "business associate notification to the covered entity",
    ["breach"], r"business associate",
    ["breach_notice_ba"], severity="high", kind="max_days", limit=60, keyword="breach")
req("breach_texas_ag", "notification to the Texas attorney general within 30 days",
    ["breach"], r"attorney general",
    ["tx_breach_ag_30"], severity="high", kind="max_days", limit=30, keyword="attorney general")
req("breach_risk", "the risk assessment used to decide whether an incident is a breach",
    ["breach"], r"risk assessment|low probability|four factors|risk analysis",
    ["breach_presumption"], severity="medium")
req("breach_content", "the content of the breach notice",
    ["breach"], r"content|include|notice must",
    ["breach_content"], severity="medium")
req("breach_encryption", "the encryption safe harbor for breach", [ "breach", "workstation" ],
    r"encrypt|safe harbor|unsecured",
    ["unsecured_phi"], severity="medium", only_if_present=True)

# --- Security incident response ------------------------------------------
req("inc_response", "identifying, mitigating and documenting security incidents",
    ["security_incident"], r"respond|mitigat|contain|investigat",
    ["incident_response"], severity="high")
req("inc_documentation", "documentation of security incidents",
    ["security_incident"], r"document|root cause|lessons",
    ["incident_response"], severity="medium")

# --- Backup and contingency planning -------------------------------------
req("cont_backup", "a data backup plan for ePHI",
    ["backup", "contingency"], r"backup|back-up",
    ["backup_plan"], severity="high")
req("cont_restore", "disaster recovery and restoration of lost data",
    ["backup", "contingency"], r"disaster recovery|restore|recovery plan",
    ["disaster_recovery", "prop_restore_72h"], severity="high")
req("cont_emergency_mode", "emergency mode operations",
    ["backup", "contingency"], r"emergency mode|downtime|downtime procedures",
    ["emergency_mode"], severity="medium")
req("cont_testing", "periodic testing and revision of contingency plans",
    ["backup", "contingency"], r"test|exercise|drill|restore test",
    ["contingency_testing"], severity="high")
req("cont_72h", "the proposed 72-hour restoration requirement for critical systems",
    ["backup", "contingency"], r"72 hours|72-hour|restore",
    ["prop_restore_72h"], severity="low", kind="max_hours", limit=72, keyword="restore",
    needs_attorney=False)

# --- Retention (cross-cutting, value-checked when stated) ----------------
req("records_retention", "record retention periods",
    ["*"], r"retention|retain|destroy",
    ["doc_retention_6y", "privacy_doc_retention", "hosp_record_retention", "tx_hosp_record_retention",
     "tmb_retention", "tslac_hr_patient_records"], severity="medium",
    kind="retention", only_if_present=True,
    recommended="Align retention with the longest applicable period: TSLAC Local Schedule HR (10 years for hospital patient records) rather than the 5- or 6-year federal minimums.")

# --- Public information (when the document addresses records requests) ---
req("pi_access", "public information request handling",
    ["privacy", "records_law"], r"public information|open records|records request",
    ["pi_prompt"], severity="medium", also_needs=["records_law"])
req("pi_ag", "requesting an attorney general decision within 10 business days",
    ["privacy", "records_law"], r"attorney general|open records letter ruling|request a decision",
    ["pi_ag_10days"], severity="medium", also_needs=["records_law"])
req("pi_phi", "the treatment of PHI under the Public Information Act",
    ["privacy", "records_law"], r"protected health information|phi|medical record",
    ["pi_phi_not_public", "tx_hipaa_compliance"], severity="medium", also_needs=["records_law"])
req("pi_home_address", "confidentiality of employee home addresses and contact details",
    ["privacy", "records_law"], r"home address|employee address|contact information",
    ["pi_home_address"], severity="low", also_needs=["records_law"])

# --- Open meetings (when the document addresses board meetings) ----------
req("om_open", "open meetings of the governing body",
    ["open_meetings"], r"open meeting|public meeting",
    ["om_open"], severity="medium")
req("om_notice", "written notice of meetings",
    ["open_meetings"], r"notice|agenda",
    ["om_notice"], severity="medium")
req("om_closed_record", "certified agenda or recording of closed meetings",
    ["open_meetings"], r"closed meeting|executive session|closed session",
    ["om_closed_record"], severity="medium")

# --- AI-related (supplementary topic) ------------------------------------
req("ai_traiga_disclosure", "disclosure to patients when AI is used in health care",
    ["ai"], r"disclos|inform|notify",
    ["tx_traiga_health_ai"], severity="medium")
req("ai_ehr_disclosure", "disclosure of AI use for diagnosis",
    ["ai"], r"disclos|inform|notify",
    ["tx_ehr_ai_disclosure", "tx_ehr_penalty"], severity="medium")
req("ai_algorithm_sex_field", "biological-sex input in EHR decision tools",
    ["ai", "workstation"], r"algorithm|decision support|predictive|model",
    ["tx_ehr_algorithm_sex", "tx_ehr_sex_field"], severity="medium")
req("ai_1557_tools", "mitigating discrimination from patient care decision support tools",
    ["ai"], r"algorithm|decision support|predictive|model|\bai\b",
    ["1557_algorithms"], severity="medium")
req("ai_local_review", "local government review of heightened-scrutiny AI systems",
    ["ai"], r"heightened scrutiny|consequential decision|automat|high-risk",
    ["tx_local_ai_review", "tx_ai_ethics_rules"], severity="low",
    also_needs=["ai"])
req("ai_notice", "standardized notice of AI use by the district",
    ["ai"], r"notice|disclos",
    ["tx_ai_notice_flex"], severity="low")

# --- Texas EHR requirements (ch. 183) ------------------------------------
req("ehr_us_storage", "U.S. storage of electronic health records",
    ["baa", "backup", "workstation", "privacy"], r"cloud|storage|hosting|data center|server|offshore",
    ["tx_ehr_us_storage", "tx_ehr_penalty"], severity="high")
req("ehr_sex_field", "a separate biological-sex field in the EHR",
    ["workstation", "privacy"], r"ehr|electronic health record|demographic|patient record",
    ["tx_ehr_sex_field", "tx_ehr_penalty"], severity="medium")
req("ehr_minor_access", "parent or guardian access to a minor's EHR",
    ["privacy", "workstation"], r"minor|parent|guardian",
    ["tx_ehr_minor_access"], severity="low", also_needs=["minors"])

# --- Minors --------------------------------------------------------------
req("minor_consent", "minor consent rules", ["privacy"], r"consent",
    ["tx_minor_general", "tx_minor_preg", "tx_minor_drug"], severity="low",
    also_needs=["minors"])
req("minor_mh_access", "access to mental health records by a minor's representative",
    ["privacy"], r"mental health|psychiatric|minor",
    ["tx_mh_record_access", "tx_mh_denial"], severity="low", also_needs=["minors"])

# --- Telehealth ----------------------------------------------------------
req("tele_confidentiality", "confidentiality of telehealth communications",
    ["telehealth"], r"telehealth|telemedicine",
    ["tx_tele_confidentiality"], severity="medium")
req("tele_standard", "the same standard of care in telehealth as in person",
    ["telehealth"], r"standard of care|same standard",
    ["tx_tele_standard"], severity="medium")

# --- Communicable disease reporting --------------------------------------
req("cd_confidentiality", "confidentiality of communicable disease reports",
    ["privacy", "breach"], r"communicable disease|reportable disease|public health",
    ["tx_cd_confidentiality", "tx_cd_penalty"], severity="medium", only_if_present=True)

# --- Business associate / patient-rights / records cross-checks ----------
req("patient_confidentiality", "patient confidentiality in hospital records",
    ["privacy", "workstation", "breach"], r"confidential",
    ["patient_confidentiality", "hospital_record_confidentiality", "cah_confidentiality"],
    severity="high")
req("tx_mh_confidentiality", "confidentiality of mental health records",
    ["privacy"], r"mental health|psychiatric|behavioral health",
    ["tx_mh_confidentiality", "tx_mh_record_access"], severity="medium", only_if_present=True)
req("tx_records_15_days", "15-business-day access to electronic health records", ["privacy"],
    r"request|access", ["tx_access_15"], severity="medium", also_needs=["records_law"])
req("interception_consent", "consent before recording communications",
    ["ai", "workstation"], r"record|ambient|capture|transcri",
    ["tx_interception_consent"], severity="medium", also_needs=["ai"])
req("aux_aids", "auxiliary aids and accessible formats",
    ["privacy", "workstation"], r"auxiliar|accessible format|braille|interpreter",
    ["1557_aux_aids"], severity="medium")
req("web_accessibility", "web and mobile accessibility",
    ["privacy", "workstation"], r"website|web content|mobile app|portal",
    ["doj_web_standard", "doj_web_special_district_date", "sec504_web_date"], severity="medium")

# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
DAY_NUM = re.compile(r"(\d+)(?:st|nd|rd|th)?[\s-]+(?:calendar\s+|business\s+|working\s+)?days?\b", re.I)
YEAR_NUM = re.compile(r"(\d+)[\s-]+years?\b", re.I)
HOUR_NUM = re.compile(r"(\d+)[\s-]+hours?\b", re.I)

LOCAL_LAW_IDS = {
    "L2-tx-gov-ch551-open-meetings-act",
    "L2-tx-gov-ch552-public-information-act",
}


def cite(key):
    sid, sec, quote = CITES[key]
    return {"source_id": sid, "section": sec, "quote": quote}


def layer_of(source_id):
    if source_id.startswith("L1"):
        return "federal"
    if source_id in LOCAL_LAW_IDS or source_id.startswith("L3"):
        return "texas_local_government"
    return "texas_privacy_ai"


def sentence_around(text, start, end):
    i = start
    while i > 0 and text[i - 1] not in ".!?;\n":
        i -= 1
    j = end
    while j < len(text) and text[j] not in ".!?\n":
        j += 1
    if j < len(text) and text[j] in ".!?":
        j += 1
    span = text[i:j].strip()
    rel_end = end - i
    limit = max(280, rel_end + 60)
    if len(span) > limit:
        cut = span.rfind(" ", 0, limit)
        if cut > rel_end:
            span = span[:cut]
    return span


def numbers(span, unit):
    if unit == "days":
        pat = DAY_NUM
    elif unit == "hours":
        pat = HOUR_NUM
    else:
        pat = YEAR_NUM
    return [int(n) for n in pat.findall(span)]


def retention_min(span):
    low = span.lower()
    if re.search(r"medical record|patient record|clinical record|health record", low):
        if re.search(r"hospital|inpatient|patient", low):
            return 10
        return 7
    if re.search(r"financial|billing|payroll|accounting|bank|audit", low):
        return 5
    return None


def split_citations(keys):
    fed, tx = [], []
    for k in keys:
        c = cite(k)
        if layer_of(c["source_id"]) == "federal":
            fed.append(c)
        else:
            tx.append(c)
    return fed, tx


# --------------------------------------------------------------------------
# Applicable rules
# --------------------------------------------------------------------------
def build_applicable_rules(text, detected_types, topics):
    low = text.lower()
    rules = []

    def add(law, layer, applies, status, why, key):
        rules.append({"law": law, "layer": layer, "applies": applies,
                      "status": status, "why": why, "citation": cite(key)})

    add("HIPAA Privacy, Security and Breach Notification Rules (45 CFR parts 160 and 164)", "federal", "yes", "in_force",
        "The district is a covered health care provider when it transmits health information electronically for a HIPAA transaction, so the Privacy, Security and Breach Notification Rules apply.",
        "covered_entity_def")
    add("HIPAA Security Rule (45 CFR part 164 subpart C)", "federal", "yes", "in_force",
        "As a covered entity or business associate the district must implement administrative, physical and technical safeguards for ePHI.",
        "risk_analysis")
    add("Security Rule strengthening (NPRM, 90 FR 898, Jan. 2025)", "federal", "yes", "proposed",
        "The NPRM would make multi-factor authentication, encryption and 72-hour restoration explicit requirements, but no final rule has issued, so these are proposals only.",
        "prop_mfa")
    add("HIPAA Privacy Rule amendments (91 FR 74848, Nov. 2026)", "federal", "yes", "final_not_yet_effective",
        "The final rule shortens access deadlines and revises notice and care-coordination provisions, but compliance is not required until July 19, 2027.",
        "privacy_2026_compliance")
    add("42 CFR Part 2 (Confidentiality of Substance Use Disorder Patient Records)", "federal", "unclear", "in_force",
        "Part 2 applies only if the district operates a federally assisted SUD program; if it does, Part 2 is stricter than HIPAA and its consent and redisclosure limits control.",
        "part2_program_def")
    add("Section 1557 of the Affordable Care Act and 45 CFR part 92", "federal", "yes", "in_force",
        "The district is a health program or activity receiving Federal financial assistance, so section 1557 applies; 45 CFR 92.210 also reaches patient care decision support tools.",
        "1557_scope")
    add("ADA title II web accessibility (28 CFR 35.200)", "federal", "yes", "in_force",
        "The district is a public entity and, as a special district government, had its compliance date extended to April 26, 2028.",
        "doj_web_special_district_date")
    add("Section 504 web accessibility (45 CFR part 84)", "federal", "yes", "in_force",
        "The district receives Federal financial assistance; recipients with 15 or more employees must comply by May 11, 2027.",
        "sec504_web_date")
    add("FTC Health Breach Notification Rule (16 CFR part 318)", "federal", "no", "in_force",
        "The rule does not apply to HIPAA covered entities or to activities as a business associate of a covered entity.",
        "ftc_not_applicable")
    add("Medicare Conditions of Participation for hospitals and critical access hospitals (42 CFR parts 482 and 485)", "federal", "yes", "in_force",
        "If the hospital or CAH accepts Medicare, the conditions of participation govern patient rights, records confidentiality/retention, and emergency preparedness.",
        "cah_retention")
    add("EMTALA (42 CFR 489.24)", "federal", "yes", "in_force",
        "As a participating hospital with a dedicated emergency department, the district must screen and stabilize before asking about payment.",
        "emtala_delay")
    add("Information blocking (45 CFR part 171)", "federal", "yes", "in_force",
        "As a health care provider, the district is an actor and may not interfere with access, exchange or use of EHI except as required by law or covered by an exception.",
        "ib_definition")
    add("ONC Health IT Certification Criteria (45 CFR part 170)", "federal", "no", "in_force",
        "The certification criteria apply to health IT developers and Health IT Modules, not to the district as a user; the district should instead require certified health IT from its vendors.",
        "onc_scope")
    add("TEFCA (45 CFR part 172)", "federal", "unclear", "in_force",
        "TEFCA obligations arise only if the district becomes a QHIN, Participant or Subparticipant; a hospital district that joins an HIE may be a Participant.",
        "tefca_participant")
    add("Texas medical records privacy (HB 300, Tex. Health & Safety Code ch. 181)", "texas_privacy_ai", "yes", "in_force",
        "As a covered entity under Texas law the district must comply with HIPAA and with Texas-specific training, access, and authorization rules.",
        "tx_hipaa_compliance")
    add("Texas identity theft and breach notification (Tex. Bus. & Com. Code ch. 521)", "texas_privacy_ai", "yes", "in_force",
        "A person who conducts business in Texas and owns or licenses computerized data with sensitive personal information must notify individuals within 60 days and the attorney general within 30 days when 250 or more residents are affected.",
        "tx_breach_60")
    add("Texas Data Privacy and Security Act (Tex. Bus. & Com. Code ch. 541)", "texas_privacy_ai", "no", "in_force",
        "The Act does not apply to a political subdivision of this state, and protected health information of a HIPAA covered entity is exempt in any event.",
        "tx_tdpsa_exemption")
    add("Texas Responsible AI Governance Act (TRAIGA, Tex. Bus. & Com. Code chs. 551-554)", "texas_privacy_ai", "no", "in_force",
        "TRAIGA's definition of 'governmental entity' expressly excludes a hospital district created under the Health and Safety Code or Article IX of the Texas Constitution, though its general AI duties (e.g., health care disclosure) still apply to the district as a person.",
        "tx_traiga_exclusion")
    add("Texas EHR requirements (Tex. Health & Safety Code ch. 183, SB 1188)", "texas_privacy_ai", "yes", "in_force",
        "As a covered entity that includes health care practitioners, the district must keep EHRs in the United States, restrict access, implement safeguards, and maintain a separate biological-sex field.",
        "tx_ehr_us_storage")
    add("Texas Public Information Act (Tex. Gov't Code ch. 552)", "texas_local_government", "yes", "in_force",
        "The district is a governmental body and must produce public information promptly; PHI is not public information.",
        "pi_prompt")
    add("Texas Open Meetings Act (Tex. Gov't Code ch. 551)", "texas_local_government", "yes", "in_force",
        "The district's governing board is a governmental body, so its meetings must be open, noticed, and recorded.",
        "om_open")
    add("Texas hospital licensing (Tex. Health & Safety Code ch. 241)", "texas_local_government", "yes", "in_force",
        "As a licensed hospital, the district must meet the licensing rules, including the 10-year medical-record retention standard.",
        "tx_hosp_record_retention")
    add("Texas local-government AI duties (Tex. Gov't Code ch. 2054)", "texas_local_government", "yes", "in_force",
        "Local governments must review heightened-scrutiny AI systems and provide AI training and standardized notice; a hospital district is a local government for these provisions.",
        "tx_local_ai_review")
    add("Hospital Districts in Counties of at Least 190,000 (Tex. Health & Safety Code ch. 281)", "enabling_act", "no", "in_force",
        "Chapter 281 applies only to a county with at least 190,000 inhabitants; Eastland and Runnels counties are far smaller, so it does not reach these districts.",
        "ch281_population")
    add("Hospital Districts in Counties of 75,000 or Less (Tex. Health & Safety Code ch. 282)", "enabling_act", "unclear", "in_force",
        "Chapter 282 authorizes districts in counties of 75,000 or less, which fits Eastland and Runnels, but each district is actually governed by its own Special District Local Laws chapter.",
        "ch282_population")
    add("Eastland Memorial Hospital District enabling act (Tex. Spec. Dist. Local Laws Code ch. 1023)", "enabling_act", "unclear", "in_force",
        "This corpus contains the Eastland district's codified enabling act; if the district is Eastland Memorial, it governs the district's powers, tax rate cap and budget procedures.",
        "eastland_act")
    return rules


# --------------------------------------------------------------------------
# Findings
# --------------------------------------------------------------------------
PRIORITY = {"conflict": 0, "gap": 1, "texas_stricter": 2, "overlap": 3,
            "applicability_question": 4, "consistent": 5}


def make_finding(req_item, status, plan_quote, found=None, limit=None):
    topic = req_item["topic"]
    if status == "consistent":
        category, severity = "consistent", "none"
        text = req_item["consistent"] or (
            "The document addresses %s. This is consistent with the minimum requirement in the cited federal standard; "
            "Texas or local rules may add requirements, so check the Texas citations." % topic)
        rec = req_item["recommended"] or "No action needed beyond verifying the text is current."
    elif status == "gap":
        category, severity = "gap", req_item["severity"]
        text = req_item["gap"] or (
            "The document does not appear to address %s. Automated matching can miss paraphrases or content in attachments, "
            "so counsel should read the document before treating this as a real gap." % topic)
        rec = req_item["recommended"] or "Add a provision addressing %s, or confirm it is handled in another document." % topic
    else:
        category, severity = "conflict", req_item["severity"]
        if found is not None and limit is not None and req_item["kind"] == "retention":
            text = ("The document appears to provide for %s years of retention, shorter than the %s-year minimum that applies here. "
                    "Six years is the federal HIPAA/CAH minimum, but Texas requires up to 10 years for hospital patient records "
                    "(TSLAC Local Schedule HR; Tex. Health & Safety Code 241.103) and 7 years for physician records." % (found, limit))
        elif found is not None and limit is not None:
            text = ("The document appears to state %s days for %s, but the maximum allowed is %s calendar days. "
                    "An internal deadline longer than the legal limit tends to make late action predictable rather than exceptional."
                    % (found, topic, limit))
        else:
            text = "The document appears to conflict with the cited requirement for %s." % topic
        rec = req_item["recommended"] or (
            "Shorten the stated period to no more than the legal maximum and add an escalation step for the remaining time.")
    fed, tx = split_citations(req_item["cites"])
    return {
        "topic": topic,
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": text,
        "federal_citations": fed,
        "texas_citations": tx,
        "recommended_action": rec,
        "needs_attorney": bool(req_item["needs_attorney"]),
    }


def check(text):
    detected_types = detect_types(text)
    topics = detect_topics(text)
    active = set(detected_types) | set(topics)
    findings = []

    for r in REQUIREMENTS:
        if not (set(r["types"]) & active):
            continue
        if r["also_needs"] and not set(r["also_needs"]).issubset(topics):
            continue
        m = re.search(r["pattern"], text, re.I)
        if not m:
            if r["only_if_present"]:
                continue
            findings.append(make_finding(r, "gap", ""))
            continue
        span = sentence_around(text, m.start(), m.end())
        if r["kind"] == "max_days":
            nums = numbers(span, "days")
            bad = [n for n in nums if n > r["limit"]]
            if bad:
                findings.append(make_finding(r, "wrong", span, found=bad[0], limit=r["limit"]))
            else:
                findings.append(make_finding(r, "consistent", span))
        elif r["kind"] == "max_hours":
            nums = numbers(span, "hours")
            bad = [n for n in nums if n > r["limit"]]
            if bad:
                findings.append(make_finding(r, "wrong", span, found=bad[0], limit=r["limit"]))
            else:
                findings.append(make_finding(r, "consistent", span))
        elif r["kind"] == "retention":
            years = numbers(span, "years")
            miny = retention_min(span)
            bad = [n for n in years if miny is not None and n < miny]
            if bad:
                findings.append(make_finding(r, "wrong", span, found=bad[0], limit=miny))
            else:
                findings.append(make_finding(r, "consistent", span))
        else:
            findings.append(make_finding(r, "consistent", span))

    # stable, deterministic prioritisation and cap
    indexed = list(enumerate(findings))
    indexed.sort(key=lambda pair: (PRIORITY.get(pair[1]["category"], 9), pair[0]))
    kept = [f for _, f in indexed[:40]]
    out = []
    for n, f in enumerate(kept, 1):
        item = {"id": "F%d" % n}
        item.update(f)
        out.append(item)

    # attorney review
    attorney = [{
        "issue": "Whether 42 CFR Part 2 applies to the district's substance use disorder services",
        "why": ("Part 2 applies only to a federally assisted SUD program. If the district runs one, Part 2's consent and "
                "redisclosure limits are stricter than HIPAA and control the design of privacy, breach and BAA policies. "
                "The corpus does not establish the district's program status."),
        "citations": [cite("part2_program_def"), cite("part2_consent")],
    }]
    cited_sources = {c["source_id"] for f in out for c in f["federal_citations"] + f["texas_citations"]}
    if "L1-fr-proposed-2024-30983-hipaa-security-nprm" in cited_sources:
        attorney.append({
            "issue": "Reliance on the proposed Security Rule requirements (MFA, encryption, 72-hour restoration)",
            "why": ("These come from the January 2025 NPRM (90 FR 898) and are not law. A policy may adopt them as best "
                    "practice, but should not describe them as current legal requirements."),
            "citations": [cite("prop_mfa"), cite("prop_restore_72h")],
        })
    if any(c["source_id"].startswith("L2-tx-hsc-ch183") for f in out for c in f["texas_citations"]):
        attorney.append({
            "issue": "Implementation of the Chapter 183 biological-sex field and AI rules",
            "why": ("The statute requires a separate space to document biological sex and that algorithms include it, but the "
                    "operational detail (interfaces, amendments, sexual development disorder data) is left to regulatory "
                    "agency rules and memoranda of understanding that are not in this corpus."),
            "citations": [cite("tx_ehr_sex_field"), cite("tx_ehr_algorithm_sex")],
        })
    if any(c["source_id"] == "L1-fed-ecfr-45cfr92" for f in out for c in f["federal_citations"]):
        attorney.append({
            "issue": "Scope of section 1557 protections after litigation",
            "why": ("The 2024 rule describes sex discrimination to include gender identity, but a 2025 court order vacated "
                    "those provisions to the extent they expand title IX's definition of sex discrimination to include "
                    "gender-identity discrimination (reported at 91 FR 32887). Other parts of the rule remain in force."),
            "citations": [cite("1557_sex_scope")],
        })

    # not in corpus
    missing = [
        "The full text of the HIPAA Privacy Rule (45 CFR 164.500-164.530); this corpus contains later amendments and preamble discussion but not the complete Privacy Rule.",
        "The final strengthened HIPAA Security Rule (the corpus contains the 2013 text and the January 2025 NPRM).",
        "The district's own policy manual, board minutes and enabling act, unless it is one of the Special District Local Laws chapters included here.",
        "Texas Medical Board rules other than 22 TAC 163.1 and 163.2.",
        "The Texas Rules of Civil Procedure and Rules of Evidence (discovery, subpoenas, protective orders).",
        "Court opinions referenced in the corpus (e.g., Ciox Health v. Azar, Purl v. HHS); only references to them are included.",
        "SAMHSA guidance and consent-form templates under 42 CFR Part 2.",
    ]
    if detected_types:
        missing.append("Whether the district's particular SUD services are 'federally assisted' under 42 CFR 2.12(b), a fact needed to apply Part 2.")

    # document summary
    if not text.strip():
        summary = ("The document is empty, so no policy type could be detected and no findings are reported. "
                   "The entity-level applicability analysis is still provided. "
                   "Supply the policy text to obtain document-specific findings.")
    elif not detected_types:
        summary = ("The document does not match any of the ten policy types this checker recognizes, so no type-specific findings are reported. "
                   "It was still checked for cross-cutting retention, and for public-information, open-meetings and artificial-intelligence requirements where their keywords appear. "
                   "The entity-level applicability analysis is provided separately.")
    else:
        labels = [TYPE_LABEL[t] for t in detected_types]
        if len(labels) > 1:
            labels_text = ", ".join(labels[:-1]) + " and " + labels[-1]
        else:
            labels_text = labels[0]
        counts = {}
        for f in out:
            counts[f["category"]] = counts.get(f["category"], 0) + 1
        counts_text = ", ".join("%s: %d" % (k, v) for k, v in sorted(counts.items())) or "none"
        summary = ("The document appears to be a %s policy for a Texas hospital district. "
                   "It was checked against the federal, Texas and local-government requirements in the corpus for those types. "
                   "%d findings are reported (%s); every one must be verified by counsel against current law."
                   % (labels_text, len(out), counts_text))

    return {
        "document_summary": summary,
        "entity_type_analysis": ENTITY_ANALYSIS,
        "applicable_rules": build_applicable_rules(text, detected_types, topics),
        "findings": out,
        "attorney_review": attorney[:5],
        "not_in_corpus": missing,
        "disclaimer": DISCLAIMER,
    }


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("Usage: python3 checker.py POLICY.md\n")
        return 2
    try:
        with open(argv[1], "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        sys.stderr.write("checker.py: cannot read %s: %s\n" % (argv[1], exc))
        return 1
    result = check(text)
    sys.stdout.write(json.dumps(result, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
