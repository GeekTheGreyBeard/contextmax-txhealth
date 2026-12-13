import sys
import re
import json

SOURCE_ID_TABLE = [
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
]
SOURCE_IDS = set(SOURCE_ID_TABLE)

C = {
    "hipaa_general": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.306(a)(1)",
        "quote": "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.",
    },
    "hipaa_risk_analysis": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(A)",
        "quote": "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.",
    },
    "hipaa_sanction": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(C)",
        "quote": "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
    },
    "hipaa_activity_review": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(1)(ii)(D)",
        "quote": "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
    },
    "hipaa_security_official": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(2)",
        "quote": "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.",
    },
    "hipaa_termination": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(3)(ii)(C)",
        "quote": "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends",
    },
    "hipaa_access_authorization": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(4)(ii)(B)",
        "quote": "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.",
    },
    "hipaa_access_modification": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(4)(ii)(C)",
        "quote": "Implement policies and procedures that, based upon the covered entity's or the business associate's access authorization policies, establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.",
    },
    "hipaa_training": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.308(a)(5)(i)",
        "quote": "Implement a security awareness and training program for all members of its workforce (including management).",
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
        "quote": "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation",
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
    "hipaa_unique_user": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(i)",
        "quote": "Assign a unique name and/or number for identifying and tracking user identity.",
    },
    "hipaa_emergency_access": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(ii)",
        "quote": "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.",
    },
    "hipaa_autologoff": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(iii)",
        "quote": "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
    },
    "hipaa_encryption": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(a)(2)(iv)",
        "quote": "Implement a mechanism to encrypt and decrypt electronic protected health information.",
    },
    "hipaa_audit_controls": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(b)",
        "quote": "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
    },
    "hipaa_integrity": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(c)(1)",
        "quote": "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.",
    },
    "hipaa_authentication": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(d)",
        "quote": "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
    },
    "hipaa_transmission": {
        "source_id": "L1-fed-ecfr-45cfr164",
        "section": "45 CFR 164.312(e)(1)",
        "quote": "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network.",
    },
    "omnibus_baa": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.308(b)(1)",
        "quote": "A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information on the covered entity's behalf only if the covered entity obtains satisfactory assurances",
    },
    "omnibus_breach_clock": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.404 / preamble",
        "quote": "the clock for notifying individuals of breaches begins upon knowledge of the incident, even if it is not yet clear whether the incident qualifies as a breach for purposes of this rule.",
    },
    "omnibus_breach_presumption": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.402 / preamble",
        "quote": "the default presumption is that an impermissible use or disclosure is a breach unless it can be determined through a risk assessment that there is a low probability that the data may be compromised.",
    },
    "omnibus_breach_training": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.414 / preamble",
        "quote": "covered entities will need to update their policies and procedures and retrain workforce members as necessary to reflect such modifications.",
    },
    "omnibus_minimum_necessary": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.502(b) / preamble",
        "quote": "The Privacy Rule's minimum necessary standard requires a covered entity to make reasonable efforts to limit access to protected health information to those persons or classes of persons who need access to protected health information to carry out their duties",
    },
    "omnibus_safeguards": {
        "source_id": "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "section": "45 CFR 164.530(c) / preamble",
        "quote": "covered entities must implement reasonable safeguards to protect against impermissible uses and disclosures",
    },
    "part2_security_policies": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)",
        "quote": "must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information",
    },
    "part2_electronic_destroy": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)(1)(ii)(B)",
        "quote": "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable",
    },
    "part2_electronic_access": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.16(a)(1)(ii)(C)",
        "quote": "Using and accessing electronic records or other electronic media containing patient identifying information",
    },
    "part2_state_law": {
        "source_id": "L1-fed-ecfr-42cfr2",
        "section": "42 CFR 2.20",
        "quote": "If a use or disclosure permitted under the regulations in this part is prohibited under state law, neither the regulations in this part nor the authorizing statute may be construed to authorize any violation of that state law.",
    },
    "part2_designated_record": {
        "source_id": "L1-fr-final-2024-02544-part2-sud-records",
        "section": "45 CFR 164.524 / Part 2 preamble",
        "quote": "when part 2 records are received by or for a covered entity and are part of a designated record set they become PHI and are subject to the HIPAA Privacy Rule access requirements.",
    },
    "tx_breach_60": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code §521.053(b)",
        "quote": "later than the 60th day after the date on which the person determines that the breach occurred, except as provided by Subsection (d)",
    },
    "tx_breach_owner_notice": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code §521.053(c)",
        "quote": "Any person who maintains computerized data that includes sensitive personal information not owned by the person shall notify the owner or license holder of the information of any breach of system security immediately after discovering the breach",
    },
    "tx_breach_delay": {
        "source_id": "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice",
        "section": "Tex. Bus. & Com. Code §521.053(d)",
        "quote": "A person may delay providing notice as required by Subsection (b) or (c) at the request of a law enforcement agency that determines that the notification will impede a criminal investigation.",
    },
    "cah_retention": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(c)",
        "quote": "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding.",
    },
    "cah_confidentiality": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(b)(1)",
        "quote": "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.",
    },
    "cah_release_policies": {
        "source_id": "L1-fed-ecfr-42cfr485.638",
        "section": "42 CFR 485.638(b)(2)",
        "quote": "Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information.",
    },
    "tslac_retention_medium": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "13 TAC §7.136",
        "quote": "The retention period for a record applies to the record regardless of the medium in which it is maintained.",
    },
    "tslac_litigation_hold": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "13 TAC §7.136",
        "quote": "A local government record may not be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated prior to the destruction of the record until the completion of the action",
    },
    "tslac_disposal": {
        "source_id": "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "section": "13 TAC §7.136",
        "quote": "Local governments in their records management programs should establish policies and procedures to provide for the systematic disposal of copies.",
    },
    "ch281_records_disposition": {
        "source_id": "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "section": "Tex. Health & Safety Code §281.073(a)",
        "quote": "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.",
    },
    "ch281_records_retention": {
        "source_id": "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "section": "Tex. Health & Safety Code §281.073(b)",
        "quote": "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.",
    },
    "ch1073_responsibility": {
        "source_id": "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district",
        "section": "Tex. Spec. Dist. Local Laws Code §1073.101(1)",
        "quote": "operating all hospital facilities for providing medical and hospital care for the district's needy inhabitants",
    },
    "ch285_contract": {
        "source_id": "L3-tx-hsc-ch285-special-provisions-hospital-districts",
        "section": "Tex. Health & Safety Code §285.091(a)",
        "quote": "A hospital district created under general or special law may, directly or through a nonprofit corporation created or formed by the district, contract, collaborate, or enter into a joint venture",
    },
    "tx_gov_unit": {
        "source_id": "L2-tx-hsc-ch81-communicable-diseases",
        "section": "Tex. Health & Safety Code §81.301(3)(B)",
        "quote": "a political subdivision of this state, including any municipality, county, or special district",
    },
    "cah_designation": {
        "source_id": "L2-tx-hsc-ch311-hospital-powers-and-duties",
        "section": "Tex. Health & Safety Code §311.081(a)(1)",
        "quote": "is designated as a critical access hospital under the authority of and in compliance with 42 U.S.C. Section 1395i-4",
    },
    "access_2026_form": {
        "source_id": "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "section": "45 CFR 164.524(c)(2)",
        "quote": "a covered entity must provide an individual with access to their PHI in the form and format requested by the individual, if it is readily producible in such form and format.",
    },
    "proposed_activity_review": {
        "source_id": "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "section": "proposed 45 CFR 164.308(a)(7)(ii)(A)",
        "quote": "Establish written policies and procedures for retaining and reviewing records of activity in the covered entity's or business associate's relevant electronic information systems by persons and technology assets, including the frequency for reviewing such records.",
    },
    "cyber_local_gov": {
        "source_id": "L2-tx-gov-ch2063-texas-cyber-command",
        "section": "Tex. Gov't Code §2063.001(3)",
        "quote": "a local government that the command contracts with in order to provide cybersecurity services under this chapter",
    },
}


def cite(key):
    c = C.get(key)
    if not c:
        return None
    if c["source_id"] not in SOURCE_IDS:
        return None
    wc = len(c["quote"].split())
    if wc < 8 or wc > 40:
        return None
    return {"source_id": c["source_id"], "section": c["section"], "quote": c["quote"]}


def cites(keys):
    out = []
    for k in keys:
        c = cite(k)
        if c:
            out.append(c)
    return out


POLICY_TYPES = [
    {
        "id": "privacy",
        "name": "HIPAA privacy policies and procedures",
        "patterns": [r"\bprivacy\b", r"minimum necessary", r"notice of privacy practices", r"uses and disclosures", r"patient rights", r"privacy manual"],
    },
    {
        "id": "baa",
        "name": "business associate agreement",
        "patterns": [r"business associate", r"\bBAA\b", r"subcontractor"],
    },
    {
        "id": "sanctions",
        "name": "workforce sanctions policy",
        "patterns": [r"sanction", r"disciplinary", r"corrective action", r"workforce.*violation"],
    },
    {
        "id": "auth",
        "name": "user identification and authentication policy",
        "patterns": [r"authentication", r"unique user", r"multi-factor", r"\bMFA\b", r"password", r"log-in", r"login"],
    },
    {
        "id": "audit",
        "name": "audit logging and review policy",
        "patterns": [r"audit log", r"audit trail", r"information system activity review", r"event log", r"log review"],
    },
    {
        "id": "workstation",
        "name": "workstation and device use policy",
        "patterns": [r"workstation", r"device use", r"laptop", r"mobile device", r"\bUSB\b", r"electronic media"],
    },
    {
        "id": "breach",
        "name": "breach notification policy",
        "patterns": [r"\bbreach\b", r"breach notification", r"notify.*individual", r"60 days", r"sixty days"],
    },
    {
        "id": "incident",
        "name": "security incident response policy",
        "patterns": [r"security incident", r"incident response", r"incident handling", r"containment"],
    },
    {
        "id": "backup",
        "name": "data backup policy",
        "patterns": [r"\bbackup\b", r"restore", r"retrievable", r"exact copies"],
    },
    {
        "id": "contingency",
        "name": "contingency planning (disaster recovery / emergency mode) policy",
        "patterns": [r"contingency", r"disaster recovery", r"emergency mode", r"downtime", r"business continuity"],
    },
    {
        "id": "access_records",
        "name": "patient access to health records and medical records retention / destruction policy",
        "patterns": [r"patient access", r"right of access", r"medical records", r"retention", r"destruction", r"designated record set"],
    },
]
POLICY_BY_ID = {p["id"]: p for p in POLICY_TYPES}

RULES = [
    {
        "id": "risk_analysis",
        "topic": "Security risk analysis and risk management",
        "types": ["auth", "audit", "workstation", "incident", "backup", "contingency"],
        "patterns": [r"risk analysis", r"risk assessment", r"risk management"],
        "citations": ["hipaa_risk_analysis"],
        "severity": "high",
        "ok": "The policy addresses risk analysis or risk management, matching HIPAA Security Rule §164.308(a)(1)(ii)(A)-(B).",
        "gap": "The policy does not require a documented security risk analysis and risk management plan, a core HIPAA Security Rule requirement.",
        "action": "Add a risk-analysis section with owner, frequency, documentation, and risk-treatment tracking.",
        "needs_attorney": False,
    },
    {
        "id": "sanction_policy",
        "topic": "Workforce sanctions",
        "types": ["sanctions"],
        "patterns": [r"sanction", r"disciplinary", r"corrective action"],
        "citations": ["hipaa_sanction"],
        "severity": "high",
        "ok": "The policy describes workforce sanctions, consistent with HIPAA Security Rule §164.308(a)(1)(ii)(C).",
        "gap": "The policy does not state that appropriate sanctions are applied to workforce members who violate security policies.",
        "action": "Add a sanction matrix, decision-maker, documentation, and appeal process.",
        "needs_attorney": False,
    },
    {
        "id": "activity_review",
        "topic": "Information system activity review",
        "types": ["audit"],
        "patterns": [r"information system activity review", r"audit log", r"log review", r"event log", r"access report"],
        "citations": ["hipaa_activity_review"],
        "severity": "high",
        "ok": "The policy provides for review of information system activity, consistent with HIPAA Security Rule §164.308(a)(1)(ii)(D).",
        "gap": "The policy does not require regular review of information system activity such as audit logs, access reports, and incident tracking reports.",
        "action": "Add review frequency, responsible role, documentation, and escalation for anomalies.",
        "needs_attorney": False,
    },
    {
        "id": "security_official",
        "topic": "Assigned security responsibility",
        "types": ["auth", "audit", "incident"],
        "patterns": [r"security official", r"security officer", r"assigned security responsibility"],
        "citations": ["hipaa_security_official"],
        "severity": "medium",
        "ok": "The policy identifies a security official or equivalent responsibility, consistent with HIPAA Security Rule §164.308(a)(2).",
        "gap": "The policy does not identify the security official responsible for developing and implementing the security policies and procedures.",
        "action": "Name the security official by role and describe authority, reporting line, and backup.",
        "needs_attorney": False,
    },
    {
        "id": "termination_access",
        "topic": "Termination of access",
        "types": ["auth", "sanctions"],
        "patterns": [r"termination", r"terminate.*access", r"separation", r"offboarding"],
        "citations": ["hipaa_termination"],
        "severity": "high",
        "ok": "The policy addresses termination of access when employment or another arrangement ends, consistent with HIPAA Security Rule §164.308(a)(3)(ii)(C).",
        "gap": "The policy does not describe termination procedures for access to electronic protected health information when a workforce member leaves.",
        "action": "Add an offboarding checklist with timing, owner, and verification of revocation.",
        "needs_attorney": False,
    },
    {
        "id": "access_authorization",
        "topic": "Access authorization",
        "types": ["auth"],
        "patterns": [r"access authorization", r"grant.*access", r"role-based", r"least privilege"],
        "citations": ["hipaa_access_authorization"],
        "severity": "medium",
        "ok": "The policy describes how access is authorized, consistent with HIPAA Security Rule §164.308(a)(4)(ii)(B).",
        "gap": "The policy does not describe the process for granting access to electronic protected health information.",
        "action": "Add request, approval, role mapping, and least-privilege requirements.",
        "needs_attorney": False,
    },
    {
        "id": "access_modification",
        "topic": "Access establishment and modification",
        "types": ["auth"],
        "patterns": [r"modify.*access", r"access review", r"recertif", r"change.*access"],
        "citations": ["hipaa_access_modification"],
        "severity": "medium",
        "ok": "The policy addresses establishment, review, and modification of access rights, consistent with HIPAA Security Rule §164.308(a)(4)(ii)(C).",
        "gap": "The policy does not describe how user access rights are established, documented, reviewed, and modified.",
        "action": "Add periodic access recertification and documented changes.",
        "needs_attorney": False,
    },
    {
        "id": "workforce_training",
        "topic": "Security awareness and workforce training",
        "types": ["sanctions", "auth", "workstation", "incident", "breach"],
        "patterns": [r"training", r"awareness", r"workforce.*education"],
        "citations": ["hipaa_training", "omnibus_breach_training"],
        "severity": "medium",
        "ok": "The policy includes workforce training or awareness, consistent with HIPAA Security Rule §164.308(a)(5)(i).",
        "gap": "The policy does not require security awareness and breach-response training for the workforce.",
        "action": "Add initial and annual training, role-specific content, and attendance documentation.",
        "needs_attorney": False,
    },
    {
        "id": "incident_response",
        "topic": "Security incident response",
        "types": ["incident"],
        "patterns": [r"incident response", r"respond", r"mitigate", r"contain", r"security incident"],
        "citations": ["hipaa_incident"],
        "severity": "high",
        "ok": "The policy describes response to security incidents, consistent with HIPAA Security Rule §164.308(a)(6)(ii).",
        "gap": "The policy does not require identification, response, mitigation, and documentation of security incidents.",
        "action": "Add incident classification, containment, notification, root-cause, and after-action review.",
        "needs_attorney": False,
    },
    {
        "id": "contingency_plan",
        "topic": "Contingency planning",
        "types": ["contingency"],
        "patterns": [r"contingency", r"emergency", r"downtime", r"business continuity"],
        "citations": ["hipaa_contingency"],
        "severity": "high",
        "ok": "The policy establishes contingency planning for emergencies, consistent with HIPAA Security Rule §164.308(a)(7)(i).",
        "gap": "The policy does not establish contingency procedures for emergencies that damage systems containing electronic protected health information.",
        "action": "Add scope, activation triggers, roles, and coordination with hospital downtime procedures.",
        "needs_attorney": False,
    },
    {
        "id": "data_backup",
        "topic": "Data backup",
        "types": ["backup", "contingency"],
        "patterns": [r"backup", r"retrievable", r"exact cop"],
        "citations": ["hipaa_data_backup"],
        "severity": "high",
        "ok": "The policy addresses retrievable exact copies of electronic protected health information, consistent with HIPAA Security Rule §164.308(a)(7)(ii)(A).",
        "gap": "The policy does not require creation and maintenance of retrievable exact copies of electronic protected health information.",
        "action": "Add backup scope, frequency, retention, encryption, and restore testing.",
        "needs_attorney": False,
    },
    {
        "id": "disaster_recovery",
        "topic": "Disaster recovery",
        "types": ["backup", "contingency"],
        "patterns": [r"disaster recovery", r"restore", r"recovery"],
        "citations": ["hipaa_disaster_recovery"],
        "severity": "high",
        "ok": "The policy addresses restoration of lost data, consistent with HIPAA Security Rule §164.308(a)(7)(ii)(B).",
        "gap": "The policy does not describe procedures to restore lost data after a disaster or system failure.",
        "action": "Add recovery time objectives, restore steps, and validation of restored data.",
        "needs_attorney": False,
    },
    {
        "id": "emergency_mode",
        "topic": "Emergency mode operation",
        "types": ["contingency"],
        "patterns": [r"emergency mode", r"continuation", r"critical business"],
        "citations": ["hipaa_emergency_mode"],
        "severity": "high",
        "ok": "The policy addresses continuation of critical business processes in emergency mode, consistent with HIPAA Security Rule §164.308(a)(7)(ii)(C).",
        "gap": "The policy does not explain how critical business processes and ePHI security continue during emergency mode.",
        "action": "Add emergency-mode procedures, communication, and security safeguards.",
        "needs_attorney": False,
    },
    {
        "id": "contingency_testing",
        "topic": "Contingency plan testing and revision",
        "types": ["contingency"],
        "patterns": [r"test", r"exercise", r"drill", r"revision"],
        "citations": ["hipaa_contingency_testing"],
        "severity": "medium",
        "ok": "The policy provides for testing or revision of contingency plans, consistent with HIPAA Security Rule §164.308(a)(7)(ii)(D).",
        "gap": "The policy does not require periodic testing and revision of contingency plans.",
        "action": "Add test frequency, scenarios, success criteria, and revision tracking.",
        "needs_attorney": False,
    },
    {
        "id": "criticality",
        "topic": "Applications and data criticality analysis",
        "types": ["contingency"],
        "patterns": [r"criticality", r"critical application", r"critical data", r"risk assessment"],
        "citations": ["hipaa_criticality"],
        "severity": "medium",
        "ok": "The policy addresses criticality of applications or data, consistent with HIPAA Security Rule §164.308(a)(7)(ii)(E).",
        "gap": "The policy does not assess the relative criticality of applications and data used in contingency planning.",
        "action": "Add a criticality inventory and tie recovery priorities to it.",
        "needs_attorney": False,
    },
    {
        "id": "workstation_use",
        "topic": "Workstation use",
        "types": ["workstation"],
        "patterns": [r"workstation", r"device use", r"laptop", r"mobile device"],
        "citations": ["hipaa_workstation_use"],
        "severity": "high",
        "ok": "The policy specifies workstation functions and surroundings, consistent with HIPAA Security Rule §164.310(b).",
        "gap": "The policy does not specify proper workstation functions, how they are performed, or physical surroundings.",
        "action": "Add workstation classes, permitted uses, physical controls, and user responsibilities.",
        "needs_attorney": False,
    },
    {
        "id": "media_disposal",
        "topic": "Device and media disposal",
        "types": ["workstation"],
        "patterns": [r"disposal", r"dispose", r"sanitiz", r"destroy.*media"],
        "citations": ["hipaa_disposal"],
        "severity": "high",
        "ok": "The policy addresses final disposition of ePHI and media, consistent with HIPAA Security Rule §164.310(d)(2)(i).",
        "gap": "The policy does not address final disposition of electronic protected health information or the hardware/media on which it is stored.",
        "action": "Add sanitization standards, certificates of destruction, and asset tracking.",
        "needs_attorney": False,
    },
    {
        "id": "media_reuse",
        "topic": "Media re-use",
        "types": ["workstation"],
        "patterns": [r"re-use", r"reuse", r"media.*reuse"],
        "citations": ["hipaa_media_reuse"],
        "severity": "medium",
        "ok": "The policy addresses removal of ePHI before media re-use, consistent with HIPAA Security Rule §164.310(d)(2)(ii).",
        "gap": "The policy does not require removal of electronic protected health information before electronic media are re-used.",
        "action": "Add a media re-use procedure and verification step.",
        "needs_attorney": False,
    },
    {
        "id": "unique_user",
        "topic": "Unique user identification",
        "types": ["auth"],
        "patterns": [r"unique user", r"unique name", r"unique identifier", r"individual account"],
        "citations": ["hipaa_unique_user"],
        "severity": "high",
        "ok": "The policy requires unique user identification, consistent with HIPAA Security Rule §164.312(a)(2)(i).",
        "gap": "The policy does not require a unique name or number for identifying and tracking user identity.",
        "action": "Prohibit shared accounts and require unique credentials for each user.",
        "needs_attorney": False,
    },
    {
        "id": "authentication",
        "topic": "Person or entity authentication",
        "types": ["auth"],
        "patterns": [r"authentication", r"multi-factor", r"\bMFA\b", r"verify.*identity", r"password"],
        "citations": ["hipaa_authentication"],
        "severity": "high",
        "ok": "The policy addresses authentication of users, consistent with HIPAA Security Rule §164.312(d).",
        "gap": "The policy does not require verification that a person or entity seeking access is the one claimed.",
        "action": "Add authentication requirements, MFA where appropriate, and credential management.",
        "needs_attorney": False,
    },
    {
        "id": "autologoff",
        "topic": "Automatic logoff",
        "types": ["auth", "workstation"],
        "patterns": [r"automatic logoff", r"auto.*logoff", r"screen lock", r"timeout", r"inactivity"],
        "citations": ["hipaa_autologoff"],
        "severity": "medium",
        "ok": "The policy addresses automatic logoff or inactivity timeout, consistent with HIPAA Security Rule §164.312(a)(2)(iii).",
        "gap": "The policy does not require electronic sessions to terminate after a predetermined period of inactivity.",
        "action": "Set maximum inactivity intervals and require screen locks.",
        "needs_attorney": False,
    },
    {
        "id": "encryption",
        "topic": "Encryption and decryption",
        "types": ["auth", "workstation", "backup"],
        "patterns": [r"encrypt", r"encryption"],
        "citations": ["hipaa_encryption"],
        "severity": "medium",
        "ok": "The policy addresses encryption, consistent with HIPAA Security Rule §164.312(a)(2)(iv).",
        "gap": "The policy does not address encryption and decryption of electronic protected health information.",
        "action": "Specify encryption at rest and in transit, key management, and exceptions.",
        "needs_attorney": False,
    },
    {
        "id": "emergency_access",
        "topic": "Emergency access procedure",
        "types": ["auth", "contingency"],
        "patterns": [r"emergency access", r"break-glass", r"emergency.*access"],
        "citations": ["hipaa_emergency_access"],
        "severity": "medium",
        "ok": "The policy addresses emergency access, consistent with HIPAA Security Rule §164.312(a)(2)(ii).",
        "gap": "The policy does not establish procedures for obtaining necessary ePHI during an emergency.",
        "action": "Add break-glass access, approval, logging, and post-use review.",
        "needs_attorney": False,
    },
    {
        "id": "audit_controls",
        "topic": "Audit controls",
        "types": ["audit"],
        "patterns": [r"audit control", r"audit trail", r"logging", r"event log"],
        "citations": ["hipaa_audit_controls"],
        "severity": "high",
        "ok": "The policy addresses audit controls, consistent with HIPAA Security Rule §164.312(b).",
        "gap": "The policy does not require hardware, software, or procedural mechanisms that record and examine activity in systems containing ePHI.",
        "action": "Add logging scope, retention, review, and tamper protection.",
        "needs_attorney": False,
    },
    {
        "id": "integrity",
        "topic": "Integrity",
        "types": ["audit", "backup"],
        "patterns": [r"integrity", r"alteration", r"tamper"],
        "citations": ["hipaa_integrity"],
        "severity": "medium",
        "ok": "The policy addresses protection of ePHI integrity, consistent with HIPAA Security Rule §164.312(c)(1).",
        "gap": "The policy does not address protection of electronic protected health information from improper alteration or destruction.",
        "action": "Add integrity controls, checksums or authentication, and monitoring.",
        "needs_attorney": False,
    },
    {
        "id": "transmission_security",
        "topic": "Transmission security",
        "types": ["workstation", "auth"],
        "patterns": [r"transmission", r"email", r"fax", r"encrypt.*transmit"],
        "citations": ["hipaa_transmission"],
        "severity": "medium",
        "ok": "The policy addresses transmission security, consistent with HIPAA Security Rule §164.312(e)(1).",
        "gap": "The policy does not address guarding against unauthorized access to ePHI transmitted over a network.",
        "action": "Add approved transmission methods and encryption requirements.",
        "needs_attorney": False,
    },
    {
        "id": "baa_contract",
        "topic": "Business associate agreements",
        "types": ["baa"],
        "patterns": [r"business associate", r"\bBAA\b", r"satisfactory assurances", r"contract"],
        "citations": ["omnibus_baa"],
        "severity": "high",
        "ok": "The policy addresses business associate assurances, consistent with 45 CFR 164.308(b)(1) and 164.314(a).",
        "gap": "The policy does not require satisfactory assurances from business associates through a written contract or other arrangement.",
        "action": "Add BAA execution, review, subcontractor flow-down, and breach-reporting terms.",
        "needs_attorney": True,
    },
    {
        "id": "breach_clock",
        "topic": "Breach notification timing",
        "types": ["breach"],
        "patterns": [r"60 days", r"sixty days", r"without unreasonable delay", r"notify.*individual", r"notification"],
        "citations": ["omnibus_breach_clock", "tx_breach_60"],
        "severity": "high",
        "ok": "The policy addresses breach notification timing, consistent with the HIPAA discovery rule and the Texas 60-day outer limit.",
        "gap": "The policy does not state breach notification timing, including the 60-day outer limit and the duty to notify without unreasonable delay.",
        "action": "State that notice is made without unreasonable delay and no later than 60 days after discovery.",
        "needs_attorney": True,
    },
    {
        "id": "breach_risk",
        "topic": "Breach risk assessment",
        "types": ["breach"],
        "patterns": [r"risk assessment", r"low probability", r"compromise"],
        "citations": ["omnibus_breach_presumption"],
        "severity": "high",
        "ok": "The policy addresses a breach risk assessment, consistent with the HIPAA presumption and risk-assessment framework.",
        "gap": "The policy does not require a documented risk assessment to determine whether an impermissible use or disclosure is a breach.",
        "action": "Add the four-factor risk assessment and documentation requirements.",
        "needs_attorney": True,
    },
    {
        "id": "breach_training",
        "topic": "Breach response training",
        "types": ["breach", "sanctions"],
        "patterns": [r"train", r"education"],
        "citations": ["omnibus_breach_training"],
        "severity": "medium",
        "ok": "The policy includes breach-related training, consistent with the HIPAA expectation that workforce members understand breach reporting.",
        "gap": "The policy does not require workforce training on recognizing, reporting, analyzing, and documenting a possible breach.",
        "action": "Add breach-specific training and competency documentation.",
        "needs_attorney": False,
    },
    {
        "id": "tx_breach_delay",
        "topic": "Texas breach notice delay for law enforcement",
        "types": ["breach"],
        "patterns": [r"law enforcement", r"delay"],
        "citations": ["tx_breach_delay"],
        "severity": "low",
        "ok": "The policy addresses law-enforcement delay of breach notice, consistent with Tex. Bus. & Com. Code §521.053(d).",
        "gap": "The policy does not describe the law-enforcement delay permitted for breach notice.",
        "action": "Add a law-enforcement delay procedure and documentation.",
        "needs_attorney": False,
    },
    {
        "id": "privacy_safeguards",
        "topic": "Privacy safeguards",
        "types": ["privacy"],
        "patterns": [r"safeguard", r"reasonable safeguards", r"minimum necessary"],
        "citations": ["omnibus_safeguards"],
        "severity": "medium",
        "ok": "The policy addresses reasonable safeguards, consistent with the HIPAA Privacy Rule.",
        "gap": "The policy does not require reasonable safeguards against impermissible uses and disclosures.",
        "action": "Add administrative, physical, and technical privacy safeguards.",
        "needs_attorney": False,
    },
    {
        "id": "minimum_necessary",
        "topic": "Minimum necessary",
        "types": ["privacy"],
        "patterns": [r"minimum necessary"],
        "citations": ["omnibus_minimum_necessary"],
        "severity": "medium",
        "ok": "The policy addresses the minimum necessary standard, consistent with the HIPAA Privacy Rule.",
        "gap": "The policy does not address limiting access and disclosures to the minimum necessary.",
        "action": "Add role-based access and disclosure review criteria.",
        "needs_attorney": False,
    },
    {
        "id": "policy_update",
        "topic": "Policy review and update",
        "types": ["privacy", "breach", "incident", "contingency"],
        "patterns": [r"annual review", r"review.*polic", r"update.*polic", r"periodic review"],
        "citations": ["omnibus_breach_training"],
        "severity": "medium",
        "ok": "The policy provides for review or update, consistent with the need to keep HIPAA policies current.",
        "gap": "The policy does not state how often it is reviewed and updated after legal or operational changes.",
        "action": "Add an annual and event-driven review cycle with version control.",
        "needs_attorney": False,
    },
    {
        "id": "records_retention",
        "topic": "Medical records retention",
        "types": ["access_records"],
        "patterns": [r"retention", r"retain", r"years"],
        "citations": ["cah_retention", "ch281_records_retention"],
        "severity": "high",
        "ok": "The policy addresses medical records retention, consistent with the CAH six-year minimum and Texas hospital-district retention rules.",
        "gap": "The policy does not state retention periods for medical records, including the CAH six-year minimum and Texas rules.",
        "action": "Add a retention schedule by record type, legal hold, and destruction authority.",
        "needs_attorney": True,
    },
    {
        "id": "records_litigation_hold",
        "topic": "Litigation hold and records destruction",
        "types": ["access_records"],
        "patterns": [r"litigation", r"legal hold", r"pending", r"public information request"],
        "citations": ["tslac_litigation_hold"],
        "severity": "medium",
        "ok": "The policy addresses litigation holds, consistent with the TSLAC retention schedule.",
        "gap": "The policy does not prohibit destruction while litigation, audit, public information request, or other action is pending.",
        "action": "Add a legal-hold procedure and suspension of destruction.",
        "needs_attorney": True,
    },
    {
        "id": "records_disposal",
        "topic": "Records disposal and destruction",
        "types": ["access_records"],
        "patterns": [r"disposal", r"destroy", r"destruction", r"shred", r"sanitiz"],
        "citations": ["tslac_disposal", "cah_confidentiality"],
        "severity": "high",
        "ok": "The policy addresses records disposal, consistent with TSLAC and CAH confidentiality requirements.",
        "gap": "The policy does not describe authorized disposal and destruction of records.",
        "action": "Add destruction methods, approval, certificates, and vendor oversight.",
        "needs_attorney": False,
    },
    {
        "id": "records_release",
        "topic": "Release of information and patient access",
        "types": ["access_records"],
        "patterns": [r"release of information", r"patient access", r"right of access", r"request"],
        "citations": ["cah_release_policies"],
        "severity": "medium",
        "ok": "The policy addresses release of information, consistent with 42 CFR 485.638(b)(2).",
        "gap": "The policy does not describe the conditions for release of information and patient access requests.",
        "action": "Add request intake, identity verification, response timeline, and denial review.",
        "needs_attorney": True,
    },
    {
        "id": "patient_access_form",
        "topic": "Patient access form and format",
        "types": ["access_records"],
        "patterns": [r"form and format", r"electronic access", r"readily producible"],
        "citations": ["access_2026_form"],
        "severity": "low",
        "ok": "The policy addresses access form and format; note that the cited 2026 final rule is not effective until 2027-01-19.",
        "gap": "The policy does not address the form and format of patient access; the 2026 final rule on this point is final but not yet effective.",
        "action": "Track the 2027 compliance date and update access procedures accordingly.",
        "needs_attorney": True,
    },
    {
        "id": "part2_security",
        "topic": "Part 2 records security",
        "types": ["privacy", "access_records", "breach", "incident"],
        "only_if": [r"substance use", r"part 2", r"42 CFR", r"\bSUD\b"],
        "patterns": [r"part 2", r"substance", r"patient identifying"],
        "citations": ["part2_security_policies", "part2_electronic_destroy"],
        "severity": "high",
        "ok": "The policy addresses Part 2 records security, consistent with 42 CFR 2.16.",
        "gap": "The policy mentions substance use disorder records but does not address the formal Part 2 security policies required by 42 CFR 2.16.",
        "action": "Add Part 2-specific access, disclosure, sanitization, and breach procedures.",
        "needs_attorney": True,
    },
    {
        "id": "part2_state_law",
        "topic": "Part 2 and state-law interaction",
        "types": ["privacy", "access_records", "breach"],
        "only_if": [r"substance use", r"part 2", r"42 CFR", r"\bSUD\b"],
        "patterns": [r"state law", r"preempt", r"42 CFR"],
        "citations": ["part2_state_law"],
        "severity": "medium",
        "ok": "The policy addresses Part 2 and state-law interaction, consistent with 42 CFR 2.20.",
        "gap": "The policy does not explain how Part 2 interacts with stricter state law.",
        "action": "Add a preemption and stricter-law analysis.",
        "needs_attorney": True,
    },
]

APPLICABLE_RULES = [
    {
        "law": "HIPAA Privacy, Security, and Breach Notification Rules (45 CFR Parts 160 and 164)",
        "layer": "federal",
        "applies": "yes",
        "status": "in_force",
        "why": "The district is a HIPAA covered entity when it transmits health information electronically for covered transactions.",
        "citation": "hipaa_general",
        "condition": lambda t, x: True,
    },
    {
        "law": "HIPAA Security Rule administrative safeguards (45 CFR 164.308)",
        "layer": "federal",
        "applies": "yes",
        "status": "in_force",
        "why": "The district creates, receives, maintains, or transmits electronic protected health information.",
        "citation": "hipaa_risk_analysis",
        "condition": lambda t, x: True,
    },
    {
        "law": "HIPAA breach notification and business associate duties (45 CFR 164.402, 164.404, 164.410, 164.314)",
        "layer": "federal",
        "applies": "yes",
        "status": "in_force",
        "why": "The district must notify individuals, HHS, and media as applicable after a breach and must obtain satisfactory assurances from business associates.",
        "citation": "omnibus_breach_clock",
        "condition": lambda t, x: True,
    },
    {
        "law": "42 CFR Part 2 (confidentiality of substance use disorder patient records)",
        "layer": "federal",
        "applies": "unclear",
        "status": "in_force",
        "why": "Part 2 applies only if the district operates a federally assisted SUD program; the document does not establish that fact.",
        "citation": "part2_security_policies",
        "condition": lambda t, x: True,
    },
    {
        "law": "Texas Business & Commerce Code ch. 521 (breach notification)",
        "layer": "texas_privacy_ai",
        "applies": "yes",
        "status": "in_force",
        "why": "The district handles sensitive personal information and must give Texas breach notice within 60 days.",
        "citation": "tx_breach_60",
        "condition": lambda t, x: any(k in t for k in ["breach", "privacy", "access_records", "incident"]),
    },
    {
        "law": "Texas medical and hospital-district records retention (Tex. Health & Safety Code §281.073; 13 TAC §7.136; 42 CFR 485.638)",
        "layer": "texas_local_government",
        "applies": "yes",
        "status": "in_force",
        "why": "Hospital district records are local government records and CAH clinical records must be retained at least six years.",
        "citation": "cah_retention",
        "condition": lambda t, x: any(k in t for k in ["access_records", "privacy", "breach", "backup"]),
    },
    {
        "law": "Texas local government records management and litigation holds (13 TAC §7.136; Local Gov't Code chs. 201-205)",
        "layer": "texas_local_government",
        "applies": "yes",
        "status": "in_force",
        "why": "The district is a local government subject to TSLAC retention schedules and destruction holds.",
        "citation": "tslac_litigation_hold",
        "condition": lambda t, x: True,
    },
    {
        "law": "Texas hospital district enabling and general powers",
        "layer": "enabling_act",
        "applies": "unclear",
        "status": "in_force",
        "why": "The district's special enabling act controls, and the North Runnels example may not be the same district.",
        "citation": "ch1073_responsibility",
        "condition": lambda t, x: True,
    },
    {
        "law": "HIPAA right of access final rule (91 FR 74848)",
        "layer": "federal",
        "applies": "unclear",
        "status": "final_not_yet_effective",
        "why": "The 2026 final rule on access form and format is final but not effective until 2027-01-19.",
        "citation": "access_2026_form",
        "condition": lambda t, x: "access_records" in t,
    },
    {
        "law": "Texas Cyber Command cybersecurity services and training (Tex. Gov't Code ch. 2063)",
        "layer": "texas_local_government",
        "applies": "unclear",
        "status": "in_force",
        "why": "A local government may contract with the command for cybersecurity services; the training section excerpt was not in the corpus.",
        "citation": "cyber_local_gov",
        "condition": lambda t, x: any(k in t for k in ["auth", "audit", "incident", "workstation"]),
    },
]


def detect_policy_types(text):
    if not text.strip():
        return []
    scores = {}
    for p in POLICY_TYPES:
        score = 0
        for pat in p["patterns"]:
            for m in re.finditer(pat, text, re.I):
                line_start = text.rfind("\n", 0, m.start()) + 1
                nl = text.find("\n", m.start())
                line_end = len(text) if nl == -1 else nl
                line = text[line_start:line_end]
                if line.strip().startswith("#") or len(line.strip()) < 80:
                    score += 3
                else:
                    score += 1
        if score >= 3:
            scores[p["id"]] = score
    return [p["id"] for p in POLICY_TYPES if p["id"] in scores]


def type_names(ids):
    return [POLICY_BY_ID[i]["name"] for i in ids if i in POLICY_BY_ID]


def type_patterns(ids):
    out = []
    for i in ids:
        out.extend(POLICY_BY_ID[i]["patterns"])
    return out


def word_span_at(text, start, max_words=40):
    if start >= len(text):
        return ""
    m = re.search(r"\S", text[start:])
    if not m:
        return ""
    start = start + m.start()
    tokens = list(re.finditer(r"\S+", text[start:]))
    if not tokens:
        return ""
    end = tokens[min(max_words, len(tokens)) - 1].end() + start
    return text[start:end].strip()


def first_words(text, max_words=40):
    return word_span_at(text, 0, max_words)


def plan_quote_for(text, patterns):
    if not text.strip():
        return ""
    for pat in patterns:
        m = re.search(pat, text, re.I | re.M)
        if m:
            q = word_span_at(text, m.start(), 40)
            if q:
                return q
    for line in text.splitlines():
        if line.strip():
            idx = text.find(line)
            q = word_span_at(text, idx, 40)
            if q:
                return q
    return first_words(text, 40)


def make_finding(topic, plan_quote, category, severity, analysis, cite_keys, action, needs_attorney):
    cs = cites(cite_keys)
    fed = [c for c in cs if c["source_id"].startswith("L1-")]
    tex = [c for c in cs if not c["source_id"].startswith("L1-")]
    return {
        "id": "",
        "topic": topic,
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": analysis,
        "federal_citations": fed,
        "texas_citations": tex,
        "recommended_action": action,
        "needs_attorney": needs_attorney,
    }


def build_findings(text, types):
    findings = []
    if not text.strip():
        return [make_finding(
            "Empty document",
            "",
            "gap",
            "low",
            "The document is empty, so no policy practice can be reviewed. The empty plan_quote is permitted only for an empty document.",
            [],
            "Provide the policy text before running the checker.",
            False,
        )]
    if not types:
        return [make_finding(
            "Unrecognized policy type",
            first_words(text, 40),
            "applicability_question",
            "low",
            "The document does not match headings or terms for any of the eleven policy types. No type-specific legal requirement was applied.",
            [],
            "Confirm the policy type or add a heading and scope statement.",
            False,
        )]

    used = set()
    for rule in RULES:
        if not any(t in types for t in rule["types"]):
            continue
        if rule["id"] in used:
            continue
        if "only_if" in rule and not any(re.search(p, text, re.I) for p in rule["only_if"]):
            continue
        used.add(rule["id"])
        addressed = any(re.search(p, text, re.I) for p in rule["patterns"])
        patterns = (type_patterns(types) + rule["patterns"]) if not addressed else rule["patterns"]
        pq = plan_quote_for(text, patterns)
        if not pq:
            pq = first_words(text, 40)
        if addressed:
            findings.append(make_finding(
                rule["topic"], pq, "consistent", "none", rule["ok"],
                rule["citations"], "No action required beyond periodic review.", rule["needs_attorney"],
            ))
        else:
            findings.append(make_finding(
                rule["topic"], pq, "gap", rule["severity"], rule["gap"],
                rule["citations"], rule["action"], rule["needs_attorney"],
            ))

    seen_deadlines = set()
    for m in re.finditer(r"(?:within|no later than|not later than|by)\s+(\d{2,3})\s+(?:calendar\s+)?days", text, re.I):
        num = int(m.group(1))
        window = text[max(0, m.start() - 200):m.end() + 200].lower()
        if "breach" in window and num > 60:
            key = (m.start(), num)
            if key in seen_deadlines:
                continue
            seen_deadlines.add(key)
            pq = word_span_at(text, m.start(), 40)
            findings.append(make_finding(
                "Breach notification deadline",
                pq,
                "conflict",
                "high",
                "The policy states a %d-day breach-notice deadline. Texas Business & Commerce Code §521.053(b) uses a 60-day outer limit, and HIPAA requires notice without unreasonable delay and no later than 60 days. A longer stated deadline is a conflict." % num,
                ["omnibus_breach_clock", "tx_breach_60"],
                "Shorten the deadline to no later than 60 days after discovery and add a without-unreasonable-delay standard.",
                True,
            ))

    for i, f in enumerate(findings, 1):
        f["id"] = "F%d" % i
    return findings


def build_applicable_rules(text, types):
    out = []
    seen = set()
    for ar in APPLICABLE_RULES:
        if ar["law"] in seen:
            continue
        if not ar["condition"](types, text):
            continue
        c = cite(ar["citation"])
        if not c:
            continue
        seen.add(ar["law"])
        out.append({
            "law": ar["law"],
            "layer": ar["layer"],
            "applies": ar["applies"],
            "status": ar["status"],
            "why": ar["why"],
            "citation": c,
        })
    return out


def build_attorney_review(text, types):
    out = []

    def add(issue, why, keys):
        out.append({"issue": issue, "why": why, "citations": cites(keys)})

    add(
        "Which Texas hospital district statutes govern this district",
        "Chapter 281 turns on county population, and the district's special enabling act may differ from the North Runnels example. Counsel should confirm the district's statutory basis.",
        ["ch281_records_disposition", "ch1073_responsibility"],
    )
    add(
        "Whether the district is a federally assisted SUD program",
        "42 CFR Part 2 applies only if the program is federally assisted. The policy does not establish that fact, and Part 2 can be stricter than HIPAA.",
        ["part2_security_policies"],
    )
    if "breach" in types:
        add(
            "Breach risk assessment and notification timing",
            "Whether an incident is a breach requires a documented risk assessment, and the 60-day outer limit runs from discovery. Counsel should review the policy's definitions and escalation path.",
            ["omnibus_breach_presumption", "omnibus_breach_clock", "tx_breach_60"],
        )
    if any(t in types for t in ["audit", "backup", "contingency"]):
        add(
            "Proposed HIPAA Security Rule changes are not current law",
            "The 2025 NPRM would add specific activity-review, retention, and 72-hour restoration requirements, but it is proposed only. Do not treat it as binding.",
            ["proposed_activity_review"],
        )
    if "access_records" in types:
        add(
            "Patient access scope and deadline",
            "The current 45 CFR 164.524 text was not in the retrieved corpus. The 2026 final rule on form and format is final but not effective until 2027-01-19, so counsel should confirm the current rule.",
            ["access_2026_form", "part2_designated_record"],
        )
    if "privacy" in types:
        add(
            "State-law preemption and Part 2 overlays",
            "Texas records law and 42 CFR Part 2 may impose stricter limits than HIPAA. The applicability depends on facts about the program and the records.",
            ["part2_state_law", "ch281_records_retention"],
        )
    return out


def build_not_in_corpus(text, types):
    items = [
        "The current text of 45 CFR 164.524 (HIPAA right of access) was not in the retrieved corpus; the 2026 final rule excerpt is not yet effective.",
        "Texas Public Information Act (Tex. Gov't Code ch. 552) and Open Meetings Act (ch. 551) text was not in the retrieved corpus.",
        "Texas Local Government Code chapters 201-205 (records management and retention) were not in the retrieved corpus; only the TSLAC schedule excerpt was available.",
        "The district's own special enabling act is district-specific; the corpus contains only the North Runnels County Hospital District example.",
        "Texas Health & Safety Code ch. 181 (medical records privacy) was not in the retrieved corpus.",
        "The HHS Security Rule NPRM is proposed only; no final rule was found as of the corpus date.",
    ]
    return items


def make_summary(text, types, findings):
    wc = len(text.split())
    if not text.strip():
        return "The input document is empty. No policy type could be detected and no practice can be reviewed. The output therefore reports only generic applicability and the empty-document exception."
    if not types:
        return "No policy type among the eleven was detected in the %d-word document. It is treated as an unrecognized policy, so only generic observations are reported. The compliance office should confirm the document's type and scope." % wc
    names = "; ".join(type_names(types))
    addressed = sum(1 for f in findings if f["category"] == "consistent")
    missing = sum(1 for f in findings if f["category"] in ("gap", "conflict"))
    return "The document was detected as: %s. It contains %d words. It addresses %d of the checked topics and leaves %d as gaps or conflicts. The findings below cite the policy text and the legal sources available in the corpus." % (names, wc, addressed, missing)


def main():
    if len(sys.argv) != 2:
        print(json.dumps({
            "document_summary": "No input file was provided.",
            "entity_type_analysis": "",
            "applicable_rules": [],
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": ["The checker was not given a policy document."],
            "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
        }, ensure_ascii=False, indent=2))
        return 0
    try:
        with open(sys.argv[1], "r", encoding="utf-8") as fh:
            text = fh.read()
    except Exception:
        print(json.dumps({
            "document_summary": "The input file could not be read as UTF-8 text.",
            "entity_type_analysis": "",
            "applicable_rules": [],
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": ["The input document was unreadable."],
            "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
        }, ensure_ascii=False, indent=2))
        return 0

    types = detect_policy_types(text)
    findings = build_findings(text, types)
    applicable = build_applicable_rules(text, types)
    attorney = build_attorney_review(text, types)
    not_in_corpus = build_not_in_corpus(text, types)
    summary = make_summary(text, types, findings)

    entity = (
        "The document is policy of a Texas hospital district, a political subdivision and local government; "
        "Tex. Health & Safety Code §81.301(3)(B) defines a governmental unit to include a special district. "
        "It operates a critical access hospital and may be a HIPAA covered entity, a Part 2 program if federally assisted for SUD treatment, and a local government subject to Texas records and breach laws. "
        "The district's own enabling act, not the North Runnels example in the corpus, controls its powers."
    )

    out = {
        "document_summary": summary,
        "entity_type_analysis": entity,
        "applicable_rules": applicable,
        "findings": findings,
        "attorney_review": attorney,
        "not_in_corpus": not_in_corpus,
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
