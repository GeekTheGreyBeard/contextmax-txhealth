#!/usr/bin/env python3
"""Offline, corpus-limited policy review for a Texas hospital district."""

import json
import re
import sys


# Literal copy of the supplied SOURCE ID TABLE. Citations with any other ID
# are discarded before they can appear in the output.
VALID_SOURCE_IDS = {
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
}


DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or certification claim. "
    "Every finding must be checked by qualified counsel against the official, current text of each law."
)

# Embedded legal knowledge: exact corpus quotations, sections, and source IDs.
C = {
    "hipaa_security": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(a)(1)",
        "quote": "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.",
    },
    "hipaa_privacy_safeguard": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(a)(3)",
        "quote": "Protect against any reasonably anticipated uses or disclosures of such information that are not permitted or required under subpart E of this part.",
    },
    "hipaa_maintenance": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(e)",
        "quote": "review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information",
    },
    "hipaa_risk": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(A)",
        "quote": "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.",
    },
    "hipaa_sanctions": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(C)",
        "quote": "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
    },
    "hipaa_activity_review": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(D)",
        "quote": "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
    },
    "hipaa_workforce": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(3)(i)",
        "quote": "Implement policies and procedures to ensure that all members of its workforce have appropriate access to electronic protected health information",
    },
    "hipaa_access_management": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(4)(i)",
        "quote": "Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part.",
    },
    "hipaa_termination": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(3)(ii)(C)",
        "quote": "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends",
    },
    "hipaa_incident": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(6)(ii)",
        "quote": "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    },
    "hipaa_contingency": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(i)",
        "quote": "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.",
    },
    "hipaa_backup": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(A)",
        "quote": "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
    },
    "hipaa_restore": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(B)",
        "quote": "Establish (and implement as needed) procedures to restore any loss of data.",
    },
    "hipaa_emergency_mode": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(C)",
        "quote": "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
    },
    "hipaa_access_copy": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.524",
        "quote": "including rights to examine and obtain a copy of their health records and to request corrections.",
    },
    "hipaa_minimum_necessary": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.502(b)",
        "quote": "requires a covered entity to make reasonable efforts to limit access to protected health information to those persons or classes of persons who need access to protected health information to carry out their duties",
    },
    "hipaa_baa_written": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(b)(3)",
        "quote": "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a).",
    },
    "hipaa_baa_subcontractor": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.314(a)(2)(i)(B)",
        "quote": "ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart",
    },
    "hipaa_baa_incident": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.314(a)(2)(i)(C)",
        "quote": "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.",
    },
    "hipaa_unique_id": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(i)",
        "quote": "Assign a unique name and/or number for identifying and tracking user identity.",
    },
    "hipaa_authentication": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(d)",
        "quote": "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
    },
    "hipaa_audit_controls": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(b)",
        "quote": "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
    },
    "hipaa_workstation": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(b)",
        "quote": "specify the proper functions to be performed, the manner in which those functions are to be performed",
    },
    "hipaa_workstation_security": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(c)",
        "quote": "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
    },
    "hipaa_device_controls": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(1)",
        "quote": "Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility",
    },
    "hipaa_disposal": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(i)",
        "quote": "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
    },
    "hipaa_media_reuse": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(ii)",
        "quote": "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
    },
    "hipaa_breach_deadline": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.404(c)",
        "quote": "the breach notification must still be mailed without unreasonable delay and in no case later than 60 calendar days after discovery of the breach.",
    },
    "hipaa_breach_assessment": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.402",
        "quote": "demonstrates through a risk assessment that there is a low probability that the protected health information has been compromised",
    },
    "tx_521_deadline": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code § 521.053(b)",
        "quote": "later than the 60th day after the date on which the person determines that the breach occurred",
    },
    "tx_521_ag_deadline": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code § 521.053(i)",
        "quote": "not later than the 30th day after the date on which the person determines that the breach occurred",
    },
    "tx_181_definition": {
        "source_id": "L2-tx-hsc-ch181-medical-records-privacy",
        "section": "Tex. Health & Safety Code § 181.001(b)(2)(A)",
        "quote": "The term includes a business associate, health care payer, governmental unit, information or computer management entity, school, health researcher, health care facility, clinic, health care provider, or person who maintains an Internet site",
    },
    "part2_security": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)",
        "quote": "formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information and to protect against reasonably anticipated threats or hazards to the security of patient identifying information.",
    },
    "part2_federal_assistance": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.12(b)(3)",
        "quote": "It is supported by funds provided by any department or agency of the United States by being a recipient of federal financial assistance in any form",
    },
    "part2_not_hipaa_security": {
        "source_id": "L1-fr-final-2024-02544-part2-sud-records",
        "section": "42 CFR 2.16 (preamble)",
        "quote": "the CARES Act did not make the HIPAA Security Rule applicable to part 2 programs.",
    },
    "cah_retention": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(c)",
        "quote": "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding.",
    },
    "cah_records_system": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(a)(1)-(3)",
        "quote": "The CAH maintains a clinical records system in accordance with written policies and procedures.",
    },
    "cah_access": {
        "source_id": "L1-fed-ecfr-42cfr482.13",
        "section": "42 CFR 482.13",
        "quote": "The hospital must not frustrate the legitimate efforts of individuals to gain access to their own medical records",
    },
    "tx_patient_retention": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4800-04",
        "quote": "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.",
    },
    "tx_records_minimum": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, Introduction",
        "quote": "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period.",
    },
    "tx_records_hold": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, Introduction",
        "quote": "A local government record may not be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated prior to the destruction",
    },
    "tx_records_hold_end": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, Introduction",
        "quote": "until the completion of the action and the resolution of all issues that arise from it or until the expiration of the retention period of the record, whichever is later.",
    },
    "tx_audit_retention": {
        "source_id": "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "section": "Local Schedule GR, GR5800-01",
        "quote": "Files needed for electronic data audits such as files or reports showing transactions accepted, rejected, suspended, and/or processed; history files/tapes; records of on-line updates to application files or security logs.",
    },
    "tx_pia_policy": {
        "source_id": "L3-tx-gov-ch552-public-information-act",
        "section": "Tex. Gov't Code ch. 552",
        "quote": "a policy statement or interpretation that has been adopted or issued by an agency;",
    },
    "tx_oma_definition": {
        "source_id": "L3-tx-gov-ch551-open-meetings-act",
        "section": "Tex. Gov't Code § 551.001(3)(H)",
        "quote": "the governing board of a special district created by law",
    },
    "enabling_act_clinic": {
        "source_id": "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
        "section": "Tex. Spec. Dist. Local Laws Code § 1073.104(b)",
        "quote": "The hospital system may include: (1) a medical care system; (2) rural health clinics;",
    },
    "proposed_security": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "Proposed 45 CFR 164.314(a)(2)(i)(D)",
        "quote": "a business associate agreement to include a provision for a business associate to report to the covered entity activation of its contingency plan",
    },
    "future_privacy_rule": {
        "source_id": "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "section": "45 CFR 164.524(c)(2)-(3), as amended",
        "quote": "a covered entity must provide an individual with access to their PHI in the form and format requested by the individual, if it is readily producible in such form and format",
    },
}


def citation(key):
    """Return a fresh, schema-valid citation or discard it."""
    raw = C.get(key)
    if not raw or raw.get("source_id") not in VALID_SOURCE_IDS:
        return None
    quote = raw.get("quote", "")
    words = quote.split()
    if len(words) > 40:
        quote = " ".join(words[:40])
        words = quote.split()
    if len(words) < 8:
        return None
    return {
        "source_id": raw["source_id"],
        "section": raw["section"],
        "quote": quote,
    }


def valid_citations(keys):
    result = []
    seen = set()
    for key in keys:
        item = citation(key)
        if item:
            signature = (item["source_id"], item["section"], item["quote"])
            if signature not in seen:
                result.append(item)
                seen.add(signature)
    return result


POLICY_TYPES = [
    {
        "id": "privacy_manual",
        "name": "HIPAA privacy policies and procedures (privacy manual)",
        "detect": [
            r"\bprivacy manual\b",
            r"\bhipaa privacy polic",
            r"\bnotice of privacy practices\b",
            r"\bprivacy polic(?:y|ies)\b",
            r"\bminimum necessary\b",
        ],
        "heading": r"privacy|hipaa",
    },
    {
        "id": "baa",
        "name": "Business associate agreement",
        "detect": [
            r"\bbusiness associate agreement\b",
            r"\bbaa\b",
            r"\bsubcontractor agreement\b",
        ],
        "heading": r"business associate|baa",
    },
    {
        "id": "sanctions",
        "name": "Workforce sanctions policy",
        "detect": [
            r"\bsanction policy\b",
            r"\bworkforce discipline\b",
            r"\bhipaa discipline\b",
            r"\bdisciplinary action.*(?:privacy|security|hipaa)\b",
        ],
        "heading": r"sanction|disciplin",
    },
    {
        "id": "authentication",
        "name": "User identification and authentication policy",
        "detect": [
            r"\buser identification\b",
            r"\buser authentication\b",
            r"\bauthentication policy\b",
            r"\bunique user id",
            r"\bidentity and access management\b",
        ],
        "heading": r"identification|authentication|user access",
    },
    {
        "id": "audit",
        "name": "Audit logging and review policy",
        "detect": [
            r"\baudit logging\b",
            r"\baudit log(?:ging)? policy\b",
            r"\blog review policy\b",
            r"\binformation system activity review\b",
        ],
        "heading": r"audit|log",
    },
    {
        "id": "workstation",
        "name": "Workstation and device use policy",
        "detect": [
            r"\bworkstation use\b",
            r"\bdevice and media controls?\b",
            r"\bworkstation and device\b",
            r"\bacceptable use policy\b",
            r"\bmobile device policy\b",
        ],
        "heading": r"workstation|device|acceptable use",
    },
    {
        "id": "breach",
        "name": "Breach notification policy",
        "detect": [
            r"\bbreach notification\b",
            r"\bdata breach polic",
            r"\bpatient breach notice\b",
            r"\bnotification of breaches\b",
        ],
        "heading": r"breach|notification",
    },
    {
        "id": "incident",
        "name": "Security incident response policy",
        "detect": [
            r"\bsecurity incident response\b",
            r"\bincident response plan\b",
            r"\bcyber incident response\b",
            r"\bsecurity incident polic",
        ],
        "heading": r"incident|response",
    },
    {
        "id": "backup",
        "name": "Data backup policy",
        "detect": [
            r"\bdata backup policy\b",
            r"\bbackup and recovery policy\b",
            r"\bbackup policy\b",
            r"\bbackup procedures\b",
        ],
        "heading": r"backup|recovery",
    },
    {
        "id": "contingency",
        "name": "Contingency planning (disaster recovery / emergency mode) policy",
        "detect": [
            r"\bcontingency plan",
            r"\bcontingency planning\b",
            r"\bdisaster recovery plan\b",
            r"\bemergency mode operation\b",
        ],
        "heading": r"contingency|disaster|emergency",
    },
    {
        "id": "records",
        "name": "Patient access to health records and medical records retention / destruction policy",
        "detect": [
            r"\bmedical records? retention\b",
            r"\bpatient records? retention\b",
            r"\bmedical records? destruction\b",
            r"\bpatient access to (?:health|medical) records?\b",
            r"\bhealth records? access\b",
        ],
        "heading": r"record|retention|access|destruction",
    },
]


# Each check is a deterministic text indicator, not a legal conclusion based
# solely on keyword presence. Citations give the legal standard being checked.
CHECKS = [
    {
        "types": ["privacy_manual"],
        "topic": "Uses, disclosures, and minimum-necessary access",
        "patterns": [r"minimum necessary", r"need[- ]to[- ]know", r"authorized uses?", r"permitted uses?", r"disclosures?"],
        "fed": ["hipaa_privacy_safeguard", "hipaa_minimum_necessary"],
        "tx": [],
        "severity": "high",
        "action": "State the permitted-use and disclosure rules, role-appropriate access, and minimum-necessary process; have counsel verify the complete Privacy Rule provisions.",
    },
    {
        "types": ["privacy_manual"],
        "topic": "Individual access and correction rights",
        "patterns": [r"access request", r"inspect", r"obtain a copy", r"amend(?:ment)?", r"correct(?:ion)?"],
        "fed": ["hipaa_access_copy"],
        "tx": [],
        "severity": "medium",
        "action": "Include a documented process for receiving and handling patient access and correction requests, and verify deadlines and exceptions against current law.",
    },
    {
        "types": ["baa"],
        "topic": "Written satisfactory assurances and subcontractor agreements",
        "patterns": [r"written (?:contract|agreement)", r"business associate agreement", r"subcontractor", r"downstream"],
        "fed": ["hipaa_baa_written", "hipaa_baa_subcontractor"],
        "tx": [],
        "severity": "high",
        "action": "Ensure the written agreement documents required assurances and flows applicable safeguards and obligations to subcontractors.",
    },
    {
        "types": ["baa"],
        "topic": "Business associate security-incident reporting",
        "patterns": [r"security incident", r"report.{0,50}(?:covered entity|district)", r"notify.{0,50}(?:covered entity|district)"],
        "fed": ["hipaa_baa_incident"],
        "tx": [],
        "severity": "high",
        "action": "Include reporting of security incidents to the covered entity and address breach reporting separately; tailor operational details to the actual relationship.",
    },
    {
        "types": ["sanctions"],
        "topic": "Appropriate workforce sanctions for security-policy violations",
        "patterns": [r"sanction", r"disciplin", r"corrective action", r"termination"],
        "fed": ["hipaa_sanctions"],
        "tx": [],
        "severity": "medium",
        "action": "Specify how appropriate sanctions are applied for security-policy violations and ensure the policy is consistent with district disciplinary processes.",
    },
    {
        "types": ["authentication"],
        "topic": "Unique user identification and identity verification",
        "patterns": [r"unique (?:user )?(?:id|identifier|identification)", r"user id", r"individual account", r"authenticate", r"authentication", r"verify.{0,30}identit"],
        "fed": ["hipaa_unique_id", "hipaa_authentication"],
        "tx": [],
        "severity": "high",
        "action": "Require unique user identification and procedures that verify the identity of each person seeking access; address exceptions and emergency access as appropriate.",
    },
    {
        "types": ["authentication"],
        "topic": "Role-based access authorization and access changes",
        "patterns": [r"role[- ]based", r"least privilege", r"access authorization", r"access rights", r"modify.{0,30}access", r"terminate.{0,30}access"],
        "fed": ["hipaa_access_management", "hipaa_termination"],
        "tx": [],
        "severity": "high",
        "action": "Define how access is granted, reviewed, changed, and terminated in accordance with job duties and the individual's authorization.",
    },
    {
        "types": ["audit"],
        "topic": "Recording and regularly reviewing information-system activity",
        "patterns": [r"audit log", r"audit trail", r"system log", r"access report", r"log review", r"review.{0,30}log"],
        "fed": ["hipaa_audit_controls", "hipaa_activity_review"],
        "tx": [],
        "severity": "high",
        "action": "Describe which relevant systems generate activity records and how responsible staff regularly examine them and respond to suspicious activity.",
    },
    {
        "types": ["audit"],
        "topic": "Retention and disposition of local-government audit records",
        "patterns": [r"retain", r"retention", r"recordkeeping", r"records schedule", r"records management"],
        "fed": [],
        "tx": ["tx_audit_retention", "tx_records_minimum", "tx_records_hold"],
        "severity": "medium",
        "action": "Tie audit-log disposition to applicable local-government schedules and suspend destruction when a hold or listed action applies.",
    },
    {
        "types": ["workstation"],
        "topic": "Permitted workstation functions and secure workstation use",
        "patterns": [r"workstation", r"endpoint", r"permitted use", r"authorized use", r"screen lock", r"physical safeguard"],
        "fed": ["hipaa_workstation", "hipaa_workstation_security"],
        "tx": [],
        "severity": "medium",
        "action": "Identify permitted workstation functions and use, relevant surroundings, and physical safeguards that restrict access to authorized users.",
    },
    {
        "types": ["workstation"],
        "topic": "Device movement, disposal, and media reuse",
        "patterns": [r"device", r"media", r"portable", r"disposal", r"sanitize", r"sanitization", r"re[- ]use", r"receipt and removal"],
        "fed": ["hipaa_device_controls", "hipaa_disposal", "hipaa_media_reuse"],
        "tx": [],
        "severity": "high",
        "action": "Address device receipt and movement, secure final disposition, and removal of ePHI before media are reused.",
    },
    {
        "types": ["breach"],
        "topic": "Breach notification deadline and Texas reporting trigger",
        "patterns": [r"breach", r"notify", r"notification", r"affected individual", r"attorney general"],
        "fed": ["hipaa_breach_deadline"],
        "tx": ["tx_521_deadline"],
        "severity": "high",
        "action": "State a deadline no longer than the applicable federal and Texas limits, with the correct discovery or determination trigger; specify conditional Texas Attorney General reporting.",
    },
    {
        "types": ["breach"],
        "topic": "Documented breach assessment",
        "patterns": [r"risk assessment", r"low probability", r"compromis", r"breach determination", r"document.{0,30}assessment"],
        "fed": ["hipaa_breach_assessment"],
        "tx": [],
        "severity": "high",
        "action": "Require a documented breach assessment when relying on the low-probability-of-compromise standard; confirm the current regulatory text and applicable exceptions.",
    },
    {
        "types": ["incident"],
        "topic": "Identify, respond to, mitigate, and document security incidents",
        "patterns": [r"identify", r"respond", r"mitigat", r"document", r"investigat", r"contain"],
        "fed": ["hipaa_incident"],
        "tx": [],
        "severity": "high",
        "action": "Set out incident identification, response, practicable mitigation, documentation, and escalation responsibilities.",
    },
    {
        "types": ["backup"],
        "topic": "Retrievable exact copies of ePHI and restoration",
        "patterns": [r"backup", r"back up", r"exact cop", r"retriev", r"restore", r"restoration"],
        "fed": ["hipaa_backup", "hipaa_restore"],
        "tx": [],
        "severity": "high",
        "action": "Specify procedures for creating and maintaining retrievable exact copies of ePHI and restoring lost data.",
    },
    {
        "types": ["contingency"],
        "topic": "Emergency response and continuity of critical processes",
        "patterns": [r"emergency", r"contingency", r"disaster", r"system failure", r"security incident", r"emergency mode"],
        "fed": ["hipaa_contingency", "hipaa_emergency_mode"],
        "tx": [],
        "severity": "high",
        "action": "Cover emergencies that damage systems and procedures to continue critical processes while protecting ePHI in emergency mode.",
    },
    {
        "types": ["contingency"],
        "topic": "Testing, revision, and prioritization of contingency plans",
        "patterns": [r"test", r"exercise", r"revise", r"review", r"criticality", r"priorit"],
        "fed": ["hipaa_restore", "hipaa_emergency_mode"],
        "tx": [],
        "severity": "medium",
        "action": "Document plan review and testing, restoration priorities, and changes made in response to test results and operational needs.",
    },
    {
        "types": ["records"],
        "topic": "Clinical-record system, confidentiality, and patient access",
        "patterns": [r"patient record", r"medical record", r"clinical record", r"access", r"confidential", r"release of information"],
        "fed": ["cah_records_system", "cah_access", "hipaa_access_copy"],
        "tx": [],
        "severity": "high",
        "action": "Maintain written clinical-record procedures and a practical access process that protects confidentiality without frustrating legitimate patient access.",
    },
    {
        "types": ["records"],
        "topic": "Minimum retention period for CAH and Texas local-hospital patient records",
        "patterns": [r"retention", r"retain", r"preserv", r"destroy", r"destruction", r"disposal"],
        "fed": ["cah_retention"],
        "tx": ["tx_patient_retention", "tx_records_minimum"],
        "severity": "high",
        "action": "Use the applicable Texas local-hospital schedule and any longer state or proceeding-based period; verify which schedule applies to hospital and RHC records.",
    },
    {
        "types": ["records"],
        "topic": "Legal holds before records destruction",
        "patterns": [r"litigation", r"legal hold", r"public information request", r"audit", r"claim", r"administrative review", r"hold"],
        "fed": [],
        "tx": ["tx_records_hold", "tx_records_hold_end"],
        "severity": "high",
        "action": "Prohibit destruction while a listed action is pending and retain the record until the action is resolved or the retention period ends, whichever is later.",
    },
]


def detect_types(text):
    lower = text.lower()
    found = []
    for policy in POLICY_TYPES:
        if any(re.search(pattern, lower, re.I | re.S) for pattern in policy["detect"]):
            found.append(policy)
    return found


def word_span(text, start, end, max_words=40):
    """Return a contiguous input substring, capped at max_words whitespace tokens."""
    tokens = list(re.finditer(r"\S+", text))
    if not tokens:
        return ""
    indices = [i for i, token in enumerate(tokens) if token.start() < end and token.end() > start]
    if not indices:
        return ""
    center = indices[0]
    left = max(0, center - min(12, max_words // 3))
    right = min(len(tokens), left + max_words)
    left = max(0, right - max_words)
    return text[tokens[left].start():tokens[right - 1].end()].strip()


def document_quote(text, patterns=None, policy=None):
    """Choose a short verbatim span, preferring a relevant line or policy heading."""
    if not text.strip():
        return ""
    lines = text.splitlines()
    candidate_patterns = list(patterns or [])
    if policy:
        candidate_patterns.extend(policy.get("detect", []))
        candidate_patterns.append(policy.get("heading", r"$^"))

    for line in lines:
        if not line.strip():
            continue
        for pattern in candidate_patterns:
            match = re.search(pattern, line, re.I)
            if match:
                return word_span(line, match.start(), match.end())

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") and stripped.lstrip("# ").strip():
            return word_span(line, 0, len(line))
    for line in lines:
        if line.strip():
            return word_span(line, 0, len(line))
    return ""


def add_finding(findings, text, policy, topic, plan_patterns, category, severity,
                analysis, federal_keys, texas_keys, action, needs_attorney=False):
    plan_quote = document_quote(text, plan_patterns, policy)
    if text.strip() and not plan_quote:
        plan_quote = document_quote(text, policy=policy)
    if not text.strip():
        plan_quote = ""
    federal = valid_citations(federal_keys)
    texas = valid_citations(texas_keys)
    # Findings must have at least one legally grounded, valid citation.
    if not federal and not texas:
        return
    findings.append({
        "id": "F" + str(len(findings) + 1),
        "topic": topic,
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": analysis[:1200],
        "federal_citations": federal,
        "texas_citations": texas,
        "recommended_action": action,
        "needs_attorney": bool(needs_attorney),
    })


def run_checks(text, selected):
    findings = []
    selected_ids = {item["id"] for item in selected}
    lower = text.lower()

    if not text.strip():
        return findings

    for check in CHECKS:
        if not selected_ids.intersection(check["types"]):
            continue
        match = next((re.search(p, text, re.I | re.S) for p in check["patterns"]
                      if re.search(p, text, re.I | re.S)), None)
        present = match is not None
        topic_patterns = check["patterns"] if present else []
        if present:
            category = "consistent"
            severity = "none"
            analysis = (
                "The document contains an express textual indicator for this topic. "
                "That supports a consistent finding on the text reviewed, but does not establish that the procedure is complete or implemented."
            )
        else:
            category = "gap"
            severity = check["severity"]
            analysis = (
                "No express provision addressing this requirement was located in the policy text reviewed. "
                "The cited rule is the benchmark; absence in this document is not a finding about other policies or actual practice."
            )
        add_finding(
            findings, text, next((p for p in selected if p["id"] in check["types"]), selected[0]),
            check["topic"], topic_patterns, category, severity, analysis,
            check["fed"], check["tx"], check["action"],
        )

    # Test explicit breach deadlines. A stated deadline longer than 60 days is
    # a conflict; a missing deadline is already covered by the breach check.
    if "breach" in selected_ids:
        breach_lines = [
            line for line in text.splitlines()
            if re.search(r"breach|notification|notify|notice", line, re.I)
        ]
        for line in breach_lines:
            day_values = [
                int(value) for value in re.findall(
                    r"\b(\d{1,3})\s*(?:calendar\s+)?days?\b", line, re.I
                )
            ]
            if any(value > 60 for value in day_values):
                add_finding(
                    findings, text, next(p for p in selected if p["id"] == "breach"),
                    "Stated breach-notification deadline exceeds 60 days",
                    [r"\b\d{1,3}\s*(?:calendar\s+)?days?\b"],
                    "conflict", "high",
                    "The policy text states a breach-notification period longer than 60 days. The corpus gives a federal outside limit of 60 calendar days after discovery and a conditional Texas limit of 60 days after determination.",
                    ["hipaa_breach_deadline"], ["tx_521_deadline"],
                    "Revise the deadline so it does not exceed the applicable federal or Texas limit, and preserve any shorter contractual or operational deadline.",
                    True,
                )
                break

    # Check stated patient-medical-record periods against the Texas hospital
    # schedule. The RHC-specific applicability of a particular record category
    # is not inferred from a short text match.
    if "records" in selected_ids:
        retention_lines = [
            line for line in text.splitlines()
            if re.search(r"patient|medical|clinical|health record", line, re.I)
            and re.search(r"\b\d+\s*(?:calendar\s+)?years?\b", line, re.I)
        ]
        has_rhc_only_context = bool(re.search(r"\bRHC\b|rural health clinic", text, re.I)) and not bool(
            re.search(r"\bhospital patient records?\b|\bCAH patient records?\b", text, re.I)
        )
        if not has_rhc_only_context:
            for line in retention_lines:
                years = [int(v) for v in re.findall(r"\b(\d+)\s*(?:calendar\s+)?years?\b", line, re.I)]
                has_age_rule = bool(re.search(r"\b21(?:st)?\s*birthday\b|until age 21", line, re.I))
                if years and min(years) < 10 and not has_age_rule:
                    add_finding(
                        findings, text, next(p for p in selected if p["id"] == "records"),
                        "Patient-record retention period is shorter than the Texas hospital schedule",
                        [r"\b\d+\s*(?:calendar\s+)?years?\b"],
                        "texas_stricter", "high",
                        "The stated patient/medical-record period is shorter than the retrieved Texas Local Schedule HR hospital patient-record period. The CAH federal minimum is six years, but the retrieved Texas schedule states a longer minimum; confirm the record category and applicable schedule.",
                        ["cah_retention"], ["tx_patient_retention", "tx_records_minimum"],
                        "Do not use a period below the applicable Texas schedule; verify hospital, clinic, Medicaid, and other record categories with records counsel.",
                        True,
                    )
                    break

    # A HIPAA privacy/security document may need a separate Part 2 analysis,
    # but Part 2 coverage depends on the program and federal-assistance facts.
    if re.search(r"\bSUD\b|substance use|part 2|substance abuse", text, re.I):
        part2_present = re.search(r"formal polic|unauthorized use|patient identifying information|part 2", text, re.I)
        add_finding(
            findings, text, selected[0],
            "Conditional 42 CFR Part 2 safeguards for SUD records",
            [r"SUD|substance use|part 2|substance abuse"],
            "consistent" if part2_present else "applicability_question",
            "none" if part2_present else "low",
            "The policy mentions SUD/Part 2. Part 2 security policies apply when the program and records meet the rule's coverage conditions; this text match cannot decide those facts.",
            ["part2_security"], [],
            "Confirm whether the relevant program is federally assisted and subject to Part 2, then align its policies with 42 CFR 2.16 and applicable state protections.",
            True,
        )

    # Catch a policy that expressly states a proposed NPRM requirement as
    # already binding. Merely mentioning the proposal does not trigger this.
    if re.search(r"proposed rule|NPRM|90 FR 898", text, re.I) and re.search(
        r"\bmandatory\b|\brequired by law\b|\bmust.{0,50}(?:24 hours|one hour|72 hours|multi.factor)\b",
        text, re.I | re.S
    ):
        add_finding(
            findings, text, selected[0],
            "Proposed HIPAA Security Rule provisions must not be presented as current law",
            [r"proposed rule|NPRM|90 FR 898|mandatory|required by law"],
            "conflict", "medium",
            "The text appears to characterize an NPRM-related requirement as binding. The cited proposal is not in force and must not be treated as current law.",
            ["proposed_security"], [],
            "Label any NPRM-based provision as proposed or as an internal control choice, not as a current legal mandate.",
            True,
        )

    return findings


def applicable_rules():
    # Rules are included because the supplied entity scope identifies a Texas
    # hospital district and CAH. Conditional facts are explicitly labeled.
    rows = [
        {
            "law": "HIPAA Security Rule, 45 CFR Part 164",
            "layer": "federal", "applies": "yes", "status": "in_force",
            "why": "The supplied scope identifies the district as a HIPAA covered entity; the current Security Rule governs its ePHI safeguards.",
            "cite": "hipaa_security",
        },
        {
            "law": "HIPAA Privacy Rule, 45 CFR Part 164",
            "layer": "federal", "applies": "yes", "status": "in_force",
            "why": "The supplied scope identifies a covered entity, and the corpus describes individual rights and privacy safeguards under the Privacy Rule.",
            "cite": "hipaa_access_copy",
        },
        {
            "law": "HIPAA Breach Notification Rule, 45 CFR Part 164, Subpart D",
            "layer": "federal", "applies": "yes", "status": "in_force",
            "why": "The supplied scope identifies a covered entity, so the federal breach-notification framework is relevant to the breach policy.",
            "cite": "hipaa_breach_deadline",
        },
        {
            "law": "Business associate requirements, 45 CFR 164.308(b) and 164.314(a)",
            "layer": "federal", "applies": "yes", "status": "in_force",
            "why": "These requirements apply when the district permits a business associate to create, receive, maintain, or transmit ePHI on its behalf.",
            "cite": "hipaa_baa_written",
        },
        {
            "law": "42 CFR Part 2 confidentiality and security",
            "layer": "federal", "applies": "unclear", "status": "in_force",
            "why": "Part 2 depends on whether a program provides SUD services and meets the federal-assistance and other coverage conditions; those facts are not supplied.",
            "cite": "part2_federal_assistance",
        },
        {
            "law": "Texas Medical Records Privacy, Tex. Health & Safety Code ch. 181",
            "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force",
            "why": "The supplied entity is a governmental health-care provider, and the corpus definition expressly includes governmental units and health-care facilities.",
            "cite": "tx_181_definition",
        },
        {
            "law": "Texas breach notification, Tex. Bus. & Com. Code § 521.053",
            "layer": "texas_privacy_ai", "applies": "unclear", "status": "in_force",
            "why": "The provision may apply when the district owns or maintains computerized data containing the statutory sensitive personal information; the record content and trigger facts are unknown.",
            "cite": "tx_521_deadline",
        },
        {
            "law": "CAH clinical-record conditions, 42 CFR 485.638",
            "layer": "federal", "applies": "yes", "status": "in_force",
            "why": "The supplied scope says the district operates a critical access hospital, for which the corpus provides clinical-record system, protection, and retention standards.",
            "cite": "cah_retention",
        },
        {
            "law": "Texas Local Schedule HR, 13 Tex. Admin. Code § 7.136",
            "layer": "texas_local_government", "applies": "yes", "status": "in_force",
            "why": "The supplied scope is a local hospital district; the schedule excerpt includes records of local public hospitals and hospital districts.",
            "cite": "tx_patient_retention",
        },
        {
            "law": "Texas Local Schedule GR, 13 Tex. Admin. Code § 7.126",
            "layer": "texas_local_government", "applies": "yes", "status": "in_force",
            "why": "The schedule covers records common to local governments, including electronic audit-trail records.",
            "cite": "tx_audit_retention",
        },
        {
            "law": "Texas Public Information Act, Tex. Gov't Code ch. 552",
            "layer": "texas_local_government", "applies": "yes", "status": "in_force",
            "why": "A Texas hospital district is a local governmental entity; the excerpt addresses public information concerning adopted policies, but does not supply all exceptions.",
            "cite": "tx_pia_policy",
        },
        {
            "law": "Texas Open Meetings Act, Tex. Gov't Code ch. 551",
            "layer": "texas_local_government", "applies": "yes", "status": "in_force",
            "why": "The corpus definition of governmental body includes the governing board of a special district created by law.",
            "cite": "tx_oma_definition",
        },
        {
            "law": "North Runnels County Hospital District enabling act, Tex. Spec. Dist. Local Laws Code ch. 1073",
            "layer": "enabling_act", "applies": "unclear", "status": "in_force",
            "why": "The corpus contains this specific district's enabling act, but the supplied scope does not establish that this is the district named in that act.",
            "cite": "enabling_act_clinic",
        },
        {
            "law": "HIPAA Security Rule NPRM, 90 FR 898",
            "layer": "federal", "applies": "unclear", "status": "proposed",
            "why": "This is a proposal only, not current law; it is included solely to prevent proposed requirements from being misreported as binding.",
            "cite": "proposed_security",
        },
        {
            "law": "HIPAA Privacy Rule coordinated-care amendments, 91 FR 74848",
            "layer": "federal", "applies": "yes", "status": "final_not_yet_effective",
            "why": "The final amendments are not yet effective or within their compliance date as of the corpus retrieval date; treat them as prospective only.",
            "cite": "future_privacy_rule",
        },
    ]

    result = []
    for row in rows:
        cite = citation(row["cite"])
        if not cite:
            continue
        result.append({
            "law": row["law"],
            "layer": row["layer"],
            "applies": row["applies"],
            "status": row["status"],
            "why": row["why"],
            "citation": cite,
        })
    return result


def make_output(text):
    selected = detect_types(text)
    if selected:
        names = [p["name"] for p in selected]
        summary = (
            "The document appears to address " + "; ".join(names) + ". "
            "This offline, corpus-limited review reports textual indicators and gaps, not verified implementation or legal compliance."
        )
        analysis = (
            "The supplied scope identifies a Texas hospital district, a HIPAA covered entity, a critical access hospital, and a rural health clinic. "
            "HIPAA applies on the stated covered-entity facts; Texas Health and Safety Code chapter 181's retrieved definition includes governmental units and health-care facilities. "
            "The Open Meetings Act excerpt includes a special-district governing board, and local-government retention schedules are relevant to district records. "
            "Part 2 applies only if the relevant SUD program and federal-assistance facts satisfy its definition. The specific district enabling act is not established by the supplied facts."
        )
        findings = run_checks(text, selected)
    else:
        summary = (
            "No one of the eleven listed policy types was confidently identified from the document text. "
            "The program reports the entity-level rules it can identify, but did not perform type-specific checklist findings."
        )
        analysis = (
            "The supplied scope describes a Texas hospital district that is a HIPAA covered entity and operates a critical access hospital and rural health clinic. "
            "Texas chapter 181's retrieved definition includes governmental units and health-care facilities; the district board is included in the Open Meetings Act definition. "
            "Part 2 remains conditional on program and federal-assistance facts, and the district's specific enabling act is unknown."
        )
        findings = []

    not_in_corpus = [
        "The corpus does not provide the full Texas Public Information Act provisions governing patient-record exceptions, request-response deadlines, or all confidentiality exceptions; do not infer them from this review.",
        "The corpus does not provide the full Open Meetings Act procedural requirements or the complete Texas Local Government Records Act chapters; only the cited definitions and retention-schedule excerpts were reviewed.",
        "The corpus does not provide the operative Texas AI/local-government provisions in enough substantive detail to assess an AI policy. No Texas AI requirement is inferred.",
        "The corpus does not provide a complete rural health clinic medical-record retention rule or resolve which schedule applies to every RHC record category.",
        "The corpus does not provide the complete HIPAA Privacy Rule text, all breach-notification provisions, or all state and federal medical-record access rules; counsel should verify them in current official text.",
    ]
    if not selected:
        not_in_corpus.insert(
            0,
            "The input does not identify one of the eleven policy types with sufficient confidence for a type-specific review.",
        )

    attorney_review = [
        {
            "issue": "Whether the district operates a federally assisted Part 2 program and which records and holders are covered.",
            "why": "Part 2 coverage is conditional; the corpus gives the federal-assistance definition but not the district's program-specific funding, licensing, or operational facts.",
            "citations": valid_citations(["part2_federal_assistance", "part2_security"]),
        },
        {
            "issue": "Which Texas hospital, clinic, Medicaid, and local-government retention categories apply to each record series.",
            "why": "The corpus contains a Texas hospital patient-record schedule and RHC Medicaid entries, but does not resolve the district's exact facility and record-category facts.",
            "citations": valid_citations(["tx_patient_retention", "cah_retention", "tx_records_minimum"]),
        },
        {
            "issue": "The district's precise enabling act and any district-specific policy approval requirements.",
            "why": "The retrieved enabling-act excerpt is for North Runnels County Hospital District; the supplied scope does not identify that district.",
            "citations": valid_citations(["enabling_act_clinic"]),
        },
        {
            "issue": "Applicability and coordination of Texas breach-notification duties with HIPAA for a particular incident.",
            "why": "Texas chapter 521's trigger depends on the information and incident facts, including whether the required number of Texas residents is affected.",
            "citations": valid_citations(["tx_521_deadline", "tx_521_ag_deadline", "hipaa_breach_deadline"]),
        },
    ]

    return {
        "document_summary": summary,
        "entity_type_analysis": analysis,
        "applicable_rules": applicable_rules(),
        "findings": findings,
        "attorney_review": attorney_review,
        "not_in_corpus": not_in_corpus,
        "disclaimer": DISCLAIMER,
    }


def main():
    if len(sys.argv) != 2:
        # Keep stdout to one JSON object even for an invocation error.
        output = {
            "document_summary": "No policy file was supplied, so no document review was performed.",
            "entity_type_analysis": "The program expects one UTF-8 policy file path.",
            "applicable_rules": applicable_rules(),
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": ["Usage: python3 checker.py POLICY.md"],
            "disclaimer": DISCLAIMER,
        }
        print(json.dumps(output, ensure_ascii=False))
        return 0

    try:
        with open(sys.argv[1], "r", encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeError) as exc:
        output = {
            "document_summary": "The policy file could not be read; no document review was performed.",
            "entity_type_analysis": "No document content was available for policy-type or entity-specific analysis.",
            "applicable_rules": applicable_rules(),
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": ["Input read error: " + str(exc)],
            "disclaimer": DISCLAIMER,
        }
        print(json.dumps(output, ensure_ascii=False))
        return 0

    print(json.dumps(make_output(text), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
