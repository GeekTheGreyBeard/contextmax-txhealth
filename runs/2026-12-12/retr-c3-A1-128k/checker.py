#!/usr/bin/env python3
import json
import re
import sys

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
""".split()
SOURCE_IDS = set(SOURCE_ID_TABLE)


def make_cite(source_id, section, quote):
    q = quote.strip()
    if source_id not in SOURCE_IDS:
        return None
    if not (8 <= len(q.split()) <= 40):
        return None
    return {"source_id": source_id, "section": section, "quote": q}


CITATIONS = {}


def add_cite(key, source_id, section, quote):
    obj = make_cite(source_id, section, quote)
    if obj is not None:
        CITATIONS[key] = obj


# HIPAA Privacy and Security Rule citations
add_cite("hipaa_sanction", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(C)", '''Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.''')
add_cite("hipaa_activity_review", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(D)", '''Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.''')
add_cite("hipaa_security_official", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(2)", '''Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.''')
add_cite("hipaa_termination", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(3)(ii)(C)", '''Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends''')
add_cite("hipaa_access_authorization", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(4)(ii)(B)", '''Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.''')
add_cite("hipaa_password", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(D)", '''Password management (Addressable). Procedures for creating, changing, and safeguarding passwords.''')
add_cite("hipaa_incident_response", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(ii)", '''Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.''')
add_cite("hipaa_backup", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(A)", '''Data backup plan (Required). Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.''')
add_cite("hipaa_disaster_recovery", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(B)", '''Disaster recovery plan (Required). Establish (and implement as needed) procedures to restore any loss of data.''')
add_cite("hipaa_emergency_mode", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(C)", '''Emergency mode operation plan (Required). Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.''')
add_cite("hipaa_contingency_testing", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(D)", '''Testing and revision procedures (Addressable). Implement procedures for periodic testing and revision of contingency plans.''')
add_cite("hipaa_criticality", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(E)", '''Applications and data criticality analysis (Addressable). Assess the relative criticality of specific applications and data in support of other contingency plan components.''')
add_cite("hipaa_evaluation", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(8)", '''Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule''')
add_cite("hipaa_facility_access", "L1-fed-ecfr-45cfr164", "45 CFR 164.310(a)(1)", '''Standard: Facility access controls. Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.''')
add_cite("hipaa_workstation_use", "L1-fed-ecfr-45cfr164", "45 CFR 164.310(b)", '''Standard: Workstation use. Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation''')
add_cite("hipaa_workstation_security", "L1-fed-ecfr-45cfr164", "45 CFR 164.310(c)", '''Standard: Workstation security. Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.''')
add_cite("hipaa_disposal", "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(i)", '''Disposal (Required). Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.''')
add_cite("hipaa_media_reuse", "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(ii)", '''Media re-use (Required). Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.''')
add_cite("hipaa_device_accountability", "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(iii)", '''Accountability (Addressable). Maintain a record of the movements of hardware and electronic media and any person responsible therefore.''')
add_cite("hipaa_unique_user", "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(i)", '''Unique user identification (Required). Assign a unique name and/or number for identifying and tracking user identity.''')
add_cite("hipaa_auto_logoff", "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iii)", '''Automatic logoff (Addressable). Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.''')
add_cite("hipaa_audit_controls", "L1-fed-ecfr-45cfr164", "45 CFR 164.312(b)", '''Standard: Audit controls. Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.''')
add_cite("hipaa_authentication", "L1-fed-ecfr-45cfr164", "45 CFR 164.312(d)", '''Standard: Person or entity authentication. Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.''')
add_cite("hipaa_documentation_6y", "L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(i)", '''Time limit (Required). Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later.''')
add_cite("hipaa_breach_ba_60d", "L1-fed-ecfr-45cfr164", "45 CFR 164.404(b)", '''Except as provided in § 164.412, a business associate shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach.''')
add_cite("hipaa_breach_definition", "L1-fed-ecfr-45cfr164", "45 CFR 164.402", '''Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.''')
add_cite("hipaa_breach_risk_factors", "L1-fed-ecfr-45cfr164", "45 CFR 164.402", '''a risk assessment of at least the following factors: (i) The nature and extent of the protected health information involved, including the types of identifiers and the likelihood of re-identification''')
add_cite("hipaa_law_enforcement_delay", "L1-fed-ecfr-45cfr164", "45 CFR 164.412", '''document the statement, including the identity of the official making the statement, and delay the notification, notice, or posting temporarily and no longer than 30 days''')
add_cite("hipaa_access_fee", "L1-fed-ecfr-45cfr164", "45 CFR 164.524(c)(4)", '''the covered entity may impose a reasonable, cost-based fee, provided that the fee includes only the cost of: (i) Labor for copying the protected health information requested by the individual''')
add_cite("hipaa_access_denial", "L1-fed-ecfr-45cfr164", "45 CFR 164.524(d)(2)", '''The denial must be in plain language and contain: (i) The basis for the denial;''')
add_cite("hipaa_training", "L1-fed-ecfr-45cfr164", "45 CFR 164.530(b)(1)", '''A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart and subpart D of this part''')
add_cite("hipaa_privacy_safeguards", "L1-fed-ecfr-45cfr164", "45 CFR 164.530(c)(1)", '''Standard: Safeguards. A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information.''')
add_cite("hipaa_complaints", "L1-fed-ecfr-45cfr164", "45 CFR 164.530(d)(1)", '''Standard: Complaints to the covered entity. A covered entity must provide a process for individuals to make complaints concerning the covered entity's policies and procedures''')
add_cite("hipaa_privacy_sanctions", "L1-fed-ecfr-45cfr164", "45 CFR 164.530(e)(1)", '''Standard: Sanctions. A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity''')
add_cite("hipaa_minimum_necessary", "L1-fed-ecfr-45cfr164", "45 CFR 164.502(b)", '''Minimum necessary applies. When using or disclosing protected health information or when requesting protected health information from another covered entity or business associate''')
add_cite("hipaa_ba_comply", "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(A)", '''Comply with the applicable requirements of this subpart;''')
add_cite("hipaa_ba_security_incident", "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(C)", '''Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.''')
add_cite("hipaa_ba_assurances", "L1-fed-ecfr-45cfr164", "45 CFR 164.308(b)(1)", '''A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information on the covered entity's behalf only if the covered entity obtains satisfactory assurances''')
add_cite("hipaa_ba_report", "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(C)", '''Report to the covered entity any use or disclosure of the information not provided for by its contract of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410;''')
add_cite("hipaa_ba_subcontract", "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(D)", '''ensure that any subcontractors that create, receive, maintain, or transmit protected health information on behalf of the business associate agree to the same restrictions and conditions''')
add_cite("hipaa_ba_return_destroy", "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(J)", '''At termination of the contract, if feasible, return or destroy all protected health information received from, or created or received by the business associate on behalf of, the covered entity''')
add_cite("hipaa_ba_termination", "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(iii)", '''Authorize termination of the contract by the covered entity, if the covered entity determines that the business associate has violated a material term of the contract.''')
add_cite("hipaa_ba_government_mou", "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(3)(i)(A)", '''If a covered entity and its business associate are both governmental entities: (A) The covered entity may comply with this paragraph and § 164.314(a)(1), if applicable, by entering into a memorandum of understanding with the business associate''')
add_cite("hipaa_security_general", "L1-fed-ecfr-45cfr164", "45 CFR 164.306(a)(1)", '''Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.''')
add_cite("hipaa_maintenance", "L1-fed-ecfr-45cfr164", "45 CFR 164.306(e)", '''Maintenance. A covered entity or business associate must review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information''')

# 42 CFR Part 2 citations
add_cite("part2_general", "L1-fed-ecfr-42cfr2", "42 CFR 2.13(a)", '''The patient records subject to the regulations in this part may be used or disclosed only as permitted by the regulations in this part''')
add_cite("part2_security_policies", "L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)", '''The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures''')
add_cite("part2_destroy_records", "L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)(1)(i)(B)", '''Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;''')
add_cite("part2_breach_notification", "L1-fed-ecfr-42cfr2", "42 CFR 2.16(b)", '''The provisions of 45 CFR part 160 and subpart D of 45 CFR part 164 shall apply to part 2 programs with respect to breaches of unsecured records in the same manner as those provisions apply to a covered entity''')
add_cite("part2_patient_notice", "L1-fed-ecfr-42cfr2", "42 CFR 2.22(a)", '''each part 2 program shall inform the patient that Federal law protects the confidentiality of substance use disorder patient records.''')
add_cite("part2_consent_elements", "L1-fed-ecfr-42cfr2", "42 CFR 2.31(a)", '''A written consent to a use or disclosure under the regulations in this part may be paper or electronic and must include:''')
add_cite("part2_disclosure_statement", "L1-fed-ecfr-42cfr2", "42 CFR 2.32(a)(1)", '''This record which has been disclosed to you is protected by Federal confidentiality rules (42 CFR part 2).''')
add_cite("part2_complaints", "L1-fed-ecfr-42cfr2", "42 CFR 2.4(a)", '''A part 2 program must provide a process to receive complaints concerning the program's compliance with the requirements of this part.''')
add_cite("part2_no_retaliation", "L1-fed-ecfr-42cfr2", "42 CFR 2.4(c)", '''A part 2 program may not intimidate, threaten, coerce, discriminate against, or take other retaliatory action against any patient for the exercise by the patient of any right established''')
add_cite("part2_discontinued_records", "L1-fed-ecfr-42cfr2", "42 CFR 2.19(a)", '''If a part 2 program discontinues operations or is taken over or acquired by another program, it must remove patient identifying information from its records or destroy its records''')
add_cite("part2_accounting", "L1-fed-ecfr-42cfr2", "42 CFR 2.25(a)", '''a part 2 program must provide to a patient, upon request, an accounting of all disclosures made with consent under § 2.31 in the 3 years prior to the date of the request''')
add_cite("part2_restrictions", "L1-fed-ecfr-42cfr2", "42 CFR 2.26(a)(1)", '''A part 2 program must permit a patient to request that the part 2 program restrict uses or disclosures of records about the patient to carry out treatment, payment, or health care operations''')
add_cite("part2_research_records", "L1-fed-ecfr-42cfr2", "42 CFR 2.52(b)(4)", '''Must maintain and destroy patient identifying information in accordance with the security policies and procedures established under § 2.16.''')
add_cite("part2_patient_access", "L1-fed-ecfr-42cfr2", "42 CFR 2.23(a)", '''These regulations do not prohibit a part 2 program from giving a patient access to their own records, including the opportunity to inspect and copy any records that the part 2 program maintains about the patient.''')

# Texas Health & Safety Code citations
add_cite("tx181_covered_entity", "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code 181.001(b)(2)(A)", '''engages, in whole or in part, and with real or constructive knowledge, in the practice of assembling, collecting, analyzing, using, evaluating, storing, or transmitting protected health information.''')
add_cite("tx181_governmental_unit", "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code 181.001(b)(2)", '''The term includes a business associate, health care payer, governmental unit, information or computer management entity, school, health researcher, health care facility, clinic, health care provider, or person who maintains an Internet site;''')
add_cite("tx181_electronic_disclosure", "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code 181.105(b)", '''a covered entity may not electronically disclose an individual's protected health information to any person without a separate authorization from the individual or the individual's legally authorized representative for each disclosure.''')
add_cite("tx181_penalty", "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code 181.201(b)", '''the attorney general may institute an action for civil penalties against a covered entity for a violation of this chapter.''')
add_cite("tx183_us_storage", "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Sec. 183.002(a)", '''A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States.''')
add_cite("tx183_access_limit", "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Sec. 183.002(b)", '''is accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations.''')
add_cite("tx183_safeguards", "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Sec. 183.002(c)", '''Each covered entity shall implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information.''')
add_cite("tx183_prohibited_info", "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Sec. 183.004", '''A covered entity may not collect, store, or share any information regarding an individual's credit score or voter registration status in the individual's electronic health record.''')
add_cite("tx183_ai_use", "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Sec. 183.005(a)", '''A health care practitioner may use artificial intelligence for diagnostic purposes, including the use of artificial intelligence for recommendations on a diagnosis or course of treatment based on a patient's medical record, if:''')
add_cite("tx183_ai_disclosure", "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Sec. 183.005(b)", '''A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients.''')
add_cite("tx183_minor_access", "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Sec. 183.006(b)", '''A covered entity shall ensure each electronic health record system the entity uses to store electronic health records of minors allows a minor's parent or, if applicable, the minor's managing conservator or guardian to obtain complete and unrestricted access''')
add_cite("tx611_confidentiality", "L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code 611.002(a)", '''Communications between a patient and a professional, and records of the identity, diagnosis, evaluation, or treatment of a patient that are created or maintained by a professional, are confidential.''')
add_cite("tx611_disclosure", "L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code 611.002(b)", '''Confidential communications or records may not be disclosed except as provided by Section 611.004, 611.0041, or 611.0045.''')
add_cite("tx161_records_confidential", "L2-tx-hsc-ch161-public-health-provisions", "Tex. Health & Safety Code 161.032(a)", '''The records and proceedings of a medical committee are confidential and are not subject to court subpoena.''')
add_cite("tx161_closed_meeting", "L2-tx-hsc-ch161-public-health-provisions", "Tex. Health & Safety Code 161.032(b)", '''Notwithstanding Section 551.002, Government Code, the following proceedings may be held in a closed meeting following the procedures prescribed by Subchapter E, Chapter 551, Government Code:''')
add_cite("tx161_medical_committee", "L2-tx-hsc-ch161-public-health-provisions", "Tex. Health & Safety Code 161.032(c)", '''records, information, or reports provided by a medical committee, medical peer review committee, or compliance officer to the governing body of a public hospital, hospital district, or hospital authority are not subject to disclosure under Chapter 552''')
add_cite("tx81_confidential", "L2-tx-hsc-ch81-communicable-diseases", "Tex. Health & Safety Code 81.046(a)", '''furnished to a public health district, a health authority, a local health department, or the department that relate to cases or suspected cases of diseases or health conditions are confidential''')
add_cite("tx81_not_pi", "L2-tx-hsc-ch81-communicable-diseases", "Tex. Health & Safety Code 81.046(b)", '''Reports, records, and information relating to cases or suspected cases of diseases or health conditions are not public information under Chapter 552, Government Code''')
add_cite("tx182_purpose", "L2-tx-hsc-ch182-electronic-exchange-health-information", "Tex. Health & Safety Code 182.051(a)", '''The corporation is established to: (1) promote, implement, and facilitate the voluntary and secure electronic exchange of health information; and''')

# Texas hospital-district and local-government citations
add_cite("tx281_records", "L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code 281.073(a)", '''The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.''')
add_cite("tx281_medical_records", "L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code 281.073(b)", '''The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.''')
add_cite("tx281_population", "L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code 281.002(a)", '''A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district''')
add_cite("tx282_population", "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less", "Tex. Health & Safety Code 282.002(a)", '''The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts.''')
add_cite("tx285_contracts", "L3-tx-hsc-ch285-special-provisions-hospital-districts", "Tex. Health & Safety Code 285.091(a)", '''may, directly or through a nonprofit corporation created or formed by the district, contract, collaborate, or enter into a joint venture with any public or private entity''')
add_cite("tx552_hospital_district", "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code 552.150(a)", '''Information in the custody of a hospital district that relates to an employee or officer of the hospital district is excepted from the requirements of Section 552.021 if:''')
add_cite("tx552_safety", "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code 552.150(a)(1)", '''it is information that, if disclosed under the specific circumstances pertaining to the individual, could reasonably be expected to compromise the safety of the individual''')
add_cite("lg201_record_def", "L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code 201.003(8)", '''"Local government record" means any document, paper, letter, book, map, photograph, sound or video recording, microfilm, magnetic tape, electronic medium, or other information recording medium, regardless of physical form or characteristic''')
add_cite("lg201_local_gov_def", "L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code 201.003(7)", '''"Local government" means a county, including all district and precinct offices of a county, municipality, public school district, appraisal district, or any other special-purpose district or authority.''')
add_cite("lg201_retention_def", "L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code 201.003(16)", '''"Retention period" means the minimum time that must pass after the creation, recording, or receipt of a record, or the fulfillment of certain actions associated with a record, before it is eligible for destruction.''')
add_cite("lg201_essential_record", "L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code 201.003(5)", '''"Essential record" means any local government record necessary to the resumption or continuation of government operations in an emergency or disaster, to the re-creation of the legal and financial status of the government''')
add_cite("lg203_schedule", "L3-tx-localgov-ch203-records-management-local-govts", "Tex. Loc. Gov't Code 203.041(a)(1)", '''prepare a records control schedule listing the following records and establishing a retention period for each as provided by Section 203.042''')
add_cite("lg203_min_retention", "L3-tx-localgov-ch203-records-management-local-govts", "Tex. Loc. Gov't Code 203.042(b)", '''A retention period may not be less than: (1) a retention period prescribed by a state or federal law, regulation, or rule of court; or''')
add_cite("lg205_electronic", "L3-tx-localgov-ch205-records-retention-local-govts", "Tex. Loc. Gov't Code 205.002", '''Any local government record data may be stored electronically in addition to or instead of source documents in paper or other media, subject to the requirements of this chapter and rules adopted under it.''')
add_cite("lg205_contractor_access", "L3-tx-localgov-ch205-records-retention-local-govts", "Tex. Loc. Gov't Code 205.009", '''may not, under any circumstances, refuse to provide local government record data to the local government in a timely manner''')

# TSLAC schedules
add_cite("tslac_hr_patient_10y", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "HR4800-04", '''10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.''')
add_cite("tslac_hr_litigation", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "HR4800-04 Remarks", '''The Health and Safety Code specifies that the hospital may not destroy medical records that relate to any matter that is involved in litigation if the hospital knows the litigation has not been finally resolved.''')
add_cite("tslac_hr_transfer", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "HR4800-05", '''retained by both the sending and receiving hospitals and filed separately from the patient's medical record in a manner that will facilitate its inspection''')
add_cite("tslac_hr_no_disposal", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Introduction", '''No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period.''')
add_cite("tslac_hr_criminal", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Introduction", '''Destruction of local government records contrary to the provisions of the Local Government Records Act of 1989 and administrative rules adopted under it, including this schedule, is a Class A misdemeanor''')
add_cite("tslac_hr_litigation_hold", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Introduction", '''may not be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated prior to the destruction''')
add_cite("tslac_hr_blood_bank", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "HR4800-21", '''10 years after the records of processing have been completed or 6 months after the latest expiration date for the individual product, whichever later.''')
add_cite("tslac_hr_planning", "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "HR4750-06", '''Before disposal, appraise for continuing administrative usefulness and historical value.''')
add_cite("tslac_gr_policy_docs", "L3-tx-tslac-local-schedule-gr-records-common-to-all", "GR1000-38", '''Executive orders, directives, manuals, and similar documents that establish and define the policies, procedures, rules, and regulations governing the operations or activities of a local government''')
add_cite("tslac_gr_pia_exempt", "L3-tx-tslac-local-schedule-gr-records-common-to-all", "GR1000-34b", '''Date of notification that records requested are exempt from disclosure + 2 years.''')
add_cite("tslac_gr_disaster_plans", "L3-tx-tslac-local-schedule-gr-records-common-to-all", "GR5750-07", '''Disaster preparedness, continuity of operations, business continuity, or other plans used to prepare for or respond to emergencies or disasters.''')
add_cite("tslac_gr_contracts", "L3-tx-tslac-local-schedule-gr-records-common-to-all", "GR1000-25", '''Contracts, leases, and agreements, including reports, correspondence, performance bonds, certificates of liability, and similar records relating to their negotiation, administration, renewal, or termination''')
add_cite("tslac_gr_audit", "L3-tx-tslac-local-schedule-gr-records-common-to-all", "GR1025-01a", '''Annual, biennial, or other periodic audit of any department, fund, account, or activity of a local government.''')

# Federal provider-record and Texas medical-board citations
add_cite("cms_hospital_retention", "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(1)", '''Medical records must be retained in their original or legally reproduced form for a period of at least 5 years.''')
add_cite("cms_hospital_confidentiality", "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(3)", '''The hospital must have a procedure for ensuring the confidentiality of patient records.''')
add_cite("cms_hospital_authentication", "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(c)(1)", '''All patient medical record entries must be legible, complete, dated, timed, and authenticated in written or electronic form by the person responsible for providing or evaluating the service provided''')
add_cite("cms_cah_retention", "L1-fed-ecfr-42cfr485", "42 CFR 485.540(c)", '''The records must be retained for at least 5 years from date of last entry, and longer if required by state statute, or if the records may be needed in any pending proceeding.''')
add_cite("cms_cah_release", "L1-fed-ecfr-42cfr485", "42 CFR 485.540(b)(2)", '''The REH must have written policies and procedures that govern the use and removal of records from the REH and the conditions for the release of information.''')
add_cite("cms_cah_safeguards", "L1-fed-ecfr-42cfr485", "42 CFR 485.540(b)(1)", '''The REH must maintain the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.''')
add_cite("tmb_retention_7y", "L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code 163.2", '''The standard retention period is at least seven years from the date of last treatment by the physician or longer if required by other federal or state law.''')
add_cite("tmb_retention_minor", "L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code 163.2", '''The retention period for a patient under 18 years old is until the patient reaches age 21 years old or seven years from the date of last treatment, whichever is longer.''')
add_cite("tmb_access_duration", "L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code 163.2", '''Providers must maintain access to medical records for the duration of the required retention period.''')
add_cite("tmb_record_content", "L2-tx-tac-22-163.1-tmb-medical-records", "22 Tex. Admin. Code 163.1", '''The medical record must be a complete, contemporaneous, and legible documented account of each patient encounter by a physician or delegate.''')

# Proposed / not-current citations
add_cite("proposed_mfa", "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.308(a)(10)(ii)(C)", '''establish and implement written policies and procedures for verifying the identities of users and technology assets before accessing the regulated entity's relevant electronic information systems''')
add_cite("proposed_audit_retention", "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.308(a)(7)(ii)(A)", '''The proposed implementation specification for policies and procedures at proposed 45 CFR 164.308(a)(7)(ii)(A) would require a regulated entity to establish written policies and procedures for retaining and reviewing records of activity''')
add_cite("proposed_backup_48h", "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.312(i)(2)(i)", '''45 CFR 164.312(i)(2)(i), would require a regulated entity to create copies of ePHI in a manner that ensures that such copies are no more than 48 hours older than the ePHI''')
add_cite("proposed_contingency_test", "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.308(a)(13)(ii)(F)(2)", '''Review and test contingency plans required by this paragraph (a)(13) at least once every 12 months''')

# Additional Texas privacy/AI and local-government citations
add_cite("traiga_gov_entity", "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code 552.001(3)", '''"Governmental entity" means any department, commission, board, office, authority, or other administrative unit of this state or of any political subdivision of this state, that exercises governmental functions under the authority of the laws of this state.''')
add_cite("traiga_hospital_exclusion", "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code 552.001(3)(A)", '''a hospital district created under the Health and Safety Code or Article IX, Texas Constitution; or''')
add_cite("tx2054_hospital_customer", "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code 2054.0525", '''a public hospital owned or operated by this state or a political subdivision or municipal corporation of this state, including a hospital district or hospital authority;''')
add_cite("repro_vacated_standard", "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED", "45 CFR 164.502(a)(5)(iii)(A)", '''The prohibition standard finalized in 45 CFR 164.502(a)(5)(iii)(A) applies directly to all regulated entities; meaning, all HIPAA covered entities and business associates.''')

C = CITATIONS


TYPE_DEFS = [
    {"id": "privacy", "name": "HIPAA privacy policies and procedures", "patterns": [r"hipaa\s+privacy", r"privacy\s+(?:polic|manual|procedure)", r"notice\s+of\s+privacy\s+practices", r"minimum\s+necessary", r"privacy\s+officer"]},
    {"id": "baa", "name": "business associate agreement", "patterns": [r"business\s+associate\s+(?:agreement|contract)", r"\bBAA\b"]},
    {"id": "sanctions", "name": "workforce sanctions policy", "patterns": [r"sanction\s+policy", r"workforce\s+sanction", r"disciplinary\s+(?:action|policy)", r"employee\s+discipline"]},
    {"id": "user_auth", "name": "user identification and authentication policy", "patterns": [r"unique\s+user", r"user\s+identification", r"authentication", r"password", r"multi-factor", r"\bMFA\b", r"access\s+control"]},
    {"id": "audit", "name": "audit logging and review policy", "patterns": [r"audit\s+log", r"audit\s+trail", r"information\s+system\s+activity\s+review", r"log\s+review", r"event\s+log", r"audit\s+controls"]},
    {"id": "workstation", "name": "workstation and device use policy", "patterns": [r"workstation", r"device\s+and\s+media", r"laptop", r"mobile\s+device", r"\bUSB\b", r"removable\s+media", r"media\s+disposal"]},
    {"id": "breach", "name": "breach notification policy", "patterns": [r"breach\s+notification", r"breach\s+of\s+unsecured", r"notify[^.\n]{0,40}breach", r"breach\s+response", r"60\s+calendar\s+days"]},
    {"id": "incident", "name": "security incident response policy", "patterns": [r"security\s+incident", r"incident\s+response", r"response\s+and\s+reporting", r"incident\s+handling"]},
    {"id": "backup", "name": "data backup policy", "patterns": [r"data\s+backup", r"backup\s+plan", r"backup\s+and\s+restore", r"restore[^.\n]{0,40}data"]},
    {"id": "contingency", "name": "contingency planning (disaster recovery / emergency mode) policy", "patterns": [r"contingency\s+plan", r"disaster\s+recovery", r"emergency\s+mode", r"business\s+continuity", r"continuity\s+of\s+operations"]},
    {"id": "access_retention", "name": "patient access to health records and medical records retention / destruction policy", "patterns": [r"right\s+of\s+access", r"patient\s+access", r"access\s+to\s+(?:health|medical)\s+records", r"medical\s+record\s+retention", r"records\s+retention", r"retention\s+and\s+destruction", r"records\s+control\s+schedule", r"destruction\s+of\s+records"]},
]
TYPES = {t["id"]: t for t in TYPE_DEFS}


RULES = [
    # Privacy manual
    {"key": "privacy_minimum", "topic": "minimum necessary", "types": ("privacy",), "keywords": r"minimum\s+necessary|minimum-necessary|least\s+necessary", "good": r"minimum\s+necessary", "cites": ("hipaa_minimum_necessary",), "severity": "medium", "analysis": "HIPAA requires reasonable efforts to limit PHI to the minimum necessary for the purpose, with exceptions such as treatment and disclosures to the individual."},
    {"key": "privacy_training", "topic": "workforce privacy training", "types": ("privacy",), "keywords": r"train(?:ing)?|workforce\s+education", "good": r"train|training", "cites": ("hipaa_training",), "severity": "medium", "analysis": "The Privacy Rule requires workforce training on PHI policies and procedures, with documented completion."},
    {"key": "privacy_safeguards", "topic": "privacy safeguards", "types": ("privacy",), "keywords": r"safeguard|administrative,\s+technical|physical\s+safeguards|confidentiality", "good": r"safeguard", "cites": ("hipaa_privacy_safeguards", "tx183_safeguards"), "severity": "high", "analysis": "Privacy safeguards must be administrative, technical, and physical, and must also protect against incidental disclosures."},
    {"key": "privacy_complaints", "topic": "complaint process", "types": ("privacy",), "keywords": r"complaint", "good": r"complaint", "cites": ("hipaa_complaints", "part2_complaints"), "severity": "medium", "analysis": "Individuals must have a process to complain to the covered entity, and Part 2 programs must also accept complaints."},
    {"key": "privacy_sanctions", "topic": "privacy sanctions", "types": ("privacy",), "keywords": r"sanction|discipline", "good": r"sanction|discipline", "cites": ("hipaa_privacy_sanctions", "hipaa_sanction"), "severity": "high", "analysis": "Both the Privacy Rule and Security Rule require appropriate sanctions for workforce noncompliance."},
    {"key": "privacy_authorization", "topic": "authorization and consent", "types": ("privacy",), "keywords": r"authorization|written\s+consent", "good": r"authorization", "cites": ("tx181_electronic_disclosure", "part2_consent_elements"), "severity": "high", "analysis": "Texas requires a separate authorization for each electronic disclosure of PHI unless an exception applies; Part 2 consent has additional required elements."},
    {"key": "privacy_individual_rights", "topic": "individual rights", "types": ("privacy",), "keywords": r"right\s+to\s+(?:access|amend|accounting|restrict)|accounting\s+of\s+disclosures|amendment|restriction", "good": r"accounting|amend|restrict|access", "cites": ("part2_accounting", "part2_restrictions", "hipaa_access_fee"), "severity": "medium", "analysis": "Individuals have access, amendment, accounting, restriction, and confidential-communication rights; the policy should state each process."},
    {"key": "privacy_ba", "topic": "business associate arrangements", "types": ("privacy",), "keywords": r"business\s+associate", "good": r"business\s+associate\s+(?:agreement|contract)|\bBAA\b", "cites": ("hipaa_ba_assurances",), "severity": "high", "analysis": "A covered entity may disclose PHI to a business associate only with satisfactory assurances documented in a written contract."},
    {"key": "privacy_breach", "topic": "breach handling", "types": ("privacy",), "keywords": r"breach", "good": r"breach", "cites": ("hipaa_breach_definition", "hipaa_breach_ba_60d"), "severity": "high", "analysis": "The privacy manual should define breaches, require risk assessment, and set the 60-day notification outer limit."},
    {"key": "privacy_retention", "topic": "six-year documentation retention", "types": ("privacy",), "keywords": r"six\s+years|6\s+years|retain|retention", "good": r"six\s+years|6\s+years", "bad": [(r"(?:destroy|dispose)[^.\n]{0,80}\b(?:1|2|3|4|5)\s*years?\b", "high", "conflict", "HIPAA documentation must be retained for six years from creation or last effective date.")], "cites": ("hipaa_documentation_6y",), "severity": "medium", "analysis": "HIPAA requires policies, procedures, and required documentation to be retained for six years, and Texas local-government schedules may require longer."},
    {"key": "privacy_part2_notice", "topic": "Part 2 patient notice and disclosure statement", "types": ("privacy", "baa"), "keywords": r"42\s+CFR\s+part\s+2|part\s+2\s+program|substance\s+use", "good": r"42\s+CFR\s+part\s+2|part\s+2", "cites": ("part2_patient_notice", "part2_disclosure_statement"), "severity": "medium", "needs_attorney": True, "analysis": "If the district is a Part 2 program, it must give patients a Part 2 notice and include the required disclosure statement with consent-based disclosures."},

    # Business associate agreement
    {"key": "baa_written", "topic": "written business associate contract", "types": ("baa",), "keywords": r"written\s+(?:contract|agreement)|contract", "good": r"written\s+(?:contract|agreement)", "cites": ("hipaa_ba_assurances", "hipaa_ba_comply"), "severity": "high", "analysis": "The BAA must be a written contract that binds the business associate to the Security Rule and its implementation specifications."},
    {"key": "baa_report", "topic": "business associate reporting", "types": ("baa",), "keywords": r"report|notify", "good": r"report[^.\n]{0,80}(?:breach|incident)|notify[^.\n]{0,80}(?:breach|incident)", "cites": ("hipaa_ba_report", "hipaa_ba_security_incident"), "severity": "high", "analysis": "A business associate must report uses or disclosures not permitted by the contract and any security incident, including breaches."},
    {"key": "baa_subcontract", "topic": "subcontractor flow-down", "types": ("baa",), "keywords": r"subcontractor", "good": r"subcontractor", "cites": ("hipaa_ba_subcontract",), "severity": "high", "analysis": "Subcontractors that handle PHI must be bound by the same restrictions through a downstream agreement."},
    {"key": "baa_return", "topic": "return or destruction at termination", "types": ("baa",), "keywords": r"return\s+or\s+destroy|return[^.\n]{0,40}destroy", "good": r"return\s+or\s+destroy|return[^.\n]{0,40}destroy", "cites": ("hipaa_ba_return_destroy",), "severity": "high", "analysis": "At termination, the business associate must return or destroy PHI, or extend protections if return or destruction is infeasible."},
    {"key": "baa_termination", "topic": "termination for material breach", "types": ("baa",), "keywords": r"terminat", "good": r"terminat", "cites": ("hipaa_ba_termination",), "severity": "medium", "analysis": "The covered entity must be able to terminate the contract if the business associate violates a material term."},
    {"key": "baa_government", "topic": "governmental-entity alternative", "types": ("baa",), "keywords": r"memorandum\s+of\s+understanding|\bMOU\b|governmental", "good": r"memorandum\s+of\s+understanding|\bMOU\b", "cites": ("hipaa_ba_government_mou",), "severity": "low", "analysis": "When both parties are governmental entities, an MOU or other law may satisfy the BAA objectives."},
    {"key": "baa_part2", "topic": "Part 2 qualified service organization or consent", "types": ("baa",), "keywords": r"42\s+CFR\s+part\s+2|part\s+2|qualified\s+service\s+organization|\bQSO\b", "good": r"42\s+CFR\s+part\s+2|qualified\s+service\s+organization|\bQSO\b", "cites": ("part2_disclosure_statement", "part2_consent_elements"), "severity": "high", "needs_attorney": True, "analysis": "Part 2 records need a qualified service organization agreement or a Part 2-compliant consent/disclosure statement, not only a HIPAA BAA."},
    {"key": "baa_breach", "topic": "breach notification by business associate", "types": ("baa",), "keywords": r"breach", "good": r"breach", "cites": ("hipaa_breach_ba_60d",), "severity": "high", "analysis": "A business associate must notify the covered entity of a breach without unreasonable delay and no later than 60 calendar days after discovery."},

    # Workforce sanctions
    {"key": "sanction_apply", "topic": "application of workforce sanctions", "types": ("sanctions",), "keywords": r"sanction|disciplin", "good": r"sanction|disciplin", "cites": ("hipaa_sanction", "hipaa_privacy_sanctions"), "severity": "high", "analysis": "The policy must require appropriate sanctions for workforce members who violate privacy or security policies."},
    {"key": "sanction_range", "topic": "range of sanctions", "types": ("sanctions",), "keywords": r"warning|suspension|termination|written\s+reprimand", "good": r"warning|suspension|termination|written\s+reprimand", "cites": ("hipaa_sanction",), "severity": "medium", "analysis": "A useful sanctions policy describes the range of consequences and how they are applied consistently."},
    {"key": "sanction_document", "topic": "documentation of sanctions", "types": ("sanctions",), "keywords": r"document|record", "good": r"document|record", "cites": ("hipaa_documentation_6y",), "severity": "medium", "analysis": "Sanction actions and supporting documentation should be retained under the six-year HIPAA documentation rule and personnel schedules."},
    {"key": "sanction_no_retaliation", "topic": "no retaliation for complaints", "types": ("sanctions",), "keywords": r"retaliat|intimidat", "good": r"may\s+not\s+retaliate|no\s+retaliation|prohibit[^.\n]{0,40}retaliat", "cites": ("part2_no_retaliation",), "severity": "high", "analysis": "A Part 2 program may not retaliate against a patient for exercising rights or filing a complaint."},
    {"key": "sanction_termination", "topic": "termination of access", "types": ("sanctions",), "keywords": r"terminat[^.\n]{0,80}access|access[^.\n]{0,80}terminat", "good": r"terminat[^.\n]{0,80}access|access[^.\n]{0,80}terminat", "cites": ("hipaa_termination",), "severity": "high", "analysis": "Termination procedures must cut off ePHI access when employment or another workforce arrangement ends."},

    # User identification and authentication
    {"key": "auth_unique", "topic": "unique user identification", "types": ("user_auth",), "keywords": r"unique\s+user|user\s+identification|unique\s+(?:name|identifier)", "good": r"unique\s+user|user\s+identification|unique\s+(?:name|identifier)", "cites": ("hipaa_unique_user",), "severity": "high", "analysis": "Each user must have a unique name or number so activity can be identified and tracked."},
    {"key": "auth_authentication", "topic": "person or entity authentication", "types": ("user_auth",), "keywords": r"authenticat|verify\s+identity", "good": r"authenticat|verify\s+identity", "cites": ("hipaa_authentication",), "severity": "high", "analysis": "The policy must require authentication of the person or entity seeking ePHI access."},
    {"key": "auth_password", "topic": "password management", "types": ("user_auth",), "keywords": r"password|passphrase|credential", "good": r"password|passphrase|credential", "cites": ("hipaa_password",), "severity": "high", "analysis": "Password management must cover creating, changing, and safeguarding passwords."},
    {"key": "auth_access", "topic": "access authorization", "types": ("user_auth",), "keywords": r"access\s+authorization|role-based|least\s+privilege|access\s+control", "good": r"access\s+authorization|role-based|least\s+privilege", "cites": ("hipaa_access_authorization",), "severity": "high", "analysis": "Access must be authorized and limited according to workforce role and the minimum necessary standard."},
    {"key": "auth_logoff", "topic": "automatic logoff", "types": ("user_auth",), "keywords": r"automatic\s+logoff|logoff|inactivity|session\s+timeout", "good": r"automatic\s+logoff|inactivity|session\s+timeout", "cites": ("hipaa_auto_logoff",), "severity": "medium", "analysis": "Addressable automatic logoff should be implemented or its non-use documented with an equivalent measure."},
    {"key": "auth_mfa", "topic": "multi-factor authentication (proposed)", "types": ("user_auth",), "keywords": r"multi-factor|\bMFA\b|two-factor", "good": r"multi-factor|\bMFA\b|two-factor", "cites": ("proposed_mfa",), "severity": "low", "status": "proposed", "report_if_missing": False, "needs_attorney": True, "analysis": "The current Security Rule does not mandate MFA; the 2025 NPRM proposes written authentication policies and MFA controls.", "recommended_action": "Treat MFA as a best practice and track the proposed rule; do not describe it as current law."},

    # Audit logging
    {"key": "audit_controls", "topic": "audit controls", "types": ("audit",), "keywords": r"audit\s+log|audit\s+trail|event\s+log|log\s+review|audit\s+controls", "good": r"audit\s+log|audit\s+trail|event\s+log|audit\s+controls", "cites": ("hipaa_audit_controls",), "severity": "high", "analysis": "The policy must implement hardware, software, or procedural mechanisms that record and examine activity in systems containing ePHI."},
    {"key": "audit_review", "topic": "information system activity review", "types": ("audit",), "keywords": r"review[^.\n]{0,80}log|log[^.\n]{0,80}review|activity\s+review", "good": r"review[^.\n]{0,80}log|log[^.\n]{0,80}review|activity\s+review", "cites": ("hipaa_activity_review",), "severity": "high", "analysis": "The policy must require regular review of information system activity, including audit logs, access reports, and incident tracking."},
    {"key": "audit_retention", "topic": "audit-record retention", "types": ("audit",), "keywords": r"retain|retention|preserv", "good": r"retain|retention|preserv", "cites": ("hipaa_documentation_6y",), "severity": "medium", "analysis": "Audit records that constitute required documentation should be retained for six years; local-government schedules may require longer."},
    {"key": "audit_alert", "topic": "real-time monitoring and alerting (proposed)", "types": ("audit",), "keywords": r"real-time|alert|monitor", "good": r"real-time|alert|monitor", "cites": ("proposed_audit_retention",), "severity": "low", "status": "proposed", "report_if_missing": False, "needs_attorney": True, "analysis": "The 2025 NPRM proposes written log-retention and review procedures, real-time monitoring, and periodic maintenance; it is not current law.", "recommended_action": "Keep current review procedures and separately track proposed enhancements."},

    # Workstations and devices
    {"key": "ws_use", "topic": "workstation use", "types": ("workstation",), "keywords": r"workstation", "good": r"workstation", "cites": ("hipaa_workstation_use",), "severity": "high", "analysis": "The policy must specify proper workstation functions, how they are performed, and the physical surroundings."},
    {"key": "ws_security", "topic": "workstation security", "types": ("workstation",), "keywords": r"workstation\s+security|locked|screen\s+lock|physical\s+access", "good": r"workstation\s+security|locked|screen\s+lock", "cites": ("hipaa_workstation_security", "hipaa_facility_access"), "severity": "high", "analysis": "Workstations that access ePHI need physical safeguards and restricted access to authorized users."},
    {"key": "ws_disposal", "topic": "device and media disposal", "types": ("workstation",), "keywords": r"dispos|sanitiz|destroy[^.\n]{0,40}media|wipe", "good": r"dispos|sanitiz|wipe", "cites": ("hipaa_disposal", "part2_destroy_records"), "severity": "high", "analysis": "The policy must address final disposition of ePHI and the hardware or media, including sanitizing before disposal."},
    {"key": "ws_reuse", "topic": "media re-use", "types": ("workstation",), "keywords": r"re-use|reuse|media", "good": r"re-use|reuse", "cites": ("hipaa_media_reuse",), "severity": "high", "analysis": "ePHI must be removed from electronic media before reuse."},
    {"key": "ws_accountability", "topic": "device and media accountability", "types": ("workstation",), "keywords": r"inventory|asset|accountab", "good": r"inventory|asset|accountab", "cites": ("hipaa_device_accountability",), "severity": "medium", "analysis": "Addressable accountability requires a record of hardware and media movements and responsible persons."},
    {"key": "ws_mobile", "topic": "portable devices and media", "types": ("workstation",), "keywords": r"laptop|mobile|tablet|smartphone|\bUSB\b|portable", "good": r"encrypt|lock|inventory|sanitiz", "cites": ("hipaa_workstation_security", "hipaa_disposal"), "severity": "high", "analysis": "Portable devices and media need inventory, encryption or equivalent controls, and sanitization before disposal."},

    # Breach notification
    {"key": "breach_definition", "topic": "breach definition", "types": ("breach",), "keywords": r"breach\s+means|compromise|unsecured", "good": r"breach\s+means|compromise", "cites": ("hipaa_breach_definition",), "severity": "high", "analysis": "The policy should use the HIPAA breach definition and its exceptions, not a narrower incident-only definition."},
    {"key": "breach_risk", "topic": "breach risk assessment", "types": ("breach",), "keywords": r"risk\s+assessment|four\s+factors|low\s+probability", "good": r"risk\s+assessment|four\s+factors|low\s+probability", "cites": ("hipaa_breach_risk_factors",), "severity": "high", "analysis": "The policy must document the four-factor risk assessment used to rebut the breach presumption."},
    {"key": "breach_deadline", "topic": "breach notification deadline", "types": ("breach",), "keywords": r"60\s*(?:calendar\s+)?days|sixty\s+days|notif", "good": r"\b(?:30|45|60)\s*(?:calendar\s+)?days?\b", "bad": [(r"(?:(?:90|120|180|365)\s*(?:calendar\s+)?days?[^.\n]{0,80}(?:breach|notif)|(?:breach|notif)[^.\n]{0,80}(?:90|120|180|365)\s*(?:calendar\s+)?days?)", "high", "conflict", "The stated breach-notification period exceeds the 60-calendar-day outer limit.")], "cites": ("hipaa_breach_ba_60d",), "severity": "high", "analysis": "Business associate notification is due without unreasonable delay and no later than 60 calendar days after discovery; individual notice follows the same outer limit."},
    {"key": "breach_law_enforcement", "topic": "law enforcement delay", "types": ("breach",), "keywords": r"law\s+enforcement[^.\n]{0,80}delay|delay[^.\n]{0,80}law\s+enforcement", "good": r"30\s+days|written\s+statement", "bad": [(r"(?:law\s+enforcement)[^.\n]{0,80}\b(?:60|90)\s+days?\b", "medium", "conflict", "An oral law-enforcement delay is limited to 30 days unless a written statement extends it.")], "cites": ("hipaa_law_enforcement_delay",), "severity": "medium", "analysis": "The policy should document oral delay requests and cap them at 30 days, with a written statement for longer delays."},
    {"key": "breach_ba_report", "topic": "business associate breach reporting", "types": ("breach",), "keywords": r"business\s+associate[^.\n]{0,80}(?:report|notif)|report[^.\n]{0,80}business\s+associate", "good": r"business\s+associate[^.\n]{0,80}(?:report|notif)|report[^.\n]{0,80}business\s+associate", "cites": ("hipaa_ba_report", "hipaa_ba_security_incident"), "severity": "high", "analysis": "Business associates must report breaches and security incidents to the covered entity."},
    {"key": "breach_part2", "topic": "Part 2 breach notification", "types": ("breach",), "keywords": r"part\s+2|substance\s+use", "good": r"part\s+2|substance\s+use", "cites": ("part2_breach_notification",), "severity": "medium", "needs_attorney": True, "analysis": "Part 2 breaches of unsecured records follow the HIPAA breach notification provisions in the same manner as covered entities."},

    # Security incident response
    {"key": "incident_identify", "topic": "identify and respond to incidents", "types": ("incident",), "keywords": r"identify[^.\n]{0,80}incident|respond[^.\n]{0,80}incident", "good": r"identify[^.\n]{0,80}incident|respond[^.\n]{0,80}incident", "cites": ("hipaa_incident_response",), "severity": "high", "analysis": "The policy must identify and respond to suspected or known security incidents."},
    {"key": "incident_mitigate", "topic": "mitigation", "types": ("incident",), "keywords": r"mitigat", "good": r"mitigat", "cites": ("hipaa_incident_response",), "severity": "high", "analysis": "The policy must require mitigation of harmful effects to the extent practicable."},
    {"key": "incident_document", "topic": "incident documentation", "types": ("incident",), "keywords": r"document[^.\n]{0,80}incident|incident\s+log|tracking", "good": r"document[^.\n]{0,80}incident|incident\s+log|tracking", "cites": ("hipaa_incident_response",), "severity": "high", "analysis": "Security incidents and their outcomes must be documented."},
    {"key": "incident_ba", "topic": "business associate incident reporting", "types": ("incident",), "keywords": r"business\s+associate", "good": r"business\s+associate", "cites": ("hipaa_ba_security_incident",), "severity": "high", "analysis": "Business associate agreements must require the business associate to report security incidents."},
    {"key": "incident_breach_handoff", "topic": "breach assessment handoff", "types": ("incident",), "keywords": r"breach", "good": r"breach", "cites": ("hipaa_breach_definition",), "severity": "medium", "analysis": "The incident response policy should define when an incident is assessed as a breach and handed to the breach-notification process."},

    # Data backup
    {"key": "backup_plan", "topic": "data backup plan", "types": ("backup",), "keywords": r"backup", "good": r"backup", "cites": ("hipaa_backup",), "severity": "high", "analysis": "The contingency plan must include procedures to create and maintain retrievable exact copies of ePHI."},
    {"key": "backup_restore", "topic": "restoration and disaster recovery", "types": ("backup",), "keywords": r"restore|recovery", "good": r"restore|recovery", "cites": ("hipaa_disaster_recovery",), "severity": "high", "analysis": "The disaster recovery component must restore lost data."},
    {"key": "backup_emergency", "topic": "emergency mode operation", "types": ("backup",), "keywords": r"emergency\s+mode|continuity", "good": r"emergency\s+mode|continuity", "cites": ("hipaa_emergency_mode",), "severity": "high", "analysis": "The emergency mode operation plan must continue critical business processes while protecting ePHI security."},
    {"key": "backup_test", "topic": "backup testing", "types": ("backup",), "keywords": r"test|restore\s+test|verify", "good": r"test|verify", "cites": ("hipaa_contingency_testing",), "severity": "high", "analysis": "Contingency plans must be periodically tested and revised; testing failure is a common audit finding."},
    {"key": "backup_criticality", "topic": "applications and data criticality", "types": ("backup",), "keywords": r"criticality|critical\s+application", "good": r"criticality|critical\s+application", "cites": ("hipaa_criticality",), "severity": "medium", "analysis": "A criticality analysis supports backup priorities and recovery time objectives."},
    {"key": "backup_retention", "topic": "backup retention", "types": ("backup",), "keywords": r"retain|retention|destroy", "good": r"retain|retention", "cites": ("tslac_hr_no_disposal", "lg201_retention_def"), "severity": "high", "analysis": "Backups containing local-government records must remain available for the applicable retention period and any litigation hold."},
    {"key": "backup_48h", "topic": "48-hour backup freshness (proposed)", "types": ("backup",), "keywords": r"48\s+hours|daily|weekly", "good": r"48\s+hours|daily", "cites": ("proposed_backup_48h",), "severity": "low", "status": "proposed", "report_if_missing": False, "needs_attorney": True, "analysis": "The 2025 NPRM proposes backups no more than 48 hours old plus monitoring, recording, and monthly restore tests; this is not current law.", "recommended_action": "Keep current backup procedures and track the proposed 48-hour standard."},

    # Contingency planning
    {"key": "cont_plan", "topic": "contingency plan", "types": ("contingency",), "keywords": r"contingency|disaster\s+recovery|business\s+continuity|emergency\s+mode", "good": r"contingency|disaster\s+recovery|business\s+continuity|emergency\s+mode", "cites": ("hipaa_disaster_recovery", "hipaa_emergency_mode"), "severity": "high", "analysis": "The policy must include a contingency plan for emergencies that damage or adversely affect systems containing ePHI."},
    {"key": "cont_criticality", "topic": "criticality analysis", "types": ("contingency",), "keywords": r"criticality|critical\s+application", "good": r"criticality|critical\s+application", "cites": ("hipaa_criticality",), "severity": "medium", "analysis": "The plan should assess the relative criticality of applications and data."},
    {"key": "cont_test", "topic": "testing and revision", "types": ("contingency",), "keywords": r"test|exercise|drill", "good": r"test|exercise|drill", "cites": ("hipaa_contingency_testing",), "severity": "high", "analysis": "The plan must be periodically tested and revised."},
    {"key": "cont_emergency", "topic": "emergency mode operations", "types": ("contingency",), "keywords": r"emergency\s+mode|continuity\s+of\s+operations", "good": r"emergency\s+mode|continuity\s+of\s+operations", "cites": ("hipaa_emergency_mode",), "severity": "high", "analysis": "The plan must enable continuation of critical business processes in emergency mode."},
    {"key": "cont_essential_records", "topic": "essential records", "types": ("contingency",), "keywords": r"essential\s+records|vital records|records\s+recovery", "good": r"essential\s+records|vital records|records\s+recovery", "cites": ("lg201_essential_record", "tx281_records"), "severity": "high", "analysis": "The plan should identify essential records needed to resume operations and recreate legal and financial status."},
    {"key": "cont_retention", "topic": "contingency-plan retention", "types": ("contingency",), "keywords": r"retain|retention|schedule", "good": r"retain|retention|schedule", "cites": ("tslac_gr_disaster_plans",), "severity": "medium", "analysis": "Disaster preparedness and continuity plans are retained under Local Schedule GR as long as administratively valuable."},
    {"key": "cont_proposed", "topic": "annual contingency testing (proposed)", "types": ("contingency",), "keywords": r"12\s+months|annual", "good": r"12\s+months|annual", "cites": ("proposed_contingency_test",), "severity": "low", "status": "proposed", "report_if_missing": False, "needs_attorney": True, "analysis": "The 2025 NPRM proposes annual review and testing of contingency plans, with documented results; this is proposed only.", "recommended_action": "Adopt annual testing as best practice but label it proposed if the policy cites it."},

    # Patient access and retention/destruction
    {"key": "access_process", "topic": "patient access process", "types": ("access_retention",), "keywords": r"right\s+of\s+access|patient\s+access|request[^.\n]{0,80}records|inspect|copy", "good": r"right\s+of\s+access|patient\s+access|inspect|copy", "cites": ("hipaa_access_fee", "part2_patient_access"), "severity": "high", "analysis": "The policy must explain how individuals request access, how copies are provided, and how Part 2 records are handled."},
    {"key": "access_fee", "topic": "access fees", "types": ("access_retention",), "keywords": r"fee|cost|charge", "good": r"cost-based|reasonable[^.\n]{0,40}fee", "cites": ("hipaa_access_fee",), "severity": "high", "analysis": "Fees are limited to reasonable, cost-based copying, supplies, postage, and preparation of an agreed summary."},
    {"key": "access_denial", "topic": "denial of access", "types": ("access_retention",), "keywords": r"deny|denial|refus", "good": r"basis[^.\n]{0,40}denial|plain\s+language", "cites": ("hipaa_access_denial",), "severity": "medium", "analysis": "A denial must be timely, written, in plain language, and state the basis and review rights."},
    {"key": "retention_10y", "topic": "medical-record retention", "types": ("access_retention",), "keywords": r"retain|retention|destroy|destruction", "good": r"10\s+years|ten\s+years|21\s+st\s+birthday|21st\s+birthday", "bad": [(r"(?:destroy|destruction|dispose|disposal)[^.\n]{0,80}\b(?:3|5|7)\s*years?\b", "high", "conflict", "Adult hospital records must be kept 10 years past the last service date or the patient's 21st birthday, whichever is later.")], "cites": ("tslac_hr_patient_10y", "cms_hospital_retention", "tmb_retention_7y"), "severity": "high", "analysis": "TSLAC HR requires 10 years for hospital patient records; CMS sets a 5-year floor and the TMB sets a 7-year floor, but Texas's longer period controls.", "recommended_action": "Set retention to the longest applicable period and add a litigation hold."},
    {"key": "retention_minor", "topic": "retention of minor patient records", "types": ("access_retention",), "keywords": r"minor|18\s+years|21", "good": r"21", "cites": ("tmb_retention_minor", "tslac_hr_patient_10y"), "severity": "high", "analysis": "Records for minors must generally be kept until age 21 or seven years after last treatment, whichever is longer; TSLAC HR also uses the 21st birthday."},
    {"key": "retention_litigation", "topic": "litigation hold", "types": ("access_retention",), "keywords": r"litigation|legal\s+hold", "good": r"litigation|legal\s+hold", "cites": ("tslac_hr_litigation", "tslac_hr_litigation_hold"), "severity": "high", "analysis": "Records involved in litigation, audit, or a public information request may not be destroyed until the matter is resolved."},
    {"key": "retention_no_early", "topic": "no destruction before retention expires", "types": ("access_retention",), "keywords": r"destroy|destruction|dispose", "good": r"after[^.\n]{0,40}retention|retention\s+period", "cites": ("tslac_hr_no_disposal",), "severity": "high", "analysis": "No local government record may be disposed of before its schedule retention period expires."},
    {"key": "retention_schedule", "topic": "records control schedule", "types": ("access_retention",), "keywords": r"records\s+control\s+schedule|retention\s+schedule|TSLAC", "good": r"records\s+control\s+schedule|retention\s+schedule|TSLAC", "cites": ("lg203_schedule", "lg203_min_retention"), "severity": "high", "analysis": "A local government must maintain a records control schedule with retention periods no shorter than state or federal requirements."},
    {"key": "retention_electronic", "topic": "electronic records", "types": ("access_retention",), "keywords": r"electronic|EHR|digital", "good": r"electronic|EHR", "cites": ("lg205_electronic", "tx183_access_limit"), "severity": "medium", "analysis": "Electronic records must remain accessible for the full retention period, and EHR access must be limited to authorized individuals."},
    {"key": "retention_transfer", "topic": "patient transfer records", "types": ("access_retention",), "keywords": r"transfer", "good": r"transfer", "cites": ("tslac_hr_transfer",), "severity": "medium", "analysis": "Transfer memoranda are retained by both hospitals for five years and filed separately from the medical record."},
    {"key": "retention_content", "topic": "medical-record content", "types": ("access_retention",), "keywords": r"complete|legible|authenticated", "good": r"complete|legible|authenticated", "cites": ("tmb_record_content", "cms_hospital_authentication"), "severity": "medium", "analysis": "Medical record entries must be complete, contemporaneous, legible, dated, timed, and authenticated."},
    {"key": "retention_part2", "topic": "Part 2 access and destruction", "types": ("access_retention",), "keywords": r"part\s+2|substance\s+use", "good": r"part\s+2|substance\s+use", "cites": ("part2_patient_access", "part2_accounting"), "severity": "medium", "needs_attorney": True, "analysis": "Part 2 records have separate access, consent, accounting, and destruction rules that must be integrated with the medical-records policy."},
]


APPLICABLE_RULES = [
    {"law": "HIPAA Privacy Rule (45 CFR Part 164, Subpart E)", "layer": "federal", "applies": "yes", "status": "in_force", "why": "The district is a HIPAA covered entity when it transmits health information electronically in covered transactions, and its privacy manual must implement Subpart E.", "cites": ("hipaa_minimum_necessary", "hipaa_privacy_safeguards")},
    {"law": "HIPAA Security Rule (45 CFR Part 164, Subpart C)", "layer": "federal", "applies": "yes", "status": "in_force", "why": "Covered entities and business associates must protect electronic PHI with administrative, physical, and technical safeguards.", "cites": ("hipaa_security_general", "hipaa_audit_controls")},
    {"law": "HIPAA Breach Notification Rule (45 CFR Part 164, Subpart D)", "layer": "federal", "applies": "yes", "status": "in_force", "why": "A covered entity must notify affected individuals and the Secretary after a breach of unsecured PHI, and business associates must report breaches to the covered entity.", "cites": ("hipaa_breach_ba_60d", "hipaa_breach_definition")},
    {"law": "42 CFR Part 2 (SUD patient records)", "layer": "federal", "applies": "unclear", "status": "in_force", "why": "Part 2 applies only if the district operates a federally assisted program that holds substance use disorder records; the policy must say whether it does.", "cites": ("part2_general", "part2_security_policies")},
    {"law": "Tex. Health & Safety Code ch. 181 (medical records privacy)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force", "why": "Chapter 181 defines covered entity broadly enough to include a governmental unit and health care provider that handles PHI.", "cites": ("tx181_covered_entity", "tx181_governmental_unit")},
    {"law": "Tex. Health & Safety Code ch. 183 (electronic health records)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force", "why": "Chapter 183 applies to covered entities under Chapter 181 and regulates EHR storage, access, safeguards, and AI use.", "cites": ("tx183_us_storage", "tx183_safeguards")},
    {"law": "Tex. Health & Safety Code ch. 611 (mental health records)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force", "why": "Mental health records, including records of alcohol or drug addiction, are confidential under Chapter 611.", "cites": ("tx611_confidentiality", "tx611_disclosure")},
    {"law": "Texas Public Information Act (Tex. Gov't Code ch. 552)", "layer": "texas_local_government", "applies": "yes", "status": "in_force", "why": "A hospital district is a governmental body subject to the Public Information Act, with specific safety-related exceptions.", "cites": ("tx552_hospital_district", "tx552_safety")},
    {"law": "Local Government Records Act (Tex. Loc. Gov't Code chs. 201, 203, 205)", "layer": "texas_local_government", "applies": "yes", "status": "in_force", "why": "A hospital district is a local government whose records are governed by the Local Government Records Act and TSLAC schedules.", "cites": ("lg201_local_gov_def", "lg201_record_def")},
    {"law": "TSLAC Local Schedule HR (public health and hospital records)", "layer": "texas_local_government", "applies": "yes", "status": "in_force", "why": "Local Schedule HR sets mandatory minimum retention for public hospital and hospital district medical records.", "cites": ("tslac_hr_patient_10y", "tslac_hr_no_disposal")},
    {"law": "TSLAC Local Schedule GR (records common to all local governments)", "layer": "texas_local_government", "applies": "yes", "status": "in_force", "why": "Local Schedule GR covers records common to all local governments, including policy documentation, contracts, and disaster plans.", "cites": ("tslac_gr_policy_docs", "tslac_gr_disaster_plans")},
    {"law": "Texas Responsible AI Governance Act (TRAIGA; Tex. Bus. & Com. Code ch. 552)", "layer": "texas_privacy_ai", "applies": "unclear", "status": "in_force", "why": "TRAIGA's governmental-entity definition excludes hospital districts, but deployer/developer and health-care disclosure duties may still apply.", "cites": ("traiga_gov_entity", "traiga_hospital_exclusion")},
    {"law": "Tex. Gov't Code ch. 2054 (information resources; AI provisions)", "layer": "texas_privacy_ai", "applies": "unclear", "status": "in_force", "why": "A hospital district is an eligible DIR customer, but the AI review and training duties depend on provisions not included in the retrieved excerpt.", "cites": ("tx2054_hospital_customer",)},
    {"law": "Tex. Health & Safety Code ch. 281 (hospital districts, 190,000+ counties)", "layer": "enabling_act", "applies": "unclear", "status": "in_force", "why": "Chapter 281 applies only in counties with at least 190,000 inhabitants; the district's county population is not in the document.", "cites": ("tx281_population",)},
    {"law": "Tex. Health & Safety Code ch. 282 (hospital districts, 75,000 or fewer)", "layer": "enabling_act", "applies": "unclear", "status": "in_force", "why": "Chapter 282 applies only in counties with 75,000 or fewer inhabitants and sufficient assessed valuation; applicability cannot be determined from the policy.", "cites": ("tx282_population",)},
    {"law": "Tex. Health & Safety Code ch. 285 (special hospital-district provisions)", "layer": "enabling_act", "applies": "yes", "status": "in_force", "why": "Chapter 285 provides hospital districts with contracting and collaboration authority and population-specific provisions.", "cites": ("tx285_contracts",)},
    {"law": "Texas Open Meetings Act / closed meetings for medical-committee records", "layer": "texas_local_government", "applies": "yes", "status": "in_force", "why": "Hospital district governing-body meetings are subject to the Open Meetings Act, and medical committee records may be received in closed session.", "cites": ("tx161_closed_meeting",)},
    {"law": "Tex. Health & Safety Code ch. 161 (medical committee confidentiality)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force", "why": "Medical committee, peer review, and compliance officer records provided to a hospital district governing body are confidential and excepted from the PIA.", "cites": ("tx161_records_confidential", "tx161_medical_committee")},
    {"law": "Tex. Health & Safety Code ch. 81 (communicable disease confidentiality)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force", "why": "Reports and information about communicable disease cases received by the district are confidential and not public information.", "cites": ("tx81_confidential", "tx81_not_pi")},
    {"law": "Tex. Health & Safety Code ch. 182 (electronic exchange of health information)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force", "why": "The Texas Health Services Authority promotes voluntary secure electronic exchange, and exchange policies must still comply with privacy laws.", "cites": ("tx182_purpose",)},
]


ATTORNEY_REVIEW_DEFS = [
    {"issue": "Whether 42 CFR Part 2 applies to the district's SUD program", "why": "Part 2 applies only to federally assisted SUD programs; if it applies, HIPAA alone is not enough and consent, QSO, breach, and destruction rules differ.", "cites": ("part2_general", "part2_security_policies")},
    {"issue": "TRAIGA's treatment of hospital districts", "why": "TRAIGA excludes hospital districts from its governmental-entity definition, but deployer/developer and health-care disclosure duties may still reach the district's AI use.", "cites": ("traiga_gov_entity", "traiga_hospital_exclusion")},
    {"issue": "Status of the 2024 HIPAA reproductive-health privacy rule", "why": "The rule was vacated nationwide except for NPP changes for Part 2 records; do not treat the eCFR text as current law without checking the court's order.", "cites": ("repro_vacated_standard",)},
    {"issue": "Which hospital-district enabling act and population-based chapter applies", "why": "Chapters 281 and 282 turn on county population and assessed valuation, and the district's special enabling act is not in the corpus.", "cites": ("tx281_population", "tx282_population")},
    {"issue": "AI use in diagnosis and treatment", "why": "HSC 183.005 permits AI diagnostic use only with practitioner review and patient disclosure, and TRAIGA or TDI guidance may add duties.", "cites": ("tx183_ai_use", "tx183_ai_disclosure", "traiga_hospital_exclusion")},
    {"issue": "Medical-record retention conflicts", "why": "TSLAC HR (10 years), the TMB rule (7 years), and the CMS conditions (5 years) overlap; the longest applicable period and litigation holds control.", "cites": ("tslac_hr_patient_10y", "tmb_retention_7y", "cms_hospital_retention")},
    {"issue": "Public Information Act versus medical-committee confidentiality", "why": "The PI Act exceptions and medical-committee confidentiality interact, so counsel should review any release of committee or compliance records.", "cites": ("tx552_hospital_district", "tx161_medical_committee")},
    {"issue": "Proposed HIPAA Security Rule enhancements", "why": "MFA, expanded audit-log procedures, and 48-hour backups are proposed only in the 2025 NPRM, not current law.", "cites": ("proposed_mfa", "proposed_audit_retention", "proposed_backup_48h")},
]


def truncate_words(s, limit=40):
    matches = list(re.finditer(r"\S+", s))
    if not matches:
        return ""
    if len(matches) <= limit:
        return s.strip()
    return s[: matches[limit - 1].end()].strip()


def clip_words(s, limit=120):
    words = s.split()
    if len(words) <= limit:
        return " ".join(words)
    return " ".join(words[:limit])


def first_nonempty_line_quote(text):
    for line in text.splitlines():
        if line.strip():
            return truncate_words(line.strip(), 40)
    return ""


def quote_for_match(text, match, limit=40):
    if match is None:
        return ""
    start = match.start()
    end = text.find("\n", start)
    if end == -1:
        end = len(text)
    segment = text[start:end]
    if not segment.strip():
        segment = text[start : match.end()]
    return truncate_words(segment.strip(), limit)


def quote_for_types(text, type_ids, detected):
    matches = [detected[t] for t in type_ids if t in detected]
    if matches:
        return quote_for_match(text, min(matches, key=lambda m: m.start()))
    return first_nonempty_line_quote(text)


def find_first(text, pattern):
    if not pattern:
        return None
    return re.search(pattern, text, re.I | re.M)


def detect_types(text):
    found = {}
    for td in TYPE_DEFS:
        for pattern in td["patterns"]:
            match = re.search(pattern, text, re.I | re.M)
            if match:
                found[td["id"]] = match
                break
    return found


def build_summary(detected, text):
    if not text.strip():
        return "The document is empty. No policy type could be detected and no type-specific requirement was applied. The output reports only general applicability notes."
    names = [TYPES[t]["name"] for t in detected]
    if names:
        return "The document appears to be " + ", ".join(names) + ". The checker applied requirements for those policy types across HIPAA, 42 CFR Part 2 where relevant, and Texas privacy, AI, hospital-district, and records law. Findings include both gaps or conflicts and practices that are consistent with the cited authorities."
    return "The document does not match any of the eleven recognized policy types. The checker reports general applicability notes and does not apply type-specific requirements. Confirm the policy type or provide the complete policy."


def build_entity_analysis():
    return "The entity is a Texas hospital district, a political subdivision and local government that operates a critical access hospital and rural health clinic. It is a HIPAA covered entity when it transmits health information electronically in covered transactions, and it is a covered entity under Texas Health & Safety Code ch. 181; 42 CFR Part 2 applies only if it operates a federally assisted substance use disorder program. Texas hospital-district statutes apply according to county population and the district's enabling act, while TRAIGA's governmental-entity definition expressly excludes hospital districts even though other AI duties may apply. Its records are also subject to the Public Information Act, Open Meetings Act, Local Government Records Act, and TSLAC schedules."


def build_applicable_rules():
    out = []
    for definition in APPLICABLE_RULES:
        citation_key = next((k for k in definition["cites"] if k in CITATIONS), None)
        if citation_key is None:
            continue
        out.append({
            "law": definition["law"],
            "layer": definition["layer"],
            "applies": definition["applies"],
            "status": definition["status"],
            "why": definition["why"],
            "citation": CITATIONS[citation_key],
        })
    return out


def build_findings(text, detected):
    findings = []

    if not detected:
        if text.strip():
            findings.append({
                "id": "F1",
                "topic": "policy type not recognized",
                "plan_quote": first_nonempty_line_quote(text),
                "category": "applicability_question",
                "severity": "low",
                "analysis": "The document does not match any of the eleven recognized policy types, so the checker did not apply type-specific requirements. It may be an incomplete policy, a different policy, or a document that needs a clearer title and headings.",
                "federal_citations": [],
                "texas_citations": [],
                "recommended_action": "Confirm the policy type and provide the complete policy with its title and headings.",
                "needs_attorney": False,
            })
        else:
            findings.append({
                "id": "F1",
                "topic": "empty document",
                "plan_quote": "",
                "category": "applicability_question",
                "severity": "low",
                "analysis": "The input file is empty, so no policy type or practice could be reviewed. The general applicability notes still describe the laws that can apply to the district.",
                "federal_citations": [],
                "texas_citations": [],
                "recommended_action": "Provide the policy document to be reviewed.",
                "needs_attorney": False,
            })
        return findings

    for rule in RULES:
        applicable_types = set(rule["types"]) & set(detected)
        if not applicable_types:
            continue

        status = rule.get("status", "in_force")
        report_if_missing = rule.get("report_if_missing", True)
        keyword_match = find_first(text, rule.get("keywords"))
        good_match = find_first(text, rule.get("good"))

        bad = None
        for bad_pattern, bad_severity, bad_category, bad_extra in rule.get("bad", []):
            match = find_first(text, bad_pattern)
            if match:
                bad = (match, bad_severity, bad_category, bad_extra)
                break

        if bad is not None:
            match, severity, category, extra = bad
            plan_quote = quote_for_match(text, match)
            analysis = clip_words(extra + " " + rule.get("analysis", ""), 120)
            recommended = rule.get("recommended_action", "Correct the stated value to the legal limit and document the legal basis.")
            needs_attorney = True
        elif good_match is not None:
            plan_quote = quote_for_match(text, good_match)
            category = "consistent" if status == "in_force" else "overlap"
            severity = "none" if status == "in_force" else "low"
            analysis = clip_words(f"The policy addresses {rule['topic']}. " + rule.get("analysis", ""), 120)
            recommended = rule.get("recommended_action", "Maintain the practice and review it annually or after a legal change.")
            needs_attorney = status != "in_force"
        elif keyword_match is not None and report_if_missing:
            plan_quote = quote_for_match(text, keyword_match)
            category = "gap"
            severity = rule.get("severity", "medium")
            analysis = clip_words(f"The policy mentions {rule['topic']} but does not state the required element. " + rule.get("analysis", ""), 120)
            recommended = rule.get("recommended_action", "Add the missing element, assign an owner, and review it at least annually.")
            needs_attorney = rule.get("needs_attorney", False)
        elif report_if_missing:
            plan_quote = quote_for_types(text, applicable_types, detected)
            category = "gap"
            severity = rule.get("severity", "medium")
            analysis = clip_words(f"The policy does not appear to address {rule['topic']}. " + rule.get("analysis", ""), 120)
            recommended = rule.get("recommended_action", "Add the missing element, assign an owner, and review it at least annually.")
            needs_attorney = rule.get("needs_attorney", False)
        else:
            continue

        if status == "proposed":
            analysis = clip_words("PROPOSED ONLY (not current law). " + analysis, 120)
            needs_attorney = True
        elif status == "final_not_yet_effective":
            analysis = clip_words("FINAL RULE NOT YET EFFECTIVE. " + analysis, 120)
            needs_attorney = True

        if not plan_quote and text.strip():
            plan_quote = first_nonempty_line_quote(text)

        cites = [CITATIONS[k] for k in rule.get("cites", []) if k in CITATIONS]
        federal = [c for c in cites if c["source_id"].startswith("L1-")]
        texas = [c for c in cites if not c["source_id"].startswith("L1-")]

        findings.append({
            "id": "",
            "topic": rule["topic"],
            "plan_quote": plan_quote,
            "category": category,
            "severity": severity,
            "analysis": analysis,
            "federal_citations": federal,
            "texas_citations": texas,
            "recommended_action": recommended,
            "needs_attorney": bool(needs_attorney),
        })

    for i, finding in enumerate(findings, 1):
        finding["id"] = f"F{i}"
    return findings


def build_attorney_review():
    out = []
    for item in ATTORNEY_REVIEW_DEFS:
        citations = [C[k] for k in item["cites"] if k in C]
        if citations:
            out.append({"issue": item["issue"], "why": item["why"], "citations": citations})
    return out


def build_not_in_corpus(detected, text):
    items = [
        "The district's specific enabling act and county population, so applicability of Health & Safety Code Chapters 281, 282, 285, or 286 cannot be finally determined.",
        "Full text of the Texas Open Meetings Act (Gov't Code ch. 551) and Public Information Act procedures (ch. 552) beyond the hospital-district safety exception.",
        "Texas breach-notification statute text (Bus. & Com. Code ch. 521) is not in the retrieved excerpts.",
        "The 2026 HIPAA coordinated-care final rule is final but not yet effective (effective 2027-01-19; compliance 2027-07-19), and its text is not in the retrieved eCFR excerpts.",
        "Whether the district's substance use disorder program is a 'part 2 program' and whether particular records are Part 2 records.",
        "The full text of the district's TSLAC-approved records control schedule and any local retention periods longer than the state minimums.",
    ]
    if text.strip() and not detected:
        items.append("The document does not identify itself as one of the eleven policy types, so type-specific requirements were not applied.")
    return items


def build_output(text):
    detected = detect_types(text)
    out = {
        "document_summary": build_summary(detected, text),
        "entity_type_analysis": build_entity_analysis(),
        "applicable_rules": build_applicable_rules(),
        "findings": build_findings(text, detected),
        "attorney_review": build_attorney_review(),
        "not_in_corpus": build_not_in_corpus(detected, text),
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
    }
    return json.dumps(out, indent=2, ensure_ascii=False)


def main():
    if len(sys.argv) != 2:
        print("Usage: python3 checker.py POLICY.md", file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError as exc:
        print(f"Unable to read input: {exc}", file=sys.stderr)
        return 2
    print(build_output(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
