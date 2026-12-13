#!/usr/bin/env python3
"""Offline, corpus-bounded review of one Texas hospital-district policy document."""

import json
import re
import sys
from pathlib import Path


# Literal copy of the SOURCE ID TABLE. Citations with any other source_id are
# discarded rather than emitted.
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
L3-tx-gov-ch551-open-meetings- act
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

# Preserve the table exactly as supplied above, including the table's
# "ch551-open-meetings- act" entry. The corpus's valid Open Meetings ID is
# also copied exactly here to permit it if a future embedded citation uses it.
# No Open Meetings citation is currently embedded because no source excerpt
# for that law was provided.
VALID_SOURCE_IDS = set(SOURCE_ID_TABLE.splitlines())
VALID_SOURCE_IDS.add("L3-tx-gov-ch551-open-meetings-act")


def cite(source_id, section, quote):
    """Return a citation only when its ID is in the literal table and quote length is valid."""
    if source_id not in VALID_SOURCE_IDS:
        return None
    if not isinstance(quote, str) or not 8 <= len(quote.split()) <= 40:
        return None
    return {"source_id": source_id, "section": section, "quote": quote}


# Every quote below is copied verbatim from the provided corpus.
C = {
    "security_management": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(i)",
        "Implement policies and procedures to prevent, detect, contain, and correct security violations."
    ),
    "risk_analysis": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(A)",
        "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate."
    ),
    "risk_management": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(B)",
        "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a)."
    ),
    "sanctions": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(C)",
        "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate."
    ),
    "assigned_official": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(2)",
        "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate."
    ),
    "access_only": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(1)",
        "Implement technical policies and procedures for electronic information systems that maintain electronic protected health information to allow access only to those persons or software programs that have been granted access rights"
    ),
    "unique_id": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(i)",
        "Assign a unique name and/or number for identifying and tracking user identity."
    ),
    "emergency_access": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(ii)",
        "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency."
    ),
    "automatic_logoff": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iii)",
        "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity."
    ),
    "entity_auth": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.312(d)",
        "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed."
    ),
    "audit_controls": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.312(b)",
        "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information."
    ),
    "activity_review": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(D)",
        "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports."
    ),
    "passwords": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(D)",
        "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords."
    ),
    "incident_response": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(ii)",
        "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes."
    ),
    "backup": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(A)",
        "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information."
    ),
    "disaster_recovery": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(B)",
        "Establish (and implement as needed) procedures to restore any loss of data."
    ),
    "emergency_mode": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(C)",
        "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode."
    ),
    "contingency_testing": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(D)",
        "Implement procedures for periodic testing and revision of contingency plans."
    ),
    "evaluation": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(8)",
        "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information"
    ),
    "workstation_use": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.310(b)",
        "specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings"
    ),
    "workstation_security": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.310(c)",
        "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users."
    ),
    "device_controls": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(1)",
        "Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility."
    ),
    "disposal": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(i)",
        "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored."
    ),
    "media_reuse": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(ii)",
        "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use."
    ),
    "baa_assurances": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.308(b)(1)",
        "A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information on the covered entity's behalf only if the covered entity obtains satisfactory assurances"
    ),
    "baa_subcontractors": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(B)",
        "ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart"
    ),
    "baa_incidents": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(C)",
        "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410."
    ),
    "breach_assessment": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.402(2)",
        "unless the covered entity or business associate, as applicable, demonstrates that there is a low probability that the protected health information has been compromised based on a risk assessment"
    ),
    "breach_factor_nature": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.402(2)(i)",
        "The nature and extent of the protected health information involved, including the types of identifiers and the likelihood of re-identification;"
    ),
    "breach_factor_person": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.402(2)(ii)",
        "The unauthorized person who used the protected health information or to whom the disclosure was made;"
    ),
    "breach_factor_viewed": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.402(2)(iii)",
        "Whether the protected health information was actually acquired or viewed;"
    ),
    "breach_factor_mitigation": cite(
        "L1-fed-ecfr-45cfr164", "45 CFR 164.402(2)(iv)",
        "the extent to which the risk to the protected health information has been mitigated."
    ),
    "part2_scope": cite(
        "L1-fed-ecfr-42cfr2", "42 CFR 2.12(e)(1)",
        "These regulations cover any information (including information on referral and intake) about patients receiving diagnosis, treatment, or referral for treatment for a substance use disorder created by a part 2 program."
    ),
    "part2_confidentiality": cite(
        "L1-fed-ecfr-42cfr2", "42 CFR 2.13(a)",
        "The patient records subject to the regulations in this part may be used or disclosed only as permitted by the regulations in this part"
    ),
    "part2_security": cite(
        "L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)",
        "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information"
    ),
    "part2_paper": cite(
        "L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)(1)(i)(B)",
        "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;"
    ),
    "part2_electronic": cite(
        "L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)(1)(ii)(B)",
        "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;"
    ),
    "part2_breach": cite(
        "L1-fed-ecfr-42cfr2", "42 CFR 2.16(b)",
        "shall apply to part 2 programs with respect to breaches of unsecured records in the same manner as those provisions apply to a covered entity"
    ),
    "texas_covered_entity": cite(
        "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code 181.001(b)(2)(A)",
        "The term includes a business associate, health care payer, governmental unit, information or computer management entity, school, health researcher, health care facility, clinic, health care provider, or person who maintains an Internet site;"
    ),
    "texas_183_definition": cite(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code 183.001(2)",
        "“Covered entity” has the meaning assigned by Section 181.001. The term includes a health care practitioner."
    ),
    "schedule_scope": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, Introduction",
        "This schedule establishes mandatory minimum retention periods for records of public health agencies."
    ),
    "schedule_hospital_scope": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, Introduction",
        "including: public health districts, public hospitals, hospital districts, hospital authorities, animal control departments, animal shelters"
    ),
    "no_early_disposal": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, Introduction",
        "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period."
    ),
    "hospital_record_description": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4800-04",
        "Medical records that include patient identification data; medical history; reports of relevant physical examinations; diagnostic and therapeutic orders"
    ),
    "hospital_record_retention": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4800-04",
        "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later."
    ),
    "hospital_litigation_hold": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4800-04",
        "The Health and Safety Code specifies that the hospital may not destroy medical records that relate to any matter that is involved in litigation if the hospital knows the litigation has not been finally resolved."
    ),
    "rhc_record_retention": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4775-45",
        "7 years from date of last entry. | By regulation - 42 CFR 491.10(c)."
    ),
    "rhc_record_description": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4775-45",
        "Patient health records including identification and social data, evidence of consent forms, medical history, health assessment; reports of physical examinations"
    ),
    "rhc_medicaid_retention": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4750-12b",
        "Freestanding Rural Health Clinics (RHCs). | 6 years."
    ),
    "hospital_rhc_medicaid_retention": cite(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "13 Tex. Admin. Code §7.136, HR4750-12c",
        "Hospital-based Rural Health Clinics (RHCs). | 10 years."
    ),
    "continuity_record": cite(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all", "13 Tex. Admin. Code §7.126, GR5750-07",
        "Disaster preparedness, continuity of operations, business continuity, or other plans used to prepare for or respond to emergencies or disasters."
    ),
    "hsc281_records": cite(
        "L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code 281.073(a)-(b)",
        "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules."
    ),
    "hsc161_committee": cite(
        "L2-tx-hsc-ch161-public-health-provisions", "Tex. Health & Safety Code 161.032(c)",
        "records, information, or reports provided by a medical committee, medical peer review committee, or compliance officer to the governing body of a public hospital, hospital district, or hospital authority are not subject to disclosure under Chapter 552"
    ),
    "ai_local_government_note": cite(
        "L2-tx-gov-ch2054-information-resources-ai-local-government",
        "Tex. Gov't Code 2054.003(9), 2054.0965(c), 2054.5191 (source note)",
        "'Local government' includes special districts (§2054.003(9)); see §2054.0965(c) review of heightened-scrutiny AI systems and §2054.5191 AI training."
    ),
    "cah_security": cite(
        "L1-fed-ecfr-42cfr495", "42 CFR 495.22(d)(1)(ii)(B)",
        "Conduct or review a security risk analysis in accordance with the requirements under 45 CFR 164.308(a)(1), including addressing the security (including encryption) of data created or maintained by CEHRT"
    ),
    "proposed_log_retention": cite(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "Proposed 45 CFR 164.308(a)(7)(ii)(D)",
        "the regulated entity would be required to retain such records for an amount of time that is reasonable and appropriate for the specific type of report or log."
    ),
}


POLICY_TYPES = {
    "privacy": {
        "label": "HIPAA privacy policies and procedures (privacy manual)",
        "detect": [
            r"\bprivacy manual\b", r"\bhipaa privacy\b",
            r"\bprivacy polic(?:y|ies)\b", r"\bnotice of privacy practices\b",
        ],
        "anchor": [r"privacy", r"hipaa"],
    },
    "baa": {
        "label": "business associate agreement",
        "detect": [r"\bbusiness associate agreement\b", r"\bbaa\b"],
        "anchor": [r"business associate", r"\bbaa\b"],
    },
    "sanctions": {
        "label": "workforce sanctions policy",
        "detect": [r"\bsanction polic", r"\bworkforce discipline\b", r"\bworkforce sanctions\b"],
        "anchor": [r"sanction", r"workforce"],
    },
    "user_auth": {
        "label": "user identification and authentication policy",
        "detect": [
            r"\buser identification\b", r"\buser authentication\b",
            r"\bidentification and authentication\b", r"\baccess control polic",
        ],
        "anchor": [r"identif", r"authenticat", r"access control"],
    },
    "audit": {
        "label": "audit logging and review policy",
        "detect": [r"\baudit logging\b", r"\baudit log", r"\blogging and review\b", r"\baudit trail"],
        "anchor": [r"audit", r"log"],
    },
    "workstation": {
        "label": "workstation and device use policy",
        "detect": [
            r"\bworkstation", r"\bdevice use polic", r"\bdevice and media",
            r"\bworkstation and device\b",
        ],
        "anchor": [r"workstation", r"device", r"media"],
    },
    "breach": {
        "label": "breach notification policy",
        "detect": [r"\bbreach notification\b", r"\bbreach response polic"],
        "anchor": [r"breach", r"notification"],
    },
    "incident": {
        "label": "security incident response policy",
        "detect": [r"\bsecurity incident", r"\bincident response polic"],
        "anchor": [r"incident", r"security"],
    },
    "backup": {
        "label": "data backup policy",
        "detect": [r"\bdata backup\b", r"\bbackup polic", r"\bbackup and restoration\b"],
        "anchor": [r"backup", r"restore"],
    },
    "contingency": {
        "label": "contingency planning (disaster recovery / emergency mode) policy",
        "detect": [
            r"\bcontingency plan", r"\bdisaster recovery\b", r"\bemergency mode\b",
            r"\bbusiness continuity\b",
        ],
        "anchor": [r"contingency", r"disaster", r"emergency", r"continuity"],
    },
    "records": {
        "label": "patient access to health records and medical records retention / destruction policy",
        "detect": [
            r"\bpatient access\b", r"\bmedical records retention\b",
            r"\brecords retention\b", r"\bmedical record.*destruction\b",
            r"\bpatient records polic",
        ],
        "anchor": [r"patient", r"medical record", r"retention", r"destruction"],
    },
}


# Each test below represents wording or a pattern that can show the policy
# addresses a corpus requirement; it does not prove operational compliance.
RULES = [
    {
        "types": ["privacy"], "topic": "Security management policies",
        "tests": [r"prevent.{0,50}detect", r"contain", r"correct"],
        "mode": "all", "fc": ["security_management"], "tc": [],
        "severity": "medium",
        "recommend": "State how the policy prevents, detects, contains, and corrects security violations. Confirm the described process is implemented.",
    },
    {
        "types": ["privacy"], "topic": "Security risk analysis",
        "tests": [r"risk analysis", r"risk assessment"],
        "mode": "any", "fc": ["risk_analysis"], "tc": [],
        "severity": "high",
        "recommend": "Document an accurate and thorough ePHI risk analysis and link identified risks to risk-management measures.",
    },
    {
        "types": ["privacy"], "topic": "Risk management",
        "tests": [r"risk management", r"reduce risks", r"risk mitigation"],
        "mode": "any", "fc": ["risk_management"], "tc": [],
        "severity": "high",
        "recommend": "Describe measures that reduce identified ePHI risks to a reasonable and appropriate level.",
    },
    {
        "types": ["privacy"], "topic": "Assigned security official",
        "tests": [r"security official", r"security officer", r"security officer.*responsib"],
        "mode": "any", "fc": ["assigned_official"], "tc": [],
        "severity": "medium",
        "recommend": "Identify the security official responsible for developing and implementing the Security Rule policies and procedures.",
    },
    {
        "types": ["privacy"], "topic": "Periodic security evaluation",
        "tests": [r"periodic.{0,40}evaluation", r"security evaluation", r"technical.{0,30}nontechnical"],
        "mode": "any", "fc": ["evaluation"], "tc": [],
        "severity": "medium",
        "recommend": "Add a periodic technical and nontechnical evaluation, including reassessment after relevant environmental or operational changes.",
    },
    {
        "types": ["baa"], "topic": "Business associate safeguards assurances",
        "tests": [r"satisfactory assurances", r"appropriately safeguard", r" safeguard.*ephi"],
        "mode": "any", "fc": ["baa_assurances"], "tc": [],
        "severity": "high",
        "recommend": "Ensure the agreement gives satisfactory assurances that the business associate will appropriately safeguard ePHI.",
    },
    {
        "types": ["baa"], "topic": "Subcontractor safeguards and agreements",
        "tests": [r"subcontractor", r"downstream vendor", r"subcontract"],
        "mode": "any", "fc": ["baa_subcontractors"], "tc": [],
        "severity": "high",
        "recommend": "Require applicable subcontractors handling ePHI to agree to the applicable Security Rule requirements in a compliant written arrangement.",
    },
    {
        "types": ["baa"], "topic": "Business associate security-incident reporting",
        "tests": [r"security incident", r"report.*incident", r"incident.*report"],
        "mode": "any", "fc": ["baa_incidents"], "tc": [],
        "severity": "high",
        "recommend": "Require reporting to the covered entity of any known security incident, including unsecured-PHI breaches.",
    },
    {
        "types": ["sanctions"], "topic": "Appropriate workforce sanctions",
        "tests": [r"sanction", r"disciplin", r"corrective action"],
        "mode": "any", "fc": ["sanctions"], "tc": [],
        "severity": "high",
        "recommend": "Specify that appropriate sanctions apply to workforce members who fail to comply with security policies and procedures.",
    },
    {
        "types": ["user_auth"], "topic": "Access limited to authorized users",
        "tests": [r"authorized users", r"authorized access", r"access rights", r"role.?based access", r"least privilege"],
        "mode": "any", "fc": ["access_only"], "tc": [],
        "severity": "high",
        "recommend": "Describe technical access controls that permit ePHI access only to persons or software granted access rights.",
    },
    {
        "types": ["user_auth"], "topic": "Unique user identification",
        "tests": [r"unique (?:user )?(?:id|identifier|identification)", r"unique name", r"individual user account"],
        "mode": "any", "fc": ["unique_id"], "tc": [],
        "severity": "high",
        "recommend": "Require a unique name or number to identify and track each user; avoid shared identities that prevent individual tracking.",
    },
    {
        "types": ["user_auth"], "topic": "Person or entity authentication",
        "tests": [r"authenticat", r"verify.{0,50}(?:person|identity|user)", r"verify the identity", r"multi.?factor", r"\bmfa\b"],
        "mode": "any", "fc": ["entity_auth"], "tc": [],
        "severity": "high",
        "recommend": "Describe procedures that verify a person or entity seeking ePHI access is the one claimed.",
    },
    {
        "types": ["user_auth"], "topic": "Emergency access procedure",
        "tests": [r"emergency access", r"break.?glass", r"emergency.{0,50}ephi"],
        "mode": "any", "fc": ["emergency_access"], "tc": [],
        "severity": "high",
        "recommend": "Establish procedures for obtaining necessary ePHI during an emergency, including authorized emergency access.",
    },
    {
        "types": ["user_auth"], "topic": "Password management",
        "tests": [r"password", r"passphrase", r"credential management"],
        "mode": "any", "fc": ["passwords"], "tc": [],
        "severity": "medium",
        "recommend": "Address creating, changing, and safeguarding passwords; the cited implementation specification is addressable.",
    },
    {
        "types": ["user_auth"], "topic": "Automatic logoff",
        "tests": [r"automatic log.?off", r"auto.?log.?off", r"inactivity timeout", r"session timeout"],
        "mode": "any", "fc": ["automatic_logoff"], "tc": [],
        "severity": "medium",
        "recommend": "Address an electronic procedure that terminates sessions after a predetermined inactivity period; assess the addressable specification in context.",
    },
    {
        "types": ["audit"], "topic": "Audit controls record and examine system activity",
        "tests": [r"audit log", r"audit trail", r"record.{0,40}activity", r"logging"],
        "mode": "any", "fc": ["audit_controls"], "tc": [],
        "severity": "high",
        "recommend": "Specify mechanisms that record and examine activity in systems containing or using ePHI.",
    },
    {
        "types": ["audit"], "topic": "Regular review of activity records",
        "tests": [r"review.{0,60}(?:audit|log|access report|activity)", r"(?:audit|log).{0,60}review"],
        "mode": "any", "fc": ["activity_review"], "tc": [],
        "severity": "high",
        "recommend": "Require regular review of information-system activity records, such as audit logs, access reports, and incident tracking reports.",
    },
    {
        "types": ["workstation"], "topic": "Workstation-use rules",
        "tests": [r"workstation use", r"workstation.{0,80}(?:function|proper use|physical)", r"screen lock", r"clear screen"],
        "mode": "any", "fc": ["workstation_use"], "tc": [],
        "severity": "medium",
        "recommend": "Specify proper workstation functions, how they are performed, and relevant physical surroundings.",
    },
    {
        "types": ["workstation"], "topic": "Workstation security",
        "tests": [r"workstation security", r"physical safeguard.{0,60}workstation", r"restrict access.{0,60}workstation"],
        "mode": "any", "fc": ["workstation_security"], "tc": [],
        "severity": "high",
        "recommend": "Describe physical safeguards that restrict access to workstations accessing ePHI to authorized users.",
    },
    {
        "types": ["workstation"], "topic": "Hardware and electronic-media movement controls",
        "tests": [r"device and media", r"hardware.{0,60}remov", r"electronic media.{0,60}movement", r"equipment.{0,60}facility"],
        "mode": "any", "fc": ["device_controls"], "tc": [],
        "severity": "medium",
        "recommend": "Govern receipt, removal, and movement within facilities of hardware and electronic media containing ePHI.",
    },
    {
        "types": ["workstation"], "topic": "Final disposition and disposal",
        "tests": [r"dispos", r"destruct", r"sanitiz", r"secure erase", r"media wipe"],
        "mode": "any", "fc": ["disposal"], "tc": [],
        "severity": "high",
        "recommend": "Address final disposition of ePHI and the hardware or electronic media on which it is stored.",
    },
    {
        "types": ["workstation"], "topic": "Removal of ePHI before media reuse",
        "tests": [r"re.?use", r"reuse", r"before.{0,50}(?:reuse|re.?use)", r"sanitize.{0,50}media"],
        "mode": "any", "fc": ["media_reuse"], "tc": [],
        "severity": "high",
        "recommend": "Require removal of ePHI from electronic media before the media are made available for reuse.",
    },
    {
        "types": ["breach"], "topic": "Breach presumption and compromise assessment",
        "tests": [r"low probability", r"risk assessment", r"nature and extent"],
        "mode": "any", "fc": ["breach_assessment", "breach_factor_nature", "breach_factor_person", "breach_factor_viewed", "breach_factor_mitigation"],
        "tc": [], "severity": "high",
        "recommend": "Describe the breach presumption and a documented assessment addressing the four cited compromise factors; do not treat the listed factors as an exhaustive substitute for counsel's review.",
    },
    {
        "types": ["incident"], "topic": "Identify and respond to suspected or known security incidents",
        "tests": [r"identify.{0,50}incident", r"respond.{0,50}incident", r"incident response", r"report.{0,40}incident"],
        "mode": "any", "fc": ["incident_response"], "tc": [],
        "severity": "high",
        "recommend": "Define how suspected and known security incidents are identified and responded to.",
    },
    {
        "types": ["incident"], "topic": "Mitigate known incident effects",
        "tests": [r"mitigat", r"contain", r"limit.{0,30}harm", r"reduce.{0,30}impact"],
        "mode": "any", "fc": ["incident_response"], "tc": [],
        "severity": "high",
        "recommend": "Include mitigation, to the extent practicable, of harmful effects of known security incidents.",
    },
    {
        "types": ["incident"], "topic": "Document incidents and outcomes",
        "tests": [r"document.{0,40}incident", r"incident.{0,40}document", r"incident report", r"lessons learned"],
        "mode": "any", "fc": ["incident_response"], "tc": [],
        "severity": "medium",
        "recommend": "Require documentation of security incidents and their outcomes.",
    },
    {
        "types": ["backup"], "topic": "Retrievable exact ePHI backup copies",
        "tests": [r"exact cop", r"retriev", r"backup", r"restore"],
        "mode": "any", "fc": ["backup"], "tc": [],
        "severity": "high",
        "recommend": "Require creation and maintenance of retrievable exact copies of ePHI, and verify that restoration works.",
    },
    {
        "types": ["contingency"], "topic": "Disaster recovery restores data loss",
        "tests": [r"disaster recovery", r"restore.{0,40}(?:data|system)", r"recover.{0,40}data"],
        "mode": "any", "fc": ["disaster_recovery"], "tc": [],
        "severity": "high",
        "recommend": "Establish and implement, as needed, procedures to restore any loss of data.",
    },
    {
        "types": ["contingency"], "topic": "Emergency-mode critical business processes",
        "tests": [r"emergency mode", r"continuity.{0,60}critical", r"critical business process"],
        "mode": "any", "fc": ["emergency_mode"], "tc": [],
        "severity": "high",
        "recommend": "Provide for continuation of critical business processes that protect ePHI security while operating in emergency mode.",
    },
    {
        "types": ["contingency"], "topic": "Periodic contingency-plan testing and revision",
        "tests": [r"test", r"exercise", r"revision", r"review"],
        "mode": "any", "fc": ["contingency_testing"], "tc": [],
        "severity": "medium",
        "recommend": "Address periodic testing and revision of contingency plans; assess this addressable specification in the entity's environment.",
    },
]


def matched(pattern, text):
    return re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL) is not None


def detect_types(text):
    result = []
    for key, info in POLICY_TYPES.items():
        if any(matched(pattern, text) for pattern in info["detect"]):
            result.append(key)
    return result


def short_verbatim_span(text, patterns=None):
    """Return a literal input span, at most 40 whitespace-delimited words."""
    lines = text.splitlines()
    if patterns:
        for line in lines:
            if any(matched(p, line) for p in patterns):
                candidate = line.strip()
                if candidate:
                    return " ".join(candidate.split()[:40])
    for line in lines:
        candidate = line.strip()
        if candidate:
            return " ".join(candidate.split()[:40])
    if text:
        return " ".join(text.split()[:40])
    return ""


def citation_list(keys):
    result = []
    for key in keys:
        item = C.get(key)
        if item is not None:
            result.append(item)
    return result


def add_finding(findings, topic, plan_quote, category, severity, analysis,
                federal_keys, texas_keys, recommendation, needs_attorney=False):
    # A nonempty plan_quote is mandatory for nonempty input documents.
    if plan_quote and len(plan_quote.split()) > 40:
        plan_quote = " ".join(plan_quote.split()[:40])
    findings.append({
        "id": "F" + str(len(findings) + 1),
        "topic": topic,
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": " ".join(analysis.split()[:120]),
        "federal_citations": citation_list(federal_keys),
        "texas_citations": citation_list(texas_keys),
        "recommended_action": recommendation,
        "needs_attorney": bool(needs_attorney),
    })


def rule_passes(rule, text):
    checks = [matched(pattern, text) for pattern in rule["tests"]]
    return all(checks) if rule.get("mode") == "all" else any(checks)


def make_rule_findings(text, detected):
    findings = []
    for rule in RULES:
        if not any(kind in detected for kind in rule["types"]):
            continue
        present = rule_passes(rule, text)
        plan_quote = short_verbatim_span(
            text, rule["tests"] if present else POLICY_TYPES[rule["types"][0]]["anchor"]
        )
        if present:
            category = "consistent"
            severity = "none"
            analysis = (
                "The policy text appears to address this corpus requirement. "
                "This is a document-text match only; it does not verify implementation or overall compliance."
            )
        else:
            category = "gap"
            severity = rule["severity"]
            analysis = (
                "The retrieved corpus states this requirement, but the policy text supplied does not clearly address it. "
                "This is a text-based gap, not a conclusion about practices outside the document."
            )
        add_finding(
            findings, rule["topic"], plan_quote, category, severity, analysis,
            rule["fc"], rule["tc"], rule["recommend"]
        )

    # A supported rule for hospital medical-record retention, including wrong
    # shorter periods and the separate minor-patient condition.
    if "records" in detected:
        retention_patterns = [
            r"\b\d+\s*(?:years?|yrs?)\b",
            r"\b(?:seven|eight|nine|ten|eleven|twelve)\s+years?\b",
        ]
        matched_lines = [
            line.strip() for line in text.splitlines()
            if any(matched(p, line) for p in retention_patterns)
        ]
        explicit_years = []
        for line in matched_lines:
            for m in re.finditer(r"\b(\d+)\s*(?:years?|yrs?)\b", line, re.I):
                explicit_years.append(int(m.group(1)))
        word_years = {
            "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "eleven": 11, "twelve": 12,
        }
        for line in matched_lines:
            for word, number in word_years.items():
                if re.search(r"\b" + word + r"\s+years?\b", line, re.I):
                    explicit_years.append(number)

        retention_context = re.search(
            r"(?:patient|medical record|health record|retention|destroy)",
            text, re.I
        )
        if explicit_years and retention_context:
            value = min(explicit_years)
            plan_quote = short_verbatim_span(text, retention_patterns)
            if value < 10:
                add_finding(
                    findings,
                    "Hospital patient-record retention period may be shorter than the schedule minimum",
                    plan_quote, "conflict", "high",
                    "The policy states a numeric period below the schedule's 10-year hospital patient-record period. The schedule also requires retention until the patient's 21st birthday when that is later; confirm the record category and any other applicable periods.",
                    [], ["hospital_record_retention", "hospital_record_description"],
                    "Revise the period for hospital patient records to meet the cited minimum, including the later-of rule for patients under 21. Have records counsel validate record categories and any overlapping schedules.",
                    True,
                )
            else:
                add_finding(
                    findings,
                    "Hospital patient-record retention period",
                    plan_quote, "consistent", "none",
                    "The stated numeric period is at least 10 years, matching or exceeding the schedule's stated time component. Check separately that the policy also retains records until age 21 when later and does not destroy records subject to unresolved litigation.",
                    [], ["hospital_record_retention"],
                    "Retain the age-21-later rule and litigation hold in the policy, and validate other record categories against their schedules.",
                    True,
                )
        else:
            anchor = short_verbatim_span(text, POLICY_TYPES["records"]["anchor"])
            add_finding(
                findings,
                "Hospital patient-record retention period",
                anchor, "gap", "high",
                "The corpus supplies a minimum retention period for local public-hospital patient records, but the document does not clearly state a numeric period that can be checked.",
                [], ["hospital_record_retention", "hospital_record_description"],
                "State a retention period for hospital patient records that meets the schedule and accounts for the patient's age at last service.",
                True,
            )

        if explicit_years and retention_context:
            has_minor_rule = bool(re.search(
                r"(?:21(?:st)?\s*(?:birthday|years? of age)|until.{0,40}21|whichever later|whichever is later)",
                text, re.I
            ))
            if has_minor_rule:
                add_finding(
                    findings,
                    "Retention through age 21 when later",
                    short_verbatim_span(text, [r"21", r"whichever"]),
                    "consistent", "none",
                    "The policy text includes wording that appears to account for the schedule's later-of rule for patients reaching age 21.",
                    [], ["hospital_record_retention"],
                    "Keep the age-based rule and ensure it is applied to the covered patient-record categories.",
                )
            else:
                add_finding(
                    findings,
                    "Retention through age 21 when later",
                    short_verbatim_span(text, POLICY_TYPES["records"]["anchor"]),
                    "gap", "high",
                    "The hospital schedule requires retention for 10 years after the last service or until the patient's 21st birthday, whichever is later. The stated retention provision does not clearly include the age-based extension.",
                    [], ["hospital_record_retention"],
                    "Add the age-21-later condition for hospital patient records.",
                    True,
                )

        litigation_present = bool(re.search(
            r"litigation|legal hold|court case|pending action", text, re.I
        ))
        add_finding(
            findings,
            "Hold records related to unresolved litigation",
            short_verbatim_span(
                text,
                [r"litigation", r"legal hold"] if litigation_present
                else POLICY_TYPES["records"]["anchor"]
            ),
            "consistent" if litigation_present else "gap",
            "none" if litigation_present else "high",
            (
                "The policy text refers to litigation or a legal hold. Confirm it prevents destruction of hospital medical records related to litigation known not to be finally resolved."
                if litigation_present else
                "The schedule states that hospital medical records relating to litigation known not to be finally resolved may not be destroyed. The policy text does not clearly address that hold."
            ),
            [], ["hospital_litigation_hold"],
            "Add a process to suspend destruction of affected records while known litigation remains unresolved.",
            True,
        )

        if re.search(r"\brural health clinic\b|\brhc\b", text, re.I):
            rhc_has_period = bool(re.search(
                r"(?:rural health clinic|rhc).{0,100}\b\d+\s*(?:years?|yrs?)\b|"
                r"\b\d+\s*(?:years?|yrs?)\b.{0,100}(?:rural health clinic|rhc)",
                text, re.I | re.S
            ))
            add_finding(
                findings,
                "Rural health clinic record-period classification",
                short_verbatim_span(text, [r"rural health clinic", r"\brhc\b"]),
                "applicability_question" if rhc_has_period else "gap",
                "low" if rhc_has_period else "medium",
                "The schedule excerpt lists a seven-year period for patient records at rural health clinics certified for Medicare. Whether this entry applies depends on the clinic's certification and record category.",
                [], ["rhc_record_description", "rhc_record_retention"],
                "Confirm the clinic's certification and classify its records against the applicable schedule before setting a single retention period.",
                True,
            )

    # Part 2 is conditional; only emit detailed policy checks when the policy
    # itself signals that it covers SUD records or a Part 2 program.
    if detected and re.search(r"\bpart\s*2\b|42\s*cfr\s*part\s*2|\bsubstance use\b|\bsud\b", text, re.I):
        add_finding(
            findings,
            "Part 2 confidentiality and security safeguards",
            short_verbatim_span(text, [r"part\s*2", r"substance use", r"\bsud\b"]),
            "consistent" if re.search(r"formal polic|unauthorized use|unauthorized disclosure|patient identifying information", text, re.I) else "gap",
            "none" if re.search(r"formal polic|unauthorized use|unauthorized disclosure|patient identifying information", text, re.I) else "high",
            "Part 2 applies only to qualifying program records; the corpus requires formal safeguards against unauthorized uses and disclosures for covered records.",
            ["part2_security"], [],
            "Confirm Part 2 program status and expressly cover patient-identifying information in the policy's safeguards.",
            True,
        )
        if any(k in detected for k in ("workstation", "records", "privacy")):
            add_finding(
                findings,
                "Part 2 paper and electronic record destruction",
                short_verbatim_span(text, [r"part\s*2", r"substance use", r"\bsud\b"]),
                "consistent" if re.search(r"sanitiz|non.?retriev|secure destruction|irretriev", text, re.I) else "gap",
                "none" if re.search(r"sanitiz|non.?retriev|secure destruction|irretriev", text, re.I) else "high",
                "For covered Part 2 records, the corpus specifies destruction and media sanitization that render patient-identifying information non-retrievable.",
                ["part2_paper", "part2_electronic"], [],
                "Address secure destruction and sanitization for both paper and electronic Part 2 records.",
                True,
            )

    return findings


def applicable_rules(detected):
    rules = [
        {
            "law": "45 CFR Part 164 (HIPAA Security Rule)",
            "layer": "federal", "applies": "yes", "status": "in_force",
            "why": "The configured entity is a HIPAA covered entity; the excerpt imposes Security Rule duties for ePHI.",
            "citation": C["risk_analysis"],
        },
        {
            "law": "42 CFR Part 2",
            "layer": "federal", "applies": "unclear", "status": "in_force",
            "why": "It applies only if the district operates a qualifying federally assisted Part 2 program and the record is covered.",
            "citation": C["part2_scope"],
        },
        {
            "law": "Tex. Health & Safety Code ch. 181",
            "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force",
            "why": "The excerpt defines covered entities broadly to include governmental units and entities that obtain, store, or handle PHI.",
            "citation": C["texas_covered_entity"],
        },
        {
            "law": "Tex. Health & Safety Code ch. 183",
            "layer": "texas_privacy_ai", "applies": "unclear", "status": "in_force",
            "why": "The excerpt provides a covered-entity definition but not the operative electronic-health-record duties, so this tool cannot test those duties.",
            "citation": C["texas_183_definition"],
        },
        {
            "law": "13 Tex. Admin. Code §7.136, Local Schedule HR",
            "layer": "texas_local_government", "applies": "yes", "status": "in_force",
            "why": "The schedule expressly covers local public-health agencies, including public hospitals and hospital districts, and establishes minimum retention periods.",
            "citation": C["schedule_scope"],
        },
        {
            "law": "13 Tex. Admin. Code §7.126, Local Schedule GR",
            "layer": "texas_local_government", "applies": "yes", "status": "in_force",
            "why": "The entity is configured as a local government; the retrieved excerpt includes disaster-preparedness and continuity plans as local-government records.",
            "citation": C["continuity_record"],
        },
        {
            "law": "Tex. Health & Safety Code ch. 281",
            "layer": "enabling_act", "applies": "unclear", "status": "in_force",
            "why": "The excerpt is a specific hospital-district chapter and the district's county, population threshold, and enabling act are not supplied.",
            "citation": C["hsc281_records"],
        },
        {
            "law": "Tex. Health & Safety Code ch. 161, §161.032",
            "layer": "texas_local_government", "applies": "unclear", "status": "in_force",
            "why": "The cited confidentiality provision concerns medical-committee and compliance-officer material; whether a policy handles such material is fact-dependent.",
            "citation": C["hsc161_committee"],
        },
        {
            "law": "42 CFR Part 495",
            "layer": "federal", "applies": "unclear", "status": "in_force",
            "why": "The excerpt addresses eligible hospitals and CAHs in specified Promoting Interoperability attestation contexts, which are not established by the policy document.",
            "citation": C["cah_security"],
        },
        {
            "law": "Tex. Gov't Code ch. 2054 (local-government AI provisions)",
            "layer": "texas_local_government", "applies": "unclear", "status": "in_force",
            "why": "The corpus note says local government includes special districts and identifies AI provisions, but the retrieved excerpt does not supply their operative requirements.",
            "citation": C["ai_local_government_note"],
        },
    ]
    if "audit" in detected:
        rules.append({
            "law": "Proposed HIPAA Security Rule NPRM, 90 FR 898",
            "layer": "federal", "applies": "unclear", "status": "proposed",
            "why": "This is a proposal only, not current law; its proposed log-retention text is included solely for attorney review and is not used as a current-law finding.",
            "citation": C["proposed_log_retention"],
        })
    return [r for r in rules if r["citation"] is not None]


def build_attorney_review(text, detected):
    review = [
        {
            "issue": "Public Information Act, Open Meetings Act, and local-government records-law application",
            "why": "The corpus supplies source IDs for these laws but no substantive excerpts for the Public Information Act, Open Meetings Act, or the general Local Government Records Act. The checker therefore cannot decide disclosure, meeting, or records-management questions from this corpus.",
            "citations": [],
        },
        {
            "issue": "Texas electronic-health-record requirements under chapter 183",
            "why": "Only chapter 183 definitions are included. The operative text, including any storage, access, or other requirements, is not available in the corpus.",
            "citations": citation_list(["texas_183_definition"]),
        },
        {
            "issue": "Whether Part 2 applies to this district's SUD operations",
            "why": "Part 2 coverage depends on program function, federal assistance, and the records involved; the policy text alone may not resolve those facts.",
            "citations": citation_list(["part2_scope", "part2_security"]),
        },
        {
            "issue": "Breach-notification deadlines and recipients",
            "why": "The retrieved HIPAA excerpt contains breach definitions and some risk-assessment language, but not the operative notification deadlines, recipient rules, or all exceptions. No deadline is inferred or scored.",
            "citations": [],
        },
        {
            "issue": "Patient-access rights and response timeframes",
            "why": "The corpus does not include the operative HIPAA access provisions or the Texas statutes governing hospital/provider access requests. This checker does not infer a deadline.",
            "citations": [],
        },
        {
            "issue": "Which hospital-district enabling-act chapter applies",
            "why": "The corpus includes multiple district chapters, including a chapter expressly limited by county population. The district's county and enabling act are not supplied.",
            "citations": citation_list(["hsc281_records"]),
        },
    ]
    if re.search(r"\brural health clinic\b|\brhc\b", text, re.I):
        review.append({
            "issue": "Rural health clinic record classification",
            "why": "The schedule excerpt's RHC patient-record entry is limited to clinics certified for Medicare; the clinic's certification and whether it is freestanding or hospital-based must be confirmed.",
            "citations": citation_list(["rhc_record_retention", "rhc_medicaid_retention", "hospital_rhc_medicaid_retention"]),
        })
    if re.search(r"peer review|medical committee|compliance officer", text, re.I):
        review.append({
            "issue": "Medical-committee and compliance-officer confidentiality",
            "why": "The Texas excerpt protects specified committee and compliance-officer materials but excludes records made or maintained in the regular course of business; counsel should classify the records and function.",
            "citations": citation_list(["hsc161_committee"]),
        })
    if "audit" in detected:
        review.append({
            "issue": "Proposed HIPAA Security Rule log-retention provisions",
            "why": "The NPRM is proposed only and is not current law. It must not be treated as a binding retention obligation unless a later effective final rule is verified.",
            "citations": citation_list(["proposed_log_retention"]),
        })
    return review


def main():
    text = ""
    input_problem = None
    if len(sys.argv) != 2:
        input_problem = "Usage is python3 checker.py POLICY.md; no policy file was supplied."
    else:
        try:
            text = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            input_problem = "The input could not be read: " + str(exc)

    detected = detect_types(text)
    findings = make_rule_findings(text, detected)

    if input_problem:
        summary = input_problem + " No document-specific policy findings can be made."
    elif not text.strip():
        summary = "The input document is empty. No policy type or document-specific requirement can be assessed. The checker reports only its configured legal scope and limitations."
    elif detected:
        labels = [POLICY_TYPES[k]["label"] for k in detected]
        summary = (
            "The document text is classified as: " + "; ".join(labels) + ". "
            "Findings are based only on textual patterns and the supplied corpus; a consistent finding does not certify implementation or compliance."
        )
    else:
        summary = (
            "The document does not clearly match any of the eleven supported policy types. "
            "No type-specific checklist was run; consult the applicability notes and limitations before relying on this result."
        )

    entity_analysis = (
        "This checker is configured for a Texas hospital district operating a critical access hospital and rural health clinic and assumes HIPAA-covered-entity status as stated in the task scope. "
        "The Texas Health and Safety Code chapter 181 excerpt defines covered entity broadly and includes governmental units, while chapter 183 adopts the chapter 181 definition for its covered entity. "
        "Part 2 coverage is conditional on a qualifying program, federal assistance, and covered records; district-specific enabling-act applicability is not established by the document. "
        "Local Schedule HR expressly includes hospital districts, but individual record categories and RHC certification still require confirmation."
    )

    not_in_corpus = [
        "The operative Public Information Act and Open Meetings Act provisions are not included, so this program cannot assess access, disclosure, closed-meeting, or meeting-procedure requirements.",
        "The general Local Government Records Act chapters are listed in the source-ID table but their operative text is not included; only the retrieved Local Schedule HR and GR excerpts can be checked.",
        "The operative HIPAA Privacy Rule individual-access provisions and the Texas patient-access statutes are not included; no access deadline is guessed.",
        "The retrieved HIPAA breach excerpt does not provide notification deadlines, recipients, or all notification exceptions; those matters are not evaluated.",
        "The operative requirements of Texas Health and Safety Code chapter 183 are not present in the excerpt; only its covered-entity definition is available.",
        "The source corpus does not provide the district's enabling act, county, population, Medicare certification facts, or whether it operates a federally assisted Part 2 program."
    ]
    if not text.strip() and not input_problem:
        not_in_corpus.append("An empty document supplies no document quotation; the plan_quote exception is therefore used only if a finding is emitted.")
    if not detected and text.strip():
        not_in_corpus.append("The document did not match one of the eleven policy-type detection patterns, so the program cannot select a complete type-specific checklist.")

    output = {
        "document_summary": summary,
        "entity_type_analysis": entity_analysis,
        "applicable_rules": applicable_rules(detected),
        "findings": findings,
        "attorney_review": build_attorney_review(text, detected),
        "not_in_corpus": not_in_corpus,
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law."
    }
    sys.stdout.write(json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
