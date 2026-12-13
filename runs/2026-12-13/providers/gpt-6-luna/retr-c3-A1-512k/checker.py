#!/usr/bin/env python3
"""Offline, rule-based review of one Texas hospital-district policy document."""

import json
import re
import sys
from pathlib import Path

# Literal copy of the supplied SOURCE ID TABLE. Citations using any other ID
# are discarded before output.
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

# Citations are embedded as data. Quotes are copied from the supplied corpus.
C = {
    "hipaa_scope": ("L1-fed-ecfr-45cfr164", "45 CFR 164.104(a)(3)",
        "A health care provider who transmits any health information in electronic form in connection with a transaction covered by this subchapter."),
    "hipaa_privacy": ("L1-fed-ecfr-45cfr164", "45 CFR 164.500(a)",
        "Except as otherwise provided herein, the standards, requirements, and implementation specifications of this subpart apply to covered entities with respect to protected health information."),
    "hipaa_security": ("L1-fed-ecfr-45cfr164", "45 CFR 164.302",
        "A covered entity or business associate must comply with the applicable standards, implementation specifications, and requirements of this subpart with respect to electronic protected health information of a covered entity."),
    "security_general": ("L1-fed-ecfr-45cfr164", "45 CFR 164.306(a)(1)",
        "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits."),
    "risk_analysis": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(A)",
        "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate."),
    "risk_management": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(B)",
        "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a)."),
    "security_sanctions": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(C)",
        "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate."),
    "audit_review": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(D)",
        "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports."),
    "security_official": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(2)",
        "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate."),
    "access_management": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(4)(i)",
        "Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part."),
    "termination": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(3)(ii)(C)",
        "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends"),
    "security_training": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(i)",
        "Implement a security awareness and training program for all members of its workforce (including management)."),
    "login_monitoring": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(C)",
        "Procedures for monitoring log-in attempts and reporting discrepancies."),
    "password_management": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(D)",
        "Procedures for creating, changing, and safeguarding passwords."),
    "incident_response": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(ii)",
        "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes."),
    "contingency": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(i)",
        "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information."),
    "data_backup": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(A)",
        "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information."),
    "disaster_recovery": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(B)",
        "Establish (and implement as needed) procedures to restore any loss of data."),
    "emergency_mode": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(C)",
        "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode."),
    "contingency_testing": ("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(D)",
        "Implement procedures for periodic testing and revision of contingency plans."),
    "workstation_use": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(b)",
        "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation"),
    "workstation_security": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(c)",
        "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users."),
    "device_controls": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(1)",
        "Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility"),
    "disposal": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(i)",
        "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored."),
    "media_reuse": ("L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(ii)",
        "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use."),
    "unique_id": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(i)",
        "Assign a unique name and/or number for identifying and tracking user identity."),
    "emergency_access": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(ii)",
        "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency."),
    "encryption_addressable": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iv)",
        "Implement a mechanism to encrypt and decrypt electronic protected health information."),
    "audit_controls": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(b)",
        "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information."),
    "authentication": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(d)",
        "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed."),
    "transmission_security": ("L1-fed-ecfr-45cfr164", "45 CFR 164.312(e)(1)",
        "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network."),
    "documentation": ("L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(1)",
        "Maintain the policies and procedures implemented to comply with this subpart in written (which may be electronic) form"),
    "six_years": ("L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(i)",
        "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later."),
    "privacy_official": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(a)(1)(i)",
        "A covered entity must designate a privacy official who is responsible for the development and implementation of the policies and procedures of the entity."),
    "privacy_training": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(b)(1)",
        "A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart and subpart D of this part"),
    "privacy_sanctions": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(e)(1)",
        "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity"),
    "privacy_complaints": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(d)(1)",
        "A covered entity must provide a process for individuals to make complaints concerning the covered entity's policies and procedures required by this subpart and subpart D of this part"),
    "privacy_safeguards": ("L1-fed-ecfr-45cfr164", "45 CFR 164.530(c)(1)",
        "A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information."),
    "minimum_necessary": ("L1-fed-ecfr-45cfr164", "45 CFR 164.502(b)(1)",
        "A covered entity or business associate must make reasonable efforts to limit protected health information to the minimum necessary to accomplish the intended purpose of the use, disclosure, or request."),
    "privacy_notice": ("L1-fed-ecfr-45cfr164", "45 CFR 164.520(b)(1)",
        "The covered entity, including any covered entity receiving or maintaining records subject to 42 U.S.C. 290dd-2, must provide a notice that is written in plain language"),
    "access_30": ("L1-fed-ecfr-45cfr164", "45 CFR 164.524(b)(2)(i)",
        "the covered entity must act on a request for access no later than 30 days after receipt of the request as follows."),
    "access_extension": ("L1-fed-ecfr-45cfr164", "45 CFR 164.524(b)(2)(ii)",
        "the covered entity may extend the time for such actions by no more than 30 days"),
    "breach_definition": ("L1-fed-ecfr-45cfr164", "45 CFR 164.402(2)",
        "an acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E is presumed to be a breach unless the covered entity or business associate"),
    "breach_deadline": ("L1-fed-ecfr-45cfr164", "45 CFR 164.404(b)",
        "without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "breach_content": ("L1-fed-ecfr-45cfr164", "45 CFR 164.404(c)(1)",
        "A brief description of what happened, including the date of the breach and the date of the discovery of the breach, if known;"),
    "secretary_breaches": ("L1-fed-ecfr-45cfr164", "45 CFR 164.408(c)",
        "not later than 60 days after the end of each calendar year, provide the notification required by paragraph (a) of this section"),
    "baa_contract": ("L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(A)",
        "Not use or further disclose the information other than as permitted or required by the contract or as required by law;"),
    "baa_subcontractors": ("L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(D)",
        "ensure that any subcontractors that create, receive, maintain, or transmit protected health information on behalf of the business associate agree to the same restrictions and conditions"),
    "baa_incidents": ("L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(C)",
        "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410."),
    "baa_return": ("L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(J)",
        "At termination of the contract, if feasible, return or destroy all protected health information received from, or created or received by the business associate"),
    "part2_security": ("L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)",
        "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures"),
    "part2_breach": ("L1-fed-ecfr-42cfr2", "42 CFR 2.16(b)",
        "The provisions of 45 CFR part 160 and subpart D of 45 CFR part 164 shall apply to part 2 programs with respect to breaches of unsecured records"),
    "part2_scope": ("L1-fed-ecfr-42cfr2", "42 CFR 2.12(b)(3)",
        "It is supported by funds provided by any department or agency of the United States by being a recipient of federal financial assistance in any form"),
    "part2_notice": ("L1-fed-ecfr-42cfr2", "42 CFR 2.22(a)",
        "At the time of admission to a part 2 program or, in the case that a patient does not have capacity upon admission to understand their medical status, as soon thereafter as the patient attains such capacity"),
    "part2_access": ("L1-fed-ecfr-42cfr2", "42 CFR 2.23(a)",
        "These regulations do not prohibit a part 2 program from giving a patient access to their own records, including the opportunity to inspect and copy any records"),
    "part2_restrictions": ("L1-fed-ecfr-42cfr2", "42 CFR 2.26(a)(6)",
        "A part 2 program must agree to the request of a patient to restrict disclosure of records about the patient to a health plan"),
    "tx181_training": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code §181.101(b)",
        "An employee of a covered entity must complete training described by Subsection (a) not later than the 90th day after the date the employee is hired by the covered entity."),
    "tx181_ehr_access": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code §181.102(a)",
        "not later than the 15th business day after the date the health care provider receives a written request from a person for the person's electronic health record"),
    "tx181_instructions": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code §181.105(a)",
        "a covered entity shall prominently post on the entity's Internet website and at any entity facility detailed instructions for a consumer to"),
    "tx181_public": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code §181.006",
        "an individual's protected health information is not public information and is not subject to disclosure under Chapter 552, Government Code."),
    "tx181_electronic_disclosure": ("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code §181.154(a)",
        "A covered entity shall provide notice to an individual for whom the covered entity creates or receives protected health information if the individual's protected health information is subject to electronic disclosure."),
    "tx183_storage": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code §183.002(a)",
        "A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States."),
    "tx183_access": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code §183.002(b)",
        "the electronic health record information of this state's residents, other than open data, is accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations."),
    "tx183_safeguards": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code §183.002(c)",
        "Each covered entity shall implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information."),
    "tx183_ai": ("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code §183.005",
        "A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients."),
    "tx241_records": ("L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code §241.103(a)-(c)",
        "A hospital may authorize the disposal of any medical record on or after the 10th anniversary of the date on which the patient who is the subject of the record was last treated in the hospital."),
    "tx241_access": ("L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code §241.154(a)",
        "not later than the 15th day after the date the request and payment authorized under Subsection (b) are received"),
    "tx241_safeguards": ("L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code §241.155",
        "A hospital shall adopt and implement reasonable safeguards for the security of all health care information it maintains."),
    "tmb_records": ("L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code §163.2(c)(1)",
        "The standard retention period is at least seven years from the date of last treatment by the physician or longer if required by other federal or state law."),
    "tmb_minor_records": ("L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code §163.2(c)(2)",
        "The retention period for a patient under 18 years old is until the patient reaches age 21 years old or seven years from the date of last treatment, whichever is longer."),
    "schedule_hr_hospital": ("L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, Part 3, HR4800-04",
        "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later."),
    "schedule_hr_rhc": ("L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4750-12b",
        "Freestanding Rural Health Clinics (RHCs). | 6 years."),
    "schedule_hr_rhc_medicare": ("L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4800-04",
        "7 years from date of last entry."),
    "schedule_gr_hold": ("L3-tx-tslac-local-schedule-gr-records-common-to-all", "13 Tex. Admin. Code §7.126, Introduction",
        "A local government record whose retention period has expired may not be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated"),
    "schedule_gr_security_logs": ("L3-tx-tslac-local-schedule-gr-records-common-to-all", "13 Tex. Admin. Code §7.126, Part 5, GR5825-01b",
        "Records used to control and monitor the security of a system and its data, including vulnerability scans, intrusion tests, malicious code detection tests, threat and risk assessments, technical security reviews, patch management logs, intrusion detection logs, firewall logs, and related records. | AV."),
    "local_records_definition": ("L3-tx-localgov-ch201-records-general", "Tex. Local Gov't Code §201.003(7)-(8)",
        "any other special-purpose district or authority."),
    "local_records_program": ("L3-tx-localgov-ch203-records-management-local-govts", "Tex. Local Gov't Code §203.021(1)",
        "establish, promote, and support an active and continuing program for the efficient and economical management of all local government records;"),
    "pia_electronic": ("L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code §552.002(a-2)",
        "The definition of \"public information\" provided by Subsection (a) applies to and includes any electronic communication created, transmitted, received, or maintained on any device if the communication is in connection with the transaction of official business."),
    "pia_sensitive": ("L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code §552.002(d)",
        "\"Protected health information\" as defined by Section 181.006, Health and Safety Code, is not public information and is not subject to disclosure under this chapter."),
    "oma_district": ("L3-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code §551.001(3)(H)",
        "the governing board of a special district created by law;"),
    "chapter281": ("L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code §281.002(a)",
        "A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district"),
    "chapter282": ("L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less", "Tex. Health & Safety Code §282.002(a)",
        "The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts."),
    "eastland_enabling": ("L3-tx-sdlc-ch1023-eastland-memorial-hospital-district", "Tex. Spec. Dist. Local Laws Code §1023.003",
        "The district is a public entity performing an essential public function."),
    "runnels_enabling": ("L3-tx-sdlc-ch1073-north-runnels-county-hospital-district", "Tex. Spec. Dist. Local Laws Code §1073.104(b)",
        "The hospital system may include: (1) a medical care system; (2) rural health clinics;"),
    "hospital_retention_federal": ("L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(1)",
        "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years."),
    "cah_retention": ("L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(c)",
        "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding."),
    "cah_emergency_tests": ("L1-fed-ecfr-42cfr485", "42 CFR 485.542(d)(2)",
        "The CAH must conduct exercises to test the emergency plan at least twice per year."),
    "hospital_emergency_plan": ("L1-fed-ecfr-42cfr482", "42 CFR 482.15(a)",
        "The hospital must develop and maintain an emergency preparedness plan that must be reviewed, and updated at least every 2 years."),
    "cyber_local_scope": ("L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code §2063.302(a)",
        "A state agency or local government that owns, licenses, or maintains computerized data that includes sensitive personal information, confidential information, or information the disclosure of which is regulated by law"),
    "cyber_48_hours": ("L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code §2063.302(a)(2)",
        "not later than 48 hours after the discovery of the cybersecurity incident, notify"),
    "cyber_10_days": ("L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code §2063.302(b)",
        "Not later than the 10th business day after the date of the eradication, closure, and recovery from a cybersecurity incident"),
    "ai_local_notice": ("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code §2054.711(a)",
        "Each state agency and local government deploying or using an artificial intelligence system that is public-facing or that is a controlling factor in a consequential decision shall include a standardized notice"),
    "ai_local_exception": ("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code §2054.711(c)",
        "any health care service by an academic medical center, state owned hospital, public hospital or hospital district organized under Article IX of the Texas Constitution or under Texas Health and Safety Code"),
    "traiga_exclusion": ("L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code §552.001(3)",
        "The term does not include: (A) a hospital district created under the Health and Safety Code or Article IX, Texas Constitution;"),
    "proposed_security": ("L1-fr-proposed-2024-30983-hipaa-security-nprm", "90 FR 898, proposed rule",
        "The Department proposes to define “risk” as the extent to which the confidentiality, integrity, or availability of ePHI is threatened by a potential circumstance or event."),
    "future_access_15": ("L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "91 FR 74848, 45 CFR 164.524(b)(2)(i)",
        "as soon as practicable, but no later than 15 calendar days after receipt of an individual's request"),
}


def citation(key):
    """Return a citation only if its source ID and quote length are valid."""
    item = C.get(key)
    if not item:
        return None
    source_id, section, quote = item
    words = re.findall(r"\S+", quote)
    if source_id not in VALID_SOURCE_IDS or not 8 <= len(words) <= 40:
        return None
    return {"source_id": source_id, "section": section, "quote": quote}


def valid_citations(keys):
    return [c for c in (citation(k) for k in keys) if c is not None]


TYPE_NAMES = {
    "privacy": "HIPAA privacy policies and procedures (privacy manual)",
    "baa": "business associate agreement",
    "sanctions": "workforce sanctions policy",
    "identity": "user identification and authentication policy",
    "audit": "audit logging and review policy",
    "workstation": "workstation and device use policy",
    "breach": "breach notification policy",
    "incident": "security incident response policy",
    "backup": "data backup policy",
    "contingency": "contingency planning (disaster recovery / emergency mode) policy",
    "records": "patient access to health records and medical records retention / destruction policy",
}

TYPE_MARKERS = {
    "privacy": [
        r"\bprivacy manual\b", r"\bprivacy polic(?:y|ies)\b",
        r"\bnotice of privacy practices\b", r"\bHIPAA privacy\b",
    ],
    "baa": [r"\bbusiness associate agreement\b", r"\bBAA\b"],
    "sanctions": [r"\bworkforce sanctions?\b", r"\bsanction polic(?:y|ies)\b",
                  r"\bdisciplin(?:e|ary).*HIPAA\b"],
    "identity": [r"\buser identification\b", r"\bauthentication polic(?:y|ies)\b",
                 r"\bunique user IDs?\b", r"\buser accounts?\b"],
    "audit": [r"\baudit log(?:ging)?\b", r"\blog review\b",
              r"\binformation system activity review\b"],
    "workstation": [r"\bworkstation (?:and|/|&) device\b", r"\bdevice use polic(?:y|ies)\b",
                    r"\bworkstation use\b"],
    "breach": [r"\bbreach notification\b", r"\bnotification of breach(?:es)?\b"],
    "incident": [r"\bsecurity incident response\b", r"\bincident response plan\b",
                 r"\bsecurity incident polic(?:y|ies)\b"],
    "backup": [r"\bdata backup polic(?:y|ies)\b", r"\bbackup and recovery\b",
               r"\bbackup polic(?:y|ies)\b"],
    "contingency": [r"\bcontingency plan(?:ning)?\b", r"\bdisaster recovery\b",
                    r"\bemergency mode operation\b"],
    "records": [r"\bmedical records? retention\b", r"\bpatient access to health records\b",
                r"\bmedical records? destruction\b", r"\bpatient access\b.*\bmedical records?\b"],
}


def classify(text):
    scores = {}
    lower = text.lower()
    for name, markers in TYPE_MARKERS.items():
        scores[name] = sum(bool(re.search(p, lower, re.I)) for p in markers)
    # Contextual markers support classification without treating every mention
    # of a legal term as a policy title.
    extras = {
        "privacy": [r"\bminimum necessary\b", r"\bprivacy officer\b", r"\bpatient rights\b"],
        "baa": [r"\bsubcontractor\b", r"\bpermitted uses and disclosures\b"],
        "sanctions": [r"\bworkforce member\b.*\bsanction", r"\bdisciplinary action\b"],
        "identity": [r"\bunique identifier\b", r"\blog-in attempts?\b", r"\bpassword management\b"],
        "audit": [r"\baudit trail\b", r"\baccess report\b", r"\bsystem activity\b"],
        "workstation": [r"\bautomatic logoff\b", r"\bmedia sanitization\b"],
        "breach": [r"\b60 (?:calendar )?days\b.*\bbreach\b", r"\bunsecured (?:PHI|protected health information)\b"],
        "incident": [r"\bmitigate\b.*\bsecurity incident\b", r"\broot cause\b.*\bincident\b"],
        "backup": [r"\bretrievable exact copies\b", r"\brestore.*data\b"],
        "contingency": [r"\bemergency preparedness\b", r"\bcontinuity of operations\b"],
        "records": [r"\bdesignated record set\b", r"\bretention period\b.*\bpatient\b",
                    r"\b10 years\b.*\bpatient\b"],
    }
    for name, markers in extras.items():
        if scores[name] and any(re.search(p, lower, re.I) for p in markers):
            scores[name] += 1
    return [name for name, score in scores.items() if score >= 1]


def words_with_spans(s):
    return list(re.finditer(r"\S+", s))


def clipped_quote(text, start=None, end=None, max_words=40):
    """Return a contiguous verbatim document span of no more than max_words."""
    if not text.strip():
        return ""
    if start is None:
        start, end = 0, 0
    start = max(0, min(len(text), start))
    end = max(start, min(len(text), end if end is not None else start))
    spans = words_with_spans(text)
    if not spans:
        return ""
    hit = next((i for i, m in enumerate(spans) if m.start() <= start <= m.end()), None)
    if hit is None:
        hit = next((i for i, m in enumerate(spans) if m.start() >= start), 0)
    half = max_words // 2
    lo = max(0, hit - half)
    hi = min(len(spans), lo + max_words)
    lo = max(0, hi - max_words)
    return text[spans[lo].start():spans[hi - 1].end()]


def anchor_quote(text, selected_types):
    if not text.strip():
        return ""
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return clipped_quote(text)
    needles = []
    for t in selected_types:
        needles.extend(TYPE_MARKERS.get(t, []))
    for line in lines:
        if any(re.search(p, line, re.I) for p in needles):
            return clipped_quote(line)
    return clipped_quote(lines[0])


def make_rule(topic, good, federal=(), texas=(), analysis="", action="",
              category="gap", severity="medium", needs_attorney=False,
              bad=(), applicability=None, only_if=None):
    return {
        "topic": topic, "good": good, "federal": list(federal),
        "texas": list(texas), "analysis": analysis, "action": action,
        "category": category, "severity": severity,
        "needs_attorney": needs_attorney, "bad": list(bad),
        "applicability": applicability, "only_if": only_if,
    }


RULES = {
    "privacy": [
        make_rule("Minimum-necessary and role-limited use",
            [r"\bminimum necessary\b", r"\bminimum amount\b", r"\brole[- ]based access\b"],
            ["minimum_necessary", "access_management"], ["tx183_access"],
            "The policy addresses minimum-necessary or role-limited access. This is text-level consistency, not evidence that access controls operate effectively.",
            "Retain the rule and verify that access roles and disclosure criteria are documented and implemented.",
            category="overlap", severity="none"),
        make_rule("Privacy notice and individual-facing information",
            [r"\bnotice of privacy practices\b", r"\bprivacy notice\b"],
            ["privacy_notice"], ["tx181_instructions"],
            "The policy text refers to a privacy notice. Confirm that the actual notice and consumer-facing access and complaint instructions are current and available.",
            "Maintain the current notice and verify that the posted instructions identify records requests, the regulator, and complaint filing.",
            category="overlap"),
        make_rule("Privacy official and complaint contact",
            [r"\bprivacy official\b", r"\bprivacy officer\b", r"\bcomplaint contact\b",
             r"\bcontact person\b"],
            ["privacy_official", "privacy_complaints"], [],
            "The policy should identify responsibility for privacy-policy implementation and a process for receiving privacy complaints.",
            "Identify the privacy official and complaint contact, and document the complaint process and disposition.",
            severity="medium"),
        make_rule("Privacy workforce training",
            [r"\bprivacy training\b", r"\btrain(?:ing)? all (?:members|employees|workforce)\b",
             r"\btraining.*protected health information\b"],
            ["privacy_training"], ["tx181_training"],
            "The text addresses privacy training. Texas also sets a 90-day deadline for employee training and requires a signed completion statement retained six years.",
            "State the applicable onboarding and change-in-law deadlines and retain the required signed training statements.",
            category="texas_stricter"),
        make_rule("Privacy sanctions",
            [r"\bprivacy sanctions?\b", r"\bappropriate sanctions\b", r"\bdisciplin(?:e|ary).*privacy\b"],
            ["privacy_sanctions"], [],
            "The policy addresses sanctions for privacy-policy violations.",
            "Retain a documented, consistently applied sanction process and its records.",
            severity="medium"),
        make_rule("Electronic disclosure notice and authorization",
            [r"\belectronic disclosure\b", r"\belectronic exchange\b.*\bPHI\b",
             r"\bseparate authorization\b"],
            ["privacy_safeguards"], ["tx181_electronic_disclosure"],
            "Texas requires notice when PHI is subject to electronic disclosure; specified treatment, payment, and operations disclosures are exceptions to the separate-authorization rule.",
            "State the notice rule and its statutory exceptions; do not require authorization where an applicable exception governs.",
            category="texas_stricter", needs_attorney=True),
        make_rule("Governmental-unit PHI and public-information requests",
            [r"\bpublic information\b", r"\bChapter 552\b", r"\bPIA\b", r"\bpublic records?\b"],
            ["privacy_safeguards"], ["tx181_public", "pia_sensitive"],
            "The policy addresses public-information handling. PHI held by a governmental covered entity is not public under the cited Texas provisions, but other records may remain subject to the Act.",
            "Require case-by-case legal review of requests and separate PHI from records that may be public.",
            category="overlap", needs_attorney=True),
        make_rule("Conditional Part 2 privacy requirements",
            [r"\bPart 2\b", r"\bsubstance use disorder\b", r"\bSUD\b"],
            ["part2_security", "part2_notice"], [],
            "Part 2 requirements depend on whether the specific service is a federally assisted Part 2 program; the document alone may not resolve that status.",
            "Have counsel confirm program status and, if Part 2 applies, align notices and protections with Part 2.",
            category="applicability_question", severity="low", needs_attorney=True,
            only_if=r"\bPart 2\b|\bsubstance use disorder\b|\bSUD\b"),
    ],
    "baa": [
        make_rule("Permitted and prohibited business-associate uses",
            [r"\bpermitted and required uses\b", r"\bnot use or further disclose\b",
             r"\bpermitted uses and disclosures\b"],
            ["baa_contract"], [],
            "The agreement should limit the business associate to contract-authorized uses and disclosures or those required by law.",
            "Specify permitted uses, prohibit unauthorized further disclosure, and preserve required-by-law treatment.",
            severity="high"),
        make_rule("Security safeguards and Security Rule compliance",
            [r"\bsecurity safeguards\b", r"\bappropriate safeguards\b", r"\bSecurity Rule\b"],
            ["security_general", "security"], ["tx183_safeguards"],
            "The agreement addresses safeguards; confirm that electronic PHI is protected and that the agreement does not substitute for the district's own compliance.",
            "Require appropriate safeguards and verify that both parties' responsibilities are explicit.",
            category="overlap"),
        make_rule("Subcontractor flow-down",
            [r"\bsubcontractor\b", r"\bdownstream\b"],
            ["baa_subcontractors"], [],
            "The agreement mentions subcontractors. HIPAA requires the same restrictions and conditions to flow to applicable subcontractors.",
            "Require written downstream agreements with the same applicable restrictions and safeguards.",
            severity="high"),
        make_rule("Security-incident and breach reporting",
            [r"\bsecurity incident\b", r"\bbreach notification\b", r"\breport.*breach\b"],
            ["baa_incidents", "breach_deadline"], [],
            "The agreement addresses incident or breach reporting. The contract may set an earlier incident-reporting deadline; HIPAA's outer breach deadline remains 60 days.",
            "State the incident-reporting trigger, recipient, content, and prompt contractual deadline; retain the statutory breach ceiling.",
            severity="high"),
        make_rule("Return or destruction at termination",
            [r"\breturn or destroy\b", r"\bdestruction of PHI\b", r"\btermination.*records\b"],
            ["baa_return"], [],
            "The agreement addresses disposition at termination; HIPAA requires return or destruction when feasible and continuing protection when it is not.",
            "Specify return or destruction, no retained copies where feasible, and continuing protections if disposition is infeasible.",
            severity="medium"),
        make_rule("Business-associate access, amendment, and accounting duties",
            [r"\baccess request\b", r"\bamendment\b", r"\baccounting of disclosures\b"],
            ["baa_contract"], [],
            "A BAA may need to allocate delegated Privacy Rule duties, including access, amendment, and accounting support.",
            "Allocate operational responsibilities while keeping the covered entity's ultimate compliance responsibility clear.",
            severity="medium"),
        make_rule("Governmental-entity alternative arrangement",
            [r"\bmemorandum of understanding\b", r"\bMOU\b", r"\bgovernmental entities\b"],
            ["baa_contract"], [],
            "The corpus permits an alternative governmental arrangement in the specified circumstances; the agreement's legal form depends on both parties' status.",
            "If both parties are governmental entities, have counsel confirm that the written arrangement meets the applicable HIPAA objectives.",
            category="applicability_question", severity="low", needs_attorney=True),
    ],
    "sanctions": [
        make_rule("Security sanctions for workforce violations",
            [r"\bsanction\b", r"\bdisciplin(?:e|ary)\b", r"\bconsequences?\b"],
            ["security_sanctions"], [],
            "HIPAA requires appropriate sanctions for workforce members who fail to comply with security policies.",
            "State that appropriate sanctions apply to security-policy violations and document sanctions when imposed.",
            severity="high"),
        make_rule("Privacy and breach-rule sanctions",
            [r"\bprivacy sanctions?\b", r"\bprivacy policy violation\b", r"\bbreach.*disciplin"],
            ["privacy_sanctions"], [],
            "The Privacy and Breach Notification Rules also require appropriate workforce sanctions for applicable violations.",
            "Cover privacy and breach-policy violations as well as security violations.",
            severity="medium"),
        make_rule("Sanction documentation and retention",
            [r"\bdocument.*sanction\b", r"\bsanction.*record\b", r"\bretain.*sanction\b"],
            ["six_years", "documentation"], [],
            "HIPAA documentation requirements generally apply to documented sanctions and require six-year retention.",
            "Document the action and retain the supporting HIPAA documentation for the required period.",
            severity="medium"),
    ],
    "identity": [
        make_rule("Unique user identification",
            [r"\bunique (?:user )?(?:id|identifier|identification)\b", r"\bindividual user account\b"],
            ["unique_id"], ["tx183_access"],
            "The policy addresses unique user identification, a required HIPAA technical safeguard.",
            "Assign and maintain an individual identifier for each user; prohibit shared accounts where they defeat attribution.",
            severity="high"),
        make_rule("Person or entity authentication",
            [r"\bauthenticat(?:e|ion|ing)\b", r"\bverify.*identity\b"],
            ["authentication"], [],
            "The policy addresses identity verification before system access.",
            "Specify how a user or entity is authenticated before access is granted.",
            severity="high"),
        make_rule("Access authorization and review",
            [r"\bauthoriz(?:e|ation|ed).*access\b", r"\baccess rights\b", r"\bleast privilege\b",
             r"\brole[- ]based\b"],
            ["access_management"], ["tx183_access"],
            "The text addresses authorization or role-limited access. Review and modify access as duties change.",
            "Document role-based access approval, review, modification, and termination procedures.",
            category="overlap"),
        make_rule("Emergency access",
            [r"\bemergency access\b", r"\bbreak[- ]glass\b"],
            ["emergency_access"], [],
            "The policy addresses obtaining necessary ePHI during an emergency.",
            "Define and test an emergency-access procedure that preserves accountability.",
            severity="medium"),
        make_rule("Password and login protections",
            [r"\bpassword\b", r"\blog-in attempts?\b", r"\blogin\b"],
            ["password_management", "login_monitoring"], [],
            "The policy mentions password or login controls. Current HIPAA calls for password management and monitoring procedures but does not make every proposed NPRM control binding.",
            "Specify password safeguarding and login monitoring; do not label proposed MFA or lockout provisions as current law.",
            severity="medium"),
        make_rule("Texas EHR access limitation",
            [r"\baccess\b", r"\bauthoriz(?:e|ation|ed)\b", r"\brole[- ]based\b"],
            ["tx183_access"], [],
            "Texas separately limits access to resident EHR information to people who need it for employment duties related to treatment, payment, or health care operations.",
            "Align access roles with job duties and review access under the Texas EHR rule.",
            category="texas_stricter"),
    ],
    "audit": [
        make_rule("Technical audit controls",
            [r"\baudit controls?\b", r"\baudit trail\b", r"\bsystem logs?\b"],
            ["audit_controls"], [],
            "The text addresses recording and examining activity in systems that contain or use ePHI.",
            "Specify mechanisms that record and examine relevant system activity.",
            severity="high"),
        make_rule("Regular information-system activity review",
            [r"\bregular(?:ly)? review\b.*\b(log|audit|activity|access)\b",
             r"\breview.*audit logs?\b", r"\baccess reports?\b"],
            ["audit_review"], ["schedule_gr_security_logs"],
            "HIPAA requires regular review of activity records. Texas local retention rules list system-security records and assign the schedule's AV disposition.",
            "Set a risk-appropriate review cadence and a records-schedule-compliant retention/disposition process.",
            category="overlap"),
        make_rule("Documented review and records availability",
            [r"\bdocument.*review\b", r"\breview.*document\b", r"\bretain.*logs?\b"],
            ["documentation", "six_years", "audit_review"], ["schedule_gr_hold"],
            "HIPAA requires written security documentation; Texas records rules also require preserving records during specified pending actions.",
            "Document reviews, retain required compliance records, and suspend destruction when a hold applies.",
            severity="medium"),
        make_rule("Audit-log retention is not a universal HIPAA fixed period",
            [r"\b(?:retain|retention).*logs?\b", r"\baudit log.*(?:years|months|days)\b"],
            ["audit_controls"], ["schedule_gr_security_logs"],
            "The corpus does not establish one fixed HIPAA retention period for every audit log; the Texas schedule assigns security-system records AV.",
            "Identify the applicable records series and set a defensible period; do not treat HIPAA's six-year policy-document rule as a universal log-retention period.",
            category="overlap", severity="low"),
    ],
    "workstation": [
        make_rule("Workstation-use rules",
            [r"\bworkstation use\b", r"\bproper functions\b", r"\bphysical attributes\b"],
            ["workstation_use"], [],
            "The policy should specify permitted workstation functions, manner of use, and relevant surroundings.",
            "Define acceptable workstation use by device or workstation class.",
            severity="high"),
        make_rule("Physical workstation security",
            [r"\bworkstation security\b", r"\bphysical safeguards?\b", r"\bprivacy screen\b",
             r"\bsecure.*workstation\b"],
            ["workstation_security"], [],
            "The policy addresses physical safeguards restricting workstation access to authorized users.",
            "Specify physical protections for workstations that access ePHI.",
            severity="high"),
        make_rule("Device movement, disposal, and media reuse",
            [r"\bdevice controls?\b", r"\bmedia sanitiz", r"\bdisposal\b", r"\bre-use\b",
             r"\breuse\b"],
            ["device_controls", "disposal", "media_reuse"], [],
            "The policy addresses device/media controls. Disposal and removal of ePHI before media reuse are required specifications.",
            "Cover device movement, secure disposal, and removal of ePHI before reuse.",
            severity="high"),
        make_rule("Encryption assessment",
            [r"\bencrypt(?:ion|ed|ing)\b", r"\bdecryption\b"],
            ["encryption_addressable"], [],
            "Encryption is an addressable specification under the current Security Rule: assess reasonableness and appropriateness, document a decision, and implement an equivalent alternative when appropriate.",
            "Document the encryption assessment and any alternative measure; do not describe the 2024 proposed blanket encryption rule as current law.",
            category="overlap", severity="medium"),
        make_rule("Texas U.S.-storage and EHR access safeguards",
            [r"\bcloud\b", r"\bUnited States\b", r"\bU\.S\.\b", r"\baccess control\b",
             r"\baccess\b"],
            ["tx183_storage", "tx183_access", "tx183_safeguards"], [],
            "Texas requires covered-entity EHRs under the entity's control to be maintained in the United States and access to be limited to workers with qualifying duties.",
            "Verify storage geography, cloud/subcontractor arrangements, and role-limited access.",
            category="texas_stricter", severity="high"),
    ],
    "breach": [
        make_rule("HIPAA breach presumption and risk assessment",
            [r"\brisk assessment\b", r"\blow probability\b", r"\bbreach presumption\b"],
            ["breach_definition"], [],
            "An impermissible use or disclosure is presumed to be a breach unless the covered entity or business associate demonstrates a low probability of compromise under the required assessment.",
            "State the presumption, assessment responsibility, documentation, and notification decision process.",
            severity="high"),
        make_rule("Individual-notification deadline",
            [r"\bnotify\b", r"\bnotification\b", r"\bnotice\b"],
            ["breach_deadline"], ["cyber_48_hours"],
            "HIPAA requires notice without unreasonable delay and no later than 60 calendar days after discovery. The Texas cybersecurity-incident notice to the Cyber Command has a separate 48-hour clock.",
            "Keep the 60-day HIPAA ceiling and separately address applicable Texas incident reporting.",
            category="overlap", severity="high",
            bad=[r"(?:no later than|within|not exceed(?:ing)?|maximum of)\s*(?:6[1-9]|[7-9]\d|\d{3,})\s*(?:calendar\s+)?days"]),
        make_rule("Required notice content and delivery",
            [r"\bwhat happened\b", r"\btypes of information\b", r"\bcontact information\b",
             r"\bplain language\b", r"\bnotice content\b"],
            ["breach_content"], [],
            "The policy should capture the required core notice information and plain-language requirement.",
            "Include incident facts, data types, protective steps, response actions, and contact procedures in plain language.",
            severity="medium"),
        make_rule("Business-associate breach reporting",
            [r"\bbusiness associate\b", r"\bsubcontractor\b", r"\bvendor\b"],
            ["baa_incidents", "breach_deadline"], [],
            "A business associate must report a discovered breach to the covered entity; contractual incident reporting may be earlier.",
            "Specify who reports, to whom, what information is supplied, and how follow-up information is provided.",
            severity="high"),
        make_rule("Texas local-government cybersecurity reporting",
            [r"\bcybersecurity incident\b", r"\bTexas Cyber Command\b", r"\b48 hours\b",
             r"\b10th business day\b"],
            ["cyber_local_scope", "cyber_48_hours", "cyber_10_days"], [],
            "The stated entity is a local government and this chapter covers qualifying computerized data; it provides separate initial and post-recovery reporting deadlines.",
            "Add the 48-hour Command notice and post-recovery report where the statutory trigger applies.",
            category="texas_stricter", severity="high"),
        make_rule("Part 2 breach notification, if applicable",
            [r"\bPart 2\b", r"\bSUD\b", r"\bsubstance use disorder\b"],
            ["part2_breach", "part2_security"], [],
            "If this is a Part 2 program, HIPAA breach-notification provisions apply to breaches of unsecured Part 2 records in the same manner as to covered entities.",
            "Confirm Part 2 applicability and include its breach workflow if applicable.",
            category="applicability_question", severity="medium", needs_attorney=True,
            only_if=r"\bPart 2\b|\bSUD\b|\bsubstance use disorder\b"),
    ],
    "incident": [
        make_rule("Identify, respond, mitigate, and document incidents",
            [r"\bidentify\b.*\bsecurity incident\b", r"\brespond\b.*\bsecurity incident\b",
             r"\bmitigat", r"\bdocument.*incident\b"],
            ["incident_response"], [],
            "HIPAA requires response to suspected or known incidents, practicable mitigation, and documentation of incidents and outcomes.",
            "Cover identification, escalation, containment or mitigation, documentation, and outcome tracking.",
            severity="high"),
        make_rule("Incident reporting channel and responsibilities",
            [r"\breport.*incident\b", r"\bincident reporting\b", r"\bsecurity official\b",
             r"\bresponse team\b"],
            ["security_official", "incident_response"], [],
            "The policy should identify responsible officials and provide a usable reporting and response route.",
            "Name accountable roles and specify how workforce and vendors report suspected incidents.",
            severity="medium"),
        make_rule("Texas Cyber Command reporting clocks",
            [r"\b48 hours\b", r"\b10th business day\b", r"\bCyber Command\b",
             r"\bcybersecurity incident\b"],
            ["cyber_local_scope", "cyber_48_hours", "cyber_10_days"], [],
            "Texas law can require a local government to notify the Command within 48 hours and provide a post-recovery report within 10 business days.",
            "Incorporate both reporting points when the statutory trigger applies.",
            category="texas_stricter", severity="high"),
        make_rule("Incident-response records and holds",
            [r"\bincident report\b", r"\bretain\b.*\bincident\b", r"\blitigation hold\b",
             r"\bpublic information request\b"],
            ["documentation", "six_years"], ["schedule_gr_hold"],
            "HIPAA documentation rules and Texas records-law holds may both affect incident records; their retention periods are not interchangeable.",
            "Classify incident records, retain HIPAA documentation, and suspend disposal for pending legal or public-information matters.",
            category="overlap", severity="medium"),
    ],
    "backup": [
        make_rule("Retrievable exact copies of ePHI",
            [r"\bretrievable\b", r"\bexact cop(?:y|ies)\b", r"\bdata backup\b",
             r"\bbackup\b"],
            ["data_backup"], [],
            "HIPAA requires retrievable exact copies of ePHI.",
            "Define backup scope, creation, maintenance, and retrievability.",
            severity="high"),
        make_rule("Restore lost data and support emergency operation",
            [r"\brestore\b", r"\bdisaster recovery\b", r"\bemergency mode\b"],
            ["disaster_recovery", "emergency_mode"], [],
            "HIPAA separately requires procedures to restore lost data and continue critical business processes in emergency mode.",
            "Link restoration procedures to emergency-mode operations and critical clinical workflows.",
            severity="high"),
        make_rule("Backup documentation and continuity records",
            [r"\btest(?:ing)?\b", r"\bverification\b", r"\brestore test\b",
             r"\bdocument.*backup\b"],
            ["contingency_testing", "six_years"], ["schedule_gr_hold"],
            "The current HIPAA text makes contingency-plan testing addressable; documentation that is required under HIPAA is generally retained for six years.",
            "Document tests and decisions, and preserve records subject to legal or public-information holds.",
            category="overlap", severity="medium"),
    ],
    "contingency": [
        make_rule("Emergency contingency plan",
            [r"\bcontingency plan\b", r"\bemergency plan\b", r"\bdisaster plan\b"],
            ["contingency"], ["schedule_gr_hold"],
            "HIPAA requires a contingency plan for emergencies that damage systems containing ePHI.",
            "Maintain a plan covering relevant emergencies, assigned responsibilities, and implementation triggers.",
            severity="high"),
        make_rule("Disaster recovery and emergency mode",
            [r"\bdisaster recovery\b", r"\brestore\b", r"\bemergency mode\b"],
            ["disaster_recovery", "emergency_mode"], [],
            "The plan should address restoration of data and continued critical business processes in emergency mode.",
            "Document recovery procedures and emergency-mode workflows for critical clinical operations.",
            severity="high"),
        make_rule("Contingency testing and revision",
            [r"\btest(?:ing)?\b", r"\bexercise\b", r"\brevision\b", r"\bupdate.*plan\b"],
            ["contingency_testing"], [],
            "The current HIPAA specification calls for periodic testing and revision; the 2024 Security NPRM's more prescriptive annual tests are proposed, not current law.",
            "Set a documented, risk-appropriate testing and revision cadence without treating proposed deadlines as binding.",
            category="overlap", severity="medium"),
        make_rule("CAH emergency-preparedness exercise frequency",
            [r"\bemergency preparedness\b", r"\bexercise\b", r"\bdrill\b"],
            ["cah_emergency_tests"], [],
            "For a critical access hospital, the supplied federal rule calls for emergency-plan exercises at least twice per year.",
            "Align the policy's exercise schedule with the CAH condition of participation.",
            severity="high"),
        make_rule("Emergency plan records and preservation",
            [r"\bretain\b.*\bplan\b", r"\brecords management\b", r"\bpublic information request\b",
             r"\blitigation hold\b"],
            ["documentation", "six_years"], ["schedule_gr_hold"],
            "HIPAA security documentation and Texas local-government record-preservation rules can both apply to plans and test records.",
            "Classify versions and test records under the applicable records schedule and preserve them during holds.",
            category="overlap", severity="medium"),
    ],
    "records": [
        make_rule("Hospital medical-record retention",
            [r"\bretain\b", r"\bretention\b", r"\bdestroy\b", r"\bdestruction\b",
             r"\byears?\b"],
            ["hospital_retention_federal"], ["tx241_records", "schedule_hr_hospital"],
            "For hospital patient records, the supplied Texas schedule states 10 years after last service or until age 21, whichever is later; litigation can prevent destruction. Federal hospital rules also set a five-year floor.",
            "Use record-class-specific retention, including the Texas hospital schedule and a litigation hold; do not substitute the federal floor for the longer Texas period.",
            category="texas_stricter", severity="high",
            bad=[r"\b(?:5|6|7|8|9)\s+years?\b.*\b(?:medical|patient|record|retention)\b"]),
        make_rule("CAH clinical-record retention",
            [r"\bretain\b", r"\bretention\b", r"\bclinical records?\b", r"\byears?\b"],
            ["cah_retention"], ["schedule_hr_hospital"],
            "The CAH federal floor is six years from last entry, longer if state statute or a pending proceeding requires it; the state hospital schedule may require longer.",
            "State the longest applicable period for each record series and preserve records needed in pending proceedings.",
            category="overlap", severity="high",
            bad=[r"\b(?:5|one|1|three|3)\s+years?\b.*\b(?:record|retention|last entry)\b"]),
        make_rule("Rural health clinic retention",
            [r"\bRHC\b", r"\brural health clinic\b", r"\bretention\b", r"\bpatient records?\b"],
            ["schedule_hr_rhc_medicare"], ["schedule_hr_rhc"],
            "The supplied schedule lists six years for a freestanding RHC and seven years from last entry for Medicare-certified RHC patient records.",
            "Confirm RHC certification and whether it is freestanding or hospital-based; set the applicable schedule period for each record series.",
            category="applicability_question", severity="medium", needs_attorney=True),
        make_rule("Patient access deadlines",
            [r"\baccess\b", r"\binspect\b", r"\bcopy\b", r"\b15\b.*\bday\b",
             r"\b30\b.*\bday\b"],
            ["access_30", "access_extension"], ["tx241_access", "tx181_ehr_access"],
            "HIPAA's current access rule allows 30 days, but Texas hospital records and capable EHR requests have shorter deadlines. A 30-day policy may therefore be too long for Texas requests.",
            "Use the applicable shorter Texas deadline and preserve the single HIPAA extension only where it does not conflict with state law.",
            category="texas_stricter", severity="high",
            bad=[r"\b(?:30|45|60|90|120)\s+(?:calendar\s+)?days?\b"]),
        make_rule("Electronic health-record storage and access",
            [r"\bUnited States\b", r"\bU\.S\.\b", r"\bcloud\b",
             r"\brole[- ]based access\b", r"\baccess control\b"],
            ["tx183_storage", "tx183_access", "tx183_safeguards"], [],
            "Texas requires covered-entity EHRs under the entity's control to be physically maintained in the United States and limits access to qualifying employment duties.",
            "Address cloud storage location, access roles, and safeguards for EHR information.",
            category="texas_stricter", severity="high"),
        make_rule("Retention schedule, records controls, and legal holds",
            [r"\brecords management\b", r"\bretention schedule\b", r"\blitigation hold\b",
             r"\bpublic information request\b", r"\bdispose\b"],
            ["local_records_program", "schedule_gr_hold"], [],
            "A hospital district is a local government for records-management purposes; retention cannot be shortened below applicable schedules, and pending actions can suspend destruction.",
            "Use an approved records control schedule, document disposition, and apply holds for litigation, audits, and public-information requests.",
            category="overlap", severity="high"),
        make_rule("Patient-access fees and electronic copies",
            [r"\bfee\b", r"\bcost[- ]based\b", r"\belectronic cop(?:y|ies)\b",
             r"\baccess request\b"],
            ["access_30"], ["tx241_access", "tx181_ehr_access"],
            "The supplied sources address access timing and electronic form; they do not establish that every fee schedule in the policy is lawful.",
            "Have counsel verify any fee schedule against the governing Texas and federal provisions before use.",
            category="applicability_question", severity="low", needs_attorney=True),
    ],
}


COMMON_RULES = [
    make_rule("HIPAA written security-policy documentation and retention",
        [r"\bpolicy\b", r"\bprocedure\b", r"\bdocumentation\b", r"\bretain\b"],
        ["documentation", "six_years"], [],
        "HIPAA requires written security policies and generally requires the associated documentation to be retained for six years.",
        "Keep controlled versions and required documentation for the HIPAA period, measured from creation or last effective date.",
        category="overlap", severity="medium"),
    make_rule("Local-government records preservation",
        [r"\bretention\b", r"\brecords?\b", r"\bdispose\b", r"\bdestruction\b",
         r"\bpublic information\b"],
        ["schedule_gr_hold", "local_records_program"], [],
        "This policy and its implementation records may themselves be local-government records; retention and holds are separate from HIPAA documentation retention.",
        "Assign a records series and preserve records when a covered action or request is pending.",
        category="overlap", severity="medium"),
]


def get_match(text, patterns):
    for pattern in patterns:
        m = re.search(pattern, text, re.I | re.S)
        if m:
            return m
    return None


def check_deadline(rule, text):
    if not rule["bad"]:
        return None
    return get_match(text, rule["bad"])


def build_finding(rule, text, selected_types, index):
    if rule["only_if"] and not re.search(rule["only_if"], text, re.I):
        return None

    bad_match = check_deadline(rule, text)
    good_match = get_match(text, rule["good"])
    if bad_match:
        match = bad_match
        category = "conflict"
        severity = "high"
        needs_attorney = rule["needs_attorney"]
        analysis = (rule["analysis"] + " The stated deadline or value appears longer than the cited limit; "
                    "verify the triggering circumstances and correct the text.")
        action = rule["action"]
    elif good_match:
        match = good_match
        category = rule["category"] if rule["category"] != "gap" else "consistent"
        severity = "none" if category == "consistent" else rule["severity"]
        needs_attorney = rule["needs_attorney"]
        analysis = rule["analysis"]
        action = rule["action"]
    else:
        match = None
        category = rule["category"] if rule["category"] == "applicability_question" else "gap"
        severity = rule["severity"]
        needs_attorney = rule["needs_attorney"] or category == "applicability_question"
        analysis = rule["analysis"] + " The supplied policy text does not show this requirement."
        action = rule["action"]

    if match:
        plan_quote = clipped_quote(text, match.start(), match.end())
    else:
        plan_quote = anchor_quote(text, selected_types)

    if not text.strip():
        plan_quote = ""

    return {
        "id": "F" + str(index),
        "topic": rule["topic"],
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": analysis,
        "federal_citations": valid_citations(rule["federal"]),
        "texas_citations": valid_citations(rule["texas"]),
        "recommended_action": action,
        "needs_attorney": bool(needs_attorney),
    }


def applicable_rule(law, layer, applies, status, why, cite_key):
    c = citation(cite_key)
    if c is None:
        return None
    return {
        "law": law,
        "layer": layer,
        "applies": applies,
        "status": status,
        "why": why,
        "citation": c,
    }


def applicable_rules(text, selected_types):
    items = [
        applicable_rule("HIPAA Privacy Rule", "federal", "yes", "in_force",
            "The supplied facts identify the district as a HIPAA covered entity; the Privacy Rule applies to its PHI.",
            "hipaa_privacy"),
        applicable_rule("HIPAA Security Rule", "federal", "yes", "in_force",
            "The Security Rule applies to the covered entity's electronic protected health information.",
            "hipaa_security"),
        applicable_rule("HIPAA Breach Notification Rule", "federal", "yes", "in_force",
            "The breach-notification provisions apply to breaches of unsecured PHI held by the covered entity.",
            "breach_deadline"),
        applicable_rule("42 CFR Part 2", "federal", "unclear", "in_force",
            "It applies only if the relevant service is a federally assisted Part 2 program; the supplied facts say the district may operate one.",
            "part2_scope"),
        applicable_rule("Hospital Conditions of Participation", "federal", "yes", "in_force",
            "The supplied facts identify an operating hospital; the medical-record condition of participation applies to that hospital.",
            "hospital_retention_federal"),
        applicable_rule("Critical Access Hospital Conditions of Participation", "federal", "yes", "in_force",
            "The supplied facts identify a critical access hospital, including the clinical-record retention and emergency-preparedness conditions.",
            "cah_retention"),
        applicable_rule("Texas Health & Safety Code Chapter 181", "texas_privacy_ai", "yes", "in_force",
            "The district handles protected health information and is described as a covered entity; Chapter 181 applies subject to its exceptions.",
            "tx181_training"),
        applicable_rule("Texas Health & Safety Code Chapter 183", "texas_privacy_ai", "yes", "in_force",
            "Chapter 183 applies to a covered entity's electronic health records; its U.S.-storage duty applies to storage on or after January 1, 2026.",
            "tx183_storage"),
        applicable_rule("Texas Public Information Act", "texas_local_government", "yes", "in_force",
            "A hospital district is a local governmental body; public information remains subject to applicable statutory confidentiality rules.",
            "pia_electronic"),
        applicable_rule("Texas Open Meetings Act", "texas_local_government", "yes", "in_force",
            "The governing board of a special district is included in the supplied definition of governmental body.",
            "oma_district"),
        applicable_rule("Local Government Records Act", "texas_local_government", "yes", "in_force",
            "A special-purpose district is a local government and its records are governed by the Local Government Records Act.",
            "local_records_program"),
        applicable_rule("Local Schedule HR", "texas_local_government", "yes", "in_force",
            "The supplied schedule expressly covers local public hospitals and hospital districts; record-series details and RHC status matter.",
            "schedule_hr_hospital"),
        applicable_rule("Local Schedule GR", "texas_local_government", "yes", "in_force",
            "The schedule covers records common to local governments, including policy, security, and IT records.",
            "schedule_gr_hold"),
        applicable_rule("Texas Cyber Command incident reporting", "texas_local_government", "yes", "in_force",
            "A local government with qualifying computerized data must comply with the incident-notification requirements when their trigger is met.",
            "cyber_local_scope"),
        applicable_rule("Texas Health & Safety Code Chapters 281/282", "enabling_act", "unclear", "in_force",
            "Applicability depends on the district's county, population, creation route, and enabling act; those facts are not fully identified.",
            "chapter282"),
        applicable_rule("Eastland Memorial Hospital District enabling act", "enabling_act", "unclear", "in_force",
            "The supplied corpus includes this enabling act, but does not establish that the reviewed district is Eastland Memorial Hospital District.",
            "eastland_enabling"),
        applicable_rule("North Runnels County Hospital District enabling act", "enabling_act", "unclear", "in_force",
            "The supplied corpus includes this enabling act, but the reviewed district's identity and the status of any successor district are unverified.",
            "runnels_enabling"),
        applicable_rule("HIPAA 2026 coordinated-care final rule amendments", "federal", "yes",
            "final_not_yet_effective",
            "The final rule is effective January 19, 2027, with a compliance date of July 19, 2027; do not treat its amended access deadline as current before compliance.",
            "future_access_15"),
        applicable_rule("TRAIGA Chapter 552 hospital-district exclusion", "texas_privacy_ai", "yes",
            "in_force",
            "The supplied Chapter 552 definition expressly excludes a hospital district; this conclusion is limited to that chapter and does not resolve every AI law.",
            "traiga_exclusion"),
    ]
    if any(t in selected_types for t in ("identity", "workstation", "audit", "incident",
                                         "backup", "contingency", "breach")):
        items.append(applicable_rule(
            "HIPAA Security Rule NPRM", "federal", "unclear", "proposed",
            "The cited cybersecurity changes are proposed only and are not current binding requirements.",
            "proposed_security"))
    if re.search(r"\bAI\b|artificial intelligence|algorithm|automated decision", text, re.I):
        items.append(applicable_rule(
            "Texas local-government AI notice provision", "texas_privacy_ai", "unclear",
            "in_force",
            "The notice applies to a local government using public-facing AI or AI as a controlling factor in a consequential decision; the policy context must be assessed.",
            "ai_local_notice"))
    return [item for item in items if item is not None]


def analyze(text, filename):
    selected = classify(text)
    findings = []
    serial = 1

    if text.strip() and selected:
        for policy_type in selected:
            for rule in RULES[policy_type]:
                finding = build_finding(rule, text, selected, serial)
                if finding:
                    findings.append(finding)
                    serial += 1
        for rule in COMMON_RULES:
            finding = build_finding(rule, text, selected, serial)
            if finding:
                findings.append(finding)
                serial += 1

        # The 2026 amendments to HIPAA's access rule are final but not yet
        # effective/compliance-due. Report only as a forward-looking note.
        if "records" in selected:
            quote_match = get_match(text, [
                r"\b15\s+days\b", r"\b30\s+days\b", r"\baccess\b",
                r"\bdesignated record set\b"
            ])
            if quote_match:
                findings.append({
                    "id": "F" + str(serial),
                    "topic": "Future HIPAA access deadline",
                    "plan_quote": clipped_quote(text, quote_match.start(), quote_match.end()),
                    "category": "overlap",
                    "severity": "low",
                    "analysis": ("A final federal rule will shorten the HIPAA access-response deadline to 15 calendar days, "
                                 "but its compliance date is July 19, 2027. This is a prospective change, not a current-law finding."),
                    "federal_citations": valid_citations(["future_access_15"]),
                    "texas_citations": [],
                    "recommended_action": "Track the effective and compliance dates and update the policy by the applicable compliance date.",
                    "needs_attorney": False,
                })
                serial += 1

    attorney = []
    if not selected and text.strip():
        attorney.append({
            "issue": "Policy type could not be identified",
            "why": "The document did not contain enough policy-specific language to classify it among the eleven requested types.",
            "citations": [],
        })
    if "records" in selected:
        attorney.append({
            "issue": "Record-series and district-specific retention schedule",
            "why": "The governing period varies by record class, RHC status, hospital/C AH status, last-service or last-entry date, and pending holds.",
            "citations": valid_citations(["schedule_hr_hospital", "schedule_hr_rhc",
                                          "schedule_gr_hold", "cah_retention"]),
        })
    if "privacy" in selected or "breach" in selected:
        attorney.append({
            "issue": "Part 2 program status and overlapping Texas confidentiality laws",
            "why": "Whether a service is a federally assisted Part 2 program is fact-specific; mental-health, physician, and other state confidentiality rules may also apply.",
            "citations": valid_citations(["part2_scope", "part2_security", "tx181_public"]),
        })
    if re.search(r"\bAI\b|artificial intelligence|algorithm|automated decision", text, re.I):
        attorney.append({
            "issue": "AI use, disclosure, and scope of Texas AI laws",
            "why": "Determine whether the system is public-facing, a controlling factor in a consequential decision, used for diagnosis in an EHR, or within a statutory exclusion.",
            "citations": valid_citations(["ai_local_notice", "ai_local_exception",
                                          "tx183_ai", "traiga_exclusion"]),
        })
    if selected:
        attorney.append({
            "issue": "District identity, county population, and enabling act",
            "why": "The corpus includes population-based hospital-district chapters and two local enabling acts, but the reviewed district's exact legal identity is not established by the policy alone.",
            "citations": valid_citations(["chapter281", "chapter282", "eastland_enabling",
                                          "runnels_enabling"]),
        })

    type_text = ", ".join(TYPE_NAMES[t] for t in selected) if selected else "none of the eleven policy types"
    if not text.strip():
        summary = ("The input document is empty, so no policy type or policy practice could be evaluated. "
                   "The output identifies potentially applicable rules from the supplied corpus without making a compliance finding.")
    elif selected:
        summary = (f"The document was classified as: {type_text}. "
                   "Findings assess the text against the supplied excerpts only; they do not verify implementation, facts, or compliance.")
    else:
        summary = ("The document could not be confidently classified as one of the eleven policy types. "
                   "No policy-specific findings were generated; applicable entity-level rules and review limits are listed below.")

    not_in_corpus = [
        "The district's exact formation instrument, county population, legal name, and whether it is an Eastland, North Runnels, Runnels, or other district are not established by the document.",
        "Whether a particular service is a federally assisted Part 2 program depends on operational and funding facts not established by the policy.",
        "The corpus does not supply a single retention period applicable to every hospital, CAH, RHC, security log, and patient-record series; classify each record series and check the current official schedule.",
        "The corpus does not establish whether a particular record is subject to a specific litigation hold, public-information request, or other preservation trigger.",
        "Confirm the cited Texas Administrative Code text against the official current TAC before relying on it; the supplied TMB rule excerpts identify an unofficial mirror.",
    ]
    if not text.strip():
        not_in_corpus.append("The empty input contains no policy language to assess.")

    entity_analysis = (
        "The supplied facts identify a Texas political-subdivision hospital district that operates a hospital and rural health clinic and is a HIPAA covered entity. "
        "HIPAA applies to covered health care providers that conduct covered electronic transactions; Texas Chapters 181 and 183 address covered entities and EHRs, while the Public Information Act, Open Meetings Act, and Local Government Records Act cover local-government bodies and records. "
        "Part 2 is conditional on a federally assisted SUD program. Chapter 281 and Chapter 282 depend on county population and formation facts, and the particular enabling act is not confirmed."
    )

    return {
        "document_summary": summary,
        "entity_type_analysis": entity_analysis,
        "applicable_rules": applicable_rules(text, selected),
        "findings": findings,
        "attorney_review": attorney,
        "not_in_corpus": not_in_corpus,
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
    }


def main():
    if len(sys.argv) != 2:
        result = {
            "document_summary": "No single policy path was supplied, so the document could not be reviewed.",
            "entity_type_analysis": "The supplied facts identify a Texas hospital district and HIPAA covered entity; the district's exact enabling act and Part 2 status require confirmation.",
            "applicable_rules": [],
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": ["Usage requires exactly one readable POLICY.md path."],
            "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
        }
    else:
        try:
            text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
            result = analyze(text, sys.argv[1])
        except (OSError, UnicodeError) as exc:
            result = {
                "document_summary": "The supplied path could not be read, so no policy review was performed.",
                "entity_type_analysis": "The supplied facts identify a Texas hospital district and HIPAA covered entity; the district's exact enabling act and Part 2 status require confirmation.",
                "applicable_rules": [],
                "findings": [],
                "attorney_review": [],
                "not_in_corpus": [f"Input could not be read: {type(exc).__name__}."],
                "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
            }
    sys.stdout.write(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
