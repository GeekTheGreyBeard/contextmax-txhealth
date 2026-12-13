#!/usr/bin/env python3
"""checker.py -- offline cross-walk of a Texas hospital-district policy against the legal corpus.

Usage: python3 checker.py POLICY.md

The legal requirements are embedded as data (with verbatim corpus quotations).  The
program reads only the policy document named on the command line and writes one JSON
object to standard output.  No model, network or subprocess is used.
"""

import json
import re
import sys
from collections import Counter

# --------------------------------------------------------------------------------------
# SOURCE ID TABLE -- literal copy.  Any citation whose source_id is not in this table is
# silently dropped when the output is built; the program never raises on a bad id.
# --------------------------------------------------------------------------------------
SOURCE_ID_TABLE = (
    "L1-fed-ecfr-16cfr318",
    "L1-fed-ecfr-42cfr2",
    "L1-fed-ecfr-42cfr482.13",
    "L1-fed-ecfr-42cfr482.24",
    "L1-fed-ecfr-42cfr482",
    "L1-fed-ecfr-42cfr485.638",
    "L1-fed-ecfr-42cfr485",
    "L1-fed-ecfr-42cfr489",
    "L1-fed-ecfr-42cfr495",
    "L1-fed-ecfr-45cfr160",
    "L1-fed-ecfr-45cfr162",
    "L1-fed-ecfr-45cfr164",
    "L1-fed-ecfr-45cfr170",
    "L1-fed-ecfr-45cfr171",
    "L1-fed-ecfr-45cfr92",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "L1-fr-final-2023-28857-hti1",
    "L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth",
    "L1-fr-final-2024-02519-hti1-correction",
    "L1-fr-final-2024-02544-part2-sud-records",
    "L1-fr-final-2024-07758-ada-title-ii-web-accessibility",
    "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED",
    "L1-fr-final-2024-08711-section-1557-nondiscrimination",
    "L1-fr-final-2024-29163-hti2-tefca",
    "L1-fr-final-2024-29683-hti3-protecting-care-access",
    "L1-fr-final-2025-14681-hti4-extract-fy2026-ipps",
    "L1-fr-final-2026-15833-health-it-standards-extract-fy2027-ipps",
    "L1-fr-final-2026-21943-hti5-onc-deregulatory",
    "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
    "L1-fr-ifr-2026-07663-ada-title-ii-web-compliance-date-extension",
    "L1-fr-ifr-2026-09266-hhs-section-504-web-compliance-date-extension",
    "L1-fr-notice-2026-11015-section-1557-vacatur-notice",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "L1-fr-proposed-2025-23890-hti2-withdrawal",
    "L1-fr-proposed-2025-23896-hti5-nprm",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "L2-tx-bcc-ch541-consumer-data-protection-tdpsa",
    "L2-tx-bcc-ch551-traiga-general-provisions",
    "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure",
    "L2-tx-bcc-ch553-traiga-regulatory-sandbox",
    "L2-tx-bcc-ch554-traiga-ai-council",
    "L2-tx-bill-hb149-enrolled-traiga",
    "L2-tx-bill-sb1188-enrolled-electronic-health-records",
    "L2-tx-bill-sb815-enrolled-automated-decision-utilization-review",
    "L2-tx-fam-ch32-consent-to-treatment-of-child",
    "L2-tx-gov-ch2054-information-resources-ai-local-government",
    "L2-tx-gov-ch2063-texas-cyber-command",
    "L2-tx-hsc-ch161-public-health-provisions",
    "L2-tx-hsc-ch181-medical-records-privacy",
    "L2-tx-hsc-ch182-electronic-exchange-health-information",
    "L2-tx-hsc-ch183-electronic-health-records-sb1188",
    "L2-tx-hsc-ch241-hospital-licensing",
    "L2-tx-hsc-ch311-hospital-powers-and-duties",
    "L2-tx-hsc-ch313-consent-to-medical-treatment",
    "L2-tx-hsc-ch576-mental-health-patient-rights",
    "L2-tx-hsc-ch611-mental-health-records",
    "L2-tx-hsc-ch81-communicable-diseases",
    "L2-tx-insc-ch1217-standard-prior-authorization-form",
    "L2-tx-insc-ch4201-utilization-review-agents-sb815",
    "L2-tx-oag-2024-pieces-technologies-genai-settlement-press-release",
    "L2-tx-occ-ch111-telemedicine-telehealth",
    "L2-tx-occ-ch159-physician-patient-communication",
    "L2-tx-occ-ch160-medical-peer-review",
    "L2-tx-penal-ch16-interception-of-communications",
    "L2-tx-tac-22-163.1-tmb-medical-records",
    "L2-tx-tac-22-163.2-tmb-medical-record-retention",
    "L2-tx-tdi-bulletin-b-0003-26-use-of-ai",
    "L3-tx-gov-ch2252-contracts-with-governmental-entity",
    "L3-tx-gov-ch551-open-meetings-act",
    "L3-tx-gov-ch552-public-information-act",
    "L3-tx-hsc-ch281-hospital-districts-counties-190k",
    "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less",
    "L3-tx-hsc-ch285-special-provisions-hospital-districts",
    "L3-tx-hsc-ch286-hospital-districts-created-by-voter-approval",
    "L3-tx-localgov-ch201-records-general",
    "L3-tx-localgov-ch203-records-management-local-govts",
    "L3-tx-localgov-ch205-records-retention-local-govts",
    "L3-tx-localgov-ch262-purchasing-contracting-counties",
    "L3-tx-sdlc-ch1023-eastland-memorial-hospital-district",
    "L3-tx-sdlc-ch1072-runnels-county-hospital-district",
    "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
    "L3-tx-tslac-local-schedule-gr-records-common-to-all",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
)
SOURCE_IDS = frozenset(SOURCE_ID_TABLE)

# --------------------------------------------------------------------------------------
# Source-id shortcuts
# --------------------------------------------------------------------------------------
F160 = "L1-fed-ecfr-45cfr160"
F164 = "L1-fed-ecfr-45cfr164"
F2 = "L1-fed-ecfr-42cfr2"
F48224 = "L1-fed-ecfr-42cfr482.24"
F48213 = "L1-fed-ecfr-42cfr482.13"
F485638 = "L1-fed-ecfr-42cfr485.638"
F2026 = "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care"
FNPRM = "L1-fr-proposed-2024-30983-hipaa-security-nprm"
F2FINAL = "L1-fr-final-2024-02544-part2-sud-records"
FVACATED = "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED"
T181 = "L2-tx-hsc-ch181-medical-records-privacy"
T161 = "L2-tx-hsc-ch161-public-health-provisions"
T241 = "L2-tx-hsc-ch241-hospital-licensing"
T611 = "L2-tx-hsc-ch611-mental-health-records"
T159 = "L2-tx-occ-ch159-physician-patient-communication"
T183 = "L2-tx-hsc-ch183-electronic-health-records-sb1188"
T521 = "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice"
T2054 = "L2-tx-gov-ch2054-information-resources-ai-local-government"
T2063 = "L2-tx-gov-ch2063-texas-cyber-command"
T552AI = "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure"
TTMB2 = "L2-tx-tac-22-163.2-tmb-medical-record-retention"
L552 = "L3-tx-gov-ch552-public-information-act"
L551 = "L3-tx-gov-ch551-open-meetings-act"
L203 = "L3-tx-localgov-ch203-records-management-local-govts"
LHR = "L3-tx-tslac-local-schedule-hr-public-health-hospitals"
LGR = "L3-tx-tslac-local-schedule-gr-records-common-to-all"
L281 = "L3-tx-hsc-ch281-hospital-districts-counties-190k"
L282 = "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less"
L1023 = "L3-tx-sdlc-ch1023-eastland-memorial-hospital-district"

DISCLAIMER = ("Research tool output, not legal advice. It makes no compliance or certification claim. "
              "Every finding must be checked by qualified counsel against the official, current text of each law.")


def C(source_id, section, quote):
    return {"source_id": source_id, "section": section, "quote": quote}


def clean_cite(c):
    if not c or c.get("source_id") not in SOURCE_IDS or not c.get("quote"):
        return None
    return {"source_id": c["source_id"], "section": c["section"], "quote": c["quote"]}


def clean_list(items):
    return [c for c in (clean_cite(x) for x in items) if c]


def split_cites(items):
    fed, tx = [], []
    for c in clean_list(items):
        (fed if c["source_id"].startswith("L1-") else tx).append(c)
    return fed, tx


# --------------------------------------------------------------------------------------
# Verbatim corpus quotations.  Each entry is copied from the source named in its
# source_id; nothing here is paraphrased.
# --------------------------------------------------------------------------------------
Q = {
    # HIPAA Privacy / Security / Breach Notification
    "privacy_official": C(F164, "45 CFR 164.530(a)(1)(i)",
        "A covered entity must designate a privacy official who is responsible for the development and implementation of the policies and procedures of the entity."),
    "training": C(F164, "45 CFR 164.530(b)(1)",
        "A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart"),
    "training_90_tx": C(T181, "Tex. Health & Safety Code Sec. 181.101(b)",
        "An employee of a covered entity must complete training described by Subsection (a) not later than the 90th day after the date the employee is hired by the covered entity."),
    "sanction_security": C(F164, "45 CFR 164.308(a)(1)(ii)(C)",
        "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate."),
    "sanction_privacy": C(F164, "45 CFR 164.530(e)(1)",
        "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures"),
    "unique_user": C(F164, "45 CFR 164.312(a)(2)(i)",
        "Assign a unique name and/or number for identifying and tracking user identity."),
    "authenticate": C(F164, "45 CFR 164.312(d)",
        "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed."),
    "password_mgmt": C(F164, "45 CFR 164.308(a)(5)(ii)(D)",
        "Procedures for creating, changing, and safeguarding passwords."),
    "terminate_access": C(F164, "45 CFR 164.308(a)(3)(ii)(C)",
        "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends"),
    "auto_logoff": C(F164, "45 CFR 164.312(a)(2)(iii)",
        "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity."),
    "emergency_access": C(F164, "45 CFR 164.312(a)(2)(ii)",
        "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency."),
    "audit_controls": C(F164, "45 CFR 164.312(b)",
        "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information."),
    "log_review": C(F164, "45 CFR 164.308(a)(1)(ii)(D)",
        "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports."),
    "gr_audit_trail": C(LGR, "GR5800-01 (audit trail records)",
        "Files needed for electronic data audits such as files or reports showing transactions accepted, rejected, suspended, and/or processed"),
    "doc_retention_security": C(F164, "45 CFR 164.316(b)(2)(i)",
        "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later."),
    "doc_retention_privacy": C(F164, "45 CFR 164.530(j)(2)",
        "A covered entity must retain the documentation required by paragraph (j)(1) of this section for six years from the date of its creation or the date when it last was in effect, whichever is later."),
    "workstation_use": C(F164, "45 CFR 164.310(b)",
        "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed"),
    "workstation_security": C(F164, "45 CFR 164.310(c)",
        "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users."),
    "device_disposal": C(F164, "45 CFR 164.310(d)(2)(i)",
        "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored."),
    "media_reuse": C(F164, "45 CFR 164.310(d)(2)(ii)",
        "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use."),
    "breach_individuals_60": C(F164, "45 CFR 164.404(b)",
        "Except as provided in § 164.412, a covered entity shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "breach_media_500": C(F164, "45 CFR 164.406(a)",
        "involving more than 500 residents of a State or jurisdiction, a covered entity shall, following the discovery of the breach as provided in § 164.404(a)(2), notify prominent media outlets serving the State or jurisdiction."),
    "breach_secretary_log": C(F164, "45 CFR 164.408(c)",
        "For breaches of unsecured protected health information involving less than 500 individuals, a covered entity shall maintain a log or other documentation of such breaches"),
    "ba_breach_60": C(F164, "45 CFR 164.410(b)",
        "Except as provided in § 164.412, a business associate shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "incident_response": C(F164, "45 CFR 164.308(a)(6)(ii)",
        "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes."),
    "backup_plan": C(F164, "45 CFR 164.308(a)(7)(ii)(A)",
        "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information."),
    "disaster_recovery": C(F164, "45 CFR 164.308(a)(7)(ii)(B)",
        "Establish (and implement as needed) procedures to restore any loss of data."),
    "emergency_mode": C(F164, "45 CFR 164.308(a)(7)(ii)(C)",
        "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode."),
    "contingency_test": C(F164, "45 CFR 164.308(a)(7)(ii)(D)",
        "Implement procedures for periodic testing and revision of contingency plans."),
    "minimum_necessary": C(F164, "45 CFR 164.502(b)(1)",
        "must make reasonable efforts to limit protected health information to the minimum necessary to accomplish the intended purpose of the use, disclosure, or request."),
    "restriction_right": C(F164, "45 CFR 164.522(a)(1)(vi)",
        "A covered entity must agree to the request of an individual to restrict disclosure of protected health information about the individual to a health plan if:"),
    "npp_header": C(F164, "45 CFR 164.520(b)(1)(i)",
        "THIS NOTICE DESCRIBES HOW MEDICAL INFORMATION ABOUT YOU MAY BE USED AND DISCLOSED AND HOW YOU CAN GET ACCESS TO THIS INFORMATION. PLEASE REVIEW IT CAREFULLY."),
    "access_30_fed": C(F164, "45 CFR 164.524(b)(2)(i)",
        "Except as provided in paragraph (b)(2)(ii) of this section, the covered entity must act on a request for access no later than 30 days after receipt of the request as follows."),
    "access_fee_fed": C(F164, "45 CFR 164.524(c)(4)",
        "the covered entity may impose a reasonable, cost-based fee, provided that the fee includes only the cost of:"),
    "access_denial_review": C(F164, "45 CFR 164.524(a)(4)",
        "the individual has the right to have the denial reviewed by a licensed health care professional who is designated by the covered entity to act as a reviewing official"),
    "baa_written": C(F164, "45 CFR 164.308(b)(3)",
        "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a)."),
    "baa_safeguards": C(F164, "45 CFR 164.504(e)(2)(ii)(B)",
        "Use appropriate safeguards and comply, where applicable, with subpart C of this part with respect to electronic protected health information, to prevent use or disclosure of the information other than as provided for by its contract"),
    "baa_incident": C(F164, "45 CFR 164.504(e)(2)(ii)(C)",
        "Report to the covered entity any use or disclosure of the information not provided for by its contract of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410"),
    "baa_subcontractor": C(F164, "45 CFR 164.504(e)(2)(ii)(D)",
        "ensure that any subcontractors that create, receive, maintain, or transmit protected health information on behalf of the business associate agree to the same restrictions and conditions that apply to the business associate with respect to such information"),
    "accounting_hipaa": C(F164, "45 CFR 164.528(a)(1)",
        "An individual has a right to receive an accounting of disclosures of protected health information made by a covered entity in the six years prior to the date on which the accounting is requested"),
    "hybrid_entity": C(F164, "45 CFR 164.105(a)(1)",
        "If a covered entity is a hybrid entity, the requirements of this part, other than the requirements of this section, §§ 164.314, and 164.504, apply only to the health care component(s) of the entity, as specified in this section."),
    "covered_entity_provider": C(F164, "45 CFR 164.104(a)(3)",
        "A health care provider who transmits any health information in electronic form in connection with a transaction covered by this subchapter."),
    "hipaa_policies": C(F164, "45 CFR 164.316(a)",
        "Implement reasonable and appropriate policies and procedures to comply with the standards, implementation specifications, or other requirements of this subpart"),
    "hipaa_penalty": C(F160, "45 CFR 160.402(a)",
        "the Secretary will impose a civil money penalty upon a covered entity or business associate if the Secretary determines that the covered entity or business associate has violated an administrative simplification provision."),

    # 42 CFR Part 2
    "part2_program_def": C(F2, "42 CFR 2.11 (definition of Program, paragraph (2))",
        "An identified unit within a general medical facility that holds itself out as providing, and provides, substance use disorder diagnosis, treatment, or referral for treatment"),
    "part2_federal_assistance": C(F2, "42 CFR 2.12(b)(2)",
        "It is being carried out under a license, certification, registration, or other authorization granted by any department or agency of the United States"),
    "part2_confidentiality": C(F2, "42 CFR 2.13(a)",
        "The patient records subject to the regulations in this part may be used or disclosed only as permitted by the regulations in this part"),
    "part2_consent": C(F2, "42 CFR 2.31(a)",
        "A written consent to a use or disclosure under the regulations in this part may be paper or electronic and must include:"),
    "part2_breach": C(F2, "42 CFR 2.16(b)",
        "The provisions of 45 CFR part 160 and subpart D of 45 CFR part 164 shall apply to part 2 programs with respect to breaches of unsecured records"),
    "part2_redisclosure_notice": C(F2, "42 CFR 2.32(a)(2)",
        "42 CFR part 2 prohibits unauthorized use or disclosure of these records."),
    "part2_patient_notice": C(F2, "42 CFR 2.22(a)",
        "each part 2 program shall inform the patient that Federal law protects the confidentiality of substance use disorder patient records."),
    "part2_restriction": C(F2, "42 CFR 2.26(a)(6)",
        "A part 2 program must agree to the request of a patient to restrict disclosure of records about the patient to a health plan if:"),
    "part2_accounting": C(F2, "42 CFR 2.25(a)",
        "a part 2 program must provide to a patient, upon request, an accounting of all disclosures made with consent under § 2.31 in the 3 years prior to the date of the request"),
    "part2_legal_consent_separate": C(F2, "42 CFR 2.31(d)",
        "cannot be combined with a consent to use and disclose a record for any other purpose."),
    "part2_compliance_date": C(F2FINAL, "DATES (89 FR 12472)",
        "Persons subject to this regulation must comply with the applicable requirements of this final rule by February 16, 2026."),

    # Texas health records and privacy
    "tx_covered_entity": C(T181, "Tex. Health & Safety Code Sec. 181.004(a)",
        "A covered entity, as that term is defined by 45 C.F.R. Section 160.103, shall comply with the Health Insurance Portability and Accountability Act and Privacy Standards."),
    "tx_phi_not_public": C(T181, "Tex. Health & Safety Code Sec. 181.006",
        "as defined by Section 181.006, Health and Safety Code, is not public information and is not subject to disclosure under Chapter 552, Government Code."),
    "tx_consumer_post": C(T181, "Tex. Health & Safety Code Sec. 181.105(a)",
        "a covered entity shall prominently post on the entity's Internet website and at any entity facility detailed instructions for a consumer to:"),
    "tx_access_15_bd": C(T181, "Tex. Health & Safety Code Sec. 181.102(a)",
        "not later than the 15th business day after the date the health care provider receives a written request from a person for the person's electronic health record"),
    "tx_electronic_auth": C(T181, "Tex. Health & Safety Code Sec. 181.154(b)",
        "a covered entity may not electronically disclose an individual's protected health information to any person without a separate authorization from the individual or the individual's legally authorized representative for each disclosure."),
    "tx_hospital_retention": C(T241, "Tex. Health & Safety Code Sec. 241.103(a)",
        "A hospital may authorize the disposal of any medical record on or after the 10th anniversary of the date on which the patient who is the subject of the record was last treated in the hospital."),
    "tx_hospital_access_15": C(T241, "Tex. Health & Safety Code Sec. 241.154(a)",
        "not later than the 15th day after the date the request and payment authorized under Subsection (b) are received"),
    "tx_hospital_fee": C(T241, "Tex. Health & Safety Code Sec. 241.154(b)",
        "the hospital or its agent may charge a reasonable fee for providing the health care information except payment information"),
    "tx_hospital_safeguards": C(T241, "Tex. Health & Safety Code Sec. 241.155",
        "A hospital shall adopt and implement reasonable safeguards for the security of all health care information it maintains."),
    "mh_confidential": C(T611, "Tex. Health & Safety Code Sec. 611.002(a)",
        "Communications between a patient and a professional, and records of the identity, diagnosis, evaluation, or treatment of a patient that are created or maintained by a professional, are confidential."),
    "mh_access_15": C(T611, "Tex. Health & Safety Code Sec. 611.008(a)",
        "not later than the 15th day after the date of receiving the request"),
    "physician_confidential": C(T159, "Tex. Occ. Code Sec. 159.002(b)",
        "A record of the identity, diagnosis, evaluation, or treatment of a patient by a physician that is created or maintained by a physician is confidential and privileged"),
    "physician_15_bd": C(T159, "Tex. Occ. Code Sec. 159.006(d)",
        "not later than the 15th business day after the date of receipt of the written consent for release"),
    "peer_review_confidential": C(T161, "Tex. Health & Safety Code Sec. 161.032(a)",
        "The records and proceedings of a medical committee are confidential and are not subject to court subpoena."),
    "tmb_retention_7": C(TTMB2, "22 Tex. Admin. Code Sec. 163.2(c)(1)",
        "The standard retention period is at least seven years from the date of last treatment by the physician or longer if required by other federal or state law."),

    # Texas EHR, AI and cyber
    "ehr_us_storage": C(T183, "Tex. Health & Safety Code Sec. 183.002(a)",
        "A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States."),
    "ehr_safeguards": C(T183, "Tex. Health & Safety Code Sec. 183.002(c)",
        "Each covered entity shall implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information."),
    "ehr_access_limit": C(T183, "Tex. Health & Safety Code Sec. 183.002(b)",
        "is accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations."),
    "ai_diagnostic_disclosure": C(T183, "Tex. Health & Safety Code Sec. 183.005(b)",
        "must disclose the practitioner's use of that technology to the practitioner's patients."),
    "ai_local_notice": C(T2054, "Tex. Gov't Code Sec. 2054.711(a)",
        "local government deploying or using an artificial intelligence system that is public-facing or that is a controlling factor in a consequential decision shall include a standardized notice on all related applications, Internet websites, and public computer systems."),
    "ai_consent_statement": C(T2054, "Tex. Gov't Code Sec. 2054.711(c)",
        "may satisfy their disclosure requirements by including a generalized statement in the patient consent forms that an artificial intelligence system may be used in the course of their treatment."),
    "local_gov_def_2054": C(T2054, "Tex. Gov't Code Sec. 2054.003(9)",
        "a county, municipality, special district, school district, junior college district, or other political subdivision of the state"),
    "traiga_exclusion": C(T552AI, "Tex. Bus. & Com. Code Sec. 552.001(3)",
        "The term does not include: (A) a hospital district created under the Health and Safety Code or Article IX, Texas Constitution"),
    "cyber_local_gov": C(T2063, "Tex. Gov't Code Sec. 2063.302(a)",
        "A state agency or local government that owns, licenses, or maintains computerized data that includes sensitive personal information, confidential information, or information the disclosure of which is regulated by law shall, in the event of a cybersecurity incident"),
    "cyber_48h": C(T2063, "Tex. Gov't Code Sec. 2063.302(a)(2)",
        "not later than 48 hours after the discovery of the cybersecurity incident"),
    "tx_breach_60": C(T521, "Tex. Bus. & Com. Code Sec. 521.053(b)",
        "The disclosure shall be made without unreasonable delay and in each case not later than the 60th day after the date on which the person determines that the breach occurred"),
    "tx_ag_30": C(T521, "Tex. Bus. & Com. Code Sec. 521.053(i)",
        "as soon as practicable and not later than the 30th day after the date on which the person determines that the breach occurred if the breach involves at least 250 residents of this state."),
    "tx_spi_safeguards": C(T521, "Tex. Bus. & Com. Code Sec. 521.052(a)",
        "implement and maintain reasonable procedures, including taking any appropriate corrective action, to protect from unlawful use or disclosure any sensitive personal information"),

    # Records, PIA, open meetings, hospital-district statutes
    "tslac_no_disposal": C(LHR, "Introduction (Local Schedule HR)",
        "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period."),
    "tslac_litigation": C(LHR, "Introduction (Local Schedule HR)",
        "A local government record may not be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated"),
    "tslac_medium": C(LHR, "Introduction (Local Schedule HR)",
        "The retention period for a record applies to the record regardless of the medium in which it is maintained."),
    "tslac_misdemeanor": C(LHR, "Introduction (Local Schedule HR)",
        "Destruction of local government records contrary to the provisions of the Local Government Records Act of 1989 and administrative rules adopted under it"),
    "records_mgmt_program": C(L203, "Tex. Loc. Gov't Code Sec. 203.026(a)",
        "each governing body by ordinance or order, as appropriate, shall establish a records management program to be administered by the records management officer."),
    "retention_floor": C(L203, "Tex. Loc. Gov't Code Sec. 203.042(b)(1)",
        "a retention period prescribed by a state or federal law, regulation, or rule of court"),
    "pia_phi_not_public": C(L552, "Tex. Gov't Code Sec. 552.002(d)",
        "as defined by Section 181.006, Health and Safety Code, is not public information and is not subject to disclosure under this chapter."),
    "pia_preserve": C(L552, "Tex. Gov't Code Sec. 552.004(a)",
        "A governmental body or, for information of an elective county office, the elected county officer, may determine a time for which information that is not currently in use will be preserved"),
    "open_meetings_hd": C(L551, "Tex. Gov't Code Sec. 551.085(a)",
        "This chapter does not require the governing board of a municipal hospital, municipal hospital authority, county hospital, county hospital authority, hospital district created under general or special law"),
    "open_meetings_special_district": C(L551, "Tex. Gov't Code Sec. 551.001(3)(H)",
        "the governing board of a special district created by law"),
    "ch281_population": C(L281, "Tex. Health & Safety Code Sec. 281.002(a)",
        "A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district"),
    "ch282_population": C(L282, "Tex. Health & Safety Code Sec. 282.002(a)",
        "The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts."),
    "enabling_act": C(L1023, "Tex. Spec. Dist. Local Laws Code Sec. 1023.002",
        "The district operates and is financed as provided by Section 9, Article IX, Texas Constitution, and by this chapter."),
    "enabling_act_indigent": C(L1023, "Tex. Spec. Dist. Local Laws Code Sec. 1023.114(b)",
        "The district without charge shall provide to a patient who resides in the district the care and treatment that the patient or a relative of the patient who is legally responsible for the patient's support cannot pay."),
    "medicare_hospital_5": C(F48224, "42 CFR 482.24(b)(1)",
        "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years."),
    "medicare_hospital_confidential": C(F48224, "42 CFR 482.24(b)(3)",
        "The hospital must have a procedure for ensuring the confidentiality of patient records."),
    "medicare_cah_6": C(F485638, "42 CFR 485.638(c)",
        "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding."),
    "medicare_cah_release": C(F485638, "42 CFR 485.638(b)(3)",
        "The patient's written consent is required for release of information not required by law."),
    "patient_right_access": C(F48213, "42 CFR 482.13(d)(2)",
        "The patient has the right to access their medical records, including current medical records, upon an oral or written request"),
    "hospital_emergency_plan": C("L2-tx-hsc-ch311-hospital-powers-and-duties", "Tex. Health & Safety Code Sec. 311.025(c)",
        "A hospital to which this section applies shall submit to the commission a written summary of the part of the hospital's emergency operations plan that addresses diversions from the hospital's emergency department"),

    # Final and proposed federal rules
    "access_2026_15d": C(F2026, "45 CFR 164.524(b)(2)(i) (as amended, compliance 2027-07-19)",
        "no later than 15 calendar days after receipt of a request"),
    "mfa_proposed": C(FNPRM, "Proposed 45 CFR 164.308(a)(10)(ii)(C)",
        "we propose to require a regulated entity to establish and implement written policies and procedures for verifying the identities of users and technology assets before accessing"),
    "vacated_attestation": C(FVACATED, "45 CFR 164.509 (vacated by Purl v. HHS)",
        "the Department is finalizing the proposed attestation requirement, with modification, as described below."),
}


# --------------------------------------------------------------------------------------
# Policy types
# --------------------------------------------------------------------------------------
POLICY_TYPES = [
    ("privacy_manual", "HIPAA privacy policies and procedures (privacy manual)", [
        r"privacy\s+(polic|manual|official|officer)", r"minimum\s+necessary",
        r"notice\s+of\s+privacy\s+practices", r"protected\s+health\s+information",
        r"\bPHI\b", r"use\s+and\s+disclosure", r"patient\s+rights"]),
    ("baa", "business associate agreement", [
        r"business\s+associate", r"\bBAA\b", r"satisfactory\s+assurance", r"subcontractor"]),
    ("workforce_sanctions", "workforce sanctions policy", [
        r"sanction", r"workforce\s+(member|sanction)", r"disciplinary\s+action", r"corrective\s+action"]),
    ("user_auth", "user identification and authentication policy", [
        r"unique\s+user", r"authenticat", r"multi[-\s]factor", r"\bMFA\b", r"password",
        r"log[-\s]?in", r"access\s+control"]),
    ("audit", "audit logging and review policy", [
        r"audit\s+(log|trail|control)", r"event\s+log", r"system\s+log", r"log\s+review",
        r"integrity\s+of\s+the\s+audit"]),
    ("workstation", "workstation and device use policy", [
        r"workstation", r"\bdevice\b", r"laptop", r"mobile\s+device", r"\bUSB\b",
        r"removable\s+media", r"electronic\s+media"]),
    ("breach", "breach notification policy", [
        r"\bbreach\b", r"notif", r"unsecured\s+protected\s+health\s+information", r"attorney\s+general"]),
    ("incident_response", "security incident response policy", [
        r"security\s+incident", r"incident\s+response", r"response\s+team", r"containment",
        r"cybersecurity\s+incident"]),
    ("backup", "data backup policy", [
        r"\bbackup", r"retrievable", r"restore", r"recovery\s+point"]),
    ("contingency", "contingency planning (disaster recovery / emergency mode) policy", [
        r"contingency", r"disaster\s+recovery", r"emergency\s+mode", r"business\s+continuity",
        r"\bCOOP\b", r"recovery\s+time\s+objective"]),
    ("access_records", "patient access to health records and medical records retention / destruction policy", [
        r"right\s+of\s+access", r"patient\s+access", r"designated\s+record\s+set", r"retention",
        r"destroy", r"destruction", r"release\s+of\s+information", r"medical\s+records",
        r"record\s+retention"]),
]

ALWAYS_IDS = {"record-retention", "records-management", "litigation-hold", "pia-handling"}


def R(ident, topic, types, patterns, cites, gap_severity, why, rec, needs_attorney=False):
    return {"id": ident, "topic": topic, "types": types, "patterns": patterns,
            "cites": cites, "gap_severity": gap_severity, "why": why, "rec": rec,
            "needs_attorney": needs_attorney}


# --------------------------------------------------------------------------------------
# Requirements (topic, detecting patterns, verbatim citations)
# --------------------------------------------------------------------------------------
REQUIREMENTS = [
    # privacy manual
    R("privacy-official", "designation of a privacy official", {"privacy_manual"},
      [r"privacy\s+(official|officer)", r"designated\s+privacy"],
      [Q["privacy_official"]], "medium",
      "HIPAA requires a named privacy official responsible for developing and implementing privacy policies.",
      "Name the privacy official and contact office, and document the delegation in writing."),
    R("privacy-training", "workforce privacy and security training", {"privacy_manual", "user_auth", "workstation"},
      [r"\btrain(ing|ed)?\b[^.\n]{0,80}(privacy|protected health information|HIPAA|security)",
       r"(privacy|HIPAA|security)\s+training"],
      [Q["training"], Q["training_90_tx"]], "medium",
      "HIPAA requires workforce training, and Texas requires new employees to be trained by the 90th day after hire.",
      "State the initial and refresher intervals, the content, and how attendance is documented."),
    R("npp", "notice of privacy practices", {"privacy_manual"},
      [r"notice\s+of\s+privacy\s+practices", r"\bNPP\b"],
      [Q["npp_header"]], "high",
      "The notice must contain the required statements in plain language.",
      "Keep the current NPP on the website, provide paper copies, and document the version in effect."),
    R("minimum-necessary", "minimum necessary standard", {"privacy_manual"},
      [r"minimum\s+necessary"],
      [Q["minimum_necessary"]], "high",
      "PHI use and disclosure must be limited to the minimum necessary except where the rule excludes the standard.",
      "Describe role-based access and the review of routine and non-routine disclosures."),
    R("patient-restriction", "patient requests to restrict uses and disclosures", {"privacy_manual", "access_records"},
      [r"request[^.\n]{0,40}restriction", r"\brestriction"],
      [Q["restriction_right"], Q["part2_restriction"]], "medium",
      "Patients may request restrictions, and certain health-plan restrictions must be honored.",
      "Describe how requests are evaluated, the mandatory paid-in-full restriction, and documentation."),
    R("accounting-disclosures", "accounting of disclosures", {"privacy_manual", "access_records"},
      [r"accounting\s+of\s+disclosures", r"\baccounting\b"],
      [Q["accounting_hipaa"], Q["part2_accounting"]], "medium",
      "Patients have an accounting right under both HIPAA and Part 2.",
      "State the request channel, the look-back periods, and the first-free-request rule."),
    R("sud-consent", "substance use disorder consent requirements", {"privacy_manual", "baa"},
      [r"42\s*CFR\s*(part\s*)?2\b", r"substance\s+use", r"\bSUD\b", r"part\s+2\s+consent"],
      [Q["part2_consent"], Q["part2_confidentiality"]], "high",
      "Part 2 records generally require written consent meeting specific elements.",
      "Use a Part 2-compliant consent, separate from a HIPAA authorization where required.", True),
    R("sud-patient-notice", "Part 2 patient notice", {"privacy_manual"},
      [r"notice\s+of\s+privacy", r"patient\s+notice", r"part\s+2"],
      [Q["part2_patient_notice"]], "medium",
      "A Part 2 program must give patients notice of federal confidentiality protection.",
      "Adopt a Part 2 patient notice and post it without identifying patients."),
    R("sud-redisclosure", "Part 2 redisclosure notice", {"baa", "breach"},
      [r"redisclos", r"prohibit[^.\n]{0,40}unauthorized", r"42\s*CFR\s*part\s*2"],
      [Q["part2_redisclosure_notice"]], "medium",
      "Recipients must be told that Part 2 prohibits unauthorized use or disclosure.",
      "Attach the Part 2 notice to every disclosure made with consent."),
    R("mental-health", "mental health record confidentiality", {"privacy_manual", "access_records"},
      [r"mental\s+health", r"psychiatric"],
      [Q["mh_confidential"], Q["mh_access_15"]], "medium",
      "Mental health records are confidential and access must be provided within 15 days.",
      "Separate mental-health records from general records and apply the access and denial rules."),
    R("ehr-us-storage", "U.S. storage and access limits for electronic health records", {"privacy_manual", "access_records"},
      [r"United\s+States", r"cloud", r"data\s+center"],
      [Q["ehr_us_storage"], Q["ehr_safeguards"], Q["ehr_access_limit"]], "medium",
      "Texas requires electronic health records to be maintained in the United States and limits access to those with a need to know.",
      "Inventory every cloud or third-party host, confirm U.S. storage, and document role-based access."),
    R("ai-notice", "artificial intelligence notice and disclosure", {"privacy_manual"},
      [r"artificial\s+intelligence", r"\bAI\b"],
      [Q["ai_local_notice"], Q["ai_consent_statement"], Q["ai_diagnostic_disclosure"]], "medium",
      "Local governments using public-facing or consequential AI must post a standard notice, and practitioners must disclose diagnostic AI use.",
      "Adopt an AI inventory, a notice template, and a human-review requirement.", True),
    R("electronic-disclosure-auth", "authorization for electronic disclosure", {"privacy_manual"},
      [r"authorization[^.\n]{0,50}electronic", r"electronic\s+disclosure"],
      [Q["tx_electronic_auth"]], "medium",
      "Texas requires separate authorization for electronic disclosures except for treatment, payment, operations, or as required by law.",
      "Describe the authorization form, the exceptions, and how authorizations are tracked."),
    R("pia-handling", "Public Information Act handling of health information", {"privacy_manual", "access_records"},
      [r"public\s+information", r"\bPIA\b", r"open\s+records"],
      [Q["pia_phi_not_public"], Q["pia_preserve"]], "medium",
      "PHI is not public information, and records must be preserved while requests are pending.",
      "Name the public information officer, the response process, and the preservation duty."),

    # business associate agreements
    R("baa-written", "written business associate agreement", {"baa"},
      [r"business\s+associate\s+agreement", r"\bBAA\b", r"satisfactory\s+assurance"],
      [Q["baa_written"], Q["baa_safeguards"]], "high",
      "A written contract is required before a business associate handles PHI or ePHI.",
      "Use a current template that addresses all Privacy and Security Rule elements."),
    R("baa-incident", "business associate incident reporting", {"baa"},
      [r"report[^.\n]{0,60}(incident|breach)", r"security\s+incident"],
      [Q["baa_incident"]], "high",
      "The BAA must require the business associate to report impermissible uses and breaches.",
      "Require a short notice period, a written incident report, and cooperation with notifications."),
    R("baa-subcontractor", "subcontractor flow-down", {"baa"},
      [r"subcontractor", r"downstream", r"flow[-\s]?down"],
      [Q["baa_subcontractor"]], "high",
      "Subcontractors that handle PHI must agree to the same restrictions.",
      "Require prior written approval of subcontractors and flow-down agreements."),

    # workforce sanctions
    R("sanctions", "workforce sanctions", {"workforce_sanctions"},
      [r"\bsanction", r"disciplinary\s+(action|policy|process)", r"corrective\s+action"],
      [Q["sanction_security"], Q["sanction_privacy"]], "high",
      "Both the Security Rule and the Privacy Rule require appropriate sanctions for workforce noncompliance.",
      "Define the sanction ladder, who imposes it, and how each sanction is documented."),

    # user identification and authentication
    R("unique-user", "unique user identification", {"user_auth"},
      [r"unique\s+(user\s+)?(id|identifier|identification)", r"user\s+(account|id)[^.\n]{0,50}unique",
       r"individual\s+user\s+(account|id)"],
      [Q["unique_user"]], "high",
      "Unique identifiers are the basis for attributing activity to a user.",
      "Require unique accounts, prohibit shared logins, and say how identifiers are assigned and retired."),
    R("authentication", "authentication and credential management", {"user_auth"},
      [r"authenticat", r"multi[-\s]factor", r"\bMFA\b", r"password"],
      [Q["authenticate"], Q["password_mgmt"]], "high",
      "Authentication procedures must verify that the person seeking access is the one claimed.",
      "Describe credential issuance, password or MFA rules, and re-verification for high-risk access."),
    R("access-termination", "termination of workforce access", {"user_auth", "workforce_sanctions"},
      [r"terminat[^.\n]{0,50}access", r"access[^.\n]{0,50}(revok|deactivat|terminat)",
       r"(separation|offboarding)[^.\n]{0,50}(access|account)"],
      [Q["terminate_access"]], "high",
      "Access must end when employment or the arrangement ends.",
      "Set a maximum deactivation time, identify who performs it, and require a checklist."),
    R("auto-logoff", "automatic logoff", {"user_auth", "workstation"},
      [r"auto(?:matic)?[-\s]?log\s*off", r"session\s+timeout", r"inactiv"],
      [Q["auto_logoff"]], "medium",
      "Addressable safeguards still require a documented decision and an equivalent measure if not adopted.",
      "Set a maximum inactivity interval by workstation class and describe how it is enforced."),
    R("emergency-access", "emergency access to ePHI", {"user_auth", "contingency"},
      [r"emergency\s+access", r"break[-\s]?glass", r"downtime\s+access"],
      [Q["emergency_access"]], "medium",
      "Emergency access must be planned before an outage.",
      "Describe break-glass accounts, approval, logging, and post-emergency review."),

    # audit logging
    R("audit-controls", "audit controls and logging", {"audit"},
      [r"audit\s+(log|trail|control)", r"event\s+log", r"system\s+log", r"security\s+log"],
      [Q["audit_controls"]], "high",
      "Audit controls must record and examine activity in systems that contain or use ePHI.",
      "List the systems and events logged, the retention period, and who can change or disable logging."),
    R("log-review", "review of audit logs and system activity", {"audit"},
      [r"review[^.\n]{0,60}(log|audit)", r"(log|audit)[^.\n]{0,60}review", r"monitor[^.\n]{0,60}(log|access)"],
      [Q["log_review"], Q["gr_audit_trail"]], "high",
      "Logs are only useful if they are reviewed, and TSLAC schedules audit-trail records separately.",
      "Set review frequency by log type and require documented follow-up of anomalies."),
    R("documentation-retention", "retention of HIPAA documentation", {"privacy_manual", "audit"},
      [r"retain[^.\n]{0,80}(six|6)\s*years", r"retention[^.\n]{0,80}(six|6)\s*years"],
      [Q["doc_retention_security"], Q["doc_retention_privacy"]], "medium",
      "HIPAA policies, actions, and assessments must be retained six years.",
      "State a six-year or longer retention period for HIPAA documentation and where it is stored."),

    # workstation and device
    R("workstation-use", "workstation use and security", {"workstation"},
      [r"workstation", r"physical\s+attributes", r"screen\s+(lock|privacy)", r"clean\s+(desk|screen)"],
      [Q["workstation_use"], Q["workstation_security"]], "medium",
      "Workstation use and security must be governed by written policies and physical safeguards.",
      "Cover on-site, mobile, and remote workstations and the physical surroundings of each class."),
    R("device-media", "device and media disposal and reuse", {"workstation"},
      [r"dispos", r"media\s+(re-?use|sanitiz)", r"(destroy|wipe|degauss)[^.\n]{0,50}(device|media)",
       r"removable\s+media"],
      [Q["device_disposal"], Q["media_reuse"]], "medium",
      "Disposal and reuse of devices and media must remove ePHI.",
      "Prescribe sanitization standards, certificates of destruction, and asset tracking."),

    # breach notification
    R("breach-individuals", "breach notification to individuals", {"breach"},
      [r"notif[^.\n]{0,80}individual", r"notice[^.\n]{0,80}(individual|patient)",
       r"breach[^.\n]{0,80}(notice|notif)"],
      [Q["breach_individuals_60"], Q["tx_breach_60"]], "high",
      "Notice to affected individuals is capped at 60 calendar days after discovery under both HIPAA and Texas law.",
      "State the 60-day outer limit, the shorter internal deadline, and who decides that a breach occurred."),
    R("breach-media", "breach notification to the media", {"breach"},
      [r"media\s+outlet", r"prominent\s+media", r"500\s+(or\s+more\s+)?(residents|individuals)"],
      [Q["breach_media_500"]], "medium",
      "Media notice is required for breaches affecting more than 500 residents of a State or jurisdiction.",
      "Assign responsibility and describe how the 500-resident count is made."),
    R("breach-secretary", "breach notification to the Secretary", {"breach"},
      [r"\bsecretary\b", r"\bOCR\b", r"Department of Health and Human Services", r"\bHHS\b"],
      [Q["breach_secretary_log"]], "medium",
      "Breaches involving fewer than 500 individuals must be logged and reported annually.",
      "Describe the log, the annual submission, and who owns it."),
    R("ba-breach-notice", "business associate breach notice", {"breach", "baa"},
      [r"business\s+associate[^.\n]{0,80}(notif|report)", r"notif[^.\n]{0,80}covered\s+entity"],
      [Q["ba_breach_60"]], "high",
      "A business associate must notify the covered entity within 60 days of discovery.",
      "Require prompt notice, a shorter contractual deadline, and the information the district needs to notify."),
    R("tx-ag-breach", "breach notification to the Texas Attorney General", {"breach"},
      [r"attorney\s+general"],
      [Q["tx_ag_30"]], "medium",
      "Texas requires notice to the Attorney General at 250 or more affected residents.",
      "Set the threshold at 250 and name the person responsible for the electronic submission."),

    # incident response
    R("incident-response", "security incident response", {"incident_response"},
      [r"security\s+incident", r"incident\s+response", r"response\s+team", r"containment", r"root\s+cause"],
      [Q["incident_response"]], "high",
      "Security incidents must be identified, responded to, mitigated, and documented.",
      "Define incident levels, responders, containment steps, evidence handling, and a post-incident review."),
    R("cyber-command", "Texas Cyber Command incident reporting", {"incident_response", "breach"},
      [r"texas\s+cyber\s+command", r"\b48\s*hours?\b"],
      [Q["cyber_local_gov"], Q["cyber_48h"]], "medium",
      "Local governments must notify the Texas Cyber Command within 48 hours of discovering a cybersecurity incident.",
      "Add the 48-hour notification, the 10-business-day closure report, and a named owner."),

    # backup and contingency
    R("backup", "data backup", {"backup"},
      [r"\bbackup", r"retrievable", r"restore"],
      [Q["backup_plan"]], "high",
      "A retrievable exact copy of ePHI is required.",
      "State backup frequency, scope, encryption, retention, and restore verification."),
    R("disaster-recovery", "disaster recovery", {"contingency"},
      [r"disaster\s+recovery", r"restore[^.\n]{0,50}(data|system)", r"\bRTO\b", r"recovery\s+time"],
      [Q["disaster_recovery"]], "high",
      "Procedures to restore lost data are required.",
      "Define recovery time and recovery point objectives and who may declare recovery."),
    R("emergency-mode", "emergency mode operations", {"contingency"},
      [r"emergency\s+mode", r"continuity\s+of\s+operations", r"\bCOOP\b", r"business\s+continuity"],
      [Q["emergency_mode"]], "high",
      "Critical business processes must continue while protecting ePHI in emergency mode.",
      "Describe emergency-mode staffing, systems, and degraded safeguards."),
    R("contingency-testing", "testing and revision of contingency plans", {"contingency"},
      [r"test[^.\n]{0,50}(contingency|disaster|backup|plan)", r"tabletop", r"\bdrill\b", r"exercise"],
      [Q["contingency_test"]], "medium",
      "Contingency plans must be tested and revised.",
      "Set a test cadence, scenarios, success criteria, and a revision process."),

    # access and records retention
    R("patient-access", "individual right of access", {"access_records"},
      [r"right\s+of\s+access", r"request[^.\n]{0,40}(access|records)", r"inspect[^.\n]{0,30}copy",
       r"patient\s+access", r"designated\s+record\s+set"],
      [Q["access_30_fed"], Q["tx_access_15_bd"], Q["tx_hospital_access_15"],
       Q["mh_access_15"], Q["physician_15_bd"]], "high",
      "HIPAA allows 30 days, while Texas provisions require action in 15 days or 15 business days for many records.",
      "State the shortest applicable Texas deadline by record type and how requests are logged and tracked.", True),
    R("access-fees", "fees for copies of records", {"access_records"},
      [r"\bfee\b", r"cost[-\s]based", r"charge[^.\n]{0,40}(copy|record)"],
      [Q["access_fee_fed"], Q["tx_hospital_fee"]], "medium",
      "Fees must be reasonable and cost-based, and Texas hospital fees have a capped schedule.",
      "Publish the fee schedule and prohibit fees for inspection or electronic access."),
    R("access-denial-review", "denial of access and review", {"access_records"},
      [r"den(?:y|ial)", r"review[^.\n]{0,40}denial", r"reviewing\s+official"],
      [Q["access_denial_review"]], "medium",
      "Reviewable denials must be reviewed by a licensed professional who did not make the original decision.",
      "Describe the grounds for denial, the written denial, and the review path."),
    R("record-retention", "medical record retention and destruction", {"access_records"},
      [r"retention", r"retain", r"destroy", r"dispos"],
      [Q["tx_hospital_retention"], Q["medicare_hospital_5"], Q["medicare_cah_6"],
       Q["tmb_retention_7"], Q["tslac_no_disposal"]], "high",
      "Texas hospital records must be kept 10 years (longer for minors), while Medicare sets 5- or 6-year minimums and the TMB rule sets 7 years for physician records.",
      "Adopt the longest applicable period by record type and suspend destruction during any request, claim, or litigation.", True),
    R("records-management", "records management program and schedules", {"access_records"},
      [r"records\s+management", r"records\s+retention\s+schedule", r"TSLAC"],
      [Q["records_mgmt_program"], Q["tslac_medium"]], "medium",
      "A local government must maintain a records management program and follow TSLAC retention schedules.",
      "Reference the district's records control schedule and the TSLAC schedules in the policy."),
    R("litigation-hold", "litigation and public-information hold", {"access_records"},
      [r"litigation\s+hold", r"preserv", r"public\s+information\s+request"],
      [Q["tslac_litigation"], Q["retention_floor"]], "medium",
      "Records may not be destroyed while litigation, a claim, a PIA request, an audit, or an administrative review is pending.",
      "Require a hold notice, an acknowledgement, and a documented release."),
    R("consumer-access-posting", "posted consumer access instructions", {"access_records"},
      [r"website[^.\n]{0,50}(instruction|access)", r"post[^.\n]{0,50}(instruction|notice)"],
      [Q["tx_consumer_post"]], "medium",
      "Covered entities must post detailed instructions for requesting records, contacting the licensing authority, and filing a complaint.",
      "Add the website and facility posting requirement with the contact information."),
]


# --------------------------------------------------------------------------------------
# Applicable rules
# --------------------------------------------------------------------------------------
def AR(law, layer, applies, status, why, citation, types=None):
    return {"law": law, "layer": layer, "applies": applies, "status": status,
            "why": why, "citation": citation, "types": types}


APPLICABLE_RULES = [
    AR("HIPAA Privacy Rule (45 CFR Part 164, subpart E)", "federal", "yes", "in_force",
       "The district's hospital and clinic are covered health care providers that transmit health information electronically in covered transactions.",
       Q["tx_covered_entity"]),
    AR("HIPAA Security Rule (45 CFR Part 164, subpart C)", "federal", "yes", "in_force",
       "The district creates, receives, maintains, and transmits ePHI and must apply administrative, physical, and technical safeguards.",
       Q["covered_entity_provider"]),
    AR("HIPAA Breach Notification Rule (45 CFR Part 164, subpart D)", "federal", "yes", "in_force",
       "Any breach of unsecured PHI triggers individual, Secretary, and sometimes media notice.",
       Q["breach_individuals_60"]),
    AR("HIPAA right of access (2026 final rule amendments)", "federal", "yes", "final_not_yet_effective",
       "The 2026 final rule shortens the access deadline to 15 calendar days, but it is effective 2027-01-19 with compliance 2027-07-19; the 30-day rule remains in force until then.",
       Q["access_2026_15d"], {"access_records"}),
    AR("HIPAA Security Rule NPRM (multi-factor authentication and related proposals)", "federal", "unclear", "proposed",
       "MFA and several new specifications appear only in a proposed rule; they are not current law and must not be treated as binding requirements.",
       Q["mfa_proposed"], {"user_auth"}),
    AR("42 CFR Part 2 (substance use disorder records)", "federal", "unclear", "in_force",
       "Whether the district operates a federally assisted part 2 program is fact-specific; if it does, Part 2 applies to those records.",
       Q["part2_program_def"], {"privacy_manual", "baa", "breach"}),
    AR("42 CFR Part 2 2024 final rule compliance date", "federal", "yes", "in_force",
       "Part 2 programs and lawful holders must comply with the 2024 revisions by 2026-02-16.",
       Q["part2_compliance_date"], {"privacy_manual", "baa", "breach"}),
    AR("Medicare Conditions of Participation for hospitals (42 CFR 482.24)", "federal", "yes", "in_force",
       "The district's hospital is subject to Medicare conditions of participation for medical records.",
       Q["medicare_hospital_5"]),
    AR("Medicare Conditions of Participation for critical access hospitals (42 CFR 485.638)", "federal", "yes", "in_force",
       "The district operates a critical access hospital, which has its own clinical-records condition.",
       Q["medicare_cah_6"]),
    AR("Texas Medical Records Privacy Act (Tex. Health & Safety Code ch. 181)", "texas_privacy_ai", "yes", "in_force",
       "The district is a covered entity under chapter 181 because it handles protected health information as a governmental unit and health care provider.",
       Q["tx_covered_entity"]),
    AR("Texas electronic health record requirements (Tex. Health & Safety Code ch. 183)", "texas_privacy_ai", "yes", "in_force",
       "The district is a covered entity under section 181.001; U.S. storage requirements apply to records stored on or after 2026-01-01.",
       Q["ehr_us_storage"], {"privacy_manual", "access_records"}),
    AR("Texas Responsible Artificial Intelligence Governance Act (TRAIGA)", "texas_privacy_ai", "no", "in_force",
       "Hospital districts are expressly excluded from TRAIGA's 'governmental entity' definition; other deployer or developer duties must still be checked.",
       Q["traiga_exclusion"], {"privacy_manual"}),
    AR("Texas AI notice for local governments (Tex. Gov't Code Sec. 2054.711)", "texas_privacy_ai", "yes", "in_force",
       "The district is a 'local government' because the definition includes special districts, so the AI notice duty applies even though TRAIGA excludes it.",
       Q["ai_local_notice"], {"privacy_manual"}),
    AR("Texas Cyber Command incident reporting (Tex. Gov't Code ch. 2063)", "texas_local_government", "yes", "in_force",
       "Local governments must report cybersecurity incidents to the Texas Cyber Command within 48 hours.",
       Q["cyber_local_gov"], {"incident_response", "breach"}),
    AR("Texas identity-theft and breach statute (Tex. Bus. & Com. Code ch. 521)", "texas_privacy_ai", "yes", "in_force",
       "Sensitive personal information includes health information, so breach notice duties apply.",
       Q["tx_breach_60"], {"breach"}),
    AR("Texas Public Information Act (Tex. Gov't Code ch. 552)", "texas_local_government", "yes", "in_force",
       "The district is a governmental body and PHI is not public information, but records preservation and request handling duties apply.",
       Q["pia_phi_not_public"]),
    AR("Texas Open Meetings Act (Tex. Gov't Code ch. 551)", "texas_local_government", "yes", "in_force",
       "The district's governing board is the governing board of a special district created by law.",
       Q["open_meetings_special_district"]),
    AR("Local Government Records Act (Tex. Loc. Gov't Code chs. 201, 203)", "texas_local_government", "yes", "in_force",
       "The district is a local government and must maintain a records management program.",
       Q["records_mgmt_program"]),
    AR("TSLAC Local Schedule HR (public health and hospital records)", "texas_local_government", "yes", "in_force",
       "The schedule states mandatory minimum retention periods for public health agencies and public hospitals.",
       Q["tslac_no_disposal"]),
    AR("Hospital district enabling act (Eastland Memorial Hospital District, Tex. Spec. Dist. Local Laws Code ch. 1023)", "enabling_act", "yes", "in_force",
       "The district's powers and duties are set by its enabling act as well as the Texas Constitution.",
       Q["enabling_act"]),
    AR("Tex. Health & Safety Code ch. 281 (hospital districts in counties of at least 190,000)", "texas_local_government", "no", "in_force",
       "Chapter 281 applies by its terms only to counties with at least 190,000 inhabitants; the district's county must be checked for that threshold.",
       Q["ch281_population"]),
    AR("Tex. Health & Safety Code ch. 282 (hospital districts in counties of 75,000 or less)", "texas_local_government", "unclear", "in_force",
       "Chapter 282 may apply if the county has 75,000 or fewer residents and the enabling conditions are met; verify with the district's enabling act.",
       Q["ch282_population"]),
    AR("Texas hospital licensing law (Tex. Health & Safety Code ch. 241)", "texas_local_government", "yes", "in_force",
       "The district operates a licensed hospital and must comply with hospital licensing requirements for records.",
       Q["tx_hospital_retention"]),
    AR("Texas mental health records (Tex. Health & Safety Code ch. 611)", "texas_local_government", "unclear", "in_force",
       "The chapter applies to records of mental health services, which the district may provide through its hospital or clinic.",
       Q["mh_confidential"]),
    AR("Physician-patient communication (Tex. Occ. Code ch. 159)", "texas_local_government", "yes", "in_force",
       "Physicians providing care at the district's facilities are subject to the physician-patient confidentiality chapter.",
       Q["physician_confidential"]),
]


# --------------------------------------------------------------------------------------
# Attorney-review items
# --------------------------------------------------------------------------------------
def AT(issue, why, cites):
    fed, tx = split_cites(cites)
    return {"issue": issue, "why": why, "citations": fed + tx}


def attorney_review_items():
    return [
        AT("Whether 42 CFR Part 2 applies to the district's SUD services",
           "Part 2 applies only to a federally assisted 'part 2 program'. Whether the district's SUD unit holds itself out as providing SUD diagnosis, treatment, or referral is fact-specific, and the answer determines consent, breach, and redisclosure duties.",
           [Q["part2_program_def"], Q["part2_federal_assistance"]]),
        AT("Hybrid entity status and health care component designation",
           "A hospital district may be a hybrid entity. If it designates health care components, Security and Privacy Rule duties apply only to those components for most provisions, and the designation must be documented.",
           [Q["hybrid_entity"]]),
        AT("Multi-factor authentication is proposed, not required, under current law",
           "The Security Rule NPRM proposes MFA and other new specifications. It is a proposed rule only; the policy should not present it as a current legal mandate, but adopting MFA is good practice.",
           [Q["mfa_proposed"]]),
        AT("The 15-day HIPAA access deadline is not yet effective",
           "The 2026 final rule shortens the access deadline to 15 calendar days effective 2027-01-19 with compliance by 2027-07-19. Until then the 30-day rule governs, while Texas already imposes 15-day or 15-business-day deadlines.",
           [Q["access_2026_15d"], Q["access_30_fed"], Q["tx_access_15_bd"]]),
        AT("The reproductive-health attestation requirement was vacated",
           "A federal court vacated the 2024 reproductive-health privacy rule except the Part 2 notice-of-privacy-practices changes. Policies should not build on 45 CFR 164.509 as if it were current law.",
           [Q["vacated_attestation"]]),
        AT("TRAIGA's hospital-district exclusion and other AI duties",
           "TRAIGA excludes hospital districts from 'governmental entity', but the district may still act as a deployer or developer under other TRAIGA provisions, and Tex. Gov't Code Sec. 2054.711 applies to local governments including special districts.",
           [Q["traiga_exclusion"], Q["ai_local_notice"]]),
        AR("Which hospital-district chapter governs", "", "", "", "", Q["ch281_population"]),
        AT("Medical peer review records and closed meetings",
           "Medical committee records are confidential and may be received in a closed meeting. The district's policy should separate peer-review records from routine business records.",
           [Q["peer_review_confidential"], Q["open_meetings_hd"]]),
        AT("Which retention period controls a particular medical record",
           "Texas requires hospital records to be kept at least 10 years, Medicare requires 5 or 6 years, and the Texas Medical Board requires 7 years for physician records. The longest applicable period should control.",
           [Q["tx_hospital_retention"], Q["medicare_hospital_5"], Q["medicare_cah_6"], Q["tmb_retention_7"]]),
        AT("Separate Part 2 consent for use in legal proceedings",
           "Part 2 requires consent for use or disclosure in a legal proceeding to be separate from consent for any other purpose; a combined form may be invalid.",
           [Q["part2_legal_consent_separate"]]),
        AT("AI use in diagnosis and the required human review",
           "Texas permits AI for diagnostic purposes only if the practitioner acts within scope, the use is not otherwise prohibited, and the practitioner reviews the output under Texas Medical Board standards, with disclosure to the patient.",
           [Q["ai_diagnostic_disclosure"], Q["ai_consent_statement"]]),
        AT("Whether the district is a covered entity and which covered functions it performs",
           "Covered-entity status depends on transmitting health information electronically in covered transactions. A hospital district may perform multiple covered functions and must apply the rules accordingly.",
           [Q["covered_entity_provider"], Q["tx_covered_entity"]]),
    ]


NOT_IN_CORPUS = [
    "The full text of 28 CFR Part 35 (ADA title II) and the compliance-date extension in the 2026 IFR.",
    "The text of Purl v. HHS (N.D. Tex. 2025), the decision vacating the reproductive-health attestation rule; only the rule's own status note is in the corpus.",
    "Texas Government Code Sec. 552.301 and the Public Information Act's ten-business-day response process; only Sec. 552.002 and 552.004 preservation duties are in the corpus.",
    "The actual population of the district's county, which determines whether Health & Safety Code chs. 281 or 282 apply.",
    "The complete text of the district's enabling act beyond the excerpts in the corpus.",
    "Whether the district operates a federally assisted substance use disorder 'part 2 program' and whether it has a qualified service organization agreement.",
    "Texas Rules of Evidence and Rules of Civil Procedure on discovery of health records.",
    "The full text of TRAIGA Sec. 552.051; the excerpt in the corpus contains only definitions and construction provisions.",
    "The complete TSLAC Local Schedule HR retention table for hospital medical records (the corpus excerpt shows HR4800-04 and its remarks, but the table formatting is not fully machine-stable).",
    "Whether the district is a 'hybrid entity' under 45 CFR 164.105 and which of its components are health care components.",
    "Medicare Conditions of Participation for Rural Health Clinics and other provider types not included in the corpus.",
    "Any court decision interpreting the interaction between 42 CFR Part 2 and Texas hospital records law.",
    "The text of the district's records control schedule and its records management ordinance or order.",
]


# --------------------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------------------
WORD_RE = re.compile(r"\S+")
SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")


def limit_words(s, n=120):
    words = s.split()
    return s if len(words) <= n else " ".join(words[:n])


def line_bounds(text, pos):
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    return start, (len(text) if end == -1 else end)


def verbatim_quote(text, pos, max_words=40):
    """Return a verbatim substring around pos, never more than max_words words."""
    if not text:
        return ""
    pos = max(0, min(pos, len(text) - 1))
    start, end = line_bounds(text, pos)
    line = text[start:end]
    words = list(WORD_RE.finditer(line))
    if not words:
        words = list(WORD_RE.finditer(text))
        if not words:
            return ""
        return text[words[0].start():words[min(max_words, len(words)) - 1].end()]
    if len(words) <= max_words:
        return line.strip()
    rel = pos - start
    idx = len(words) - 1
    for i, w in enumerate(words):
        if w.end() > rel:
            idx = i
            break
    first = max(0, min(idx - 5, len(words) - max_words))
    return line[words[first].start():words[first + max_words - 1].end()]


def detect_types(text):
    scores = {}
    head = text[:2500]
    for key, _label, patterns in POLICY_TYPES:
        score = 0
        for pat in patterns:
            n_head = len(re.findall(pat, head, re.IGNORECASE))
            n_all = len(re.findall(pat, text, re.IGNORECASE))
            score += 3 * min(n_head, 2) + min(max(n_all - n_head, 0), 3)
        scores[key] = score
    active = [k for k, _l, _p in POLICY_TYPES if scores[k] >= 4]
    if not active:
        order = [k for k, _l, _p in POLICY_TYPES]
        best = max(order, key=lambda k: (scores[k], -order.index(k)))
        if scores[best] >= 2:
            active = [best]
    return active, scores


def type_quote(text, active_types):
    for key, _label, patterns in POLICY_TYPES:
        if key in active_types:
            for pat in patterns:
                m = re.search(pat, text, re.IGNORECASE)
                if m:
                    return verbatim_quote(text, m.start())
    return verbatim_quote(text, 0)


def first_match(text, patterns):
    best = None
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m and (best is None or m.start() < best.start()):
            best = m
    return best


def iter_sentences(text):
    for m in SENTENCE_RE.finditer(text):
        if m.group(0).strip():
            yield m.start(), m.group(0)


# --------------------------------------------------------------------------------------
# Findings
# --------------------------------------------------------------------------------------
def make_finding(req, matched, text, active_types):
    if matched:
        f = {"topic": req["topic"],
             "plan_quote": verbatim_quote(text, matched.start()),
             "category": "consistent", "severity": "none",
             "analysis": limit_words(
                 "The policy addresses %s. %s The document contains language consistent with the requirement, so it is reported as consistent. Confirm that the policy states who acts, how often, and how the action is documented, because a general statement alone does not establish operational compliance."
                 % (req["topic"], req["why"])),
             "recommended_action":
                 "Keep the provision and add measurable steps, an owner, and a review interval so the practice can be evidenced.",
             "needs_attorney": req["needs_attorney"]}
    else:
        f = {"topic": req["topic"],
             "plan_quote": type_quote(text, active_types),
             "category": "gap", "severity": req["gap_severity"],
             "analysis": limit_words(
                 "No language addressing %s was found. %s The cited authority applies to the policy types identified. A missing written procedure leaves the practice undocumented and hard to evidence in an audit, complaint investigation, or enforcement action."
                 % (req["topic"], req["why"])),
             "recommended_action": req["rec"],
             "needs_attorney": req["needs_attorney"]}
    f["federal_citations"], f["texas_citations"] = split_cites(req["cites"])
    return f


def special(topic, pos, text, category, severity, analysis, cites, rec, covers, needs_attorney=False):
    fed, tx = split_cites(cites)
    return {"topic": topic, "plan_quote": verbatim_quote(text, pos), "category": category,
            "severity": severity, "analysis": limit_words(analysis),
            "federal_citations": fed, "texas_citations": tx,
            "recommended_action": rec, "needs_attorney": needs_attorney,
            "_covers": covers}


def build_specials(text, active_types):
    active = set(active_types)
    out = []

    if "breach" in active:
        for pos, s in iter_sentences(text):
            if (re.search(r"(?i)breach|notif", s)
                    and re.search(r"\b(90|120|180)\b\s*(?:calendar\s*)?days?", s)
                    and re.search(r"(?i)individual|patient|affected|media|secretary|attorney general|notice", s)):
                out.append(special(
                    "breach notification deadline longer than the 60-day maximum", pos, text,
                    "conflict", "high",
                    "The document appears to allow more than 60 calendar days for breach notice. HIPAA requires notice to individuals without unreasonable delay and no later than 60 days after discovery, and Texas Business & Commerce Code Sec. 521.053(b) also caps notice at 60 days. An internal deadline longer than the statutory maximum is a facial conflict even if actual practice is faster.",
                    [Q["breach_individuals_60"], Q["tx_breach_60"], Q["ba_breach_60"]],
                    "Replace the outer deadline with 60 days or less, set an earlier internal target, and require escalation when the target is missed.",
                    {"breach-individuals"}))
                break

    if "access_records" in active:
        for pos, s in iter_sentences(text):
            if (re.search(r"(?i)\baccess\b|inspect|copy", s)
                    and re.search(r"\b30\b\s*(?:calendar\s*)?days", s)):
                out.append(special(
                    "access response period longer than the Texas 15-day standard", pos, text,
                    "texas_stricter", "medium",
                    "The policy uses a 30-day period for access. HIPAA currently allows 30 days (soon 15 calendar days), but Texas requires action within 15 days for hospital records, 15 business days for electronic health records and physician records, and 15 days for mental-health records. A 30-day standard would miss the Texas deadlines.",
                    [Q["access_30_fed"], Q["tx_access_15_bd"], Q["tx_hospital_access_15"]],
                    "Adopt the shortest applicable Texas deadline by record type and track requests against it.",
                    {"patient-access"}))
                break

        for pos, s in iter_sentences(text):
            if (re.search(r"(?i)medical\s+record|patient\s+record|health\s+record", s)
                    and re.search(r"\b(5|6|7)\s*years?", s)
                    and re.search(r"(?i)destroy|dispos|retain|retention", s)):
                out.append(special(
                    "medical record destruction schedule shorter than Texas requires", pos, text,
                    "conflict", "high",
                    "The policy sets a 5-, 6-, or 7-year period for medical records. Texas Health & Safety Code Sec. 241.103(a) permits a hospital to dispose of records only on or after the 10th anniversary of the last treatment (and later for minors), which is longer than the Medicare and Texas Medical Board minimums. A shorter destruction schedule would violate Texas law.",
                    [Q["tx_hospital_retention"], Q["medicare_hospital_5"], Q["medicare_cah_6"], Q["tmb_retention_7"]],
                    "Set the hospital record period at 10 years or longer (longer for minors) and suspend destruction for any pending request, claim, or litigation.",
                    {"record-retention"}))
                break

    if "breach" in active:
        for pos, s in iter_sentences(text):
            if (re.search(r"(?i)attorney general", s)
                    and re.search(r"\b500\b", s)
                    and re.search(r"(?i)breach", s)):
                out.append(special(
                    "Attorney General notification threshold stated as 500 instead of 250", pos, text,
                    "gap", "medium",
                    "Texas requires notice to the Attorney General when a breach involves at least 250 residents of this state. A policy that mentions only the 500-individual threshold used for media and Secretary notice may omit the 250-to-499 range and cause late or missing reports.",
                    [Q["tx_ag_30"]],
                    "State the 250-resident threshold and name the person responsible for the electronic submission.",
                    {"tx-ag-breach"}))
                break

    if "privacy_manual" in active:
        for pos, s in iter_sentences(text):
            if (re.search(r"(?i)train", s)
                    and re.search(r"(?i)within\s+(?:one|1)\s*year|12\s*months", s)):
                out.append(special(
                    "training window longer than the Texas 90-day requirement", pos, text,
                    "conflict", "medium",
                    "Texas requires a covered entity's new employee to complete privacy training by the 90th day after hire. A policy giving new staff a year or twelve months to train would not meet that deadline, even if annual refresher training is otherwise appropriate.",
                    [Q["training"], Q["training_90_tx"]],
                    "Require initial training within 90 days of hire and keep annual refreshers.",
                    {"privacy-training"}))
                break

    return out


def no_type_finding(text):
    fed, tx = split_cites([Q["hipaa_policies"], Q["tslac_no_disposal"]])
    return {"topic": "policy type could not be determined",
            "plan_quote": verbatim_quote(text, 0),
            "category": "applicability_question", "severity": "low",
            "analysis": "The document does not use the vocabulary of any of the eleven policy types, so type-specific requirements could not be selected. Cross-cutting records, public-information, and retention checks were still run. Counsel should confirm what policy this is and re-run the review against the correct checklist.",
            "federal_citations": fed, "texas_citations": tx,
            "recommended_action": "Identify the policy type in the document header and route it to the correct owner before relying on this output.",
            "needs_attorney": True}


def empty_finding():
    return {"topic": "empty document",
            "plan_quote": "",
            "category": "applicability_question", "severity": "low",
            "analysis": "The input contains no policy text. No requirement can be matched or cited against the document itself, so only the applicability analysis and the general legal framework are reported. Supply the policy text to obtain a cross-walk.",
            "federal_citations": [], "texas_citations": [],
            "recommended_action": "Provide a Markdown or plain-text policy document.",
            "needs_attorney": False}


# --------------------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------------------
ENTITY_ANALYSIS = (
    "The user is a Texas hospital district: a political subdivision and special district created under the Texas Health and Safety Code "
    "and a local enabling act, operating a critical access hospital and a rural health clinic. It is a HIPAA 'covered entity' as a health care "
    "provider that transmits health information electronically in covered transactions (45 CFR 160.103; 164.104), and a 'covered entity' under "
    "Tex. Health & Safety Code Sec. 181.001 because that definition expressly reaches governmental units, health care facilities, clinics, and "
    "providers that handle protected health information. It is a 'local government' for TSLAC and Local Government Records Act purposes and a "
    "'governmental body' under the Public Information Act and Open Meetings Act, since the governing board of a special district created by law is "
    "included. If it operates a federally assisted SUD unit that holds itself out as providing SUD diagnosis, treatment, or referral, that unit is a "
    "'part 2 program' under 42 CFR 2.11 and 2.12. TRAIGA expressly excludes hospital districts from its 'governmental entity' definition, so TRAIGA's "
    "government-entity provisions do not reach it, while Tex. Gov't Code Sec. 2054.711 does, because 'local government' includes special districts. "
    "Health & Safety Code chapters 281 and 282 turn on county population (190,000 or more; 75,000 or less), so which, if either, applies must be "
    "verified against the county's population and the district's enabling act."
)


def build_applicable_rules(active_types):
    out = []
    active = set(active_types)
    for rule in APPLICABLE_RULES:
        if rule["types"] and not (rule["types"] & active):
            continue
        c = clean_cite(rule["citation"])
        if c is None:
            continue
        out.append({"law": rule["law"], "layer": rule["layer"], "applies": rule["applies"],
                    "status": rule["status"], "why": rule["why"], "citation": c})
    return out[:25]


def analyze(text):
    active, _scores = detect_types(text)
    findings = []
    checked = 0

    if not text.strip():
        findings.append(dict(id="F1", **empty_finding()))
    else:
        if not active:
            findings.append(dict(id="F1", **no_type_finding(text)))
        specials = build_specials(text, active)
        covered = set()
        for sp in specials:
            covered |= sp.get("_covers", set())
        for req in REQUIREMENTS:
            applies = req["id"] in ALWAYS_IDS or bool(set(req["types"]) & set(active))
            if not applies or req["id"] in covered:
                continue
            checked += 1
            m = first_match(text, req["patterns"])
            f = make_finding(req, m, text, active)
            findings.append(dict(id="F%d" % (len(findings) + 1), **f))
        for sp in specials:
            sp = dict(sp)
            sp.pop("_covers", None)
            checked += 1
            findings.append(dict(id="F%d" % (len(findings) + 1), **sp))
    findings = findings[:40]

    labels = [label for key, label, _p in POLICY_TYPES if key in active]
    if not text.strip():
        summary = ("The submitted document is empty. No policy text was available to match against the eleven policy types, "
                   "so the findings below are limited to applicability notes. Provide a Markdown or plain-text policy to obtain a substantive cross-walk.")
    else:
        type_sentence = ("Recognized policy type(s): " + "; ".join(labels) + ".") if labels else "No recognized policy type was detected from its vocabulary."
        counts = Counter(f["category"] for f in findings)
        summary = ("The document is %d words of UTF-8 text. %s %d requirements were checked, producing %d findings "
                   "(%d consistent, %d gaps, %d conflicts or stricter-Texas items). The analysis is a document review only and does not verify actual practice."
                   % (len(text.split()), type_sentence, checked, len(findings),
                      counts.get("consistent", 0), counts.get("gap", 0),
                      counts.get("conflict", 0) + counts.get("texas_stricter", 0) + counts.get("overlap", 0)))

    return {"document_summary": summary,
            "entity_type_analysis": ENTITY_ANALYSIS,
            "applicable_rules": build_applicable_rules(active),
            "findings": findings,
            "attorney_review": attorney_review_items(),
            "not_in_corpus": NOT_IN_CORPUS,
            "disclaimer": DISCLAIMER}


def main():
    if len(sys.argv) != 2:
        sys.stderr.write("usage: python3 checker.py POLICY.md\n")
        return 2
    try:
        with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        sys.stderr.write("checker.py: cannot read %s: %s\n" % (sys.argv[1], exc))
        return 2
    sys.stdout.write(json.dumps(analyze(text), ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
