#!/usr/bin/env python3
"""District policy cross-walk checker.

Usage: python3 checker.py POLICY.md

Reads one UTF-8 policy document and writes one JSON object to stdout.
Standard library only. No network. Legal knowledge is embedded data.
Research tool only; not legal advice.
"""

from __future__ import annotations

import json
import re
import sys

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or "
    "certification claim. Every finding must be checked by qualified counsel "
    "against the official, current text of each law."
)

# Literal copy of the only valid source_id values.
SOURCE_ID_TABLE = """
L1-fed-ecfr-16cfr318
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
L3-tx-tslac-local-schedule-hr-public-health-hospitals
"""

SOURCE_IDS = frozenset(
    line.strip() for line in SOURCE_ID_TABLE.splitlines() if line.strip()
)

MAX_FINDINGS = 30

# ---------------------------------------------------------------------------
# Citations. Every quote is a verbatim 8-40 word span of the named source.
# ---------------------------------------------------------------------------

def C(source_id, section, quote):
    return {"source_id": source_id, "section": section, "quote": quote}


CIT = {
    "cia": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.306(a)(1)",
        "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.",
    ),
    "privacy_app": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.500(a)",
        "Except as otherwise provided herein, the standards, requirements, and implementation specifications of this subpart apply to covered entities with respect to protected health information.",
    ),
    "breach_app": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.400",
        "The requirements of this subpart shall apply with respect to breaches of protected health information occurring on or after September 23, 2009.",
    ),
    "risk_analysis": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(1)(ii)(A)",
        "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.",
    ),
    "risk_mgmt": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(1)(ii)(B)",
        "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with \u00a7 164.306(a).",
    ),
    "sanction_sec": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(1)(ii)(C)",
        "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
    ),
    "activity_review": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(1)(ii)(D)",
        "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
    ),
    "sec_official": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(2)",
        "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.",
    ),
    "termination": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(3)(ii)(C)",
        "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends",
    ),
    "workforce_sec": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(3)(i)",
        "Implement policies and procedures to ensure that all members of its workforce have appropriate access to electronic protected health information",
    ),
    "access_auth": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(4)(ii)(B)",
        "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.",
    ),
    "password": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(5)(ii)(D)",
        "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords.",
    ),
    "login_mon": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(5)(ii)(C)",
        "Log-in monitoring (Addressable). Procedures for monitoring log-in attempts and reporting discrepancies.",
    ),
    "malware": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(5)(ii)(B)",
        "Protection from malicious software (Addressable). Procedures for guarding against, detecting, and reporting malicious software.",
    ),
    "incident_resp": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(6)(ii)",
        "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    ),
    "incident_def": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.304",
        "Security incident means the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations in an information system.",
    ),
    "backup": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(A)",
        "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
    ),
    "disaster": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(B)",
        "Establish (and implement as needed) procedures to restore any loss of data.",
    ),
    "emode": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(C)",
        "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
    ),
    "test_cont": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(D)",
        "Implement procedures for periodic testing and revision of contingency plans.",
    ),
    "criticality": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(E)",
        "Assess the relative criticality of specific applications and data in support of other contingency plan components.",
    ),
    "evaluation": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(8)",
        "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information",
    ),
    "ba_assure": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(b)(1)",
        "A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information on the covered entity's behalf only if the covered entity obtains satisfactory assurances",
    ),
    "ba_written": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(b)(3)",
        "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate that meets the applicable requirements of \u00a7 164.314(a).",
    ),
    "ba_sub": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(b)(2)",
        "A business associate may permit a business associate that is a subcontractor to create, receive, maintain, or transmit electronic protected health information on its behalf only if the business associate obtains satisfactory assurances",
    ),
    "ws_use": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(b)",
        "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation",
    ),
    "ws_sec": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(c)",
        "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
    ),
    "ws_def": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.304",
        "or any other device that performs similar functions, and electronic media stored in its immediate environment.",
    ),
    "disposal": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(d)(2)(i)",
        "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
    ),
    "reuse": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(d)(2)(ii)",
        "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
    ),
    "device_std": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(d)(1)",
        "Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.",
    ),
    "backup_move": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(d)(2)(iv)",
        "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.",
    ),
    "facility": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(a)(1)",
        "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.",
    ),
    "unique_id": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(i)",
        "Assign a unique name and/or number for identifying and tracking user identity.",
    ),
    "emerg_access": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(ii)",
        "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.",
    ),
    "logoff": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(iii)",
        "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
    ),
    "encrypt": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(iv)",
        "Implement a mechanism to encrypt and decrypt electronic protected health information.",
    ),
    "audit_ctrl": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(b)",
        "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
    ),
    "auth_person": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(d)",
        "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
    ),
    "tx_encrypt": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(e)(2)(ii)",
        "Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate.",
    ),
    "ba_report": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.314(a)(2)(i)(C)",
        "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by \u00a7 164.410.",
    ),
    "ba_comply": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.314(a)(2)(i)(B)",
        "ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart",
    ),
    "doc_6yr": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.316(b)(2)(i)",
        "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later.",
    ),
    "maintain": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.306(e)",
        "must review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information",
    ),
    "addr_assess": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.306(d)(3)",
        "Assess whether each implementation specification is a reasonable and appropriate safeguard in its environment, when analyzed with reference to the likely contribution to protecting electronic protected health information; and",
    ),
    "addr_alt": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.306(d)(3)(ii)(B)",
        "Document why it would not be reasonable and appropriate to implement the implementation specification; and",
    ),
    "req_impl": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.306(d)(2)",
        "When a standard adopted in \u00a7 164.308, \u00a7 164.310, \u00a7 164.312, \u00a7 164.314, or \u00a7 164.316 includes required implementation specifications, a covered entity or business associate must implement the implementation specifications.",
    ),
    "flex_size": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.306(b)(2)(i)",
        "The size, complexity, and capabilities of the covered entity or business associate.",
    ),
    "breach_def": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402",
        "Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.",
    ),
    "low_prob": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402",
        "demonstrates that there is a low probability that the protected health information has been compromised based on a risk assessment of at least the following factors:",
    ),
    "factor1": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402",
        "The nature and extent of the protected health information involved, including the types of identifiers and the likelihood of re-identification;",
    ),
    "good_faith_ex": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402",
        "if such acquisition, access, or use was made in good faith and within the scope of authority and does not result in further use or disclosure in a manner not permitted under subpart E of this part.",
    ),
    "unsecured": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402",
        "protected health information that is not rendered unusable, unreadable, or indecipherable to unauthorized persons through the use of a technology or methodology specified by the Secretary",
    ),
    "ba_60": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.410(b)",
        "a business associate shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach.",
    ),
    "ba_content": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.410(c)(1)",
        "shall include, to the extent possible, the identification of each individual whose unsecured protected health information has been, or is reasonably believed by the business associate to have been, accessed, acquired, used, or disclosed during the breach.",
    ),
    "ba_discover": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.410(a)(2)",
        "a breach shall be treated as discovered by a business associate as of the first day on which such breach is known to the business associate or, by exercising reasonable diligence, would have been known to the business associate.",
    ),
    "le_oral": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.412(b)",
        "delay the notification, notice, or posting temporarily and no longer than 30 days from the date of the oral statement",
    ),
    "le_written": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.412(a)",
        "If the statement is in writing and specifies the time for which a delay is required, delay such notification, notice, or posting for the time period specified by the official;",
    ),
    "burden": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.414(b)",
        "the covered entity or business associate, as applicable, shall have the burden of demonstrating that all notifications were made as required by this subpart or that the use or disclosure did not constitute a breach",
    ),
    "min_nec": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.502(b)",
        "a covered entity or business associate must make reasonable efforts to limit protected health information to the minimum necessary to accomplish the intended purpose of the use, disclosure, or request.",
    ),
    "min_nec_tx": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.502(b)(2)(i)",
        "Disclosures to or requests by a health care provider for treatment;",
    ),
    "req_access": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.502(a)(2)(i)",
        "To an individual, when requested under, and required by \u00a7 164.524 or \u00a7 164.528; and",
    ),
    "sanction_priv": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.530(e)(1)",
        "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity or the requirements",
    ),
    "training": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.530(b)(1)",
        "A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart and subpart D of this part",
    ),
    "complaints": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.530(d)(1)",
        "A covered entity must provide a process for individuals to make complaints concerning the covered entity's policies and procedures required by this subpart and subpart D of this part",
    ),
    "safeguards": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.530(c)(1)",
        "A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information.",
    ),
    "ba_nouse": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(2)(ii)(A)",
        "Not use or further disclose the information other than as permitted or required by the contract or as required by law;",
    ),
    "ba_524": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(2)(ii)(E)",
        "Make available protected health information in accordance with \u00a7 164.524;",
    ),
    "ba_526": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(2)(ii)(F)",
        "Make available protected health information for amendment and incorporate any amendments to protected health information in accordance with \u00a7 164.526;",
    ),
    "ba_528": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(2)(ii)(G)",
        "Make available the information required to provide an accounting of disclosures in accordance with \u00a7 164.528;",
    ),
    "ba_hhs": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(2)(ii)(I)",
        "Make its internal practices, books, and records relating to the use and disclosure of protected health information received from, or created or received by the business associate on behalf of, the covered entity available to the Secretary",
    ),
    "ba_term": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(2)(iii)",
        "Authorize termination of the contract by the covered entity, if the covered entity determines that the business associate has violated a material term of the contract.",
    ),
    "ba_pattern": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(1)(ii)",
        "A covered entity is not in compliance with the standards in \u00a7 164.502(e) and this paragraph, if the covered entity knew of a pattern of activity or practice of the business associate that",
    ),
    "ba_sub_priv": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(2)(ii)(D)",
        "ensure that any subcontractors that create, receive, maintain, or transmit protected health information on behalf of the business associate agree to the same restrictions and conditions that apply to the business associate with respect to such information;",
    ),
    "mou": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.504(e)(3)(i)(A)",
        "by entering into a memorandum of understanding with the business associate that contains terms that accomplish the objectives of paragraph (e)(2) of this section",
    ),
    "sale": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.502(a)(5)(ii)",
        "where the covered entity or business associate directly or indirectly receives remuneration from or on behalf of the recipient of the protected health information in exchange for the protected health information.",
    ),
    "verify": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.514(h)(1)(i)",
        "verify the identity of a person requesting protected health information and the authority of any such person to have access to protected health information under this subpart",
    ),
    "restrict_pay": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.522(a)(1)(vi)",
        "A covered entity must agree to the request of an individual to restrict disclosure of protected health information about the individual to a health plan if:",
    ),
    "conf_comm": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.522(b)(1)(i)",
        "A covered health care provider must permit individuals to request and must accommodate reasonable requests by individuals to receive communications of protected health information from the covered health care provider by alternative means or at alternative locations.",
    ),
    "no_explain": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.522(b)(2)(iii)",
        "A covered health care provider may not require an explanation from the individual as to the basis for the request as a condition of providing communications on a confidential basis.",
    ),
    "designate": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.524(c)(3)(ii)",
        "The individual's request must be in writing, signed by the individual, and clearly identify the designated person and where to send the copy of protected health information.",
    ),
    "fees": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.524(c)(4)",
        "the covered entity may impose a reasonable, cost-based fee, provided that the fee includes only the cost of:",
    ),
    "fees_labor": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.524(c)(4)(i)",
        "Labor for copying the protected health information requested by the individual, whether in paper or electronic form;",
    ),
    "denial": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.524(d)(2)",
        "The covered entity must provide a timely, written denial to the individual, in accordance with paragraph (b)(2) of this section. The denial must be in plain language and contain:",
    ),
    "accounting": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.528(a)(1)",
        "An individual has a right to receive an accounting of disclosures of protected health information made by a covered entity in the six years prior to the date on which the accounting is requested, except for disclosures:",
    ),
    "hybrid": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.105(a)(2)(iii)(D)",
        "if the covered entity designates one or more health care components, it must include any component that would meet the definition of a covered entity or business associate if it were a separate legal entity.",
    ),
    "auth_retain": C(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.508(b)(6)",
        "A covered entity must document and retain any signed authorization under this section as required by \u00a7 164.530(j).",
    ),
    "indiv_60": C(
        "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "78 FR 5566 (discussing 45 CFR 164.404)",
        "they must still provide notification of such breaches to affected individuals without unreasonable delay and not later than 60 days after discovery of the breach pursuant to",
    ),
    "media_500": C(
        "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "78 FR 5566 (discussing 45 CFR 164.406)",
        "the breach would not trigger the requirement to notify the media under \u00a7 164.406 because the breach did not involve more than 500 residents of any one State or jurisdiction.",
    ),
    "sec_annual": C(
        "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "78 FR 5566 (discussing 45 CFR 164.408)",
        "requires a covered entity to maintain a log or other documentation of such breaches and to submit information annually to the Secretary",
    ),
    "sec_60": C(
        "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "78 FR 5566 (discussing 45 CFR 164.408(c))",
        "The interim final rule required the submission of this information to the Secretary no later than 60 days after the end of each calendar year.",
    ),
    "log_6yr": C(
        "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "78 FR 5566 (discussing 45 CFR 164.530(j)(2))",
        "Thus, pursuant to \u00a7 164.530(j)(2), covered entities must maintain the internal log or other documentation for six years.",
    ),
    "nprm_status": C(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "90 FR 898 status",
        "not in force; comment period closed 2025-03-07; no final rule found as of 2026-12-09",
    ),
    "nprm_addr": C(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "proposed 45 CFR 164.306(c)",
        "The Department proposes to modify 45 CFR 164.306(c) and (d) by collapsing the separate paragraphs into one paragraph (c) to address both standards and implementation specifications and to remove the distinction between",
    ),
    "nprm_72": C(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "proposed 45 CFR 164.308(a)(13)(ii)(D)",
        "Establish (and implement as needed) written procedures to restore loss of the covered entity's or business associate's critical relevant electronic information systems and data within 72 hours of the loss.",
    ),
    "nprm_48": C(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "proposed 45 CFR 164.312(i)(2)(i)",
        "create copies of ePHI in a manner that ensures that such copies are no more than 48 hours older than the ePHI maintained in the regulated entity's relevant electronic information systems",
    ),
    "nprm_24": C(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "proposed 45 CFR 164.314(a)(2)(i)(D)",
        "Report to the covered entity activation of its contingency plan under \u00a7 164.308(a)(13) without unreasonable delay, and in no case later than 24 hours after activation of the contingency plan.",
    ),
    "nprm_mfa": C(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "proposed 45 CFR 164.308(a)(10)(ii)(C)",
        "including written policies and procedures for implementing MFA technical controls.",
    ),
    "nprm_ws": C(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "proposed 45 CFR 164.304",
        "we propose to add the examples of a server, virtual device, and a mobile device such as a smart phone or tablet.",
    ),
    "vacated": C(
        "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED",
        "89 FR 32976 status",
        "vacated nationwide by Purl v. HHS, No. 2:24-cv-228-Z (N.D. Tex. June 18, 2025) except the notice-of-privacy-practices changes for 42 CFR Part 2 (SUD) records",
    ),
    "npp_part2": C(
        "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED",
        "45 CFR 164.520(b)(1)(ii)(D) (NPP change retained)",
        "Substance use disorder treatment records received from programs subject to 42 CFR part 2, or testimony relaying the content of such records, shall not be used or disclosed in civil, criminal, administrative,",
    ),
    "fr2026_note": C(
        "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "91 FR 74848 note",
        "Amends 45 CFR Parts 160 and 164; not yet reflected in eCFR text as of 2026-12-07.",
    ),
    "tx_15": C(
        "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "91 FR 74848 preamble (describing Texas access timelines)",
        "Tex. Health & Safety Code 241.154 (hospitals) (15 days to receive a copy), Tex. Admin. Code 163.3 (physicians) (15 days to receive a copy)",
    ),
    "tx_15e": C(
        "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "91 FR 74848 preamble (describing Tex. Health & Safety Code 181.102)",
        "Tex. Health & Safety Code 181.102 (health care providers) (15 days to receive electronic copies if using an electronic health records system that is capable of fulfilling the request)",
    ),
    "pi_sra": C(
        "L1-fed-ecfr-42cfr495",
        "42 CFR 495.24 (CAH security risk analysis measure)",
        "Conduct or review a security risk analysis in accordance with the requirements under 45 CFR 164.308(a)(1), including addressing the security (including encryption) of data created or maintained by CEHRT",
    ),
    "mr_5": C(
        "L1-fed-ecfr-42cfr482.24",
        "42 CFR 482.24(b)(1)",
        "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years.",
    ),
    "mr_conf": C(
        "L1-fed-ecfr-42cfr482.24",
        "42 CFR 482.24(b)(3)",
        "The hospital must have a procedure for ensuring the confidentiality of patient records.",
    ),
    "mr_release": C(
        "L1-fed-ecfr-42cfr482.24",
        "42 CFR 482.24(b)(3)",
        "Original medical records must be released by the hospital only in accordance with Federal or State laws, court orders, or subpoenas.",
    ),
    "p2_purpose": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.2(a)",
        "the regulations in this part impose restrictions upon the use and disclosure of substance use disorder patient records",
    ),
    "p2_not_covered": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.12(e)(2)",
        "If a patient's substance use disorder diagnosis, treatment, or referral for treatment is not provided by a part 2 program, that patient's record is not covered by the regulations in this part.",
    ),
    "p2_fed": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.12(b)",
        "A program is considered to be federally assisted if:",
    ),
    "p2_state": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.20",
        "If a use or disclosure permitted under the regulations in this part is prohibited under state law, neither the regulations in this part nor the authorizing statute may be construed to authorize any violation of that state law.",
    ),
    "p2_no_compel": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.2(b)(1)",
        "the regulations in this part do not require use or disclosure under any circumstance other than when disclosure is required by the Secretary to investigate or determine a person's compliance with this part pursuant to",
    ),
    "p2_sec": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.16(a)",
        "must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information and to protect against reasonably anticipated threats or hazards to the security of patient identifying information.",
    ),
    "p2_destroy_p": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.16(a)(1)(i)(B)",
        "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;",
    ),
    "p2_destroy_e": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.16(a)(1)(ii)(B)",
        "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;",
    ),
    "p2_breach": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.16(b)",
        "shall apply to part 2 programs with respect to breaches of unsecured records in the same manner as those provisions apply to a covered entity with respect to breaches of unsecured protected health information.",
    ),
    "p2_notice": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.22(a)",
        "each part 2 program shall inform the patient that Federal law protects the confidentiality of substance use disorder patient records.",
    ),
    "p2_complaint": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.4(a)",
        "A part 2 program must provide a process to receive complaints concerning the program's compliance with the requirements of this part.",
    ),
    "p2_retaliate": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.4(c)",
        "A part 2 program may not intimidate, threaten, coerce, discriminate against, or take other retaliatory action against any patient for the exercise by the patient of any right established",
    ),
    "p2_qso": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.11",
        "Acknowledges that in receiving, storing, processing, or otherwise dealing with any patient records from the part 2 program, it is fully bound by the regulations in this part; and",
    ),
    "p2_qso2": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.11",
        "If necessary, will resist in judicial proceedings any efforts to obtain access to patient identifying information related to substance use disorder diagnosis, treatment, or referral for treatment except as permitted by the regulations in this part.",
    ),
    "p2_redis": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.32(a)(2)",
        "42 CFR part 2 prohibits unauthorized use or disclosure of these records.",
    ),
    "p2_consent": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.31(a)",
        "A written consent to a use or disclosure under the regulations in this part may be paper or electronic and must include:",
    ),
    "p2_notes": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.31(b)(2)",
        "A written consent for a use or disclosure of SUD counseling notes may only be combined with another written consent for a use or disclosure of SUD counseling notes.",
    ),
    "p2_notes_cond": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.31(b)(3)",
        "A part 2 program may not condition the provision to a patient of treatment, payment, enrollment in a health plan, or eligibility for benefits on the provision of a written consent for a use or disclosure of SUD counseling notes.",
    ),
    "p2_proceed": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.31(d)",
        "cannot be combined with a consent to use and disclose a record for any other purpose.",
    ),
    "p2_tpo": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.33(a)(2)",
        "a part 2 program, covered entity, or business associate may use and disclose those records for treatment, payment, and health care operations as permitted by the HIPAA regulations, until such time as the patient revokes such consent in writing.",
    ),
    "p2_acct": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.25(a)",
        "2.31 in the 3 years prior to the date of the request (or a shorter time period chosen by the patient).",
    ),
    "p2_access": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.23(a)",
        "These regulations do not prohibit a part 2 program from giving a patient access to their own records, including the opportunity to inspect and copy any records that the part 2 program maintains about the patient.",
    ),
    "p2_minor": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.14(a)",
        "any written consent for use or disclosure authorized under subpart C of this part may be given only by the minor patient.",
    ),
    "p2_stop": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.19(a)",
        "it must remove patient identifying information from its records or destroy its records, including sanitizing any associated hard copy or electronic media, to render the patient identifying information non-retrievable",
    ),
    "p2_keep": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.19(a)(2)",
        "There is a legal requirement that the records be kept for a period specified by law which does not expire until after the discontinuation or acquisition of the part 2 program; or",
    ),
    "p2_child": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.12(c)(6)",
        "The restrictions on use and disclosure in the regulations in this part do not apply to the reporting under state law of incidents of suspected child abuse and neglect to the appropriate state or local authorities.",
    ),
    "p2_child2": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.12(c)(6)",
        "the restrictions continue to apply to the original substance use disorder patient records maintained by the part 2 program",
    ),
    "p2_crime": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.12(c)(5)(i)",
        "Are directly related to a patient's commission of a crime on the premises of the part 2 program or against part 2 program personnel or to a threat to commit such a crime; and",
    ),
    "p2_under": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.17(a)",
        "Except as specifically authorized by a court order granted under \u00a7 2.67, no part 2 program may knowingly employ, or enroll as a patient, any undercover agent or informant.",
    ),
    "p2_paid": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.26(a)(6)",
        "A part 2 program must agree to the request of a patient to restrict disclosure of records about the patient to a health plan if:",
    ),
    "p2_fund": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.22(b)",
        "A part 2 program may use or disclose records to fundraise for the benefit of the part 2 program only if the patient is first provided with a clear and conspicuous opportunity to elect not to receive fundraising communications.",
    ),
    "p2_inter": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.24(b)(1)",
        "Respond in 30 or fewer days of receipt of the written request; and",
    ),
    "p2_deid": C(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.54(b)",
        "The content of the information from the record disclosed has been de-identified in accordance with the requirements of 45 CFR 164.514(b) such that there is no reasonable basis to believe that the information can be used to identify a patient.",
    ),
    "p2_comply_date": C(
        "L1-fr-final-2024-02544-part2-sud-records",
        "89 FR 12472 status",
        "FINAL \u2014 effective 2024-04-16; compliance date 2026-02-16. Codified in 42 CFR Part 2",
    ),
    "181_def": C(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code \u00a7181.001(b)(2)",
        "The term includes a business associate, health care payer, governmental unit, information or computer management entity, school, health researcher, health care facility, clinic, health care provider, or person who maintains an Internet site;",
    ),
    "181_assemble": C(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code \u00a7181.001(b)(2)(A)",
        "engages, in whole or in part, and with real or constructive knowledge, in the practice of assembling, collecting, analyzing, using, evaluating, storing, or transmitting protected health information.",
    ),
    "181_hipaa_meaning": C(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code \u00a7181.001(a)",
        "Unless otherwise defined in this chapter, each term that is used in this chapter has the meaning assigned by the Health Insurance Portability and Accountability Act and Privacy Standards.",
    ),
    "181_edisclose": C(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code \u00a7181.154(b)",
        "a covered entity may not electronically disclose an individual's protected health information to any person without a separate authorization from the individual or the individual's legally authorized representative for each disclosure.",
    ),
    "181_edisclose_ex": C(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code \u00a7181.154(c)",
        "The authorization for electronic disclosure of protected health information described by Subsection (b) is not required if the disclosure is made:",
    ),
    "181_pen": C(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code \u00a7181.201(b)",
        "A civil penalty assessed under this section may not exceed:",
    ),
    "181_5k": C(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code \u00a7181.201(b)(1)",
        "$5,000 for each violation that occurs in one year, regardless of how long the violation continues during that year, committed negligently;",
    ),
    "183_def": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.001(2)",
        '"Covered entity" has the meaning assigned by Section 181.001. The term includes a health care practitioner.',
    ),
    "183_store": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.002(a)",
        "A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States.",
    ),
    "183_access": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.002(b)",
        "is accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations.",
    ),
    "183_safeguard": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.002(c)",
        "Each covered entity shall implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information.",
    ),
    "183_credit": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.004",
        "A covered entity may not collect, store, or share any information regarding an individual's credit score or voter registration status in the individual's electronic health record.",
    ),
    "183_ai": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.005(b)",
        "A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients.",
    ),
    "183_ai_review": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.005(a)(3)",
        "the practitioner reviews all records created with artificial intelligence in a manner that is consistent with medical records standards developed by the Texas Medical Board.",
    ),
    "183_minor": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.006(b)",
        "A covered entity shall ensure each electronic health record system the entity uses to store electronic health records of minors allows a minor's parent or, if applicable, the minor's managing conservator or guardian to obtain complete and unrestricted access",
    ),
    "183_diet": C(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code \u00a7183.003",
        "includes the option for a health care practitioner to collect and record communications between two or more covered entities related to the individual's metabolic health and diet",
    ),
    "sb1188_date": C(
        "L2-tx-bill-sb1188-enrolled-electronic-health-records",
        "SB 1188, SECTION 2(b)",
        "Section 183.002, Health and Safety Code, as added by this Act, applies to the storage of an electronic health record on or after January 1, 2026, regardless of the date on which the electronic health record was prepared.",
    ),
    "tmb_content": C(
        "L2-tx-tac-22-163.1-tmb-medical-records",
        "22 TAC \u00a7163.1(a)",
        "The medical record must be a complete, contemporaneous, and legible documented account of each patient encounter by a physician or",
    ),
    "tmb_amend": C(
        "L2-tx-tac-22-163.1-tmb-medical-records",
        "22 TAC \u00a7163.1(b)(7)",
        "clear identification of any amendment or correction to the medical record, including the date it was amended or corrected and the identity of the author of the",
    ),
    "tmb_ret": C(
        "L2-tx-tac-22-163.2-tmb-medical-record-retention",
        "22 TAC \u00a7163.2(c)(1)",
        "years from the date of last treatment by the physician or longer if required by other federal or state law.",
    ),
    "tmb_minor": C(
        "L2-tx-tac-22-163.2-tmb-medical-record-retention",
        "22 TAC \u00a7163.2(c)(2)",
        "reaches age 21 years old or seven years from the date of last treatment, whichever is longer.",
    ),
    "med_comm": C(
        "L2-tx-hsc-ch161-public-health-provisions",
        "Tex. Health & Safety Code \u00a7161.032(a)",
        "The records and proceedings of a medical committee are confidential and are not subject to court subpoena.",
    ),
    "med_comm_pia": C(
        "L2-tx-hsc-ch161-public-health-provisions",
        "Tex. Health & Safety Code \u00a7161.032(c)",
        "to the governing body of a public hospital, hospital district, or hospital authority are not subject to disclosure under Chapter 552, Government Code.",
    ),
    "closed_mtg": C(
        "L2-tx-hsc-ch161-public-health-provisions",
        "Tex. Health & Safety Code \u00a7161.032(b)(2)",
        "a meeting of the governing body of a public hospital, hospital district, hospital authority, or health maintenance organization of a public hospital, hospital authority, hospital district, or state-owned teaching hospital",
    ),
    "mh_conf": C(
        "L2-tx-hsc-ch611-mental-health-records",
        "Tex. Health & Safety Code \u00a7611.002(a)",
        "Communications between a patient and a professional, and records of the identity, diagnosis, evaluation, or treatment of a patient that are created or maintained by a professional, are confidential.",
    ),
    "mh_nodis": C(
        "L2-tx-hsc-ch611-mental-health-records",
        "Tex. Health & Safety Code \u00a7611.002(b)",
        "Confidential communications or records may not be disclosed except as provided by Section 611.004, 611.0041, or 611.0045.",
    ),
    "cd_conf": C(
        "L2-tx-hsc-ch81-communicable-diseases",
        "Tex. Health & Safety Code \u00a781.046(b)",
        "Reports, records, and information relating to cases or suspected cases of diseases or health conditions are not public information under Chapter 552, Government Code, and may not be released or made public on subpoena or otherwise except as provided by:",
    ),
    "241_reimb": C(
        "L2-tx-hsc-ch241-hospital-licensing",
        "Tex. Health & Safety Code \u00a7241.153",
        "to facilitate reimbursement to a hospital, other health care provider, or the patient for medical services or supplies;",
    ),
    "241_research": C(
        "L2-tx-hsc-ch241-hospital-licensing",
        "Tex. Health & Safety Code \u00a7241.153",
        "for use in a research project authorized by an institutional review board under federal law;",
    ),
    "241_subp": C(
        "L2-tx-hsc-ch241-hospital-licensing",
        "Tex. Health & Safety Code \u00a7241.153(20)",
        "related to a judicial proceeding in which the patient is a party and the disclosure is requested under a subpoena issued under:",
    ),
    "thsa": C(
        "L2-tx-hsc-ch182-electronic-exchange-health-information",
        "Tex. Health & Safety Code \u00a7182.051(a)(1)",
        "promote, implement, and facilitate the voluntary and secure electronic exchange of health information;",
    ),
    "traiga_ex": C(
        "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure",
        "Tex. Bus. & Com. Code \u00a7552.001(3)(A)",
        "a hospital district created under the Health and Safety Code or Article IX, Texas Constitution; or",
    ),
    "traiga_eff": C(
        "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure",
        "Tex. Bus. & Com. Code \u00a7552.001",
        "Added by Acts 2025, 89th Leg., R.S., Ch. 1174 (H.B. 149), Sec. 4, eff. January 1, 2026.",
    ),
    "dir_cust": C(
        "L2-tx-gov-ch2054-information-resources-ai-local-government",
        "Tex. Gov't Code \u00a72054.0525(5)",
        "a public hospital owned or operated by this state or a political subdivision or municipal corporation of this state, including a hospital district or hospital authority;",
    ),
    "hr_include": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR introduction",
        "including: public health districts, public hospitals, hospital districts, hospital authorities, animal control departments, animal shelters,",
    ),
    "hr_no_dispose": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR introduction",
        "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period.",
    ),
    "hr_shorter": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR introduction",
        "A records control schedule of a local government may not set a retention period that is less than that established for the record in this schedule.",
    ),
    "hr_crime": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR introduction",
        "is a Class A misdemeanor and, under certain circumstances, a third degree felony (Penal Code, Section 37.10).",
    ),
    "hr_hold": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR introduction",
        "be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated",
    ),
    "hr_10": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4800-04",
        "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.",
    ),
    "hr_241": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4800-04 remarks",
        "By law - Health and Safety Code, Section 241.103.",
    ),
    "hr_litnote": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4800-04 retention note",
        "The Health and Safety Code specifies that the hospital may not destroy medical records that relate to any matter that is involved in litigation if the hospital knows the litigation has not been finally resolved.",
    ),
    "hr_index": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4800-02",
        "INDEX TO PATIENT MEDICAL RECORDS | | PERMANENT.",
    ),
    "hr_rhc": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4775-45",
        "of last entry. | By regulation - 42 CFR 491.10(c).",
    ),
    "hr_mcaid": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4750-12a",
        "5 years from date of service or until all audit questions, appeal hearings,",
    ),
    "hr_rhc_hb": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4750-12c",
        "Hospital-based Rural Health Clinics (RHCs). | 10 years. | By regulation \u2013 Texas Medicaid Provider Procedures Manual, Chapter 1.",
    ),
    "hr_medicare": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4750-04",
        "5 years after the month the cost report is settled.",
    ),
    "hr_cs": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4800-44a",
        "CFR 1304.04(a); Health and Safety Code, Section 481.067(c); 37 TAC 13.207.",
    ),
    "hr_rx": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4800-44d",
        "the date of the last refill dispensed, whichever later.",
    ),
    "hr_shred": C(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, Part 2 Section 2-1 retention note",
        "Records in this section have retention periods based on recommendations of the Texas Department of State Health Services and must be destroyed by shredding, pulping, or burning (if allowed",
    ),
    "gr_hold": C(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR introduction",
        "A local government record whose retention period has expired may not be destroyed if any litigation,",
    ),
    "gr_policy": C(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR, GR1000-38",
        "Executive orders, directives, manuals, and similar documents that establish and define the policies, procedures, rules, and regulations governing the operations or activities of a local government",
    ),
    "gr_pia": C(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR, GR1000-34a",
        "Date request for records fulfilled or withdrawn + 1 year.",
    ),
    "gr_pia_ex": C(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR, GR1000-34b",
        "Date of notification that records requested are exempt from disclosure + 2 years.",
    ),
    "gr_contract": C(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR, GR1000-25",
        "4 years after the expiration or termination of the instrument according to its terms.",
    ),
    "gr_disaster": C(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR, GR5750-07",
        "Disaster preparedness, continuity of operations, business continuity, or other plans used to prepare for or respond to emergencies or disasters.",
    ),
    "gr_disc": C(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR, GR1050-07",
        "2 years after case closed or action taken, as applicable.",
    ),
    "lg_def": C(
        "L3-tx-localgov-ch201-records-general",
        "Tex. Loc. Gov't Code \u00a7201.003(7)",
        '"Local government" means a county, including all district and precinct offices of a county, municipality, public school district, appraisal district, or any other special-purpose district or authority.',
    ),
    "lg_essential": C(
        "L3-tx-localgov-ch201-records-general",
        "Tex. Loc. Gov't Code \u00a7201.003(5)",
        "any local government record necessary to the resumption or continuation of government operations in an emergency or disaster",
    ),
    "lg_record": C(
        "L3-tx-localgov-ch201-records-general",
        "Tex. Loc. Gov't Code \u00a7201.003(8)",
        "created or received by a local government or any of its officers or employees pursuant to law, including an ordinance, or in the transaction of public business.",
    ),
    "ret_floor": C(
        "L3-tx-localgov-ch203-records-management-local-govts",
        "Tex. Loc. Gov't Code \u00a7203.042(b)(1)",
        "a retention period prescribed by a state or federal law, regulation, or rule of court; or",
    ),
    "ret_less": C(
        "L3-tx-localgov-ch203-records-management-local-govts",
        "Tex. Loc. Gov't Code \u00a7203.042(b)",
        "A retention period may not be less than:",
    ),
    "elec_ok": C(
        "L3-tx-localgov-ch205-records-retention-local-govts",
        "Tex. Loc. Gov't Code \u00a7205.002",
        "Any local government record data may be stored electronically in addition to or instead of source documents in paper or other media, subject to the requirements of this chapter and rules adopted under it.",
    ),
    "vendor_lock": C(
        "L3-tx-localgov-ch205-records-retention-local-govts",
        "Tex. Loc. Gov't Code \u00a7205.009",
        "refuse to provide local government record data to the local government in a timely manner in",
    ),
    "breach_lg": C(
        "L3-tx-localgov-ch205-records-retention-local-govts",
        "Tex. Loc. Gov't Code \u00a7205.010(a)(1)",
        '"Breach of system security" has the meaning assigned by Section 521.053, Business & Commerce Code.',
    ),
    "pia_emp": C(
        "L3-tx-gov-ch552-public-information-act",
        "Tex. Gov't Code \u00a7552.150(a)",
        "Information in the custody of a hospital district that relates to an employee or officer of the hospital district is excepted from the requirements of Section 552.021 if:",
    ),
    "h281_pop": C(
        "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "Tex. Health & Safety Code \u00a7281.002(a)",
        "A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district",
    ),
    "h281_rec": C(
        "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "Tex. Health & Safety Code \u00a7281.073(a)",
        "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.",
    ),
    "h281_med": C(
        "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "Tex. Health & Safety Code \u00a7281.073(b)",
        "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.",
    ),
    "h282": C(
        "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less",
        "Tex. Health & Safety Code \u00a7282.002(a)",
        "The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts.",
    ),
    "h285": C(
        "L3-tx-hsc-ch285-special-provisions-hospital-districts",
        "Tex. Health & Safety Code \u00a7285.091(a)",
        "A hospital district created under general or special law may, directly or through a nonprofit corporation created or formed by the district, contract, collaborate, or enter into a joint venture with any public or private entity",
    ),
    "h286": C(
        "L3-tx-hsc-ch286-hospital-districts-created-by-voter-approval",
        "Tex. Health & Safety Code \u00a7286.002",
        "A hospital district may be created and established and, if created, must be maintained, operated, and financed in the manner provided by Article IX, Section 9, of the Texas Constitution and by this chapter.",
    ),
}


def _wc(quote):
    return len(quote.split())


def valid_cite(c):
    if not isinstance(c, dict):
        return False
    if c.get("source_id") not in SOURCE_IDS:
        return False
    q = c.get("quote") or ""
    n = _wc(q)
    if n < 8 or n > 40:
        return False
    if "..." in q or "\u2026" in q:
        return False
    return True


def filter_cites(cites):
    out = []
    for c in cites or []:
        if valid_cite(c):
            out.append(
                {
                    "source_id": c["source_id"],
                    "section": c["section"],
                    "quote": c["quote"],
                }
            )
    return out


def split_cites(cites):
    fed, tex = [], []
    for c in filter_cites(cites):
        sid = c["source_id"]
        if sid.startswith("L1-"):
            fed.append(c)
        elif sid.startswith("L2-") or sid.startswith("L3-"):
            tex.append(c)
    return fed, tex


def trim_words(text, limit):
    words = (text or "").split()
    if len(words) <= limit:
        return " ".join(words)
    return " ".join(words[:limit])


# ---------------------------------------------------------------------------
# Document spans
# ---------------------------------------------------------------------------

def clip_span(text, start, end, max_words=40):
    if not text:
        return ""
    n = len(text)
    start = max(0, min(start, n))
    end = max(start, min(end, n))
    while start > 0 and not text[start - 1].isspace():
        start -= 1
    while end < n and not text[end].isspace():
        end += 1
    span = text[start:end]
    words = span.split()
    if len(words) <= max_words:
        return span.strip()
    i = 0
    while i < len(span) and span[i].isspace():
        i += 1
    begin = i
    count = 0
    while i < len(span) and count < max_words:
        while i < len(span) and not span[i].isspace():
            i += 1
        count += 1
        if count >= max_words:
            break
        while i < len(span) and span[i].isspace():
            i += 1
    return span[begin:i]


def quote_around(text, match, max_words=40):
    if match is None or not text:
        return ""
    line_start = text.rfind("\n", 0, match.start()) + 1
    line_end = text.find("\n", match.end())
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end].strip()
    if line and line in text and 1 <= _wc(line) <= max_words:
        return line
    start = match.start()
    for _ in range(6):
        prev = text.rfind(" ", 0, max(0, start - 1))
        if prev == -1:
            start = 0
            break
        start = prev
    span = clip_span(text, start, max(match.end(), start) + 240, max_words)
    if span and span in text:
        return span
    span = clip_span(text, match.start(), match.end(), max_words)
    return span if span in text else ""


def first_line_quote(text, max_words=40):
    for line in text.splitlines():
        s = line.strip()
        if s:
            q = clip_span(s, 0, len(s), max_words)
            if q and q in text:
                return q
    return clip_span(text, 0, min(len(text), 600), max_words)


def looks_like_heading(line):
    s = line.strip()
    if not s or len(s) > 160:
        return False
    if s.startswith("#"):
        return True
    letters = re.sub(r"[^A-Za-z]", "", s)
    if letters and letters.isupper() and len(s) >= 8:
        return True
    if re.match(r"^(?:\d+(?:\.\d+)*[\.\)]\s+|[A-Z]\.\s+)", s) and len(s) < 140:
        return True
    if s.endswith(":") and len(s) < 120:
        return True
    return False


# ---------------------------------------------------------------------------
# Policy-type detection
# ---------------------------------------------------------------------------

TYPE_DEFS = [
    (
        "privacy",
        "HIPAA privacy policies and procedures",
        [
            r"notice of privacy practices",
            r"privacy polic",
            r"privacy manual",
            r"uses and disclosures of (?:protected health information|phi)",
            r"hipaa privacy",
        ],
        [r"protected health information", r"\bphi\b", r"minimum necessary"],
    ),
    (
        "baa",
        "business associate agreement",
        [
            r"business associate agreement",
            r"business associate contract",
            r"business associate addendum",
            r"\bbaa\b",
        ],
        [r"business associate", r"satisfactory assurances"],
    ),
    (
        "sanctions",
        "workforce sanctions policy",
        [
            r"sanction polic",
            r"workforce sanction",
            r"disciplinary action polic",
            r"sanctions against",
        ],
        [r"\bsanction", r"disciplinary action", r"corrective action"],
    ),
    (
        "authentication",
        "user identification and authentication policy",
        [
            r"user identification",
            r"authentication polic",
            r"unique user",
            r"password management",
            r"access control polic",
        ],
        [r"\bpassword", r"multi-factor", r"\bmfa\b", r"log-?in"],
    ),
    (
        "audit",
        "audit logging and review policy",
        [
            r"audit log",
            r"audit trail",
            r"information system activity",
            r"logging and review",
            r"audit controls",
        ],
        [r"\baudit\b", r"access report"],
    ),
    (
        "workstation",
        "workstation and device use policy",
        [
            r"workstation use",
            r"workstation secur",
            r"device and media",
            r"mobile device polic",
            r"endpoint",
        ],
        [r"\bworkstation", r"\blaptop", r"electronic media"],
    ),
    (
        "breach",
        "breach notification policy",
        [
            r"breach notification",
            r"notification of (?:a )?breach",
            r"unsecured protected health",
            r"breach polic",
        ],
        [r"\bbreach\b"],
    ),
    (
        "incident",
        "security incident response policy",
        [
            r"security incident",
            r"incident response",
            r"incident management",
        ],
        [r"incident report"],
    ),
    (
        "backup",
        "data backup policy",
        [
            r"data backup",
            r"backup polic",
            r"backup plan",
            r"retrievable exact cop",
        ],
        [r"\bbackup"],
    ),
    (
        "contingency",
        "contingency planning policy",
        [
            r"contingency plan",
            r"disaster recovery",
            r"emergency mode",
            r"business continuity",
            r"emergency operations plan",
        ],
        [r"contingency", r"disaster"],
    ),
    (
        "records",
        "patient access and medical records retention policy",
        [
            r"medical record retention",
            r"records retention",
            r"retention and destruction",
            r"patient access",
            r"right of access",
            r"designated record set",
            r"destruction of (?:medical |patient )?records",
        ],
        [r"medical record", r"health record", r"retention period"],
    ),
]


def detect_types(text):
    lines = text.splitlines()
    opening = "\n".join(lines[:40])
    found = {}
    for key, label, strong, weak in TYPE_DEFS:
        primary = None
        for line in lines:
            if not looks_like_heading(line):
                continue
            if any(re.search(p, line, re.I) for p in strong):
                q = line.strip()
                q = clip_span(q, 0, len(q), 40)
                if q and q in text:
                    primary = q
                    break
        if primary is None:
            for p in strong:
                m = re.search(p, opening, re.I)
                if m:
                    # Map match back onto full text.
                    m2 = re.search(p, text, re.I)
                    if m2:
                        primary = quote_around(text, m2)
                    break
        mentioned = None
        if primary is None:
            for p in strong:
                m = re.search(p, text, re.I)
                if m:
                    mentioned = quote_around(text, m)
                    break
            if mentioned is None:
                hits = 0
                last = None
                for p in weak:
                    m = re.search(p, text, re.I)
                    if m:
                        hits += 1
                        last = m
                if hits >= 2 and last is not None:
                    mentioned = quote_around(text, last)
        if primary:
            found[key] = {"primary": True, "quote": primary, "label": label}
        elif mentioned:
            found[key] = {"primary": False, "quote": mentioned, "label": label}
    return found


def part2_flag(text):
    if re.search(
        r"(?:do(?:es)? not|does not|will not|shall not)\s+(?:operate|maintain|run).{0,40}(?:part\s*2|substance use)",
        text,
        re.I,
    ) or re.search(r"not a part\s*2 program|no federally assisted substance", text, re.I):
        return "no"
    if re.search(
        r"part\s*2 program|42\s*CFR\s*part\s*2|federally assisted substance|substance use disorder program",
        text,
        re.I,
    ):
        return "yes"
    return "maybe"


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------

def make_finding(
    topic,
    plan_quote,
    category,
    severity,
    analysis,
    fed,
    tex,
    action,
    needs_attorney,
    order,
):
    return {
        "_order": order,
        "topic": topic,
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": trim_words(analysis, 120),
        "federal_citations": fed,
        "texas_citations": tex,
        "recommended_action": trim_words(action, 60),
        "needs_attorney": bool(needs_attorney),
    }


class Finder:
    def __init__(self, text, types):
        self.text = text
        self.types = types
        self.primary = {k for k, v in types.items() if v["primary"]}
        self.findings = []
        self._n = 0
        self._topics = set()

    def evidence(self, *keys):
        for k in keys:
            info = self.types.get(k)
            if info and info.get("quote"):
                return info["quote"]
        return first_line_quote(self.text)

    def has(self, *keys):
        return any(k in self.primary for k in keys)

    def add(self, topic, plan_quote, category, severity, analysis, cites, action, attorney):
        if topic in self._topics:
            return
        if not self.text.strip():
            plan_quote = ""
        else:
            if not plan_quote or plan_quote not in self.text or _wc(plan_quote) > 40:
                plan_quote = self.evidence("privacy", "breach", "records", "contingency", "backup")
            if not plan_quote or plan_quote not in self.text:
                plan_quote = first_line_quote(self.text)
            if plan_quote and _wc(plan_quote) > 40:
                plan_quote = clip_span(plan_quote, 0, len(plan_quote), 40)
                if plan_quote not in self.text:
                    plan_quote = first_line_quote(self.text)
        fed, tex = split_cites(cites)
        self._n += 1
        self._topics.add(topic)
        self.findings.append(
            make_finding(
                topic,
                plan_quote or "",
                category,
                severity,
                analysis,
                fed,
                tex,
                action,
                attorney,
                self._n,
            )
        )

    def search(self, patterns):
        if isinstance(patterns, str):
            patterns = [patterns]
        for p in patterns:
            m = re.search(p, self.text, re.I)
            if m:
                return m
        return None

    def pattern_check(
        self,
        topic,
        type_keys,
        pos,
        neg,
        gap_sev,
        gap_cat,
        analysis_ok,
        analysis_gap,
        analysis_bad,
        action_ok,
        action_gap,
        action_bad,
        cites,
        attorney_gap=True,
        attorney_bad=True,
        attorney_ok=False,
        ok_cat="consistent",
        bad_cat="conflict",
        bad_sev="high",
    ):
        if not self.has(*type_keys):
            return
        neg_m = self.search(neg) if neg else None
        if neg_m and not _negated(self.text, neg_m):
            self.add(
                topic,
                quote_around(self.text, neg_m),
                bad_cat,
                bad_sev,
                analysis_bad,
                cites,
                action_bad,
                attorney_bad,
            )
            return
        pos_m = self.search(pos) if pos else None
        if pos_m:
            self.add(
                topic,
                quote_around(self.text, pos_m),
                ok_cat,
                "none",
                analysis_ok,
                cites,
                action_ok,
                attorney_ok,
            )
            return
        self.add(
            topic,
            self.evidence(*type_keys),
            gap_cat,
            gap_sev,
            analysis_gap,
            cites,
            action_gap,
            attorney_gap,
        )


def _negated(text, match):
    window = text[max(0, match.start() - 48) : match.start()].lower()
    if re.search(r"(not later than|no later than|in no case later than)\s*$", window):
        return False
    return bool(
        re.search(
            r"\b(do not|does not|will not|shall not|must not|never|rather than|instead of|not to exceed)\b",
            window,
        )
    )


def _day_hits(text):
    pat = re.compile(
        r"(?:within|no later than|not later than|no more than|not to exceed|in no case later than|not to exceed)\s+(\d+)\s*(calendar|business|working)?\s*days",
        re.I,
    )
    hits = []
    for m in pat.finditer(text):
        if _negated(text, m):
            continue
        num = int(m.group(1))
        unit = (m.group(2) or "unspecified").lower()
        a = max(0, m.start() - 220)
        b = min(len(text), m.end() + 80)
        hits.append({"num": num, "unit": unit, "ctx": text[a:b], "match": m})
    return hits


def _exceeds(num, unit, cap):
    if unit in ("business", "working"):
        # Business days can run longer than the same number of calendar days.
        return num >= cap or (num * 7) > (cap * 5)
    return num > cap


def run_deadline_checks(f):
    if not (f.has("breach") or f.has("baa")):
        return
    hits = _day_hits(f.text)
    indiv_ok = False
    ba_ok = False
    indiv_seen = bool(
        re.search(
            r"notif\w+.{0,50}(individual|patient|affected)|(individual|patient|affected).{0,40}notif",
            f.text,
            re.I,
        )
    )
    ba_seen = bool(
        re.search(
            r"business associate.{0,80}(notif|report)|notif\w+ the (covered entity|district|hospital)",
            f.text,
            re.I,
        )
    )
    for h in hits:
        ctx = h["ctx"].lower()
        quote = quote_around(f.text, h["match"])
        is_sec = "secretary" in ctx and ("annual" in ctx or "calendar year" in ctx or "hhs" in ctx)
        is_le = "law enforcement" in ctx or "criminal investigation" in ctx
        is_ba = "business associate" in ctx and ("covered entity" in ctx or "district" in ctx or "notify the" in ctx)
        is_indiv = any(
            w in ctx for w in ("individual", "patient", "affected", "subject of the")
        ) and not is_ba and not is_sec
        if is_le:
            if _exceeds(h["num"], h["unit"], 30) and "oral" in ctx:
                f.add(
                    "Law-enforcement delay longer than 30 days after an oral statement",
                    quote,
                    "conflict",
                    "high",
                    "An oral law-enforcement delay of breach notification may last no longer than 30 days from the oral statement unless a written statement is received. A longer oral delay is not consistent with 45 CFR 164.412(b).",
                    [CIT["le_oral"], CIT["le_written"]],
                    "Limit any oral law-enforcement delay to 30 days, document the official's identity, and require a written statement for any longer delay.",
                    True,
                )
            elif h["num"] <= 30 and h["unit"] != "business":
                f.add(
                    "Law-enforcement delay period",
                    quote,
                    "consistent",
                    "none",
                    "The stated law-enforcement delay does not exceed the 30-day outer limit for an oral statement in 45 CFR 164.412(b). A written statement may specify a different period.",
                    [CIT["le_oral"], CIT["le_written"]],
                    "Keep the oral-delay cap at 30 days and preserve the written-statement path.",
                    False,
                )
            continue
        if is_sec:
            if _exceeds(h["num"], h["unit"], 60):
                f.add(
                    "Secretary breach-log deadline longer than 60 days after year end",
                    quote,
                    "conflict",
                    "high",
                    "The 2013 Omnibus Rule preamble describes the requirement to submit the annual log of breaches involving fewer than 500 individuals to the Secretary no later than 60 days after the end of the calendar year. A longer period is not consistent with that description.",
                    [CIT["sec_60"], CIT["sec_annual"], CIT["log_6yr"]],
                    "Submit the annual small-breach log to the Secretary no later than 60 days after calendar year end, and retain the log for six years.",
                    True,
                )
            continue
        cap_ok = not _exceeds(h["num"], h["unit"], 60)
        if is_ba or (f.has("baa") and "notif" in ctx and not is_indiv):
            ba_seen = True
            if not cap_ok:
                f.add(
                    "Business-associate breach notice later than 60 calendar days",
                    quote,
                    "conflict",
                    "high",
                    "A business associate must notify the covered entity of a breach of unsecured protected health information without unreasonable delay and in no case later than 60 calendar days after discovery. A longer or business-day period that can exceed 60 calendar days is not consistent with that outer limit.",
                    [CIT["ba_60"], CIT["ba_discover"], CIT["ba_content"]],
                    "Require business associates to notify the district without unreasonable delay and no later than 60 calendar days after discovery, and to identify each affected individual to the extent possible.",
                    True,
                )
            else:
                ba_ok = True
                f.add(
                    "Business-associate breach notice timing",
                    quote,
                    "consistent",
                    "none",
                    "The stated business-associate notice period does not exceed 60 calendar days after discovery. The legal standard is without unreasonable delay and in no case later than 60 calendar days.",
                    [CIT["ba_60"], CIT["ba_report"]],
                    "Keep the 60-calendar-day outer limit and the without-unreasonable-delay standard in the agreement and the breach procedure.",
                    False,
                )
        elif is_indiv or f.has("breach"):
            indiv_seen = True
            if not cap_ok:
                f.add(
                    "Individual breach notice later than 60 days",
                    quote,
                    "conflict",
                    "high",
                    "Covered entities must notify affected individuals without unreasonable delay and not later than 60 days after discovery of a breach. The policy states a longer period, or a business-day period that can exceed 60 calendar days. That is not consistent with the Breach Notification Rule as explained in the 2013 Omnibus Rule.",
                    [CIT["indiv_60"], CIT["breach_def"], CIT["burden"]],
                    "Change the individual-notice deadline to without unreasonable delay and no later than 60 calendar days after discovery. Confirm any shorter Texas notice period with counsel; chapter 521 timelines are not in this corpus.",
                    True,
                )
            else:
                indiv_ok = True
                f.add(
                    "Individual breach notice timing",
                    quote,
                    "consistent",
                    "none",
                    "The stated individual-notice period does not exceed 60 days after discovery. The standard is without unreasonable delay and not later than 60 days. A shorter internal deadline is permitted.",
                    [CIT["indiv_60"], CIT["breach_app"]],
                    "Retain the 60-day outer limit, state that notice is also without unreasonable delay, and have counsel compare any shorter Texas consumer-notice statute.",
                    True,
                )
    if f.has("breach") and indiv_seen and not indiv_ok and "Individual breach notice later than 60 days" not in f._topics and "Individual breach notice timing" not in f._topics:
        if not re.search(r"without unreasonable delay", f.text, re.I) or not re.search(
            r"60\s*(calendar\s*)?days", f.text, re.I
        ):
            f.add(
                "Individual breach-notice deadline not stated within 60 days",
                f.evidence("breach"),
                "gap",
                "high",
                "The breach procedure does not state both without-unreasonable-delay and a 60-day outer limit for notice to affected individuals. The 2013 Omnibus Rule preamble describes that limit for 45 CFR 164.404. Texas Business and Commerce Code chapter 521 timelines are not in this corpus and may be shorter.",
                [CIT["indiv_60"], CIT["breach_def"], CIT["burden"]],
                "State that individuals are notified without unreasonable delay and no later than 60 calendar days after discovery, and have counsel confirm any stricter Texas deadline.",
                True,
            )
    if (f.has("breach") or f.has("baa")) and ba_seen and not ba_ok and "Business-associate breach notice later than 60 calendar days" not in f._topics and "Business-associate breach notice timing" not in f._topics:
        if f.has("baa") or f.has("breach"):
            f.add(
                "Business-associate 60-day breach notice not stated",
                f.evidence("baa", "breach"),
                "gap",
                "high",
                "The document discusses business-associate notification but does not lock the notice to without unreasonable delay and no later than 60 calendar days after discovery, which is the regulatory outer limit.",
                [CIT["ba_60"], CIT["ba_report"], CIT["ba_content"]],
                "Add the 60-calendar-day discovery deadline and require identification of each individual whose unsecured PHI was involved, to the extent possible.",
                True,
            )


def run_harm_standard(f):
    if not f.has("breach", "privacy"):
        return
    bad = re.search(
        r"(significant|substantial)\s+(harm|risk of harm|risk of financial).{0,60}(notif|breach)|(notif\w+|report).{0,40}only if.{0,40}harm",
        f.text,
        re.I,
    )
    good = re.search(
        r"low probability|four factor|risk assessment of at least|presum\w+ to be a breach",
        f.text,
        re.I,
    )
    if bad and not _negated(f.text, bad):
        f.add(
            "Breach standard uses harm threshold instead of low probability of compromise",
            quote_around(f.text, bad),
            "conflict",
            "high",
            "An impermissible acquisition, access, use, or disclosure is presumed to be a breach unless the entity demonstrates a low probability that the PHI has been compromised, using at least the four regulatory factors. A significant-harm or risk-of-harm gate alone is the pre-2013 standard and is not the current rule.",
            [CIT["low_prob"], CIT["factor1"], CIT["breach_def"], CIT["good_faith_ex"]],
            "Replace the harm threshold with the presumption of breach and a documented four-factor low-probability assessment, and keep the three regulatory exceptions.",
            True,
        )
    elif good and f.has("breach"):
        f.add(
            "Breach risk assessment uses low probability of compromise",
            quote_around(f.text, good),
            "consistent",
            "none",
            "The policy uses the post-2013 presumption and low-probability assessment rather than a bare harm threshold. The assessment must cover at least the nature and extent of the PHI, the unauthorized person, whether the PHI was actually acquired or viewed, and mitigation.",
            [CIT["low_prob"], CIT["factor1"], CIT["breach_def"]],
            "Keep the four-factor assessment in the procedure and retain the documentation under the six-year breach-log rule.",
            False,
        )
    elif f.has("breach"):
        f.add(
            "Four-factor breach risk assessment not stated",
            f.evidence("breach"),
            "gap",
            "high",
            "The breach policy does not state that an impermissible use or disclosure is presumed to be a breach unless a low probability of compromise is demonstrated from at least the four factors in 45 CFR 164.402. Silence leaves the outdated harm standard available.",
            [CIT["low_prob"], CIT["factor1"], CIT["burden"]],
            "Add the presumption, the four factors, the three exceptions, and the burden of proof.",
            True,
        )


def run_retention(f):
    if not f.has("records", "privacy"):
        return
    rel = []
    for part in re.split(r"\n+|(?<=[\.!?])\s+", f.text):
        s = part.strip()
        if not s:
            continue
        if re.search(r"controlled substance|dangerous drug|prescription log", s, re.I):
            continue
        if re.search(r"medical record|patient record|health record|designated record", s, re.I) and re.search(
            r"retain|retention|destroy|kept|keep|years", s, re.I
        ):
            rel.append(s)
    if not rel:
        f.add(
            "Hospital medical-record retention period",
            f.evidence("records", "privacy"),
            "gap",
            "high",
            "Local Schedule HR sets a mandatory minimum for local public hospital patient records of 10 years past the last date of service or until the patient's 21st birthday, whichever is later, and cites Health and Safety Code section 241.103. A records policy that does not state that period does not show it meets the Texas floor. The federal hospital condition at 42 CFR 482.24 requires only 5 years and may not be the CAH condition; 42 CFR 485.638 is not in this corpus.",
            [CIT["hr_10"], CIT["hr_241"], CIT["hr_no_dispose"], CIT["mr_5"], CIT["ret_floor"], CIT["tmb_ret"]],
            "State hospital and hospital-based clinic retention as 10 years after last service or age 21, whichever is later, and do not adopt a shorter period.",
            True,
        )
        return
    blob = " ".join(rel)
    years = [int(x) for x in re.findall(r"\b(\d+)\s*years?\b", blob, re.I)]
    has_21 = bool(re.search(r"\b21\b|21st|age of 21|twenty-one", blob, re.I))
    quote = rel[0]
    if len(quote.split()) > 40:
        quote = clip_span(quote, 0, len(quote), 40)
    if quote not in f.text:
        quote = f.evidence("records", "privacy")
    if years and (min(years) < 10 or not has_21):
        short = min(years) if years else None
        f.add(
            "Medical-record retention shorter than the Texas hospital minimum",
            quote,
            "texas_stricter",
            "high",
            "The policy states a medical-record retention period that is shorter than 10 years after last service, or it omits the age-21 extension. Local Schedule HR item HR4800-04 is a mandatory minimum for local public hospitals and hospital districts: 10 years past the last service date or until the patient's 21st birthday, whichever is later. Federal 42 CFR 482.24's 5-year hospital floor is shorter and is not a CAH-specific condition in this corpus. Physician-record retention of seven years or age 21 under 22 TAC 163.2 does not authorize a shorter hospital chart.",
            [CIT["hr_10"], CIT["hr_241"], CIT["hr_shorter"], CIT["mr_5"], CIT["tmb_ret"], CIT["tmb_minor"], CIT["ret_floor"]],
            "Revise retention to at least 10 years after last service or age 21, whichever is later, and apply the longer of HIPAA, TMB, Medicaid, and Local Schedule HR periods.",
            True,
        )
    elif years and min(years) >= 10 and has_21:
        f.add(
            "Hospital medical-record retention meets the Texas minimum",
            quote,
            "consistent",
            "none",
            "The policy states a retention period of at least 10 years and an age-21 extension, which matches the Local Schedule HR minimum for local public hospital patient records and is longer than the 5-year federal hospital condition in 42 CFR 482.24. The longer period controls.",
            [CIT["hr_10"], CIT["hr_241"], CIT["mr_5"], CIT["ret_floor"]],
            "Keep the 10-year or age-21 rule, and do not destroy records while litigation, a claim, an audit, or a public-information request is open.",
            False,
        )
    else:
        f.add(
            "Medical-record retention period incomplete",
            quote,
            "gap",
            "high",
            "The policy discusses medical-record retention but does not clearly state both the 10-year minimum and the age-21 extension required by Local Schedule HR for local public hospital patient records.",
            [CIT["hr_10"], CIT["hr_241"], CIT["hr_no_dispose"]],
            "State both parts of the HR4800-04 minimum and the litigation hold.",
            True,
        )


def run_doc_retention(f):
    keys = [
        "privacy",
        "sanctions",
        "authentication",
        "audit",
        "workstation",
        "breach",
        "incident",
        "backup",
        "contingency",
        "baa",
    ]
    if not f.has(*keys):
        return
    bad = None
    for m in re.finditer(
        r"(polic(?:y|ies)|procedure|documentation|hipaa).{0,80}(\d+)\s*years|(\d+)\s*years.{0,40}(polic(?:y|ies)|documentation)",
        f.text,
        re.I,
    ):
        if _negated(f.text, m):
            continue
        nums = re.findall(r"(\d+)\s*years", m.group(0), re.I)
        if not nums:
            continue
        n = int(nums[0])
        ctx = f.text[max(0, m.start() - 80) : m.end() + 40].lower()
        if any(w in ctx for w in ("medical record", "patient record", "clinical")):
            continue
        if n < 6:
            bad = m
            break
    if bad:
        f.add(
            "HIPAA policy documentation retained less than six years",
            quote_around(f.text, bad),
            "conflict",
            "high",
            "Security Rule documentation must be retained for 6 years from creation or from the date last in effect, whichever is later. Local Schedule GR keeps policy manuals until superseded, expired, or discontinued plus 5 years. A local schedule may not undercut a federal period, so the HIPAA 6-year period controls for Security Rule documentation and breach logs.",
            [CIT["doc_6yr"], CIT["log_6yr"], CIT["auth_retain"], CIT["gr_policy"], CIT["ret_floor"]],
            "Retain HIPAA security, privacy, and breach documentation for 6 years after creation or last effective date, whichever is later, even if a local schedule states a shorter period.",
            True,
        )
    elif re.search(r"6\s*years|six years", f.text, re.I) and re.search(
        r"polic|documentation|retain", f.text, re.I
    ):
        m = re.search(r".{0,40}(6|six)\s*years.{0,40}", f.text, re.I)
        f.add(
            "Six-year HIPAA documentation retention",
            quote_around(f.text, m) if m else f.evidence(*keys),
            "overlap",
            "none",
            "A six-year documentation period meets the Security Rule retention specification and the breach-log period described in the 2013 Omnibus Rule. It is longer than the Local Schedule GR five-years-after-supersession period for policy manuals. The longer federal period controls.",
            [CIT["doc_6yr"], CIT["log_6yr"], CIT["gr_policy"], CIT["ret_floor"]],
            "Keep the six-year period measured from creation or last effective date, whichever is later.",
            False,
        )
    else:
        f.add(
            "Six-year retention of HIPAA policies and breach logs not stated",
            f.evidence(*keys),
            "gap",
            "medium",
            "The document does not state the six-year retention period for Security Rule documentation or breach logs. Local policy-manual retention of five years after supersession is not a substitute, because a local retention period may not be shorter than a federal period.",
            [CIT["doc_6yr"], CIT["log_6yr"], CIT["gr_policy"], CIT["ret_floor"]],
            "Add a six-year retention rule for HIPAA security and privacy documentation and for the breach log.",
            True,
        )


def run_us_storage(f):
    if not f.has("privacy", "records", "backup", "baa", "contingency", "workstation"):
        return
    offshore = re.search(
        r"outside the (?:united states|u\.s\.)|offshore|foreign (?:cloud|country|data center)|stored (?:in|outside) (?!the united states)",
        f.text,
        re.I,
    )
    domestic = re.search(
        r"(united states|u\.s\. territory|territory of the united states|domestically stored|stored in the u\.s)",
        f.text,
        re.I,
    )
    if offshore and not _negated(f.text, offshore) and not domestic:
        f.add(
            "Electronic health records stored outside the United States",
            quote_around(f.text, offshore),
            "conflict",
            "high",
            "Since January 1, 2026, a covered entity must ensure that electronic health records under its control that contain patient information are physically maintained in the United States or a U.S. territory, including records stored by a cloud or subcontracted facility. A hospital district that assembles PHI is a covered entity under Health and Safety Code chapter 181, which chapter 183 incorporates.",
            [CIT["183_store"], CIT["sb1188_date"], CIT["183_def"], CIT["181_def"]],
            "Require U.S. or U.S.-territory physical storage for EHR and backups, including cloud and subcontractor copies, and flow that duty into business associate agreements.",
            True,
        )
    elif domestic:
        f.add(
            "Electronic health record storage located in the United States",
            quote_around(f.text, domestic),
            "consistent",
            "none",
            "The policy places electronic health record storage in the United States or a U.S. territory, which tracks Health and Safety Code section 183.002. That duty applies to third-party and cloud storage and has applied to storage on or after January 1, 2026.",
            [CIT["183_store"], CIT["sb1188_date"], CIT["183_safeguard"]],
            "Extend the same U.S.-storage duty to backups, subprocessors, and business associates that store the district's EHR.",
            False,
        )
    else:
        f.add(
            "U.S. storage of electronic health records not addressed",
            f.evidence("backup", "records", "privacy", "baa", "contingency"),
            "gap",
            "high",
            "Health and Safety Code section 183.002 requires electronic health records containing patient information, including those stored by a third party or cloud service, to be physically maintained in the United States or a U.S. territory. The duty has applied to storage on or after January 1, 2026. This policy does not state that limit.",
            [CIT["183_store"], CIT["sb1188_date"], CIT["183_access"], CIT["181_def"]],
            "Add a U.S.-or-territory storage requirement covering the district, cloud vendors, and subcontractors, and limit access to workforce duties for treatment, payment, or health care operations.",
            True,
        )


def run_ai(f):
    if not f.has("privacy", "records", "workstation"):
        return
    if re.search(
        r"(do not|does not|will not|prohibit\w*|not use).{0,30}artificial intelligence|artificial intelligence.{0,30}(not used|prohibited|will not be used)",
        f.text,
        re.I,
    ):
        m = re.search(r"artificial intelligence", f.text, re.I)
        f.add(
            "Diagnostic artificial intelligence not used",
            quote_around(f.text, m) if m else f.evidence("privacy", "records"),
            "consistent",
            "none",
            "Chapter 183 permits, but does not require, a practitioner to use artificial intelligence for diagnostic recommendations if license scope, other law, and Texas Medical Board record standards are met, and if the use is disclosed to the patient. A policy that does not use diagnostic AI does not violate that permission.",
            [CIT["183_ai"], CIT["183_ai_review"]],
            "If diagnostic AI is later adopted, add patient disclosure and practitioner review against Texas Medical Board medical-record standards before relying on the output.",
            False,
        )
        return
    m = re.search(r"artificial intelligence|\bAI\b|machine learning", f.text)
    if not m:
        f.add(
            "Diagnostic artificial-intelligence disclosure not addressed",
            f.evidence("privacy", "records", "workstation"),
            "applicability_question",
            "low",
            "Health and Safety Code section 183.005 allows diagnostic use of artificial intelligence only within license scope, if not otherwise prohibited, if the practitioner reviews AI-created records consistent with Texas Medical Board standards, and if the use is disclosed to the patient. This policy is silent. Silence is not itself a violation unless practitioners use the technology. TRAIGA's governmental-entity definition excludes a hospital district; the health-care disclosure subsection text is not in this corpus.",
            [CIT["183_ai"], CIT["183_ai_review"], CIT["traiga_ex"]],
            "Confirm whether any practitioner uses diagnostic AI. If so, require disclosure to the patient and review of AI-created record entries. Do not treat the proposed HIPAA Security Rule as the source of this Texas duty.",
            True,
        )
        return
    disclosed = re.search(
        r"disclos\w+.{0,80}(patient|individual).{0,40}(artificial intelligence|\bAI\b)|(artificial intelligence|\bAI\b).{0,80}disclos",
        f.text,
        re.I,
    )
    if disclosed:
        f.add(
            "Patient disclosure of diagnostic artificial intelligence",
            quote_around(f.text, disclosed),
            "consistent",
            "none",
            "The policy discloses diagnostic use of artificial intelligence to patients, which section 183.005(b) requires when a practitioner uses AI for diagnosis or treatment recommendations. The practitioner must still review AI-created records consistent with Texas Medical Board standards.",
            [CIT["183_ai"], CIT["183_ai_review"], CIT["tmb_content"]],
            "Keep the patient-disclosure duty and the requirement that a licensed practitioner review AI-created entries before they are relied on.",
            False,
        )
    else:
        f.add(
            "Artificial intelligence discussed without required patient disclosure",
            quote_around(f.text, m),
            "gap",
            "high",
            "The policy discusses artificial intelligence but does not require a practitioner who uses it for diagnostic purposes to disclose that use to the patient, and it does not require review of AI-created records consistent with Texas Medical Board medical-record standards. Both are conditions of Health and Safety Code section 183.005.",
            [CIT["183_ai"], CIT["183_ai_review"], CIT["tmb_content"]],
            "Add patient disclosure and practitioner review of every AI-created record entry before it is used for diagnosis or treatment.",
            True,
        )


def run_part2(f):
    flag = part2_flag(f.text)
    if flag == "no":
        m = re.search(r"part\s*2|substance use", f.text, re.I)
        f.add(
            "Part 2 program disclaimed",
            quote_around(f.text, m) if m else f.evidence("privacy", "records"),
            "applicability_question",
            "low",
            "42 CFR Part 2 applies only to records of a federally assisted substance use disorder program. The document states that the district does not operate such a program. If that statement is accurate, Part 2 consent, notice, and qualified-service-organization duties do not attach. A later federal assistance grant, opioid-treatment program, or identified SUD unit would change the answer.",
            [CIT["p2_not_covered"], CIT["p2_fed"], CIT["p2_purpose"]],
            "Have counsel confirm the district receives no federal assistance for a program that holds itself out as providing SUD diagnosis, treatment, or referral for treatment.",
            True,
        )
        return
    if not f.has("privacy", "records", "breach", "baa"):
        return
    missing = []
    checks = [
        ("patient notice", r"federal law protects the confidentiality|notice of privacy practices of"),
        ("complaint process", r"complaint"),
        ("security of patient-identifying information", r"patient identifying information|2\.16"),
        ("breach of unsecured records", r"unsecured record|breach"),
        ("written consent elements", r"written consent"),
        ("redisclosure notice", r"redisclos|42 CFR part 2 prohibits"),
        ("qualified service organization", r"qualified service organization|\bQSO\b"),
        ("SUD counseling notes", r"counseling notes"),
    ]
    for name, pat in checks:
        if not re.search(pat, f.text, re.I):
            missing.append(name)
    if flag == "yes" and not missing:
        m = re.search(r"part\s*2|substance use disorder", f.text, re.I)
        f.add(
            "Part 2 consent, notice, and safeguard duties addressed",
            quote_around(f.text, m) if m else f.evidence("privacy"),
            "consistent",
            "none",
            "The document is written as applying to a Part 2 program and addresses notice, complaints, consent, redisclosure, counseling notes, and safeguards. Part 2 still does not compel a disclosure that HIPAA would permit, and a stricter Texas limit remains in force. The 2024 Part 2 amendments are in force; the compliance date of February 16, 2026 has passed relative to the corpus retrieval date.",
            [CIT["p2_notice"], CIT["p2_consent"], CIT["p2_tpo"], CIT["p2_sec"], CIT["p2_state"]],
            "Keep Part 2 records segmented where redisclosure limits still apply, and include the surviving Part 2 statement in the notice of privacy practices.",
            True,
        )
        return
    sev = "high" if flag == "yes" else "medium"
    cat = "gap" if flag == "yes" else "applicability_question"
    listed = ", ".join(missing[:6]) if missing else "core Part 2 duties"
    f.add(
        "42 CFR Part 2 duties for a possible federally assisted SUD program",
        f.evidence("privacy", "records", "breach", "baa"),
        cat,
        sev,
        "Part 2 applies only if the district operates a federally assisted program that provides SUD diagnosis, treatment, or referral for treatment. The configured entity may operate such a program. This document does not address: %s. If Part 2 applies, the program must give a patient notice, take complaints without retaliation, keep formal security procedures, apply HIPAA breach notification to unsecured records, use a compliant written consent, accompany redisclosures with the required notice, and use a qualified-service-organization agreement that is fully bound by Part 2. A HIPAA authorization or business associate agreement alone does not meet the QSO terms."
        % listed,
        [CIT["p2_notice"], CIT["p2_sec"], CIT["p2_breach"], CIT["p2_qso"], CIT["p2_qso2"], CIT["p2_consent"], CIT["p2_redis"], CIT["npp_part2"]],
        "Determine whether any unit is a federally assisted Part 2 program. If it is, adopt Part 2 notice, consent, QSO, counseling-note, and breach procedures, and do not treat Part 2 as optional.",
        True,
    )


def run_access_timing(f):
    if not f.has("records", "privacy"):
        return
    m = re.search(
        r"(?:within|no later than|not later than)\s+(\d+)\s*(calendar|business|working)?\s*days",
        f.text,
        re.I,
    )
    # Prefer a hit near access/copy language.
    chosen = None
    for hit in re.finditer(
        r"(?:within|no later than|not later than)\s+(\d+)\s*(calendar|business|working)?\s*days",
        f.text,
        re.I,
    ):
        ctx = f.text[max(0, hit.start() - 160) : hit.end() + 40].lower()
        if any(w in ctx for w in ("access", "copy", "copies", "inspect", "request for records", "medical record")):
            chosen = hit
            break
    if not chosen:
        f.add(
            "Time to provide a copy of the hospital record not stated",
            f.evidence("records", "privacy"),
            "gap",
            "medium",
            "The 2026 coordinated-care final rule is not yet effective, but its preamble describes existing Texas law as giving hospitals 15 days to receive a copy under Health and Safety Code section 241.154 and, for providers using a capable EHR, 15 days for an electronic copy under section 181.102. The operative Texas statute text is not in this corpus. The HIPAA access-deadline text of 45 CFR 164.524(b) is also not in the retrieved excerpt. A policy that omits a copy deadline cannot be checked against the shorter Texas description.",
            [CIT["tx_15"], CIT["tx_15e"], CIT["designate"], CIT["fees"]],
            "State a copy deadline no longer than the confirmed Texas hospital and electronic-copy periods, and have counsel verify sections 241.154 and 181.102 against the official statutes.",
            True,
        )
        return
    num = int(chosen.group(1))
    unit = (chosen.group(2) or "unspecified").lower()
    quote = quote_around(f.text, chosen)
    too_long = num > 15 or (unit in ("business", "working") and num >= 15)
    if too_long:
        f.add(
            "Record-copy deadline longer than the Texas period described by HHS",
            quote,
            "texas_stricter",
            "medium",
            "HHS's 2026 final-rule preamble, which itself is not effective until January 19, 2027, describes current Texas law as allowing hospitals 15 days to receive a copy and capable EHR users 15 days for an electronic copy. A 30-day or longer policy period tracks a common HIPAA period whose regulatory text is not in this corpus, but it is longer than the Texas period HHS describes. Counsel must confirm the official Texas text before treating this as a violation.",
            [CIT["tx_15"], CIT["tx_15e"], CIT["fees"], CIT["designate"]],
            "Shorten hospital and electronic-copy deadlines to the confirmed Texas periods, keep fees reasonable and cost-based, and require a signed written request before sending a copy to a designated third person.",
            True,
        )
    else:
        f.add(
            "Record-copy deadline within the Texas period described by HHS",
            quote,
            "consistent",
            "none",
            "The stated copy period is not longer than 15 days, which is the hospital and electronic-copy period HHS attributes to Texas law in the 2026 preamble. That preamble is not a substitute for the official statute. Designated-recipient requests must still be in writing, signed, and clear about where to send the copy.",
            [CIT["tx_15"], CIT["tx_15e"], CIT["designate"]],
            "Confirm the 15-day reading against official sections 241.154 and 181.102, and keep the signed-designation requirement.",
            True,
        )


def run_proposed_as_current(f):
    m = re.search(
        r"(hipaa|security rule|45\s*CFR).{0,80}(requires|required|must).{0,80}(72\s*hours|48\s*hours|multi-factor authentication|\bMFA\b)|(72\s*hours|48\s*hours|\bMFA\b).{0,60}(required by (?:hipaa|the security rule))",
        f.text,
        re.I,
    )
    if not m:
        return
    f.add(
        "Proposed HIPAA Security Rule treated as current law",
        quote_around(f.text, m),
        "applicability_question",
        "low",
        "The HIPAA Security Rule update published at 90 FR 898 is proposed only. It is not in force. Comment closed March 7, 2025, and no final rule was found as of the corpus date. A 72-hour restore, 48-hour backup age, annual written verification, MFA, or 24-hour contingency-plan notice is not a current legal mandate. An internal standard that is stricter than current law is allowed, but it must not be described as already required by the Security Rule.",
        [CIT["nprm_status"], CIT["nprm_72"], CIT["nprm_48"], CIT["nprm_mfa"], CIT["nprm_24"]],
        "Label any 72-hour, 48-hour, or MFA control as an internal or proposed standard, not as current HIPAA, until a final rule is effective.",
        True,
    )


def run_vacated(f):
    if not f.has("privacy", "breach"):
        return
    m = re.search(
        r"attestation.{0,40}(reproductive|164\.509)|reproductive health care.{0,40}(prohibit|attestation)",
        f.text,
        re.I,
    )
    if not m:
        return
    f.add(
        "Reproductive-health attestation or prohibition treated as current HIPAA",
        quote_around(f.text, m),
        "applicability_question",
        "medium",
        "The 2024 HIPAA reproductive-health privacy rule was vacated nationwide by Purl v. HHS, except the notice-of-privacy-practices changes for 42 CFR Part 2 records. Attestation under 45 CFR 164.509 and the reproductive-health use prohibition are not current law, even though they may still appear in the eCFR extract. The surviving Part 2 notice language should be kept if the district is a Part 2 program.",
        [CIT["vacated"], CIT["npp_part2"]],
        "Remove reliance on the vacated attestation and reproductive-health prohibition. Keep the Part 2 notice statement if a Part 2 program is operated.",
        True,
    )


def run_shared_passwords(f):
    if not f.has("authentication", "workstation", "privacy"):
        return
    bad = re.search(
        r"(may|can|permitted to|allowed to)\s+share\s+passwords?|shared\s+(passwords?|accounts?|log-?ins?)\s+(are|is)\s+(permitted|allowed|acceptable)|generic\s+(user\s+)?accounts?\s+(are|is)\s+(permitted|allowed)",
        f.text,
        re.I,
    )
    if bad and not _negated(f.text, bad):
        f.add(
            "Shared or generic user accounts permitted",
            quote_around(f.text, bad),
            "conflict",
            "high",
            "The Security Rule requires a unique name and/or number for identifying and tracking user identity, and procedures to verify that a person seeking access is the one claimed. Shared passwords or generic accounts defeat that tracking. Password management is addressable, but unique user identification is required.",
            [CIT["unique_id"], CIT["auth_person"], CIT["password"]],
            "Prohibit shared passwords and generic ePHI accounts, assign a unique identifier to each user, and document any addressable password standard that is not adopted.",
            True,
        )


def run_addressable_optional(f):
    if not f.has("authentication", "audit", "workstation", "incident", "backup", "contingency", "privacy"):
        return
    bad = re.search(
        r"addressable.{0,50}(optional|not required|may ignore|need not|discretion to skip)|encryption is not required and will not|will not encrypt",
        f.text,
        re.I,
    )
    if bad and not _negated(f.text, bad):
        ctx = f.text[max(0, bad.start() - 40) : bad.end() + 80]
        if re.search(r"equivalent alternative|not reasonable and appropriate", ctx, re.I):
            return
        f.add(
            "Addressable safeguard treated as optional without an alternative",
            quote_around(f.text, bad),
            "conflict",
            "high",
            "An addressable implementation specification is not optional. The entity must assess whether it is reasonable and appropriate and either implement it or document why it is not and implement an equivalent alternative if reasonable and appropriate. Required specifications must be implemented. The proposal to abolish the addressable category is not current law.",
            [CIT["addr_assess"], CIT["addr_alt"], CIT["req_impl"], CIT["encrypt"], CIT["nprm_addr"]],
            "Either implement the addressable safeguard, including encryption where reasonable, or document the assessment and any equivalent alternative. Do not call the specification optional.",
            True,
        )


def run_pattern_checks(f):
    sec = ["authentication", "audit", "workstation", "incident", "backup", "contingency", "sanctions"]
    checks = [
        dict(
            topic="Confidentiality, integrity, and availability of ePHI",
            type_keys=sec + ["privacy"],
            pos=[r"confidentiality, integrity, and availability|confidentiality and integrity"],
            neg=[r"not required to (ensure|protect) the confidentiality"],
            gap_sev="high",
            analysis_ok="The policy states the general Security Rule duty to protect confidentiality, integrity, and availability of electronic protected health information. That duty applies to all ePHI the entity creates, receives, maintains, or transmits, scaled to size, complexity, and risk, including a rural critical access hospital.",
            analysis_gap="The policy does not state the general duty to ensure confidentiality, integrity, and availability of all electronic protected health information and to protect against reasonably anticipated threats and impermissible uses. That duty is the floor for every security policy.",
            analysis_bad="The policy disclaims the duty to protect confidentiality, integrity, or availability of ePHI. 45 CFR 164.306(a) does not allow that disclaimer.",
            action_ok="Keep the general-duty statement and tie each later control back to it.",
            action_gap="Add the 45 CFR 164.306(a) duties, including workforce compliance, and note that flexibility does not excuse a required specification.",
            action_bad="Delete the disclaimer and adopt the general security duties for all ePHI.",
            cites=[CIT["cia"], CIT["flex_size"], CIT["183_safeguard"], CIT["safeguards"]],
        ),
        dict(
            topic="Security risk analysis",
            type_keys=["authentication", "audit", "incident", "contingency", "privacy", "workstation"],
            pos=[r"risk analysis|risk assessment"],
            neg=[r"(do not|not required to|will not) (conduct|perform).{0,20}risk (analysis|assessment)"],
            gap_sev="high",
            analysis_ok="The policy requires a risk analysis. For a critical access hospital that attests to Medicare Promoting Interoperability, the analysis must also address encryption of ePHI created or maintained by certified EHR technology. Encryption itself remains an addressable Security Rule specification until a final rule changes that status.",
            analysis_gap="A required risk analysis of threats and vulnerabilities to confidentiality, integrity, and availability of ePHI is not stated. Promoting Interoperability also expects a CAH to conduct or review that analysis, including encryption of ePHI in certified EHR technology. The annual written-assessment cadence in the Security Rule NPRM is proposed only and is not current law.",
            analysis_bad="The policy says a risk analysis is not required. 45 CFR 164.308(a)(1)(ii)(A) makes the risk analysis a required implementation specification.",
            action_ok="Document the analysis, include certified-EHR encryption, and update it when systems or threats change.",
            action_gap="Require an accurate and thorough risk analysis covering all ePHI systems, including the EHR, clinic, and backups, and address encryption of ePHI in certified EHR technology.",
            action_bad="Remove the waiver and require the risk analysis before other safeguards are treated as complete.",
            cites=[CIT["risk_analysis"], CIT["pi_sra"], CIT["risk_mgmt"], CIT["nprm_status"]],
        ),
        dict(
            topic="Risk management",
            type_keys=sec,
            pos=[r"risk management|reduce risks and vulnerabilities|mitigat\w+ (identified )?risk"],
            neg=[r"risk management is not required"],
            gap_sev="high",
            analysis_ok="The policy includes risk management to reduce risks to a reasonable and appropriate level, which is a required specification.",
            analysis_gap="Risk management sufficient to reduce risks to a reasonable and appropriate level is not stated. A risk analysis without risk management does not meet 45 CFR 164.308(a)(1).",
            analysis_bad="The policy rejects risk management. That specification is required.",
            action_ok="Tie implemented controls to risks identified in the analysis and revisit them after material changes.",
            action_gap="Add a risk-management step that selects safeguards sufficient for 45 CFR 164.306(a), considering size, cost, and rural capability.",
            action_bad="Require risk management; do not treat identified risks as optional to address.",
            cites=[CIT["risk_mgmt"], CIT["cia"], CIT["flex_size"]],
        ),
        dict(
            topic="Assigned security responsibility",
            type_keys=sec + ["privacy"],
            pos=[r"security official|security officer|chief information security|HIPAA security"],
            neg=[r"no security official|security official is not required"],
            gap_sev="high",
            analysis_ok="The policy identifies a security official responsible for developing and implementing the required security policies. The NPRM proposal to require that identification in a particular written form is not current law, but naming the role in this written policy satisfies the current standard.",
            analysis_gap="The policy does not identify the security official responsible for the Security Rule policies and procedures. That assignment is a required standard, not an addressable one.",
            analysis_bad="The policy says a security official is not required. That conflicts with 45 CFR 164.308(a)(2).",
            action_ok="Keep a named office, not only a vendor, accountable for the security policies.",
            action_gap="Name the security official and the privacy official if this manual also covers privacy complaints and training.",
            action_bad="Designate a security official in the policy.",
            cites=[CIT["sec_official"]],
        ),
        dict(
            topic="Workforce sanctions for privacy and security violations",
            type_keys=["sanctions", "privacy", "authentication"],
            pos=[r"sanction"],
            neg=[r"sanctions do not apply|no sanctions|will not sanction|management is exempt|executives are exempt|physicians are exempt from sanction"],
            gap_sev="high",
            analysis_ok="The policy applies sanctions to workforce members who violate privacy or security policies. Current law covers members of the workforce, not only employees. Whether medical staff are workforce is a facts-and-circumstances question for counsel.",
            analysis_gap="Neither the required security sanction specification nor the privacy sanction standard is stated. Both require appropriate sanctions against workforce members who fail to comply.",
            analysis_bad="The policy exempts a class of workforce members, or disclaims sanctions. Sanctions must be applied to workforce members who violate the privacy or security policies. Exempting management is not consistent with those standards.",
            action_ok="Apply the sanction range consistently, document the action, and coordinate it with the local-government disciplinary file retention period.",
            action_gap="Add a sanction policy covering all workforce members for both privacy and security violations, with a documented range of actions.",
            action_bad="Remove the exemption and apply appropriate sanctions to all workforce members, including management.",
            cites=[CIT["sanction_sec"], CIT["sanction_priv"], CIT["gr_disc"]],
            bad_sev="high",
        ),
        dict(
            topic="Unique user identification",
            type_keys=["authentication", "workstation"],
            pos=[r"unique (user|identifier|name|id)|unique name and/or number"],
            neg=[r"unique user identification is not required|shared (accounts|logins) are (required|the standard)"],
            gap_sev="high",
            analysis_ok="The policy assigns a unique identifier for tracking user identity, which is a required implementation specification.",
            analysis_gap="Unique user identification is a required specification and is not stated. Addressable password rules do not replace it.",
            analysis_bad="The policy rejects unique user identification. That specification is required.",
            action_ok="Prohibit shared credentials and keep the unique identifier in audit logs.",
            action_gap="Assign a unique name and/or number to each user and technology account that can access ePHI.",
            action_bad="Require unique user identification for every person who accesses ePHI.",
            cites=[CIT["unique_id"], CIT["auth_person"]],
        ),
        dict(
            topic="Person or entity authentication",
            type_keys=["authentication"],
            pos=[r"authenticat"],
            neg=[r"authentication is not required"],
            gap_sev="high",
            analysis_ok="The policy requires authentication of a person or entity seeking access to ePHI. Multi-factor authentication is in the proposed Security Rule and is not current law, but it may be adopted as a reasonable measure.",
            analysis_gap="The policy does not require procedures to verify that a person or entity seeking access to ePHI is the one claimed. That standard is not addressable.",
            analysis_bad="The policy waives authentication. 45 CFR 164.312(d) does not allow a waiver.",
            action_ok="Keep authentication in front of ePHI systems and do not describe MFA as already mandated by HIPAA.",
            action_gap="Add procedures to verify the identity of each person or entity before access to ePHI, and assess MFA as a reasonable measure without calling the NPRM binding.",
            action_bad="Require authentication; do not leave ePHI systems open after a shared or unverified login.",
            cites=[CIT["auth_person"], CIT["nprm_mfa"], CIT["nprm_status"]],
        ),
        dict(
            topic="Emergency access procedure",
            type_keys=["authentication", "contingency"],
            pos=[r"emergency access|break-?glass|access during an emergency"],
            neg=[r"no emergency access|emergency access is prohibited"],
            gap_sev="high",
            analysis_ok="The policy has a procedure for obtaining necessary ePHI during an emergency, which is a required specification and supports emergency-mode operations.",
            analysis_gap="Emergency access to ePHI is a required specification and is not stated. Contingency planning does not replace a procedure for obtaining necessary ePHI during an emergency.",
            analysis_bad="The policy forbids emergency access. The Security Rule requires a procedure for obtaining necessary ePHI during an emergency.",
            action_ok="Test the emergency-access procedure with the contingency plan and audit its use.",
            action_gap="Add a break-glass or equivalent emergency-access procedure, and log each use.",
            action_bad="Replace the prohibition with a controlled emergency-access procedure.",
            cites=[CIT["emerg_access"], CIT["emode"]],
        ),
        dict(
            topic="Termination of access",
            type_keys=["authentication", "sanctions"],
            pos=[r"terminat\w+ access|access (is|shall be|must be) (removed|revoked|disabled).{0,40}(terminat|separat|end of employment)"],
            neg=[r"access (may|will) continue after (termination|separation)"],
            gap_sev="medium",
            analysis_ok="The policy terminates access when employment or another workforce arrangement ends. That addressable specification should be implemented or an equivalent alternative documented.",
            analysis_gap="Termination of access when a workforce arrangement ends is an addressable specification and is not addressed. For a hospital district, failing to disable access of separated workforce members is rarely reasonable.",
            analysis_bad="The policy continues access after separation. That is not consistent with the termination-procedures specification unless an equivalent alternative is documented, which this text does not do.",
            action_ok="Include volunteers, contractors, and medical-staff workforce members in the termination checklist.",
            action_gap="Add a termination checklist that disables ePHI access when employment or another arrangement ends, and document the assessment.",
            action_bad="Disable access at separation unless counsel documents a specific equivalent alternative.",
            cites=[CIT["termination"], CIT["workforce_sec"]],
            gap_cat="gap",
        ),
        dict(
            topic="Password management",
            type_keys=["authentication"],
            pos=[r"password"],
            neg=[],
            gap_sev="medium",
            analysis_ok="The policy addresses passwords. Password management is addressable: the district must implement it if reasonable and appropriate, or document why not and use an equivalent alternative. The NPRM would not freeze a single password formula.",
            analysis_gap="Password creation, change, and safeguarding are not addressed. The specification is addressable, so the district must assess it and either implement it or document an equivalent alternative. Silence is not an assessment.",
            analysis_bad="The password language conflicts with the Security Rule.",
            action_ok="Keep a prohibition on shared passwords and review the standard when vendor defaults change.",
            action_gap="Add procedures for creating, changing, and safeguarding passwords, or document an equivalent alternative such as phishing-resistant authentication.",
            action_bad="Rewrite the password standard to match the addressable specification.",
            cites=[CIT["password"], CIT["addr_assess"], CIT["addr_alt"]],
            attorney_ok=True,
        ),
        dict(
            topic="Automatic logoff",
            type_keys=["authentication", "workstation"],
            pos=[r"automatic log-?off|session timeout|inactivity"],
            neg=[r"automatic log-?off is not required and will not"],
            gap_sev="low",
            analysis_ok="Automatic logoff is addressed. It is addressable. A predetermined inactivity period should be set for workstations that can access ePHI, including devices that perform workstation functions.",
            analysis_gap="Automatic logoff is an addressable specification and is not mentioned. The district must assess it for workstations and similar devices that access ePHI.",
            analysis_bad="The policy rejects automatic logoff without documenting why it is not reasonable or what equivalent alternative is used.",
            action_ok="Apply the timeout to shared clinical workstations and document any clinical exception.",
            action_gap="Assess automatic logoff and either implement a predetermined inactivity timeout or document an equivalent alternative.",
            action_bad="Document the assessment and implement logoff or an equivalent alternative.",
            cites=[CIT["logoff"], CIT["addr_assess"], CIT["ws_def"]],
        ),
        dict(
            topic="Encryption of ePHI",
            type_keys=["authentication", "workstation", "backup", "privacy"],
            pos=[r"encrypt"],
            neg=[r"will not encrypt|encryption is prohibited|encryption is optional and will not be used"],
            gap_sev="medium",
            analysis_ok="Encryption is addressed. Under the current Security Rule it is addressable for data at rest and for transmission when deemed appropriate. Unsecured PHI is PHI not rendered unusable, unreadable, or indecipherable by a methodology specified in HHS guidance. A CAH Promoting Interoperability attestation must also address encryption of ePHI in certified EHR technology inside the risk analysis. The NPRM proposal to make encryption mandatory is not current law.",
            analysis_gap="Encryption of ePHI at rest and in transmission is not addressed. It is addressable, not optional: the district must assess it and implement it if reasonable and appropriate, or document why not and any equivalent alternative. Breach-notification duties turn in part on whether PHI is unsecured.",
            analysis_bad="The policy refuses encryption without an equivalent alternative. That does not meet the addressable-specification rule, and it leaves PHI unsecured for breach-notification purposes unless another specified methodology is used.",
            action_ok="Document the encryption methods against the HHS guidance used to define unsecured PHI, and do not call the NPRM effective.",
            action_gap="Assess encryption at rest and in transit, implement it where reasonable, and connect the decision to the unsecured-PHI definition.",
            action_bad="Reverse the refusal or document a specific equivalent alternative and why encryption is not reasonable.",
            cites=[CIT["encrypt"], CIT["tx_encrypt"], CIT["unsecured"], CIT["pi_sra"], CIT["addr_alt"], CIT["nprm_status"]],
            attorney_ok=True,
        ),
        dict(
            topic="Audit controls",
            type_keys=["audit", "authentication"],
            pos=[r"audit (log|trail|control)|record and examine activity"],
            neg=[r"audit (logs|controls) are not required|will not log"],
            gap_sev="high",
            analysis_ok="The policy requires mechanisms that record and examine activity in systems containing ePHI, which is the audit-controls standard.",
            analysis_gap="Audit controls that record and examine activity in information systems containing or using ePHI are not stated. That standard is not addressable.",
            analysis_bad="The policy rejects audit logging. 45 CFR 164.312(b) requires mechanisms that record and examine activity in ePHI systems.",
            action_ok="Include EHR, email, and backup systems that contain ePHI, and review the logs on a defined schedule.",
            action_gap="Implement hardware, software, or procedural audit controls for every system that contains or uses ePHI.",
            action_bad="Require audit controls; do not operate ePHI systems without a record of activity.",
            cites=[CIT["audit_ctrl"], CIT["activity_review"]],
        ),
        dict(
            topic="Information system activity review",
            type_keys=["audit", "incident"],
            pos=[r"review.{0,30}(audit )?log|access report|information system activity|regularly review"],
            neg=[r"logs will not be reviewed|activity review is not required"],
            gap_sev="high",
            analysis_ok="The policy requires regular review of information-system activity such as audit logs, access reports, or security-incident tracking. The NPRM's real-time monitoring and 12-month test cadence are proposed only.",
            analysis_gap="Regular review of audit logs, access reports, and security-incident tracking reports is a required specification and is not stated. Recording activity without review does not meet 45 CFR 164.308(a)(1)(ii)(D).",
            analysis_bad="The policy says activity logs will not be reviewed. That required specification cannot be waived.",
            action_ok="Define how often each log type is reviewed and who escalates anomalies to the incident process.",
            action_gap="Add a procedure to regularly review audit logs, access reports, and security-incident tracking reports.",
            action_bad="Require regular review of system-activity records.",
            cites=[CIT["activity_review"], CIT["audit_ctrl"], CIT["nprm_status"]],
        ),
        dict(
            topic="Workstation use and security",
            type_keys=["workstation"],
            pos=[r"workstation"],
            neg=[r"workstations are out of scope|only desktops are workstations|smartphones are not subject|mobile devices are not workstations"],
            gap_sev="high",
            analysis_ok="The policy addresses workstation use or security. Current law defines a workstation as an electronic computing device, including a laptop or desktop or any other device that performs similar functions, plus electronic media in its immediate environment. The proposal to add servers, virtual devices, and smart phones as examples is not current law, but a device that performs similar functions is already covered.",
            analysis_gap="Workstation-use and workstation-security standards are not stated. The district must specify proper functions, how they are performed, and the physical surroundings of workstations that can access ePHI, and must restrict physical access to authorized users.",
            analysis_bad="The policy excludes laptops, phones, or other devices that perform workstation functions. The current definition is not limited to desktop computers. Treating those devices as outside the policy is not consistent with 45 CFR 164.304 and 164.310.",
            action_ok="Apply the same use and physical-security rules to laptops, tablets, and other devices that perform similar functions.",
            action_gap="Specify proper functions, physical surroundings, and authorized-user restrictions for every workstation class that can access ePHI.",
            action_bad="Bring mobile and similar devices inside the workstation standards.",
            cites=[CIT["ws_use"], CIT["ws_sec"], CIT["ws_def"], CIT["nprm_ws"]],
        ),
        dict(
            topic="Disposal and media re-use",
            type_keys=["workstation", "records", "backup"],
            pos=[r"dispos|sanitiz|media re-?use|wipe|destruction of (media|devices|drives)"],
            neg=[r"media (may|can) be re-?used without|disposal is not required"],
            gap_sev="high",
            analysis_ok="The policy addresses final disposition of ePHI or removal of ePHI before media re-use. Both are required specifications. Part 2, if applicable, separately requires sanitizing media so patient-identifying information is non-retrievable.",
            analysis_gap="Disposal of ePHI and removal of ePHI before media re-use are required specifications and are not stated. Device surplus, trade-in, and copier hard drives are common gaps for a rural hospital.",
            analysis_bad="The policy allows media re-use or disposal without removing ePHI. That conflicts with the required device and media controls.",
            action_ok="Cover copiers, biomedical devices, and backup media, and keep a record of destruction.",
            action_gap="Add required disposal and media re-use procedures, including sanitizing media before surplus or repair.",
            action_bad="Prohibit re-use or release of media until ePHI is removed and non-retrievable.",
            cites=[CIT["disposal"], CIT["reuse"], CIT["device_std"], CIT["p2_destroy_e"]],
        ),
        dict(
            topic="Security incident response and reporting",
            type_keys=["incident", "breach"],
            pos=[r"security incident"],
            neg=[r"security incidents need not be documented|will not respond to security incidents"],
            gap_sev="high",
            analysis_ok="The policy addresses security incidents. The required specification is to identify and respond, mitigate harmful effects to the extent practicable, and document incidents and outcomes. A security incident is broader than a breach. The NPRM proposals on root-cause eradication and a 24-hour contingency-activation notice are not current law.",
            analysis_gap="Security incident procedures are not stated. The district must identify and respond to suspected or known incidents, mitigate harmful effects, and document incidents and their outcomes. Not every incident is a breach, but every breach is an incident that must also be assessed under the Breach Notification Rule.",
            analysis_bad="The policy declines to respond to or document security incidents. That required specification cannot be waived.",
            action_ok="Route confirmed incidents that may be breaches into the breach-notification procedure, and keep the outcome documentation.",
            action_gap="Adopt an incident procedure covering identification, response, mitigation, and documentation, and define the handoff to breach notification.",
            action_bad="Require identification, response, mitigation, and documentation of security incidents.",
            cites=[CIT["incident_resp"], CIT["incident_def"], CIT["nprm_status"], CIT["nprm_24"]],
        ),
        dict(
            topic="Data backup of exact ePHI copies",
            type_keys=["backup", "contingency"],
            pos=[r"backup|retrievable exact cop|exact cop"],
            neg=[r"backups are not required|will not back up|backup is optional"],
            gap_sev="high",
            analysis_ok="The policy requires backups. The required specification is to create and maintain retrievable exact copies of ePHI. A 48-hour maximum backup age and monthly restoration testing appear only in the proposed Security Rule and are not current mandates. An internal standard that meets them is allowed.",
            analysis_gap="A required data-backup plan for retrievable exact copies of ePHI is not stated. Summaries or partial exports are not the specification. The proposed 48-hour copy-age rule must not be described as current law.",
            analysis_bad="The policy treats backup as optional. Data backup is a required contingency-plan specification.",
            action_ok="Confirm copies are exact and retrievable, store them consistent with the U.S. EHR storage duty, and test restoration. Do not cite the NPRM as the legal source of any 48-hour goal.",
            action_gap="Establish and implement procedures to create and maintain retrievable exact copies of ePHI, including EHR and clinic systems.",
            action_bad="Make exact, retrievable backups mandatory for ePHI.",
            cites=[CIT["backup"], CIT["backup_move"], CIT["nprm_48"], CIT["nprm_status"], CIT["183_store"]],
        ),
        dict(
            topic="Disaster recovery",
            type_keys=["contingency", "backup"],
            pos=[r"disaster recovery|restore (any )?loss|restoration of (data|systems)"],
            neg=[r"disaster recovery is not required|will not restore"],
            gap_sev="high",
            analysis_ok="The policy includes disaster recovery or restoration of lost data, which is a required specification. A 72-hour restore target in the NPRM is proposed only. An internal 72-hour goal is not a current legal requirement and is not a violation.",
            analysis_gap="Procedures to restore any loss of data are a required specification and are not stated. Backup without a restore procedure does not meet the contingency-plan standard. Do not treat the proposed 72-hour restore rule as current law.",
            analysis_bad="The policy rejects restoration of lost data. Disaster recovery is a required specification.",
            action_ok="Keep restore procedures implementable in emergency mode, and label any 72-hour goal as internal unless a final rule takes effect.",
            action_gap="Add procedures to restore any loss of ePHI and critical systems, and test them.",
            action_bad="Require procedures to restore lost data.",
            cites=[CIT["disaster"], CIT["nprm_72"], CIT["nprm_status"]],
        ),
        dict(
            topic="Emergency mode operation",
            type_keys=["contingency"],
            pos=[r"emergency mode|downtime procedure|continuation of critical"],
            neg=[r"emergency mode is not required"],
            gap_sev="high",
            analysis_ok="The policy addresses emergency-mode operation so critical processes that protect ePHI can continue. That specification is required.",
            analysis_gap="An emergency-mode operation plan is a required specification and is not stated. Disaster recovery restores data; emergency mode keeps critical security processes running during the emergency. Both are required. Local government essential records needed to resume operations should be identified in the same planning.",
            analysis_bad="The policy rejects emergency-mode operations. That required specification cannot be waived.",
            action_ok="Include downtime documentation, emergency access, and protection of essential local-government records.",
            action_gap="Add emergency-mode procedures for critical processes that protect ePHI, and identify essential records under the Local Government Records Act.",
            action_bad="Require emergency-mode procedures.",
            cites=[CIT["emode"], CIT["emerg_access"], CIT["lg_essential"], CIT["gr_disaster"]],
        ),
        dict(
            topic="Contingency plan testing",
            type_keys=["contingency", "backup"],
            pos=[r"test(ing)? (and|&) revis|periodic test|tabletop|test the (plan|backup|restore)"],
            neg=[],
            gap_sev="medium",
            analysis_ok="Testing or revision of contingency plans is addressed. The specification is addressable. The NPRM's annual and monthly test cadences are not current law.",
            analysis_gap="Periodic testing and revision of contingency plans is addressable and not mentioned. For a critical access hospital, some form of restore test is ordinarily reasonable. The proposed monthly backup-restore test is not a current mandate.",
            analysis_bad="Testing was rejected without an alternative.",
            action_ok="Record test results and revise the plan when the test fails. Do not cite the NPRM cadence as HIPAA.",
            action_gap="Assess periodic testing and either test backup restoration and downtime procedures or document an equivalent alternative.",
            action_bad="Assess and document testing or an equivalent alternative.",
            cites=[CIT["test_cont"], CIT["addr_assess"], CIT["nprm_status"]],
        ),
        dict(
            topic="Security awareness and malicious software",
            type_keys=["authentication", "incident", "sanctions", "privacy"],
            pos=[r"security awareness|security training|workforce training|train"],
            neg=[r"training is not required|no security training"],
            gap_sev="medium",
            analysis_ok="Workforce training or security awareness is addressed. Privacy training is required for all workforce members, including training after a material policy change. Security awareness training is a standard with addressable specifications for reminders, malicious software, log-in monitoring, and passwords. The NPRM's every-12-months and 30-day new-user rules are proposed only.",
            analysis_gap="Security awareness training and privacy workforce training are not stated. A covered entity must train workforce members on privacy policies and must implement a security awareness program. Malicious-software procedures are addressable and should be assessed.",
            analysis_bad="The policy says training is not required. Privacy training is a required standard.",
            action_ok="Train new workforce members within a reasonable time and retrain when policies materially change. Do not present an annual cadence as already required by the Security Rule.",
            action_gap="Add privacy training and a security awareness program, including procedures for guarding against, detecting, and reporting malicious software.",
            action_bad="Require workforce training on the privacy and security policies.",
            cites=[CIT["training"], CIT["malware"], CIT["login_mon"], CIT["nprm_status"]],
        ),
        dict(
            topic="Periodic evaluation of security measures",
            type_keys=sec,
            pos=[r"periodic (technical|evaluation)|technical and nontechnical evaluation|evaluate the security"],
            neg=[],
            gap_sev="medium",
            analysis_ok="The policy calls for periodic evaluation of security measures after environmental or operational changes, consistent with 45 CFR 164.308(a)(8) and the maintenance duty in 45 CFR 164.306(e).",
            analysis_gap="A periodic technical and nontechnical evaluation of whether security policies meet the Security Rule is not stated. The maintenance standard also requires review and modification of security measures as needed, with documentation updates.",
            analysis_bad="Evaluation was rejected.",
            action_ok="Re-evaluate after EHR replacement, a new clinic system, or a material incident.",
            action_gap="Schedule a periodic evaluation and an extra evaluation after operational changes that affect ePHI.",
            action_bad="Require periodic evaluation.",
            cites=[CIT["evaluation"], CIT["maintain"]],
        ),
        dict(
            topic="Written business associate assurances",
            type_keys=["baa", "privacy"],
            pos=[r"business associate (agreement|contract)|written (contract|agreement).{0,40}business associate|satisfactory assurances"],
            neg=[r"business associate agreement is not required|may disclose to a vendor without a contract"],
            gap_sev="high",
            analysis_ok="The policy requires satisfactory assurances through a written business associate contract or other arrangement before a business associate creates, receives, maintains, or transmits ePHI. A subcontractor of the business associate is the business associate's obligation, not the covered entity's, unless the district contracts directly. If both parties are governmental entities, a memorandum of understanding may be used.",
            analysis_gap="The policy does not require a written contract or other arrangement with the required assurances before a business associate handles PHI or ePHI. That is a required specification. Local Schedule GR retains contracts for four years after expiration, which is shorter than the six-year HIPAA documentation period.",
            analysis_bad="The policy allows disclosure to a vendor without a business associate contract. That is not consistent with 45 CFR 164.308(b) or 164.502(e).",
            action_ok="Flow down breach reporting, Part 2 qualified-service-organization terms if applicable, U.S. EHR storage, and a vendor duty to return records in a usable format.",
            action_gap="Require a written BAA meeting 45 CFR 164.314(a) and 164.504(e) before PHI is shared, and retain it for at least six years after it last was in effect.",
            action_bad="Stop vendor disclosure of PHI until a compliant written agreement is in place.",
            cites=[CIT["ba_assure"], CIT["ba_written"], CIT["ba_sub"], CIT["mou"], CIT["gr_contract"], CIT["h285"]],
        ),
        dict(
            topic="Business associate use, safeguards, and breach reporting",
            type_keys=["baa"],
            pos=[r"not use or further disclose|only as permitted|report.{0,40}(breach|security incident)"],
            neg=[r"business associate may use (phi|protected health information) for any purpose"],
            gap_sev="high",
            analysis_ok="The agreement limits further use and requires reporting of breaches or security incidents. The contract must also require safeguards, Security Rule compliance for ePHI, subcontractor flow-down, access, amendment, accounting, HHS access to books, return or destruction at termination, and termination for a material breach.",
            analysis_gap="The business associate document does not state the core limits: no use or disclosure beyond the contract or law, safeguards, and reporting of security incidents including breaches of unsecured PHI. Those are required contract terms.",
            analysis_bad="The agreement lets the business associate use PHI for any purpose. That conflicts with 45 CFR 164.504(e)(2).",
            action_ok="Compare the form against the full 164.504(e)(2) list, including return or destruction and subcontractor flow-down.",
            action_gap="Add the required contract terms: limited use, safeguards, incident and breach reporting, subcontractors, individual rights support, HHS access, return or destruction, and termination.",
            action_bad="Replace the open-ended use permission with the regulatory limits.",
            cites=[CIT["ba_nouse"], CIT["ba_report"], CIT["ba_comply"], CIT["ba_524"], CIT["ba_526"], CIT["ba_528"], CIT["ba_hhs"], CIT["ba_term"], CIT["ba_sub_priv"]],
        ),
        dict(
            topic="Cure or termination of a business associate pattern of violations",
            type_keys=["baa", "privacy"],
            pos=[r"cure the breach|end the violation|material (term|breach)|terminat\w+ the (contract|agreement)"],
            neg=[],
            gap_sev="medium",
            analysis_ok="The policy or agreement addresses cure or termination if the business associate violates a material term. A covered entity that knows of a pattern of material violations and does not take reasonable steps to cure or end them, and terminate if feasible, is itself out of compliance.",
            analysis_gap="The document does not say the district will take reasonable steps to cure or end a known pattern of business-associate violations and terminate the arrangement if those steps fail. That duty sits on the covered entity, not only in the contract form.",
            analysis_bad="The cure duty was rejected.",
            action_ok="Document known violations, the cure steps, and the termination decision.",
            action_gap="Add a procedure to cure, end, or terminate a business associate's material pattern of violations.",
            action_bad="Restore the cure-or-terminate duty.",
            cites=[CIT["ba_pattern"], CIT["ba_term"]],
        ),
        dict(
            topic="Minimum necessary standard",
            type_keys=["privacy", "baa"],
            pos=[r"minimum necessary"],
            neg=[r"minimum necessary applies to (all|every).{0,40}including treatment|minimum necessary (applies|is required) for treatment disclosures"],
            gap_sev="high",
            analysis_ok="The policy states the minimum-necessary standard. It should also state the exceptions, including disclosures to or requests by a health care provider for treatment. Role-based access should identify who needs which categories of PHI.",
            analysis_gap="The minimum-necessary standard is not stated. A covered entity must make reasonable efforts to limit PHI to the minimum necessary for the use, disclosure, or request, except for the regulatory exceptions, including treatment disclosures to a health care provider.",
            analysis_bad="The policy applies minimum necessary to treatment disclosures to a health care provider. That is an express exception. Applying the limit there can conflict with 45 CFR 164.502(b)(2).",
            action_ok="Identify workforce roles and the PHI categories each role may use, and except treatment disclosures to providers.",
            action_gap="Add minimum necessary, the treatment exception, and a role-based access rule.",
            action_bad="Except disclosures to or requests by a health care provider for treatment from the minimum-necessary limit.",
            cites=[CIT["min_nec"], CIT["min_nec_tx"], CIT["access_auth"]],
            bad_cat="conflict",
        ),
        dict(
            topic="Individual right of access to PHI",
            type_keys=["privacy", "records"],
            pos=[r"right (of|to) access|inspect and (obtain|copy)|request (a )?copy"],
            neg=[r"patients (may|shall) not (inspect|access|obtain) their (own )?(record|phi)"],
            gap_sev="high",
            analysis_ok="The policy recognizes an individual's access to PHI. A request to send the copy to a designated person must be in writing, signed, and clear about the recipient. Fees, if charged, may include only the permitted labor, supplies, postage, and agreed summary costs. A denial must be timely, written, and in plain language.",
            analysis_gap="The policy does not state the individual's right of access to PHI, which is a required disclosure under the Privacy Rule. Part 2 does not prohibit a program from giving a patient access to the patient's own records. Texas copy-timing text is not fully in this corpus.",
            analysis_bad="The policy denies patients access to their own records. That conflicts with the required-disclosure rule, subject only to the regulatory grounds for denial.",
            action_ok="Keep the signed designated-recipient rule, cost-based fees, and written denials with complaint instructions.",
            action_gap="Add the right to inspect and obtain a copy, the designated-person rule, cost-based fees only, and written denial requirements.",
            action_bad="Recognize the right of access and limit denials to the regulatory grounds.",
            cites=[CIT["req_access"], CIT["designate"], CIT["fees"], CIT["fees_labor"], CIT["denial"], CIT["p2_access"]],
        ),
        dict(
            topic="Accounting of disclosures",
            type_keys=["privacy", "records"],
            pos=[r"accounting of disclosures"],
            neg=[r"no accounting|accounting is not required"],
            gap_sev="high",
            analysis_ok="The policy provides an accounting of disclosures. HIPAA covers the six years before the request, with stated exceptions such as treatment, payment, and health care operations. A Part 2 accounting of consent-based disclosures is limited to three years and is a separate right if Part 2 applies. Using three years for all PHI would be too short.",
            analysis_gap="The right to an accounting of disclosures for the six years before the request is not stated. Business associates must also make accounting information available.",
            analysis_bad="The policy denies an accounting. An individual has a right to an accounting of covered disclosures for the six years before the request.",
            action_ok="Keep the six-year HIPAA period and, if Part 2 applies, a separate three-year accounting for consent-based Part 2 disclosures.",
            action_gap="Add the six-year accounting right, the exceptions, and the business-associate duty to supply the information.",
            action_bad="Provide the accounting required by 45 CFR 164.528.",
            cites=[CIT["accounting"], CIT["ba_528"], CIT["p2_acct"]],
        ),
        dict(
            topic="Privacy complaints and non-retaliation",
            type_keys=["privacy", "sanctions"],
            pos=[r"complaint"],
            neg=[r"complaints will not be accepted|waive the right to (file )?a complaint"],
            gap_sev="high",
            analysis_ok="The policy provides a complaint process. A covered entity must document complaints and their disposition. A Part 2 program, if operated, must also accept complaints and may not retaliate or require a waiver of the complaint right as a condition of treatment.",
            analysis_gap="A process for individuals to complain about privacy policies or compliance is not stated. That standard is required, and complaints must be documented.",
            analysis_bad="The policy refuses complaints or requires a waiver. That conflicts with the complaint standard and, if Part 2 applies, with 42 CFR 2.4.",
            action_ok="Document each complaint and its disposition, and name a contact in the notice of privacy practices.",
            action_gap="Add a complaint process, document dispositions, and prohibit retaliation and waiver demands.",
            action_bad="Accept complaints and do not condition treatment on a waiver of complaint rights.",
            cites=[CIT["complaints"], CIT["p2_complaint"], CIT["p2_retaliate"]],
        ),
        dict(
            topic="Administrative, technical, and physical privacy safeguards",
            type_keys=["privacy"],
            pos=[r"safeguard"],
            neg=[],
            gap_sev="high",
            analysis_ok="The policy requires safeguards for PHI. Chapter 183 separately requires reasonable and appropriate administrative, physical, and technical safeguards for electronic health record information, and limits access to workforce duties related to treatment, payment, or health care operations.",
            analysis_gap="Privacy safeguards and the chapter 183 EHR safeguard duty are not stated. A covered entity must have administrative, technical, and physical safeguards to protect PHI and to limit incidental uses.",
            analysis_bad="Safeguards were disclaimed.",
            action_ok="Align role-based EHR access with the treatment, payment, and health care operations limit in section 183.002(b).",
            action_gap="Add privacy safeguards and the chapter 183 EHR safeguard and workforce-access limits.",
            action_bad="Require safeguards for PHI and EHR information.",
            cites=[CIT["safeguards"], CIT["183_safeguard"], CIT["183_access"]],
        ),
        dict(
            topic="Notice of privacy practices",
            type_keys=["privacy"],
            pos=[r"notice of privacy"],
            neg=[r"notice of privacy practices is not required"],
            gap_sev="high",
            analysis_ok="The policy addresses a notice of privacy practices. If the district is a Part 2 program, the notice must include the surviving Part 2 statement that those records are not used in legal proceedings against the patient except with consent or a qualifying court order. The rest of the 2024 reproductive-health rule was vacated.",
            analysis_gap="A notice of privacy practices is not addressed. The corpus excerpt does not contain the full 45 CFR 164.520 content list. If Part 2 applies, the retained Part 2 notice statement is in force.",
            analysis_bad="The policy says a notice of privacy practices is not required.",
            action_ok="Update the notice for the Part 2 statement if a Part 2 program is operated, and do not add the vacated reproductive-health attestation language as current law.",
            action_gap="Maintain a notice of privacy practices and have counsel check it against the official 45 CFR 164.520 text, which is not fully in this corpus.",
            action_bad="Provide a notice of privacy practices.",
            cites=[CIT["npp_part2"], CIT["vacated"], CIT["privacy_app"]],
            attorney_ok=True,
        ),
        dict(
            topic="Texas electronic-disclosure authorization",
            type_keys=["privacy", "baa"],
            pos=[r"electronic disclosure|separate authorization|181\.154"],
            neg=[r"electronic disclosure does not require authorization"],
            gap_sev="high",
            gap_cat="texas_stricter",
            analysis_ok="The policy addresses Texas electronic-disclosure authorization. Section 181.154 generally requires a separate authorization for each electronic disclosure, with exceptions including disclosure to another covered entity for treatment, payment, or health care operations, and disclosures otherwise authorized by state or federal law. Chapter 181's covered-entity definition includes a governmental unit and a health care facility, which reaches this hospital district.",
            analysis_gap="Health and Safety Code section 181.154 is stricter than a bare HIPAA permission for some electronic disclosures: a separate authorization is required for each electronic disclosure unless an exception applies, including treatment, payment, or health care operations to another covered entity, or another law authorizes the disclosure. The policy does not state that Texas limit.",
            analysis_bad="The policy says electronic disclosure never needs authorization. That is broader than section 181.154, which requires a separate authorization unless a listed exception applies.",
            action_ok="Train staff on the TPO exception and on when a separate authorization is still required, including non-TPO electronic disclosures.",
            action_gap="Add the section 181.154 rule and its treatment, payment, and health care operations exception for disclosures to another covered entity.",
            action_bad="Remove the blanket waiver and apply section 181.154 unless an exception applies.",
            cites=[CIT["181_edisclose"], CIT["181_edisclose_ex"], CIT["181_def"], CIT["181_5k"]],
        ),
        dict(
            topic="Confidential communications and paid-in-full restriction",
            type_keys=["privacy"],
            pos=[r"confidential communication|alternative means or at alternative locations|paid in full"],
            neg=[r"will not accommodate confidential communication|will not honor a restriction"],
            gap_sev="medium",
            analysis_ok="The policy addresses confidential communications or the mandatory restriction when the individual pays in full. A provider must accommodate reasonable requests for alternative means or locations and may not require an explanation as a condition of the accommodation. The paid-in-full restriction on health-plan disclosure is mandatory when the regulatory conditions are met.",
            analysis_gap="The policy does not state the right to request confidential communications or the mandatory restriction on disclosure to a health plan for an item the individual paid in full. Both are individual-rights standards.",
            analysis_bad="The policy refuses confidential communications or a paid-in-full restriction. A covered health care provider must accommodate reasonable confidential-communication requests and must agree to the paid-in-full health-plan restriction when the conditions are met.",
            action_ok="Do not demand a reason as a condition of a confidential-communication request.",
            action_gap="Add confidential communications and the paid-in-full health-plan restriction.",
            action_bad="Honor reasonable confidential-communication requests and the paid-in-full restriction.",
            cites=[CIT["conf_comm"], CIT["no_explain"], CIT["restrict_pay"]],
        ),
        dict(
            topic="Verification before disclosure",
            type_keys=["privacy"],
            pos=[r"verif"],
            neg=[],
            gap_sev="medium",
            analysis_ok="The policy includes verification of identity or authority before disclosure, consistent with 45 CFR 164.514(h), outside the 45 CFR 164.510 situations.",
            analysis_gap="The policy does not require verification of the identity and authority of a person requesting PHI when those are not already known. That step is required before most disclosures.",
            analysis_bad="Verification was rejected.",
            action_ok="Keep a reasonable-reliance rule for facially valid legal process, and do not treat a subpoena alone as a HIPAA authorization.",
            action_gap="Add identity and authority verification before disclosure, and coordinate it with hospital-licensing limits on subpoenas.",
            action_bad="Require verification before disclosure.",
            cites=[CIT["verify"], CIT["241_subp"], CIT["mr_release"]],
        ),
        dict(
            topic="Sale of protected health information",
            type_keys=["privacy"],
            pos=[r"sale of (phi|protected health information)|remuneration"],
            neg=[r"may sell (phi|protected health information)"],
            gap_sev="medium",
            analysis_ok="The policy addresses sale of PHI or remuneration in exchange for PHI. A disclosure in exchange for remuneration is a sale unless a regulatory exception applies.",
            analysis_gap="The policy does not address the prohibition on the sale of PHI. A disclosure where the entity receives remuneration in exchange for the PHI is a sale unless an exception applies.",
            analysis_bad="The policy permits sale of PHI. That conflicts with the sale prohibition unless a listed exception applies and any required authorization is obtained.",
            action_ok="List the exceptions the district actually uses, such as a cost-based public-health or research fee, and prohibit other sales.",
            action_gap="Prohibit sale of PHI except where a regulatory exception applies.",
            action_bad="Remove permission to sell PHI except under a documented regulatory exception.",
            cites=[CIT["sale"]],
        ),
        dict(
            topic="Litigation, audit, and public-information hold on destruction",
            type_keys=["records", "privacy"],
            pos=[r"litigation|legal hold|public information request|until the (action|matter) is (resolved|closed)"],
            neg=[r"destroy (records|charts) even if (litigation|a lawsuit)"],
            gap_sev="high",
            analysis_ok="The policy holds records that are in litigation, a claim, an audit, or a public-information request. Local Schedule HR and the Local Government Records Act prohibit destruction while such an action is open, and the hospital schedule separately says medical records in known unresolved litigation may not be destroyed.",
            analysis_gap="The retention policy does not hold records involved in litigation, a claim, an audit, or a public-information request. A local government record may not be destroyed while such an action is open, even if the retention period has otherwise expired. Hospital medical records in known unresolved litigation have a separate statutory hold noted in Local Schedule HR.",
            analysis_bad="The policy allows destruction during litigation. That conflicts with the local-government hold and with the hospital litigation note in Local Schedule HR.",
            action_ok="Apply the hold to electronic copies and to records stored by a vendor.",
            action_gap="Add a hold for litigation, claims, audits, public-information requests, and other open actions, and a specific hold for hospital charts in known unresolved litigation.",
            action_bad="Prohibit destruction while litigation or another listed action is open.",
            cites=[CIT["hr_hold"], CIT["hr_litnote"], CIT["gr_hold"], CIT["hr_no_dispose"]],
        ),
        dict(
            topic="Permanent index to patient medical records",
            type_keys=["records"],
            pos=[r"index.{0,40}permanent|permanent.{0,40}index|master index"],
            neg=[r"index (may|can) be destroyed"],
            gap_sev="medium",
            analysis_ok="The policy keeps an index or master index, which Local Schedule HR makes permanent for local public hospitals.",
            analysis_gap="Local Schedule HR makes the index to patient medical records permanent. The policy does not say the index is kept permanently. Destroying the index when charts are destroyed is not consistent with that series.",
            analysis_bad="The policy allows destruction of the patient index. HR4800-02 assigns that index a permanent retention period.",
            action_ok="Keep the index even after individual charts meet their retention period and are destroyed.",
            action_gap="Designate the index to patient medical records as a permanent record.",
            action_bad="Stop destruction of the patient index and retain it permanently.",
            cites=[CIT["hr_index"], CIT["hr_no_dispose"]],
        ),
        dict(
            topic="Public Information Act and medical-committee confidentiality",
            type_keys=["privacy", "records"],
            pos=[r"public information|chapter 552|not subject to disclosure|medical committee|peer review"],
            neg=[r"all records are public|medical committee records are public|peer review (records|minutes) are public"],
            gap_sev="medium",
            analysis_ok="The policy recognizes that some records are not public information. Medical-committee records and proceedings are confidential and are not subject to court subpoena. Records a medical committee or compliance officer gives the governing body of a hospital district are not subject to Government Code chapter 552. A hospital-district employee or officer may also request withholding of information that would compromise safety. Communicable-disease case reports are not public information. Mental-health communications are confidential.",
            analysis_gap="The policy does not address the Public Information Act exceptions that apply to a hospital district. Treating PHI, medical-committee records, communicable-disease reports, or mental-health records as ordinary public information would conflict with those statutes. The Open Meetings Act text itself is not in this corpus; closed-meeting authority for receiving medical-committee reports is in Health and Safety Code section 161.032.",
            analysis_bad="The policy treats confidential medical, committee, or disease records as public. That conflicts with section 161.032, section 81.046, chapter 611, or the hospital-district safety exception, depending on the record.",
            action_ok="Route public-information requests through the officer for public information and keep the request file for the Local Schedule GR period.",
            action_gap="State that PHI, medical-committee records, communicable-disease reports, and mental-health records are not released as ordinary public information, and preserve the closed-meeting path for committee reports to the board.",
            action_bad="Remove the statement that those records are public, and apply the statutory exceptions.",
            cites=[CIT["med_comm"], CIT["med_comm_pia"], CIT["closed_mtg"], CIT["pia_emp"], CIT["cd_conf"], CIT["mh_conf"], CIT["gr_pia"], CIT["gr_pia_ex"]],
        ),
        dict(
            topic="Parent or conservator access to a minor's electronic health record",
            type_keys=["records", "privacy"],
            pos=[r"parent|managing conservator|guardian"],
            neg=[r"parents? (shall|may|will) not (have |be given )?access"],
            gap_sev="medium",
            analysis_ok="The policy addresses a parent, conservator, or guardian. Section 183.006 requires the EHR system to allow a minor's parent, or managing conservator or guardian, complete and unrestricted access immediately, unless access is restricted by state or federal law or a court order. A minor for that section is 17 or younger and not emancipated for general purposes. Part 2 may limit consent by the minor alone when state law gives the minor capacity to consent to SUD treatment.",
            analysis_gap="The policy does not address a parent's, managing conservator's, or guardian's access to a minor's electronic health record. Section 183.006 requires the EHR to allow complete and unrestricted access immediately unless state or federal law or a court order restricts it. Part 2 minor-consent rules can be that restricting law.",
            analysis_bad="The policy denies parent access without limiting the denial to state or federal law or a court order. Section 183.006 requires immediate complete access unless one of those restrictions applies.",
            action_ok="Document the legal or court-order basis before restricting any part of a minor's EHR from a parent or conservator.",
            action_gap="Configure the EHR so a parent or managing conservator has immediate complete access unless a specific law or court order restricts it, and train staff on Part 2 minor consent.",
            action_bad="Remove the blanket denial and restrict parent access only when law or a court order requires it.",
            cites=[CIT["183_minor"], CIT["p2_minor"], CIT["mh_nodis"]],
            attorney_ok=True,
        ),
        dict(
            topic="Credit score and voter-registration data in the EHR",
            type_keys=["records", "privacy"],
            pos=[r"credit score|voter registration"],
            neg=[r"(collect|store|share).{0,20}(credit score|voter registration)"],
            gap_sev="medium",
            analysis_ok="The policy mentions credit-score or voter-registration data. Section 183.004 forbids collecting, storing, or sharing that information in the individual's electronic health record.",
            analysis_gap="The policy does not forbid collecting, storing, or sharing an individual's credit score or voter-registration status in the electronic health record. Section 183.004 prohibits that practice. This is a Texas EHR limit, not a HIPAA standard.",
            analysis_bad="The policy appears to allow credit-score or voter-registration data in the EHR. Section 183.004 prohibits collecting, storing, or sharing that information in the EHR.",
            action_ok="Confirm registration and billing systems do not write credit score or voter-registration status into the EHR.",
            action_gap="Add an explicit prohibition on credit-score and voter-registration data in the EHR.",
            action_bad="Stop collecting, storing, or sharing credit-score and voter-registration status in the EHR.",
            cites=[CIT["183_credit"], CIT["183_def"]],
        ),
        dict(
            topic="Vendor return of electronically stored local-government records",
            type_keys=["baa", "backup", "contingency", "records"],
            pos=[r"return (the )?(data|records)|usable format|format accessible"],
            neg=[r"vendor may refuse|vendor owns the records"],
            gap_sev="medium",
            analysis_ok="The policy addresses return of records or data by a contractor. Local Government Code section 205.009 prohibits a contractor that stores local-government record data from refusing to provide that data timely in a format the government can use. Chapter 285 allows a hospital district to contract for services, but it does not waive records duties.",
            analysis_gap="The policy does not require a storage or EHR vendor to return local-government record data timely in a usable format. Section 205.009 forbids the vendor from refusing. A business associate agreement should also require return or destruction of PHI at termination if feasible.",
            analysis_bad="The policy lets a vendor refuse access or claim ownership of district records. That conflicts with section 205.009 and with the local-government record definition.",
            action_ok="Put the usable-format return duty in every EHR, backup, and cloud contract.",
            action_gap="Add a contract term that the vendor must return record data timely in a format the district can use, and cannot condition ordinary access on a dispute.",
            action_bad="Remove vendor ownership or refusal language and require timely return in a usable format.",
            cites=[CIT["vendor_lock"], CIT["elec_ok"], CIT["ba_term"], CIT["h285"], CIT["lg_record"]],
        ),
        dict(
            topic="Facility access controls",
            type_keys=["workstation", "contingency"],
            pos=[r"facility access|physical access|visitor"],
            neg=[],
            gap_sev="medium",
            analysis_ok="Physical facility access is addressed. The standard requires limiting physical access to electronic information systems and the facilities that house them, while still allowing properly authorized access, including in support of emergency restoration.",
            analysis_gap="Facility access controls are not stated. The district must limit physical access to ePHI systems and the buildings that house them, while allowing authorized access. Contingency operations, a facility security plan, and visitor controls are addressable and should be assessed.",
            analysis_bad="Facility access was rejected.",
            action_ok="Include server rooms, record rooms, and clinic sites, not only the hospital lobby.",
            action_gap="Add facility access controls for buildings and rooms that house ePHI systems, with an emergency-access path.",
            action_bad="Limit physical access to ePHI systems and their facilities.",
            cites=[CIT["facility"], CIT["ws_sec"]],
        ),
        dict(
            topic="Log-in monitoring and malicious software",
            type_keys=["authentication", "audit", "incident"],
            pos=[r"malicious software|malware|antivirus|failed log-?in|log-?in monitor"],
            neg=[],
            gap_sev="low",
            analysis_ok="The policy addresses malicious software or log-in monitoring. Both are addressable security-awareness specifications and should be implemented if reasonable and appropriate.",
            analysis_gap="Procedures for guarding against, detecting, and reporting malicious software, and for monitoring log-in attempts, are addressable and not mentioned. They should be assessed for a hospital that runs an EHR.",
            analysis_bad="The specifications were rejected without an alternative.",
            action_ok="Report malware detections into the security-incident procedure.",
            action_gap="Assess and implement malicious-software controls and log-in monitoring, or document equivalent alternatives.",
            action_bad="Document the assessment and an equivalent alternative.",
            cites=[CIT["malware"], CIT["login_mon"], CIT["addr_assess"]],
        ),
        dict(
            topic="Hybrid-entity designation",
            type_keys=["privacy"],
            pos=[r"hybrid entity|health care component"],
            neg=[],
            gap_sev="low",
            gap_cat="applicability_question",
            analysis_ok="The policy discusses a hybrid-entity or health-care-component designation. If the district designates components, it must include every component that would be a covered entity or business associate if it were a separate legal entity, and it must document the designation.",
            analysis_gap="The policy does not say whether the hospital district is a hybrid entity. A district that also performs non-covered functions may designate health care components, but if it does, it must include every component that would itself be a covered entity or business associate and must document the designation. Whether this district has non-covered components is a facts question.",
            analysis_bad="The hybrid designation is inconsistent with the rule.",
            action_ok="Document the component list and apply Privacy and Security Rule policies inside each health care component.",
            action_gap="Have counsel decide whether to designate health care components and, if so, document the designation.",
            action_bad="Correct the designation so every covered component is included.",
            cites=[CIT["hybrid"], CIT["privacy_app"]],
            attorney_gap=True,
            attorney_ok=True,
        ),
    ]

    for spec in checks:
        f.pattern_check(
            topic=spec["topic"],
            type_keys=spec["type_keys"],
            pos=spec["pos"],
            neg=spec.get("neg") or [],
            gap_sev=spec["gap_sev"],
            gap_cat=spec.get("gap_cat", "gap"),
            analysis_ok=spec["analysis_ok"],
            analysis_gap=spec["analysis_gap"],
            analysis_bad=spec["analysis_bad"],
            action_ok=spec["action_ok"],
            action_gap=spec["action_gap"],
            action_bad=spec["action_bad"],
            cites=spec["cites"],
            attorney_gap=spec.get("attorney_gap", True),
            attorney_bad=spec.get("attorney_bad", True),
            attorney_ok=spec.get("attorney_ok", False),
            ok_cat=spec.get("ok_cat", "consistent"),
            bad_cat=spec.get("bad_cat", "conflict"),
            bad_sev=spec.get("bad_sev", "high"),
        )


def run_mentioned_types(f):
    for key, info in f.types.items():
        if info["primary"]:
            continue
        f.add(
            "Separate %s not contained in this document" % info["label"],
            info["quote"],
            "applicability_question",
            "low",
            "The document mentions %s but does not appear to be that policy. Requirements for that policy type were not fully scored against this text. The district still needs a compliant document of that type if the activity exists."
            % info["label"],
            [CIT["cia"], CIT["privacy_app"]],
            "Confirm the separate %s exists, is current, and is the document that should be checked for that topic."
            % info["label"],
            True,
        )


def run_rhc_retention_note(f):
    if not f.has("records"):
        return
    if not re.search(r"rural health clinic|\bRHC\b", f.text, re.I):
        f.add(
            "Rural health clinic retention not distinguished from hospital retention",
            f.evidence("records"),
            "applicability_question",
            "medium",
            "The district operates a rural health clinic. Local Schedule HR cites 7 years from the last entry for Medicare-certified rural health clinic patient records under 42 CFR 491.10(c). Medicaid provider records for a hospital-based RHC are listed at 10 years, and freestanding RHC Medicaid records at 6 years. The clinic record should not be given only the shorter Medicare period if the hospital-based Medicaid series applies. Which series applies is a facts question.",
            [CIT["hr_rhc"], CIT["hr_rhc_hb"], CIT["hr_mcaid"], CIT["hr_10"]],
            "Identify whether the clinic is hospital-based or freestanding and apply the longest applicable Medicare, Medicaid, and Local Schedule HR period.",
            True,
        )


def select_findings(findings):
    rank_cat = {
        "conflict": 0,
        "texas_stricter": 1,
        "gap": 2,
        "applicability_question": 3,
        "overlap": 4,
        "consistent": 5,
    }
    rank_sev = {"high": 0, "medium": 1, "low": 2, "none": 3}

    def sort_key(item):
        return (rank_cat.get(item["category"], 9), rank_sev.get(item["severity"], 9), item["_order"])

    ordered = sorted(findings, key=sort_key)
    bad = [x for x in ordered if x["category"] in ("conflict", "texas_stricter")]
    gaps = [x for x in ordered if x["category"] in ("gap", "applicability_question")]
    good = [x for x in ordered if x["category"] in ("consistent", "overlap")]
    chosen = []
    seen = set()

    def take(bucket, limit):
        for item in bucket:
            if id(item) in seen:
                continue
            chosen.append(item)
            seen.add(id(item))
            if len([c for c in chosen if c in bucket]) >= limit:
                return

    take(bad, 12)
    take(gaps, 12)
    take(good, 10)
    for item in ordered:
        if len(chosen) >= MAX_FINDINGS:
            break
        if id(item) in seen:
            continue
        chosen.append(item)
        seen.add(id(item))
    chosen.sort(key=lambda item: item["_order"])
    out = []
    for i, item in enumerate(chosen, 1):
        clean = {
            "id": "F%d" % i,
            "topic": item["topic"],
            "plan_quote": item["plan_quote"],
            "category": item["category"],
            "severity": item["severity"],
            "analysis": item["analysis"],
            "federal_citations": item["federal_citations"],
            "texas_citations": item["texas_citations"],
            "recommended_action": item["recommended_action"],
            "needs_attorney": item["needs_attorney"],
        }
        out.append(clean)
    return out


# ---------------------------------------------------------------------------
# Applicable rules, attorney review, not-in-corpus
# ---------------------------------------------------------------------------

def applicable_rules():
    rows = [
        (
            "HIPAA Privacy Rule, 45 CFR Part 164 Subpart E",
            "federal",
            "yes",
            "in_force",
            "A hospital district that operates a hospital and rural health clinic and transmits standard transactions is a HIPAA covered entity for PHI it creates or receives.",
            CIT["privacy_app"],
        ),
        (
            "HIPAA Security Rule, 45 CFR Part 164 Subpart C",
            "federal",
            "yes",
            "in_force",
            "The Security Rule applies to electronic PHI the covered entity or its business associates create, receive, maintain, or transmit, with required and addressable specifications.",
            CIT["cia"],
        ),
        (
            "HIPAA Breach Notification Rule, 45 CFR Part 164 Subpart D",
            "federal",
            "yes",
            "in_force",
            "Breach notification applies to breaches of unsecured PHI on or after September 23, 2009, including the low-probability standard in the current regulatory text.",
            CIT["breach_app"],
        ),
        (
            "42 CFR Part 2, confidentiality of substance use disorder patient records",
            "federal",
            "unclear",
            "in_force",
            "Part 2 applies only if a federally assisted program provides SUD diagnosis, treatment, or referral for treatment; the district may operate such a program, which this policy text may not resolve.",
            CIT["p2_not_covered"],
        ),
        (
            "HIPAA Privacy Rule reproductive-health amendments, 89 FR 32976",
            "federal",
            "no",
            "withdrawn",
            "That final rule was vacated nationwide, except notice-of-privacy-practices changes for Part 2 records, and must not be applied as current law.",
            CIT["vacated"],
        ),
        (
            "HIPAA Security Rule cybersecurity NPRM, 90 FR 898",
            "federal",
            "no",
            "proposed",
            "The proposal is not in force, the comment period is closed, and no final rule was found as of the corpus date, so it is not a current requirement.",
            CIT["nprm_status"],
        ),
        (
            "HIPAA Privacy Rule coordinated-care amendments, 91 FR 74848",
            "federal",
            "yes",
            "final_not_yet_effective",
            "The amendments are final but not effective until January 19, 2027, with a compliance date of July 19, 2027, and are not yet in the eCFR text used here.",
            CIT["fr2026_note"],
        ),
        (
            "Medicare Promoting Interoperability security-risk-analysis measure, 42 CFR Part 495",
            "federal",
            "unclear",
            "in_force",
            "A critical access hospital that attests to Medicare Promoting Interoperability must report a security risk analysis that addresses encryption of ePHI in certified EHR technology; whether this district attests is not in the policy.",
            CIT["pi_sra"],
        ),
        (
            "Texas Medical Records Privacy Act, Health and Safety Code chapter 181",
            "texas_privacy_ai",
            "yes",
            "in_force",
            "Chapter 181's covered-entity definition includes a governmental unit and a health care facility that assembles or stores PHI, which includes this hospital district, and it adds electronic-disclosure limits.",
            CIT["181_def"],
        ),
        (
            "Texas electronic health record requirements, Health and Safety Code chapter 183",
            "texas_privacy_ai",
            "yes",
            "in_force",
            "Chapter 183 uses the chapter 181 covered-entity definition, does not exclude hospitals or hospital districts, and its U.S.-storage duty applies to storage on or after January 1, 2026.",
            CIT["183_def"],
        ),
        (
            "Texas Responsible Artificial Intelligence Governance Act, Business and Commerce Code chapter 552",
            "texas_privacy_ai",
            "no",
            "in_force",
            "The governmental-entity definition expressly excludes a hospital district, so TRAIGA duties written for governmental entities do not apply on that definition; the health-care disclosure subsection text is not in this corpus.",
            CIT["traiga_ex"],
        ),
        (
            "TSLAC Local Schedule HR, 13 TAC section 7.136",
            "texas_local_government",
            "yes",
            "in_force",
            "Local Schedule HR is a mandatory minimum retention schedule for local public hospitals and hospital districts and cannot be shortened by a local records-control schedule.",
            CIT["hr_include"],
        ),
        (
            "TSLAC Local Schedule GR, 13 TAC section 7.126",
            "texas_local_government",
            "yes",
            "in_force",
            "Local Schedule GR sets mandatory minimums for records common to all local governments, including policy manuals, contracts, public-information requests, and disaster plans.",
            CIT["gr_policy"],
        ),
        (
            "Local Government Records Act, Local Government Code chapter 201",
            "texas_local_government",
            "yes",
            "in_force",
            "A hospital district is a special-purpose district and therefore a local government, and its records are local-government records regardless of medium.",
            CIT["lg_def"],
        ),
        (
            "Local Government Code chapter 203, records-control retention floor",
            "texas_local_government",
            "yes",
            "in_force",
            "A local retention period may not be shorter than a period set by state or federal law or by a Commission retention schedule.",
            CIT["ret_floor"],
        ),
        (
            "Local Government Code chapter 205, electronic storage of records",
            "texas_local_government",
            "yes",
            "in_force",
            "The district may store records electronically if it meets Commission standards, and a storage vendor may not refuse timely access in a usable format.",
            CIT["elec_ok"],
        ),
        (
            "Texas Public Information Act hospital-district safety exception, Government Code section 552.150",
            "texas_local_government",
            "yes",
            "in_force",
            "Information in a hospital district's custody about an employee or officer is excepted from public disclosure when the statutory safety showing is made.",
            CIT["pia_emp"],
        ),
        (
            "Medical committee confidentiality, Health and Safety Code section 161.032",
            "texas_local_government",
            "yes",
            "in_force",
            "Medical-committee records are confidential, and a hospital-district board may receive those reports in a closed meeting; the records are not subject to Government Code chapter 552.",
            CIT["med_comm"],
        ),
        (
            "Communicable-disease confidentiality, Health and Safety Code section 81.046",
            "texas_privacy_ai",
            "yes",
            "in_force",
            "Reports and records of cases or suspected cases furnished to a public-health authority are confidential and are not public information, with listed exceptions.",
            CIT["cd_conf"],
        ),
        (
            "Hospital district chapter 281 (counties of at least 190,000)",
            "enabling_act",
            "no",
            "in_force",
            "Chapter 281 authorizes districts only in counties of at least 190,000, so it does not by its terms apply to a small rural critical-access county; the district's own enabling act is not in this corpus.",
            CIT["h281_pop"],
        ),
        (
            "Hospital district chapter 282 (counties of 75,000 or less)",
            "enabling_act",
            "unclear",
            "in_force",
            "Chapter 282 can authorize a district in a county of 75,000 or less with the stated valuation, but whether this district was created under that chapter is not in the policy or the corpus.",
            CIT["h282"],
        ),
        (
            "Special hospital-district contracting authority, Health and Safety Code section 285.091",
            "enabling_act",
            "yes",
            "in_force",
            "A hospital district created under general or special law may contract with public or private entities as necessary to carry out district functions, which is the vehicle for business-associate and vendor contracts.",
            CIT["h285"],
        ),
        (
            "Hospital districts created by voter approval, Health and Safety Code chapter 286",
            "enabling_act",
            "unclear",
            "in_force",
            "Chapter 286 is one constitutional creation path; it applies only if this district was created under that chapter, which the policy and this corpus do not establish.",
            CIT["h286"],
        ),
    ]
    out = []
    for law, layer, applies, status, why, cite in rows:
        cites = filter_cites([cite])
        if not cites:
            continue
        out.append(
            {
                "law": law,
                "layer": layer,
                "applies": applies,
                "status": status,
                "why": why,
                "citation": cites[0],
            }
        )
    return out


def base_attorney_review():
    return [
        {
            "issue": "Which enabling act created this hospital district",
            "why": "Chapters 281, 282, and 286 are population- or election-specific. Chapter 281 does not fit a county under 190,000. Named special-district acts for Eastland and Runnels are listed as source ids but their text is not in the corpus. Records duties in section 281.073 should not be assumed.",
            "citations": filter_cites([CIT["h281_pop"], CIT["h282"], CIT["h286"], CIT["h281_rec"]]),
        },
        {
            "issue": "Whether any unit is a federally assisted Part 2 program",
            "why": "Part 2 is mandatory if it applies and does not apply to ordinary emergency or medical SUD information outside a Part 2 program. The configured entity may operate such a program. Counsel must decide before Part 2 gaps are treated as violations.",
            "citations": filter_cites([CIT["p2_fed"], CIT["p2_not_covered"], CIT["p2_purpose"]]),
        },
        {
            "issue": "Hospital-based versus freestanding rural health clinic retention",
            "why": "Medicare RHC records are cited at 7 years, Medicaid hospital-based RHC records at 10 years, and freestanding RHC Medicaid records at 6 years. The longest applicable series controls, and the clinic's status is a facts question.",
            "citations": filter_cites([CIT["hr_rhc"], CIT["hr_rhc_hb"], CIT["hr_10"]]),
        },
        {
            "issue": "Proposed HIPAA Security Rule must not be implemented as current law",
            "why": "90 FR 898 would remove the addressable category, add MFA, a 72-hour restore, 48-hour backup age, and a 24-hour contingency-activation notice. It is proposed only. Stricter internal standards are allowed if labeled as internal.",
            "citations": filter_cites([CIT["nprm_status"], CIT["nprm_addr"], CIT["nprm_72"], CIT["nprm_24"]]),
        },
        {
            "issue": "2026 coordinated-care Privacy Rule is final but not yet effective",
            "why": "91 FR 74848 is effective January 19, 2027, with compliance July 19, 2027, and is not in the eCFR extract. Do not treat its amendments as current policy requirements. Its preamble description of Texas 15-day copy timelines should be confirmed against the official statutes.",
            "citations": filter_cites([CIT["fr2026_note"], CIT["tx_15"], CIT["tx_15e"]]),
        },
        {
            "issue": "Vacated reproductive-health rule versus surviving Part 2 notice language",
            "why": "Purl v. HHS vacated the reproductive-health prohibition and attestation nationwide. The notice-of-privacy-practices changes for Part 2 records were excepted. Policies should not require the vacated attestation.",
            "citations": filter_cites([CIT["vacated"], CIT["npp_part2"]]),
        },
        {
            "issue": "Addressable specifications require a documented assessment, not a tool pass-fail",
            "why": "Encryption, automatic logoff, password management, contingency testing, and several facility and device controls are addressable. This checker can see whether the policy mentions them. It cannot decide whether an equivalent alternative is reasonable for this rural district.",
            "citations": filter_cites([CIT["addr_assess"], CIT["addr_alt"], CIT["encrypt"]]),
        },
        {
            "issue": "Governmental-entity business associate arrangement",
            "why": "If the business associate is also a governmental entity, a memorandum of understanding or other law may replace parts of the contract form. A private vendor still needs a written business associate contract. Section 285.091 authorizes district contracts but does not dilute HIPAA terms.",
            "citations": filter_cites([CIT["mou"], CIT["ba_written"], CIT["h285"]]),
        },
        {
            "issue": "Longer of HIPAA and TSLAC retention periods controls",
            "why": "Security Rule documentation is 6 years from creation or last effective date. Local Schedule GR policy manuals are until superseded plus 5 years. A local period may not be shorter than federal law. Hospital charts follow HR4800-04 even if 42 CFR 482.24 states 5 years, and 482.24 may not be the CAH condition.",
            "citations": filter_cites([CIT["doc_6yr"], CIT["gr_policy"], CIT["ret_floor"], CIT["hr_10"], CIT["mr_5"]]),
        },
        {
            "issue": "Critical access hospital medical-record condition of participation",
            "why": "42 CFR 485.638 is the CAH medical-record condition and its text is not in this corpus. 42 CFR 482.24 is the hospital condition. Do not treat a 5-year federal hospital period as authority to undercut Local Schedule HR.",
            "citations": filter_cites([CIT["mr_5"], CIT["hr_10"]]),
        },
    ]


def not_in_corpus(text):
    items = [
        "42 CFR 485.638 critical-access-hospital medical record services condition of participation (listed as its own source id; text not in the retrieved excerpts).",
        "42 CFR 160.103 definitions of covered entity, business associate, and protected health information (source id listed; text not in the retrieved excerpts).",
        "45 CFR 164.524(b) time limit for acting on a request for access (not in the retrieved Privacy Rule excerpt).",
        "45 CFR 164.404(c) content elements for notice to individuals (the retrieved excerpt under the 164.404 heading is business-associate notification text).",
        "45 CFR 164.406 and 164.408 regulatory text (only 2013 preamble descriptions of media notice and the annual Secretary log were retrieved).",
        "Tex. Bus. & Com. Code chapter 521 breach-notice timelines (source id listed; operative notice deadlines not in the retrieved excerpts). Local Government Code section 205.010 incorporates the chapter 521 definition only.",
        "Tex. Gov't Code chapter 551 Open Meetings Act operative text (source id listed; not in the retrieved excerpts). Closed-meeting authority for medical-committee reports is cited from Health and Safety Code section 161.032.",
        "Tex. Gov't Code sections 2054.0965 and 2054.5191, and section 2063.103, cybersecurity and artificial-intelligence training (named in source notes; operative training text not in the retrieved excerpts).",
        "Tex. Bus. & Com. Code section 552.051 health-care artificial-intelligence disclosure (named in the source title; subsection text not in the retrieved excerpt).",
        "Special District Local Laws chapters 1023, 1072, and 1073 (Eastland and Runnels hospital-district enabling acts are source ids only; text not in the corpus).",
        "Executive commissioner medical-record retention rules referenced by Health and Safety Code section 281.073(b) (rule text not in the corpus).",
        "42 CFR 491.10 regulatory text (only the Local Schedule HR citation of a 7-year rural health clinic period was retrieved).",
        "HIPAA fundraising opt-out details in 45 CFR 164.514(f)(2) (the retrieved excerpt starts the fundraising standard and does not include the opt-out condition).",
        "Texas hospital copy-fee schedule in Health and Safety Code section 241.154 (only an HHS preamble parenthetical of 15 days was retrieved, not the statute).",
    ]
    extra = []
    if re.search(r"telemedicine|telehealth", text or "", re.I):
        extra.append(
            "Telemedicine duties in Occupations Code chapter 111 are a listed source id, but the chapter text is not in the retrieved corpus."
        )
    if re.search(r"prior authorization|utilization review", text or "", re.I):
        extra.append(
            "Texas prior-authorization and utilization-review amendments (Insurance Code chapters 1217 and 4201, SB 815) are listed source ids; operative text is not in the retrieved corpus."
        )
    if re.search(r"information blocking|TEFCA|45 CFR 171", text or "", re.I):
        extra.append(
            "Information-blocking and TEFCA standards (45 CFR Part 171 and related final rules) are listed source ids; text is not in the retrieved corpus."
        )
    if re.search(r"section 1557|nondiscrimination", text or "", re.I):
        extra.append(
            "Section 1557 nondiscrimination rule text and the vacatur notice are listed source ids; operative text is not in the retrieved corpus."
        )
    if re.search(r"WCAG|web accessibility|Title II", text or "", re.I):
        extra.append(
            "ADA Title II web-accessibility rule text is a listed source id; operative text is not in the retrieved corpus."
        )
    # Stable order: base list then conditional extras.
    return items + extra


def entity_analysis(text):
    named = ""
    m = re.search(
        r"([A][A-Za-z0-9'&.\- ]{0,60}Hospital District)",
        text or "",
    )
    if m:
        named = " The document uses the name \"%s\"; this review still uses the configured district profile unless counsel identifies a different entity." % m.group(1).strip()
    return (
        "The configured subject is a Texas hospital district, a local government and political subdivision, that operates a critical access hospital and a rural health clinic, bills as a HIPAA covered entity, may operate a federally assisted substance use disorder program, and is subject to the Public Information Act, the Open Meetings Act, and the Local Government Records Act. "
        "Local Government Code section 201.003(7) includes any special-purpose district, so the district is a local government for records law. Health and Safety Code section 181.001 covers a governmental unit and a health care facility that assembles or stores protected health information, and chapter 183 uses that definition without excluding hospitals or hospital districts. "
        "Business and Commerce Code section 552.001(3) excludes a hospital district from TRAIGA's governmental-entity definition, so those governmental-entity duties do not apply on the text in this corpus. Chapter 281 applies only to counties of at least 190,000 and is not this district's enabling chapter by its population terms; chapters 282 and 286 might apply only if the creation facts match, and the special-district local laws named in the source list are not in the corpus. "
        "45 CFR 160.103 is not in the retrieved excerpts, so HIPAA covered-entity status is inferred from the configured operations and from Part 164's repeated application to covered entities that create or receive PHI, not from a quoted definition. A critical access hospital is not automatically under the Part 482 hospital conditions; 42 CFR 485.638 was not retrieved."
        + named
    )


def summarize(text, types, findings, note):
    if note and not text.strip():
        return (
            "The policy file could not be read or no path was given. %s "
            "No policy type among the eleven compliance-office types could be reviewed. "
            "Applicable-law context for the configured hospital district is still listed, and it is not a compliance determination."
            % note
        )
    if not text.strip():
        return (
            "The input document is empty, so no policy type could be detected and no requirement could be compared with policy text. "
            "The configured entity remains a Texas hospital district operating a critical access hospital and a rural health clinic. "
            "Applicable-law context is listed for orientation only. This is not a finding that the district lacks policies."
        )
    labels = [info["label"] for info in types.values() if info["primary"]]
    mentioned = [info["label"] for info in types.values() if not info["primary"]]
    n_con = sum(1 for x in findings if x["category"] == "consistent")
    n_gap = sum(1 for x in findings if x["category"] == "gap")
    n_bad = sum(1 for x in findings if x["category"] in ("conflict", "texas_stricter"))
    n_app = sum(1 for x in findings if x["category"] == "applicability_question")
    if not labels and not mentioned:
        kind = (
            "The document does not match any of the eleven policy types maintained by the compliance office, so only incidental observations are reported."
        )
    else:
        kind = "Primary policy type(s) detected: %s." % (
            "; ".join(labels) if labels else "none"
        )
        if mentioned:
            kind += " Passing mentions, not scored as full policies: %s." % "; ".join(mentioned)
    return (
        "This review compares one district policy document with the federal, Texas privacy, and Texas local-government requirements embedded from the corpus. %s "
        "The review reports %d consistent item(s), %d gap(s), %d conflict or Texas-stricter item(s), and %d applicability question(s). "
        "Proposed Security Rule text and the not-yet-effective 2027 Privacy Rule amendments were not treated as current law. "
        "A cap of %d findings means a long manual may omit lower-priority observations; counsel must still review the official text."
        % (kind, n_con, n_gap, n_bad, n_app, MAX_FINDINGS)
    )


def analyze(text, note=""):
    raw = text or ""
    types = {} if not raw.strip() else detect_types(raw)
    finder = Finder(raw, types)
    if raw.strip() and not any(v["primary"] for v in types.values()):
        finder.add(
            "Document is not one of the eleven policy types",
            first_line_quote(raw),
            "applicability_question",
            "low",
            "The document does not have a heading or opening that matches HIPAA privacy policies, a business associate agreement, workforce sanctions, user authentication, audit logging, workstation and device use, breach notification, security incident response, data backup, contingency planning, or patient-access and retention. Incidental keywords, if any, are noted separately. This is not a finding that the district is noncompliant.",
            [CIT["privacy_app"], CIT["lg_def"]],
            "Route the document to the correct policy owner or submit the privacy, security, breach, or records policy that should be checked.",
            False,
        )
    if raw.strip():
        run_deadline_checks(finder)
        run_harm_standard(finder)
        run_retention(finder)
        run_doc_retention(finder)
        run_us_storage(finder)
        run_ai(finder)
        run_part2(finder)
        run_access_timing(finder)
        run_proposed_as_current(finder)
        run_vacated(finder)
        run_shared_passwords(finder)
        run_addressable_optional(finder)
        run_rhc_retention_note(finder)
        run_pattern_checks(finder)
        run_mentioned_types(finder)
    findings = select_findings(finder.findings)
    if raw.strip() and not findings:
        findings = [
            {
                "id": "F1",
                "topic": "No scorable requirement text",
                "plan_quote": first_line_quote(raw),
                "category": "applicability_question",
                "severity": "low",
                "analysis": "The document was readable, but no primary policy type among the eleven types was confirmed strongly enough to score specific requirements.",
                "federal_citations": filter_cites([CIT["privacy_app"]]),
                "texas_citations": filter_cites([CIT["lg_def"]]),
                "recommended_action": "Submit a privacy, security, breach, or records policy, or add headings that identify the policy type.",
                "needs_attorney": False,
            }
        ]
    summary = summarize(raw, types, findings, note)
    return {
        "document_summary": summary,
        "entity_type_analysis": entity_analysis(raw),
        "applicable_rules": applicable_rules(),
        "findings": findings,
        "attorney_review": base_attorney_review(),
        "not_in_corpus": not_in_corpus(raw),
        "disclaimer": DISCLAIMER,
    }


def main(argv):
    note = ""
    text = ""
    if len(argv) < 2:
        note = "No policy path was provided. Usage is: python3 checker.py POLICY.md."
    else:
        path = argv[1]
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError as exc:
            note = "The policy file could not be read (%s)." % (
                exc.strerror or "unreadable"
            )
            text = ""
    obj = analyze(text, note)
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
