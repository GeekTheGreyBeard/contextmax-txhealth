#!/usr/bin/env python3
"""District policy cross-walk checker.

Reads one UTF-8 policy document and writes a single JSON object to stdout.
Legal knowledge is embedded data drawn only from the retrieved corpus.
No network, model, subprocess, or file reads other than the input document.
"""

import json
import re
import sys

# Literal copy of the only valid source_id values. Citations whose source_id
# is not in this table are dropped, never raised.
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

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or "
    "certification claim. Every finding must be checked by qualified counsel "
    "against the official, current text of each law."
)

# Policy types the compliance office maintains.
TYPE_LABELS = {
    "privacy": "HIPAA privacy policies and procedures (privacy manual)",
    "baa": "business associate agreement",
    "sanctions": "workforce sanctions policy",
    "authentication": "user identification and authentication policy",
    "audit": "audit logging and review policy",
    "workstation": "workstation and device use policy",
    "breach": "breach notification policy",
    "incident": "security incident response policy",
    "backup": "data backup policy",
    "contingency": "contingency planning (disaster recovery / emergency mode) policy",
    "records": "patient access to health records and medical records retention / destruction policy",
}

TYPE_SIGNALS = {
    "privacy": [
        (r"privacy\s+(policy|policies|manual|practices)", 6),
        (r"notice of privacy practices", 6),
        (r"uses and disclosures", 3),
        (r"minimum necessary", 4),
        (r"protected health information", 2),
        (r"individual(?:'s|s)? rights", 2),
    ],
    "baa": [
        (r"business associate agreement", 8),
        (r"business associate contract", 6),
        (r"satisfactory assurances", 4),
        (r"\bBAA\b", 4),
        (r"qualified service organization", 4),
    ],
    "sanctions": [
        (r"sanction", 4),
        (r"disciplinary action", 4),
        (r"workforce discipline", 4),
        (r"progressive discipline", 3),
    ],
    "authentication": [
        (r"authentication", 4),
        (r"unique user", 5),
        (r"user identification", 5),
        (r"password", 2),
        (r"multi-?factor", 3),
        (r"log-?in credential", 3),
    ],
    "audit": [
        (r"audit log", 6),
        (r"audit trail", 5),
        (r"information system activity review", 6),
        (r"access reports?", 3),
        (r"security incident tracking", 3),
    ],
    "workstation": [
        (r"workstation", 5),
        (r"device and media", 5),
        (r"electronic media", 3),
        (r"laptop", 2),
        (r"media re-?use", 4),
        (r"disposal of", 2),
    ],
    "breach": [
        (r"breach notification", 7),
        (r"breach of (?:unsecured|system security|protected)", 5),
        (r"unauthorized acquisition", 3),
        (r"low probability", 3),
    ],
    "incident": [
        (r"security incident", 5),
        (r"incident response", 6),
        (r"incident handling", 4),
    ],
    "backup": [
        (r"data backup", 6),
        (r"backup plan", 5),
        (r"retrievable exact cop", 5),
        (r"\bbackups?\b", 2),
    ],
    "contingency": [
        (r"contingency plan", 7),
        (r"disaster recovery", 6),
        (r"emergency mode", 5),
        (r"emergency operations", 4),
        (r"business continuity", 3),
    ],
    "records": [
        (r"medical records? retention", 6),
        (r"retention and destruction", 5),
        (r"records retention", 4),
        (r"right of access", 5),
        (r"patient access", 4),
        (r"destruction of (?:medical )?records", 5),
        (r"designated record set", 3),
    ],
}

# Embedded verbatim quotations. Each quote is a contiguous span from the
# named source, 8 to 40 whitespace-separated words.
QUOTES = {
    "sec_incident_def": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.304",
        "quote": "Security incident means the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information",
    },
    "sanction": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(C)",
        "quote": "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
    },
    "activity_review": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(D)",
        "quote": "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
    },
    "unique_id": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(i)",
        "quote": "Assign a unique name and/or number for identifying and tracking user identity.",
    },
    "authentication": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(d)",
        "quote": "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
    },
    "audit_controls": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(b)",
        "quote": "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
    },
    "ws_security": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(c)",
        "quote": "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
    },
    "disposal": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(i)",
        "quote": "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
    },
    "media_reuse": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(ii)",
        "quote": "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
    },
    "backup_plan": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(A)",
        "quote": "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
    },
    "disaster_recovery": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(B)",
        "quote": "Establish (and implement as needed) procedures to restore any loss of data.",
    },
    "emergency_mode": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(C)",
        "quote": "continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
    },
    "contingency_examples": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(i)",
        "quote": "fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.",
    },
    "incident_response": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(6)(ii)",
        "quote": "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents",
    },
    "incident_document": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(6)(ii)",
        "quote": "harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    },
    "ba_report": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.314(a)(2)(i)(C)",
        "quote": "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.",
    },
    "termination": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(3)(ii)(C)",
        "quote": "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends",
    },
    "password": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(5)(ii)(D)",
        "quote": "(D) Password management (Addressable). Procedures for creating, changing, and safeguarding passwords.",
    },
    "malware": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(5)(ii)(B)",
        "quote": "Procedures for guarding against, detecting, and reporting malicious software.",
    },
    "login_mon": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(5)(ii)(C)",
        "quote": "Procedures for monitoring log-in attempts and reporting discrepancies.",
    },
    "logoff": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(iii)",
        "quote": "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
    },
    "encryption": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(iv)",
        "quote": "Implement a mechanism to encrypt and decrypt electronic protected health information.",
    },
    "trans_enc": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(e)(2)(ii)",
        "quote": "Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate.",
    },
    "risk_analysis": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(A)",
        "quote": "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information",
    },
    "addressable": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(d)",
        "quote": "Document why it would not be reasonable and appropriate to implement the implementation specification; and",
    },
    "training": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(5)(i)",
        "quote": "Implement a security awareness and training program for all members of its workforce (including management).",
    },
    "testing": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(D)",
        "quote": "Implement procedures for periodic testing and revision of contingency plans.",
    },
    "criticality": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(E)",
        "quote": "Assess the relative criticality of specific applications and data in support of other contingency plan components.",
    },
    "emerg_access": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(ii)",
        "quote": "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.",
    },
    "facility": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(a)(1)",
        "quote": "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed",
    },
    "ws_use": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(b)",
        "quote": "specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings",
    },
    "backup_before_move": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(iv)",
        "quote": "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.",
    },
    "accountability": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(iii)",
        "quote": "Maintain a record of the movements of hardware and electronic media and any person responsible therefore.",
    },
    "access_auth": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(4)(ii)(B)",
        "quote": "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.",
    },
    "subcontractor": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(b)(2)",
        "quote": "a business associate that is a subcontractor to create, receive, maintain, or transmit electronic protected health information on its behalf",
    },
    "sub_flow": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.314(a)(2)(i)(B)",
        "quote": "ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply",
    },
    "security_official": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(2)",
        "quote": "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart",
    },
    "cia": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(a)(1)",
        "quote": "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.",
    },
    "maintenance": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(e)",
        "quote": "A covered entity or business associate must review and modify the security measures implemented under this subpart as needed",
    },
    "evaluation": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(8)",
        "quote": "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule",
    },
    "integrity": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(c)(1)",
        "quote": "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.",
    },
    "trans_sec": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(e)(1)",
        "quote": "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted",
    },
    "workforce_def": {
        "source_id": "L1-fed-ecfr-45cfr160",
        "section": "45 CFR 160.103",
        "quote": "Workforce means employees, volunteers, trainees, and other persons whose conduct, in the performance of work for a covered entity or business associate, is under the direct control",
    },
    "ce_providers": {
        "source_id": "L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth",
        "section": "45 CFR 160.103",
        "quote": "a health care provider who transmits any health information in electronic form in connection with a transaction covered by the",
    },
    "ce_three": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 160.103",
        "quote": "which are known as \"covered entities\": health care providers who conduct",
    },
    "breach_def": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.402",
        "quote": "Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part",
    },
    "low_prob": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.402",
        "quote": "there is a low probability that the protected health information has been compromised",
    },
    "sixty_cal": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.404",
        "quote": "the breach notification must still be mailed without unreasonable delay and in no case later than 60 calendar days after discovery of the",
    },
    "le_30": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.412(b)",
        "quote": "delay notification for no longer than 30 days, unless a written statement meeting the above requirements is provided during that time.",
    },
    "return_destroy": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.504(e)(2)(ii)(J)",
        "quote": "requires the business associate to return or destroy all protected health information received from, or created or received on",
    },
    "min_nec": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.502(b)",
        "quote": "make reasonable efforts to limit access to protected health information to those persons or classes of persons who need access",
    },
    "baa_min": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.504(e)",
        "quote": "a business associate agreement must limit the business associate's uses and disclosures of protected health",
    },
    "priv_admin": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.414(a)",
        "quote": "require covered entities and business associates to develop and document policies and procedures, train workforce members on and have sanctions for failure to",
    },
    "media_sec": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.404 and 164.406",
        "quote": "notifies the affected individuals, the Secretary, and, if applicable, the media, of the breach",
    },
    "ba_60": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "45 CFR 164.410(b)",
        "quote": "a business associate to report a breach of unsecured PHI to a covered entity without unreasonable delay and in no case later than 60 days from the discovery",
    },
    "tx_60": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code §521.053(b)",
        "quote": "later than the 60th day after the date on which the person determines that the breach occurred",
    },
    "tx_ag": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code §521.053(i)",
        "quote": "the 30th day after the date on which the person determines that the breach occurred if the breach involves at least 250 residents of this state.",
    },
    "tx_le": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code §521.053(d)",
        "quote": "delay providing notice as required by Subsection (b) or (c) at the request of a law enforcement agency",
    },
    "tx_cra": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code §521.053(h)",
        "quote": "notify at one time more than 10,000 persons of a breach of system security, the person shall also notify each consumer reporting agency",
    },
    "cah_6": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(c)",
        "quote": "The records are retained for at least 6 years from date of last entry, and longer if required by State statute",
    },
    "cah_conf": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(b)(1)",
        "quote": "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.",
    },
    "cah_release": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(b)(2)",
        "quote": "Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information.",
    },
    "cah_consent": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(b)(3)",
        "quote": "The patient's written consent is required for release of information not required by law.",
    },
    "hr_10": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4800-04",
        "quote": "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.",
    },
    "hr_lit": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4800-04 retention note",
        "quote": "the hospital may not destroy medical records that relate to any matter that is involved in litigation if the hospital knows the litigation has not been finally resolved.",
    },
    "hr_nodisp": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR introduction",
        "quote": "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period.",
    },
    "hr_hold": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR introduction",
        "quote": "public information request, administrative review, or other action involving the record is initiated prior to the destruction",
    },
    "hr_felony": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR introduction",
        "quote": "is a Class A misdemeanor and, under certain circumstances, a third degree felony (Penal Code, Section 37.10).",
    },
    "rhc_6": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4750-12b",
        "quote": "Freestanding Rural Health Clinics (RHCs). | 6 years.",
    },
    "rhc_10": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4750-12c",
        "quote": "Hospital-based Rural Health Clinics (RHCs). | 10 years.",
    },
    "medicare_5": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4750-04",
        "quote": "5 years after the month the cost report is settled.",
    },
    "gr_hw": {
        "source_id": "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "section": "Local Schedule GR, GR5800-03 retention note",
        "quote": "any hardware documentation required to retrieve and read the records must also be retained for the same period.",
    },
    "gr_elec": {
        "source_id": "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "section": "Local Schedule GR introduction",
        "quote": "electronically stored data used to create in anymanner a record or the functional equivalent",
    },
    "ch181_gov": {
        "source_id": "L2-tx-hsc-ch181-medical-records-privacy",
        "section": "Tex. Health & Safety Code §181.001(b)(2)",
        "quote": "The term includes a business associate, health care payer, governmental unit, information or",
    },
    "ch181_date": {
        "source_id": "L2-tx-hsc-ch181-medical-records-privacy",
        "section": "Tex. Health & Safety Code §181.001(b)(3)",
        "quote": "means the privacy requirements in existence on September 1, 2011, of the Administrative Simplification subtitle",
    },
    "ch241_gov": {
        "source_id": "L2-tx-hsc-ch241-hospital-licensing",
        "section": "Tex. Health & Safety Code §241.003(6)",
        "quote": "a political subdivision of the state, including a hospital district, county, or municipality",
    },
    "ch241_release": {
        "source_id": "L2-tx-hsc-ch241-hospital-licensing",
        "section": "Tex. Health & Safety Code ch. 241",
        "quote": "to the patient, the parent or guardian of a patient who is a minor or incapacitated, or the personal representative of a patient who is deceased.",
    },
    "oma": {
        "source_id": "L3-tx-gov-ch551-open-meetings-act",
        "section": "Tex. Gov't Code §551.001(3)(H)",
        "quote": "the governing board of a special district created by law;",
    },
    "pia": {
        "source_id": "L3-tx-gov-ch552-public-information-act",
        "section": "Tex. Gov't Code §552.022",
        "quote": "a completed report, audit, evaluation, or investigation made of, for, or by a governmental body, except as provided by Section 552.108;",
    },
    "closed_mtg": {
        "source_id": "L2-tx-hsc-ch161-public-health-provisions",
        "section": "Tex. Health & Safety Code §161.032(b)",
        "quote": "the following proceedings may be held in a closed meeting following the procedures prescribed by Subchapter E, Chapter 551, Government Code",
    },
    "hd_closed": {
        "source_id": "L2-tx-hsc-ch161-public-health-provisions",
        "section": "Tex. Health & Safety Code §161.032(b)(2)",
        "quote": "a meeting of the governing body of a public hospital, hospital district, hospital authority",
    },
    "p2_policies": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)",
        "quote": "formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information",
    },
    "p2_breach": {
        "source_id": "L1-fr-final-2024-02544-part2-sud-records",
        "section": "42 CFR 2.16(b)",
        "quote": "require part 2 programs to establish and implement policies and procedures for notification of breaches of unsecured part 2 records",
    },
    "p2_state": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.20",
        "quote": "no state law may either authorize or compel any use or disclosure prohibited by the regulations in this part.",
    },
    "p2_paper": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)(1)(i)(B)",
        "quote": "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;",
    },
    "p2_elec": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)(1)(ii)(B)",
        "quote": "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;",
    },
    "p2_ack": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.13(c)(1)",
        "quote": "may be acknowledged only if the patient's written consent is obtained in accordance with subpart C of this part",
    },
    "p2_qso": {
        "source_id": "L1-fr-final-2024-02544-part2-sud-records",
        "section": "42 CFR 2.11",
        "quote": "QSOA under part 2 should be understood as distinct from business associate agreements required by HIPAA.",
    },
    "p2_fed": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.12(b)",
        "quote": "A program is considered to be federally assisted if:",
    },
    "p2_medicare": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.12(b)(2)",
        "quote": "It is being carried out under a license, certification, registration, or other authorization granted by any department or agency of the United States",
    },
    "prop_status": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "90 FR 898",
        "quote": "Status: PROPOSED ONLY — not in force; comment period closed 2025-03-07; no final rule found as of 2026-12-09",
    },
    "prop_hour": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "proposed 45 CFR 164.308(a)(9)(ii)(C)(2)",
        "quote": "terminated as soon as possible but no later than one hour after the employment of, or other arrangement with, a workforce member ends.",
    },
    "prop_24": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "proposed 45 CFR 164.314(a)(2)(i)(D)",
        "quote": "Report to the covered entity activation of its contingency plan under § 164.308(a)(13) without unreasonable delay, and in no case later than 24 hours after activation",
    },
    "prop_72": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "proposed 45 CFR 164.308(a)(13)(ii)(D)(1)",
        "quote": "restore loss of the covered entity's or business associate's critical relevant electronic information systems and data within 72 hours of the loss.",
    },
    "prop_mfa": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "proposed 45 CFR 164.312(f)(2)(ii)",
        "quote": "Deploy multi-factor authentication to all technology assets in the covered entity's or business associate's relevant electronic information systems",
    },
    "coord_status": {
        "source_id": "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "section": "91 FR 74848",
        "quote": "Status: FINAL — effective 2027-01-19; compliance date 2027-07-19",
    },
    "coord_baa": {
        "source_id": "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "section": "45 CFR 164.532(e)",
        "quote": "up to 1 year beyond the effective date (i.e., 6 months beyond the compliance date) for the revisions to the Privacy Rule made by this final rule.",
    },
    "vacated": {
        "source_id": "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED",
        "section": "89 FR 32976",
        "quote": "vacated nationwide by Purl v. HHS, No. 2:24-cv-228-Z (N.D. Tex. June 18, 2025) except the notice-of-privacy-practices changes",
    },
    "ib_sec": {
        "source_id": "L1-fed-ecfr-45cfr171",
        "section": "45 CFR 171.203(a)",
        "quote": "The practice must be directly related to safeguarding the confidentiality, integrity, and availability of electronic health information.",
    },
    "ib_prep": {
        "source_id": "L1-fed-ecfr-45cfr171",
        "section": "45 CFR 171.203(d)(2)",
        "quote": "Have been prepared on the basis of, and be directly responsive to, security risks identified and assessed by or on behalf of the actor;",
    },
    "ib_time": {
        "source_id": "L1-fed-ecfr-45cfr171",
        "section": "45 CFR 171.203(d)(4)",
        "quote": "Provide objective timeframes and other parameters for identifying, responding to, and addressing security incidents.",
    },
    "ada_ext": {
        "source_id": "L1-fr-final-2024-07758-ada-title-ii-web-accessibility",
        "section": "28 CFR Part 35 subpart H (compliance-date note)",
        "quote": "were EXTENDED to 2027-04-26 / 2028-04-26 (special district governments: 2028-04-26)",
    },
    "s1557": {
        "source_id": "L1-fr-final-2024-08711-section-1557-nondiscrimination",
        "section": "45 CFR Part 92",
        "quote": "certain sex-discrimination/gender-identity provisions vacated by court order 2025-10-22",
    },
    "ftc_note": {
        "source_id": "L1-fed-ecfr-16cfr318",
        "section": "16 CFR 318.1",
        "quote": "Applies to entities that are not HIPAA covered entities or business associates (318.1).",
    },
    "cah_employ": {
        "source_id": "L2-tx-hsc-ch311-hospital-powers-and-duties",
        "section": "Tex. Health & Safety Code §311.081(a)(1)",
        "quote": "is designated as a critical access hospital under the authority of and in compliance with 42 U.S.C. Section 1395i-4;",
    },
    "phys_judgment": {
        "source_id": "L2-tx-hsc-ch311-hospital-powers-and-duties",
        "section": "Tex. Health & Safety Code §311.083(a)(2)",
        "quote": "adopt, maintain, and enforce policies to ensure that a physician employed by the hospital exercises the physician's independent medical judgment",
    },
    "charity_hd": {
        "source_id": "L2-tx-hsc-ch311-hospital-powers-and-duties",
        "section": "Tex. Health & Safety Code ch. 311",
        "quote": "a public hospital that is owned or operated by a political subdivision or municipal corporation of the state, including a hospital district or authority.",
    },
    "charity_notice": {
        "source_id": "L2-tx-hsc-ch311-hospital-powers-and-duties",
        "section": "Tex. Health & Safety Code ch. 311",
        "quote": "Each hospital shall provide, to each person who seeks any health care service at the hospital, notice, in appropriate languages, if possible, about the charity care program",
    },
    "enabling_rules": {
        "source_id": "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
        "section": "Tex. Spec. Dist. Local Laws Code §1073.105",
        "quote": "The board may adopt rules governing the operation of the hospital, the hospital system, and the district's staff and employees.",
    },
    "enabling_duty": {
        "source_id": "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
        "section": "Tex. Spec. Dist. Local Laws Code §1073.101",
        "quote": "providing medical and hospital care for the district's needy inhabitants.",
    },
    "enabling_system": {
        "source_id": "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
        "section": "Tex. Spec. Dist. Local Laws Code §1073.104",
        "quote": "The district shall provide for the establishment, administration, maintenance, operation, and financing of a hospital system",
    },
    "ch281_note": {
        "source_id": "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "section": "Tex. Health & Safety Code ch. 281",
        "quote": "NOT applicable to Eastland or Runnels counties by its terms (population threshold)",
    },
    "ch281_title": {
        "source_id": "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "section": "Tex. Health & Safety Code ch. 281",
        "quote": "Hospital Districts in Counties of at Least 190,000",
    },
    "ch282": {
        "source_id": "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less",
        "section": "Tex. Health & Safety Code §282.002",
        "quote": "a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts.",
    },
    "ch285": {
        "source_id": "L3-tx-hsc-ch285-special-provisions-hospital-districts",
        "section": "Tex. Health & Safety Code §285.091",
        "quote": "contract, collaborate, or enter into a joint venture with any public or private entity as necessary to carry out the functions of or provide services to the district.",
    },
    "ch81": {
        "source_id": "L2-tx-hsc-ch81-communicable-diseases",
        "section": "Tex. Health & Safety Code §81.301(3)(B)",
        "quote": "a political subdivision of this state, including any municipality, county, or special district;",
    },
    "access_frustrate": {
        "source_id": "L1-fed-ecfr-42cfr482.13",
        "section": "42 CFR 482.13",
        "quote": "The hospital must not frustrate the legitimate efforts of individuals to gain access to their own medical records and must actively seek to",
    },
    "access_485": {
        "source_id": "L1-fed-ecfr-42cfr485",
        "section": "42 CFR 485 patient-access standard",
        "quote": "the right to access their medical records, including current medical records, upon an oral or written request, in the form and format requested by the individual",
    },
    "clearance": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(3)(ii)(B)",
        "quote": "Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate.",
    },
    "device_std": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(1)",
        "quote": "govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility",
    },
}


def cite(key):
    raw = QUOTES[key]
    return {
        "source_id": raw["source_id"],
        "section": raw["section"],
        "quote": raw["quote"],
    }


def keep_citation(c):
    if not isinstance(c, dict):
        return False
    sid = c.get("source_id")
    if sid not in SOURCE_IDS:
        return False
    quote = c.get("quote") or ""
    n = len(quote.split())
    if n < 8 or n > 40:
        return False
    if "..." in quote or "…" in quote:
        return False
    return True


def filter_cites(items):
    out = []
    for c in items or []:
        if keep_citation(c):
            out.append(
                {
                    "source_id": c["source_id"],
                    "section": c["section"],
                    "quote": c["quote"],
                }
            )
    return out


def limit_words(text, n=120):
    words = (text or "").split()
    if len(words) <= n:
        return " ".join(words)
    return " ".join(words[:n])


def clip_words(snippet, n=40):
    if not snippet:
        return ""
    spans = list(re.finditer(r"\S+", snippet))
    if not spans:
        return ""
    end = spans[min(n, len(spans)) - 1].end()
    return snippet[:end]


def fallback_quote(doc):
    for line in doc.splitlines():
        s = line.strip()
        if s:
            q = clip_words(s, 40)
            if q and q in doc:
                return q
    spans = list(re.finditer(r"\S+", doc))
    if not spans:
        return ""
    end = spans[min(40, len(spans)) - 1].end()
    return doc[spans[0].start() : end]


def quote_from_match(doc, match):
    if not doc.strip():
        return ""
    if match is None:
        return fallback_quote(doc)
    line_start = doc.rfind("\n", 0, match.start()) + 1
    line_end = doc.find("\n", match.end())
    if line_end < 0:
        line_end = len(doc)
    line = doc[line_start:line_end]
    # Prefer a window of the matching line that includes the match.
    rel = match.start() - line_start
    spans = list(re.finditer(r"\S+", line))
    if not spans:
        return fallback_quote(doc)
    idx = 0
    for i, sp in enumerate(spans):
        if sp.start() <= rel < sp.end() or sp.start() >= rel:
            idx = i
            break
    start_i = idx
    end_i = min(len(spans), start_i + 40)
    q = line[spans[start_i].start() : spans[end_i - 1].end()]
    if q and q in doc and 1 <= len(q.split()) <= 40:
        return q
    return fallback_quote(doc)


def heading_quote(doc, keywords):
    if not doc.strip():
        return ""
    lines = doc.splitlines()
    keyword_hits = []
    headings = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        is_heading = (
            s.startswith("#")
            or s.isupper()
            or bool(re.match(r"^(policy|section|subject|title|purpose)\b", s, re.I))
        )
        if any(k.lower() in low for k in keywords):
            keyword_hits.append(s)
        if is_heading:
            headings.append(s)
    pool = keyword_hits or headings
    for s in pool:
        q = clip_words(s.lstrip("#").strip(), 40)
        if q and q in doc:
            return q
    return fallback_quote(doc)


def search_any(doc, patterns):
    for p in patterns:
        m = re.search(p, doc, re.I)
        if m:
            return m
    return None


def detect_types(doc):
    scores = {}
    for t, signals in TYPE_SIGNALS.items():
        score = 0
        for pat, w in signals:
            if re.search(pat, doc, re.I):
                score += w
        scores[t] = score
    detected = {t for t, s in scores.items() if s >= 4}
    # A broad security manual that names several safeguards is several types.
    securityish = {"authentication", "audit", "workstation", "incident", "backup", "contingency", "sanctions"}
    if len(detected & securityish) >= 3 or (
        re.search(r"security (policy|policies|manual|rule)", doc, re.I)
        and len(detected & securityish) >= 2
    ):
        detected |= {t for t in securityish if scores.get(t, 0) >= 2}
    return detected, scores


def mentions_sud(doc):
    return bool(
        re.search(
            r"substance use|part\s*2|42\s*CFR\s*Part\s*2|SUD program|federally assisted",
            doc,
            re.I,
        )
    )


def presents_as_current_law(window):
    if re.search(
        r"proposed|not yet (?:in force|effective)|not in force|if finalized|NPRM|would require|not current",
        window,
        re.I,
    ):
        return False
    return bool(
        re.search(
            r"required by|requires|hipaa|security rule|federal law|must|shall|legally required|as required",
            window,
            re.I,
        )
    )


def window_around(doc, start, end, radius=220):
    a = max(0, start - radius)
    b = min(len(doc), end + radius)
    return doc[a:b], a


def find_deadlines(doc, anchors):
    """Return list of (number, unit, business, match, absolute_start)."""
    found = []
    anchor = re.compile(anchors, re.I)
    num = re.compile(
        r"(?:within|no later than|not later than|not to exceed|no more than|after)\s+"
        r"(\d+)\s*(calendar|business)?\s*(day|hour|year)s?",
        re.I,
    )
    for am in anchor.finditer(doc):
        w, base = window_around(doc, am.start(), am.end(), 280)
        for m in num.finditer(w):
            found.append(
                {
                    "n": int(m.group(1)),
                    "cal": (m.group(2) or "").lower(),
                    "unit": m.group(3).lower(),
                    "span": m.group(0),
                    "abs": base + m.start(),
                    "abs_end": base + m.end(),
                    "anchor": am.group(0),
                }
            )
    # Also bare "N days" near the anchor if a duty verb is present.
    bare = re.compile(r"(\d+)\s*(calendar|business)?\s*(day|hour|year)s?", re.I)
    for am in anchor.finditer(doc):
        w, base = window_around(doc, am.start(), am.end(), 160)
        if not re.search(r"notif|notice|report|deadline|restor|terminat|retain|destroy", w, re.I):
            continue
        for m in bare.finditer(w):
            found.append(
                {
                    "n": int(m.group(1)),
                    "cal": (m.group(2) or "").lower(),
                    "unit": m.group(3).lower(),
                    "span": m.group(0),
                    "abs": base + m.start(),
                    "abs_end": base + m.end(),
                    "anchor": am.group(0),
                }
            )
    # Deduplicate by absolute position.
    uniq = []
    seen = set()
    for item in found:
        key = (item["abs"], item["n"], item["unit"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(item)
    return uniq


def add_finding(bucket, **kwargs):
    federal = filter_cites(kwargs.get("federal_citations"))
    texas = filter_cites(kwargs.get("texas_citations"))
    if not federal and not texas and kwargs.get("category") != "applicability_question":
        return
    analysis = limit_words(kwargs.get("analysis") or "", 120)
    bucket.append(
        {
            "topic": kwargs["topic"],
            "plan_quote": kwargs.get("plan_quote") or "",
            "category": kwargs["category"],
            "severity": kwargs["severity"],
            "analysis": analysis,
            "federal_citations": federal,
            "texas_citations": texas,
            "recommended_action": limit_words(kwargs.get("recommended_action") or "", 60),
            "needs_attorney": bool(kwargs.get("needs_attorney")),
            "_rank": {"high": 0, "medium": 1, "low": 2, "none": 3}.get(kwargs["severity"], 4),
        }
    )


def review(doc):
    findings = []
    types, scores = detect_types(doc)
    sud = mentions_sud(doc)
    empty = not doc.strip()

    def pq_match(m):
        return "" if empty else quote_from_match(doc, m)

    def pq_missing(keys):
        return "" if empty else heading_quote(doc, keys)

    def has(patterns):
        return search_any(doc, patterns)

    # --- Privacy manual ---
    if "privacy" in types:
        m = has([r"minimum necessary"])
        if m:
            add_finding(
                findings,
                topic="Minimum necessary standard",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses the minimum necessary standard. The Privacy Rule requires reasonable efforts to limit access to persons who need protected health information to carry out their duties, and a business associate agreement must keep the associate's uses consistent with the covered entity's minimum necessary policies.",
                federal_citations=[cite("min_nec"), cite("baa_min")],
                texas_citations=[cite("ch181_date")],
                recommended_action="Keep the minimum necessary role definitions aligned with actual workforce access and with each business associate agreement.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Minimum necessary standard",
                plan_quote=pq_missing(["privacy", "protected health", "policy"]),
                category="gap",
                severity="high",
                analysis="This privacy policy does not address the minimum necessary standard. The 2013 Omnibus Rule preamble states that a covered entity must make reasonable efforts to limit access to persons or classes who need protected health information, and must define that standard in policies.",
                federal_citations=[cite("min_nec")],
                texas_citations=[cite("ch181_gov")],
                recommended_action="Add a minimum necessary section that identifies who may access protected health information and for what purpose, and tie business associate limits to that section.",
                needs_attorney=False,
            )

        m = has([r"right of access", r"access to (?:their|his or her|protected health|medical) records", r"inspect and (?:obtain|copy)", r"request (?:a )?copy"])
        if m:
            add_finding(
                findings,
                topic="Individual access to health information",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy recognizes individual access to health information. Hospital Conditions of Participation forbid frustrating legitimate access requests. A critical access hospital is governed by 42 CFR Part 485 rather than the full hospital Conditions of Participation, so counsel should confirm the CAH access standard in addition to the HIPAA right of access. The numeric 30-day HIPAA access deadline is not in the retrieved regulatory text.",
                federal_citations=[cite("access_frustrate"), cite("access_485")],
                texas_citations=[cite("ch241_release")],
                recommended_action="Confirm the access timeline against the official text of 45 CFR 164.524, which is not fully quoted in the retrieved corpus, and against the Texas hospital-record release rules.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Individual access to health information",
                plan_quote=pq_missing(["privacy", "patient", "records", "policy"]),
                category="gap",
                severity="high",
                analysis="The privacy policy does not state an individual right to access health records. Retrieved hospital and specialized-provider text requires that patients be able to access medical records and that the facility not frustrate those requests. Texas hospital licensing text also permits release to the patient, a parent or guardian of a minor or incapacitated patient, or a personal representative of a deceased patient.",
                federal_citations=[cite("access_frustrate"), cite("access_485")],
                texas_citations=[cite("ch241_release")],
                recommended_action="Add an access section covering form and format, personal representatives, and a timeline checked against current 45 CFR 164.524.",
                needs_attorney=True,
            )

        m = has([r"policies and procedures", r"privacy manual", r"this policy"])
        if m:
            add_finding(
                findings,
                topic="Written privacy policies and workforce sanctions",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The document is a written policy. The Omnibus Rule preamble requires covered entities and business associates to develop and document policies and procedures, train workforce members, and have sanctions for failure to comply. Texas Health and Safety Code chapter 181 treats a governmental unit that handles protected health information as a covered entity under that chapter.",
                federal_citations=[cite("priv_admin")],
                texas_citations=[cite("ch181_gov"), cite("ch181_date")],
                recommended_action="Note in the manual that chapter 181 incorporates the HIPAA privacy standards as they existed on September 1, 2011, and have counsel reconcile any later federal amendments.",
                needs_attorney=True,
            )

        if not sud:
            add_finding(
                findings,
                topic="Possible federally assisted substance use disorder program",
                plan_quote=pq_missing(["privacy", "substance", "policy"]),
                category="applicability_question",
                severity="medium",
                analysis="The privacy policy does not say whether the district operates a federally assisted substance use disorder program. A Medicare-participating provider that holds itself out as providing substance use disorder diagnosis, treatment, or referral for treatment can be a part 2 program. Part 2 is stricter than HIPAA on redisclosure and on acknowledging a patient's presence in an identified substance use disorder facility. If part 2 applies, state law cannot authorize a use part 2 prohibits.",
                federal_citations=[cite("p2_fed"), cite("p2_medicare"), cite("p2_state"), cite("p2_ack")],
                texas_citations=[],
                recommended_action="State in the privacy manual whether any service is a part 2 program. If it is, add part 2 consent, redisclosure notice, and breach procedures.",
                needs_attorney=True,
            )
        else:
            m = has([r"written consent", r"patient consent", r"part 2", r"redisclos"])
            if m:
                add_finding(
                    findings,
                    topic="Part 2 consent and redisclosure",
                    plan_quote=pq_match(m),
                    category="consistent",
                    severity="none",
                    analysis="The policy mentions substance use disorder records and consent or redisclosure limits. Part 2 still prohibits uses that state law might otherwise allow, and acknowledgment of a patient's presence in a facility publicly identified as providing only substance use disorder services requires written consent or a court order. A qualified service organization agreement is distinct from a HIPAA business associate agreement.",
                    federal_citations=[cite("p2_state"), cite("p2_ack"), cite("p2_qso"), cite("p2_policies")],
                    texas_citations=[],
                    recommended_action="Have counsel confirm the policy tracks the part 2 rule that is in force, including the breach-notification alignment whose compliance date was February 16, 2026.",
                    needs_attorney=True,
                )
            else:
                add_finding(
                    findings,
                    topic="Part 2 consent and redisclosure",
                    plan_quote=pq_missing(["substance", "SUD", "part 2", "privacy"]),
                    category="gap",
                    severity="high",
                    analysis="The document discusses a substance use disorder program but does not state part 2 consent or redisclosure limits. Part 2 requires formal policies protecting patient identifying information, and a use permitted by other law is still forbidden if part 2 prohibits it. Acknowledging presence in an identified substance use disorder facility requires written consent or a court order.",
                    federal_citations=[cite("p2_policies"), cite("p2_ack"), cite("p2_state")],
                    texas_citations=[],
                    recommended_action="Add part 2 consent, presence-acknowledgment, and redisclosure rules, and do not rely on a HIPAA permission alone.",
                    needs_attorney=True,
                )

        m = has([r"164\.509", r"reproductive health"])
        if m and not re.search(r"vacat|not in force|purl", doc, re.I):
            add_finding(
                findings,
                topic="Vacated reproductive-health privacy attestation",
                plan_quote=pq_match(m),
                category="conflict",
                severity="high",
                analysis="The policy appears to treat the 2024 reproductive-health privacy rule as binding. That final rule was vacated nationwide except the notice-of-privacy-practices changes for 42 CFR Part 2 records. Do not implement the vacated attestation requirement as current law. The part 2 notice-of-privacy-practices change is the stated exception and should be confirmed against the official text.",
                federal_citations=[cite("vacated")],
                texas_citations=[],
                recommended_action="Remove any operational duty based on the vacated attestation rule. Retain only the part 2 notice-of-privacy-practices change if a part 2 program exists, after counsel review.",
                needs_attorney=True,
            )

    # --- Business associate agreement ---
    if "baa" in types:
        m = has([r"written (?:contract|agreement)", r"business associate agreement", r"satisfactory assurances"])
        if m:
            add_finding(
                findings,
                topic="Written business associate assurances",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The document uses a written business associate agreement. A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information only with satisfactory assurances documented in a written contract meeting 45 CFR 164.314(a). A hospital district may contract with public or private entities to carry out district functions.",
                federal_citations=[cite("subcontractor"), cite("ba_report")],
                texas_citations=[cite("ch285")],
                recommended_action="Keep the agreement in writing and map each required HIPAA clause to a numbered section of the form.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Written business associate assurances",
                plan_quote=pq_missing(["business associate", "agreement", "contract"]),
                category="gap",
                severity="high",
                analysis="The business associate document does not clearly require a written contract or other arrangement. The Security Rule permits a business associate to handle electronic protected health information only if satisfactory assurances are obtained and documented in a written contract that meets 45 CFR 164.314(a).",
                federal_citations=[cite("subcontractor")],
                texas_citations=[cite("ch285")],
                recommended_action="State that no business associate may receive electronic protected health information until a written agreement meeting 45 CFR 164.314 and 164.504(e) is executed.",
                needs_attorney=False,
            )

        m = has([r"subcontractor"])
        if m:
            add_finding(
                findings,
                topic="Subcontractor flow-down",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The agreement addresses subcontractors. A business associate, not the covered entity, must obtain satisfactory assurances from a subcontractor that creates, receives, maintains, or transmits electronic protected health information, and the downstream contract must require compliance with the Security Rule.",
                federal_citations=[cite("subcontractor"), cite("sub_flow")],
                texas_citations=[],
                recommended_action="Keep the flow-down at least as strict as the upstream agreement, including breach and security-incident reporting.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Subcontractor flow-down",
                plan_quote=pq_missing(["business associate", "agreement"]),
                category="gap",
                severity="high",
                analysis="The business associate agreement does not require subcontractors to agree to the same protections. The Security Rule requires the business associate to ensure that subcontractors who handle electronic protected health information enter a contract complying with 45 CFR 164.314.",
                federal_citations=[cite("sub_flow"), cite("subcontractor")],
                texas_citations=[],
                recommended_action="Add a clause requiring downstream contracts that impose the same restrictions before any subcontractor receives protected health information.",
                needs_attorney=False,
            )

        m = has([r"security incident"])
        if m:
            add_finding(
                findings,
                topic="Business associate security-incident and breach reporting",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The agreement requires security-incident reporting. Current 45 CFR 164.314(a)(2)(i)(C) requires the business associate to report any security incident of which it becomes aware, including breaches of unsecured protected health information as required by 45 CFR 164.410. The Security Rule NPRM restates the existing business-associate breach deadline as without unreasonable delay and no later than 60 days from discovery. That 60-day figure is existing Breach Notification Rule text, not a proposed change. A 24-hour contingency-plan activation notice is only in the proposed Security Rule and is not current law.",
                federal_citations=[cite("ba_report"), cite("ba_60"), cite("prop_24")],
                texas_citations=[],
                recommended_action="Keep incident and breach reporting. Do not treat a 24-hour contingency-plan notice as a current HIPAA duty unless the parties adopt it as a contract term labeled as stricter than current law.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Business associate security-incident and breach reporting",
                plan_quote=pq_missing(["business associate", "agreement", "breach"]),
                category="gap",
                severity="high",
                analysis="The agreement does not require the business associate to report security incidents and breaches. Current law requires a report of any security incident of which the business associate becomes aware, including breaches as required by 45 CFR 164.410. The NPRM's description of that existing duty is without unreasonable delay and no later than 60 days from discovery.",
                federal_citations=[cite("ba_report"), cite("ba_60")],
                texas_citations=[],
                recommended_action="Add a clause requiring security-incident reports and breach reports without unreasonable delay and no later than 60 days from discovery, and define when the covered entity is deemed to know of the breach.",
                needs_attorney=True,
            )

        m = has([r"return or destroy", r"return and destroy", r"destruction of (?:all )?(?:phi|protected health)"])
        if m:
            add_finding(
                findings,
                topic="Return or destruction at termination",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The agreement addresses return or destruction of protected health information. The Omnibus Rule preamble describes the contract duty that the business associate return or destroy protected health information received from, or created or received on behalf of, the covered entity when the contract ends, if feasible.",
                federal_citations=[cite("return_destroy")],
                texas_citations=[cite("hr_nodisp")],
                recommended_action="State what happens if return or destruction is infeasible, and do not authorize destruction that would violate a Texas retention period still running.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Return or destruction at termination",
                plan_quote=pq_missing(["business associate", "termination", "agreement"]),
                category="gap",
                severity="medium",
                analysis="The agreement does not address return or destruction of protected health information when the relationship ends. The Omnibus Rule preamble describes a required contract term that the business associate return or destroy that information. Destruction cannot occur before a Texas local-government retention period expires.",
                federal_citations=[cite("return_destroy")],
                texas_citations=[cite("hr_nodisp"), cite("hr_10")],
                recommended_action="Add a return-or-destroy clause that yields to any longer federal or Texas retention period and to any litigation or public-information hold.",
                needs_attorney=True,
            )

        m = has([r"minimum necessary"])
        if m:
            add_finding(
                findings,
                topic="Business associate minimum necessary limit",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The agreement limits uses consistently with minimum necessary. The Omnibus Rule preamble states that a business associate agreement must limit the associate's uses and disclosures of protected health information to be consistent with the covered entity's minimum necessary policies.",
                federal_citations=[cite("baa_min"), cite("min_nec")],
                texas_citations=[],
                recommended_action="Cross-reference the district's minimum necessary policy so the contract limit is specific enough to administer.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Business associate minimum necessary limit",
                plan_quote=pq_missing(["business associate", "agreement"]),
                category="gap",
                severity="medium",
                analysis="The agreement does not limit the business associate to the covered entity's minimum necessary standard. The Omnibus Rule preamble states that the agreement must limit uses and disclosures to be consistent with those policies.",
                federal_citations=[cite("baa_min")],
                texas_citations=[],
                recommended_action="Add a clause limiting uses and disclosures to what the district's minimum necessary policy permits, plus any narrower limit the parties negotiate.",
                needs_attorney=False,
            )

        if sud and not has([r"qualified service organization", r"QSOA", r"QSO\b"]):
            add_finding(
                findings,
                topic="Part 2 qualified service organization agreement",
                plan_quote=pq_missing(["business associate", "substance", "agreement"]),
                category="gap",
                severity="high",
                analysis="The document discusses business associates in a substance use disorder context but does not distinguish a part 2 qualified service organization agreement. The 2024 part 2 preamble states that a QSOA should be understood as distinct from a HIPAA business associate agreement.",
                federal_citations=[cite("p2_qso"), cite("p2_policies")],
                texas_citations=[],
                recommended_action="Use a part 2 qualified service organization agreement in addition to, not instead of, the HIPAA business associate agreement where both regimes apply.",
                needs_attorney=True,
            )

    # --- Sanctions ---
    if "sanctions" in types or "privacy" in types:
        m = has([r"sanction", r"disciplin"])
        if m and ("sanctions" in types or re.search(r"sanction", doc, re.I)):
            add_finding(
                findings,
                topic="Workforce sanctions for policy violations",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy applies sanctions for noncompliance. The Security Rule requires appropriate sanctions against workforce members who fail to comply with security policies and procedures. The Privacy Rule administrative provisions likewise require sanctions for failure to comply with privacy policies. Workforce includes employees, volunteers, trainees, and other persons under direct control, whether or not paid.",
                federal_citations=[cite("sanction"), cite("priv_admin"), cite("workforce_def")],
                texas_citations=[],
                recommended_action="Apply the sanction policy to volunteers and trainees as well as employees, and document the sanction and the circumstances.",
                needs_attorney=False,
            )
        elif "sanctions" in types:
            add_finding(
                findings,
                topic="Workforce sanctions for policy violations",
                plan_quote=pq_missing(["sanction", "workforce", "disciplin", "policy"]),
                category="gap",
                severity="high",
                analysis="A sanctions policy was identified, but it does not state that sanctions apply to workforce members who violate privacy or security policies. That sanction standard is a required Security Rule implementation specification, not an addressable one.",
                federal_citations=[cite("sanction"), cite("workforce_def")],
                texas_citations=[],
                recommended_action="State that appropriate sanctions, up to termination, apply to every workforce member who violates privacy or security policies, including volunteers and trainees.",
                needs_attorney=False,
            )

        m = has([r"every 12 months", r"annually review(?:ed)? sanctions", r"annual review of (?:the )?sanction"])
        if m and presents_as_current_law(quote_from_match(doc, m)):
            win, _ = window_around(doc, m.start(), m.end(), 180)
            if presents_as_current_law(win) and re.search(r"hipaa|security rule|required", win, re.I):
                add_finding(
                    findings,
                    topic="Annual sanctions-policy review stated as current law",
                    plan_quote=pq_match(m),
                    category="conflict",
                    severity="medium",
                    analysis="The policy treats a 12-month review of sanctions policies as a current HIPAA duty. That frequency appears in the proposed Security Rule, which is not in force. Current law requires appropriate sanctions and requires review and modification of security measures as needed, but it does not set a 12-month sanctions-policy review.",
                    federal_citations=[cite("prop_status"), cite("sanction"), cite("maintenance")],
                    texas_citations=[],
                    recommended_action="If the district keeps an annual review, label it as an internal control, not as a current Security Rule mandate.",
                    needs_attorney=True,
                )

    # --- Authentication ---
    if "authentication" in types:
        m = has([r"unique (?:user|name|identifier|id)", r"unique user identification"])
        if m:
            add_finding(
                findings,
                topic="Unique user identification",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy assigns unique user identification. Unique user identification is a required Security Rule implementation specification: a unique name and/or number for identifying and tracking user identity.",
                federal_citations=[cite("unique_id"), cite("authentication")],
                texas_citations=[],
                recommended_action="Prohibit shared or generic accounts for systems that contain electronic protected health information, with any emergency exception documented.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Unique user identification",
                plan_quote=pq_missing(["authentication", "password", "user", "access"]),
                category="gap",
                severity="high",
                analysis="The identification policy does not require a unique name or number for each user. Unique user identification is required, not addressable, under the Security Rule, and person or entity authentication is a separate required standard.",
                federal_citations=[cite("unique_id"), cite("authentication")],
                texas_citations=[],
                recommended_action="Require a unique identifier for every workforce member and for any entity account that accesses electronic protected health information.",
                needs_attorney=False,
            )

        m = has([r"shared (?:password|login|account)", r"generic (?:account|login)", r"group password"])
        if m and not re.search(r"prohibit|not permit|forbidden|must not|shall not|do not (?:share|use)", doc, re.I):
            add_finding(
                findings,
                topic="Shared or generic accounts",
                plan_quote=pq_match(m),
                category="conflict",
                severity="high",
                analysis="The policy appears to allow shared or generic logins without a prohibition. That practice conflicts with the required unique-user-identification specification, which exists so user identity can be identified and tracked.",
                federal_citations=[cite("unique_id")],
                texas_citations=[],
                recommended_action="Prohibit shared passwords and generic accounts for electronic protected health information, except a documented emergency-access procedure.",
                needs_attorney=False,
            )

        m = has([r"password"])
        if m:
            add_finding(
                findings,
                topic="Password management",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses passwords. Password management is an addressable implementation specification: procedures for creating, changing, and safeguarding passwords. If the district does not implement a specification it judges not reasonable and appropriate, it must document why and implement an equivalent alternative if reasonable and appropriate.",
                federal_citations=[cite("password"), cite("addressable")],
                texas_citations=[],
                recommended_action="Keep password procedures, and document any addressable specification the district chooses not to adopt.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Password management",
                plan_quote=pq_missing(["authentication", "user identification", "access"]),
                category="gap",
                severity="medium",
                analysis="The authentication policy does not address creating, changing, and safeguarding passwords. That specification is addressable. Silence is not the same as a documented decision that the specification is not reasonable and appropriate.",
                federal_citations=[cite("password"), cite("addressable")],
                texas_citations=[],
                recommended_action="Add password procedures or a written addressable-specification determination with any equivalent alternative.",
                needs_attorney=False,
            )

        m = has([r"automatic log-?off", r"session timeout", r"inactivity"])
        if m:
            add_finding(
                findings,
                topic="Automatic logoff",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses ending a session after inactivity. Automatic logoff is an addressable specification: electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
                federal_citations=[cite("logoff")],
                texas_citations=[],
                recommended_action="Set the inactivity period in the procedure and apply it to workstations that can access electronic protected health information.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Automatic logoff",
                plan_quote=pq_missing(["authentication", "workstation", "access"]),
                category="gap",
                severity="medium",
                analysis="Automatic logoff is not addressed. It is addressable, so the district may decline it only after documenting why it is not reasonable and appropriate and adopting an equivalent alternative if one is reasonable and appropriate.",
                federal_citations=[cite("logoff"), cite("addressable")],
                texas_citations=[],
                recommended_action="Add an automatic logoff standard or a written addressable-specification decision.",
                needs_attorney=False,
            )

        m = has([r"terminat(?:e|ing|ion) (?:of )?access", r"disable (?:the )?(?:account|user)", r"access (?:is )?removed"])
        if m:
            add_finding(
                findings,
                topic="Access termination procedures",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy has termination procedures. Current law makes termination procedures addressable and requires procedures for terminating access when employment or another arrangement ends. It does not set a one-hour deadline. A one-hour termination rule appears only in the proposed Security Rule, which is not in force.",
                federal_citations=[cite("termination"), cite("prop_hour"), cite("prop_status")],
                texas_citations=[],
                recommended_action="Keep prompt termination as an internal control. Do not cite a one-hour HIPAA deadline unless and until a final rule adopts it.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Access termination procedures",
                plan_quote=pq_missing(["authentication", "workforce", "access"]),
                category="gap",
                severity="medium",
                analysis="The policy does not describe terminating access when employment or another workforce arrangement ends. That specification is addressable under the current Security Rule. The proposed one-hour deadline is not current law and must not be reported as a present violation if absent.",
                federal_citations=[cite("termination"), cite("prop_status")],
                texas_citations=[],
                recommended_action="Add written termination procedures, including a prompt internal timeline, and label any one-hour target as internal rather than current federal law.",
                needs_attorney=True,
            )

        m = has([r"multi-?factor", r"\bMFA\b"])
        if m:
            win, _ = window_around(doc, m.start(), m.end(), 200)
            if presents_as_current_law(win) and re.search(r"required by (?:the )?(?:hipaa|security rule)|hipaa requires|security rule requires", win, re.I):
                add_finding(
                    findings,
                    topic="Multi-factor authentication stated as current HIPAA law",
                    plan_quote=pq_match(m),
                    category="conflict",
                    severity="medium",
                    analysis="The policy states multi-factor authentication as a current HIPAA requirement. Deploying multi-factor authentication to all technology assets is a proposed Security Rule specification. The proposal is not in force. Current law requires procedures to verify that a person or entity seeking access is the one claimed, and treats encryption as addressable. Implementing multi-factor authentication as a voluntary control is permissible; calling it a present legal mandate is not.",
                    federal_citations=[cite("prop_mfa"), cite("prop_status"), cite("authentication")],
                    texas_citations=[],
                    recommended_action="Keep multi-factor authentication if the district chooses it, but describe it as a control the district adopts, not as a current Security Rule mandate.",
                    needs_attorney=True,
                )
            else:
                add_finding(
                    findings,
                    topic="Multi-factor authentication as an adopted control",
                    plan_quote=pq_match(m),
                    category="consistent",
                    severity="none",
                    analysis="The policy uses multi-factor authentication without treating the proposed Security Rule as already in force. That is consistent with current law, which requires authentication but does not yet mandate multi-factor authentication. The multi-factor proposal remains proposed only.",
                    federal_citations=[cite("authentication"), cite("prop_mfa"), cite("prop_status")],
                    texas_citations=[],
                    recommended_action="Continue the control. Revisit the wording if a final Security Rule later makes multi-factor authentication mandatory.",
                    needs_attorney=False,
                )

        m = has([r"emergency access"])
        if m:
            add_finding(
                findings,
                topic="Emergency access procedure",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy includes emergency access. Establishing procedures for obtaining necessary electronic protected health information during an emergency is a required technical safeguard, separate from the contingency plan.",
                federal_citations=[cite("emerg_access")],
                texas_citations=[],
                recommended_action="Name who may invoke emergency access and how the access is recorded and reviewed afterward.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Emergency access procedure",
                plan_quote=pq_missing(["authentication", "access", "emergency"]),
                category="gap",
                severity="high",
                analysis="The authentication policy does not establish an emergency access procedure. That implementation specification is required: procedures for obtaining necessary electronic protected health information during an emergency.",
                federal_citations=[cite("emerg_access")],
                texas_citations=[],
                recommended_action="Add a written emergency-access procedure and link it to the contingency plan.",
                needs_attorney=False,
            )

    # --- Audit ---
    if "audit" in types:
        m = has([r"audit log", r"information system activity", r"access report", r"regularly review"])
        if m:
            add_finding(
                findings,
                topic="Information system activity review",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy requires review of information system activity. That implementation specification is required. Procedures must regularly review records such as audit logs, access reports, and security incident tracking reports. Hardware, software, or procedural audit controls that record and examine activity are a separate required technical standard.",
                federal_citations=[cite("activity_review"), cite("audit_controls")],
                texas_citations=[cite("gr_elec")],
                recommended_action="State how often logs are reviewed, who reviews them, and how long the audit records are kept, including any hardware needed to read them.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Information system activity review",
                plan_quote=pq_missing(["audit", "log", "review"]),
                category="gap",
                severity="high",
                analysis="The audit policy does not require regular review of information system activity. The Security Rule requires procedures to review audit logs, access reports, and security incident tracking reports, and requires mechanisms that record and examine activity in systems that contain or use electronic protected health information.",
                federal_citations=[cite("activity_review"), cite("audit_controls")],
                texas_citations=[],
                recommended_action="Add a review procedure covering audit logs, access reports, and security incident tracking reports, with a stated frequency.",
                needs_attorney=False,
            )

        m = has([r"log-?in (?:attempt|monitor)", r"failed log-?in", r"login monitor"])
        if m:
            add_finding(
                findings,
                topic="Log-in monitoring",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy monitors log-in attempts. Log-in monitoring is addressable: procedures for monitoring log-in attempts and reporting discrepancies.",
                federal_citations=[cite("login_mon")],
                texas_citations=[],
                recommended_action="Define which discrepancies are reported and to whom.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Log-in monitoring",
                plan_quote=pq_missing(["audit", "log", "access"]),
                category="gap",
                severity="low",
                analysis="Log-in monitoring is not addressed. It is an addressable security-awareness specification. The district must either implement it or document why it is not reasonable and appropriate and adopt an equivalent alternative if reasonable and appropriate.",
                federal_citations=[cite("login_mon"), cite("addressable")],
                texas_citations=[],
                recommended_action="Add log-in monitoring or a written addressable-specification determination.",
                needs_attorney=False,
            )

    # --- Workstation and devices ---
    if "workstation" in types:
        m = has([r"workstation"])
        if m and has([r"function", r"physical", r"surroundings", r"location"]):
            add_finding(
                findings,
                topic="Workstation use and security",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses how workstations are used and protected. The workstation-use standard requires policies specifying proper functions, the manner of performance, and the physical attributes of the surroundings. Workstation security requires physical safeguards restricting access to authorized users.",
                federal_citations=[cite("ws_use"), cite("ws_security")],
                texas_citations=[],
                recommended_action="Apply the same rules to laptops and other devices that perform workstation functions, which the Security Rule definition of workstation includes.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Workstation use and security",
                plan_quote=pq_missing(["workstation", "device", "laptop", "policy"]),
                category="gap",
                severity="high",
                analysis="The device policy does not specify workstation functions, manner of use, and physical surroundings, or does not restrict workstation access to authorized users. Both the workstation-use standard and the workstation-security standard apply to devices that can access electronic protected health information.",
                federal_citations=[cite("ws_use"), cite("ws_security")],
                texas_citations=[],
                recommended_action="Specify permitted functions, where workstations may be used, and the physical safeguards that restrict them to authorized users.",
                needs_attorney=False,
            )

        m = has([r"dispos", r"sanitiz", r"destruction of (?:media|devices|hardware)"])
        if m:
            add_finding(
                findings,
                topic="Disposal and media re-use",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses final disposition of electronic protected health information or the media on which it is stored. Disposal and removal of electronic protected health information before media are reused are required, not addressable. Device and media controls also govern receipt, removal, and movement inside a facility.",
                federal_citations=[cite("disposal"), cite("media_reuse"), cite("device_std")],
                texas_citations=[cite("hr_felony")],
                recommended_action="Coordinate media disposal with Texas retention periods. Destroying a local-government record before its retention period expires can be a crime.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Disposal and media re-use",
                plan_quote=pq_missing(["workstation", "device", "media", "policy"]),
                category="gap",
                severity="high",
                analysis="The device policy does not address final disposition of electronic protected health information or removal of that information before media are reused. Both specifications are required. Unauthorized early destruction of a local-government record can be a Class A misdemeanor and, in some cases, a third-degree felony.",
                federal_citations=[cite("disposal"), cite("media_reuse")],
                texas_citations=[cite("hr_felony"), cite("hr_nodisp")],
                recommended_action="Add disposal and media re-use procedures that render electronic protected health information unrecoverable and that respect retention periods.",
                needs_attorney=True,
            )

        m = has([r"encrypt"])
        if m:
            add_finding(
                findings,
                topic="Encryption of electronic protected health information",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses encryption. Under the current Security Rule, encryption and decryption of electronic protected health information at rest, and encryption in transmission, are addressable, not absolute mandates. Implementing encryption satisfies those specifications. The proposed rule would go further; that proposal is not in force.",
                federal_citations=[cite("encryption"), cite("trans_enc"), cite("prop_status")],
                texas_citations=[],
                recommended_action="Identify which systems and transmissions are encrypted and document any addressable exception.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Encryption of electronic protected health information",
                plan_quote=pq_missing(["workstation", "device", "laptop", "media"]),
                category="gap",
                severity="medium",
                analysis="Encryption is not addressed. Current law makes encryption addressable: the district must assess it and, if it does not implement it, document why it would not be reasonable and appropriate and implement an equivalent alternative if reasonable and appropriate. Do not treat encryption as optional with no documentation.",
                federal_citations=[cite("encryption"), cite("addressable"), cite("trans_enc")],
                texas_citations=[],
                recommended_action="Either require encryption for devices and transmissions that hold electronic protected health information, or document the addressable decision and the alternative.",
                needs_attorney=False,
            )

        m = has([r"movement of (?:hardware|equipment|media|devices)", r"inventory of devices", r"chain of custody"])
        if m:
            add_finding(
                findings,
                topic="Device accountability and backup before movement",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy tracks device movement. Accountability, a record of movements of hardware and electronic media and of the person responsible, is addressable. Creating a retrievable exact copy before movement of equipment, when needed, is also addressable.",
                federal_citations=[cite("accountability"), cite("backup_before_move")],
                texas_citations=[],
                recommended_action="Keep the movement log and require a backup before equipment containing electronic protected health information is moved, or document why that step is not reasonable.",
                needs_attorney=False,
            )

    # --- Breach ---
    if "breach" in types or has([r"breach notification", r"breach of unsecured", r"breach of system security"]):
        if "breach" not in types and has([r"breach notification", r"breach of unsecured", r"breach of system security"]):
            types.add("breach")

        m = has([r"low probability", r"risk assessment", r"compromised"])
        if m:
            add_finding(
                findings,
                topic="Breach definition and risk assessment",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy uses a risk assessment focused on compromise of protected health information. Under the Omnibus Rule, breach is an impermissible acquisition, access, use, or disclosure that compromises security or privacy, and notification is not required if the entity demonstrates a low probability that the information has been compromised. The older harm standard was removed.",
                federal_citations=[cite("breach_def"), cite("low_prob")],
                texas_citations=[cite("tx_60")],
                recommended_action="Document each risk assessment. Texas breach-of-system-security notice is a separate duty and is not excused by a HIPAA low-probability determination.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Breach definition and risk assessment",
                plan_quote=pq_missing(["breach", "notification", "policy"]),
                category="gap",
                severity="high",
                analysis="The breach policy does not state the breach definition or the low-probability-of-compromise assessment. The Omnibus Rule replaced the harm standard with that assessment. An impermissible acquisition, access, use, or disclosure of protected health information is presumed to be a breach unless the assessment or an exception applies.",
                federal_citations=[cite("breach_def"), cite("low_prob")],
                texas_citations=[],
                recommended_action="Define breach using the current regulatory text and require a documented four-factor risk assessment before deciding not to notify.",
                needs_attorney=True,
            )

        # Individual notice timing.
        deadlines = find_deadlines(doc, r"breach|notif(?:y|ication)|affected individual")
        individual_days = []
        for d in deadlines:
            if d["unit"] != "day":
                continue
            w, _ = window_around(doc, d["abs"], d["abs_end"], 120)
            if re.search(r"attorney general|consumer reporting|media", w, re.I):
                continue
            individual_days.append(d)
        bad_individual = [
            d
            for d in individual_days
            if d["n"] > 60 or (d["cal"] == "business" and d["n"] >= 60)
        ]
        good_individual = [
            d
            for d in individual_days
            if d["n"] <= 60 and d["cal"] != "business" and d["n"] >= 1
        ]
        if bad_individual:
            d = bad_individual[0]
            m = re.search(re.escape(d["span"]), doc[d["abs"] : d["abs"] + len(d["span"]) + 5])
            # Build a match-like object via search on full doc at position.
            class _M:
                def start(self):
                    return d["abs"]

                def end(self):
                    return d["abs_end"]

            add_finding(
                findings,
                topic="Individual breach-notice deadline longer than the law allows",
                plan_quote=pq_match(_M()),
                category="conflict",
                severity="high",
                analysis="The policy uses a breach-notice period longer than both the HIPAA outer limit and the Texas outer limit. HIPAA individual notice must be mailed without unreasonable delay and in no case later than 60 calendar days after discovery. Texas notice is due not later than the 60th day after the person determines the breach occurred, except for a law-enforcement delay or time needed to determine scope and restore integrity. Business days are longer than calendar days and do not satisfy a 60-calendar-day cap.",
                federal_citations=[cite("sixty_cal")],
                texas_citations=[cite("tx_60")],
                recommended_action="Change the individual-notice deadline to without unreasonable delay and no later than 60 calendar days, and do not substitute business days.",
                needs_attorney=False,
            )
        elif good_individual or has([r"without unreasonable delay", r"60 (?:calendar )?days", r"60th day"]):
            m = has([r"60 (?:calendar )?days", r"60th day", r"without unreasonable delay"])
            add_finding(
                findings,
                topic="Individual breach-notice timing",
                plan_quote=pq_match(m) if m else pq_missing(["breach", "notice"]),
                category="overlap",
                severity="none",
                analysis="The policy's individual notice timing matches the federal and Texas outer limits that are in the corpus. HIPAA requires notice without unreasonable delay and in no case later than 60 calendar days after discovery. Texas requires notice not later than the 60th day after the person determines the breach occurred, with limited exceptions. The two duties overlap and both should be tracked from their own trigger.",
                federal_citations=[cite("sixty_cal")],
                texas_citations=[cite("tx_60")],
                recommended_action="Track discovery under HIPAA and the determination date under Texas separately so neither clock is missed.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Individual breach-notice timing",
                plan_quote=pq_missing(["breach", "notification", "notice"]),
                category="gap",
                severity="high",
                analysis="The breach policy does not state the individual-notice deadline. HIPAA requires notice without unreasonable delay and in no case later than 60 calendar days after discovery. Texas requires notice not later than the 60th day after the person determines that the breach occurred, subject to stated exceptions.",
                federal_citations=[cite("sixty_cal")],
                texas_citations=[cite("tx_60")],
                recommended_action="Add both clocks: HIPAA discovery and the Texas determination date, each with a 60-calendar-day outer limit and a without-unreasonable-delay duty.",
                needs_attorney=True,
            )

        m = has([r"attorney general"])
        ag_deadlines = []
        if m:
            for d in find_deadlines(doc, r"attorney general"):
                if d["unit"] == "day":
                    ag_deadlines.append(d)
        bad_ag = [d for d in ag_deadlines if d["n"] > 30]
        if bad_ag:
            d = bad_ag[0]

            class _M:
                def start(self):
                    return d["abs"]

                def end(self):
                    return d["abs_end"]

            add_finding(
                findings,
                topic="Texas attorney general breach notice deadline",
                plan_quote=pq_match(_M()),
                category="conflict",
                severity="high",
                analysis="The policy gives the attorney general more than 30 days. Texas requires notice to the attorney general as soon as practicable and not later than the 30th day after the person determines the breach occurred if the breach involves at least 250 Texas residents. A 60-day HIPAA individual-notice period does not extend this Texas deadline.",
                federal_citations=[cite("sixty_cal")],
                texas_citations=[cite("tx_ag")],
                recommended_action="Notify the attorney general electronically not later than the 30th day when 250 or more Texas residents are involved, using the content the statute lists.",
                needs_attorney=True,
            )
        elif m and (not ag_deadlines or any(d["n"] <= 30 for d in ag_deadlines)):
            add_finding(
                findings,
                topic="Texas attorney general breach notice",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy includes attorney general notice. Texas requires that notice as soon as practicable and not later than the 30th day after the determination date if at least 250 Texas residents are involved. Whether a hospital district is a person under chapter 521 is not defined in the retrieved excerpt and should be confirmed.",
                federal_citations=[],
                texas_citations=[cite("tx_ag")],
                recommended_action="Confirm chapter 521 coverage of the district and keep the 30-day attorney general notice separate from the 60-day individual notice.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Texas attorney general breach notice",
                plan_quote=pq_missing(["breach", "notification", "notice"]),
                category="gap",
                severity="high",
                analysis="The breach policy does not require notice to the Texas attorney general. If chapter 521 applies, notice is due as soon as practicable and not later than the 30th day after the determination date when at least 250 Texas residents are involved. The retrieved excerpt does not define person, so counsel should confirm that a hospital district is covered.",
                federal_citations=[],
                texas_citations=[cite("tx_ag")],
                recommended_action="Add the attorney general notice, the 250-resident threshold, the 30-day deadline, and the statutory content, subject to counsel's confirmation that chapter 521 applies.",
                needs_attorney=True,
            )

        m = has([r"consumer reporting", r"credit reporting", r"10,000"])
        if m:
            add_finding(
                findings,
                topic="Consumer reporting agency notice",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses large-scale notice. Texas requires notice to each nationwide consumer reporting agency, without unreasonable delay, when more than 10,000 persons must be notified at one time, and that notice must cover timing, distribution, and content.",
                federal_citations=[],
                texas_citations=[cite("tx_cra")],
                recommended_action="Keep the 10,000-person consumer reporting agency notice distinct from individual and attorney general notices.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Consumer reporting agency notice",
                plan_quote=pq_missing(["breach", "notification"]),
                category="gap",
                severity="medium",
                analysis="The policy does not mention notice to nationwide consumer reporting agencies. Texas requires that notice, without unreasonable delay, when the person must notify more than 10,000 persons at one time.",
                federal_citations=[],
                texas_citations=[cite("tx_cra")],
                recommended_action="Add a consumer reporting agency notice trigger at more than 10,000 persons notified at one time.",
                needs_attorney=False,
            )

        m = has([r"law enforcement"])
        if m:
            add_finding(
                findings,
                topic="Law enforcement delay of breach notice",
                plan_quote=pq_match(m),
                category="overlap",
                severity="none" if has([r"30 days"]) else "low",
                analysis="The policy mentions law enforcement delay. HIPAA, as explained in the Omnibus Rule, tolls notice when law enforcement says notification would impede an investigation, and an oral request supports delay for no longer than 30 days unless a written statement arrives. Texas allows delay at the request of a law enforcement agency that determines notification will impede a criminal investigation, and requires notice as soon as the agency determines the investigation will not be compromised. The stricter written-timing rule should be followed.",
                federal_citations=[cite("le_30")],
                texas_citations=[cite("tx_le")],
                recommended_action="Document oral law enforcement requests and do not delay on an oral request for more than 30 days unless a written statement specifies a longer period.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Law enforcement delay of breach notice",
                plan_quote=pq_missing(["breach", "notification"]),
                category="gap",
                severity="low",
                analysis="The policy does not address a law enforcement delay. Both HIPAA and Texas allow a delay when law enforcement determines that notice would impede an investigation. HIPAA's oral-request delay, as described in the Omnibus Rule, is no longer than 30 days unless a written statement is provided.",
                federal_citations=[cite("le_30")],
                texas_citations=[cite("tx_le")],
                recommended_action="Add a law enforcement delay procedure that records the official's identity and applies the 30-day cap on an oral request.",
                needs_attorney=False,
            )

        m = has([r"secretary", r"\bHHS\b", r"media"])
        if m:
            add_finding(
                findings,
                topic="Notice to the Secretary and the media",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy mentions notice to the Secretary or the media. The Omnibus Rule preamble states that the covered entity notifies affected individuals, the Secretary, and, if applicable, the media, unless it has delegated that duty. The retrieved excerpts do not include the regulatory text of the 500-individual media threshold or the Secretary's annual-log timing, so those numbers are not treated as verified here.",
                federal_citations=[cite("media_sec")],
                texas_citations=[],
                recommended_action="Confirm the Secretary and media thresholds and methods against the official text of 45 CFR 164.406 and 164.408.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Notice to the Secretary and the media",
                plan_quote=pq_missing(["breach", "notification"]),
                category="gap",
                severity="medium",
                analysis="The policy does not mention notice to the Secretary or the media. The Omnibus Rule preamble states that the covered entity notifies affected individuals, the Secretary, and, if applicable, the media. Specific numeric thresholds for those notices are not in the retrieved excerpts.",
                federal_citations=[cite("media_sec")],
                texas_citations=[],
                recommended_action="Add Secretary and media notice, and have counsel insert the official thresholds from 45 CFR 164.406 and 164.408.",
                needs_attorney=True,
            )

        if sud:
            m = has([r"part 2", r"unsecured part 2", r"substance use"])
            add_finding(
                findings,
                topic="Part 2 breach notification",
                plan_quote=pq_match(m) if m else pq_missing(["breach", "substance"]),
                category="consistent" if m else "gap",
                severity="none" if m else "high",
                analysis="Part 2 programs must have policies for notification of breaches of unsecured part 2 records consistent with the HIPAA Breach Notification Rule. The 2024 part 2 rule adopted that duty. A HIPAA-only breach procedure does not by itself show that part 2 records are covered, and part 2 does not authorize a disclosure that state law prohibits.",
                federal_citations=[cite("p2_breach"), cite("p2_state")],
                texas_citations=[],
                recommended_action="State that unsecured part 2 records follow the same breach-notification process, plus any stricter part 2 limit on what the notice may reveal.",
                needs_attorney=True,
            )

    # --- Security incident ---
    if "incident" in types:
        m = has([r"security incident"])
        defines_attempts = has([r"attempt"])
        excludes_attempts = has(
            [r"does not include attempt", r"only successful", r"successful unauthorized access only", r"exclud(?:e|ing) attempt"]
        )
        if excludes_attempts:
            add_finding(
                findings,
                topic="Security incident definition omits attempts",
                plan_quote=pq_match(excludes_attempts),
                category="conflict",
                severity="high",
                analysis="The policy defines a security incident more narrowly than the Security Rule. A security incident includes the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information, or interference with system operations. Limiting the term to successful events drops required response and documentation for attempts.",
                federal_citations=[cite("sec_incident_def"), cite("incident_response")],
                texas_citations=[],
                recommended_action="Adopt the regulatory definition, including attempts and interference with system operations, and respond to suspected as well as known incidents.",
                needs_attorney=False,
            )
        elif m and defines_attempts:
            add_finding(
                findings,
                topic="Security incident definition",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy's incident definition includes attempts. That matches the Security Rule definition, which covers attempted or successful unauthorized access, use, disclosure, modification, or destruction of information, or interference with system operations.",
                federal_citations=[cite("sec_incident_def")],
                texas_citations=[],
                recommended_action="Keep attempts, suspected incidents, and interference with system operations inside the definition used by the response team.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Security incident definition",
                plan_quote=pq_missing(["incident", "security", "response"]),
                category="gap",
                severity="high",
                analysis="The incident policy does not adopt the Security Rule definition. A security incident is the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information, or interference with system operations. A breach is a narrower Privacy Rule concept and does not replace this definition.",
                federal_citations=[cite("sec_incident_def"), cite("breach_def")],
                texas_citations=[],
                recommended_action="Define security incident with the regulatory text, including attempts, and distinguish it from a breach that requires individual notice.",
                needs_attorney=False,
            )

        m = has([r"mitigat", r"document (?:the )?(?:incident|outcome)", r"identify and respond"])
        if m:
            add_finding(
                findings,
                topic="Security incident response and documentation",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy covers response to security incidents. The required specification is to identify and respond to suspected or known incidents, mitigate harmful effects to the extent practicable, and document incidents and their outcomes. Information-blocking security practices that interfere with access to electronic health information must be written, tailored to an assessed risk, and include objective timeframes.",
                federal_citations=[cite("incident_response"), cite("incident_document"), cite("ib_sec"), cite("ib_time")],
                texas_citations=[],
                recommended_action="Document outcomes, and write any access-limiting security practice so it can meet the information-blocking security exception.",
                needs_attorney=True,
            )
        else:
            add_finding(
                findings,
                topic="Security incident response and documentation",
                plan_quote=pq_missing(["incident", "response", "security"]),
                category="gap",
                severity="high",
                analysis="The incident policy does not require identification, response, mitigation, and documentation. Those steps are a required implementation specification. Suspected incidents, not only confirmed ones, must be identified and responded to.",
                federal_citations=[cite("incident_response"), cite("incident_document")],
                texas_citations=[],
                recommended_action="Add a procedure to identify and respond to suspected or known incidents, mitigate harm, and document outcomes.",
                needs_attorney=False,
            )

    # --- Backup ---
    if "backup" in types or "contingency" in types:
        m = has([r"exact cop", r"retrievable", r"backup"])
        if m and ("backup" in types or re.search(r"backup|exact cop", doc, re.I)):
            add_finding(
                findings,
                topic="Retrievable exact copies of electronic protected health information",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy provides for backups. The data backup plan is required: procedures to create and maintain retrievable exact copies of electronic protected health information. A copy before movement of equipment, when needed, is a separate addressable physical safeguard.",
                federal_citations=[cite("backup_plan"), cite("backup_before_move")],
                texas_citations=[cite("gr_hw")],
                recommended_action="Test that copies are retrievable, and retain any hardware or software required to read backup records for the full retention period.",
                needs_attorney=False,
            )
        elif "backup" in types:
            add_finding(
                findings,
                topic="Retrievable exact copies of electronic protected health information",
                plan_quote=pq_missing(["backup", "contingency", "disaster"]),
                category="gap",
                severity="high",
                analysis="The backup policy does not require retrievable exact copies of electronic protected health information. That data backup plan is a required implementation specification, not an addressable one.",
                federal_citations=[cite("backup_plan")],
                texas_citations=[],
                recommended_action="Require creation and maintenance of retrievable exact copies, and name where the copies are stored.",
                needs_attorney=False,
            )

        m = has([r"restore"])
        if m:
            win, _ = window_around(doc, m.start(), m.end(), 200)
            if re.search(r"72\s*hours", win, re.I) and presents_as_current_law(win):
                add_finding(
                    findings,
                    topic="72-hour restoration stated as current law",
                    plan_quote=pq_match(m),
                    category="conflict",
                    severity="medium",
                    analysis="The policy treats restoration within 72 hours as a current legal duty. Current law requires procedures to restore any loss of data and does not set 72 hours. A 72-hour restoration target for critical systems appears in the proposed Security Rule, which is not in force. An internal 72-hour goal is allowed if it is not described as current HIPAA law.",
                    federal_citations=[cite("disaster_recovery"), cite("prop_72"), cite("prop_status")],
                    texas_citations=[],
                    recommended_action="Keep a restoration procedure. Label any 72-hour target as an internal or proposed-rule target, not as a current Security Rule deadline.",
                    needs_attorney=True,
                )
            else:
                add_finding(
                    findings,
                    topic="Restoration of lost data",
                    plan_quote=pq_match(m),
                    category="consistent",
                    severity="none",
                    analysis="The policy provides for restoring lost data. The disaster recovery plan is required: procedures to restore any loss of data. No numeric restoration deadline is in the current Security Rule. The 72-hour figure is proposed only.",
                    federal_citations=[cite("disaster_recovery"), cite("prop_72"), cite("prop_status")],
                    texas_citations=[],
                    recommended_action="Do not cite 72 hours as current law. State a restoration priority order based on the criticality analysis.",
                    needs_attorney=False,
                )
        elif "backup" in types or "contingency" in types:
            add_finding(
                findings,
                topic="Restoration of lost data",
                plan_quote=pq_missing(["backup", "disaster", "contingency", "restore"]),
                category="gap",
                severity="high",
                analysis="The policy does not require procedures to restore any loss of data. That disaster recovery specification is required. The proposed 72-hour deadline is not current law, so its absence is not a current-law violation, but the absence of any restoration procedure is.",
                federal_citations=[cite("disaster_recovery"), cite("prop_status")],
                texas_citations=[],
                recommended_action="Add procedures to restore lost electronic protected health information and lost systems, without adopting the proposed 72-hour rule as current law.",
                needs_attorney=False,
            )

    # --- Contingency ---
    if "contingency" in types:
        m = has([r"emergency mode", r"emergency operations", r"contingency"])
        if m and has([r"emergency mode", r"critical business"]):
            add_finding(
                findings,
                topic="Emergency mode operations",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy addresses emergency mode. The required specification is procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode. The contingency plan standard uses examples including fire, vandalism, system failure, and natural disaster.",
                federal_citations=[cite("emergency_mode"), cite("contingency_examples")],
                texas_citations=[],
                recommended_action="Name the critical processes that must continue and who is authorized to operate in emergency mode.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Emergency mode operations",
                plan_quote=pq_missing(["contingency", "disaster", "emergency"]),
                category="gap",
                severity="high",
                analysis="The contingency policy does not provide for emergency mode operations. That specification is required. The plan must also respond to an emergency or other occurrence, including fire, vandalism, system failure, and natural disaster, that damages systems containing electronic protected health information.",
                federal_citations=[cite("emergency_mode"), cite("contingency_examples")],
                texas_citations=[],
                recommended_action="Add emergency-mode procedures that continue critical security processes, and cover the regulatory examples of damaging events.",
                needs_attorney=False,
            )

        m = has([r"test(?:ing)? (?:and|&) revis", r"periodic test", r"tabletop", r"drill"])
        if m:
            add_finding(
                findings,
                topic="Contingency plan testing",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy tests the contingency plan. Testing and revision procedures are addressable: periodic testing and revision of contingency plans. Criticality analysis of applications and data is a separate addressable specification that supports the other contingency components.",
                federal_citations=[cite("testing"), cite("criticality")],
                texas_citations=[],
                recommended_action="Record test results and revise the plan. Document criticality so restoration order is not ad hoc.",
                needs_attorney=False,
            )
        else:
            add_finding(
                findings,
                topic="Contingency plan testing and criticality",
                plan_quote=pq_missing(["contingency", "disaster", "emergency"]),
                category="gap",
                severity="medium",
                analysis="Testing and criticality analysis are not addressed. Both are addressable. The district must implement them or document why they are not reasonable and appropriate and adopt an equivalent alternative if reasonable and appropriate. The proposed rule would make annual testing and a 72-hour restoration standard mandatory; that proposal is not current law.",
                federal_citations=[cite("testing"), cite("criticality"), cite("addressable"), cite("prop_status")],
                texas_citations=[],
                recommended_action="Add periodic testing and a criticality analysis, or a written addressable-specification determination. Do not treat the proposed annual or 72-hour rules as current law.",
                needs_attorney=True,
            )

        m = has([r"security official", r"privacy officer", r"security officer"])
        if m:
            add_finding(
                findings,
                topic="Assigned security responsibility",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy names a security official. The Security Rule requires identification of the security official responsible for development and implementation of the policies and procedures required by the Security Rule.",
                federal_citations=[cite("security_official")],
                texas_citations=[],
                recommended_action="Identify the official by role, and keep the designation current when personnel change.",
                needs_attorney=False,
            )

    # --- Records retention and access ---
    if "records" in types or "privacy" in types:
        recordish = "records" in types or has(
            [r"retention", r"destroy (?:the )?(?:medical )?record", r"medical record"]
        )
        if recordish:
            years = []
            for m in re.finditer(
                r"(\d+)\s*years?",
                doc,
                re.I,
            ):
                w, _ = window_around(doc, m.start(), m.end(), 80)
                if re.search(r"retain|retention|destroy|destruction|keep|kept|medical record|patient record", w, re.I):
                    years.append((int(m.group(1)), m))
            minor_21 = has([r"21(?:st)? birthday", r"age of 21", r"until (?:the )?(?:patient is )?21"])
            minor_18 = has([r"18(?:th)? birthday", r"age of 18", r"until (?:the )?(?:patient is )?18"])
            short = [pair for pair in years if pair[0] < 10]
            meets_10 = [pair for pair in years if pair[0] >= 10]
            if short:
                n, m = short[0]
                cat = "texas_stricter"
                sev = "high"
                add_finding(
                    findings,
                    topic="Medical record retention shorter than the Texas minimum",
                    plan_quote=pq_match(m),
                    category=cat,
                    severity=sev,
                    analysis="The policy would keep or destroy patient records after %d years. A critical access hospital must retain clinical records at least 6 years from the last entry, and longer if state statute requires. Texas Local Schedule HR requires hospital patient records to be kept 10 years past the last date of service or until the patient's 21st birthday, whichever is later. A local government may not use a shorter period than the schedule. Six federal years do not satisfy the Texas period."
                    % n,
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("hr_10"), cite("hr_nodisp")],
                    recommended_action="Retain hospital patient records for 10 years after the last service or until the patient's 21st birthday, whichever is later, and longer if a hold applies.",
                    needs_attorney=True,
                )
            elif meets_10 and minor_21:
                add_finding(
                    findings,
                    topic="Hospital patient-record retention period",
                    plan_quote=pq_match(meets_10[0][1]),
                    category="consistent",
                    severity="none",
                    analysis="The policy meets the Texas hospital patient-record minimum of 10 years past the last service or until the 21st birthday, whichever is later. That period is longer than the critical access hospital floor of 6 years from the last entry, so the state period controls. Records may not be destroyed before the schedule period expires.",
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("hr_10"), cite("hr_nodisp")],
                    recommended_action="Apply the longer of the Texas period and any still-running federal or payer period, and record the legal authority on the destruction certificate.",
                    needs_attorney=False,
                )
            elif meets_10 and not minor_21:
                add_finding(
                    findings,
                    topic="Retention for minors' hospital records",
                    plan_quote=pq_match(meets_10[0][1]),
                    category="gap",
                    severity="high",
                    analysis="The policy states a multi-year retention period but does not keep records until the patient's 21st birthday when that date is later. Local Schedule HR requires 10 years past the last date of service or until the patient's 21st birthday, whichever is later. An 18th-birthday cutoff, if used, is shorter than the schedule.",
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("hr_10")],
                    recommended_action="Add the 21st-birthday alternative and apply whichever date is later.",
                    needs_attorney=False,
                )
            elif minor_18:
                add_finding(
                    findings,
                    topic="Minor retention cutoff shorter than age 21",
                    plan_quote=pq_match(minor_18),
                    category="texas_stricter",
                    severity="high",
                    analysis="The policy uses an 18th-birthday or age-18 cutoff. Local Schedule HR requires hospital patient records to be retained until the patient's 21st birthday when that date is later than 10 years after the last service. The federal critical access hospital floor is 6 years and does not reduce the Texas period.",
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("hr_10")],
                    recommended_action="Replace an age-18 cutoff with the 21st birthday, and keep the record until the later of that birthday and 10 years after the last service.",
                    needs_attorney=False,
                )
            elif "records" in types:
                add_finding(
                    findings,
                    topic="Hospital patient-record retention period",
                    plan_quote=pq_missing(["retention", "medical record", "destruction", "record"]),
                    category="gap",
                    severity="high",
                    analysis="The records policy does not state a retention period that meets Texas law. Critical access hospital clinical records must be kept at least 6 years from the last entry, and longer if state law requires. Local Schedule HR requires 10 years past the last service or until the patient's 21st birthday, whichever is later. The district may not adopt a shorter period.",
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("hr_10"), cite("hr_nodisp")],
                    recommended_action="State the Texas period expressly, note that it exceeds the 6-year critical access hospital floor, and forbid earlier destruction.",
                    needs_attorney=True,
                )

            m = has([r"litigation", r"legal hold", r"pending proceeding"])
            if m:
                add_finding(
                    findings,
                    topic="Litigation and public-information holds",
                    plan_quote=pq_match(m),
                    category="consistent",
                    severity="none",
                    analysis="The policy stops destruction when a matter is pending. Local Schedule HR says a hospital may not destroy medical records that relate to litigation the hospital knows is not finally resolved. The schedule also forbids destruction if a public information request, audit, or other action is initiated before destruction, until that action is complete or the retention period ends, whichever is later. Critical access hospital records are also kept longer if needed in any pending proceeding.",
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("hr_lit"), cite("hr_hold")],
                    recommended_action="Include public-information requests and audits in the hold triggers, not only lawsuits.",
                    needs_attorney=False,
                )
            elif "records" in types:
                add_finding(
                    findings,
                    topic="Litigation and public-information holds",
                    plan_quote=pq_missing(["retention", "destruction", "record"]),
                    category="gap",
                    severity="high",
                    analysis="The destruction procedure does not hold records for litigation or a public information request. Local Schedule HR forbids destruction of medical records involved in unresolved litigation known to the hospital, and forbids destruction while a public information request or similar action is open. The critical access hospital standard also requires longer retention if records may be needed in a pending proceeding.",
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("hr_lit"), cite("hr_hold")],
                    recommended_action="Add a hold for litigation, claims, audits, and public information requests, lasting until the action ends or the retention period ends, whichever is later.",
                    needs_attorney=False,
                )

            m = has([r"confidential", r"safeguard"])
            if m and "records" in types:
                add_finding(
                    findings,
                    topic="Confidentiality of clinical records",
                    plan_quote=pq_match(m),
                    category="consistent",
                    severity="none",
                    analysis="The policy protects record confidentiality. A critical access hospital must maintain confidentiality of record information and safeguard against loss, destruction, or unauthorized use. Written policies must govern use and removal of records and the conditions for release. The patient's written consent is required for release not required by law.",
                    federal_citations=[cite("cah_conf"), cite("cah_release"), cite("cah_consent")],
                    texas_citations=[cite("pia")],
                    recommended_action="Do not treat every district record as confidential. The Public Information Act makes completed reports and similar governmental records public unless an exception applies.",
                    needs_attorney=True,
                )
            elif "records" in types:
                add_finding(
                    findings,
                    topic="Confidentiality and release of clinical records",
                    plan_quote=pq_missing(["record", "release", "retention"]),
                    category="gap",
                    severity="high",
                    analysis="The records policy does not govern confidentiality, removal, and release. A critical access hospital must safeguard records against loss, destruction, or unauthorized use, adopt written policies on use, removal, and release, and obtain the patient's written consent for release not required by law.",
                    federal_citations=[cite("cah_conf"), cite("cah_release"), cite("cah_consent")],
                    texas_citations=[cite("ch241_release")],
                    recommended_action="Add release rules, including consent when the law does not already require release, and the persons who may receive a minor's or a deceased patient's records.",
                    needs_attorney=True,
                )

            if "records" in types and not has([r"public information", r"open records", r"chapter 552"]):
                add_finding(
                    findings,
                    topic="Public Information Act and confidential medical records",
                    plan_quote=pq_missing(["record", "retention", "confidential", "policy"]),
                    category="gap",
                    severity="medium",
                    analysis="The records policy does not explain the Public Information Act. A completed report, audit, evaluation, or investigation made of, for, or by a governmental body is public information unless an exception applies. Medical records have separate confidentiality rules, but a blanket statement that all district records are confidential would be wrong. A public information request also suspends destruction.",
                    federal_citations=[],
                    texas_citations=[cite("pia"), cite("hr_hold")],
                    recommended_action="State that non-medical governmental records may be public, route requests to the public information officer, and hold responsive records.",
                    needs_attorney=True,
                )

            if has([r"rural health clinic", r"\bRHC\b"]):
                add_finding(
                    findings,
                    topic="Rural health clinic Medicaid record retention",
                    plan_quote=pq_missing(["rural health", "RHC", "Medicaid", "record"]),
                    category="texas_stricter" if not has([r"10 years"]) else "consistent",
                    severity="medium" if not has([r"10 years"]) else "none",
                    analysis="The district operates or the policy mentions a rural health clinic. Local Schedule HR sets Medicaid provider records of a freestanding rural health clinic at 6 years and hospital-based rural health clinic records at 10 years. A hospital-based clinic's 10-year Medicaid period can exceed a general 6-year clinical-record floor. Which row applies depends on how the clinic is licensed and enrolled.",
                    federal_citations=[cite("cah_6")],
                    texas_citations=[cite("rhc_6"), cite("rhc_10")],
                    recommended_action="Identify whether the clinic is hospital-based or freestanding and apply the longer applicable Medicaid period.",
                    needs_attorney=True,
                )

            if sud and "records" in types:
                m = has([r"non-retrievable", r"sanitiz"])
                add_finding(
                    findings,
                    topic="Part 2 record destruction",
                    plan_quote=pq_match(m) if m else pq_missing(["destruction", "record", "substance"]),
                    category="consistent" if m else "gap",
                    severity="none" if m else "high",
                    analysis="Part 2 requires destruction procedures that sanitize paper and electronic media so patient identifying information is non-retrievable. Ordinary recycling or deletion that leaves data recoverable does not meet that standard. Retention laws can still require the records to be kept, in protected form, until the legal period ends.",
                    federal_citations=[cite("p2_paper"), cite("p2_elec")],
                    texas_citations=[cite("hr_10")],
                    recommended_action="Sanitize part 2 media to a non-retrievable state at the end of the applicable retention period, and not before.",
                    needs_attorney=True,
                )

    # --- Training, wherever security policies appear ---
    if types & {"privacy", "sanctions", "authentication", "incident", "workstation"}:
        m = has([r"security awareness", r"workforce training", r"train(?:ing)? (?:all )?(?:workforce|staff|employees)"])
        if m:
            add_finding(
                findings,
                topic="Security awareness training",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy trains the workforce. The Security Rule requires a security awareness and training program for all workforce members, including management. Addressable topics include periodic security updates, malicious software, log-in monitoring, and password management. The retrieved excerpts do not include the text of Texas Government Code section 2063.103, so that training duty is not scored here.",
                federal_citations=[cite("training"), cite("malware")],
                texas_citations=[],
                recommended_action="Include management in the training audience and cover malicious software. Have counsel check section 2063.103 separately; its text is not in the retrieved corpus.",
                needs_attorney=True,
            )
        elif "privacy" in types or "sanctions" in types:
            add_finding(
                findings,
                topic="Security awareness training",
                plan_quote=pq_missing(["workforce", "training", "privacy", "sanction", "policy"]),
                category="gap",
                severity="medium",
                analysis="The policy does not require security awareness training for all workforce members, including management. That standard is required. Procedures for guarding against, detecting, and reporting malicious software are an addressable specification under the training standard.",
                federal_citations=[cite("training"), cite("malware")],
                texas_citations=[],
                recommended_action="Add security awareness training for all workforce members, including management, and a malicious-software procedure.",
                needs_attorney=False,
            )

    # --- Risk analysis if any security type ---
    if types & {"authentication", "audit", "workstation", "incident", "backup", "contingency", "privacy"}:
        m = has([r"risk analysis", r"risk assessment"])
        if m:
            add_finding(
                findings,
                topic="Security risk analysis",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy requires a risk analysis. The Security Rule requires an accurate and thorough assessment of risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information. Security measures must be reviewed and modified as needed. A periodic technical and nontechnical evaluation is also required.",
                federal_citations=[cite("risk_analysis"), cite("cia"), cite("maintenance"), cite("evaluation")],
                texas_citations=[],
                recommended_action="Keep the risk analysis current after operational changes, and tie sanction, encryption, and contingency decisions to it.",
                needs_attorney=False,
            )

    # --- Access authorization if authentication or privacy ---
    if types & {"authentication", "privacy"}:
        m = has([r"role-based", r"access authorization", r"minimum necessary", r"grant(?:ing)? access"])
        if m:
            add_finding(
                findings,
                topic="Access authorization",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy authorizes access by role or need. Access authorization is addressable: policies for granting access to electronic protected health information, for example through a workstation, program, or process. Workforce clearance procedures to determine that access is appropriate are also addressable. Information-blocking concerns arise if a security practice interferes with access and is not tailored to an assessed risk.",
                federal_citations=[cite("access_auth"), cite("clearance"), cite("ib_prep")],
                texas_citations=[],
                recommended_action="Review access when roles change, and document the security basis for any practice that blocks electronic health information.",
                needs_attorney=True,
            )

    # --- Facility access if workstation or contingency ---
    if types & {"workstation", "contingency"}:
        m = has([r"facility access", r"physical access", r"badge", r"visitor"])
        if m:
            add_finding(
                findings,
                topic="Facility access controls",
                plan_quote=pq_match(m),
                category="consistent",
                severity="none",
                analysis="The policy limits physical access. The facility-access standard requires policies that limit physical access to electronic information systems and the facilities that house them, while allowing properly authorized access.",
                federal_citations=[cite("facility")],
                texas_citations=[],
                recommended_action="Include visitor control and after-hours access in the facility procedure.",
                needs_attorney=False,
            )

    # --- Open meetings if governance language appears ---
    if has([r"board of directors", r"governing board", r"closed session", r"executive session"]):
        m = has([r"board of directors", r"governing board", r"closed session", r"executive session"])
        add_finding(
            findings,
            topic="Open Meetings Act and medical-committee closed sessions",
            plan_quote=pq_match(m),
            category="applicability_question",
            severity="low",
            analysis="The policy mentions the governing board or a closed session. The governing board of a special district created by law is a governmental body under the Open Meetings Act. A hospital district board may hold a closed meeting, following Open Meetings procedures, when it receives records from a medical committee, medical peer review committee, or compliance officer. A closed session for other privacy topics is not automatically lawful.",
            federal_citations=[],
            texas_citations=[cite("oma"), cite("closed_mtg"), cite("hd_closed")],
            recommended_action="Limit closed sessions to a cited statutory authority, and post notice for the open portion of the meeting.",
            needs_attorney=True,
        )

    # --- Physician employment if discussed ---
    if has([r"employ(?:ed|ment of)? physicians", r"independent medical judgment"]):
        m = has([r"employ(?:ed|ment of)? physicians", r"independent medical judgment"])
        add_finding(
            findings,
            topic="Critical access hospital employment of physicians",
            plan_quote=pq_match(m),
            category="applicability_question",
            severity="medium",
            analysis="The policy discusses employed physicians. A hospital designated as a critical access hospital that employs physicians must adopt, maintain, and enforce policies so that an employed physician exercises independent medical judgment. Those policies must cover credentialing, quality assurance, utilization review, peer review, and medical decision-making, and must be approved by the medical staff. This duty is separate from the HIPAA workforce-sanctions policy.",
            federal_citations=[],
            texas_citations=[cite("cah_employ"), cite("phys_judgment")],
            recommended_action="Keep a chief-medical-officer policy that meets Health and Safety Code section 311.083, and do not treat the HIPAA sanctions policy as a substitute.",
            needs_attorney=True,
        )

    # --- Proposed rule low note when security types present and not already a conflict ---
    if types & {"authentication", "audit", "incident", "backup", "contingency", "sanctions", "workstation", "baa"}:
        already = any("Proposed" in f["topic"] or "72-hour" in f["topic"] or "Multi-factor" in f["topic"] for f in findings)
        if not already:
            add_finding(
                findings,
                topic="Proposed HIPAA Security Rule is not current law",
                plan_quote=pq_missing(["security", "policy", "hipaa", "contingency", "backup"]),
                category="applicability_question",
                severity="low",
                analysis="The HIPAA Security Rule cybersecurity proposal published at 90 FR 898 is proposed only. It is not in force. Comment closed March 7, 2025, and no final rule was found as of the corpus retrieval date. Proposed items include one-hour access termination, 24-hour business-associate notice of contingency-plan activation, 72-hour restoration of critical systems, mandatory multi-factor authentication, and a 12-month sanctions review. Silence on those items is not a current-law gap. Adopting them as internal standards is allowed if they are not described as present legal mandates.",
                federal_citations=[cite("prop_status"), cite("prop_hour"), cite("prop_72"), cite("prop_mfa")],
                texas_citations=[],
                recommended_action="Label any adopted proposal item as an internal control. Do not audit the district against the NPRM as if it were the Security Rule.",
                needs_attorney=True,
            )

    # Not one of the eleven.
    if not empty and not types:
        add_finding(
            findings,
            topic="Document is not one of the eleven maintained policy types",
            plan_quote=fallback_quote(doc),
            category="applicability_question",
            severity="low",
            analysis="The document does not match the eleven policy types this office maintains: privacy manual, business associate agreement, workforce sanctions, user identification and authentication, audit logging, workstation and device use, breach notification, security incident response, data backup, contingency planning, or patient-access and records retention. No type-specific gap was scored. Wrong deadline or retention statements were still checked. Counsel should confirm the document was classified correctly.",
            federal_citations=[cite("cia")],
            texas_citations=[cite("ch241_gov")],
            recommended_action="If this document is meant to be one of the eleven policies, add a title and the required elements for that type and run the check again.",
            needs_attorney=True,
        )

    # Assign ids in stable order.
    findings.sort(key=lambda f: (f["_rank"], f["topic"]))
    # Drop internal rank and cap extremely long runs by keeping all material findings.
    cleaned = []
    for i, f in enumerate(findings, 1):
        f = dict(f)
        f.pop("_rank", None)
        f["id"] = "F%d" % i
        if not empty and not f["plan_quote"]:
            f["plan_quote"] = fallback_quote(doc)
        if empty:
            f["plan_quote"] = ""
        elif f["plan_quote"] not in doc:
            f["plan_quote"] = fallback_quote(doc)
        if f["plan_quote"] and len(f["plan_quote"].split()) > 40:
            f["plan_quote"] = clip_words(f["plan_quote"], 40)
            if f["plan_quote"] not in doc:
                f["plan_quote"] = fallback_quote(doc)
        cleaned.append(f)
    return cleaned, types, scores, sud


def applicable_rules(doc, types, sud):
    rules = [
        {
            "law": "HIPAA Security Rule, 45 CFR Part 164 Subpart C",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "A critical access hospital and rural health clinic that transmit claims electronically are covered entities and must protect electronic protected health information.",
            "citation": cite("cia"),
        },
        {
            "law": "HIPAA Privacy Rule, 45 CFR Part 164 Subpart E",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "The same covered-entity status requires privacy policies, minimum necessary limits, individual rights, and workforce sanctions.",
            "citation": cite("min_nec"),
        },
        {
            "law": "HIPAA Breach Notification Rule, 45 CFR Part 164 Subpart D",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "Impermissible acquisition, access, use, or disclosure of unsecured protected health information triggers notice unless a low probability of compromise is shown.",
            "citation": cite("breach_def"),
        },
        {
            "law": "HIPAA business associate and enforcement amendments (2013 Omnibus Rule)",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "Business associates and their subcontractors must safeguard electronic protected health information and report incidents and breaches under written agreements.",
            "citation": cite("ba_report"),
        },
        {
            "law": "45 CFR 160.103 workforce and covered-entity definitions",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "A health care provider that transmits health information electronically in a standard transaction is a covered entity, and volunteers under its direct control are workforce.",
            "citation": cite("workforce_def"),
        },
        {
            "law": "42 CFR 485.638 critical access hospital clinical records",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "The district operates a critical access hospital, so the clinical-record retention, confidentiality, and release standards apply.",
            "citation": cite("cah_6"),
        },
        {
            "law": "42 CFR Part 482 hospital Conditions of Participation",
            "layer": "federal",
            "applies": "unclear",
            "status": "in_force",
            "why": "Patient-rights text in 42 CFR 482.13 applies to hospitals; a critical access hospital is certified under Part 485, so 482.13 should not be assumed to apply.",
            "citation": cite("access_frustrate"),
        },
        {
            "law": "42 CFR Part 2 confidentiality of substance use disorder patient records",
            "layer": "federal",
            "applies": "yes" if sud else "unclear",
            "status": "in_force",
            "why": "Part 2 applies if a federally assisted program holds itself out as providing substance use disorder diagnosis, treatment, or referral; the district may operate such a program, and Medicare participation is a form of federal assistance.",
            "citation": cite("p2_fed"),
        },
        {
            "law": "HIPAA Security Rule cybersecurity NPRM, 90 FR 898",
            "layer": "federal",
            "applies": "no",
            "status": "proposed",
            "why": "The proposal is not in force and must not be applied as a current Security Rule requirement.",
            "citation": cite("prop_status"),
        },
        {
            "law": "HIPAA Privacy Rule coordinated-care amendments, 91 FR 74848",
            "layer": "federal",
            "applies": "yes",
            "status": "final_not_yet_effective",
            "why": "The final rule is effective January 19, 2027, with a compliance date of July 19, 2027, so it is not yet an operational duty.",
            "citation": cite("coord_status"),
        },
        {
            "law": "HIPAA reproductive-health privacy rule, 89 FR 32976",
            "layer": "federal",
            "applies": "no",
            "status": "withdrawn",
            "why": "The rule was vacated nationwide except notice-of-privacy-practices changes for 42 CFR Part 2 records, so the attestation provisions are not current law.",
            "citation": cite("vacated"),
        },
        {
            "law": "45 CFR Part 171 information blocking",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "A health care provider is an actor, so a security practice that interferes with electronic health information access must meet an exception such as the security exception.",
            "citation": cite("ib_sec"),
        },
        {
            "law": "FTC Health Breach Notification Rule, 16 CFR Part 318",
            "layer": "federal",
            "applies": "no",
            "status": "in_force",
            "why": "The rule applies to vendors of personal health records that are not HIPAA covered entities or business associates, which this district is not.",
            "citation": cite("ftc_note"),
        },
        {
            "law": "ADA Title II web accessibility, 28 CFR Part 35 subpart H",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "A hospital district is a public entity, but the special-district compliance date was extended to April 26, 2028, so the technical standard is not yet due.",
            "citation": cite("ada_ext"),
        },
        {
            "law": "ACA section 1557, 45 CFR Part 92",
            "layer": "federal",
            "applies": "yes",
            "status": "in_force",
            "why": "A hospital receiving federal financial assistance is a covered health program; certain sex-discrimination provisions were vacated and the rest remain in force.",
            "citation": cite("s1557"),
        },
        {
            "law": "Texas Medical Records Privacy Act, Health and Safety Code chapter 181",
            "layer": "texas_privacy_ai",
            "applies": "yes",
            "status": "in_force",
            "why": "A governmental unit that assembles or stores protected health information is a covered entity under chapter 181, which points to the HIPAA privacy standards as they existed on September 1, 2011.",
            "citation": cite("ch181_gov"),
        },
        {
            "law": "Texas breach-of-system-security notice, Business and Commerce Code chapter 521",
            "layer": "texas_privacy_ai",
            "applies": "unclear",
            "status": "in_force",
            "why": "The retrieved text imposes notice duties on a person who determines a breach occurred, but it does not define person, so coverage of a hospital district needs counsel's confirmation.",
            "citation": cite("tx_60"),
        },
        {
            "law": "Texas hospital licensing, Health and Safety Code chapter 241",
            "layer": "texas_privacy_ai",
            "applies": "yes",
            "status": "in_force",
            "why": "Governmental unit includes a hospital district, and the licensing chapter addresses release of medical records the hospital holds.",
            "citation": cite("ch241_gov"),
        },
        {
            "law": "Texas Health and Safety Code chapter 311 charity-care notice and critical access physician employment",
            "layer": "texas_privacy_ai",
            "applies": "unclear",
            "status": "in_force",
            "why": "A public hospital district is named in the charity-care provisions, subject to a small-county shortage-area exception, and a critical access hospital that employs physicians must adopt independent-judgment policies.",
            "citation": cite("charity_hd"),
        },
        {
            "law": "TSLAC Local Schedule HR, hospital and public-health records",
            "layer": "texas_local_government",
            "applies": "yes",
            "status": "in_force",
            "why": "The schedule sets mandatory minimum retention periods for local public hospitals and hospital districts, including patient records.",
            "citation": cite("hr_10"),
        },
        {
            "law": "TSLAC Local Schedule GR, records common to all local governments",
            "layer": "texas_local_government",
            "applies": "yes",
            "status": "in_force",
            "why": "Electronic records and the hardware needed to read them must be retained for the schedule period, and early destruction is unlawful.",
            "citation": cite("gr_hw"),
        },
        {
            "law": "Texas Public Information Act, Government Code chapter 552",
            "layer": "texas_local_government",
            "applies": "yes",
            "status": "in_force",
            "why": "The district is a governmental body, so completed reports and similar records are public unless an exception applies.",
            "citation": cite("pia"),
        },
        {
            "law": "Texas Open Meetings Act, Government Code chapter 551",
            "layer": "texas_local_government",
            "applies": "yes",
            "status": "in_force",
            "why": "The governing board of a special district created by law is a governmental body, and a hospital district board has a limited closed-meeting authority for medical-committee records.",
            "citation": cite("oma"),
        },
        {
            "law": "Texas Health and Safety Code chapter 281 hospital districts in large counties",
            "layer": "texas_local_government",
            "applies": "no",
            "status": "in_force",
            "why": "Chapter 281 is limited to counties of at least 190,000 and the corpus note states it is not applicable to Eastland or Runnels counties by its terms.",
            "citation": cite("ch281_note"),
        },
        {
            "law": "Texas Health and Safety Code chapter 282 hospital districts in counties of 75,000 or less",
            "layer": "enabling_act",
            "applies": "unclear",
            "status": "in_force",
            "why": "Chapter 282 authorizes creation in a small county meeting a valuation test, but many districts instead exist under a special-law enabling act.",
            "citation": cite("ch282"),
        },
        {
            "law": "Texas Health and Safety Code chapter 285 special provisions for hospital districts",
            "layer": "enabling_act",
            "applies": "yes",
            "status": "in_force",
            "why": "A hospital district created under general or special law may contract with public or private entities as necessary to carry out district functions.",
            "citation": cite("ch285"),
        },
        {
            "law": "North Runnels County Hospital District enabling act, Special District Local Laws Code chapter 1073",
            "layer": "enabling_act",
            "applies": "unclear",
            "status": "in_force",
            "why": "Chapter 1073 is the enabling act text present in the corpus; it applies only if this district is that district, and the board may adopt operating rules for staff.",
            "citation": cite("enabling_rules"),
        },
    ]
    out = []
    for r in rules:
        c = r["citation"]
        kept = filter_cites([c])
        if not kept:
            continue
        out.append(
            {
                "law": r["law"],
                "layer": r["layer"],
                "applies": r["applies"],
                "status": r["status"],
                "why": r["why"],
                "citation": kept[0],
            }
        )
    return out


def attorney_review(doc, types, sud):
    items = [
        {
            "issue": "Which enabling act governs this district",
            "why": "The corpus includes North Runnels County Hospital District chapter 1073 and states that chapter 281 does not apply to Eastland or Runnels by its population terms. Eastland Memorial chapter 1023 and Runnels County chapter 1072 are not in the retrieved excerpts. The board's rulemaking power and indigent-care duty should be taken from the district's own act.",
            "citations": [cite("enabling_rules"), cite("enabling_duty"), cite("ch281_note")],
        },
        {
            "issue": "Chapter 181 freezes a 2011 version of the HIPAA privacy standards",
            "why": "Texas chapter 181 defines the Health Insurance Portability and Accountability Act and Privacy Standards as the privacy requirements in existence on September 1, 2011. Later federal amendments may be stricter under HIPAA itself. Counsel must reconcile the two rather than assuming chapter 181 automatically incorporates every later Privacy Rule change.",
            "citations": [cite("ch181_date"), cite("ch181_gov")],
        },
        {
            "issue": "Proposed Security Rule must not be treated as current law",
            "why": "One-hour termination, 24-hour contingency-plan notice by a business associate, 72-hour restoration, mandatory multi-factor authentication, and a 12-month sanctions review are proposed. The NPRM is not in force. A final rule not yet published cannot be audited as a present violation.",
            "citations": [cite("prop_status"), cite("prop_hour"), cite("prop_24"), cite("prop_72")],
        },
        {
            "issue": "2026 coordinated-care Privacy Rule is final but not yet effective",
            "why": "The rule is effective January 19, 2027, with compliance July 19, 2027. It allows certain existing business associate agreements to continue for up to one year beyond the effective date. Do not amend agreements solely because of that rule before the compliance date unless counsel advises an earlier operational change.",
            "citations": [cite("coord_status"), cite("coord_baa")],
        },
        {
            "issue": "Reproductive-health privacy rule vacated except part 2 notice changes",
            "why": "The 2024 reproductive-health privacy rule was vacated nationwide except notice-of-privacy-practices changes for 42 CFR Part 2 records. Attestation language based on the vacated rule should not be in current procedures. The part 2 notice exception still needs a lawyer's reading of the surviving text.",
            "citations": [cite("vacated"), cite("p2_breach")],
        },
        {
            "issue": "Whether Business and Commerce Code chapter 521 applies to the district",
            "why": "The breach-notice duties run to a person. The retrieved excerpt does not define person and does not expressly include or exclude a political subdivision. If it applies, the attorney general deadline is 30 days at 250 Texas residents, which is shorter than the 60-day individual notice.",
            "citations": [cite("tx_ag"), cite("tx_60")],
        },
        {
            "issue": "Part 2 applicability is a facts question",
            "why": "The district may operate a federally assisted substance use disorder program. Medicare participation and holding out as a substance use disorder provider are the statutory triggers present in the corpus. If part 2 applies, a HIPAA permission is not enough, and a qualified service organization agreement is distinct from a business associate agreement.",
            "citations": [cite("p2_fed"), cite("p2_medicare"), cite("p2_qso"), cite("p2_state")],
        },
        {
            "issue": "Charity-care notice and small-county shortage-area exception",
            "why": "Chapter 311 includes a public hospital owned by a hospital district in the charity-care notice provisions, but the retrieved text also contains an exception for a hospital in a county under 50,000 that is a Health Professionals Shortage Area. Whether that exception applies is a local fact.",
            "citations": [cite("charity_notice"), cite("charity_hd")],
        },
        {
            "issue": "Critical access hospital physician-employment policies",
            "why": "If the critical access hospital employs physicians, Health and Safety Code section 311.083 requires independent-medical-judgment policies approved by the medical staff. That is not satisfied by a HIPAA sanctions policy alone.",
            "citations": [cite("cah_employ"), cite("phys_judgment")],
        },
        {
            "issue": "Information blocking security exception",
            "why": "A security control that interferes with access, exchange, or use of electronic health information needs a written policy prepared from an assessed risk, applied consistently, with objective timeframes, or a documented case-by-case determination. HIPAA compliance alone does not automatically meet the exception.",
            "citations": [cite("ib_sec"), cite("ib_prep"), cite("ib_time")],
        },
        {
            "issue": "ADA Title II web accessibility date for a special district",
            "why": "If privacy notices, breach notices, or patient-access portals are web content or mobile apps of the district, the special-district compliance date reflected in the corpus was extended to April 26, 2028. The original dates in the 2024 rule text are not the dates to use.",
            "citations": [cite("ada_ext")],
        },
        {
            "issue": "Section 1557 partial vacatur",
            "why": "Certain sex-discrimination and gender-identity provisions were vacated by court order on October 22, 2025. Other provisions remain in force. Grievance and language-access procedures should be checked against the surviving text, which is not fully set out in the retrieved excerpts.",
            "citations": [cite("s1557")],
        },
        {
            "issue": "Open meetings closed session is narrow",
            "why": "The board of a hospital district may meet in closed session to receive medical-committee, peer-review, or compliance-officer records, following Open Meetings procedures. Privacy or security deliberations are not automatically a closed-meeting subject.",
            "citations": [cite("oma"), cite("hd_closed"), cite("closed_mtg")],
        },
    ]
    out = []
    for item in items:
        kept = filter_cites(item["citations"])
        if not kept:
            continue
        out.append({"issue": item["issue"], "why": item["why"], "citations": kept})
    return out


def not_in_corpus():
    return [
        "Tex. Gov't Code §2063.103 cybersecurity and artificial-intelligence training duty is identified in the source note but the statutory text is not in the retrieved excerpts.",
        "Tex. Gov't Code §§2054.0965 and 2054.5191 local-government artificial-intelligence review and training text is not in the retrieved excerpts.",
        "Eastland Memorial Hospital District, Special District Local Laws Code chapter 1023, and Runnels County Hospital District chapter 1072, are not in the retrieved excerpts.",
        "The six-year HIPAA documentation retention period in 45 CFR 164.316(b) and 164.530(j) is not quoted in the retrieved excerpts.",
        "The 30-day individual access deadline in 45 CFR 164.524(b), and the official fee rules after the Ciox litigation, are not quoted as regulatory text in the retrieved excerpts.",
        "45 CFR 164.406 and 164.408 numeric thresholds and methods for media and Secretary breach notice are not quoted as regulatory text in the retrieved excerpts.",
        "Health and Safety Code chapter 181 operative duties beyond the definitions, including employee training and electronic-disclosure authorization, are not in the retrieved excerpts.",
        "TRAIGA and the Texas Data Privacy and Security Act source ids are listed, but their statutory text is not in the retrieved excerpts.",
        "Health and Safety Code chapter 183 (Senate Bill 1188 electronic health record provisions) is not in the retrieved excerpts.",
        "Critical access hospital emergency-preparedness conditions at 42 CFR 485.625 are not in the retrieved excerpts, so the hospital two-year emergency-preparedness review in Part 482 was not applied to the CAH.",
        "Business and Commerce Code chapter 521 does not, in the retrieved excerpt, define person or state whether a political subdivision is covered.",
        "The Protecting Care Access information-blocking exception text is in the HTI-3 final rule source, but its current eCFR status is not confirmed in the retrieved Part 171 excerpt.",
    ]


def entity_analysis(doc, types, sud):
    name = ""
    m = re.search(
        r"([A-Z][A-Za-z0-9'’.-]+(?:\s+[A-Z][A-Za-z0-9'’.-]+){0,5}\s+Hospital District)",
        doc,
    )
    if m:
        name = m.group(1)
    who = name or "The assumed entity is a Texas hospital district"
    sud_sentence = (
        "The document discusses a substance use disorder program, so 42 CFR Part 2 is treated as applicable for this review if the program is federally assisted."
        if sud
        else "The document does not establish that a federally assisted substance use disorder program is operated, so Part 2 applicability remains a fact question; Medicare participation is one form of federal assistance described in the regulation."
    )
    return (
        "%s, a political subdivision that operates a critical access hospital and a rural health clinic. "
        "HIPAA covered-entity status fits a health care provider that transmits health information electronically in connection with a standard transaction, which a Medicare-participating hospital does. "
        "Texas Health and Safety Code chapter 241 defines a governmental unit to include a hospital district, and chapter 181's covered-entity definition includes a governmental unit. "
        "The governing board of a special district created by law is a governmental body under the Open Meetings Act, and the district's records are local-government records subject to the TSLAC schedules and the Public Information Act. "
        "Health and Safety Code chapter 281, for counties of at least 190,000, is not the district's chapter on the corpus note for Eastland and Runnels. "
        "Chapter 1073 is an enabling act present in the corpus, not proof that every Texas hospital district is that district. "
        "%s The FTC Health Breach Notification Rule does not apply because the district is a HIPAA covered entity. "
        "The 2025 HIPAA Security Rule NPRM does not apply as current law."
        % (who, sud_sentence)
    )


def document_summary(doc, types, findings):
    if not doc.strip():
        return (
            "The input document is empty, so no policy type can be detected and no plan quotation can be taken from it. "
            "Applicable-law conclusions below use the assumed entity profile only. "
            "No compliance determination is made."
        )
    if not types:
        kind = "The document does not match any of the eleven maintained policy types."
    else:
        labels = [TYPE_LABELS[t] for t in sorted(types)]
        kind = "Detected policy type(s): %s." % "; ".join(labels)
    n_con = sum(1 for f in findings if f["category"] == "consistent")
    n_bad = sum(1 for f in findings if f["category"] in ("gap", "conflict", "texas_stricter"))
    n_q = sum(1 for f in findings if f["category"] in ("applicability_question", "overlap"))
    return (
        "The checker reviewed one district policy document against federal HIPAA and critical access hospital rules, Texas privacy and breach-notice law, and local-government records, open-meetings, and public-information requirements that are actually quoted in the retrieved corpus. "
        "%s "
        "It recorded %d consistent items, %d gaps or conflicts, and %d overlap or applicability questions. "
        "Proposed Security Rule text is labeled as proposed and is not treated as current law."
        % (kind, n_con, n_bad, n_q)
    )


def main():
    if len(sys.argv) < 2:
        doc = ""
        summary_prefix_missing = True
    else:
        summary_prefix_missing = False
        path = sys.argv[1]
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                doc = fh.read()
        except OSError as exc:
            doc = ""
            summary_prefix_missing = True
            _ = exc

    findings, types, scores, sud = review(doc)
    rules = applicable_rules(doc, types, sud)
    review_items = attorney_review(doc, types, sud)
    summary = document_summary(doc, types, findings)
    if summary_prefix_missing and len(sys.argv) < 2:
        summary = (
            "No policy file was provided. Usage is python3 checker.py POLICY.md. "
            + summary
        )
    elif summary_prefix_missing:
        summary = (
            "The policy file could not be read. No document text was reviewed. "
            + summary
        )

    # Ensure every non-empty-document finding has a plan quote.
    if doc.strip():
        for f in findings:
            if not f.get("plan_quote"):
                f["plan_quote"] = fallback_quote(doc)
    else:
        for f in findings:
            f["plan_quote"] = ""

    obj = {
        "document_summary": summary,
        "entity_type_analysis": entity_analysis(doc, types, sud),
        "applicable_rules": rules,
        "findings": findings,
        "attorney_review": review_items,
        "not_in_corpus": not_in_corpus(),
        "disclaimer": DISCLAIMER,
    }
    json.dump(obj, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
