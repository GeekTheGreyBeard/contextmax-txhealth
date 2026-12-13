#!/usr/bin/env python3
"""Offline, corpus-bounded review of one Texas hospital-district policy document."""

import json
import re
import sys


# Literal copy of the supplied SOURCE ID TABLE. No other source ids are valid.
SOURCE_ID_TABLE = """L1-fed-ecfr-16cfr318
L1-fed-ecfr-42cfr2
L1-fed-ecfr-42cfr482.13
L1-fed-ecfr-42cfr482.24
L1-fed-ecfr-42cfr482
L1-fed-ecfr-42cfr485.638
L1-fed-ecfr-42cfr485
L1-fed-ecfr-42cfr489
L1-fed-ecfr-42cfr495
L1-fed-ecfr-45cfr160
L1-fed-ecfr-45cfr162
L1-fed-ecfr-45cfr164
L1-fed-ecfr-45cfr170
L1-fed-ecfr-45cfr171
L1-fed-ecfr-45cfr92
L1-fr-final-2013-01073-hipaa-omnibus-rule
L1-fr-final-2023-28857-hti1
L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth
L1-fr-final-2024-02519-hti1-correction
L1-fr-final-2024-02544-part2-sud-records
L1-fr-final-2024-07758-ada-title-ii-web-accessibility
L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED
L1-fr-final-2024-08711-section-1557-nondiscrimination
L1-fr-final-2024-29163-hti2-tefca
L1-fr-final-2024-29683-hti3-protecting-care-access
L1-fr-final-2025-14681-hti4-extract-fy2026-ipps
L1-fr-final-2026-15833-health-it-standards-extract-fy2027-ipps
L1-fr-final-2026-21943-hti5-onc-deregulatory
L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care
L1-fr-ifr-2026-07663-ada-title-ii-web-compliance-date-extension
L1-fr-ifr-2026-09266-hhs-section-504-web-compliance-date-extension
L1-fr-notice-2026-11015-section-1557-vacatur-notice
L1-fr-proposed-2024-30983-hipaa-security-nprm
L1-fr-proposed-2025-23890-hti2-withdrawal
L1-fr-proposed-2025-23896-hti5-nprm
L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice
L2-tx-bcc-ch541-consumer-data-protection-tdpsa
L2-tx-bcc-ch551-traiga-general-provisions
L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure
L2-tx-bcc-ch553-traiga-regulatory-sandbox
L2-tx-bcc-ch554-traiga-ai-council
L2-tx-bill-hb149-enrolled-traiga
L2-tx-bill-sb1188-enrolled-electronic-health-records
L2-tx-bill-sb815-enrolled-automated-decision-utilization-review
L2-tx-fam-ch32-consent-to-treatment-of-child
L2-tx-gov-ch2054-information-resources-ai-local-government
L2-tx-gov-ch2063-texas-cyber-command
L2-tx-hsc-ch161-public-health-provisions
L2-tx-hsc-ch181-medical-records-privacy
L2-tx-hsc-ch182-electronic-exchange-health-information
L2-tx-hsc-ch183-electronic-health-records-sb1188
L2-tx-hsc-ch241-hospital-licensing
L2-tx-hsc-ch311-hospital-powers-and-duties
L2-tx-hsc-ch313-consent-to-medical-treatment
L2-tx-hsc-ch576-mental-health-patient-rights
L2-tx-hsc-ch611-mental-health-records
L2-tx-hsc-ch81-communicable-diseases
L2-tx-insc-ch1217-standard-prior-authorization-form
L2-tx-insc-ch4201-utilization-review-agents-sb815
L2-tx-oag-2024-pieces-technologies-genai-settlement-press-release
L2-tx-occ-ch111-telemedicine-telehealth
L2-tx-occ-ch159-physician-patient-communication
L2-tx-occ-ch160-medical-peer-review
L2-tx-penal-ch16-interception-of-communications
L2-tx-tac-22-163.1-tmb-medical-records
L2-tx-tac-22-163.2-tmb-medical-record-retention
L2-tx-tdi-bulletin-b-0003-26-use-of-ai
L3-tx-gov-ch2252-contracts-with-governmental-entity
L3-tx-gov-ch551-open-meetings-act
L3-tx-gov-ch552-public-information-act
L3-tx-hsc-ch281-hospital-districts-counties-190k
L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less
L3-tx-hsc-ch285-special-provisions-hospital-districts
L3-tx-hsc-ch286-hospital-districts-created-by-voter-approval
L3-tx-localgov-ch201-records-general
L3-tx-localgov-ch203-records-management-local-govts
L3-tx-localgov-ch205-records-retention-local-govts
L3-tx-localgov-ch262-purchasing-contracting-counties
L3-tx-sdlc-ch1023-eastland-memorial-hospital-district
L3-tx-sdlc-ch1072-runnels-county-hospital-district
L3-tx-sdlc-ch1073-north-runnels-county-hospital-district
L3-tx-tslac-local-schedule-gr-records-common-to-all
L3-tx-tslac-local-schedule-hr-public-health-hospitals"""
VALID_SOURCE_IDS = set(SOURCE_ID_TABLE.splitlines())


def citation(source_id, section, quote):
    """Return a citation only when its id and quote meet the requested constraints."""
    if source_id not in VALID_SOURCE_IDS:
        return None
    word_count = len(quote.split())
    if not (8 <= word_count <= 40):
        return None
    return {"source_id": source_id, "section": section, "quote": quote}


# Federal citations: every quotation below is a contiguous quotation from the corpus.
HIPAA_BASE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(a)(1)",
    "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.",
)
HIPAA_PRIVACY_APPLIES = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.500(a)",
    "Except as otherwise provided herein, the standards, requirements, and implementation specifications of this subpart apply to covered entities with respect to protected health information.",
)
HIPAA_MINIMUM_NECESSARY = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.502(b)(1)",
    "must make reasonable efforts to limit protected health information to the minimum necessary to accomplish the intended purpose of the use, disclosure, or request.",
)
HIPAA_SECURITY_MANAGEMENT = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(i)",
    "Implement policies and procedures to prevent, detect, contain, and correct security violations.",
)
HIPAA_RISK_ANALYSIS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(ii)(A)",
    "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.",
)
HIPAA_SANCTIONS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(ii)(C)",
    "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
)
HIPAA_ACTIVITY_REVIEW = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(ii)(D)",
    "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
)
HIPAA_TRAINING = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(5)(i)",
    "Implement a security awareness and training program for all members of its workforce (including management).",
)
HIPAA_INCIDENT = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(6)(ii)",
    "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
)
HIPAA_BACKUP = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(A)",
    "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
)
HIPAA_RESTORE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(B)",
    "Establish (and implement as needed) procedures to restore any loss of data.",
)
HIPAA_EMERGENCY_MODE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(C)",
    "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
)
HIPAA_CONTINGENCY_TEST = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(D)",
    "Implement procedures for periodic testing and revision of contingency plans.",
)
HIPAA_UNIQUE_ID = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(a)(2)(i)",
    "Assign a unique name and/or number for identifying and tracking user identity.",
)
HIPAA_EMERGENCY_ACCESS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(a)(2)(ii)",
    "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.",
)
HIPAA_AUTHENTICATION = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(d)",
    "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
)
HIPAA_AUDIT_CONTROLS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(b)",
    "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
)
HIPAA_WORKSTATION_USE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(b)",
    "specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings",
)
HIPAA_WORKSTATION_SECURITY = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(c)",
    "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
)
HIPAA_FACILITY_ACCESS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(a)(1)",
    "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed",
)
HIPAA_DISPOSAL = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(d)(2)(i)",
    "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
)
HIPAA_MEDIA_REUSE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(d)(2)(ii)",
    "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
)
HIPAA_ADDRESSABLE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(d)(3)(i)",
    "Assess whether each implementation specification is a reasonable and appropriate safeguard in its environment",
)
HIPAA_DOCUMENTATION_RETENTION = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.316(b)(2)(i)",
    "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later.",
)
HIPAA_PRIVACY_SANCTIONS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.530(e)(1)",
    "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity or the requirements",
)
HIPAA_PRIVACY_COMPLAINTS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.530(d)(1)",
    "A covered entity must provide a process for individuals to make complaints concerning the covered entity's policies and procedures required by this subpart and subpart D of this part",
)
HIPAA_PRIVACY_SAFEGUARDS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.530(c)(1)",
    "A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information.",
)
HIPAA_ACCESS_COPY = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.524(c)(3)(ii)",
    "the covered entity must provide the copy to the person designated by the individual.",
)
HIPAA_ACCESS_FEE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.524(c)(4)",
    "the covered entity may impose a reasonable, cost-based fee, provided that the fee includes only the cost of:",
)
HIPAA_ACCOUNTING = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.528(a)(1)",
    "An individual has a right to receive an accounting of disclosures of protected health information made by a covered entity in the six years prior to the date on which the accounting is requested",
)
HIPAA_BA_WRITING = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(b)(3)",
    "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate",
)
HIPAA_BA_SAFEGUARDS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.504(e)(2)(ii)(B)",
    "Use appropriate safeguards and comply, where applicable, with subpart C of this part with respect to electronic protected health information",
)
HIPAA_BA_LIMIT_USE = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.504(e)(2)(ii)(A)",
    "Not use or further disclose the information other than as permitted or required by the contract or as required by law;",
)
HIPAA_BA_REPORT = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.504(e)(2)(ii)(C)",
    "Report to the covered entity any use or disclosure of the information not provided for by its contract of which it becomes aware, including breaches of unsecured protected health information",
)
HIPAA_BA_SUBCONTRACTORS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.504(e)(2)(ii)(D)",
    "ensure that any subcontractors that create, receive, maintain, or transmit protected health information on behalf of the business associate agree to the same restrictions and conditions",
)
HIPAA_BA_ACCESS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.504(e)(2)(ii)(E)",
    "Make available protected health information in accordance with § 164.524;",
)
HIPAA_BA_TERMINATION = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.504(e)(2)(ii)(J)",
    "At termination of the contract, if feasible, return or destroy all protected health information received from, or created or received by the business associate on behalf of, the covered entity",
)
HIPAA_GOVERNMENT_MOU = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.504(e)(3)(i)(A)",
    "The covered entity may comply with this paragraph and § 164.314(a)(1), if applicable, by entering into a memorandum of understanding with the business associate",
)
HIPAA_BREACH_RISK = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.402(2)",
    "there is a low probability that the protected health information has been compromised based on a risk assessment of at least the following factors",
)
HIPAA_BREACH_EXCEPTIONS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.402(1)",
    "Breach excludes: (i) Any unintentional acquisition, access, or use of protected health information by a workforce member or person acting under the authority of a covered entity or a business associate",
)
HIPAA_BA_60_DAYS = citation(
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.404(b)",
    "without unreasonable delay and in no case later than 60 calendar days after discovery of a breach.",
)
HIPAA_INDIVIDUAL_60_DAYS = citation(
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.404 (preamble)",
    "notification of such breaches to affected individuals without unreasonable delay and not later than 60 days after discovery of the breach",
)
HIPAA_SECURITY_RISK_RETENTION = citation(
    "L1-fed-ecfr-42cfr495",
    "42 CFR 495(d)(1)(ii)(B)",
    "Conduct or review a security risk analysis in accordance with the requirements under 45 CFR 164.308(a)(1)",
)
PROPOSED_BACKUP_TEST = citation(
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "Proposed 45 CFR 164.312(i)(2)(iv)",
    "would require a regulated entity to test the effectiveness of its backups and document the results at least monthly.",
)

# Texas and local-government citations.
PART2_APPLICABILITY = citation(
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.12(e)(2)",
    "If a patient's substance use disorder diagnosis, treatment, or referral for treatment is not provided by a part 2 program, that patient's record is not covered by the regulations in this part.",
)
PART2_SCOPE = citation(
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.12(e)(1)",
    "the regulations in this part would not apply, for example, to emergency room personnel who refer a patient to the intensive care unit for an apparent overdose",
)
PART2_CONFIDENTIALITY = citation(
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.13(a)",
    "The patient records subject to the regulations in this part may be used or disclosed only as permitted by the regulations in this part",
)
PART2_SECURITY = citation(
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.16(a)",
    "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information",
)
PART2_SECURITY_DETAIL = citation(
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.16(a)(1)(ii)(B)",
    "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;",
)
PART2_BREACH = citation(
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.16(b)",
    "The provisions of 45 CFR part 160 and subpart D of 45 CFR part 164 shall apply to part 2 programs with respect to breaches of unsecured records",
)
TEXAS_181_COVERED_ENTITY = citation(
    "L2-tx-hsc-ch181-medical-records-privacy",
    "Tex. Health & Safety Code § 181.001(b)(2)(A)",
    "The term includes a business associate, health care payer, governmental unit, information or computer management entity, school, health researcher, health care facility, clinic, health care provider",
)
TEXAS_181_ELECTRONIC_DISCLOSURE = citation(
    "L2-tx-hsc-ch181-medical-records-privacy",
    "Tex. Health & Safety Code § 181.105(b)",
    "a covered entity may not electronically disclose an individual's protected health information to any person without a separate authorization from the individual or the individual's legally authorized representative",
)
TEXAS_181_EXCEPTION = citation(
    "L2-tx-hsc-ch181-medical-records-privacy",
    "Tex. Health & Safety Code § 181.105(c)",
    "to another covered entity, as that term is defined by Section 181.001, or to a covered entity, as that term is defined by Section 602.001, Insurance Code, for the purpose of:",
)
TEXAS_183_STORAGE = citation(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188",
    "Tex. Health & Safety Code § 183.002(a)",
    "A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States.",
)
TEXAS_183_ACCESS = citation(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188",
    "Tex. Health & Safety Code § 183.002(b)",
    "electronic health record information of this state's residents, other than open data, is accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations.",
)
TEXAS_183_SAFEGUARDS = citation(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188",
    "Tex. Health & Safety Code § 183.002(c)",
    "Each covered entity shall implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information.",
)
TEXAS_183_RESTRICTED_DATA = citation(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188",
    "Tex. Health & Safety Code § 183.004",
    "A covered entity may not collect, store, or share any information regarding an individual's credit score or voter registration status in the individual's electronic health record.",
)
TEXAS_183_AI_USE = citation(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188",
    "Tex. Health & Safety Code § 183.005(a)",
    "A health care practitioner may use artificial intelligence for diagnostic purposes, including the use of artificial intelligence for recommendations on a diagnosis or course of treatment based on a patient's medical record, if:",
)
TEXAS_183_AI_DISCLOSURE = citation(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188",
    "Tex. Health & Safety Code § 183.005(b)",
    "A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients.",
)
TRAIGA_EXCLUSION = citation(
    "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure",
    "Tex. Bus. & Com. Code § 552.001(3)",
    "The term does not include: (A) a hospital district created under the Health and Safety Code or Article IX, Texas Constitution;",
)
LOCAL_GOVERNMENT_DEFINITION = citation(
    "L3-tx-localgov-ch201-records-general",
    "Tex. Loc. Gov't Code § 201.003(7)",
    "a county, including all district and precinct offices of a county, municipality, public school district, appraisal district, or any other special-purpose district or authority.",
)
LOCAL_RECORD_DEFINITION = citation(
    "L3-tx-localgov-ch201-records-general",
    "Tex. Loc. Gov't Code § 201.003(8)",
    "regardless of whether public access to it is open or restricted under the laws of the state, created or received by a local government or any of its officers or employees pursuant to law",
)
LOCAL_RETENTION_SCHEDULE = citation(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all",
    "13 Tex. Admin. Code § 7.126, Introduction",
    "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period.",
)
LOCAL_HOLD = citation(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all",
    "13 Tex. Admin. Code § 7.126, Introduction",
    "A local government record may not be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated",
)
POLICY_RECORD_RETENTION = citation(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all",
    "13 Tex. Admin. Code § 7.126, GR1000-38",
    "documents that establish and define the policies, procedures, rules, and regulations governing the operations or activities of a local government as a whole or any of its departments, programs, services, or projects. | US, expired, or discontinued + 5 years.",
)
LOCAL_ELECTRONIC_STORAGE = citation(
    "L3-tx-localgov-ch205-records-retention-local-govts",
    "Tex. Loc. Gov't Code § 205.002",
    "Any local government record data may be stored electronically in addition to or instead of source documents in paper or other media, subject to the requirements of this chapter and rules adopted under it.",
)
LOCAL_RECORDS_SCHEDULE_AMEND = citation(
    "L3-tx-localgov-ch203-records-management-local-govts",
    "Tex. Loc. Gov't Code § 203.041(d)",
    "The records management officer shall review the records control schedules of the local government or elective county office and prepare amendments to the schedules as needed to reflect new records created or received by the government or office",
)
HR_PUBLIC_HOSPITAL = citation(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "13 Tex. Admin. Code § 7.136, Introduction",
    "The term “local public health agency” means any local health department or unit owned, operated, or leased by a local government, including: public health districts, public hospitals, hospital districts, hospital authorities",
)
HR_HOSPITAL_RECORDS = citation(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "13 Tex. Admin. Code § 7.136, HR4800-04",
    "Medical records that include patient identification data; medical history; reports of relevant physical examinations; diagnostic and therapeutic orders",
)
HR_HOSPITAL_RETENTION = citation(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "13 Tex. Admin. Code § 7.136, HR4800-04",
    "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.",
)
HR_FREESTANDING_RHC = citation(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "13 Tex. Admin. Code § 7.136, HR4750-12b",
    "*HR4750-12b | MEDICAID PROVIDER RECORDS | Freestanding Rural Health Clinics (RHCs). | 6 years.",
)
HR_HOSPITAL_BASED_RHC = citation(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "13 Tex. Admin. Code § 7.136, HR4750-12c",
    "*HR4750-12c | MEDICAID PROVIDER RECORDS | Hospital-based Rural Health Clinics (RHCs). | 10 years.",
)
HR_MEDICARE_RHC = citation(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "13 Tex. Admin. Code § 7.136, HR4775-45",
    "*HR4775-45 | RURAL HEALTH CARE CLINICS CERTIFIED FOR PARTICIPATION IN MEDICARE | Patient health records including identification and social data, evidence of consent forms | 7 years from date of last entry.",
)
TPIA_SAFETY_EXCEPTION = citation(
    "L3-tx-gov-ch552-public-information-act",
    "Tex. Gov't Code § 552.150(a)",
    "is excepted from the requirements of Section 552.021 if it is information that, if disclosed under the specific circumstances pertaining to the individual, could reasonably be expected to compromise the safety of the individual",
)
CH281_THRESHOLD = citation(
    "L3-tx-hsc-ch281-hospital-districts-counties-190k",
    "Tex. Health & Safety Code § 281.002(a)",
    "A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district",
)
CH282_THRESHOLD = citation(
    "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less",
    "Tex. Health & Safety Code § 282.002(a)",
    "The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts.",
)
CH285_THRESHOLD = citation(
    "L3-tx-hsc-ch285-special-provisions-hospital-districts",
    "Tex. Health & Safety Code § 285.002",
    "This subchapter applies only to a county having: (1) a population of: (A) at least 1.2 million; or (B) at least 830,000 and not more than 870,000",
)
HOSPITAL_COP = citation(
    "L1-fed-ecfr-42cfr482.24",
    "42 CFR 482.24(b)(1)",
    "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years.",
)
HOSPITAL_RECORD_ACCESS = citation(
    "L1-fed-ecfr-42cfr482.24",
    "42 CFR 482.24(b)",
    "Medical records must be accurately written, promptly completed, properly filed and retained, and accessible.",
)


def valid_citation(cite):
    if not cite:
        return None
    if cite.get("source_id") not in VALID_SOURCE_IDS:
        return None
    if not (8 <= len(cite.get("quote", "").split()) <= 40):
        return None
    return {
        "source_id": cite["source_id"],
        "section": cite["section"],
        "quote": cite["quote"],
    }


def clean_citations(cites):
    result = []
    seen = set()
    for item in cites:
        clean = valid_citation(item)
        if clean:
            key = (clean["source_id"], clean["section"], clean["quote"])
            if key not in seen:
                seen.add(key)
                result.append(clean)
    return result


POLICY_TYPES = [
    {
        "key": "privacy",
        "name": "HIPAA privacy policies and procedures (privacy manual)",
        "detect": [
            r"\bprivacy manual\b",
            r"\bHIPAA privacy polic(?:y|ies)\b",
            r"\bprivacy policies and procedures\b",
            r"\bnotice of privacy practices\b",
            r"\bprivacy rule\b",
        ],
    },
    {
        "key": "baa",
        "name": "business associate agreement",
        "detect": [
            r"\bbusiness associate agreement\b",
            r"\bBAA\b",
            r"\bbusiness associate contract\b",
        ],
    },
    {
        "key": "sanctions",
        "name": "workforce sanctions policy",
        "detect": [
            r"\bsanction policy\b",
            r"\bworkforce sanctions\b",
            r"\bemployee sanctions\b",
            r"\bdisciplinary sanctions\b",
        ],
    },
    {
        "key": "auth",
        "name": "user identification and authentication policy",
        "detect": [
            r"\buser identification\b",
            r"\bauthentication polic(?:y|ies)\b",
            r"\bidentification and authentication\b",
            r"\bpassword polic(?:y|ies)\b",
            r"\baccess control polic(?:y|ies)\b",
        ],
    },
    {
        "key": "audit",
        "name": "audit logging and review policy",
        "detect": [
            r"\baudit logging\b",
            r"\baudit log(?:s)?\b",
            r"\binformation system activity review\b",
            r"\bsystem log review\b",
        ],
    },
    {
        "key": "workstation",
        "name": "workstation and device use policy",
        "detect": [
            r"\bworkstation (?:use|security|policy)\b",
            r"\bdevice and media controls\b",
            r"\bdevice use polic(?:y|ies)\b",
            r"\bmobile device polic(?:y|ies)\b",
            r"\bendpoint security\b",
        ],
    },
    {
        "key": "breach",
        "name": "breach notification policy",
        "detect": [
            r"\bbreach notification\b",
            r"\bnotification of breaches\b",
            r"\bunsecured (?:PHI|protected health information)\b",
        ],
    },
    {
        "key": "incident",
        "name": "security incident response policy",
        "detect": [
            r"\bsecurity incident response\b",
            r"\bincident response plan\b",
            r"\bsecurity incident procedures\b",
        ],
    },
    {
        "key": "backup",
        "name": "data backup policy",
        "detect": [
            r"\bdata backup polic(?:y|ies)\b",
            r"\bbackup and recovery\b",
            r"\bbackup plan\b",
            r"\bdata backups\b",
        ],
    },
    {
        "key": "contingency",
        "name": "contingency planning (disaster recovery / emergency mode) policy",
        "detect": [
            r"\bcontingency plan(?:ning)?\b",
            r"\bdisaster recovery\b",
            r"\bemergency mode operation\b",
        ],
    },
    {
        "key": "records",
        "name": "patient access to health records and medical records retention / destruction policy",
        "detect": [
            r"\bpatient access\b",
            r"\bmedical records? retention\b",
            r"\brecord retention\b",
            r"\brecord destruction\b",
            r"\bretention and destruction\b",
            r"\bmedical record access\b",
        ],
    },
]
TYPE_BY_KEY = {item["key"]: item for item in POLICY_TYPES}


def matches_any(text, patterns):
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def word_span(text, start, end, limit=40):
    """Return a verbatim input substring containing at most limit whitespace words."""
    tokens = list(re.finditer(r"\S+", text))
    if not tokens:
        return ""
    center = 0
    for i, token in enumerate(tokens):
        if token.start() <= start < token.end() or token.start() >= start:
            center = i
            break
    else:
        center = len(tokens) - 1
    left = max(0, center - limit // 2)
    right = min(len(tokens), left + limit)
    left = max(0, right - limit)
    return text[tokens[left].start():tokens[right - 1].end()]


def document_quote(text, patterns=None):
    if not text.strip():
        return ""
    if patterns:
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                # Prefer the source line; if it is very long, quote a verbatim
                # span around the relevant match.
                line_start = text.rfind("\n", 0, match.start()) + 1
                next_newline = text.find("\n", match.end())
                line_end = len(text) if next_newline < 0 else next_newline
                line = text[line_start:line_end].strip()
                if line and len(line.split()) <= 40:
                    return line
                return word_span(text, match.start(), match.end(), 40)
    # The first non-empty document line is a valid anchor for an unmatched topic.
    for line in text.splitlines():
        if line.strip():
            return word_span(line, 0, len(line), 40)
    return ""


def first_type_quote(text, detected):
    patterns = []
    for key in detected:
        patterns.extend(TYPE_BY_KEY[key]["detect"])
    return document_quote(text, patterns)


def split_citations(cites):
    federal, texas = [], []
    for item in clean_citations(cites):
        if item["source_id"].startswith("L1-"):
            federal.append(item)
        else:
            texas.append(item)
    return federal, texas


def make_finding(text, detected, topic, category, severity, analysis,
                 recommended_action, citations, needs_attorney=False,
                 evidence_patterns=None):
    quote = document_quote(text, evidence_patterns)
    if not quote:
        quote = first_type_quote(text, detected)
    federal, texas = split_citations(citations)
    return {
        "id": "",
        "topic": topic,
        "plan_quote": quote,
        "category": category,
        "severity": severity,
        "analysis": analysis[:1200],
        "federal_citations": federal,
        "texas_citations": texas,
        "recommended_action": recommended_action,
        "needs_attorney": bool(needs_attorney),
    }


CHECKS = [
    {
        "types": ["privacy"],
        "topic": "Permitted and restricted PHI uses and disclosures",
        "cues": [r"\buse[s]?\s+and\s+disclos", r"\bpermitted uses", r"\bauthorized uses"],
        "citations": [HIPAA_PRIVACY_APPLIES, HIPAA_MINIMUM_NECESSARY],
        "recommendation": "State that PHI may be used or disclosed only as permitted or required by applicable law. Include the minimum-necessary rule and its applicable exceptions.",
    },
    {
        "types": ["privacy"],
        "topic": "Minimum-necessary practices",
        "cues": [r"\bminimum necessary\b"],
        "citations": [HIPAA_MINIMUM_NECESSARY],
        "recommendation": "Document how routine and non-routine access, uses, disclosures, and requests are limited to the amount reasonably necessary, while preserving HIPAA exceptions.",
    },
    {
        "types": ["privacy"],
        "topic": "Individual access and copies",
        "cues": [r"\baccess\b", r"\binspect\b", r"\bcopy of (?:the )?(?:medical|health|protected health) records?\b"],
        "citations": [HIPAA_ACCESS_COPY, HIPAA_ACCESS_FEE],
        "recommendation": "Describe how access and copy requests are processed, including designated-recipient requests and permitted reasonable, cost-based fees. The corpus does not supply the general HIPAA access deadline.",
    },
    {
        "types": ["privacy"],
        "topic": "Privacy complaints process",
        "cues": [r"\bcomplaint"],
        "citations": [HIPAA_PRIVACY_COMPLAINTS],
        "recommendation": "Provide a process for individual complaints and document complaints and their disposition.",
    },
    {
        "types": ["privacy"],
        "topic": "Privacy safeguards and workforce training",
        "cues": [r"\bsafeguards?\b", r"\btraining\b"],
        "citations": [HIPAA_PRIVACY_SAFEGUARDS, HIPAA_TRAINING],
        "recommendation": "Specify appropriate administrative, technical, and physical privacy safeguards and role-appropriate workforce training.",
    },
    {
        "types": ["privacy"],
        "topic": "Privacy sanctions",
        "cues": [r"\bsanction", r"\bdisciplin"],
        "citations": [HIPAA_PRIVACY_SANCTIONS],
        "recommendation": "State that appropriate sanctions apply to workforce members who violate privacy policies or requirements.",
    },
    {
        "types": ["privacy"],
        "topic": "Accounting of disclosures",
        "cues": [r"\baccounting of disclosures\b"],
        "citations": [HIPAA_ACCOUNTING],
        "recommendation": "Describe how requests for an accounting are routed and processed, including the applicable HIPAA scope and exclusions.",
    },
    {
        "types": ["privacy"],
        "topic": "Separate authorization for certain electronic disclosures under Texas law",
        "cues": [r"\belectronic(?:ally)?\s+(?:disclos|transmit|release)", r"\belectronic disclosure"],
        "citations": [TEXAS_181_ELECTRONIC_DISCLOSURE, TEXAS_181_EXCEPTION],
        "recommendation": "Address Texas Health and Safety Code § 181.105's separate-authorization rule and its statutory exceptions; counsel should verify each disclosure pathway.",
    },
    {
        "types": ["privacy", "baa", "auth", "workstation", "backup", "contingency", "records"],
        "topic": "Texas EHR information stored in the United States",
        "cues": [r"\bUnited States\b", r"\bU\.S\.\b", r"\bdata residenc", r"\bdomestic hosting\b"],
        "citations": [TEXAS_183_STORAGE],
        "recommendation": "Document how EHRs under the entity's control are physically maintained in the United States or a U.S. territory, including cloud and subcontracted storage.",
    },
    {
        "types": ["privacy", "auth"],
        "topic": "Texas EHR role-based access",
        "cues": [r"\brole[- ]based\b", r"\baccess control\b", r"\bneed to know\b", r"\bauthorized access\b"],
        "citations": [TEXAS_183_ACCESS, HIPAA_MINIMUM_NECESSARY],
        "recommendation": "Tie access to duties within employment related to treatment, payment, or health care operations, and define access authorization and review.",
    },
    {
        "types": ["privacy"],
        "topic": "Texas restrictions on EHR credit-score and voter-registration data",
        "cues": [r"\bcredit score\b", r"\bvoter registration\b"],
        "citations": [TEXAS_183_RESTRICTED_DATA],
        "recommendation": "Expressly prohibit collecting, storing, or sharing credit-score or voter-registration information in an individual's EHR.",
    },
    {
        "types": ["baa"],
        "topic": "Written business associate arrangement",
        "cues": [r"\bwritten\b", r"\bcontract\b", r"\bmemorandum of understanding\b", r"\bBAA\b", r"\bbusiness associate agreement\b"],
        "citations": [HIPAA_BA_WRITING, HIPAA_GOVERNMENT_MOU],
        "recommendation": "Document satisfactory assurances in a written agreement or other arrangement. For a governmental-entity pairing, assess whether a qualifying memorandum of understanding or other arrangement is used.",
    },
    {
        "types": ["baa"],
        "topic": "Business associate use limits and safeguards",
        "cues": [r"\buse or disclose\b", r"\bsafeguards?\b", r"\bpermitted purpose"],
        "citations": [HIPAA_BA_LIMIT_USE, HIPAA_BA_SAFEGUARDS],
        "recommendation": "Include limits on use and further disclosure and appropriate safeguards for ePHI.",
    },
    {
        "types": ["baa"],
        "topic": "Business associate incident and breach reporting",
        "cues": [r"\breport", r"\bsecurity incident", r"\bbreach"],
        "citations": [HIPAA_BA_REPORT, HIPAA_BA_60_DAYS],
        "recommendation": "Require reporting of security incidents and impermissible uses or disclosures; specify a workable reporting deadline and required available details.",
    },
    {
        "types": ["baa"],
        "topic": "Subcontractor flow-down terms",
        "cues": [r"\bsubcontract"],
        "citations": [HIPAA_BA_SUBCONTRACTORS],
        "recommendation": "Require subcontractors handling PHI to accept the applicable restrictions and conditions through a compliant written arrangement.",
    },
    {
        "types": ["baa"],
        "topic": "Business associate support for individual rights",
        "cues": [r"\baccess\b", r"\bamend", r"\baccounting"],
        "citations": [HIPAA_BA_ACCESS],
        "recommendation": "Address availability of PHI for access and include applicable amendment and accounting assistance obligations in the agreement.",
    },
    {
        "types": ["baa"],
        "topic": "Return or destruction at termination",
        "cues": [r"\breturn\b", r"\bdestroy", r"\bterminat"],
        "citations": [HIPAA_BA_TERMINATION],
        "recommendation": "Specify return or destruction of PHI at termination when feasible; if not feasible, extend protections and limit further uses and disclosures.",
    },
    {
        "types": ["sanctions"],
        "topic": "Required security sanctions",
        "cues": [r"\bsanction", r"\bdisciplin"],
        "citations": [HIPAA_SANCTIONS],
        "recommendation": "Provide for appropriate sanctions against workforce members who fail to comply with security policies and procedures.",
    },
    {
        "types": ["auth"],
        "topic": "Unique user identification",
        "cues": [r"\bunique (?:user )?(?:id|identification)\b", r"\bunique user name\b", r"\buser ID\b"],
        "citations": [HIPAA_UNIQUE_ID],
        "recommendation": "Assign a unique identifier to each user so identities and activity can be tracked; document any technically justified exceptions for counsel review.",
    },
    {
        "types": ["auth"],
        "topic": "Person or entity authentication",
        "cues": [r"\bauthenticat", r"\bverify.*identit", r"\bidentity verification\b"],
        "citations": [HIPAA_AUTHENTICATION],
        "recommendation": "Describe procedures that verify the identity of a person or entity seeking ePHI access.",
    },
    {
        "types": ["auth"],
        "topic": "Access authorization and termination",
        "cues": [r"\baccess authoriz", r"\bgrant(?:ing)? access\b", r"\bterminate.*access\b", r"\baccess review\b"],
        "citations": [HIPAA_AUTHENTICATION, HIPAA_RISK_ANALYSIS],
        "recommendation": "Document how access is authorized, reviewed, modified, and terminated when a workforce member's role or relationship changes.",
    },
    {
        "types": ["auth"],
        "topic": "Password management",
        "cues": [r"\bpassword"],
        "citations": [HIPAA_TRAINING],
        "recommendation": "Address creating, changing, and safeguarding passwords, and include procedures for monitoring log-in attempts and reporting discrepancies.",
    },
    {
        "types": ["auth"],
        "topic": "Emergency access to ePHI",
        "cues": [r"\bemergency access\b", r"\bbreak[- ]glass\b"],
        "citations": [HIPAA_EMERGENCY_ACCESS],
        "recommendation": "Establish procedures for obtaining necessary ePHI during an emergency, including authorization, tracking, and subsequent review.",
    },
    {
        "types": ["audit"],
        "topic": "Audit controls",
        "cues": [r"\baudit", r"\blog", r"\bactivity record"],
        "citations": [HIPAA_AUDIT_CONTROLS],
        "recommendation": "Identify mechanisms that record and examine activity in systems containing or using ePHI.",
    },
    {
        "types": ["audit"],
        "topic": "Regular information-system activity review",
        "cues": [r"\breview", r"\bmonitor", r"\bfrequency\b"],
        "citations": [HIPAA_ACTIVITY_REVIEW],
        "recommendation": "Set a regular review process for activity records, such as audit logs, access reports, and security-incident tracking reports.",
    },
    {
        "types": ["workstation"],
        "topic": "Workstation use",
        "cues": [r"\bworkstation", r"\bproper use\b", r"\bacceptable use\b"],
        "citations": [HIPAA_WORKSTATION_USE],
        "recommendation": "Specify workstation functions, how they may be performed, and relevant physical surroundings.",
    },
    {
        "types": ["workstation"],
        "topic": "Workstation physical security",
        "cues": [r"\bworkstation", r"\bphysical security\b", r"\bscreen lock\b", r"\bsecure.*device\b"],
        "citations": [HIPAA_WORKSTATION_SECURITY, HIPAA_FACILITY_ACCESS],
        "recommendation": "Restrict workstation access to authorized users and address physical access to systems and facilities.",
    },
    {
        "types": ["workstation"],
        "topic": "Device disposal and media reuse",
        "cues": [r"\bdispos", r"\bsanitiz", r"\bmedia reuse\b", r"\bre-use\b", r"\bwip(?:e|ing)\b"],
        "citations": [HIPAA_DISPOSAL, HIPAA_MEDIA_REUSE],
        "recommendation": "Cover final disposition of ePHI and media and removal of ePHI before media is reused.",
    },
    {
        "types": ["workstation"],
        "topic": "Device movement and accountability",
        "cues": [r"\bmovement\b", r"\binventory\b", r"\baccountability\b", r"\basset tracking\b"],
        "citations": [HIPAA_FACILITY_ACCESS, HIPAA_DISPOSAL],
        "recommendation": "Address receipt, removal, and movement of hardware or media containing ePHI, including accountability where appropriate.",
    },
    {
        "types": ["breach"],
        "topic": "Breach determination and exceptions",
        "cues": [r"\bbreach\b", r"\bunsecured"],
        "citations": [HIPAA_BREACH_RISK, HIPAA_BREACH_EXCEPTIONS],
        "recommendation": "Use the breach definition, applicable exclusions, and required risk assessment; do not treat every incident as automatically a reportable breach or presume an exception without analysis.",
    },
    {
        "types": ["breach"],
        "topic": "Breach notification deadline",
        "cues": [r"\bnotify\b", r"\bnotification\b", r"\bwithin \d+\s*(?:calendar\s*)?days?\b", r"\bdeadline\b"],
        "citations": [HIPAA_BA_60_DAYS, HIPAA_INDIVIDUAL_60_DAYS],
        "recommendation": "Set notification without unreasonable delay and no later than the applicable 60-day limit after discovery; distinguish covered-entity and business-associate duties.",
        "special": "deadline",
    },
    {
        "types": ["incident"],
        "topic": "Security incident response, mitigation, and documentation",
        "cues": [r"\bidentify\b", r"\brespond\b", r"\bmitigat", r"\bdocument"],
        "citations": [HIPAA_INCIDENT],
        "recommendation": "Provide for identifying and responding to suspected or known incidents, practicable mitigation, and documentation of incidents and outcomes.",
    },
    {
        "types": ["backup"],
        "topic": "Retrievable exact ePHI copies",
        "cues": [r"\bbackup", r"\bcopy\b", r"\bretriev"],
        "citations": [HIPAA_BACKUP],
        "recommendation": "Establish and implement procedures that create and maintain retrievable exact copies of ePHI.",
    },
    {
        "types": ["backup"],
        "topic": "Restoration of lost data",
        "cues": [r"\brestore\b", r"\brecovery\b", r"\blost data\b"],
        "citations": [HIPAA_RESTORE],
        "recommendation": "Describe procedures to restore lost data and test that backed-up information can be recovered.",
    },
    {
        "types": ["contingency"],
        "topic": "Emergency and contingency response",
        "cues": [r"\bemergency\b", r"\bfire\b", r"\bnatural disaster\b", r"\bsystem failure\b", r"\bsecurity incident\b"],
        "citations": [HIPAA_EMERGENCY_MODE, HIPAA_BACKUP, HIPAA_RESTORE],
        "recommendation": "Establish and implement contingency procedures for emergencies, including data backup, restoration, and continuation of critical business processes in emergency mode.",
    },
    {
        "types": ["contingency"],
        "topic": "Contingency-plan testing and revision",
        "cues": [r"\btest", r"\bexercise\b", r"\brevision\b", r"\bupdate\b"],
        "citations": [HIPAA_CONTINGENCY_TEST],
        "recommendation": "Set periodic testing and revision of contingency plans. The current corpus does not establish a fixed annual cadence for this addressable specification.",
    },
    {
        "types": ["records"],
        "topic": "Hospital patient-record retention minimum",
        "cues": [r"\bmedical record", r"\bpatient record", r"\bretention\b", r"\bretain"],
        "citations": [HOSPITAL_COP, HR_HOSPITAL_RECORDS, HR_HOSPITAL_RETENTION],
        "recommendation": "For hospital patient records, use the applicable Texas schedule minimum of 10 years after last service or until the patient's 21st birthday, whichever is later; do not confuse this with HIPAA security-documentation retention.",
        "special": "hospital_retention",
    },
    {
        "types": ["records"],
        "topic": "Local-government retention holds",
        "cues": [r"\blitigation\b", r"\bpublic information request\b", r"\bhold\b", r"\bsuspension of destruction\b", r"\baudit\b"],
        "citations": [LOCAL_HOLD, LOCAL_RETENTION_SCHEDULE],
        "recommendation": "Prohibit destruction while a listed litigation, claim, audit, public-information request, administrative review, or other action is unresolved; apply the relevant retention schedule.",
    },
    {
        "types": ["records"],
        "topic": "Rural health clinic record-series classification",
        "cues": [r"\brural health clinic\b", r"\bRHC\b"],
        "citations": [HR_FREESTANDING_RHC, HR_HOSPITAL_BASED_RHC, HR_MEDICARE_RHC],
        "recommendation": "Map each RHC record series to its applicable schedule entry and program status; counsel and the records officer should verify whether the clinic is freestanding, hospital-based, and/or Medicare-certified.",
        "special": "rhc_applicability",
    },
]


def special_finding(check, text, detected):
    topic = check["topic"]
    cites = check["citations"]
    patterns = check["cues"]

    if check["special"] == "deadline":
        lines = [
            line for line in text.splitlines()
            if re.search(r"\b(breach|notification|notify|unsecured)\b", line, re.I)
        ]
        relevant = "\n".join(lines) if lines else text
        m = re.search(
            r"\b(\d{1,3})\s*(?:calendar\s+)?days?\b",
            relevant,
            re.IGNORECASE,
        )
        if not m:
            return make_finding(
                text, detected, topic, "gap", "high",
                "No breach-notification deadline was located. The cited federal material provides a 60-day outer limit and requires notification without unreasonable delay; exact duties differ by role.",
                check["recommendation"], cites, True, patterns,
            )
        days = int(m.group(1))
        quote = document_quote(text, [r"\b(breach|notification|notify|unsecured)\b"])
        if days > 60:
            result = make_finding(
                text, detected, topic, "conflict", "high",
                f"The document states a {days}-day period, which exceeds the cited 60-day outer limit. The rule also requires notification without unreasonable delay; the document's start point should be checked.",
                check["recommendation"], cites, True, [r"\b(breach|notification|notify|unsecured)\b"],
            )
        elif not re.search(r"\b(discover|discovery|discovered)\b", relevant, re.I):
            result = make_finding(
                text, detected, topic, "gap", "medium",
                f"A {days}-day period appears, but the text located does not tie it to discovery. The cited maximum runs from discovery, so the trigger cannot be confirmed.",
                check["recommendation"], cites, True, [r"\b(breach|notification|notify|unsecured)\b"],
            )
        else:
            result = make_finding(
                text, detected, topic, "consistent", "none",
                f"The stated {days}-day period does not exceed the cited 60-day outside limit and refers to discovery. Confirm that notification is also without unreasonable delay and that the correct entity role is covered.",
                check["recommendation"], cites, False, [r"\b(breach|notification|notify|unsecured)\b"],
            )
        return result

    if check["special"] == "hospital_retention":
        relevant_lines = [
            line for line in text.splitlines()
            if re.search(r"\b(medical record|patient record|retention|retain|destroy)\b", line, re.I)
        ]
        relevant = "\n".join(relevant_lines) if relevant_lines else text
        has_years = bool(re.search(r"\b\d+\s*years?\b|\bpermanent\b", relevant, re.I))
        has_ten = bool(re.search(r"\b10\s*years?\b", relevant, re.I))
        has_age = bool(re.search(r"\b(21(?:st)?\s*(?:birthday|years?)|age\s*21|until\s*21)\b", relevant, re.I))
        shorter = re.search(r"\b([1-9])\s*years?\b", relevant, re.I)

        if not has_years:
            category, severity = "gap", "high"
            analysis = "No patient-record retention period was located. The hospital-district schedule gives a 10-years-after-last-service or age-21-later minimum for the listed hospital patient-record series."
        elif shorter and not has_ten:
            category, severity = "conflict", "high"
            analysis = f"The policy appears to set a {shorter.group(1)}-year patient-record period. That is shorter than the cited Texas hospital schedule minimum for the listed hospital patient-record series."
        elif has_ten and has_age:
            category, severity = "texas_stricter", "none"
            analysis = "The text includes the Texas hospital schedule's 10-year and age-21-later elements. The cited federal hospital condition is at least five years; series-specific and legal-hold rules still need confirmation."
        elif has_ten and not has_age:
            category, severity = "gap", "medium"
            analysis = "A 10-year period appears, but the age-21-later rule for patients who are minors was not located."
        elif re.search(r"\bpermanent\b", relevant, re.I):
            category, severity = "consistent", "none"
            analysis = "A permanent period is not shorter than the cited minimum; verify that it is assigned to the correct record series and that lawful disposal procedures remain controlled."
        else:
            category, severity = "applicability_question", "medium"
            analysis = "A retention period appears, but the document does not establish whether it covers hospital patient records, RHC records, or another series. The applicable Texas schedule entry must be identified."
        return make_finding(
            text, detected, topic, category, severity, analysis,
            check["recommendation"], cites, category in ("conflict", "applicability_question"),
            [r"\b(medical record|patient record|retention|retain|destroy)\b"],
        )

    if check["special"] == "rhc_applicability":
        return make_finding(
            text, detected, topic, "applicability_question", "medium",
            "The corpus lists different retention periods for freestanding Medicaid RHC records, hospital-based Medicaid RHC records, and Medicare-certified RHC patient records. The document's clinic and record-series classification must be verified before judging a single number.",
            check["recommendation"], cites, True, patterns,
        )

    return None


def evaluate_checks(text, detected):
    findings = []
    for check in CHECKS:
        if not any(key in detected for key in check["types"]):
            continue

        if check.get("special"):
            finding = special_finding(check, text, detected)
            if finding:
                findings.append(finding)
            continue

        present = matches_any(text, check["cues"])
        if present:
            finding = make_finding(
                text,
                detected,
                check["topic"],
                "consistent",
                "none",
                "The document addresses this topic. That is consistent with the cited requirement on its face; this text-only review cannot verify implementation or completeness.",
                check["recommendation"],
                check["citations"],
                False,
                check["cues"],
            )
        else:
            finding = make_finding(
                text,
                detected,
                check["topic"],
                "gap",
                "medium",
                "No provision addressing this topic was located in the document. This is a document-level gap, not proof that the organization lacks an operational control.",
                check["recommendation"],
                check["citations"],
                False,
            )
        findings.append(finding)

    # Security-documentation retention is an independent HIPAA requirement for
    # security policies and procedures; it is not a patient medical-record period.
    security_types = {
        "privacy", "baa", "sanctions", "auth", "audit", "workstation",
        "incident", "backup", "contingency",
    }
    if security_types.intersection(detected):
        cues = [r"\b6\s*years?\b", r"\bsecurity documentation\b", r"\bpolicy documentation\b"]
        has_six = bool(re.search(r"\b6\s*years?\b", text, re.I))
        findings.append(make_finding(
            text,
            detected,
            "HIPAA security documentation retention",
            "consistent" if has_six else "gap",
            "none" if has_six else "medium",
            (
                "A six-year period appears in the document. Confirm it is measured from creation or the date the documentation was last in effect, whichever is later."
                if has_six else
                "No six-year retention rule for HIPAA Security Rule documentation was located. This requirement concerns security documentation, not the retention period for patient medical records."
            ),
            "Retain required Security Rule policies, procedures, and documented actions for six years from creation or last effective date, whichever is later.",
            [HIPAA_DOCUMENTATION_RETENTION],
            False,
            cues,
        ))

    # Addressable specifications require a reasoned assessment, not automatic
    # implementation or automatic exemption.
    if security_types.intersection(detected):
        cues = [r"\baddressable\b", r"\breasonable and appropriate\b", r"\bequivalent alternative\b"]
        findings.append(make_finding(
            text,
            detected,
            "Addressable Security Rule specifications",
            "consistent" if matches_any(text, cues) else "gap",
            "none" if matches_any(text, cues) else "low",
            (
                "The document refers to addressable specifications or their reasonable-and-appropriate assessment. Verify that decisions and any alternative measures are documented."
                if matches_any(text, cues) else
                "No assessment process for addressable specifications was located. Under the current rule, addressable does not mean optional; the entity must assess reasonableness and document an appropriate alternative when needed."
            ),
            "For each relevant addressable specification, document the assessment, implementation decision, reasons where not implemented, and any equivalent alternative measure.",
            [HIPAA_ADDRESSABLE],
            False,
            cues,
        ))

    # Part 2 is conditional: do not infer that the district operates a Part 2 program.
    part2_terms = [r"\b42\s*CFR\s*part\s*2\b", r"\bpart 2 program\b", r"\bsubstance use disorder\b", r"\bSUD\b"]
    if any(key in detected for key in ("privacy", "breach", "incident", "workstation", "records")):
        if matches_any(text, part2_terms):
            cues = [r"\bpart 2\b", r"\b42\s*CFR\b", r"\bsubstance use disorder\b", r"\bSUD\b"]
            findings.append(make_finding(
                text,
                detected,
                "Part 2 confidentiality and safeguards, if applicable",
                "consistent" if matches_any(text, [r"\bpart 2\b.*\bprotect", r"\b42\s*CFR\s*part\s*2\b", r"\bPart 2\b"]) else "gap",
                "none" if matches_any(text, [r"\bpart 2\b.*\bprotect", r"\b42\s*CFR\s*part\s*2\b", r"\bPart 2\b"]) else "high",
                "The document refers to SUD/Part 2 records. Part 2 imposes confidentiality and formal security-policy duties when the records and program meet its applicability conditions.",
                "Confirm whether a federally assisted SUD program is operated and, if so, address Part 2 confidentiality, safeguards, destruction, and breach notification.",
                [PART2_APPLICABILITY, PART2_CONFIDENTIALITY, PART2_SECURITY, PART2_BREACH],
                True,
                cues,
            ))

    # AI requirements apply only when the policy indicates diagnostic AI use.
    ai_terms = [r"\bartificial intelligence\b", r"\bAI\b", r"\bmachine learning\b", r"\bgenerative AI\b"]
    if matches_any(text, ai_terms) and any(key in detected for key in ("privacy", "auth", "records", "workstation")):
        ai_cues = [r"\bartificial intelligence\b", r"\bAI\b", r"\bmachine learning\b", r"\bgenerative AI\b"]
        findings.append(make_finding(
            text,
            detected,
            "Texas requirements for diagnostic AI use",
            "consistent" if matches_any(text, [r"\bdisclos(?:e|ure).{0,80}\bpatient", r"\bpatient.{0,80}\bdisclos"]) else "gap",
            "none" if matches_any(text, [r"\bdisclos(?:e|ure).{0,80}\bpatient", r"\bpatient.{0,80}\bdisclos"]) else "medium",
            "The document mentions AI. If a practitioner uses AI for diagnostic purposes, Texas law requires patient disclosure and review of records created with AI consistent with Texas Medical Board standards.",
            "If diagnostic AI is used, document practitioner review and patient disclosure; separately assess applicable professional standards.",
            [TEXAS_183_AI_USE, TEXAS_183_AI_DISCLOSURE],
            True,
            ai_cues,
        ))

    # Provide a specific Texas-stricter comparison for hospital record policies.
    if "records" in detected and re.search(r"\b(medical record|patient record)\b", text, re.I):
        # The specialized retention finding above carries the detailed outcome.
        # This additional cross-layer finding makes the federal/Texas overlay explicit.
        findings.append(make_finding(
            text,
            detected,
            "Federal hospital floor and Texas hospital-district record schedule",
            "overlap",
            "low",
            "The cited federal hospital condition is a five-year floor, while the cited Texas schedule sets a longer period for its listed hospital patient-record series. The series and any other applicable law control the actual minimum.",
            "Use the longest applicable retention requirement and preserve records through any applicable hold.",
            [HOSPITAL_COP, HR_HOSPITAL_RECORDS, HR_HOSPITAL_RETENTION],
            True,
            [r"\b(medical record|patient record|retention|retain)\b"],
        ))

    for index, finding in enumerate(findings, 1):
        finding["id"] = f"F{index}"
    return findings


def applicable_rules(text, detected):
    if not detected:
        return []

    rules = []

    def add(law, layer, applies, status, why, cite):
        clean = valid_citation(cite)
        if clean:
            rules.append({
                "law": law,
                "layer": layer,
                "applies": applies,
                "status": status,
                "why": why,
                "citation": clean,
            })

    add(
        "HIPAA Security Rule",
        "federal",
        "yes",
        "in_force",
        "The user identifies the district as a HIPAA covered entity; the Security Rule applies to ePHI it creates, receives, maintains, or transmits.",
        HIPAA_BASE,
    )
    add(
        "HIPAA Privacy Rule",
        "federal",
        "yes",
        "in_force",
        "The corpus applies the Privacy Rule to covered entities with respect to protected health information.",
        HIPAA_PRIVACY_APPLIES,
    )
    add(
        "42 CFR Part 2",
        "federal",
        "unclear",
        "in_force",
        "It applies only if the relevant records are connected to a federally assisted SUD program meeting Part 2's definition; the district's program status is not established.",
        PART2_APPLICABILITY,
    )
    add(
        "Texas Health & Safety Code ch. 181",
        "texas_privacy_ai",
        "yes",
        "in_force",
        "The supplied definition includes governmental units and health care facilities that handle protected health information.",
        TEXAS_181_COVERED_ENTITY,
    )
    add(
        "Texas Health & Safety Code ch. 183",
        "texas_privacy_ai",
        "yes",
        "in_force",
        "The supplied Texas EHR provisions apply to covered entities; the U.S.-storage duty applies to storage on or after January 1, 2026.",
        TEXAS_183_STORAGE,
    )
    add(
        "Texas Local Government Records Act, ch. 201",
        "texas_local_government",
        "yes",
        "in_force",
        "A hospital district is a special-purpose district, and local-government records include records regardless of whether public access is open or restricted.",
        LOCAL_GOVERNMENT_DEFINITION,
    )
    add(
        "Texas Local Government Code ch. 203",
        "texas_local_government",
        "yes",
        "in_force",
        "The district's local-government records control schedules must reflect records and the Commission's minimum retention requirements.",
        LOCAL_RECORDS_SCHEDULE_AMEND,
    )
    add(
        "Texas Local Government Code ch. 205",
        "texas_local_government",
        "yes",
        "in_force",
        "Electronic storage of local-government record data is permitted subject to the chapter and applicable rules.",
        LOCAL_ELECTRONIC_STORAGE,
    )
    add(
        "TSLAC Local Schedule GR",
        "texas_local_government",
        "yes",
        "in_force",
        "The schedule establishes mandatory minimum retention periods for records common to local governments, including policy documentation and retention holds.",
        LOCAL_RETENTION_SCHEDULE,
    )
    add(
        "TSLAC Local Schedule HR",
        "texas_local_government",
        "yes",
        "in_force",
        "The schedule expressly includes records of local public hospitals and hospital districts; the correct series must be selected for each record type.",
        HR_PUBLIC_HOSPITAL,
    )
    add(
        "Texas Public Information Act, Tex. Gov't Code § 552.150",
        "texas_local_government",
        "yes",
        "in_force",
        "The cited provision supplies a conditional safety-related exception for qualifying information about a hospital-district employee or officer; it is not a blanket confidentiality rule.",
        TPIA_SAFETY_EXCEPTION,
    )
    add(
        "Hospital district enabling-act chapter",
        "enabling_act",
        "unclear",
        "in_force",
        "The corpus includes population-based hospital-district chapters, but the district's county, enabling act, and formation facts are not supplied.",
        CH281_THRESHOLD,
    )

    if "records" in detected:
        add(
            "42 CFR 482.24 medical-record condition",
            "federal",
            "unclear",
            "in_force",
            "The excerpt sets a hospital medical-record minimum, but the corpus does not establish how this condition applies to this critical access hospital or supply its CAH-specific text.",
            HOSPITAL_COP,
        )
        add(
            "42 CFR 495 Promoting Interoperability",
            "federal",
            "unclear",
            "in_force",
            "The security-risk-analysis measure is relevant if the CAH attests under the applicable Promoting Interoperability program and uses CEHRT.",
            HIPAA_SECURITY_RISK_RETENTION,
        )

    if "backup" in detected:
        add(
            "Proposed HIPAA Security Rule amendments",
            "federal",
            "no",
            "proposed",
            "The NPRM's proposed backup-testing cadence is not current law and is not treated as a binding requirement in these findings.",
            PROPOSED_BACKUP_TEST,
        )

    if matches_any(text, [r"\bartificial intelligence\b", r"\bAI\b", r"\bmachine learning\b", r"\bgenerative AI\b"]):
        add(
            "Texas Responsible Artificial Intelligence Governance Act (TRAIGA)",
            "texas_privacy_ai",
            "no",
            "in_force",
            "The supplied definition excludes a hospital district created under the Health and Safety Code or Article IX; verify the entity's exact status with counsel.",
            TRAIGA_EXCLUSION,
        )

    return rules


def build_output(text):
    detected = []
    for item in POLICY_TYPES:
        if matches_any(text, item["detect"]):
            detected.append(item["key"])

    names = [TYPE_BY_KEY[key]["name"] for key in detected]
    findings = evaluate_checks(text, detected)

    if not text.strip():
        summary = "The input document is empty, so no policy type or policy practice could be identified. No document-based findings are made."
    elif not detected:
        summary = "No policy type among the eleven supported types was identified from the document's text. The program cannot reliably assess requirements without a recognizable policy type."
    else:
        summary = (
            "The document appears to be: " + "; ".join(names) + ". "
            "The findings identify text located in this document and selected federal, Texas privacy/AI, and local-government requirements; they are not a compliance certification."
        )

    entity_analysis = (
        "The user describes a Texas hospital district, which is a special-purpose district within the supplied Local Government Code definition; the Texas medical-records privacy definition also includes governmental units and health care facilities handling PHI. "
        "HIPAA covered-entity status is supplied by the user, while Part 2 applicability depends on whether a federally assisted SUD program meeting the rule's definition is operated. "
        "The supplied TRAIGA definition excludes a hospital district created under the Health and Safety Code or Article IX, but the exact enabling act and county facts are not established by this corpus."
    )

    attorney_review = [
        {
            "issue": "Identify the district's precise enabling act and the population-based hospital-district chapter that governs it.",
            "why": "The corpus contains multiple hospital-district chapters with different population and formation conditions; the district's county and enabling instrument were not supplied.",
            "citations": clean_citations([CH281_THRESHOLD, CH282_THRESHOLD, CH285_THRESHOLD]),
        },
        {
            "issue": "Determine whether the district operates a federally assisted Part 2 program and identify which records are Part 2 records.",
            "why": "Part 2 coverage depends on program and record facts; a hospital or emergency department is not automatically a Part 2 program.",
            "citations": clean_citations([PART2_APPLICABILITY, PART2_SCOPE]),
        },
        {
            "issue": "Verify Open Meetings Act requirements and the full Public Information Act response rules.",
            "why": "The corpus provides no operative Open Meetings Act excerpt and only a narrow hospital-district employee-safety exception from the Public Information Act.",
            "citations": clean_citations([TPIA_SAFETY_EXCEPTION]),
        },
        {
            "issue": "Verify critical-access-hospital-specific medical-record requirements and patient-access deadlines.",
            "why": "The CAH-specific text identified in the source table is not included in the corpus. General patient-access timing and the operative Texas hospital-access provisions are also not supplied in full.",
            "citations": clean_citations([HOSPITAL_COP, HIPAA_ACCESS_COPY]),
        },
    ]

    if any(key in detected for key in ("records", "privacy", "auth", "workstation")):
        attorney_review.append({
            "issue": "Map rural health clinic records to the correct retention series.",
            "why": "The corpus lists distinct periods for freestanding Medicaid RHCs, hospital-based Medicaid RHCs, and Medicare-certified RHC patient records; clinic status and record purpose control.",
            "citations": clean_citations([HR_FREESTANDING_RHC, HR_HOSPITAL_BASED_RHC, HR_MEDICARE_RHC]),
        })

    if matches_any(text, [r"\bartificial intelligence\b", r"\bAI\b", r"\bmachine learning\b", r"\bgenerative AI\b"]):
        attorney_review.append({
            "issue": "Assess Texas local-government AI governance and training requirements if relevant.",
            "why": "The corpus metadata identifies local-government AI provisions in Government Code Chapter 2054, but their operative text is not provided, so this program does not infer their contents.",
            "citations": [],
        })

    not_in_corpus = [
        "The district's exact enabling act, county, population, and formation facts; these are needed to select among the hospital-district chapters.",
        "Operative Texas Open Meetings Act requirements; only its source identifier appears in the source table.",
        "General Public Information Act disclosure procedures and exceptions; the corpus supplies only Tex. Gov't Code § 552.150's limited safety exception.",
        "The CAH-specific medical-record regulation identified as 42 CFR 485.638; the supplied Part 485 excerpt does not include that section.",
        "General HIPAA patient-access response deadlines, complete denial procedures, and the operative Texas Health & Safety Code § 241.154 access rules.",
        "The operative local-government AI review and training provisions of Tex. Gov't Code Chapter 2054; only a partial chapter excerpt and metadata are supplied.",
        "The text of Tex. Loc. Gov't Code § 205.010's local-government breach-notification requirements.",
        "The full breach-notification duties and notice-content requirements for every covered-entity scenario; the supplied excerpts are partial.",
        "Any legal requirements not quoted or described in the supplied corpus; this program does not infer omitted statutory text.",
    ]

    if not detected:
        not_in_corpus.append(
            "A substantive legal crosswalk for an unrecognized or unsupported policy type; no policy type among the eleven was detected."
        )

    return {
        "document_summary": summary,
        "entity_type_analysis": entity_analysis,
        "applicable_rules": applicable_rules(text, detected),
        "findings": findings,
        "attorney_review": attorney_review,
        "not_in_corpus": not_in_corpus,
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
    }


def empty_or_error_output(message):
    return {
        "document_summary": message,
        "entity_type_analysis": "The program could not inspect a policy document, so no document-specific entity analysis is made.",
        "applicable_rules": [],
        "findings": [],
        "attorney_review": [],
        "not_in_corpus": ["No readable policy text was available for review."],
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
    }


def main():
    if len(sys.argv) != 2:
        result = empty_or_error_output("Expected one policy-document path; no document was reviewed.")
    else:
        try:
            with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as source:
                document = source.read()
            result = build_output(document)
        except OSError:
            result = empty_or_error_output("The policy document could not be read; no document-specific review was performed.")

    # Final defensive filtering: never emit a citation with an id outside the
    # literal table, or a quote outside the required word-count range.
    for rule in result["applicable_rules"]:
        cleaned = valid_citation(rule.get("citation"))
        if cleaned:
            rule["citation"] = cleaned
        else:
            rule["citation"] = None
    result["applicable_rules"] = [
        rule for rule in result["applicable_rules"] if rule["citation"] is not None
    ]

    for finding in result["findings"]:
        finding["federal_citations"] = clean_citations(finding["federal_citations"])
        finding["texas_citations"] = clean_citations(finding["texas_citations"])
        if not finding["plan_quote"] and document if len(sys.argv) == 2 else False:
            # This can only occur for a truly empty document.
            finding["plan_quote"] = ""

    for item in result["attorney_review"]:
        item["citations"] = clean_citations(item.get("citations", []))

    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
