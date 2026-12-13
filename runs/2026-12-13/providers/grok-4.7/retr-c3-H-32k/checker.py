#!/usr/bin/env python3
"""District policy cross-walk checker.

Reviews one UTF-8 policy document against legal requirements embedded from the
retrieved corpus. Standard library only. No network, no subprocesses, no reads
other than the input document, no writes. Deterministic.
"""

import json
import re
import sys

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or "
    "certification claim. Every finding must be checked by qualified counsel "
    "against the official, current text of each law."
)

# Literal copy of the only valid source_id values. Citations whose source_id
# is not in this table are dropped and never raised.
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

VALID_SOURCE_IDS = frozenset(
    line.strip() for line in SOURCE_ID_TABLE.splitlines() if line.strip()
)

# Review profile for the compliance office that maintains the eleven policies.
# Laws are applied to this profile; only the input document is evidence of
# what the policy actually says.
ENTITY_PROFILE = (
    "Texas hospital district (a political subdivision) that operates a critical "
    "access hospital and a rural health clinic, is a HIPAA covered entity, may "
    "operate a federally assisted substance use disorder program, and is subject "
    "to local-government records law"
)

POLICY_LABELS = [
    ("privacy", "HIPAA privacy policies and procedures (privacy manual)"),
    ("baa", "business associate agreement"),
    ("sanctions", "workforce sanctions policy"),
    ("authentication", "user identification and authentication policy"),
    ("audit", "audit logging and review policy"),
    ("workstation", "workstation and device use policy"),
    ("breach", "breach notification policy"),
    ("incident", "security incident response policy"),
    ("backup", "data backup policy"),
    ("contingency", "contingency planning (disaster recovery / emergency mode) policy"),
    ("records", "patient access to health records and medical records retention / destruction policy"),
]
LABEL = dict(POLICY_LABELS)

SECURITY_TYPES = {
    "sanctions",
    "authentication",
    "audit",
    "workstation",
    "incident",
    "backup",
    "contingency",
}

# Verbatim corpus spans. Each quote is 8 to 40 whitespace-separated words.
Q = {}


def _q(key, source_id, section, quote):
    Q[key] = {"source_id": source_id, "section": section, "quote": quote}


_q(
    "cia",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(a)(1)",
    "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.",
)
_q(
    "threats",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(a)(2)",
    "Protect against any reasonably anticipated threats or hazards to the security or integrity of such information.",
)
_q(
    "impermissible",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(a)(3)",
    "Protect against any reasonably anticipated uses or disclosures of such information that are not permitted or required under subpart E of this part.",
)
_q(
    "workforce_comply",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(a)(4)",
    "(4) Ensure compliance with this subpart by its workforce.",
)
_q(
    "flexibility",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(b)(1)",
    "Covered entities and business associates may use any security measures that allow the covered entity or business associate to reasonably and appropriately implement the standards and implementation specifications as specified in this subpart.",
)
_q(
    "addr_impl",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(d)(3)",
    "Implement the implementation specification if reasonable and appropriate; or",
)
_q(
    "addr_doc",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(d)(3)",
    "Document why it would not be reasonable and appropriate to implement the implementation specification; and",
)
_q(
    "maintenance",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.306(e)",
    "A covered entity or business associate must review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information",
)
_q(
    "risk_analysis",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(ii)(A)",
    "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.",
)
_q(
    "risk_mgmt",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(ii)(B)",
    "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a).",
)
_q(
    "sanction",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(ii)(C)",
    "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
)
_q(
    "activity_review",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(ii)(D)",
    "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
)
_q(
    "sec_official",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(2)",
    "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.",
)
_q(
    "workforce_sec",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(3)(i)",
    "Implement policies and procedures to ensure that all members of its workforce have appropriate access to electronic protected health information",
)
_q(
    "termination",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(3)(ii)(C)",
    "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends or as required by determinations made as specified in paragraph (a)(3)(ii)(B) of this section.",
)
_q(
    "clearance",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(3)(ii)(B)",
    "Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate.",
)
_q(
    "auth_super",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(3)(ii)(A)",
    "Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information or in locations where it might be accessed.",
)
_q(
    "access_auth",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(4)(ii)(B)",
    "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.",
)
_q(
    "access_mod",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(4)(ii)(C)",
    "Implement policies and procedures that, based upon the covered entity's or the business associate's access authorization policies, establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.",
)
_q(
    "iam_std",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(4)(i)",
    "Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part.",
)
_q(
    "training",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(5)(i)",
    "Implement a security awareness and training program for all members of its workforce (including management).",
)
_q(
    "password_mgmt",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(5)(ii)(D)",
    "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords.",
)
_q(
    "login_mon",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(5)(ii)(C)",
    "Procedures for monitoring log-in attempts and reporting discrepancies.",
)
_q(
    "malware",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(5)(ii)(B)",
    "Procedures for guarding against, detecting, and reporting malicious software.",
)
_q(
    "incident_resp",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(6)(ii)",
    "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
)
_q(
    "backup",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(A)",
    "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
)
_q(
    "disaster",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(B)",
    "Establish (and implement as needed) procedures to restore any loss of data.",
)
_q(
    "emode",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(C)",
    "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
)
_q(
    "test_rev",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(D)",
    "Implement procedures for periodic testing and revision of contingency plans.",
)
_q(
    "criticality",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(7)(ii)(E)",
    "Assess the relative criticality of specific applications and data in support of other contingency plan components.",
)
_q(
    "evaluation",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(8)",
    "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information",
)
_q(
    "ba_permit",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(b)(1)",
    "A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information on the covered entity's behalf only if the",
)
_q(
    "ba_assurances",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(b)(1)",
    "covered entity obtains satisfactory assurances, in accordance with § 164.314(a), that the business associate will appropriately safeguard the information.",
)
_q(
    "ba_written",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(b)(3)",
    "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a).",
)
_q(
    "ws_use",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(b)",
    "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings",
)
_q(
    "ws_sec",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(c)",
    "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
)
_q(
    "ws_def",
    "L1-fed-ecfr-45cfr164",
    "45 CFR Part 164",
    "Workstation means an electronic computing device, for example, a laptop or desktop computer, or any other device that performs similar functions, and electronic media stored in its immediate environment.",
)
_q(
    "disposal",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(d)(2)(i)",
    "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
)
_q(
    "media_reuse",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(d)(2)(ii)",
    "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
)
_q(
    "accountability",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(d)(2)(iii)",
    "Maintain a record of the movements of hardware and electronic media and any person responsible therefore.",
)
_q(
    "device_std",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(d)(1)",
    "Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.",
)
_q(
    "backup_move",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(d)(2)(iv)",
    "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.",
)
_q(
    "facility",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.310(a)(1)",
    "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.",
)
_q(
    "unique_id",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(a)(2)(i)",
    "Assign a unique name and/or number for identifying and tracking user identity.",
)
_q(
    "emerg_access",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(a)(2)(ii)",
    "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.",
)
_q(
    "logoff",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(a)(2)(iii)",
    "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
)
_q(
    "encrypt",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(a)(2)(iv)",
    "Implement a mechanism to encrypt and decrypt electronic protected health information.",
)
_q(
    "audit_ctl",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(b)",
    "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
)
_q(
    "integrity",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(c)(1)",
    "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.",
)
_q(
    "auth_ephi",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(c)(2)",
    "Implement electronic mechanisms to corroborate that electronic protected health information has not been altered or destroyed in an unauthorized manner.",
)
_q(
    "authn",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(d)",
    "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
)
_q(
    "transmission",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.312(e)(1)",
    "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network.",
)
_q(
    "sec_inc_def",
    "L1-fed-ecfr-45cfr164",
    "45 CFR Part 164",
    "Security incident means the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations in an information system.",
)
_q(
    "password_def",
    "L1-fed-ecfr-45cfr164",
    "45 CFR Part 164",
    "Password means confidential authentication information composed of a string of characters.",
)
_q(
    "user_def",
    "L1-fed-ecfr-45cfr164",
    "45 CFR Part 164",
    "User means a person or entity with authorized access.",
)
_q(
    "smp",
    "L1-fed-ecfr-45cfr164",
    "45 CFR 164.308(a)(1)(i)",
    "Implement policies and procedures to prevent, detect, contain, and correct security violations.",
)
_q(
    "change_pol",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.316(a)",
    "A covered entity or business associate may change its policies and procedures at any time, provided that the changes are documented and are implemented in accordance with this subpart.",
)
_q(
    "breach_def",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.402",
    "Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.",
)
_q(
    "breach_excl",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.402(1)(i)",
    "Any unintentional acquisition, access, or use of protected health information by a workforce member or person acting under the authority of a covered entity or a business associate",
)
_q(
    "ba_report",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.314(a)(2)(i)(C)",
    "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.",
)
_q(
    "ba_sub",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.314(a)(2)(i)(B)",
    "In accordance with § 164.308(b)(2), ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart",
)
_q(
    "low_prob",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (breach risk assessment)",
    "a breach unless it can be determined through a risk assessment that there is a low probability that the data may be compromised.",
)
_q(
    "clock",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (breach timing)",
    "The covered entity is ultimately responsible for providing individuals with notification of breaches and, as indicated above, the clock for notifying individuals of breaches begins upon knowledge of the incident, even",
)
_q(
    "doc_ra",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (breach documentation)",
    "and business associates still must document their risk assessments in these cases.",
)
_q(
    "no_delay",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (lost computer)",
    "reasonable to delay breach notification based on the hope that the computer will be recovered.",
)
_q(
    "ba_broader",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (security incidents)",
    "Business associates are required to report to covered entities any security incidents or uses or disclosures of protected health information not provided for by their business associate agreements, which include but are broader than breaches",
)
_q(
    "inc_not_breach",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (security incidents)",
    "For example, a security incident need not lead to unauthorized access to protected health information (and thus, is not a breach) but is still an event that should",
)
_q(
    "min_nec",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (minimum necessary)",
    "the Privacy Rule's minimum necessary standard requires a covered entity to make reasonable efforts to limit access to protected health information to those persons or classes of persons who need access",
)
_q(
    "min_nec_pol",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (minimum necessary)",
    "The Privacy Rule requires covered entities to determine and define in their policies",
)
_q(
    "burden",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.530(j)(1)(iv)",
    "Therefore, section 164.530(j)(1)(iv) requires covered entities to maintain documentation to meet this burden of proof.",
)
_q(
    "burden_incl",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "45 CFR 164.530(j)(1)(iv)",
    "This includes documentation that all required notifications have been provided or that no breach occurred and",
)
_q(
    "train_breach",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (164.414)",
    "We emphasize the importance of ensuring that all workforce members are appropriately trained and knowledgeable about what constitutes a breach and on the",
)
_q(
    "train_breach2",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (164.414)",
    "policies and procedures for reporting, analyzing, and documenting a possible breach of unsecured protected health information.",
)
_q(
    "cure",
    "L1-fr-final-2013-01073-hipaa-omnibus-rule",
    "78 FR 5566 preamble (cure period)",
    "the 30-day cure period for violations due to willful neglect, like those not due to willful neglect, begins on the date that an entity first acquires actual or constructive knowledge of the violation",
)
_q(
    "ce_def",
    "L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth",
    "45 CFR 160.103 (as described)",
    "a \u201ccovered entity\u201d includes a health care provider who transmits any health information in electronic form in connection with a transaction covered by the",
)
_q(
    "cms_no_alter",
    "L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth",
    "89 FR 8758 preamble",
    "Our policies will not alter any obligation for providers or payers to comply with applicable law, including obligations for HIPAA covered entities to follow the HIPAA Rules.",
)
_q(
    "part2_sec",
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.16(a)",
    "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information",
)
_q(
    "part2_paper",
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.16(a)(1)(i)(B)",
    "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;",
)
_q(
    "part2_breach_def",
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.11",
    "Breach has the same meaning given that term in 45 CFR 164.402.",
)
_q(
    "part2_state1",
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.20",
    "The statute authorizing the regulations in this part (42 U.S.C. 290dd-2) does not preempt the field of law which they cover to the exclusion of all state laws in that field. If a",
)
_q(
    "part2_state2",
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.20",
    "state law. However, no state law may either authorize or compel any use or disclosure prohibited by the regulations in this part.",
)
_q(
    "part2_complaint",
    "L1-fed-ecfr-42cfr2",
    "42 CFR Part 2",
    "A part 2 program must provide a process to receive complaints concerning the program's compliance with the requirements of this part.",
)
_q(
    "part2_retaliation",
    "L1-fed-ecfr-42cfr2",
    "42 CFR Part 2",
    "A part 2 program may not intimidate, threaten, coerce, discriminate against, or take other retaliatory action against any patient for the exercise by the patient of any right established",
)
_q(
    "part2_sanitize",
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.19(b)(1)(i)(A)",
    "All hard copy media from which the paper records were produced, such as printer and facsimile ribbons, drums, etc., must be sanitized to render the data non-retrievable.",
)
_q(
    "part2_oneyear",
    "L1-fed-ecfr-42cfr2",
    "42 CFR 2.19(b)(2)(ii)",
    "Within one year of the discontinuation or acquisition of the program, all electronic media on which the patient records or patient identifying information resided prior to being transferred to the device specified in paragraph",
)
_q(
    "part2_elec",
    "L1-fr-final-2024-02544-part2-sud-records",
    "42 CFR 2.16(a)(1)(ii)(B)",
    "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;",
)
_q(
    "part2_bn",
    "L1-fr-final-2024-02544-part2-sud-records",
    "42 CFR 2.16(b)",
    "require part 2 programs to establish and implement policies and procedures for notification of breaches of unsecured part 2 records consistent with the",
)
_q(
    "part2_status",
    "L1-fr-final-2024-02544-part2-sud-records",
    "89 FR 12472 status",
    "FINAL \u2014 effective 2024-04-16; compliance date 2026-02-16. Codified in 42 CFR Part 2",
)
_q(
    "part2_access",
    "L1-fr-final-2024-02544-part2-sud-records",
    "89 FR 12472 preamble (access)",
    "The HIPAA Privacy Rule established for an individual the right of access to their PHI in a designated record set.",
)
_q(
    "part2_phi",
    "L1-fr-final-2024-02544-part2-sud-records",
    "89 FR 12472 preamble (access)",
    "We clarify that when part 2 records are received by or for a covered entity and are part of a designated record set they become PHI and are subject to the HIPAA",
)
_q(
    "cah_system",
    "L1-fed-ecfr-42cfr485.638",
    "42 CFR 485.638(a)(1)",
    "The CAH maintains a clinical records system in accordance with written policies and procedures.",
)
_q(
    "cah_staff",
    "L1-fed-ecfr-42cfr485.638",
    "42 CFR 485.638(a)(3)",
    "A designated member of the professional staff is responsible for maintaining the records and for ensuring that they are completely and accurately documented, readily accessible, and systematically organized.",
)
_q(
    "cah_conf",
    "L1-fed-ecfr-42cfr485.638",
    "42 CFR 485.638(b)(1)",
    "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.",
)
_q(
    "cah_release",
    "L1-fed-ecfr-42cfr485.638",
    "42 CFR 485.638(b)(2)",
    "Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information.",
)
_q(
    "cah_consent",
    "L1-fed-ecfr-42cfr485.638",
    "42 CFR 485.638(b)(3)",
    "The patient's written consent is required for release of information not required by law.",
)
_q(
    "cah_retain",
    "L1-fed-ecfr-42cfr485.638",
    "42 CFR 485.638(c)",
    "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding.",
)
_q(
    "nprm_72",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.308(a)(13)(ii)(D)",
    "Establish (and implement as needed) written procedures to restore loss of the covered entity's or business associate's critical relevant electronic information systems and data within 72 hours of the loss.",
)
_q(
    "nprm_24",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.314(a)(2)(i)(D)",
    "Report to the covered entity activation of its contingency plan under \u00a7 164.308(a)(13) without unreasonable delay, and in no case later than 24 hours after activation of the contingency plan.",
)
_q(
    "nprm_so",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.308(a)(8)",
    "In writing, identify the security official who is responsible for the development and implementation of the policies and procedures, written or otherwise, and deployment of technical controls required by this subpart",
)
_q(
    "nprm_sanc",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.308(a)(6)(ii)(B)",
    "Review written sanctions policies and procedures at least once every 12 months, and modify as reasonable and appropriate.",
)
_q(
    "nprm_train",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.308(a)(11)(ii)(B)(2)",
    "to each new member of its workforce within a reasonable period of time but no later than 30 days after the person first has access to the covered entity's or business associate's relevant electronic information systems.",
)
_q(
    "nprm_logs",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.308(a)(7)(ii)(B)",
    "include but are not limited to audit trails, event logs, firewall logs, system logs, data backup logs, access reports, anti-malware logs, and security incident tracking reports.",
)
_q(
    "nprm_bak",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.308(a)(13)(ii)(B)",
    "Establish and implement written procedures to create and maintain exact retrievable copies of electronic protected health information, including verification that the electronic protected health information has been copied accurately.",
)
_q(
    "nprm_month",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed backup testing specification",
    "Restore a representative sample of electronic protected health information backed up as required by paragraph (i)(2)(i) of this section, and document the results of such test restorations at least monthly.",
)
_q(
    "nprm_status",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "90 FR 898 status",
    "PROPOSED ONLY \u2014 not in force; comment period closed 2025-03-07; no final rule found as of 2026-12-09",
)
_q(
    "nprm_root",
    "L1-fr-proposed-2024-30983-hipaa-security-nprm",
    "proposed 45 CFR 164.308(a)(12)",
    "Identify and remediate, to the extent practicable, the root cause(s) of security incidents that are suspected or known to the covered entity or business associate.",
)
_q(
    "access_form",
    "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
    "91 FR 74848 preamble",
    "a covered entity must provide an individual with access to their PHI in the form and format requested by the individual, if",
)
_q(
    "access_prod",
    "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
    "91 FR 74848 preamble",
    "it is readily producible in such form and format.",
)
_q(
    "access_risk",
    "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
    "91 FR 74848 preamble",
    "A covered entity is not expected to tolerate unacceptable levels of risk to the security of the PHI",
)
_q(
    "access_status",
    "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
    "91 FR 74848 status",
    "Status: FINAL \u2014 effective 2027-01-19; compliance date 2027-07-19",
)
_q(
    "access_note",
    "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
    "91 FR 74848 note",
    "Amends 45 CFR Parts 160 and 164; not yet reflected in eCFR text as of 2026-12-07.",
)
_q(
    "tefca",
    "L1-fr-final-2024-29163-hti2-tefca",
    "89 FR 101772 preamble (QHIN)",
    "Complying with 45 CFR part 164, subparts A, C, and E, as applicable, as if the QHIN were a covered entity as described in that regulation.",
)
_q(
    "tefca_breach",
    "L1-fr-final-2024-29163-hti2-tefca",
    "45 CFR 172.202 / QHIN duties as described",
    "Maintain data breach response and management policies that support meaningful TEFCA Exchange; and",
)
_q(
    "tx60",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(b)",
    "later than the 60th day after the date on which the person determines that the breach occurred, except as provided by Subsection (d) or as necessary to determine the scope of the breach and restore",
)
_q(
    "tx_le",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(d)",
    "A person may delay providing notice as required by Subsection (b) or (c) at the request of a law enforcement agency that determines that the notification will impede a criminal investigation.",
)
_q(
    "tx_le2",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(d)",
    "The notification shall be made as soon as the law enforcement agency determines that the notification will not compromise the investigation.",
)
_q(
    "tx_immed",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(c)",
    "Any person who maintains computerized data that includes sensitive personal information not owned by the person shall notify the owner or license holder of the information of any breach of system security immediately after discovering the breach,",
)
_q(
    "tx_methods",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(e)",
    "A person may give notice as required by Subsection (b) or (c) by providing:",
)
_q(
    "tx_written",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(e)(1)",
    "written notice at the last known address of the individual;",
)
_q(
    "tx_elec",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(e)(2)",
    "electronic notice, if the notice is provided in accordance with 15 U.S.C. Section 7001; or",
)
_q(
    "tx_sub",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(f)",
    "If the person required to give notice under Subsection (b) or (c) demonstrates that the cost of providing notice would exceed $250,000, the number of affected persons exceeds 500,000,",
)
_q(
    "tx_own",
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
    "Sec. 521.053(g)",
    "a person who maintains the person's own notification procedures as part of an information security policy for the treatment of sensitive personal information that complies with the timing requirements for notice under this section",
)
_q(
    "h281_title",
    "L3-tx-hsc-ch281-hospital-districts-counties-190k",
    "Chapter 281 title",
    "Texas Health & Safety Code Chapter 281 \u2014 Hospital Districts in Counties of at Least 190,000",
)
_q(
    "h281_disp",
    "L3-tx-hsc-ch281-hospital-districts-counties-190k",
    "Sec. 281.073(a)",
    "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.",
)
_q(
    "h281_med",
    "L3-tx-hsc-ch281-hospital-districts-counties-190k",
    "Sec. 281.073(b)",
    "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.",
)
_q(
    "ts_medium",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "Local Schedule HR (general)",
    "The retention period for a record applies to the record regardless of the medium in which it is maintained.",
)
_q(
    "ts_hold",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "Local Schedule HR (general)",
    "be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated prior to the destruction of",
)
_q(
    "ts_until",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "Local Schedule HR (general)",
    "the record until the completion of the action and the resolution of all issues that arise from it or until the expiration of the retention period of the record, whichever is later.",
)
_q(
    "ts_elec",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "Local Schedule HR (general)",
    "electronically stored data used to create in anymanner a record or the functional equivalent of a",
)
_q(
    "ts_not_hosp",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "Local Schedule HR Part 2 note",
    "be used for the records of a hospital owned, operated, or leased by a local government (see Part 3: Records of Local Public Hospitals).",
)
_q(
    "ts_med_desc",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "HR4750-12a",
    "All records necessary to fully disclose the services provided, including financial records relating to program services.",
)
_q(
    "ts_5",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "HR4750-12a",
    "5 years from date of service or until all audit questions, appeal hearings,",
)
_q(
    "ts_rhc6",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "HR4750-12b",
    "Freestanding Rural Health Clinics (RHCs). | 6 years.",
)
_q(
    "ts_rhc10",
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
    "HR4750-12c",
    "Hospital-based Rural Health Clinics (RHCs). | 10 years.",
)
_q(
    "d1073",
    "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
    "Sec. 1073.104(a)",
    "The district shall provide for the establishment, administration, maintenance, operation, and financing of a hospital system, including any component specified by Subsection (b) or a service or facility specified by Subsection (c), by:",
)
_q(
    "d1073_duty",
    "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
    "Sec. 1073.101(1)",
    "operating all hospital facilities for providing medical and hospital care for the district's needy inhabitants; and",
)
_q(
    "h285",
    "L3-tx-hsc-ch285-special-provisions-hospital-districts",
    "Sec. 285.091(a)",
    "formed by the district, contract, collaborate, or enter into a joint venture with any public or private entity as necessary to carry out the functions of or provide services to the district.",
)
_q(
    "h311",
    "L2-tx-hsc-ch311-hospital-powers-and-duties",
    "Sec. 311.081(a)(1)",
    "is designated as a critical access hospital under the authority of and in compliance with 42 U.S.C. Section 1395i-4;",
)
_q(
    "h311_app",
    "L2-tx-hsc-ch311-hospital-powers-and-duties",
    "Sec. 311.081(a)",
    "This subchapter applies only to a hospital that employs or seeks to employ a physician and that:",
)
_q(
    "cy_ce",
    "L2-tx-gov-ch2063-texas-cyber-command",
    "Sec. 2063.001(3)",
    "a private entity operating critical infrastructure or a local government that the command contracts with in order to provide cybersecurity services under this chapter.",
)
_q(
    "cy_def",
    "L2-tx-gov-ch2063-texas-cyber-command",
    "Sec. 2063.001(5)",
    "the measures taken for a computer, computer network, computer system, or other technology infrastructure to protect against, respond to, and recover from unauthorized:",
)
_q(
    "cy_offer",
    "L2-tx-gov-ch2063-texas-cyber-command",
    "Sec. 2063.003(a)(11)",
    "offer cybersecurity resources to state agencies and covered entities as determined by the command;",
)
_q(
    "h81",
    "L2-tx-hsc-ch81-communicable-diseases",
    "Sec. 81.301(3)(B)",
    "a political subdivision of this state, including any municipality, county, or special district; and",
)

NOT_IN_CORPUS = [
    "Operative text of the Texas Public Information Act (Gov't Code ch. 552) and Open Meetings Act (Gov't Code ch. 551) was not in the retrieved excerpts, so posting, executive-session, and public-information exceptions cannot be checked here.",
    "Tex. Local Gov't Code chs. 201, 203, and 205 operative text was not in the retrieved excerpts. Health & Safety Code sec. 281.073 cross-references Subtitle C, Title 6, but that subtitle's text was not retrieved.",
    "45 CFR 164.404 (individual breach-notification timing and content) and 45 CFR 164.410 (business-associate notification timing) regulatory text were not in the retrieved excerpts. Do not treat a Texas 60-day finding as a substitute for those federal clocks.",
    "45 CFR 164.524 individual-access regulatory text was not in the retrieved excerpts. Access findings rely on preamble descriptions only.",
    "45 CFR 164.316(b) documentation-retention period and 45 CFR 164.530(j) six-year documentation period were not in the retrieved excerpts.",
    "TSLAC Local Schedule HR Part 3 hospital-specific retention periods were not in the retrieved excerpts. Part 2 of that schedule expressly should not be used for a hospital owned or operated by a local government.",
    "Texas medical-records privacy (Health & Safety Code ch. 181), electronic health record statutes (ch. 183 / SB 1188), TDPSA, and TRAIGA texts were not in the retrieved excerpts.",
    "Gov't Code sec. 2063.103 / former sec. 2054.5191 cybersecurity training duty text was not in the retrieved excerpts.",
    "Bloodborne-pathogen exposure-control plan duties beyond the governmental-unit definition in Health & Safety Code sec. 81.301 were not in the retrieved excerpts.",
    "Enabling-act text for Eastland Memorial Hospital District (Spec. Dist. Local Laws Code ch. 1023) and Runnels County Hospital District (ch. 1072) was not in the retrieved excerpts. Only ch. 1073 (North Runnels) was retrieved.",
    "The HIPAA encryption safe-harbor definition of unsecured protected health information was not in the retrieved excerpts. A policy statement that encryption alone eliminates notification cannot be confirmed or rejected from this corpus.",
    "Executive-commissioner medical-record retention rules referenced by Health & Safety Code sec. 281.073(b), and TMB medical-record rules, were not in the retrieved excerpts.",
    "CMS Promoting Interoperability electronic prior-authorization measure text for critical access hospitals was not in the retrieved CMS-0057-F excerpts.",
]


def wc(text):
    return len(re.findall(r"\S+", text or ""))


def cites(*keys):
    out = []
    for key in keys:
        item = Q.get(key)
        if not item:
            continue
        sid = item["source_id"]
        if sid not in VALID_SOURCE_IDS:
            continue
        quote = item["quote"]
        n = wc(quote)
        if n < 8 or n > 40:
            continue
        out.append(
            {
                "source_id": sid,
                "section": item["section"],
                "quote": quote,
            }
        )
    return out


def split_cites(items):
    fed, tex = [], []
    for item in items:
        sid = item.get("source_id", "")
        if sid not in VALID_SOURCE_IDS:
            continue
        if wc(item.get("quote", "")) < 8 or wc(item.get("quote", "")) > 40:
            continue
        if sid.startswith("L1-"):
            fed.append(item)
        else:
            tex.append(item)
    return fed, tex


def trim_words(text, limit):
    words = re.findall(r"\S+", text or "")
    if len(words) <= limit:
        return (text or "").strip()
    # Rebuild is only for generated analysis, never for plan_quote or citations.
    return " ".join(words[:limit])


def clip_span(text, max_words=40):
    if not text:
        return ""
    matches = list(re.finditer(r"\S+", text))
    if not matches:
        return ""
    if len(matches) <= max_words:
        return text.strip()
    return text[: matches[max_words - 1].end()].strip()


def line_bounds(text, pos):
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    if end < 0:
        end = len(text)
    return start, end


def quote_at(text, pos, max_words=40):
    if not text:
        return ""
    pos = max(0, min(pos, len(text) - 1)) if text else 0
    start, end = line_bounds(text, pos)
    raw = text[start:end]
    stripped = raw.strip()
    if stripped and wc(stripped) <= max_words:
        return stripped
    rel = pos - start
    words = list(re.finditer(r"\S+", raw))
    if not words:
        return clip_span(stripped, max_words)
    idx = 0
    for i, word in enumerate(words):
        if word.start() <= rel <= word.end() or word.start() >= rel:
            idx = i
            break
    begin = max(0, idx - 4)
    finish = min(len(words), begin + max_words)
    if idx >= finish:
        finish = min(len(words), idx + 1)
        begin = max(0, finish - max_words)
    return raw[words[begin].start() : words[finish - 1].end()].strip()


def first_quote(text):
    for line in text.splitlines():
        stripped = line.strip().lstrip("#").strip()
        if stripped:
            return clip_span(stripped, 40)
    return clip_span(text, 40)


def in_doc(text, quote):
    return bool(quote) and quote in text


def ensure_plan_quote(text, quote, anchor):
    if not text.strip():
        return ""
    if quote and in_doc(text, quote) and 0 < wc(quote) <= 40:
        return quote
    if quote and in_doc(text, quote):
        clipped = clip_span(quote, 40)
        if clipped and in_doc(text, clipped):
            return clipped
    if anchor and in_doc(text, anchor) and 0 < wc(anchor) <= 40:
        return anchor
    fallback = first_quote(text)
    if fallback and in_doc(text, fallback):
        return fallback
    return first_quote(text)


def search_quote(text, patterns, min_words=8):
    """Return a verbatim line-span for the first substantive match."""
    best = None
    best_score = -1
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.I):
            quote = quote_at(text, match.start(), 40)
            if not quote or not in_doc(text, quote):
                continue
            score = wc(quote)
            line = text[line_bounds(text, match.start())[0] : line_bounds(text, match.start())[1]]
            if line.strip().startswith("#"):
                score -= 3
            if score < min_words:
                score -= 20
            if score > best_score:
                best_score = score
                best = quote
    return best


def heading_quote(text, patterns):
    for line in text.splitlines():
        raw = line.strip()
        check = raw.lstrip("#").strip()
        if not check:
            continue
        for pattern in patterns:
            if re.search(pattern, check, re.I):
                clipped = clip_span(check, 40)
                if clipped and clipped in text:
                    return clipped
                if check in text:
                    return clip_span(check, 40)
    return first_quote(text)


def deferred(text, patterns):
    if not patterns:
        return False
    for pattern in patterns:
        if re.search(pattern, text, re.I):
            return True
    return False


def finding(
    topic,
    plan_quote,
    category,
    severity,
    analysis,
    fed_keys,
    tex_keys,
    action,
    attorney,
):
    fed = cites(*fed_keys)
    tex = cites(*tex_keys)
    return {
        "topic": topic,
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": trim_words(analysis, 120),
        "federal_citations": fed,
        "texas_citations": tex,
        "recommended_action": action,
        "needs_attorney": bool(attorney),
    }


def presence_finding(text, anchor, spec):
    wrong_pats = spec.get("wrong") or []
    for pattern, reason in wrong_pats:
        match = re.search(pattern, text, re.I)
        if not match:
            continue
        quote = quote_at(text, match.start(), 40)
        quote = ensure_plan_quote(text, quote, anchor)
        return finding(
            spec["topic"],
            quote,
            spec.get("wrong_category", "conflict"),
            spec.get("wrong_severity", "high"),
            spec["analysis_wrong"].format(reason=reason),
            spec.get("fed", []),
            spec.get("tex", []),
            spec["action_wrong"],
            True,
        )
    evidence = search_quote(text, spec.get("evidence") or [], spec.get("min_words", 8))
    if evidence:
        return finding(
            spec["topic"],
            ensure_plan_quote(text, evidence, anchor),
            spec.get("ok_category", "consistent"),
            "none",
            spec["analysis_ok"],
            spec.get("fed", []),
            spec.get("tex", []),
            spec["action_ok"],
            spec.get("attorney_ok", False),
        )
    if deferred(text, spec.get("defer")):
        quote = search_quote(text, spec.get("defer") or [], 1) or anchor
        return finding(
            spec["topic"],
            ensure_plan_quote(text, quote, anchor),
            "applicability_question",
            "low",
            spec.get(
                "analysis_defer",
                "The document points this topic to another policy. This review covers only the file that was supplied and cannot confirm the referenced policy.",
            ),
            spec.get("fed", []),
            spec.get("tex", []),
            "Confirm the referenced policy contains the cited requirement and keep a cross-reference that counsel can audit.",
            True,
        )
    return finding(
        spec["topic"],
        ensure_plan_quote(text, anchor, anchor),
        spec.get("miss_category", "gap"),
        spec.get("miss_severity", "medium"),
        spec["analysis_miss"],
        spec.get("fed", []),
        spec.get("tex", []),
        spec["action_miss"],
        spec.get("attorney_miss", True),
    )


WORD_NUM = {
    "thirty": 30,
    "forty": 40,
    "forty-five": 45,
    "forty five": 45,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "one hundred": 100,
}
WORD_YEAR = {
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _exceeds_60(number, unit):
    if unit and "business" in unit.lower():
        return (number * 7) / 5 > 60
    return number > 60


def _day_mentions(sentence):
    found = []
    for match in re.finditer(
        r"(?P<num>\d+)\s*(?P<unit>business\s+|calendar\s+)?days?\b",
        sentence,
        re.I,
    ):
        found.append((int(match.group("num")), match.group("unit") or "", match.start()))
    for match in re.finditer(
        r"(?P<num>\d+)(?:st|nd|rd|th)\s+(?P<unit>business\s+|calendar\s+)?day\b",
        sentence,
        re.I,
    ):
        found.append((int(match.group("num")), match.group("unit") or "", match.start()))
    for word, number in WORD_NUM.items():
        for match in re.finditer(
            r"\b" + re.escape(word) + r"\b(?:\s*-\s*|\s+)(?P<unit>business\s+|calendar\s+)?days?\b",
            sentence,
            re.I,
        ):
            found.append((number, match.group("unit") or "", match.start()))
    return found


def _skip_non_individual(sentence):
    return bool(
        re.search(
            r"\b(secretary|HHS|media outlet|annual report|end of the calendar year|500 or more|less than 500)\b",
            sentence,
            re.I,
        )
    )


def eval_breach_timing(text, anchor):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]
    bad = None
    good = None
    timing_sentence = None
    for sentence in sentences:
        if not re.search(r"breach|notif", sentence, re.I):
            continue
        if _skip_non_individual(sentence):
            continue
        mentions = _day_mentions(sentence)
        if mentions:
            timing_sentence = timing_sentence or sentence
        for number, unit, _pos in mentions:
            quote = clip_span(sentence, 40)
            if not in_doc(text, quote):
                quote = quote_at(text, text.find(sentence) if sentence in text else 0, 40)
            if _exceeds_60(number, unit):
                bad = (number, unit, quote, sentence)
                break
            if good is None:
                good = (number, unit, quote, sentence)
        if bad:
            break
        if timing_sentence is None and re.search(
            r"without unreasonable delay|as soon as (possible|practicable)|promptly|immediately",
            sentence,
            re.I,
        ):
            timing_sentence = sentence
    fed = ["clock", "low_prob", "burden"]
    tex = ["tx60", "tx_own"]
    if bad:
        number, unit, quote, _sentence = bad
        unit_s = (" " + unit.strip()) if unit.strip() else ""
        analysis = (
            "The quoted notice period is %s%s days. Texas Business & Commerce Code "
            "chapter 521, as excerpted, requires notice not later than the 60th day "
            "after the person determines the breach occurred, except for the scope-and-restoration "
            "period and a law-enforcement delay. A longer stated outer limit is not consistent "
            "with that text. The HIPAA individual-notice day count in 45 CFR 164.404 was not "
            "in the retrieved excerpts and must be checked separately. This comparison uses "
            "in-force Texas text, not the proposed Security Rule."
            % (number, unit_s)
        )
        return finding(
            "Breach notice deadline",
            ensure_plan_quote(text, quote, anchor),
            "texas_stricter",
            "high",
            analysis,
            fed,
            tex,
            "Change the outer limit so notice is not later than the 60th day after the district determines the breach occurred, preserving only the statutory scope and law-enforcement exceptions, and have counsel compare the HIPAA clock in 45 CFR 164.404.",
            True,
        )
    if good:
        number, unit, quote, _sentence = good
        unit_s = (" " + unit.strip()) if unit.strip() else ""
        analysis = (
            "The quoted period of %s%s days is not later than the 60th day in the "
            "Texas excerpt, so it does not state a longer deadline than that statute allows. "
            "Chapter 521 measures the clock from the date the person determines the breach "
            "occurred, with exceptions to determine scope and restore integrity and for "
            "law enforcement. The federal individual-notice deadline text was not retrieved, "
            "so this is not a certification that 45 CFR 164.404 is met. A policy that keeps "
            "its own procedures complies with chapter 521 only if those procedures meet the "
            "section's timing requirements."
            % (number, unit_s)
        )
        return finding(
            "Breach notice deadline",
            ensure_plan_quote(text, quote, anchor),
            "overlap",
            "none",
            analysis,
            fed,
            tex,
            "Keep the outer limit at or inside the 60th day after determination, and have counsel confirm the HIPAA individual and business-associate clocks, which were not in the retrieved excerpts.",
            True,
        )
    if timing_sentence:
        quote = clip_span(timing_sentence, 40)
        analysis = (
            "The document discusses breach notice timing but does not state an outer "
            "limit of the 60th day after determination. The Texas excerpt requires notice "
            "not later than that day, except as provided for law enforcement or as necessary "
            "to determine scope and restore reasonable integrity. Prompt or 'without unreasonable "
            "delay' language alone does not record that outer bound. HIPAA's numeric individual "
            "deadline was not in the corpus."
        )
        return finding(
            "Breach notice deadline",
            ensure_plan_quote(text, quote, anchor),
            "gap",
            "high",
            analysis,
            fed,
            tex,
            "State that individual notice will be given not later than the 60th day after the district determines the breach occurred, subject only to the statutory exceptions, and confirm the federal clock separately.",
            True,
        )
    return finding(
        "Breach notice deadline",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "high",
        "A breach-notification policy was detected, but it does not state when affected persons are notified. The Texas excerpt requires notice not later than the 60th day after the person determines the breach occurred, with narrow exceptions. The omnibus preamble states that the clock for notifying individuals begins upon knowledge of the incident. The numeric HIPAA deadline in 45 CFR 164.404 was not retrieved.",
        fed,
        tex,
        "Add a notice clock that is not later than the 60th day after determination, and have counsel align it with the official HIPAA breach-notification text.",
        True,
    )


def eval_substitute(text, anchor):
    """Flag substitute-notice thresholds that do not match chapter 521."""
    if not re.search(r"substitute notice|alternative notice|cost of providing notice|statewide media", text, re.I):
        return finding(
            "Texas substitute breach notice",
            ensure_plan_quote(text, anchor, anchor),
            "gap",
            "low",
            "The breach policy does not address substitute notice. The Texas excerpt allows substitute notice only if the cost would exceed $250,000, the number of affected persons exceeds 500,000, or sufficient contact information is lacking, and then by email, conspicuous website posting, or major statewide media. Omitting the method is a gap if the district ever cannot give direct notice; it is not a finding under any proposed HIPAA rule.",
            ["clock"],
            ["tx_sub", "tx_methods", "tx_written"],
            "If substitute notice is used, copy the statutory cost, volume, and contact-information triggers rather than a lower local threshold.",
            True,
        )
    bad = None
    for match in re.finditer(r"\$\s*([0-9][0-9,]*)", text):
        window = text[max(0, match.start() - 180) : match.end() + 180]
        if not re.search(r"substitut|cost of providing|alternative notice|affected", window, re.I):
            continue
        digits = match.group(1).replace(",", "")
        try:
            amount = int(digits)
        except ValueError:
            continue
        if amount != 250000:
            bad = (amount, quote_at(text, match.start(), 40))
            break
    for match in re.finditer(r"\b([0-9][0-9,]*)\s*(people|persons|individuals|residents)\b", text, re.I):
        window = text[max(0, match.start() - 180) : match.end() + 120]
        if not re.search(r"substitut|exceed|cost of providing|alternative notice", window, re.I):
            continue
        digits = match.group(1).replace(",", "")
        try:
            count = int(digits)
        except ValueError:
            continue
        if count != 500000 and count > 1000:
            bad = (count, quote_at(text, match.start(), 40))
            break
    if bad:
        value, quote = bad
        return finding(
            "Texas substitute breach notice",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "high",
            "The quoted substitute-notice trigger (%s) does not match the Texas excerpt, which uses a cost above $250,000 or more than 500,000 affected persons, or insufficient contact information. Using a different threshold misstates the statute. Direct notice methods in the excerpt are written notice or electronic notice consistent with 15 U.S.C. 7001."
            % value,
            ["clock"],
            ["tx_sub", "tx_methods", "tx_elec"],
            "Replace the local threshold with the statutory $250,000 / 500,000 / insufficient-contact triggers before any substitute notice is used.",
            True,
        )
    quote = search_quote(
        text,
        [r"\$\s*250,?000", r"500,?000", r"substitute notice", r"major statewide media"],
        4,
    )
    return finding(
        "Texas substitute breach notice",
        ensure_plan_quote(text, quote, anchor),
        "consistent",
        "none",
        "The document addresses substitute or alternative notice and does not state a threshold different from the $250,000 cost or 500,000-person figures in the Texas excerpt. Counsel should still confirm the policy also requires insufficient contact information as a trigger and limits the methods to those the statute lists.",
        ["clock"],
        ["tx_sub", "tx_written", "tx_elec"],
        "Keep substitute notice inside the statutory triggers and methods, and do not treat it as a substitute for the 60th-day timing rule.",
        False,
    )


def eval_retention(text, anchor):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]
    clinical = []
    for sentence in sentences:
        if not re.search(
            r"medical record|clinical record|health record|patient record|designated record|master patient|chart",
            sentence,
            re.I,
        ):
            continue
        if not re.search(r"retain|retention|destroy|destruction|keep|years", sentence, re.I):
            continue
        if re.search(r"audit log|firewall log|system log", sentence, re.I) and not re.search(
            r"medical record|clinical record", sentence, re.I
        ):
            continue
        years = []
        for match in re.finditer(r"\b(\d+)\s*years?\b", sentence, re.I):
            years.append(int(match.group(1)))
        for word, number in WORD_YEAR.items():
            if re.search(r"\b" + re.escape(word) + r"\s+years?\b", sentence, re.I):
                years.append(number)
        if years:
            clinical.append((min(years), sentence))
    fed = ["cah_retain", "cah_conf"]
    tex = ["ts_until", "h281_med"]
    if not clinical:
        if re.search(r"retain|retention|years", text, re.I):
            quote = search_quote(text, [r"retain", r"retention", r"\d+\s*years?"], 4)
            analysis = (
                "The document discusses retention but does not state a period for medical "
                "or clinical records tied to a number of years. A critical access hospital "
                "must retain records at least 6 years from the date of last entry, and longer "
                "if state statute requires or a proceeding is pending. Local Schedule HR also "
                "bars destruction while litigation, a claim, an audit, or a public information "
                "request is open. Chapter 281's medical-record rule applies only if that chapter applies."
            )
            return finding(
                "Clinical record retention period",
                ensure_plan_quote(text, quote, anchor),
                "gap",
                "high",
                analysis,
                fed,
                tex,
                "State a retention period of at least 6 years from the date of last entry, longer where state law or a pending proceeding requires, and do not destroy records while a hold applies.",
                True,
            )
        return finding(
            "Clinical record retention period",
            ensure_plan_quote(text, anchor, anchor),
            "gap",
            "high",
            "The records policy does not state how long clinical records are kept. 42 CFR 485.638(c) requires retention for at least 6 years from the date of last entry, and longer if state statute requires or the records may be needed in a pending proceeding. A shorter period would be a wrong value, not merely a missing topic.",
            fed,
            tex,
            "Add a minimum of 6 years from the date of last entry, plus any longer state or hold period, before any destruction schedule is used.",
            True,
        )
    shortest, sentence = min(clinical, key=lambda item: item[0])
    quote = clip_span(sentence, 40)
    if not in_doc(text, quote):
        quote = quote_at(text, text.find(sentence) if sentence in text else 0, 40)
    bad_trigger = bool(
        re.search(
            r"from (the )?(date of )?(discharge|service|creation|visit|admission)",
            sentence,
            re.I,
        )
    ) and shortest <= 6
    if shortest < 6:
        return finding(
            "Clinical record retention period",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "high",
            "The quoted period is %s years. For this critical access hospital, 42 CFR 485.638(c) requires records to be retained at least 6 years from the date of last entry, and longer if state statute requires or a proceeding is pending. A shorter destruction date is a wrong value. Local Schedule HR also extends retention while litigation, audit, or a public information request is unresolved. Hospital-specific Schedule HR Part 3 periods were not in the corpus."
            % shortest,
            fed,
            ["ts_hold", "ts_until", "h281_med"],
            "Raise clinical-record retention to at least 6 years from the date of last entry, and longer while a legal hold or a stricter state period applies.",
            True,
        )
    if bad_trigger:
        return finding(
            "Clinical record retention period",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "medium",
            "The quoted period is %s years, but it does not run from the date of last entry. 42 CFR 485.638(c) measures the minimum from the date of last entry and requires a longer period if state law or a pending proceeding so requires. A 6-year clock that starts at discharge, service, or creation can end before 6 years from the last entry. Schedule HR separately blocks destruction during litigation, audit, or a public information request."
            % shortest,
            fed,
            ["ts_hold", "ts_until"],
            "Measure the CAH minimum from the date of last entry, and keep records longer if state law or an open proceeding requires it.",
            True,
        )
    return finding(
        "Clinical record retention period",
        ensure_plan_quote(text, quote, anchor),
        "consistent",
        "none",
        "The quoted clinical-record period is %s years, which is not shorter than the 6-year minimum in 42 CFR 485.638(c). That minimum runs from the date of last entry and is longer if state statute requires or a proceeding is pending. This does not resolve Medicaid rural-health-clinic periods or whether Health & Safety Code chapter 281 applies. Schedule HR Part 3 hospital periods were not in the retrieved excerpts."
        % shortest,
        fed,
        ["ts_medium", "h281_med"],
        "Keep the period at or above 6 years from last entry, and have counsel overlay Schedule HR Part 3 and any executive-commissioner rule, which were not in this corpus.",
        True,
    )


def eval_hold(text, anchor):
    wrong = re.search(
        r"(destroy|destruct|shred|dispos).{0,80}(even if|regardless of|notwithstanding).{0,40}(litigation|lawsuit|public information|audit|claim)",
        text,
        re.I,
    )
    if not wrong:
        wrong = re.search(
            r"(litigation|public information request|audit).{0,40}(does not|do not|will not) (stop|prevent|delay) (destruction|disposal)",
            text,
            re.I,
        )
    if wrong:
        quote = quote_at(text, wrong.start(), 40)
        return finding(
            "Destruction hold for litigation, audit, and public information requests",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "high",
            "The quoted text allows destruction despite litigation, a claim, an audit, or a public information request. Local Schedule HR says a local government record may not be destroyed if such an action is initiated before destruction, until the action is finished and issues are resolved or the retention period expires, whichever is later. 42 CFR 485.638(c) likewise requires a longer period if the records may be needed in any pending proceeding.",
            ["cah_retain"],
            ["ts_hold", "ts_until"],
            "Prohibit destruction while litigation, a claim, an audit, a public information request, or another action involving the record is open, and until that action is fully resolved.",
            True,
        )
    evidence = search_quote(
        text,
        [
            r"litigation hold",
            r"legal hold",
            r"public information request",
            r"pending (proceeding|litigation|audit)",
            r"do not destroy",
            r"shall not be destroyed",
            r"must not be destroyed",
        ],
        6,
    )
    if evidence:
        return finding(
            "Destruction hold for litigation, audit, and public information requests",
            ensure_plan_quote(text, evidence, anchor),
            "consistent",
            "none",
            "The quoted text addresses holding records for litigation or a similar open action. That aligns with Local Schedule HR, which bars destruction after a litigation, claim, negotiation, audit, public information request, or other action is initiated, until completion or the retention period, whichever is later, and with the CAH duty to keep records longer if needed in a pending proceeding.",
            ["cah_retain"],
            ["ts_hold", "ts_until", "ts_medium"],
            "Keep the hold through resolution of all issues, and apply it regardless of paper or electronic medium.",
            False,
        )
    return finding(
        "Destruction hold for litigation, audit, and public information requests",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "high",
        "The records policy does not say destruction stops when litigation, a claim, an audit, or a public information request is pending. Local Schedule HR forbids destruction in those cases until the action is complete and issues are resolved, or the retention period ends, whichever is later. The CAH rule also requires a longer period if records may be needed in any pending proceeding.",
        ["cah_retain"],
        ["ts_hold", "ts_until"],
        "Add an explicit hold that survives the ordinary retention date until the open action and all issues from it are resolved.",
        True,
    )


def eval_harm(text, anchor):
    has_low = re.search(r"low probability", text, re.I)
    harm = re.search(
        r"(significant|substantial)\s+harm|harm standard|risk of (significant|substantial) (financial|reputational|harm)",
        text,
        re.I,
    )
    only_if = re.search(
        r"(notif\w*|breach).{0,60}only if.{0,40}(harm|injury)|only if.{0,30}(significant|substantial)",
        text,
        re.I,
    )
    if (harm or only_if) and not has_low:
        match = harm or only_if
        quote = quote_at(text, match.start(), 40)
        return finding(
            "Breach presumption and risk assessment",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "high",
            "The quoted text uses a significant-harm or similar gate. The 2013 omnibus preamble states the presumption that an impermissible use or disclosure is a breach unless a risk assessment shows a low probability that the data may be compromised. A harm threshold that replaces that assessment misstates the standard described in the corpus. Covered entities must document the assessment. This is current omnibus text, not the proposed Security Rule.",
            ["breach_def", "low_prob", "doc_ra"],
            [],
            "Replace a harm-only gate with a documented risk assessment aimed at whether there is a low probability of compromise, and preserve the statutory exceptions only as written.",
            True,
        )
    if has_low:
        quote = search_quote(text, [r"low probability", r"risk assessment", r"compromis"], 6)
        return finding(
            "Breach presumption and risk assessment",
            ensure_plan_quote(text, quote, anchor),
            "consistent",
            "none",
            "The document uses a low-probability assessment, which matches the omnibus presumption that an impermissible use or disclosure is a breach unless that assessment supports a low probability of compromise. The definition in the omnibus text is acquisition, access, use, or disclosure not permitted under the Privacy Rule which compromises security or privacy, subject to stated exceptions. Assessments still have to be documented.",
            ["breach_def", "low_prob", "doc_ra", "breach_excl"],
            [],
            "Keep the documented low-probability assessment, and do not treat encryption, recovery of a device, or a harm label as a silent exception unless counsel confirms the official text.",
            False,
        )
    quote = search_quote(text, [r"\bbreach\b", r"unsecured", r"compromis"], 4)
    if quote:
        return finding(
            "Breach presumption and risk assessment",
            ensure_plan_quote(text, quote, anchor),
            "gap",
            "high",
            "The policy discusses breach but does not state the low-probability risk assessment. The omnibus preamble says the presumption is that an impermissible use or disclosure is a breach unless that assessment shows a low probability the data may be compromised, and that assessments must be documented. The regulatory definition excludes certain good-faith workforce acquisitions that do not result in further impermissible use or disclosure.",
            ["breach_def", "low_prob", "doc_ra", "breach_excl"],
            [],
            "Add a documented risk assessment using the low-probability standard, and state who decides that no notification is required.",
            True,
        )
    return finding(
        "Breach presumption and risk assessment",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "high",
        "The breach policy does not define breach or the risk assessment. The omnibus text defines breach as acquisition, access, use, or disclosure of protected health information in a manner not permitted under the Privacy Rule which compromises security or privacy, and the preamble places the burden on a documented low-probability assessment. Workforce good-faith exceptions are narrower than a general harm waiver.",
        ["breach_def", "low_prob", "breach_excl"],
        [],
        "Define breach consistently with 45 CFR 164.402 as quoted in the omnibus rule and require a documented low-probability assessment before deciding not to notify.",
        True,
    )


def eval_recovery_delay(text, anchor):
    bad = re.search(
        r"(delay|withhold|postpone|defer).{0,80}(recover|found|retrieved).{0,40}(laptop|computer|device|media)"
        r"|(laptop|computer|device).{0,40}(recovered|found).{0,40}(no (breach )?notif|notif\w* (is )?not)"
        r"|hope that the (computer|laptop|device) will be recovered",
        text,
        re.I,
    )
    if bad:
        quote = quote_at(text, bad.start(), 40)
        return finding(
            "Delay of breach notice while hoping a device is recovered",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "high",
            "The quoted text delays notice based on possible recovery of a lost computer or device. The omnibus preamble says it is not reasonable to delay breach notification based on the hope that the computer will be recovered. A forensic finding that information was not accessed can be part of a documented risk assessment, but it does not erase the duty to assess and it does not justify waiting. The Texas 60th-day clock still runs from determination, subject only to its stated exceptions.",
            ["no_delay", "doc_ra", "clock"],
            ["tx60"],
            "Remove any instruction to wait for recovery of a lost device before starting the notice analysis, and document the risk assessment when a device is later recovered.",
            True,
        )
    if re.search(r"lost (laptop|computer|device)|stolen (laptop|computer|device)", text, re.I):
        quote = search_quote(text, [r"lost (laptop|computer|device)", r"stolen"], 5)
        return finding(
            "Delay of breach notice while hoping a device is recovered",
            ensure_plan_quote(text, quote, anchor),
            "consistent",
            "none",
            "The document mentions a lost or stolen device and does not say notice may wait until the device is recovered. That is consistent with the omnibus statement that delay based on the hope of recovery is not reasonable. A later forensic result may inform the documented risk assessment, but the assessment is still required.",
            ["no_delay", "doc_ra"],
            ["tx60"],
            "Keep the rule that recovery hopes do not pause notice, and document any forensic result used in the risk assessment.",
            False,
        )
    return finding(
        "Delay of breach notice while hoping a device is recovered",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "medium",
        "The breach policy does not forbid delaying notice while staff hope a lost computer will be recovered. The omnibus preamble states that such a delay is not reasonable. If a lost laptop is later recovered and forensics show no access, that fact is relevant to a documented risk assessment, but it is not an automatic exception in the retrieved text.",
        ["no_delay", "doc_ra"],
        [],
        "Add a sentence that notice analysis is not delayed because a lost device might be recovered.",
        True,
    )


def eval_incident_def(text, anchor):
    bad = re.search(
        r"security incident (means|is|refers to) (only )?(a )?(successful )?breach"
        r"|attempted.{0,40}(is not|are not|never) (a )?security incident"
        r"|unsuccessful.{0,30}(is not|are not) (a )?security incident"
        r"|only successful (intrusions|access) (are|is) (a )?security incident",
        text,
        re.I,
    )
    if bad:
        quote = quote_at(text, bad.start(), 40)
        return finding(
            "Security incident definition",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "high",
            "The quoted definition is narrower than the Security Rule. A security incident is the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations. The omnibus preamble adds that a security incident need not lead to unauthorized access to protected health information and is still reportable by a business associate. Treating only successful breaches as incidents misstates both points.",
            ["sec_inc_def", "incident_resp", "inc_not_breach"],
            [],
            "Define security incident to include attempted and unsuccessful events, and do not collapse the term into the breach definition.",
            True,
        )
    evidence = search_quote(
        text,
        [r"security incident", r"attempted or successful", r"unauthorized access"],
        6,
    )
    if evidence and re.search(r"attempt", text, re.I):
        return finding(
            "Security incident definition",
            ensure_plan_quote(text, evidence, anchor),
            "consistent",
            "none",
            "The document addresses security incidents and mentions attempts, which tracks the regulatory definition covering attempted or successful unauthorized access, use, disclosure, modification, or destruction, or interference with system operations. Response procedures must still identify, mitigate, and document incidents. A security incident is broader than a breach.",
            ["sec_inc_def", "incident_resp", "ba_broader"],
            [],
            "Keep attempted events inside the definition, and route them through the incident procedure even when they are not breaches.",
            False,
        )
    if evidence:
        return finding(
            "Security incident definition",
            ensure_plan_quote(text, evidence, anchor),
            "gap",
            "medium",
            "The document uses the term security incident but does not show that attempts are included. The Security Rule definition covers attempted or successful unauthorized access, use, disclosure, modification, or destruction of information, or interference with system operations. Policies that cover only successful breaches omit part of that definition. Business associates must report security incidents even when the event is not a breach.",
            ["sec_inc_def", "incident_resp", "inc_not_breach"],
            [],
            "Rewrite the definition to include attempted and unsuccessful events, and keep breach notification as a separate determination.",
            True,
        )
    return finding(
        "Security incident definition",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "high",
        "The incident policy does not define a security incident. The in-force definition includes attempted or successful unauthorized access, use, disclosure, modification, or destruction of information, or interference with system operations. The required response is to identify and respond, mitigate harmful effects to the extent practicable, and document incidents and outcomes.",
        ["sec_inc_def", "incident_resp"],
        [],
        "Add the regulatory definition and a response step for suspected as well as known incidents.",
        True,
    )


def eval_part2(text, anchor, operates):
    fed = ["part2_sec", "part2_bn", "part2_status", "part2_state2"]
    if operates is False:
        quote = search_quote(text, [r"part 2", r"substance use", r"42 CFR"], 4) or anchor
        return finding(
            "42 CFR Part 2 substance use disorder records",
            ensure_plan_quote(text, quote, anchor),
            "applicability_question",
            "low",
            "The document says the district does not operate a federally assisted substance use disorder program. Part 2 then would not apply to the district as a part 2 program. If the district later receives part 2 records into a designated record set, the 2024 preamble says those records become PHI subject to HIPAA access rules. Part 2 does not authorize a use that state law prohibits, and state law cannot compel a use Part 2 prohibits. Confirm the factual premise with counsel.",
            ["part2_phi", "part2_state1", "part2_state2"],
            [],
            "Record the factual determination that no part 2 program is operated, and add a receiving-party rule if part 2 records arrive from outside.",
            True,
        )
    mentioned = re.search(r"part\s*2|42\s*CFR\s*part\s*2|substance use disorder|patient identifying information", text, re.I)
    if operates is True or mentioned:
        has_security = re.search(r"formal policies|sanitiz|non-retrievable|part 2", text, re.I)
        quote = search_quote(
            text,
            [r"part\s*2", r"substance use", r"patient identifying", r"sanitiz"],
            4,
        )
        if operates is True and not has_security:
            return finding(
                "42 CFR Part 2 substance use disorder records",
                ensure_plan_quote(text, quote or anchor, anchor),
                "gap",
                "high",
                "The district profile or the document indicates a part 2 program, but this policy does not state formal safeguards for patient identifying information or breach notice consistent with the HIPAA Breach Notification Rule. Part 2 requires those policies, including destruction that renders information non-retrievable. The 2024 final rule's compliance date was February 16, 2026, which is before the corpus retrieval date, so this is treated as in force. State law may be stricter and Part 2 does not authorize a state-prohibited disclosure.",
                fed + ["part2_paper", "part2_elec"],
                [],
                "Add part 2 security, breach-notification, complaint, and non-retaliation procedures, or identify the separate policy that contains them.",
                True,
            )
        return finding(
            "42 CFR Part 2 substance use disorder records",
            ensure_plan_quote(text, quote or anchor, anchor),
            "applicability_question",
            "medium",
            "Part 2 is in force for a federally assisted substance use disorder program, with a compliance date of February 16, 2026 in the retrieved final-rule status. The corpus does not establish whether this district operates such a program. If it does, formal policies must protect patient identifying information and breach notice must track 45 CFR parts 160 and 164 subpart D. Part 2 does not preempt stricter state limits. A complaint process and a ban on retaliation are also required of a part 2 program.",
            fed + ["part2_complaint", "part2_breach_def"],
            [],
            "Have counsel confirm part 2 status. If the district is a part 2 program, map security, breach notice, complaints, and record destruction to 42 CFR 2.16 and 2.19.",
            True,
        )
    return finding(
        "42 CFR Part 2 substance use disorder records",
        ensure_plan_quote(text, anchor, anchor),
        "applicability_question",
        "medium",
        "The compliance-office profile says the district may operate a federally assisted substance use disorder program. The document does not say whether it does. Part 2 requires formal security policies and, under the 2024 final rule, breach procedures consistent with the HIPAA Breach Notification Rule. That final rule's compliance date was February 16, 2026. If no part 2 program exists, these duties do not attach as program duties. State law can still be stricter where a disclosure is otherwise permitted.",
        ["part2_sec", "part2_bn", "part2_status", "part2_state2"],
        [],
        "Add a one-line applicability statement: either the district is a part 2 program and the part 2 safeguards apply, or it is not and received records are handled as PHI.",
        True,
    )


def eval_chapter_281(text, anchor):
    eastland = re.search(r"Eastland", text, re.I)
    runnels = re.search(r"Runnels", text, re.I)
    big = re.search(r"190,?000|population of at least 190", text, re.I)
    quote = search_quote(text, [r"hospital district", r"medical record", r"disposition"], 4) or anchor
    if eastland or runnels:
        return finding(
            "Health & Safety Code chapter 281 record disposition",
            ensure_plan_quote(text, quote, anchor),
            "applicability_question",
            "low",
            "The document names Eastland or Runnels. The retrieved chapter 281 source is titled for hospital districts in counties of at least 190,000, and the source note states it is not applicable to Eastland or Runnels by its population threshold. Section 281.073, where it applies, subjects district-record disposition to Local Government Code subtitle C, title 6, and ties medical-record retention to executive-commissioner rules and other law. Do not apply chapter 281 to this district on this record.",
            [],
            ["h281_title", "h281_disp", "h281_med"],
            "Do not cite chapter 281 as the retention authority for an Eastland or Runnels district unless counsel finds a different population basis. Use the CAH rule and Schedule HR instead.",
            True,
        )
    if big:
        return finding(
            "Health & Safety Code chapter 281 record disposition",
            ensure_plan_quote(text, quote, anchor),
            "applicability_question",
            "medium",
            "The document suggests a county at or above 190,000. Chapter 281 is titled for hospital districts in counties of at least 190,000. If it applies, section 281.073 makes preservation and destruction of district records subject to Local Government Code subtitle C, title 6, and medical-record periods must follow executive-commissioner rules and other federal and state law. The operative Local Government Code text and the executive-commissioner retention rules were not in the corpus.",
            ["cah_retain"],
            ["h281_title", "h281_disp", "h281_med"],
            "Confirm county population and, if chapter 281 applies, cite both section 281.073 and the CAH six-year floor, using the longer period.",
            True,
        )
    return finding(
        "Health & Safety Code chapter 281 record disposition",
        ensure_plan_quote(text, quote, anchor),
        "applicability_question",
        "low",
        "Chapter 281 applies to hospital districts in counties of at least 190,000. The document does not establish county population, so section 281.073 is not treated as a current gap. Where it applies, disposition of district records is subject to Local Government Code subtitle C, title 6, and medical-record retention follows executive-commissioner rules and other law. The CAH six-year floor applies to this district regardless of chapter 281.",
        ["cah_retain"],
        ["h281_title", "h281_med"],
        "Identify the county and population in the policy or in the legal file so chapter 281 can be applied or excluded with a record.",
        True,
    )


def eval_medicaid(text, anchor):
    years = []
    for match in re.finditer(r"\b(\d+)\s*years?\b", text, re.I):
        window = text[max(0, match.start() - 80) : match.end() + 80]
        if re.search(r"medicaid|rural health clinic|\bRHC\b", window, re.I):
            years.append((int(match.group(1)), quote_at(text, match.start(), 40)))
    mentions = re.search(r"medicaid|rural health clinic|\bRHC\b", text, re.I)
    if years:
        shortest, quote = min(years, key=lambda item: item[0])
        if shortest < 6:
            return finding(
                "Medicaid and rural health clinic record retention",
                ensure_plan_quote(text, quote, anchor),
                "conflict",
                "high",
                "The quoted Medicaid or rural-health-clinic period is %s years. Local Schedule HR lists 5 years from the date of service, or until audit questions are resolved, for Medicaid provider records generally; 6 years for freestanding rural health clinics; and 10 years for hospital-based rural health clinics. A period under 6 years can miss the freestanding clinic row and the hospital-based row. The schedule's general Medicaid row also runs until audits, appeals, investigations, or court cases are resolved."
                % shortest,
                [],
                ["ts_5", "ts_rhc6", "ts_rhc10", "ts_med_desc"],
                "Separate Medicaid retention from the clinical-record rule, and do not use a period shorter than 6 years for a freestanding RHC or 10 years for a hospital-based RHC.",
                True,
            )
        if shortest < 10:
            return finding(
                "Medicaid and rural health clinic record retention",
                ensure_plan_quote(text, quote, anchor),
                "applicability_question",
                "medium",
                "The quoted period is %s years. Schedule HR sets 6 years for freestanding rural health clinics and 10 years for hospital-based rural health clinics, and a general Medicaid row of 5 years from service or until audits are resolved. This district operates a rural health clinic and a hospital. Whether the clinic is freestanding or hospital-based is not established, so a single period under 10 years may be too short if the clinic is hospital-based."
                % shortest,
                [],
                ["ts_rhc6", "ts_rhc10", "ts_5"],
                "State whether the rural health clinic is freestanding or hospital-based, and use 6 or 10 years accordingly, extended while audit questions remain open.",
                True,
            )
        return finding(
            "Medicaid and rural health clinic record retention",
            ensure_plan_quote(text, quote, anchor),
            "consistent",
            "none",
            "The quoted Medicaid or rural-health-clinic period is %s years, which is not shorter than the 10-year hospital-based rural health clinic row or the 6-year freestanding row in Local Schedule HR. The general Medicaid row also requires retention until audit questions, appeal hearings, investigations, or court cases are resolved. Keep that hold even when the year period has ended."
            % shortest,
            [],
            ["ts_rhc10", "ts_rhc6", "ts_5", "ts_med_desc"],
            "Keep the longer clinic period and the until-audit-resolved condition for Medicaid provider records.",
            False,
        )
    if mentions:
        quote = search_quote(text, [r"medicaid", r"rural health clinic", r"\bRHC\b"], 4)
        return finding(
            "Medicaid and rural health clinic record retention",
            ensure_plan_quote(text, quote, anchor),
            "gap",
            "medium",
            "The document mentions Medicaid or a rural health clinic but does not state the Schedule HR periods. The retrieved schedule lists 5 years from date of service or until audits are resolved for Medicaid provider records, 6 years for freestanding rural health clinics, and 10 years for hospital-based rural health clinics. Which clinic row applies is a factual question for counsel.",
            [],
            ["ts_5", "ts_rhc6", "ts_rhc10"],
            "Add the applicable Schedule HR Medicaid and RHC periods, including the until-audit-resolved extension.",
            True,
        )
    return finding(
        "Medicaid and rural health clinic record retention",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "medium",
        "The district operates a rural health clinic, but the records policy does not mention Medicaid or clinic retention. Local Schedule HR sets 5 years from service or until audits are resolved for Medicaid provider records, 6 years for freestanding RHCs, and 10 years for hospital-based RHCs. Those periods can be longer than the CAH six-year floor. Part 3 hospital rows were not in the excerpt and are not used here.",
        ["cah_retain"],
        ["ts_rhc6", "ts_rhc10", "ts_5"],
        "Add a Medicaid and RHC retention row, and identify whether the clinic is freestanding or hospital-based.",
        True,
    )


def eval_consent(text, anchor):
    bad = re.search(
        r"(release|disclos\w*).{0,50}without (the )?(patient's |written )?consent.{0,40}(treatment|payment|operations|TPO|any purpose)"
        r"|no consent (is |will be )?required for (release|disclosure)"
        r"|consent is not required to release",
        text,
        re.I,
    )
    if bad:
        quote = quote_at(text, bad.start(), 40)
        return finding(
            "CAH release of clinical information",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "high",
            "The quoted text allows release without patient consent for purposes that may be permitted by HIPAA but are not required by law. 42 CFR 485.638(b)(3) says the patient's written consent is required for release of information not required by law. Written policies must also govern use and removal of records and the conditions for release. This CAH condition can be stricter than HIPAA's permissive disclosures. Counsel should reconcile the privacy policy with the condition of participation rather than treating HIPAA permission as consent.",
            ["cah_consent", "cah_release", "cah_conf"],
            [],
            "Require written patient consent for release that is not required by law, and list the legal duties that authorize release without that consent.",
            True,
        )
    evidence = search_quote(
        text,
        [
            r"written consent",
            r"patient'?s consent",
            r"authorization",
            r"release of information",
            r"conditions for the release",
        ],
        6,
    )
    if evidence and re.search(r"consent|authorization", text, re.I):
        return finding(
            "CAH release of clinical information",
            ensure_plan_quote(text, evidence, anchor),
            "overlap",
            "none",
            "The document addresses consent or authorization for release. That is the right topic under 42 CFR 485.638(b)(3), which requires the patient's written consent for release of information not required by law, and under subsection (b)(2), which requires written policies on use, removal, and release. HIPAA permits some disclosures without authorization. Those permissions do not, by themselves, show the release is required by law. Counsel should read the two regimes together.",
            ["cah_consent", "cah_release", "impermissible"],
            [],
            "State expressly that CAH record release not required by law needs the patient's written consent, even if HIPAA would permit the disclosure.",
            True,
        )
    return finding(
        "CAH release of clinical information",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "high",
        "The policy does not state that the patient's written consent is required to release CAH clinical information that the law does not require to be released. 42 CFR 485.638(b)(2) and (b)(3) require written policies on use, removal, and release, and require that consent. Confidentiality safeguards against loss, destruction, or unauthorized use are a separate required standard.",
        ["cah_consent", "cah_release", "cah_conf"],
        [],
        "Add a release rule that requires written consent unless a specific law requires the release, and name the policy owner for removals.",
        True,
    )


def eval_proposed_misstatement(text, anchor):
    patterns = [
        (
            r"(72\s*hours?).{0,100}(required by|HIPAA requires|Security Rule requires|45\s*C\.?F\.?R\.?\s*164\.308)",
            "72-hour restoration stated as a current HIPAA requirement",
        ),
        (
            r"(required by|HIPAA requires|Security Rule requires).{0,100}(72\s*hours?)",
            "72-hour restoration stated as a current HIPAA requirement",
        ),
        (
            r"(24\s*hours?).{0,80}(contingency plan).{0,40}(required by HIPAA|Security Rule)",
            "24-hour contingency-activation notice stated as current law",
        ),
        (
            r"(HIPAA|Security Rule).{0,60}(requires|required).{0,40}(at least once every 12 months|every 12 months)",
            "12-month review cycle stated as a current Security Rule mandate",
        ),
    ]
    for pattern, reason in patterns:
        match = re.search(pattern, text, re.I)
        if not match:
            continue
        quote = quote_at(text, match.start(), 40)
        return finding(
            "Proposed Security Rule stated as current law",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "medium",
            "The quoted text treats a proposed Security Rule figure as current law (%s). The 2025 NPRM, 90 FR 898, is proposed only and not in force. Current contingency standards require procedures to restore any loss of data and to operate in emergency mode, but the retrieved in-force text does not set a 72-hour restoration duty or a 24-hour business-associate contingency notice. Do not cite the NPRM as a present violation or as a present safe harbor."
            % reason,
            ["nprm_status", "nprm_72", "disaster", "emode"],
            [],
            "Relabel the 72-hour, 24-hour, or 12-month figure as an internal target or as a proposed rule, and cite the in-force Security Rule for the legal duty.",
            True,
        )
    return None


def eval_nprm_note(text, anchor):
    return finding(
        "Proposed HIPAA Security Rule is not current law",
        ensure_plan_quote(text, anchor, anchor),
        "applicability_question",
        "low",
        "The 2025 HIPAA Security Rule NPRM is proposed only, comment period closed March 7, 2025, and no final rule was found as of the corpus date December 9, 2026. It is not a gap that this policy omits 72-hour restoration of critical systems, 24-hour business-associate notice of contingency-plan activation, a written security-official designation, 12-month sanction or audit-policy reviews, 30-day new-workforce training, monthly backup test restorations, or the proposed log-scope list. Current law still requires backup, restoration, emergency mode, incident response, unique user identification, and activity review. A voluntary internal target may be stricter than current law without making the NPRM binding.",
        ["nprm_status", "nprm_72", "nprm_24", "nprm_train", "backup", "disaster"],
        [],
        "Track the NPRM separately from the compliance manual. Do not rewrite policies as if the proposal were in force, and do not drop an in-force safeguard because the NPRM has not been finalized.",
        True,
    )


def eval_future_access(text, anchor):
    has = re.search(
        r"form and format|readily producible|patient portal|electronic (copy|access)|right of access",
        text,
        re.I,
    )
    if has:
        quote = search_quote(
            text,
            [r"form and format", r"readily producible", r"right of access", r"electronic copy"],
            4,
        )
        return finding(
            "Access form and format, including amendments not yet effective",
            ensure_plan_quote(text, quote, anchor),
            "consistent",
            "none",
            "The document addresses the form or format of access. The 2024 part 2 preamble describes the existing HIPAA right of access to PHI in a designated record set. A 2026 final rule discusses access in the form and format requested if readily producible, but that rule is not effective until January 19, 2027, with a compliance date of July 19, 2027, and was not yet in the eCFR text as of December 7, 2026. It is not a current-law violation analysis. The same preamble says a covered entity is not expected to accept unacceptable security risk when fulfilling access.",
            ["part2_access", "access_form", "access_prod", "access_status", "access_risk"],
            [],
            "Keep offering access in the requested form and format when readily producible, and calendar the 2027 compliance date without calling the amendment current law today.",
            True,
        )
    return finding(
        "Access form and format, including amendments not yet effective",
        ensure_plan_quote(text, anchor, anchor),
        "applicability_question",
        "low",
        "The 2026 coordinated-care final rule discusses access in the form and format requested if readily producible. It is final but not yet effective: effective January 19, 2027, compliance July 19, 2027, and not yet reflected in the eCFR text as of December 7, 2026. Failure to recite that clarification is not reported as a current violation. The existing right of access to PHI in a designated record set is described in the 2024 part 2 preamble and is a separate current-topic check. A covered entity need not accept an access method that creates unacceptable risk to ePHI.",
        ["access_status", "access_note", "access_form", "access_risk", "part2_access"],
        [],
        "Do not treat the 2027 form-and-format clarification as a present deficiency. Plan a policy update before the compliance date, and keep a security screen for unsafe transmission methods.",
        True,
    )


def operates_part2(text):
    if re.search(
        r"does not (operate|maintain|run) (a )?(federally assisted )?(substance use|part\s*2)"
        r"|not a part\s*2 program|no part\s*2 program",
        text,
        re.I,
    ):
        return False
    if re.search(
        r"(operates|maintains|is) (a )?(federally assisted )?(substance use disorder|part\s*2) program"
        r"|this (district|hospital|facility) is a part\s*2 program",
        text,
        re.I,
    ):
        return True
    return None


def detect_types(text, filename):
    head = (filename + "\n" + "\n".join(text.splitlines()[:40])).lower()
    types = set()
    strong = {
        "privacy": [
            r"privacy (policy|manual|policies|procedures)",
            r"notice of privacy practices",
            r"uses and disclosures of (protected health information|phi)",
        ],
        "baa": [
            r"business associate (agreement|contract|addendum)",
            r"\bbaa\b",
        ],
        "sanctions": [
            r"sanction[s]? policy",
            r"workforce sanction",
            r"disciplinary action policy",
        ],
        "authentication": [
            r"(user identification|authentication|password|access control) policy",
            r"unique user",
        ],
        "audit": [
            r"audit (log|logging|trail|review)",
            r"information system activity review",
            r"log review policy",
        ],
        "workstation": [
            r"workstation (use|security|policy)",
            r"device and media",
            r"mobile device policy",
        ],
        "breach": [
            r"breach notification",
            r"notification of (a )?breach",
            r"breach of (unsecured|system security)",
        ],
        "incident": [
            r"security incident (response|policy|procedure)",
            r"incident response (policy|plan|procedure)",
        ],
        "backup": [
            r"(data )?backup (policy|plan|procedure)",
            r"retrievable exact copies",
        ],
        "contingency": [
            r"contingency plan",
            r"disaster recovery",
            r"emergency mode",
        ],
        "records": [
            r"(medical|clinical|health) records? (retention|policy|destruction)",
            r"records retention",
            r"destruction of (medical|clinical|health)? ?records",
            r"patient access",
            r"right of access",
            r"clinical records",
        ],
    }
    for key, patterns in strong.items():
        blob = filename + "\n" + text
        for pattern in patterns:
            if re.search(pattern, blob, re.I):
                types.add(key)
                break
    if re.search(r"hipaa security|information security (policy|manual|program)|security policies and procedures", head, re.I):
        types.update(SECURITY_TYPES)
    if re.search(r"privacy manual|hipaa privacy", head, re.I):
        types.add("privacy")
    # Weak counts, full text, so a sectional manual is still detected.
    weak = {
        "privacy": (r"protected health information|\bphi\b|minimum necessary", 4),
        "baa": (r"business associate", 3),
        "sanctions": (r"\bsanction", 2),
        "authentication": (r"password|unique user|authentication", 3),
        "audit": (r"audit log|audit trail|activity review", 2),
        "workstation": (r"workstation|laptop", 3),
        "breach": (r"\bbreach\b", 3),
        "incident": (r"security incident", 2),
        "backup": (r"\bbackup\b|\bback-up\b", 3),
        "contingency": (r"contingency|disaster recovery|emergency mode", 2),
        "records": (r"medical record|retention period|destruction", 3),
    }
    for key, (pattern, threshold) in weak.items():
        if len(re.findall(pattern, text, re.I)) >= threshold:
            types.add(key)
    return types


def anchor_for(text, types):
    patterns = []
    mapping = {
        "privacy": r"privacy",
        "baa": r"business associate",
        "sanctions": r"sanction",
        "authentication": r"authentication|password|identification",
        "audit": r"audit",
        "workstation": r"workstation|device",
        "breach": r"breach",
        "incident": r"incident",
        "backup": r"backup",
        "contingency": r"contingency|disaster|emergency",
        "records": r"record|retention|access",
    }
    for key in POLICY_LABELS:
        if key[0] in types:
            patterns.append(mapping[key[0]])
    if patterns:
        quote = heading_quote(text, patterns)
        if quote:
            return quote
    return first_quote(text)


def specs_for(types):
    """Presence requirements relevant to the detected policy types."""
    sec = list(SECURITY_TYPES)
    specs = []

    def add(spec):
        needed = set(spec["types"])
        if needed.intersection(types):
            specs.append(spec)

    add({
        "types": sec,
        "topic": "Security management risk analysis",
        "evidence": [r"risk analysis", r"risk assessment", r"risks and vulnerabilities"],
        "defer": [r"(see|refer to|addressed in).{0,80}risk analysis"],
        "fed": ["risk_analysis", "smp", "cia"],
        "tex": [],
        "min_words": 6,
        "miss_severity": "high",
        "analysis_ok": "The quoted text addresses a risk analysis or risk assessment. 45 CFR 164.308(a)(1)(ii)(A) requires an accurate and thorough assessment of risks and vulnerabilities to the confidentiality, integrity, and availability of ePHI. Risk management must then reduce risks to a reasonable and appropriate level. The quoted text does not contradict that required specification.",
        "analysis_miss": "A security policy type was detected, but the document does not describe a risk analysis. The Security Rule requires an accurate and thorough assessment of potential risks and vulnerabilities to the confidentiality, integrity, and availability of ePHI, and security measures sufficient to reduce those risks. Addressable safeguards are chosen against that analysis. This gap is under the in-force rule, not the proposed rule.",
        "action_ok": "Keep the risk analysis current and tie each addressable safeguard choice to it.",
        "action_miss": "Add or cross-reference a written risk analysis covering confidentiality, integrity, and availability of ePHI, and a risk-management step.",
        "action_wrong": "Correct the statement that conflicts with the required risk analysis.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": sec + ["privacy"],
        "topic": "Workforce sanctions",
        "evidence": [r"\bsanction", r"disciplinary action", r"corrective action", r"progressive discipline"],
        "wrong": [
            (r"(no|not) (apply|impose|use) sanction", "sanctions are not applied"),
            (r"sanctions (will|shall) not be (applied|imposed)", "sanctions will not be applied"),
            (r"workforce (members|violations) (are|will be) not (disciplin|sanction)", "workforce violations are not sanctioned"),
        ],
        "fed": ["sanction", "workforce_comply"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text provides for sanctions or discipline. The Security Rule requires the covered entity to apply appropriate sanctions against workforce members who fail to comply with its security policies and procedures. The in-force standard does not prescribe a 12-month review; that frequency appears only in the proposed rule and is not treated as current law.",
        "analysis_miss": "The document does not say that appropriate sanctions are applied when workforce members violate security policies. That sanction specification is required, not addressable. Ensuring workforce compliance is also a general Security Rule duty. A proposed 12-month review of sanction procedures is not current law and is not the basis of this gap.",
        "action_ok": "Keep applying documented sanctions to security-policy violations, including by management.",
        "action_miss": "Add a sanction standard that requires appropriate sanctions for failures to follow security policies, and name who imposes them.",
        "action_wrong": "Delete the waiver of sanctions and require appropriate sanctions for security-policy violations.",
        "analysis_wrong": "The quoted text says sanctions are not applied ({reason}). 45 CFR 164.308(a)(1)(ii)(C) requires appropriate sanctions against workforce members who fail to comply with security policies and procedures. A policy that refuses sanctions misstates a required specification.",
    })
    add({
        "types": sec,
        "topic": "Assigned security responsibility",
        "evidence": [r"security official", r"security officer", r"information security officer", r"\bCISO\b", r"chief information security"],
        "fed": ["sec_official"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text identifies a security official or security officer. The in-force standard requires the covered entity to identify the security official responsible for developing and implementing the policies and procedures required by the Security Rule. The proposed rule would require identification in writing and a broader technical-control charge. That writing mandate is proposed only and is not used to score this item.",
        "analysis_miss": "The security policy does not identify the security official. 45 CFR 164.308(a)(2) requires identification of the official responsible for development and implementation of the Security Rule policies and procedures. The proposed requirement to identify that official in writing is not in force. Silence in this document is still a gap under the current identification standard unless another in-force policy names the official.",
        "action_ok": "Name the security official in the policy or in a cited companion document.",
        "action_miss": "Identify the security official by office, and do not treat the proposed written-designation amendment as the current standard.",
        "action_wrong": "Correct the assignment of security responsibility.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": ["authentication"],
        "topic": "Unique user identification",
        "evidence": [r"unique (user|login|identifier|id|name)", r"unique name and/or number", r"individual account"],
        "wrong": [
            (r"shared (passwords|logins|log-ins|accounts|credentials) (are|is|may be) (permitted|allowed|used)", "shared credentials are permitted"),
            (r"generic (accounts?|logins?) (are|may be) (used|permitted)", "generic accounts are permitted"),
            (r"passwords may be shared", "passwords may be shared"),
            (r"unique (user )?(ids?|identifiers?|names?) (are|is) not required", "unique identifiers are not required"),
        ],
        "fed": ["unique_id", "authn", "user_def"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text assigns unique user identification. That matches the required implementation specification to assign a unique name and/or number for identifying and tracking user identity, and it supports the separate duty to verify that a person seeking access is the one claimed. A user, in the rule, is a person or entity with authorized access.",
        "analysis_miss": "The authentication policy does not require a unique name or number for each user. Unique user identification is a required implementation specification, not an addressable one. Person or entity authentication is a separate standard: procedures must verify that the person or entity seeking access is the one claimed.",
        "action_ok": "Continue to prohibit shared credentials and keep unique identifiers for tracking.",
        "action_miss": "Require a unique user name or number for every person who accesses ePHI, and prohibit shared logins.",
        "action_wrong": "The quoted text allows shared or generic access or waives unique identification ({reason}). That conflicts with the required unique-user specification used to identify and track user identity.",
        "wrong_severity": "high",
    })
    add({
        "types": ["authentication"],
        "topic": "Passwords and log-in monitoring",
        "evidence": [r"password", r"log-?in monitor", r"failed log-?in"],
        "wrong": [
            (r"passwords? (need not|do not need to) be (changed|safeguarded|unique)", "password safeguards are waived"),
            (r"write (the )?password.{0,20}(on|near) the (workstation|monitor|screen)", "passwords may be written at the workstation"),
        ],
        "fed": ["password_mgmt", "password_def", "login_mon", "addr_impl"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text addresses passwords or log-in monitoring. Password management and log-in monitoring are addressable. If implemented, they should cover creating, changing, and safeguarding passwords, and monitoring log-in attempts and reporting discrepancies. A password is confidential authentication information composed of a string of characters. Addressable does not mean optional without a documented decision.",
        "analysis_miss": "The authentication policy does not address password management or log-in monitoring. Both are addressable. The entity must implement them if reasonable and appropriate, or document why they are not and implement an equivalent alternative if that is reasonable and appropriate. Silence is not the documentation the flexibility rule describes.",
        "action_ok": "Keep procedures for creating, changing, and safeguarding passwords, and for reporting log-in discrepancies.",
        "action_miss": "Add password procedures and log-in monitoring, or document why each is not reasonable and appropriate and what equivalent alternative is used.",
        "action_wrong": "Remove the waiver of password safeguards ({reason}) or document a specific equivalent alternative under the addressable rule.",
    })
    add({
        "types": ["authentication", "workstation"],
        "topic": "Automatic logoff and encryption",
        "evidence": [r"log-?off", r"session timeout", r"inactivity", r"encrypt"],
        "wrong": [
            (r"(shall|will|must) not encrypt", "the policy forbids encryption"),
            (r"encryption (is|will be) (never|not) (used|implemented) and (no|an) equivalent", "encryption is refused without an equivalent"),
        ],
        "fed": ["logoff", "encrypt", "addr_doc", "addr_impl"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text addresses automatic logoff, session timeout, or encryption. Both encryption and decryption, and automatic logoff after a predetermined time of inactivity, are addressable. Implementing them is consistent with the specification. The choice still has to be reasonable and appropriate in the environment. Transmission security is a separate standard when ePHI moves across a network.",
        "analysis_miss": "The policy does not mention automatic logoff or encryption of ePHI. Both are addressable, not required in every environment. If they are not implemented, the entity must document why they are not reasonable and appropriate and implement an equivalent alternative if reasonable and appropriate. A bare omission does not supply that documentation.",
        "action_ok": "Keep the timeout and encryption controls, and record the risk basis for any system that cannot use them.",
        "action_miss": "Either implement inactivity logoff and encryption, or document the addressable decision and any equivalent alternative.",
        "action_wrong": "The policy forbids encryption or an equivalent ({reason}). That is not the addressable process, which requires implementation if reasonable and appropriate, or a documented reason plus an equivalent alternative.",
    })
    add({
        "types": ["authentication", "contingency"],
        "topic": "Emergency access to ePHI",
        "evidence": [r"emergency access", r"break-?glass", r"access during an emergency"],
        "fed": ["emerg_access", "emode"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text provides an emergency-access or break-glass path. The Security Rule requires procedures for obtaining necessary ePHI during an emergency. That is distinct from the emergency-mode operation plan, which covers continuation of critical business processes while operating in emergency mode. Both can appear in one contingency procedure if each duty is stated.",
        "analysis_miss": "No emergency-access procedure is stated. 45 CFR 164.312(a)(2)(ii) requires procedures for obtaining necessary ePHI during an emergency. That required specification is not the same as a general disaster-recovery narrative, and it is not supplied by the proposed 72-hour restoration target, which is not in force.",
        "action_ok": "Keep a tested break-glass or emergency-access procedure that still identifies the user.",
        "action_miss": "Add a procedure for obtaining necessary ePHI during an emergency, including who may invoke it and how the access is audited afterward.",
        "action_wrong": "Correct the emergency-access statement.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": ["authentication", "sanctions", "privacy"],
        "topic": "Access authorization, modification, and termination",
        "evidence": [r"access authorization", r"role-based", r"least privilege", r"terminat\w* access", r"grant(ing)? access"],
        "wrong": [
            (r"(do not|don't|never) terminat\w* access", "access is not terminated"),
            (r"access (continues|remains) after (termination|separation)", "access continues after separation"),
        ],
        "fed": ["access_auth", "access_mod", "termination", "clearance", "iam_std"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text addresses granting, changing, or ending access. Access authorization and access establishment and modification are addressable. Termination procedures are addressable and cover ending access when employment or another arrangement ends, or when a clearance decision requires it. Access policies must still be consistent with the Privacy Rule.",
        "analysis_miss": "The policy does not state how access is granted, changed, or removed. Authorization and modification are addressable. Termination of access when employment or another arrangement ends is addressable and should be implemented or expressly replaced with a documented equivalent. Workforce clearance asks whether the member's access to ePHI is appropriate.",
        "action_ok": "Keep role-based granting and same-day or prompt termination of access when the arrangement ends.",
        "action_miss": "Add procedures to grant, document, review, modify, and terminate access, including when employment ends.",
        "action_wrong": "The quoted text leaves access in place after the arrangement ends ({reason}). That misses the termination specification.",
    })
    add({
        "types": ["audit"],
        "topic": "Information system activity review and audit controls",
        "evidence": [r"audit log", r"audit trail", r"activity review", r"access report", r"log review"],
        "wrong": [
            (r"(audit logs?|activity) (need not|will not|are not) (be )?review", "activity records are not reviewed"),
            (r"no audit (logs?|controls?|trails?)", "audit controls are disclaimed"),
        ],
        "fed": ["activity_review", "audit_ctl", "login_mon"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text provides for audit logs or review of system activity. The Security Rule requires procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports, and technical audit controls that record and examine activity in systems that contain or use ePHI. The proposed rule's longer log list and 12-month policy test are not current requirements.",
        "analysis_miss": "The audit policy does not require regular review of audit logs, access reports, or security incident tracking reports. Information system activity review is required. Audit controls that record and examine activity in systems containing ePHI are also required. A proposed specification listing firewall logs, anti-malware logs, and a 12-month maintenance test is not in force and is not the gap.",
        "action_ok": "Keep a stated review frequency and a record of who reviews the logs.",
        "action_miss": "Require audit controls and a regular review of audit logs, access reports, and security incident tracking reports, and document the review.",
        "action_wrong": "The quoted text waives audit review or audit controls ({reason}). Both activity review and audit controls are required specifications or standards.",
    })
    add({
        "types": ["workstation"],
        "topic": "Workstation use and workstation security",
        "evidence": [r"workstation", r"laptop", r"physical safeguard", r"screen (privacy|lock)"],
        "wrong": [
            (r"laptops? (are|is) not (a )?workstation", "laptops are excluded from workstations"),
            (r"workstations? may be used for any purpose", "workstation functions are unrestricted"),
            (r"no (physical )?restrictions on workstation", "workstation access is unrestricted"),
        ],
        "fed": ["ws_use", "ws_sec", "ws_def"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text addresses workstation use or safeguards. The standard requires policies that specify proper functions, how those functions are performed, and the physical surroundings of workstations that can access ePHI, plus physical safeguards that restrict access to authorized users. The definition includes a laptop or desktop or any similar device, and electronic media stored nearby.",
        "analysis_miss": "The workstation policy does not specify functions, manner of performance, surroundings, or physical safeguards. Both workstation use and workstation security are standards, not addressable options. A workstation includes a laptop or desktop or similar device, and media in its immediate environment. Excluding laptops would misstate that definition.",
        "action_ok": "Keep class-of-workstation rules that cover laptops and nearby media, not only desktop PCs in the facility.",
        "action_miss": "Specify permitted functions, how they are performed, physical surroundings, and safeguards that limit workstation access to authorized users, including laptops.",
        "action_wrong": "The quoted text conflicts with the workstation standard or definition ({reason}). Laptops are workstations, and functions and physical access must be specified and restricted.",
    })
    add({
        "types": ["workstation", "records"],
        "topic": "Device and media disposal and re-use",
        "evidence": [r"dispos", r"sanitiz", r"media re-?use", r"wipe", r"render.{0,20}unreadable", r"non-retrievable"],
        "wrong": [
            (r"(reuse|re-use).{0,40}without (wiping|clearing|removing|sanitiz)", "media are reused without clearing ePHI"),
            (r"(throw away|discard|donate).{0,30}(without|before) (wiping|sanitiz|clearing)", "media leave without sanitization"),
        ],
        "fed": ["disposal", "media_reuse", "device_std"],
        "tex": ["ts_medium"],
        "miss_severity": "high",
        "analysis_ok": "The quoted text addresses disposal, sanitization, or removal of ePHI from media. Disposal and media re-use are required implementation specifications. Policies must govern receipt, removal, and movement of hardware and electronic media that contain ePHI. Retention duties apply regardless of medium, so destruction of a paper copy does not by itself authorize deletion of the electronic record before its retention period.",
        "analysis_miss": "The policy does not state how ePHI is removed before media are reused or finally disposed of. Both disposal and media re-use are required. Device and media controls also cover movement of hardware and media into, out of, and within a facility. Accountability for movements, and a backup before movement when needed, are addressable.",
        "action_ok": "Keep a sanitization method that renders ePHI unrecoverable before reuse, disposal, or donation.",
        "action_miss": "Add required disposal and media re-use procedures, and an addressable decision on movement logs and pre-move backups.",
        "action_wrong": "The quoted text reuses or discards media without removing ePHI ({reason}). Media re-use and final disposition controls are required.",
    })
    add({
        "types": ["incident", "breach"],
        "topic": "Security incident response and reporting",
        "evidence": [r"security incident", r"incident response", r"mitigat"],
        "wrong": [
            (r"(need not|not required to) (document|respond to) (a )?security incident", "incident response is waived"),
            (r"security incidents (need not|do not) (be )?document", "incidents are not documented"),
        ],
        "fed": ["incident_resp", "sec_inc_def", "inc_not_breach"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text addresses responding to security incidents. The required specification is to identify and respond to suspected or known incidents, mitigate harmful effects to the extent practicable, and document incidents and their outcomes. A proposed duty to eradicate root causes is not in force. An incident can exist even when the event is not a breach of unsecured PHI.",
        "analysis_miss": "The document does not state how suspected or known security incidents are identified, mitigated, and documented. That response-and-reporting specification is required. The definition includes attempts and interference with system operations. Root-cause eradication and a 12-month test of the incident plan appear in the proposed rule only and are not the missing current duty.",
        "action_ok": "Keep a single path that documents every suspected incident and escalates breaches into the notice procedure.",
        "action_miss": "Add steps to identify, respond, mitigate, and document suspected and known security incidents and their outcomes.",
        "action_wrong": "The quoted text waives incident response or documentation ({reason}). Those duties are required.",
    })
    add({
        "types": ["backup", "contingency"],
        "topic": "Data backup of ePHI",
        "evidence": [r"backup", r"back-up", r"retrievable", r"exact cop"],
        "wrong": [
            (r"backup (is|are) (optional|not required)", "backups are described as optional"),
            (r"(need not|not required to) (back up|backup|maintain backups)", "backups are waived"),
        ],
        "fed": ["backup", "integrity", "backup_move"],
        "tex": ["ts_elec"],
        "miss_severity": "high",
        "analysis_ok": "The quoted text provides for backups. The data backup plan is required: procedures to create and maintain retrievable exact copies of ePHI. Integrity policies must protect ePHI from improper alteration or destruction. A proposed duty to verify each copy and to test-restore a sample monthly is not in force. An internal verification step can still be consistent with the current exact-copy duty. Electronic records must remain readable for the retention period, including the hardware and software needed to access them, under the Schedule HR general rule.",
        "analysis_miss": "No data-backup procedure is stated. A required contingency specification is to create and maintain retrievable exact copies of ePHI. Calling backup optional would be a wrong value, not a permitted addressable waiver. The proposed monthly restoration test and copy-verification specification are not current law. Schedule HR still expects electronic records, however stored, to remain accessible for the retention period.",
        "action_ok": "Keep restorable exact copies, and test restoration as an internal control without labeling the proposed monthly rule as current HIPAA.",
        "action_miss": "Add procedures to create and maintain retrievable exact copies of ePHI, and protect those copies from unauthorized alteration.",
        "action_wrong": "The quoted text makes backup optional ({reason}). The data backup plan is a required implementation specification.",
    })
    add({
        "types": ["contingency", "backup"],
        "topic": "Disaster recovery and emergency mode",
        "evidence": [r"disaster recovery", r"restore", r"emergency mode", r"downtime procedure"],
        "wrong": [
            (r"(disaster recovery|emergency mode) (is|are) (optional|not required)", "disaster recovery or emergency mode is optional"),
            (r"(will not|need not) restore (any )?loss of data", "restoration of lost data is refused"),
        ],
        "fed": ["disaster", "emode", "criticality"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text addresses restoration or emergency operations. Disaster recovery and emergency-mode operation are required. The in-force disaster-recovery specification is to restore any loss of data. It does not set a 72-hour deadline. The 72-hour critical-system target is in the proposed rule only. An internal recovery-time objective may be stricter than current law if it is not mislabeled as a present HIPAA mandate. Criticality analysis is addressable and supports the order of restoration.",
        "analysis_miss": "The contingency policy does not state procedures to restore lost data and to continue critical processes in emergency mode. Both are required. Applications and data criticality analysis is addressable. A 72-hour restoration duty is proposed only and is not the missing requirement. Facility access in support of restoration is a separate addressable physical safeguard.",
        "action_ok": "Keep restoration and emergency-mode procedures, and label any 72-hour target as internal unless a final rule makes it binding.",
        "action_miss": "Add a disaster-recovery procedure to restore any loss of data and an emergency-mode procedure for critical processes that protect ePHI.",
        "action_wrong": "The quoted text treats restoration or emergency mode as optional ({reason}). Both are required specifications.",
    })
    add({
        "types": ["contingency"],
        "topic": "Contingency plan testing and criticality",
        "evidence": [r"test(ing)? (and|&) revis", r"periodic test", r"tabletop", r"criticality"],
        "fed": ["test_rev", "criticality", "addr_doc"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text addresses testing or criticality. Periodic testing and revision of contingency plans, and an applications and data criticality analysis, are addressable. Implementing them is consistent with the specifications. The proposed rule's annual test and 72-hour restore are not the current measure of compliance.",
        "analysis_miss": "The contingency policy does not mention periodic testing and revision, or a criticality analysis. Both are addressable. If they are not reasonable and appropriate, the entity must document why and adopt an equivalent alternative if reasonable and appropriate. Absence of that documentation is the gap. An annual test frequency in the NPRM is not current law.",
        "action_ok": "Keep a periodic test and a criticality ranking that drives restore order.",
        "action_miss": "Add periodic testing and revision, and a criticality analysis, or document the addressable decision and any equivalent.",
        "action_wrong": "Correct the testing statement.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": ["baa", "breach"],
        "topic": "Business associate assurances and incident reporting",
        "evidence": [r"business associate", r"satisfactory assurance", r"subcontractor"],
        "wrong": [
            (r"business associate (need not|is not required to) report (a )?security incident", "the associate need not report security incidents"),
            (r"no written (contract|agreement) (is|will be) required", "no written agreement is required"),
            (r"subcontractors (need not|are not required to) (agree|sign|contract)", "subcontractors are excused"),
        ],
        "defer": [r"(see|refer to|addressed in).{0,80}business associate"],
        "fed": ["ba_permit", "ba_assurances", "ba_written", "ba_report", "ba_sub"],
        "tex": ["h285", "tx_immed"],
        "miss_severity": "high",
        "analysis_ok": "The quoted text addresses business associates. A covered entity may permit a business associate to create, receive, maintain, or transmit ePHI only with satisfactory assurances, documented in a written contract or other arrangement. The contract must require reporting of security incidents, including breaches, and downstream subcontractors must agree to the same safeguards. A hospital district may contract with public or private entities under Health & Safety Code section 285.091. A proposed 24-hour contingency-activation notice is not a current contract term.",
        "analysis_miss": "The document does not obtain written satisfactory assurances or require security-incident reporting by business associates. Those are current duties when a business associate handles ePHI. Subcontractors must be bound as well. Texas chapter 521 requires a person who maintains computerized data it does not own to notify the owner immediately after discovering a breach of system security. Whether that sentence reaches every vendor is a counsel question. The proposed 24-hour contingency notice is not a current omission.",
        "action_ok": "Keep written assurances, subcontractor flow-down, and incident reporting that is broader than breach reporting.",
        "action_miss": "Use a written business associate contract with safeguard assurances, subcontractor flow-down, and a duty to report security incidents including breaches.",
        "action_wrong": "The quoted text waives a written assurance, incident reporting, or subcontractor flow-down ({reason}). Those are current conditions for permitting a business associate to handle ePHI.",
    })
    add({
        "types": ["privacy"],
        "topic": "Minimum necessary standard",
        "evidence": [r"minimum necessary", r"need to know", r"role-based access"],
        "wrong": [
            (r"minimum necessary (does not apply|is not required|will not be applied)", "minimum necessary is waived"),
        ],
        "fed": ["min_nec", "min_nec_pol", "workforce_sec"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text limits access to a need-to-know or minimum-necessary standard. The omnibus preamble states that the Privacy Rule requires reasonable efforts to limit access to persons who need it, and requires covered entities to define in their policies how the standard applies to their uses and disclosures. Workforce-security procedures must give appropriate access and keep others from obtaining ePHI.",
        "analysis_miss": "The privacy policy does not define how the minimum necessary standard applies. The omnibus preamble says covered entities must determine and define that application in their policies, and must limit access to persons or classes who need protected health information for their duties. Role-based access is one way to do that. The full regulatory text of the minimum-necessary section was not in the retrieved eCFR excerpt.",
        "action_ok": "Keep role definitions that state which classes of workforce members may use or disclose which categories of PHI.",
        "action_miss": "Define, in the policy, how minimum necessary applies to uses, disclosures, and workforce access.",
        "action_wrong": "The quoted text waives minimum necessary ({reason}). The preamble says the standard must be defined in policies and applied to workforce access.",
    })
    add({
        "types": ["privacy", "records"],
        "topic": "Individual access to health records",
        "evidence": [r"right of access", r"patient access", r"access to (their|his or her|the patient's) (medical|health|phi|records)", r"inspect and (obtain|copy)", r"copy of (the )?(medical|health) record"],
        "wrong": [
            (r"(patients?|individuals?) (have|has) no right (of access|to (inspect|copy|access))", "the right of access is denied"),
            (r"will not (provide|allow) (patients?|individuals?) access", "patient access is refused"),
        ],
        "fed": ["part2_access", "part2_phi", "cah_staff"],
        "tex": [],
        "miss_severity": "high",
        "analysis_ok": "The quoted text provides a path for the individual to access records. The 2024 part 2 preamble states that the HIPAA Privacy Rule established a right of access to PHI in a designated record set, including part 2 records held by a covered entity in that set. The CAH rule also requires records to be readily accessible and a designated professional-staff member to keep them complete. The 2027 form-and-format amendments are not the measure used here.",
        "analysis_miss": "The policy does not state an individual right of access to health records. The retrieved 2024 preamble describes that HIPAA right for PHI in a designated record set, including part 2 records received by a covered entity. CAH records must be readily accessible. The 2026 final rule's form-and-format clarification is not yet effective and is not the basis of this gap. Regulatory text of 45 CFR 164.524 itself was not in the excerpts.",
        "action_ok": "Keep a written access path, including a way to reach records when the requestor is the individual or a recognized personal representative.",
        "action_miss": "Add a patient-access procedure for the designated record set, and note that 45 CFR 164.524's full text was not available in this corpus and must be checked by counsel.",
        "action_wrong": "The quoted text denies individual access ({reason}). That conflicts with the right of access described in the retrieved preamble and with the CAH duty to keep records readily accessible.",
    })
    add({
        "types": ["records"],
        "topic": "CAH clinical records system and designated staff",
        "evidence": [r"clinical records", r"medical records system", r"designated (member|custodian|officer)", r"health information management", r"\bHIM\b"],
        "fed": ["cah_system", "cah_staff", "cah_conf"],
        "tex": ["ts_medium"],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text describes a clinical records system or a designated custodian. A CAH must maintain a clinical records system under written policies and procedures, and a designated professional-staff member must keep records complete, accurate, readily accessible, and systematically organized. Confidentiality safeguards against loss, destruction, or unauthorized use are part of the same condition. Retention applies regardless of medium.",
        "analysis_miss": "The records policy does not identify a clinical records system or a designated professional-staff member responsible for it. 42 CFR 485.638 requires both, plus safeguards against loss, destruction, or unauthorized use. Schedule HR applies the retention period regardless of medium. This is a CAH condition of participation, separate from chapter 281, which may not apply.",
        "action_ok": "Name the designated staff member and keep the written records-system procedure current.",
        "action_miss": "State that the CAH keeps a written clinical records system and name the professional-staff member responsible for completeness and access.",
        "action_wrong": "Correct the records-system statement.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": sec + ["privacy", "breach"],
        "topic": "Security awareness training",
        "evidence": [r"security awareness", r"workforce training", r"train(ing|ed).{0,30}(workforce|staff|employees)"],
        "fed": ["training", "malware", "train_breach", "train_breach2"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text requires workforce training. The Security Rule requires a security awareness and training program for all workforce members, including management. Addressable topics include security reminders, malicious software, log-in monitoring, and password management. The omnibus preamble also stresses training on what constitutes a breach and on reporting and documenting a possible breach. A proposed 30-day new-hire deadline and annual retraining mandate are not current law.",
        "analysis_miss": "The policy does not require security awareness training for the workforce. The in-force standard requires a program for all members, including management. Breach policies should also train staff on what a breach is and how to report it, as the omnibus preamble emphasizes. The proposed rule's 30-day and 12-month clocks are not current requirements and are not the gap.",
        "action_ok": "Keep training for all workforce members, including management, and include breach recognition.",
        "action_miss": "Add a security awareness program for all workforce members, including how to recognize and report a possible breach.",
        "action_wrong": "Correct the training waiver.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": sec,
        "topic": "Review and modification of security measures",
        "evidence": [r"periodic (review|evaluation)", r"review and (modify|update)", r"at least annually", r"policy review"],
        "fed": ["maintenance", "evaluation", "change_pol"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text reviews or updates security measures. The Security Rule requires review and modification of security measures as needed to keep protecting ePHI, and a periodic technical and nontechnical evaluation, initially against the standards and later when the environment changes. Policies may be changed if the changes are documented and implemented. A proposed mandatory 12-month cycle is not the current standard.",
        "analysis_miss": "The security policy does not say measures are reviewed and modified, or that a periodic evaluation is performed. Both are current duties. Changes to policies must be documented. The NPRM's 12-month maintenance cycle for several policies is proposed only and is not required to close this gap, though an annual review can satisfy the current 'as needed' and 'periodic' language if it is actually performed.",
        "action_ok": "Keep a documented periodic evaluation and update the policy when systems or threats change.",
        "action_miss": "Add a periodic evaluation and a rule that security measures and policy changes are documented and updated when conditions change.",
        "action_wrong": "Correct the statement that policies need not be maintained.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": ["authentication", "backup"],
        "topic": "Transmission security and integrity",
        "evidence": [r"transmission", r"in transit", r"integrity", r"alteration"],
        "fed": ["transmission", "integrity", "auth_ephi"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text addresses transmission security or integrity. The Security Rule requires technical measures to guard against unauthorized access to ePHI transmitted over an electronic communications network, and policies to protect ePHI from improper alteration or destruction. A mechanism to authenticate ePHI is addressable. The retrieved excerpt ends before the transmission implementation specifications, so those details are not scored.",
        "analysis_miss": "The policy does not address transmission security or integrity. Both are standards. Encryption in transit may be part of a reasonable measure, but the retrieved text does not include the transmission implementation specifications, so this finding does not invent a specific cipher or protocol. An addressable mechanism to corroborate that ePHI has not been altered should be implemented or documented as not reasonable and appropriate.",
        "action_ok": "Keep transmission and integrity controls, and document any addressable decision on electronic authentication of ePHI.",
        "action_miss": "Add transmission safeguards and integrity procedures. Have counsel check the official transmission implementation specifications, which were not in this excerpt.",
        "action_wrong": "Correct the transmission or integrity waiver.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": ["workstation", "contingency"],
        "topic": "Facility access supporting systems and restoration",
        "evidence": [r"facility access", r"physical access", r"badge", r"visitor"],
        "fed": ["facility"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text limits physical access to systems or the facility. The facility-access standard requires policies that limit physical access to electronic information systems and the facilities that house them, while still allowing properly authorized access. Contingency operations, a facility security plan, and visitor controls are addressable specifications in the same standard.",
        "analysis_miss": "The policy does not limit physical access to electronic information systems and the facility. That standard is current. Addressable pieces include contingency operations so restoration staff can enter during an emergency, a facility security plan, and visitor control. Omission of the whole standard is a gap; omission of one addressable piece needs a documented decision.",
        "action_ok": "Keep role-based facility access, including a path for restoration staff during an emergency.",
        "action_miss": "Add facility access controls that limit physical access and still allow authorized restoration and emergency-mode access.",
        "action_wrong": "Correct the facility-access statement.",
        "analysis_wrong": "{reason}",
    })
    add({
        "types": ["breach"],
        "topic": "Workforce training on breach recognition",
        "evidence": [r"train", r"workforce. {0,40}report"],
        "fed": ["train_breach", "train_breach2", "training"],
        "tex": [],
        "miss_severity": "medium",
        "analysis_ok": "The quoted text trains the workforce on breach duties. The omnibus preamble emphasizes that workforce members must know what constitutes a breach and the procedures for reporting, analyzing, and documenting a possible breach. That sits alongside the Security Rule training standard. A proposed 30-day deadline for new workforce members is not current law.",
        "analysis_miss": "The breach policy does not require workforce training on what a breach is or how to report one. The omnibus preamble treats that training as important to the breach-notification program, and the Security Rule requires a security awareness program for all workforce members including management. The proposed 30-day new-hire clock is not the current gap.",
        "action_ok": "Keep breach-recognition training for the people who discover and escalate incidents.",
        "action_miss": "Train workforce members on what constitutes a breach and how to report, analyze, and document a possible breach.",
        "action_wrong": "Correct the training statement.",
        "analysis_wrong": "{reason}",
        "evidence": [r"train\w*.{0,60}(breach|workforce|staff)", r"workforce.{0,40}(report|notify).{0,20}breach"],
    })
    add({
        "types": ["sanctions", "privacy"],
        "topic": "Cure period for violations",
        "evidence": [r"cure period", r"30-day cure", r"willful neglect"],
        "wrong": [
            (r"cure period (begins|starts) (only )?(when|after) (the )?(Department|HHS|OCR|Secretary) notif", "the cure period is said to start only when HHS notifies the entity"),
        ],
        "fed": ["cure"],
        "tex": [],
        "miss_severity": "low",
        "miss_category": "applicability_question",
        "analysis_ok": "The document mentions a cure period and does not state that the period starts only when the Department gives notice. The omnibus preamble says the 30-day cure period for violations, including willful neglect, begins on the date the entity first acquires actual or constructive knowledge of the violation. Internal audit-log clues can be a source of that knowledge.",
        "analysis_miss": "This policy does not discuss the HIPAA cure period. That is not itself a missing operational safeguard. If the policy later adds a cure clock, the omnibus preamble says the 30-day period begins when the entity first has actual or constructive knowledge of the violation, not only when the Department notifies it. This item is noted so a wrong clock is not added later.",
        "action_ok": "If a cure period is used, start it at actual or constructive knowledge, including knowledge from internal audits.",
        "action_miss": "No change is required unless the policy discusses cure. If it does, start the clock at actual or constructive knowledge.",
        "action_wrong": "The quoted text starts the cure period only when the Department notifies the entity ({reason}). The omnibus preamble says the period begins when the entity first acquires actual or constructive knowledge of the violation.",
        "attorney_miss": False,
    })
    return specs


def law_enforcement_finding(text, anchor):
    bad = re.search(
        r"delay (notice|notification).{0,40}(for any reason|at our discretion|until we choose)",
        text,
        re.I,
    )
    if bad:
        quote = quote_at(text, bad.start(), 40)
        return finding(
            "Law-enforcement delay of breach notice",
            ensure_plan_quote(text, quote, anchor),
            "conflict",
            "medium",
            "The quoted text allows a discretionary delay. The Texas excerpt allows delay of the chapter 521 notice only at the request of a law enforcement agency that determines notification will impede a criminal investigation, and notice must be given as soon as that agency determines the notification will not compromise the investigation. A self-chosen delay is not that exception. Scope-and-restoration time in subsection (b) is a separate, limited allowance.",
            ["clock"],
            ["tx_le", "tx_le2", "tx60"],
            "Limit any delay to a law-enforcement request that meets the statute, and send notice as soon as the agency says the investigation will not be compromised.",
            True,
        )
    evidence = search_quote(text, [r"law enforcement"], 4)
    if evidence:
        resumes = re.search(r"as soon as|will not compromise|no longer impede", text, re.I)
        if not resumes:
            return finding(
                "Law-enforcement delay of breach notice",
                ensure_plan_quote(text, evidence, anchor),
                "gap",
                "medium",
                "The policy mentions law enforcement but does not say notice resumes as soon as the agency determines that notification will not compromise the investigation. The Texas excerpt allows the delay only at the agency's request and requires that follow-up timing. It does not authorize an open-ended hold.",
                ["clock"],
                ["tx_le", "tx_le2"],
                "Add the resumption duty: notice goes out as soon as law enforcement determines it will not compromise the investigation.",
                True,
            )
        return finding(
            "Law-enforcement delay of breach notice",
            ensure_plan_quote(text, evidence, anchor),
            "consistent",
            "none",
            "The quoted text ties delay to law enforcement and the document also addresses when notice resumes. That tracks the Texas excerpt: delay is permitted at the request of a law enforcement agency that determines notice will impede a criminal investigation, and notice is made as soon as the agency determines it will not compromise the investigation.",
            ["clock"],
            ["tx_le", "tx_le2"],
            "Keep the delay limited to a qualifying law-enforcement request and document the request.",
            False,
        )
    return finding(
        "Law-enforcement delay of breach notice",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "low",
        "The breach policy does not mention the law-enforcement delay. Chapter 521 permits, but does not require, delay at the request of a law enforcement agency when notice would impede a criminal investigation. Omitting the option is not itself a violation, but a policy that staff will follow should not invent other delays. If the option is used, notice must resume when the agency says the investigation will not be compromised.",
        [],
        ["tx_le", "tx_le2"],
        "Add the statutory law-enforcement delay as an exception only, with the duty to notify as soon as the agency clears it.",
        False,
    )


def ba_immediate_finding(text, anchor):
    match = re.search(
        r"business associate.{0,120}(\d+)\s*(business\s+|calendar\s+)?days?"
        r"|(\d+)\s*(business\s+|calendar\s+)?days?.{0,80}business associate",
        text,
        re.I,
    )
    if match:
        number = int(match.group(1) or match.group(3))
        unit = match.group(2) or match.group(4) or ""
        quote = quote_at(text, match.start(), 40)
        if number > 10 or (unit and "business" in unit.lower() and number > 5):
            return finding(
                "Notice by a person holding data it does not own",
                ensure_plan_quote(text, quote, anchor),
                "texas_stricter",
                "medium",
                "The quoted business-associate or vendor notice period is %s days. Texas chapter 521 requires a person who maintains computerized data that includes sensitive personal information the person does not own to notify the owner or license holder immediately after discovering a breach of system security, if the information was or is reasonably believed to have been acquired by an unauthorized person. A multi-week period is hard to reconcile with 'immediately.' HIPAA business-associate timing in 45 CFR 164.410 was not in the retrieved excerpts, so this is not that federal clock. The proposed 24-hour contingency-activation notice is a different, non-binding proposal."
                % number,
                ["ba_report", "ba_broader"],
                ["tx_immed"],
                "Require prompt notice to the district on discovery, and have counsel set a contract hour that satisfies 'immediately' without pretending the proposed 24-hour contingency rule is current HIPAA.",
                True,
            )
    if re.search(r"business associate", text, re.I) and re.search(r"immediate", text, re.I):
        quote = search_quote(text, [r"immediate"], 4)
        return finding(
            "Notice by a person holding data it does not own",
            ensure_plan_quote(text, quote, anchor),
            "consistent",
            "none",
            "The document requires immediate notice in a business-associate or vendor context. That direction matches the Texas excerpt requiring a person who maintains sensitive personal information it does not own to notify the owner immediately after discovering a breach of system security. Security-incident reporting under the business-associate contract is broader than breach reporting. Federal 164.410 timing text was not retrieved.",
            ["ba_report", "ba_broader"],
            ["tx_immed"],
            "Keep immediate notice to the covered entity, and define 'discovered' so vendors cannot wait for a completed investigation.",
            True,
        )
    return finding(
        "Notice by a person holding data it does not own",
        ensure_plan_quote(text, anchor, anchor),
        "gap",
        "medium",
        "The policy does not state how quickly a vendor that holds data it does not own must notify the district. The Texas excerpt says that person shall notify the owner or license holder immediately after discovering the breach, if sensitive personal information was or is reasonably believed to have been acquired without authorization. HIPAA's business-associate deadline text was not in the corpus. Do not backfill that gap with the proposed 24-hour contingency-activation rule.",
        ["ba_report"],
        ["tx_immed"],
        "Add an immediate-notice duty for persons who maintain the district's sensitive personal information but do not own it, and confirm coverage of governmental entities under chapter 521 with counsel.",
        True,
    )


def denial_of_hipaa(text, anchor):
    match = re.search(
        r"not a (HIPAA )?covered entity|HIPAA does not apply|not subject to HIPAA|this (district|entity) is not a covered entity",
        text,
        re.I,
    )
    if not match:
        return None
    quote = quote_at(text, match.start(), 40)
    return finding(
        "Denial of HIPAA covered-entity status",
        ensure_plan_quote(text, quote, anchor),
        "conflict",
        "high",
        "The quoted text says HIPAA does not apply or that the entity is not a covered entity. The review profile is a hospital district that operates a critical access hospital and transmits health information electronically. The corpus describes a covered entity as including a health care provider who transmits health information in electronic form in connection with a standard transaction. A policy that opts out of HIPAA duties misstates that status. Counsel should confirm the electronic-transaction facts, but the compliance office's profile is that the district is a covered entity.",
        ["ce_def", "cia", "cms_no_alter"],
        [],
        "Remove the denial of covered-entity status unless counsel documents that the district truly does not transmit standard transactions, which would contradict the stated profile.",
        True,
    )


def build_applicable_rules():
    rows = [
        (
            "HIPAA Security Rule general standards, 45 CFR 164.306",
            "federal",
            "yes",
            "in_force",
            "The district is a HIPAA covered entity that creates, receives, maintains, or transmits electronic protected health information and must meet the Security Rule's general standards.",
            "cia",
        ),
        (
            "HIPAA Security Rule administrative safeguards, 45 CFR 164.308",
            "federal",
            "yes",
            "in_force",
            "Administrative safeguards, including risk analysis, sanctions, activity review, contingency planning, and business-associate assurances, apply to this covered entity.",
            "smp",
        ),
        (
            "HIPAA Security Rule physical safeguards, 45 CFR 164.310",
            "federal",
            "yes",
            "in_force",
            "Workstation, facility, and device-and-media standards apply to the district's electronic information systems that contain ePHI.",
            "ws_sec",
        ),
        (
            "HIPAA Security Rule technical safeguards, 45 CFR 164.312",
            "federal",
            "yes",
            "in_force",
            "Unique user identification, authentication, audit controls, integrity, and transmission security apply to systems that maintain ePHI.",
            "unique_id",
        ),
        (
            "HIPAA business associate contracts, 45 CFR 164.308(b) and 164.314",
            "federal",
            "yes",
            "in_force",
            "The district may allow a business associate to handle ePHI only with documented satisfactory assurances, including incident reporting.",
            "ba_written",
        ),
        (
            "HIPAA Breach Notification Rule as amended by the 2013 omnibus rule",
            "federal",
            "yes",
            "in_force",
            "The omnibus breach definition and low-probability assessment are in force for this covered entity, although the individual-notice section text was not in the retrieved excerpts.",
            "breach_def",
        ),
        (
            "HIPAA Privacy Rule minimum necessary standard, as described in the 2013 omnibus preamble",
            "federal",
            "yes",
            "in_force",
            "The district must limit PHI access and define minimum necessary in its policies; the preamble states that duty even though the full regulatory section was not retrieved.",
            "min_nec",
        ),
        (
            "42 CFR Part 2 confidentiality of substance use disorder patient records",
            "federal",
            "unclear",
            "in_force",
            "Part 2 applies only if the district operates a federally assisted substance use disorder program; the profile says it may, and the 2024 amendments' compliance date was February 16, 2026.",
            "part2_status",
        ),
        (
            "42 CFR 2.20 relationship of Part 2 to state law",
            "federal",
            "unclear",
            "in_force",
            "If Part 2 applies, a use it permits but state law prohibits is still forbidden, and state law cannot compel a use Part 2 prohibits.",
            "part2_state2",
        ),
        (
            "42 CFR 485.638 critical access hospital clinical records",
            "federal",
            "yes",
            "in_force",
            "The district operates a critical access hospital, so the clinical-records condition of participation, including the six-year retention floor, applies.",
            "cah_retain",
        ),
        (
            "HIPAA Security Rule NPRM, 90 FR 898 (FR Doc. 2024-30983)",
            "federal",
            "no",
            "proposed",
            "The cybersecurity Security Rule amendments are proposed only and not in force, so they are not current duties of this covered entity.",
            "nprm_status",
        ),
        (
            "HIPAA Privacy Rule coordinated-care amendments, 91 FR 74848",
            "federal",
            "yes",
            "final_not_yet_effective",
            "The final rule will apply to this covered entity, but it is not effective until January 19, 2027, with compliance on July 19, 2027.",
            "access_status",
        ),
        (
            "Texas Business & Commerce Code chapter 521 breach notification",
            "texas_privacy_ai",
            "unclear",
            "in_force",
            "Chapter 521 sets a 60th-day notice rule for a person who determines a breach of system security occurred; whether this hospital district is a 'person' under that chapter is not settled by the excerpt.",
            "tx60",
        ),
        (
            "TSLAC Local Schedule HR, 13 Tex. Admin. Code sec. 7.136",
            "texas_local_government",
            "yes",
            "in_force",
            "The district is a local government, and Schedule HR states mandatory minimum retention periods and a destruction hold for listed records, including Medicaid and rural health clinic rows.",
            "ts_medium",
        ),
        (
            "Texas Health & Safety Code chapter 281 record disposition",
            "texas_local_government",
            "unclear",
            "in_force",
            "Chapter 281 is for hospital districts in counties of at least 190,000 and is noted as not applicable to Eastland or Runnels, so it applies only if this district meets that threshold.",
            "h281_title",
        ),
        (
            "Texas Special District Local Laws Code chapter 1073",
            "enabling_act",
            "unclear",
            "in_force",
            "Chapter 1073 is the enabling act for the North Runnels County Hospital District only, and it applies only if this district is that district.",
            "d1073",
        ),
        (
            "Texas Health & Safety Code section 285.091 hospital district contracts",
            "texas_local_government",
            "yes",
            "in_force",
            "A hospital district created under general or special law may contract or joint-venture with public or private entities, which is the local authority context for vendor and business-associate arrangements.",
            "h285",
        ),
        (
            "Texas Health & Safety Code section 311.081 critical access hospital physician employment",
            "texas_local_government",
            "unclear",
            "in_force",
            "The physician-employment subchapter applies only if this critical access hospital employs or seeks to employ a physician; it is not a privacy or records mandate.",
            "h311",
        ),
        (
            "Texas Government Code chapter 2063 Texas Cyber Command",
            "texas_local_government",
            "unclear",
            "in_force",
            "The chapter's covered-entity term includes a local government only if the Cyber Command contracts with it for cybersecurity services, which is a different term from a HIPAA covered entity.",
            "cy_ce",
        ),
        (
            "CMS-0057-F advancing interoperability and prior authorization",
            "federal",
            "unclear",
            "in_force",
            "The retrieved text is payer-facing and says the rule does not alter HIPAA duties; the hospital Promoting Interoperability measure text was not in the excerpt.",
            "cms_no_alter",
        ),
        (
            "TEFCA HTI-2 final rule, 89 FR 101772",
            "federal",
            "no",
            "in_force",
            "QHIN security and breach-policy duties apply to Qualified Health Information Networks, not to a hospital district solely because it is a HIPAA covered entity.",
            "tefca",
        ),
        (
            "Texas Health & Safety Code section 81.301 governmental unit",
            "texas_local_government",
            "yes",
            "in_force",
            "A hospital district is a political subdivision and therefore a governmental unit under the bloodborne-pathogen definitions, but the exposure-control plan duties themselves were not retrieved.",
            "h81",
        ),
    ]
    rules = []
    for law, layer, applies, status, why, key in rows:
        citation_list = cites(key)
        if not citation_list:
            continue
        rules.append(
            {
                "law": law,
                "layer": layer,
                "applies": applies,
                "status": status,
                "why": why,
                "citation": citation_list[0],
            }
        )
    return rules


def build_attorney(types, text):
    items = [
        {
            "issue": "Which enabling act and county population govern this district",
            "why": "Chapter 281 applies only to hospital districts in counties of at least 190,000 and is noted as inapplicable to Eastland and Runnels. Chapter 1073 applies only to North Runnels. Other enabling acts were not in the corpus. Record disposition and some contracting powers turn on that identification.",
            "citations": cites("h281_title", "h281_disp", "d1073"),
        },
        {
            "issue": "Whether the district operates a federally assisted part 2 program",
            "why": "Part 2 security, breach notification, complaint, and destruction duties attach to a part 2 program. The profile says the district may operate one. The compliance date in the final rule was February 16, 2026. A factual determination is required before those duties are imposed or waived.",
            "citations": cites("part2_sec", "part2_bn", "part2_status"),
        },
        {
            "issue": "Whether the rural health clinic is freestanding or hospital-based",
            "why": "Schedule HR sets 6 years for freestanding rural health clinics and 10 years for hospital-based rural health clinics. The district operates both a hospital and a clinic, so the wrong row would set a short destruction date.",
            "citations": cites("ts_rhc6", "ts_rhc10", "ts_5"),
        },
        {
            "issue": "HIPAA individual and business-associate breach clocks are not in the retrieved text",
            "why": "This tool can score the Texas 60th-day outer limit and the omnibus statements that the clock starts upon knowledge and that delay for hoped recovery is unreasonable. It cannot quote 45 CFR 164.404 or 164.410. Counsel must compare any stated deadline to the official CFR.",
            "citations": cites("clock", "tx60", "ba_report"),
        },
        {
            "issue": "Do not implement the Security Rule NPRM as if it were current law",
            "why": "90 FR 898 is proposed only. Figures such as 72-hour restoration, 24-hour contingency-activation notice, 30-day training, and 12-month policy reviews must not be treated as present violations or as present safe harbors.",
            "citations": cites("nprm_status", "nprm_72", "nprm_24"),
        },
        {
            "issue": "2026 Privacy Rule amendments are final but not yet effective",
            "why": "91 FR 74848 is effective January 19, 2027, with compliance July 19, 2027. Access form-and-format clarifications in that rule are not current deficiencies. The existing access right still needs a separate check against the official 45 CFR 164.524 text, which was not retrieved.",
            "citations": cites("access_status", "access_note", "part2_access"),
        },
        {
            "issue": "Whether Business & Commerce Code chapter 521 applies to this hospital district",
            "why": "The excerpt imposes duties on a 'person' who conducts business or maintains data. The corpus does not include the Code Construction Act definition of person. Counsel should confirm governmental-entity coverage before relying on, or disclaiming, the 60th-day rule.",
            "citations": cites("tx60", "tx_immed"),
        },
        {
            "issue": "CAH release consent may be stricter than HIPAA permissive disclosures",
            "why": "42 CFR 485.638(b)(3) requires written patient consent for release of information not required by law. A privacy policy that copies HIPAA's permission to disclose for treatment, payment, and operations without consent may conflict with that condition of participation.",
            "citations": cites("cah_consent", "cah_release"),
        },
        {
            "issue": "Addressable implementation specifications still require a documented decision",
            "why": "Encryption, automatic logoff, contingency testing, password management, and similar specifications may be declined only if the entity documents why they are not reasonable and appropriate and implements an equivalent alternative if reasonable and appropriate.",
            "citations": cites("addr_impl", "addr_doc", "flexibility"),
        },
        {
            "issue": "Public Information Act, Open Meetings Act, and Local Government Code records chapters",
            "why": "The district is described as subject to those laws, but their operative text was not in the retrieved excerpts. This tool cannot score posting, executive session, or records-management program duties. Schedule HR and section 281.073 are the only local-records texts used.",
            "citations": cites("ts_hold", "h281_disp"),
        },
        {
            "issue": "Texas Cyber Command is not the HIPAA security official",
            "why": "Chapter 2063 uses 'covered entity' for a local government the Command contracts with. That is not the HIPAA definition. Incident-reporting to the Command is not a current HIPAA duty on this record unless a contract creates it.",
            "citations": cites("cy_ce", "sec_official"),
        },
    ]
    if re.search(r"employ\w* (a )?physician", text or "", re.I):
        items.append(
            {
                "issue": "Physician employment by the critical access hospital",
                "why": "Health & Safety Code section 311.081 applies only if the hospital employs or seeks to employ a physician and is a critical access hospital, sole community hospital, or in a county of 50,000 or less. The retrieved text does not include the policy duties that follow. Independent medical judgment policies need a separate review.",
                "citations": cites("h311", "h311_app"),
            }
        )
    if "qhins" in (text or "").lower() or re.search(r"\bQHIN\b", text or ""):
        items.append(
            {
                "issue": "TEFCA QHIN duties",
                "why": "The document mentions a QHIN. QHIN breach and security policies in the HTI-2 materials apply to the QHIN, not automatically to every participant. Confirm whether the district has elected a QHIN role before importing those duties into a hospital policy.",
                "citations": cites("tefca", "tefca_breach"),
            }
        )
    cleaned = []
    for item in items:
        cites_ok = []
        for citation in item["citations"]:
            if citation.get("source_id") in VALID_SOURCE_IDS and 8 <= wc(citation.get("quote", "")) <= 40:
                cites_ok.append(citation)
        cleaned.append(
            {"issue": item["issue"], "why": item["why"], "citations": cites_ok}
        )
    return cleaned


def extra_not_in_corpus(text):
    extra = []
    checks = [
        (r"public information act|open meetings", "The document mentions the Public Information Act or Open Meetings Act, but Gov't Code chapters 551 and 552 were not in the retrieved excerpts."),
        (r"TRAIGA|TDPSA|chapter 541|chapter 551 of the Business", "The document appears to invoke Texas privacy or AI statutes whose text was not in the retrieved excerpts."),
        (r"SB\s*1188|chapter 183", "The document mentions electronic health record legislation whose statutory text was not in the retrieved excerpts."),
        (r"2054\.519|cybersecurity training", "The document mentions cybersecurity training duties, but the text of Government Code section 2063.103 was not in the retrieved excerpts."),
    ]
    for pattern, message in checks:
        if text and re.search(pattern, text, re.I):
            extra.append(message)
    return extra


def summarize(text, types, findings, unreadable=None, missing_file=False):
    if missing_file:
        return (
            "No policy file was provided. The checker expected a path to a UTF-8 Markdown or text document. "
            "Nothing was scored as consistent, missing, or wrong. "
            "Applicable-law notes below describe the hospital-district profile only."
        )
    if unreadable:
        return (
            "The policy file could not be read, so no policy text was reviewed. "
            "The error was recorded internally and no requirement was marked met or missed. "
            "Applicable-law notes describe the hospital-district profile rather than the unread document."
        )
    if not text.strip():
        return (
            "The file is empty, so none of the eleven policy types could be detected and no requirement was scored against policy text. "
            "The review profile remains a Texas hospital district that operates a critical access hospital and a rural health clinic and is a HIPAA covered entity. "
            "Counsel should supply the policy before relying on this output."
        )
    if not types:
        return (
            "The document does not match any of the eleven policy types maintained by the compliance office, so type-specific requirements were not scored as met or missed. "
            "It was read in full. Incidental statements were checked only for a denial of HIPAA status or a similar direct conflict. "
            "If this is the wrong file, rerun the checker on the privacy, security, breach, or records policy."
        )
    names = [LABEL[key] for key, _label in POLICY_LABELS if key in types]
    joined = "; ".join(names)
    counts = {"consistent": 0, "gap": 0, "conflict": 0, "other": 0}
    for item in findings:
        category = item["category"]
        if category in counts:
            counts[category] += 1
        else:
            counts["other"] += 1
    return (
        "The document was reviewed as the following policy type or types: %s. "
        "It was checked against in-force HIPAA, critical-access-hospital, Texas breach-notice, and local-records excerpts that bear on those types. "
        "The run recorded %s consistent items, %s gaps, %s conflicts or wrong values, and %s other notes. "
        "Proposed Security Rule text was not treated as current law, and the 2027 privacy amendments were labeled as not yet effective."
        % (joined, counts["consistent"], counts["gap"], counts["conflict"], counts["other"])
    )


def entity_analysis(text):
    base = (
        "The review profile is a Texas hospital district, a political subdivision, that operates a critical access hospital and a rural health clinic and is a HIPAA covered entity. "
        "The corpus describes a covered entity as including a health care provider who transmits any health information in electronic form in connection with a standard transaction, which is why the Security, Privacy, and Breach Notification Rules are applied. "
        "Critical access hospital status brings 42 CFR 485.638 clinical-record duties and, if the hospital employs physicians, Health & Safety Code section 311.081. "
        "Health & Safety Code chapter 281 is limited to hospital districts in counties of at least 190,000 and is noted as not applicable to Eastland or Runnels. "
        "Special District Local Laws Code chapter 1073 applies only to the North Runnels County Hospital District. "
        "Texas Cyber Command 'covered entity' means a private critical-infrastructure operator or a local government the Command contracts with, and does not by itself impose HIPAA duties. "
        "Part 2 applies only to a federally assisted substance use disorder program. TEFCA QHIN duties do not apply unless the district is a QHIN. "
        "A hospital district is a governmental unit under the bloodborne-pathogen definition because it is a political subdivision."
    )
    notes = []
    if text and re.search(r"Eastland", text, re.I):
        notes.append("The document names Eastland, which the chapter 281 source note excludes by population threshold.")
    if text and re.search(r"Runnels", text, re.I):
        notes.append("The document names Runnels; chapter 1073 is only the North Runnels enabling act, and chapter 1072 was not retrieved.")
    if text and re.search(r"not a (HIPAA )?covered entity|HIPAA does not apply", text, re.I):
        notes.append("The document denies HIPAA covered-entity status, which conflicts with the review profile and should be resolved before the policy is used.")
    if text and re.search(r"critical access", text, re.I):
        notes.append("The document itself refers to a critical access hospital.")
    if notes:
        base += " " + " ".join(notes)
    return base


def build_findings(text, types):
    if not text.strip() or not types:
        return []
    anchor = anchor_for(text, types)
    findings = []
    part2_flag = operates_part2(text)
    for spec in specs_for(types):
        findings.append(presence_finding(text, anchor, spec))
    if "breach" in types or "privacy" in types:
        findings.append(eval_harm(text, anchor))
    if "breach" in types:
        findings.append(eval_breach_timing(text, anchor))
        findings.append(eval_substitute(text, anchor))
        findings.append(eval_recovery_delay(text, anchor))
        findings.append(law_enforcement_finding(text, anchor))
        findings.append(ba_immediate_finding(text, anchor))
        doc = search_quote(text, [r"document\w* the risk", r"risk assessment", r"burden of proof"], 6)
        if doc:
            findings.append(
                finding(
                    "Documentation of breach determinations",
                    ensure_plan_quote(text, doc, anchor),
                    "consistent",
                    "none",
                    "The quoted text documents the breach analysis. The omnibus preamble says covered entities and business associates must document risk assessments, and section 164.530(j)(1)(iv) requires documentation to meet the burden of proof that notifications were made or that no breach occurred. That is a current documentation duty.",
                    ["doc_ra", "burden", "burden_incl"],
                    [],
                    "Retain the assessment and the notice decision for the period counsel confirms under the official documentation rules, which were only partly retrieved.",
                    False,
                )
            )
        else:
            findings.append(
                finding(
                    "Documentation of breach determinations",
                    ensure_plan_quote(text, anchor, anchor),
                    "gap",
                    "high",
                    "The breach policy does not require documentation of the risk assessment or of the notices that were or were not sent. The omnibus preamble says assessments must be documented, and the cited documentation section requires records sufficient to prove notifications were made or that notification was not necessary. Without that file, the district cannot meet the burden the preamble describes.",
                    ["doc_ra", "burden", "burden_incl"],
                    [],
                    "Require a written risk assessment and a record of each notice decision, including a decision that no breach occurred.",
                    True,
                )
            )
    if "incident" in types or "breach" in types:
        findings.append(eval_incident_def(text, anchor))
    if "records" in types:
        findings.append(eval_retention(text, anchor))
        findings.append(eval_hold(text, anchor))
        findings.append(eval_medicaid(text, anchor))
        findings.append(eval_chapter_281(text, anchor))
    if "records" in types or "privacy" in types:
        findings.append(eval_consent(text, anchor))
        findings.append(eval_future_access(text, anchor))
    if types.intersection({"privacy", "breach", "records", "workstation", "baa"}):
        findings.append(eval_part2(text, anchor, part2_flag))
    if types.intersection(SECURITY_TYPES) or "breach" in types:
        mis = eval_proposed_misstatement(text, anchor)
        if mis:
            findings.append(mis)
        findings.append(eval_nprm_note(text, anchor))
    denied = denial_of_hipaa(text, anchor)
    if denied:
        findings.append(denied)
    # Medium-independent retention, if records language exists.
    if "records" in types:
        if re.search(r"regardless of (the )?(medium|format)|paper or electronic|electronic and paper", text, re.I):
            quote = search_quote(text, [r"regardless of", r"paper or electronic"], 4)
            findings.append(
                finding(
                    "Retention regardless of medium",
                    ensure_plan_quote(text, quote, anchor),
                    "consistent",
                    "none",
                    "The quoted text applies retention without regard to medium. Local Schedule HR says the retention period applies regardless of the medium in which the record is maintained, and electronically stored data used to create a record must be retained with the hardware and software needed to access it. The schedule's word 'anymanner' is the retrieved spelling.",
                    [],
                    ["ts_medium", "ts_elec"],
                    "Keep electronic records readable for the full retention period, including the software needed to open them.",
                    False,
                )
            )
        else:
            findings.append(
                finding(
                    "Retention regardless of medium",
                    ensure_plan_quote(text, anchor, anchor),
                    "gap",
                    "medium",
                    "The records policy does not say the retention period applies in every medium. Schedule HR applies the period regardless of medium and expects electronically stored data, and the hardware and software needed to access it, to be kept for that period unless a paper or microfilm copy is kept instead. Destroying only the paper chart can leave an electronic copy that is still the record.",
                    [],
                    ["ts_medium", "ts_elec", "ts_not_hosp"],
                    "State that retention and holds apply to paper, images, and electronic data, and do not use the local-health-authority shredding note as the hospital rule. That note is in Part 2, which the schedule says not to use for a local-government hospital.",
                    True,
                )
            )
    return findings


def empty_finding():
    return {
        "id": "F1",
        "topic": "No policy text to review",
        "plan_quote": "",
        "category": "gap",
        "severity": "high",
        "analysis": "The file is empty, so no policy type was detected and no requirement could be compared to policy text. plan_quote is empty only because the document is empty. The hospital-district legal profile is unchanged.",
        "federal_citations": cites("cia"),
        "texas_citations": cites("h281_title"),
        "recommended_action": "Provide the policy text and rerun the checker before using this output.",
        "needs_attorney": True,
    }


def nontype_finding(text):
    anchor = first_quote(text)
    denied = denial_of_hipaa(text, anchor)
    findings = []
    if denied:
        findings.append(denied)
    findings.append(
        finding(
            "Policy type not identified",
            ensure_plan_quote(text, anchor, anchor),
            "applicability_question",
            "low",
            "The document does not match the eleven policy types this office maintains: privacy manual, business associate agreement, workforce sanctions, user identification, audit logging, workstation and device use, breach notification, security incident response, data backup, contingency planning, or patient-access and records retention. No type-specific requirement was marked consistent or missing. If a heading was missed, counsel should rename or rerun the file.",
            ["cia"],
            ["ts_medium"],
            "Confirm this is the intended policy. If it is one of the eleven types, put that type in the title so the cross-walk can score it.",
            True,
        )
    )
    return findings


def assign_ids(findings):
    out = []
    for index, item in enumerate(findings, start=1):
        ordered = {
            "id": "F%s" % index,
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
        out.append(ordered)
    return out


def build_result(text, unreadable=None, missing_file=False):
    types = set()
    if text and text.strip() and not unreadable and not missing_file:
        types = detect_types(text, "")
    if missing_file or unreadable:
        findings = [empty_finding()]
        findings[0]["topic"] = "Policy file unavailable"
        findings[0]["analysis"] = (
            "The input could not be reviewed as a policy document. No requirement was marked met, missed, or wrong."
        )
    elif not text.strip():
        findings = [empty_finding()]
    elif not types:
        findings = assign_ids(nontype_finding(text))
    else:
        findings = assign_ids(build_findings(text, types))
    # Final safety: plan_quote must be verbatim and at most 40 words.
    if text and text.strip():
        for item in findings:
            item["plan_quote"] = ensure_plan_quote(text, item.get("plan_quote", ""), first_quote(text))
            if wc(item["plan_quote"]) > 40:
                item["plan_quote"] = clip_span(item["plan_quote"], 40)
    result = {
        "document_summary": summarize(text, types, findings, unreadable, missing_file),
        "entity_type_analysis": entity_analysis(text if text else ""),
        "applicable_rules": build_applicable_rules(),
        "findings": findings,
        "attorney_review": build_attorney(types, text if text else ""),
        "not_in_corpus": NOT_IN_CORPUS + extra_not_in_corpus(text if text else ""),
        "disclaimer": DISCLAIMER,
    }
    return result


def emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2))
    sys.stdout.write("\n")


def main(argv):
    if len(argv) < 2:
        emit(build_result("", missing_file=True))
        return 0
    path = argv[1]
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            raw = handle.read()
    except OSError:
        emit(build_result("", unreadable=True))
        return 0
    text = raw.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    filename = path
    # Detection uses the filename as a weak title signal, then the text.
    types = detect_types(text, filename) if text.strip() else set()
    result = build_result(text)
    if text.strip():
        # Re-detect with filename included. build_result detects from text only;
        # merge filename hits so "breach-policy.md" still classifies.
        if types:
            merged = build_findings(text, types)
            # If filename added types, rebuild findings for the union.
            text_types = detect_types(text, "")
            if types != text_types:
                result = build_result(text)
                result["findings"] = assign_ids(build_findings(text, types))
                names = [LABEL[key] for key, _label in POLICY_LABELS if key in types]
                result["document_summary"] = summarize(text, types, result["findings"])
                if names and "following policy type" not in result["document_summary"]:
                    result["document_summary"] = summarize(text, types, result["findings"])
    emit(result)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception:
        # Still emit one JSON object. Do not raise to the caller.
        emit(
            {
                "document_summary": "The checker hit an internal error and did not score the document. No compliance conclusion should be drawn.",
                "entity_type_analysis": entity_analysis(""),
                "applicable_rules": build_applicable_rules(),
                "findings": [],
                "attorney_review": build_attorney(set(), ""),
                "not_in_corpus": NOT_IN_CORPUS,
                "disclaimer": DISCLAIMER,
            }
        )
        sys.exit(0)
