#!/usr/bin/env python3
"""Offline, corpus-limited review of a single Texas hospital-district policy."""

import json
import re
import sys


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

VALID_SOURCE_IDS = set(SOURCE_ID_TABLE.split())


# Each quote below is a verbatim excerpt from the identified corpus source.
# Citation construction additionally checks the source ID and quote length.
CITATION_DATA = {
    "hipaa_general": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(a)(1)",
        "quote": "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.",
    },
    "hipaa_flexibility": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(b)(2)(ii)(B)",
        "quote": "Document why it would not be reasonable and appropriate to implement the implementation specification",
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
    "hipaa_assigned_official": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(2)",
        "quote": "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.",
    },
    "hipaa_termination": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(3)(ii)(C)",
        "quote": "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends or as required by determinations made as specified in paragraph (a)(3)(ii)(B) of this section.",
    },
    "hipaa_access_rights": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(4)(ii)(C)",
        "quote": "Implement policies and procedures that, based upon the covered entity's or the business associate's access authorization policies, establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.",
    },
    "hipaa_training": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(5)(i)",
        "quote": "Implement a security awareness and training program for all members of its workforce (including management).",
    },
    "hipaa_incident_response": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(6)(ii)",
        "quote": "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    },
    "hipaa_contingency": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(i)",
        "quote": "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.",
    },
    "hipaa_data_backup": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(A)",
        "quote": "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
    },
    "hipaa_disaster_recovery": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(B)",
        "quote": "Establish (and implement as needed) procedures to restore any loss of data.",
    },
    "hipaa_emergency_mode": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(C)",
        "quote": "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
    },
    "hipaa_contingency_testing": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(D)",
        "quote": "Implement procedures for periodic testing and revision of contingency plans.",
    },
    "hipaa_criticality": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(7)(ii)(E)",
        "quote": "Assess the relative criticality of specific applications and data in support of other contingency plan components.",
    },
    "hipaa_workstation_use": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(b)",
        "quote": "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation that can access electronic protected health information.",
    },
    "hipaa_workstation_security": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(c)",
        "quote": "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
    },
    "hipaa_device_controls": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(1)",
        "quote": "Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.",
    },
    "hipaa_device_disposal": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(i)",
        "quote": "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
    },
    "hipaa_media_reuse": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.310(d)(2)(ii)",
        "quote": "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
    },
    "hipaa_unique_id": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(i)",
        "quote": "Assign a unique name and/or number for identifying and tracking user identity.",
    },
    "hipaa_person_authentication": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(d)",
        "quote": "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
    },
    "hipaa_auto_logoff": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(iii)",
        "quote": "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
    },
    "hipaa_audit_controls": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(b)",
        "quote": "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
    },
    "hipaa_encryption": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(iv)",
        "quote": "Implement a mechanism to encrypt and decrypt electronic protected health information.",
    },
    "hipaa_maintenance": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(e)",
        "quote": "A covered entity or business associate must review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information, and update documentation of such security measures in accordance with § 164.316(b)(2)(iii).",
    },
    "baa_compliance": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.314(a)(2)(i)(A)",
        "quote": "Comply with the applicable requirements of this subpart",
    },
    "baa_subcontractors": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.314(a)(2)(i)(B)",
        "quote": "ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart",
    },
    "baa_incident_reporting": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.314(a)(2)(i)(C)",
        "quote": "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.",
    },
    "privacy_minimum_necessary": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "Preamble, Privacy Rule minimum necessary",
        "quote": "The Privacy Rule requires covered entities to determine and define in their policies and procedures how the minimum necessary standard applies to their own uses and disclosures.",
    },
    "breach_risk_assessment": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "Preamble, breach notification risk assessment",
        "quote": "the default presumption is that an impermissible use or disclosure is a breach unless it can be determined through a risk assessment that there is a low probability that the data may be compromised.",
    },
    "texas_breach_deadline": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code § 521.053(b)",
        "quote": "later than the 60th day after the date on which the person determines that the breach occurred, except as provided by Subsection (d) or as necessary to determine the scope of the breach and restore the reasonable integrity of the data system.",
    },
    "part2_security": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)",
        "quote": "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information",
    },
    "part2_paper_destruction": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)(1)(i)(B)",
        "quote": "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable",
    },
    "part2_electronic_destruction": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)(1)(ii)(B)",
        "quote": "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable",
    },
    "part2_state_law": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.20",
        "quote": "However, no state law may either authorize or compel any use or disclosure prohibited by the regulations in this part.",
    },
    "part2_access": {
        "source_id": "L1-fr-final-2024-02544-part2-sud-records",
        "section": "Preamble, § 2.23 and HIPAA access",
        "quote": "The HIPAA right of access applies to records created by a part 2 program that is also a covered entity as well as part 2 records received by a covered entity.",
    },
    "cah_record_protection": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(b)(1)",
        "quote": "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.",
    },
    "cah_retention": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(c)",
        "quote": "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding.",
    },
    "district_records_disposition": {
        "source_id": "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "section": "Tex. Health & Safety Code § 281.073(a)",
        "quote": "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.",
    },
    "district_medical_retention": {
        "source_id": "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "section": "Tex. Health & Safety Code § 281.073(b)",
        "quote": "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.",
    },
    "schedule_medium": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, general retention notes",
        "quote": "The retention period for a record applies to the record regardless of the medium in which it is maintained.",
    },
    "schedule_hold": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, general retention notes",
        "quote": "A local government record may not be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated prior to the destruction of the record",
    },
    "schedule_rhc_freestanding": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4750-12b",
        "quote": "MEDICAID PROVIDER RECORDS | Freestanding Rural Health Clinics (RHCs). | 6 years.",
    },
    "schedule_rhc_hospital_based": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "Local Schedule HR, HR4750-12c",
        "quote": "MEDICAID PROVIDER RECORDS | Hospital-based Rural Health Clinics (RHCs). | 10 years.",
    },
    "enabling_rhc": {
        "source_id": "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
        "section": "Tex. Spec. Dist. Local Laws Code § 1073.104(b)",
        "quote": "The hospital system may include: (1) a medical care system; (2) rural health clinics;",
    },
    "proposed_activity_review": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "Proposed 45 CFR 164.308(a)(7)(ii)(C)",
        "quote": "Review records of activity in a covered entity's or business associate's relevant electronic information systems by persons and technology assets as often as reasonable and appropriate for the type of report or log and document such review.",
    },
    "proposed_annual_review": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "Proposed 45 CFR 164.308(a)(7)(ii)(F)",
        "quote": "Review and test the written policies and procedures required by paragraph (a)(7)(ii)(A) of this section at least once every 12 months and modify as reasonable and appropriate.",
    },
    "proposed_72_hours": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "Proposed 45 CFR 164.308(a)(13)(ii)(D)(1)",
        "quote": "Establish (and implement as needed) written procedures to restore loss of the covered entity's or business associate's critical relevant electronic information systems and data within 72 hours of the loss.",
    },
    "future_access_format": {
        "source_id": "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "section": "45 CFR 164.524(c)(2) and (3), as amended",
        "quote": "A covered entity must provide an individual with access to their PHI in the form and format requested by the individual, if it is readily producible in such form and format.",
    },
}


def citation(key):
    """Return a valid corpus citation, or drop it rather than inventing an ID."""
    item = CITATION_DATA.get(key)
    if not item:
        return None
    quote = item["quote"]
    if item["source_id"] not in VALID_SOURCE_IDS:
        return None
    if not 8 <= len(quote.split()) <= 40:
        return None
    return {
        "source_id": item["source_id"],
        "section": item["section"],
        "quote": quote,
    }


def citations(keys):
    result = []
    for key in keys:
        item = citation(key)
        if item is not None:
            result.append(item)
    return result


def quote_from_document(text, line=None, keyword=None):
    """Return an exact, short substring of the input document."""
    if not text:
        return ""
    if line is None:
        lines = text.splitlines(keepends=True)
        selected = None
        if keyword:
            for candidate in lines:
                if keyword.search(candidate):
                    selected = candidate
                    break
        if selected is None:
            for candidate in lines:
                if candidate.strip():
                    selected = candidate
                    break
        if selected is None:
            # A whitespace-only file is not empty; preserve a nonempty input span.
            return text[:40]
        line = selected.rstrip("\r\n")
    left_trimmed = line.lstrip()
    if not left_trimmed:
        return line[:40]
    # Token offsets preserve the original punctuation, spelling, and spacing.
    tokens = list(re.finditer(r"\S+", left_trimmed))
    if len(tokens) <= 40:
        return left_trimmed
    return left_trimmed[:tokens[39].end()]


POLICY_TYPES = {
    "privacy": {
        "label": "HIPAA privacy policies and procedures (privacy manual)",
        "detect": [
            r"\bprivacy\s+(?:manual|polic(?:y|ies)|procedures?)\b",
            r"\bHIPAA\s+privacy\b",
            r"\bnotice of privacy practices\b",
        ],
        "anchor": r"privacy|HIPAA",
    },
    "baa": {
        "label": "business associate agreement",
        "detect": [
            r"\bbusiness associate agreement\b",
            r"\bBAA\b",
            r"\bsubcontractor agreement\b",
        ],
        "anchor": r"business associate|BAA",
    },
    "sanctions": {
        "label": "workforce sanctions policy",
        "detect": [
            r"\bsanction(?:s|ing)?\s+polic",
            r"\bworkforce sanctions?\b",
        ],
        "anchor": r"sanction|workforce",
    },
    "user_auth": {
        "label": "user identification and authentication policy",
        "detect": [
            r"\buser identification\b",
            r"\bidentification and authentication\b",
            r"\bauthentication polic",
            r"\bpassword polic",
            r"\bunique user(?: identification| ID| identifier)",
        ],
        "anchor": r"user|authentication|password",
    },
    "audit": {
        "label": "audit logging and review policy",
        "detect": [
            r"\baudit logging\b",
            r"\baudit log(?:ging)? and review\b",
            r"\bsystem activity review\b",
            r"\baudit trail",
            r"\blog review polic",
        ],
        "anchor": r"audit|log|activity review",
    },
    "workstation": {
        "label": "workstation and device use policy",
        "detect": [
            r"\bworkstation (?:and|/) device\b",
            r"\bworkstation use polic",
            r"\bdevice use polic",
            r"\bworkstation security polic",
            r"\bdevice and media polic",
        ],
        "anchor": r"workstation|device|media",
    },
    "breach": {
        "label": "breach notification policy",
        "detect": [
            r"\bbreach notification polic",
            r"\bbreach response polic",
            r"\bnotification of breaches\b",
        ],
        "anchor": r"breach|notification",
    },
    "incident": {
        "label": "security incident response policy",
        "detect": [
            r"\bsecurity incident response\b",
            r"\bincident response polic",
            r"\bsecurity incident handling\b",
        ],
        "anchor": r"incident|response",
    },
    "backup": {
        "label": "data backup policy",
        "detect": [
            r"\bdata backup polic",
            r"\bbackup and recovery polic",
            r"\bbackup polic",
            r"\bbackup procedures\b",
        ],
        "anchor": r"backup|recovery",
    },
    "contingency": {
        "label": "contingency planning (disaster recovery / emergency mode) policy",
        "detect": [
            r"\bcontingency plan",
            r"\bdisaster recovery polic",
            r"\bemergency mode polic",
            r"\bdisaster recovery and emergency",
        ],
        "anchor": r"contingency|disaster recovery|emergency mode",
    },
    "records": {
        "label": "patient access to health records and medical records retention / destruction policy",
        "detect": [
            r"\bpatient access to (?:health|medical) records\b",
            r"\bmedical records? (?:retention|destruction)\b",
            r"\bmedical records? retention\b",
            r"\bpatient records? (?:retention|destruction)\b",
            r"\bhealth records? access\b",
        ],
        "anchor": r"records?|retention|patient access",
    },
}

TYPE_REGEXES = {
    key: [re.compile(expr, re.I) for expr in spec["detect"]]
    for key, spec in POLICY_TYPES.items()
}


def identify_types(text):
    found = []
    for key, patterns in TYPE_REGEXES.items():
        if any(p.search(text) for p in patterns):
            found.append(key)
    return found


CHECKS = [
    {
        "key": "privacy_minimum",
        "types": {"privacy"},
        "topic": "Minimum-necessary privacy practices",
        "patterns": [r"\bminimum necessary\b", r"\bneed[- ]to[- ]know\b"],
        "cites": ["privacy_minimum_necessary"],
        "severity": "medium",
        "recommend": "Document how minimum-necessary limits apply to the entity's own uses and disclosures. Have privacy counsel confirm the full current Privacy Rule requirements.",
    },
    {
        "key": "baa_compliance",
        "types": {"baa"},
        "topic": "Business associate security obligations",
        "patterns": [r"\bcomply\b.{0,100}\bsecurity rule\b", r"\bapplicable requirements of this subpart\b"],
        "cites": ["baa_compliance"],
        "severity": "high",
        "recommend": "Include a clear obligation for the business associate to comply with applicable HIPAA Security Rule requirements.",
    },
    {
        "key": "baa_subcontractors",
        "types": {"baa"},
        "topic": "Business associate subcontractors",
        "patterns": [r"\bsubcontractor", r"\bdownstream business associate"],
        "cites": ["baa_subcontractors"],
        "severity": "high",
        "recommend": "Address flow-down assurances and written arrangements for subcontractors that handle ePHI.",
    },
    {
        "key": "baa_incidents",
        "types": {"baa"},
        "topic": "Business associate security-incident reporting",
        "patterns": [r"\bsecurity incident", r"\breport.{0,60}(?:incident|breach)", r"\bnotify.{0,60}(?:incident|breach)"],
        "cites": ["baa_incident_reporting"],
        "severity": "high",
        "recommend": "State the business associate's duty to report security incidents, including breaches of unsecured ePHI, to the covered entity.",
    },
    {
        "key": "sanctions",
        "types": {"sanctions"},
        "topic": "Appropriate workforce sanctions",
        "patterns": [r"\bsanction", r"\bdisciplin(?:e|ary)", r"\bcorrective action"],
        "cites": ["hipaa_sanctions"],
        "severity": "high",
        "recommend": "Specify how appropriate sanctions are applied when workforce members fail to follow security policies and procedures.",
    },
    {
        "key": "unique_ids",
        "types": {"user_auth"},
        "topic": "Unique user identification",
        "patterns": [r"\bunique (?:user )?(?:ID|identifier|identification|name)\b", r"\bindividual user accounts?\b"],
        "cites": ["hipaa_unique_id"],
        "severity": "high",
        "recommend": "Require a unique identifier for each user and address whether shared accounts are prohibited or tightly controlled.",
    },
    {
        "key": "person_auth",
        "types": {"user_auth"},
        "topic": "Person or entity authentication",
        "patterns": [r"\bauthenticat", r"\bverify.{0,50}(?:identity|person|user)", r"\bpassword"],
        "cites": ["hipaa_person_authentication"],
        "severity": "high",
        "recommend": "Describe how the system verifies that a person or entity seeking ePHI access is the identity claimed.",
    },
    {
        "key": "access_authorization",
        "types": {"user_auth"},
        "topic": "Establishing, reviewing, and changing access rights",
        "patterns": [r"\baccess (?:authorization|provisioning|review|rights?)\b", r"\bgrant.{0,40}access", r"\bmodify.{0,40}access"],
        "cites": ["hipaa_access_rights"],
        "severity": "high",
        "recommend": "Document how access rights are authorized, recorded, reviewed, and modified, including when roles change or end.",
    },
    {
        "key": "audit_controls",
        "types": {"audit"},
        "topic": "Recording and examining ePHI system activity",
        "patterns": [r"\baudit (?:log|trail|control)", r"\blog(?:ging|s)?\b", r"\bactivity record"],
        "cites": ["hipaa_audit_controls"],
        "severity": "high",
        "recommend": "Identify the mechanisms that record and examine activity in information systems containing or using ePHI.",
    },
    {
        "key": "audit_review",
        "types": {"audit"},
        "topic": "Regular review of information-system activity",
        "patterns": [r"\breview.{0,80}(?:audit|log|activity)", r"\b(?:audit|log|activity).{0,80}\breview", r"\bmonitor"],
        "cites": ["hipaa_activity_review"],
        "severity": "high",
        "recommend": "Set out procedures for regularly reviewing activity records, such as audit logs, access reports, and security-incident tracking reports.",
    },
    {
        "key": "workstation_use",
        "types": {"workstation"},
        "topic": "Proper workstation functions and surroundings",
        "patterns": [r"\bworkstation", r"\bscreen lock", r"\bclear screen", r"\bphysical surroundings"],
        "cites": ["hipaa_workstation_use"],
        "severity": "medium",
        "recommend": "Specify permitted workstation functions, how they are performed, and relevant physical surroundings.",
    },
    {
        "key": "workstation_security",
        "types": {"workstation"},
        "topic": "Physical safeguards for workstations",
        "patterns": [r"\bworkstation.{0,100}(?:physical|secure|lock|authorized)", r"\bphysical safeguard", r"\bsecure workstation"],
        "cites": ["hipaa_workstation_security"],
        "severity": "high",
        "recommend": "Describe safeguards that restrict access to ePHI workstations to authorized users.",
    },
    {
        "key": "device_controls",
        "types": {"workstation"},
        "topic": "Movement and control of devices and media",
        "patterns": [r"\bdevice", r"\belectronic media", r"\bmovement of equipment", r"\basset inventory"],
        "cites": ["hipaa_device_controls"],
        "severity": "medium",
        "recommend": "Govern receipt, removal, and movement of hardware and electronic media containing ePHI.",
    },
    {
        "key": "device_disposal",
        "types": {"workstation"},
        "topic": "Device disposition and media reuse",
        "patterns": [r"\bdispos", r"\bsanitiz", r"\bwip(?:e|ing)", r"\bmedia reuse\b", r"\bre-use\b", r"\bdestruction"],
        "cites": ["hipaa_device_disposal", "hipaa_media_reuse"],
        "severity": "high",
        "recommend": "Specify final disposition of ePHI and its media, including removal of ePHI before media are reused.",
    },
    {
        "key": "breach_risk",
        "types": {"breach"},
        "topic": "Breach presumption and risk assessment",
        "patterns": [r"\brisk assessment\b", r"\blow probability\b", r"\bcompromise"],
        "cites": ["breach_risk_assessment"],
        "severity": "high",
        "recommend": "Describe a documented breach risk assessment consistent with the default presumption described in the final-rule preamble; counsel should verify the current regulatory text.",
    },
    {
        "key": "breach_process",
        "types": {"breach"},
        "topic": "Breach notification process",
        "patterns": [r"\bnotification\b", r"\bnotify\b", r"\bnotice\b", r"\breport(?:ing)?\b"],
        "cites": ["texas_breach_deadline"],
        "severity": "high",
        "recommend": "Define who assesses, escalates, and issues required notices; verify the applicable federal and Texas deadlines against current law.",
    },
    {
        "key": "breach_deadline",
        "types": {"breach"},
        "topic": "Texas breach-notice timing where sensitive personal information is covered",
        "patterns": [
            r"(?:breach|notice|notify|notification).{0,120}\b\d+\s+(?:business\s+)?days?\b",
            r"\b\d+\s+(?:business\s+)?days?\b.{0,120}(?:breach|notice|notify|notification)",
        ],
        "cites": ["texas_breach_deadline"],
        "severity": "high",
        "recommend": "Check the stated deadline against the Texas 60-day limit for information covered by Tex. Bus. & Com. Code ch. 521; confirm applicability and any permitted delay with counsel.",
    },
    {
        "key": "security_incident_response",
        "types": {"incident"},
        "topic": "Security-incident identification, response, mitigation, and documentation",
        "patterns": [r"\bincident", r"\bcontain", r"\bmitigat", r"\binvestigat", r"\bremediat"],
        "cites": ["hipaa_incident_response"],
        "severity": "high",
        "recommend": "Cover identification and response, practicable mitigation, and documentation of incidents and their outcomes.",
    },
    {
        "key": "backup_copies",
        "types": {"backup"},
        "topic": "Retrievable exact copies of ePHI",
        "patterns": [r"\bbackup", r"\bretrievable", r"\brestore"],
        "cites": ["hipaa_data_backup"],
        "severity": "high",
        "recommend": "Establish procedures to create and maintain retrievable exact copies of ePHI.",
    },
    {
        "key": "contingency_plan",
        "types": {"contingency"},
        "topic": "Written contingency planning for emergencies",
        "patterns": [r"\bcontingency", r"\bemergency", r"\bdisaster", r"\bsystem failure"],
        "cites": ["hipaa_contingency"],
        "severity": "high",
        "recommend": "Establish written procedures for emergencies or other occurrences that damage systems containing ePHI.",
    },
    {
        "key": "disaster_recovery",
        "types": {"contingency"},
        "topic": "Disaster recovery and restoration",
        "patterns": [r"\bdisaster recovery", r"\brestore", r"\brecovery time", r"\bRTO\b"],
        "cites": ["hipaa_disaster_recovery"],
        "severity": "high",
        "recommend": "Document procedures for restoring data after a loss, with priorities appropriate to the systems and data involved.",
    },
    {
        "key": "emergency_mode",
        "types": {"contingency"},
        "topic": "Emergency-mode operations",
        "patterns": [r"\bemergency mode", r"\bdowntime", r"\bmanual operations", r"\bcontinuity of operations"],
        "cites": ["hipaa_emergency_mode"],
        "severity": "high",
        "recommend": "Set out how critical business processes and ePHI security continue during emergency-mode operations.",
    },
    {
        "key": "criticality_testing",
        "types": {"contingency"},
        "topic": "Criticality analysis and contingency-plan testing",
        "patterns": [r"\bcriticality\b", r"\bpriorit", r"\btest(?:ing)?\b", r"\bexercise"],
        "cites": ["hipaa_criticality", "hipaa_contingency_testing"],
        "severity": "medium",
        "recommend": "Assess relative application and data criticality and provide for periodic contingency-plan testing and revision.",
    },
    {
        "key": "cah_record_protection",
        "types": {"records"},
        "topic": "Clinical-record confidentiality and protection",
        "patterns": [r"\bconfidential", r"\bunauthorized", r"\bprotect", r"\bsecure"],
        "cites": ["cah_record_protection"],
        "severity": "high",
        "recommend": "Describe safeguards against loss, destruction, and unauthorized use of clinical records.",
    },
    {
        "key": "cah_retention",
        "types": {"records"},
        "topic": "Critical access hospital minimum clinical-record retention",
        "patterns": [
            r"(?:retain|retention|record|records|destroy|destruction).{0,120}\b\d+\s*years?\b",
            r"\b\d+\s*years?\b.{0,120}(?:retain|retention|record|records|destroy|destruction)",
        ],
        "cites": ["cah_retention"],
        "severity": "high",
        "recommend": "For CAH clinical records, verify retention is at least six years from the date of last entry, and longer when state law or a pending proceeding requires it.",
    },
    {
        "key": "district_records_schedule",
        "types": {"records"},
        "topic": "Hospital-district records disposition and applicable retention rules",
        "patterns": [r"\bretention schedule\b", r"\blocal schedule\b", r"\bTSLAC\b", r"\brecords management\b"],
        "cites": ["district_records_disposition", "district_medical_retention", "schedule_medium"],
        "severity": "medium",
        "recommend": "Identify the applicable adopted local-government retention schedule and apply it to records regardless of medium.",
    },
    {
        "key": "records_hold",
        "types": {"records"},
        "topic": "Suspension of destruction during pending actions",
        "patterns": [r"\blitigation hold\b", r"\blegal hold\b", r"\bpublic information request\b", r"\baudit hold\b", r"\bsuspend.{0,40}destruction"],
        "cites": ["schedule_hold"],
        "severity": "high",
        "recommend": "Require a destruction hold when litigation, a claim, audit, public-information request, or another covered action is pending.",
    },
]


def find_matching_line(text, patterns):
    compiled = [re.compile(p, re.I) for p in patterns]
    for line in text.splitlines(keepends=True):
        if any(p.search(line) for p in compiled):
            return line.rstrip("\r\n")
    return None


def check_wrong_value(check_key, text):
    """Return a short, deterministic conflict signal when a value is clearly over a cited limit."""
    if check_key == "breach_deadline":
        relevant = re.findall(
            r"(?:breach|notice|notify|notification).{0,120}\b(\d+)\s+(business\s+)?days?\b"
            r"|\b(\d+)\s+(business\s+)?days?\b.{0,120}(?:breach|notice|notify|notification)",
            text,
            flags=re.I,
        )
        values = []
        for match in relevant:
            number = next((x for x in (match[0], match[2]) if x), "")
            business = bool(match[1] or match[3])
            if number:
                values.append((int(number), business))
        if any(n > 60 or (n == 60 and business) for n, business in values):
            return "The stated notice period is longer than 60 calendar days (or is 60 business days), which may exceed the cited Texas deadline when that statute applies."
    if check_key == "cah_retention":
        relevant = re.findall(
            r"(?:retain|retention|record|records|destroy|destruction).{0,120}\b(\d+)\s*years?\b"
            r"|\b(\d+)\s*years?\b.{0,120}(?:retain|retention|record|records|destroy|destruction)",
            text,
            flags=re.I,
        )
        values = [int(a or b) for a, b in relevant if a or b]
        if values and min(values) < 6:
            return "The stated retention period is shorter than the CAH minimum of six years from the date of last entry."
    if check_key == "unique_ids":
        if re.search(r"\b(?:shared|generic|common)\s+(?:user\s+)?(?:ID|identifier|account|login)s?\b.{0,40}\b(?:allowed|permitted|used)\b", text, re.I):
            return "The text appears to permit shared or generic user credentials, which conflicts with the cited unique-user-identification requirement."
    return None


def make_finding(check, text, anchor_regex):
    patterns = check["patterns"]
    evidence = find_matching_line(text, patterns)
    wrong = check_wrong_value(check["key"], text) if evidence else None

    if evidence is None:
        plan_quote = quote_from_document(text, keyword=re.compile(anchor_regex, re.I))
        category = "gap"
        severity = check["severity"]
        analysis = (
            "The document was classified as this policy type, but the text scan found no clear "
            "statement addressing this topic. This is a screening result, not proof that the control "
            "is absent from practice."
        )
        needs_attorney = check["severity"] in {"high", "medium"}
    elif wrong:
        plan_quote = quote_from_document(text, line=evidence)
        category = "conflict"
        severity = "high"
        analysis = wrong + " Applicability and the complete current legal text should be confirmed by counsel."
        needs_attorney = True
    else:
        plan_quote = quote_from_document(text, line=evidence)
        category = "consistent"
        severity = "none"
        analysis = (
            "The document addresses this topic in the quoted text, which appears consistent with the "
            "cited excerpt. A keyword match does not establish that the procedure is complete or implemented."
        )
        needs_attorney = False

    refs = citations(check["cites"])
    federal = [c for c in refs if c["source_id"].startswith("L1-")]
    texas = [c for c in refs if c["source_id"].startswith(("L2-", "L3-"))]
    return {
        "topic": check["topic"],
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": analysis[:1200],
        "federal_citations": federal,
        "texas_citations": texas,
        "recommended_action": check["recommend"],
        "needs_attorney": needs_attorney,
    }


def add_applicable_rule(items, law, layer, applies, status, why, cite_key):
    item = citation(cite_key)
    if item is None:
        return
    items.append({
        "law": law,
        "layer": layer,
        "applies": applies,
        "status": status,
        "why": why,
        "citation": item,
    })


def build_applicable_rules(types, text):
    rules = []
    if types:
        add_applicable_rule(
            rules,
            "HIPAA Security Rule: general security standards",
            "federal",
            "yes",
            "in_force",
            "The stated entity is a HIPAA covered entity, and the policy types concern protection of ePHI or related records.",
            "hipaa_general",
        )
        add_applicable_rule(
            rules,
            "HIPAA Security Rule: administrative safeguards",
            "federal",
            "yes",
            "in_force",
            "The entity's security policies must be assessed against the administrative safeguards relevant to their subject matter.",
            "hipaa_risk",
        )
        add_applicable_rule(
            rules,
            "HIPAA Security Rule: maintenance of security measures",
            "federal",
            "yes",
            "in_force",
            "The cited rule requires ongoing review and modification of security measures as needed.",
            "hipaa_maintenance",
        )

    if "baa" in types:
        add_applicable_rule(
            rules,
            "HIPAA business associate contract requirements",
            "federal",
            "yes",
            "in_force",
            "The corpus includes final HIPAA contract requirements for business associates and their subcontractors.",
            "baa_incident_reporting",
        )

    if "sanctions" in types or "audit" in types or "user_auth" in types or "incident" in types:
        add_applicable_rule(
            rules,
            "HIPAA Security Rule: workforce, access, activity-review, and incident safeguards",
            "federal",
            "yes",
            "The identified policy subject maps to administrative safeguards in the current HIPAA Security Rule excerpt.",
            "hipaa_activity_review",
        )

    if "workstation" in types:
        add_applicable_rule(
            rules,
            "HIPAA Security Rule: workstation and device safeguards",
            "federal",
            "yes",
            "The policy concerns workstations, hardware, or electronic media that may contain ePHI.",
            "hipaa_workstation_use",
        )

    if "backup" in types or "contingency" in types:
        add_applicable_rule(
            rules,
            "HIPAA Security Rule: contingency planning and data backup",
            "federal",
            "yes",
            "The identified policy subject is expressly addressed by HIPAA contingency-plan provisions.",
            "hipaa_data_backup",
        )

    if "records" in types:
        add_applicable_rule(
            rules,
            "Critical access hospital clinical-record conditions",
            "federal",
            "yes",
            "The stated facility is a CAH; the cited condition addresses clinical-record protection and minimum retention.",
            "cah_retention",
        )
        add_applicable_rule(
            rules,
            "Hospital-district records disposition and medical-record retention",
            "texas_local_government",
            "yes",
            "The stated entity is a hospital district; the cited provision makes district records disposition subject to local-government records law and medical retention rules.",
            "district_records_disposition",
        )
        add_applicable_rule(
            rules,
            "TSLAC Local Schedule HR",
            "texas_local_government",
            "yes",
            "The corpus identifies Local Schedule HR as the schedule for local public hospitals and hospital districts; record-specific periods must still be matched to the correct record class.",
            "schedule_medium",
        )

    if "breach" in types:
        add_applicable_rule(
            rules,
            "Texas breach notification for covered sensitive personal information",
            "texas_privacy_ai",
            "unclear",
            "in_force",
            "The Texas excerpt gives a 60-day deadline, but the corpus does not include the complete scope definitions needed to determine whether a particular event and data set are covered.",
            "texas_breach_deadline",
        )

    # The entity may operate a federally assisted SUD program; its actual status is not established
    # by an individual policy document.
    if types:
        add_applicable_rule(
            rules,
            "42 CFR Part 2: security of SUD patient records",
            "federal",
            "unclear",
            "in_force",
            "Part 2 applies only if the relevant program or lawful holder falls within its scope; the stated entity may operate such a program, but the policy alone may not establish applicability.",
            "part2_security",
        )

    if "records" in types and re.search(r"\bRHC\b|rural health clinic", text, re.I):
        add_applicable_rule(
            rules,
            "Local Schedule HR Medicaid RHC record periods",
            "texas_local_government",
            "unclear",
            "in_force",
            "The schedule excerpt gives different periods for freestanding and hospital-based Medicaid RHC provider records; the clinic and record category must be identified.",
            "schedule_rhc_freestanding",
        )

    # Chapter 281 is not a universal hospital-district statute; its title is limited by county population.
    if types:
        add_applicable_rule(
            rules,
            "Texas Health and Safety Code Chapter 281 district-record provisions",
            "texas_local_government",
            "unclear",
            "in_force",
            "Chapter 281 is a county-population-specific chapter; the corpus does not establish that this district was created under it.",
            "district_medical_retention",
        )

    # The available enabling-act excerpt is specifically for North Runnels County Hospital District.
    if types:
        add_applicable_rule(
            rules,
            "North Runnels County Hospital District enabling act",
            "enabling_act",
            "unclear",
            "in_force",
            "This enabling-act excerpt is relevant only if the entity is the North Runnels County Hospital District; identity and current district status are not established here.",
            "enabling_rhc",
        )

    if "audit" in types or "contingency" in types or "backup" in types:
        add_applicable_rule(
            rules,
            "Proposed HIPAA Security Rule NPRM",
            "federal",
            "no",
            "proposed",
            "The cited NPRM is proposed only and is not a current binding requirement in the corpus; do not treat its proposed specifications as law.",
            "proposed_activity_review",
        )

    if "records" in types:
        add_applicable_rule(
            rules,
            "2026 HIPAA Privacy Rule amendment concerning access form and format",
            "federal",
            "no",
            "final_not_yet_effective",
            "The final rule is effective January 19, 2027, with a July 19, 2027 compliance date; it is not yet effective as of the corpus retrieval date.",
            "future_access_format",
        )

    # Keep output within a useful range while preserving deterministic rule order.
    return rules


def add_finding(findings, topic, plan_quote, category, severity, analysis,
                federal_keys=None, texas_keys=None, action="", needs_attorney=False):
    fed = citations(federal_keys or [])
    tex = citations(texas_keys or [])
    findings.append({
        "id": "F" + str(len(findings) + 1),
        "topic": topic,
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": analysis[:1200],
        "federal_citations": fed,
        "texas_citations": tex,
        "recommended_action": action,
        "needs_attorney": needs_attorney,
    })


def build_findings(types, text):
    findings = []

    if not text:
        return findings

    if not types:
        add_finding(
            findings,
            "Policy type identification",
            quote_from_document(text),
            "applicability_question",
            "low",
            "The document did not contain a sufficiently clear signal for any of the eleven policy types. The checker cannot select type-specific requirements.",
            action="Label the policy type and rerun the review.",
            needs_attorney=False,
        )
        return findings

    anchor_patterns = [re.compile(POLICY_TYPES[t]["anchor"], re.I) for t in types]
    anchor = next((p.pattern for p in anchor_patterns), r".")
    for check in CHECKS:
        if check["types"].intersection(types):
            generated = make_finding(check, text, anchor)
            add_finding(
                findings,
                generated["topic"],
                generated["plan_quote"],
                generated["category"],
                generated["severity"],
                generated["analysis"],
                federal_keys=[
                    key for key in check["cites"]
                    if CITATION_DATA.get(key, {}).get("source_id", "").startswith("L1-")
                ],
                texas_keys=[
                    key for key in check["cites"]
                    if CITATION_DATA.get(key, {}).get("source_id", "").startswith(("L2-", "L3-"))
                ],
                action=generated["recommended_action"],
                needs_attorney=generated["needs_attorney"],
            )

    # A policy mentioning Part 2 records receives a direct, conditional Part 2 screen.
    if re.search(r"\b(?:part\s*2|substance[- ]use|SUD|42\s*CFR\s*part\s*2)\b", text, re.I):
        evidence = find_matching_line(
            text, [r"\bpart\s*2\b", r"\bsubstance[- ]use\b", r"\bSUD\b"]
        )
        q = quote_from_document(text, line=evidence) if evidence else quote_from_document(text)
        part2_checks = [
            (
                "Part 2 formal security policies",
                [r"\bsecurity\b", r"\bprotect", r"\baccess control"],
                ["part2_security"],
                "Formal policies and procedures must reasonably protect patient-identifying information when Part 2 applies.",
                "Confirm Part 2 applicability and ensure policy coverage includes its records and lawful holders.",
            ),
            (
                "Part 2 media sanitization",
                [r"\bsanitiz", r"\bdestruct", r"\bdispos", r"\bmedia"],
                ["part2_paper_destruction", "part2_electronic_destruction"],
                "The document mentions Part 2, but the scan found no clear paper and electronic media sanitization language.",
                "Address non-retrievable destruction and sanitization of applicable paper and electronic media.",
            ),
        ]
        for topic, pats, keys, absent_analysis, action in part2_checks:
            line = find_matching_line(text, pats)
            if line:
                add_finding(
                    findings, topic, quote_from_document(text, line=line), "consistent", "none",
                    "The quoted text addresses this Part 2 security topic; completeness and actual applicability still require review.",
                    federal_keys=keys, action=action, needs_attorney=True,
                )
            else:
                add_finding(
                    findings, topic, q, "gap", "high", absent_analysis,
                    federal_keys=keys, action=action, needs_attorney=True,
                )
    elif types:
        q = quote_from_document(text, keyword=re.compile(anchor, re.I))
        add_finding(
            findings,
            "Part 2 applicability",
            q,
            "applicability_question",
            "low",
            "The entity may operate a federally assisted SUD program, but this policy does not establish whether Part 2 applies to the records or program it covers.",
            federal_keys=["part2_security"],
            action="Have counsel or the privacy officer identify any Part 2 program, lawful holder, and records covered by this policy.",
            needs_attorney=True,
        )

    if "records" in types:
        access_line = find_matching_line(
            text, [r"\bpatient access\b", r"\baccess to (?:health|medical|patient) records\b"]
        )
        if access_line:
            add_finding(
                findings,
                "Patient access to records: corpus limitation",
                quote_from_document(text, line=access_line),
                "applicability_question",
                "low",
                "The corpus does not contain the complete operative HIPAA right-of-access provisions. The cited 2026 final-rule amendment is not yet effective, so this checker cannot determine whether the policy's access process is complete.",
                federal_keys=["future_access_format"],
                action="Compare the policy with the official current text of HIPAA Privacy Rule § 164.524 and applicable Texas law; separately plan for the future amendment's effective and compliance dates.",
                needs_attorney=True,
            )
        if re.search(r"\bMedicaid\b", text, re.I) and re.search(r"\bRHC\b|rural health clinic", text, re.I):
            line = find_matching_line(text, [r"\bMedicaid\b", r"\bRHC\b|rural health clinic"])
            q = quote_from_document(text, line=line) if line else quote_from_document(text)
            is_hospital_based = bool(re.search(r"\bhospital[- ]based\b", text, re.I))
            years_key = "schedule_rhc_hospital_based" if is_hospital_based else "schedule_rhc_freestanding"
            years = 10 if is_hospital_based else 6
            duration_matches = re.findall(r"\b(\d+)\s*years?\b", text, re.I)
            short = bool(duration_matches and min(int(x) for x in duration_matches) < years)
            add_finding(
                findings,
                "Medicaid RHC provider-record retention",
                q,
                "conflict" if short else "applicability_question",
                "high" if short else "low",
                (
                    "A stated period appears shorter than the Local Schedule HR period for this RHC category."
                    if short else
                    "The corpus gives different Medicaid RHC record periods for freestanding and hospital-based clinics. The policy's record class and clinic classification should be confirmed."
                ),
                texas_keys=[years_key],
                action="Confirm whether the records are Medicaid provider records and whether the clinic is freestanding or hospital-based; apply the matching schedule row.",
                needs_attorney=True,
            )

    # NPRM content is explicitly identified as proposed, never as current law.
    if types.intersection({"audit", "backup", "contingency"}):
        q = quote_from_document(text, keyword=re.compile(anchor, re.I))
        add_finding(
            findings,
            "Proposed HIPAA Security Rule changes (nonbinding)",
            q,
            "applicability_question",
            "low",
            "The corpus contains a proposed Security Rule NPRM only. Its proposed logging, annual-review, and 72-hour restoration specifications are not current binding requirements in this review.",
            federal_keys=["proposed_activity_review", "proposed_annual_review", "proposed_72_hours"],
            action="Do not treat the NPRM as current law; monitor rulemaking and ask counsel whether voluntary preparation is appropriate.",
            needs_attorney=False,
        )

    return findings


def build_attorney_review(types, text):
    items = []

    if types:
        items.append({
            "issue": "Confirm the district's legal identity, county, enabling act, and any reorganization or dissolution status.",
            "why": "The corpus contains a North Runnels County Hospital District enabling-act excerpt and a population-limited Chapter 281 excerpt, but does not establish that either governs this entity.",
            "citations": citations(["enabling_rhc", "district_medical_retention"]),
        })

        items.append({
            "issue": "Determine whether any federally assisted SUD program or Part 2 lawful holder is covered by the policy.",
            "why": "The stated entity may operate such a program; applicability depends on facts not established by the policy text.",
            "citations": citations(["part2_security", "part2_state_law"]),
        })

        items.append({
            "issue": "Map each medical and administrative record class to the applicable adopted retention schedule and current statutory requirements.",
            "why": "The corpus includes the CAH six-year minimum, district record-disposition language, general schedule notes, and only selected RHC Medicaid rows; it does not include every potentially applicable retention item.",
            "citations": citations(["cah_retention", "district_records_disposition", "district_medical_retention", "schedule_hold"]),
        })

    if "breach" in types:
        items.append({
            "issue": "Confirm which Texas breach-notification laws apply to the data and event categories handled by the district.",
            "why": "The supplied Texas excerpt gives a 60-day rule but does not include all definitions or exceptions needed to resolve coverage for a specific incident.",
            "citations": citations(["texas_breach_deadline", "breach_risk_assessment"]),
        })

    if "records" in types:
        items.append({
            "issue": "Review patient access, Public Information Act responses, and Open Meetings Act records handling against current official law.",
            "why": "The corpus does not include the operative Texas Public Information Act or Open Meetings Act provisions, nor the complete current HIPAA access provisions.",
            "citations": [],
        })

    if re.search(r"\bAI\b|artificial intelligence|automated decision", text, re.I):
        items.append({
            "issue": "Determine whether Texas AI, health-data, or automated-decision requirements apply to any AI practice described.",
            "why": "The corpus provides source IDs for some Texas AI materials but no operative excerpts sufficient to determine duties or exceptions.",
            "citations": [],
        })

    return items


def build_output(text):
    types = identify_types(text)
    labels = [POLICY_TYPES[t]["label"] for t in types]

    if not text:
        summary = "The input document is empty. No policy type could be identified and no document-specific compliance findings can be made."
    elif labels:
        summary = (
            "The document was screened as: " + "; ".join(labels) + ". "
            "Findings are limited to the supplied corpus and keyword-based review; they do not establish implementation or compliance."
        )
    else:
        summary = (
            "The document was readable, but none of the eleven policy types was identified with sufficient confidence. "
            "The checker reports that limitation and does not apply type-specific requirements."
        )

    entity = (
        "The stated deployment context is a Texas hospital district and political subdivision that operates a critical access hospital and rural health clinic and is a HIPAA covered entity; those facts are treated as assumptions, not facts proven by the policy text. "
        "The corpus includes a Chapter 281 hospital-district records provision, a population-limited North Runnels enabling-act excerpt, and Local Schedule HR material, but does not establish which specific enabling act or county-specific chapter governs this district. "
        "Part 2 applies only if the relevant SUD program or lawful holder falls within its federal scope; that fact is uncertain here. "
        "The corpus does not provide enough operative text to decide Public Information Act, Open Meetings Act, or most Texas medical-privacy and AI questions."
    )

    applicable = build_applicable_rules(types, text)
    findings = build_findings(types, text)
    attorney = build_attorney_review(types, text)

    missing_sources = [
        "The corpus does not include the operative Texas Public Information Act provisions or enough text to assess its records, disclosure, and exception requirements.",
        "The corpus does not include the operative Texas Open Meetings Act provisions.",
        "The corpus does not include the complete Texas medical-record privacy statutes and implementing rules identified in the source table.",
        "The corpus does not include the complete current HIPAA Privacy Rule right-of-access text or the complete HIPAA breach-notification deadlines and procedures.",
        "The corpus includes only selected Local Schedule HR retention rows, not every record class that may apply to a hospital district, CAH, or RHC.",
        "The corpus does not establish the district's exact enabling act, county, RHC classification, Medicaid record categories, or any SUD program's federal-assistance status.",
        "The corpus does not provide operative Texas AI-law excerpts sufficient to assess AI-specific duties.",
    ]

    return {
        "document_summary": summary,
        "entity_type_analysis": entity,
        "applicable_rules": applicable,
        "findings": findings,
        "attorney_review": attorney,
        "not_in_corpus": missing_sources,
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
    }


def main():
    text = ""
    if len(sys.argv) == 2:
        try:
            with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as policy_file:
                text = policy_file.read()
        except OSError:
            text = ""
    result = build_output(text)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
