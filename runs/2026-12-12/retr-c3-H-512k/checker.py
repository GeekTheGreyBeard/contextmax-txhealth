import json
import re
import sys

SOURCE_IDS = [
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

VALID_SOURCE_IDS = set(SOURCE_IDS)


def C(source_id, section, quote):
    return {"source_id": source_id, "section": section, "quote": quote}


CITATIONS = {
    "hipaa_risk": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(A)", "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate."),
    "hipaa_risk_mgmt": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(B)", "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a)."),
    "hipaa_isar": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(D)", "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports."),
    "hipaa_sanction_security": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(C)", "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate."),
    "hipaa_termination": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(3)(ii)(C)", "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends"),
    "hipaa_incident_response": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(ii)", "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes."),
    "hipaa_backup": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(A)", "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information."),
    "hipaa_disaster_recovery": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(B)", "Establish (and implement as needed) procedures to restore any loss of data."),
    "hipaa_emergency_mode": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(C)", "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode."),
    "hipaa_testing_contingency": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(D)", "Implement procedures for periodic testing and revision of contingency plans."),
    "hipaa_workstation_use": C("L1-fed-ecfr-45cfr164", "45 CFR 164.310(b)", "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed"),
    "hipaa_workstation_security": C("L1-fed-ecfr-45cfr164", "45 CFR 164.310(c)", "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users."),
    "hipaa_facility_access": C("L1-fed-ecfr-45cfr164", "45 CFR 164.310(a)(1)", "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed."),
    "hipaa_device_media": C("L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(1)", "Implement policies and procedures that govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility."),
    "hipaa_disposal": C("L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(i)", "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored."),
    "hipaa_media_reuse": C("L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(ii)", "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use."),
    "hipaa_access_control": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(1)", "Implement technical policies and procedures for electronic information systems that maintain electronic protected health information to allow access only to those persons or software programs that have been granted access rights"),
    "hipaa_unique_user": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(i)", "Assign a unique name and/or number for identifying and tracking user identity."),
    "hipaa_emergency_access": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(ii)", "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency."),
    "hipaa_logoff": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iii)", "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity."),
    "hipaa_encryption_at_rest": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iv)", "Implement a mechanism to encrypt and decrypt electronic protected health information."),
    "hipaa_audit": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(b)", "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information."),
    "hipaa_authn": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(d)", "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed."),
    "hipaa_transmission": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(e)(1)", "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network."),
    "hipaa_encryption_transmission": C("L1-fed-ecfr-45cfr164", "45 CFR 164.312(e)(2)(ii)", "Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate."),
    "hipaa_doc_written": C("L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(1)(i)", "Maintain the policies and procedures implemented to comply with this subpart in written (which may be electronic) form"),
    "hipaa_doc_6y": C("L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(i)", "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later."),
    "hipaa_doc_update": C("L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(iii)", "Review documentation periodically, and update as needed, in response to environmental or operational changes affecting the security of the electronic protected health information."),
    "hipaa_breach_60": C("L1-fed-ecfr-45cfr164", "45 CFR 164.404(b)", "Except as provided in § 164.412, a covered entity shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "hipaa_breach_content": C("L1-fed-ecfr-45cfr164", "45 CFR 164.404(c)(1)(A)", "A brief description of what happened, including the date of the breach and the date of the discovery of the breach, if known"),
    "hipaa_breach_media": C("L1-fed-ecfr-45cfr164", "45 CFR 164.406(a)", "involving more than 500 residents of a State or jurisdiction, a covered entity shall, following the discovery of the breach as provided in § 164.404(a)(2), notify prominent media outlets"),
    "hipaa_breach_secretary": C("L1-fed-ecfr-45cfr164", "45 CFR 164.408(c)", "not later than 60 days after the end of each calendar year, provide the notification required by paragraph (a) of this section for breaches discovered during the preceding calendar year"),
    "hipaa_breach_risk": C("L1-fr-final-2013-01073-hipaa-omnibus-rule", "45 CFR 164.402 (definition of breach) (2013 Omnibus Rule discussion)", "an impermissible use or disclosure of protected health information is presumed to be a breach unless the covered entity or business associate, as applicable, demonstrates that there is a low probability that the protected health information has been compromised"),
    "hipaa_ba_breach_60": C("L1-fed-ecfr-45cfr164", "45 CFR 164.410(b)", "Except as provided in § 164.412, a business associate shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."),
    "hipaa_baa_contract": C("L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)", "A contract between the covered entity and a business associate must:"),
    "hipaa_ba_definition": C("L1-fed-ecfr-45cfr160", "45 CFR 160.103 (definition of business associate)", "creates, receives, maintains, or transmits protected health information for a function or activity regulated by this subchapter"),
    "hipaa_baa_report": C("L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(C)", "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410."),
    "hipaa_baa_subcontractor": C("L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(B)", "ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart"),
    "hipaa_baa_return": C("L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(J)", "return or destroy all protected health information received from, or created or received by the business associate on behalf of, the covered entity"),
    "hipaa_sanction_privacy": C("L1-fed-ecfr-45cfr164", "45 CFR 164.530(e)(1)", "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity or the requirements of this subpart"),
    "hipaa_training": C("L1-fed-ecfr-45cfr164", "45 CFR 164.530(b)(1)", "A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart and subpart D of this part"),
    "hipaa_minimum": C("L1-fed-ecfr-45cfr164", "45 CFR 164.514(d)(1)", "In order to comply with § 164.502(b) and this section, a covered entity must meet the requirements of paragraphs (d)(2) through (d)(5) of this section with respect to a request for, or the use and disclosure of, protected health information."),
    "hipaa_privacy_safeguards": C("L1-fed-ecfr-45cfr164", "45 CFR 164.530(c)(1)", "A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information."),
    "hipaa_complaint": C("L1-fed-ecfr-45cfr164", "45 CFR 164.530(d)(1)", "A covered entity must provide a process for individuals to make complaints concerning the covered entity's policies and procedures required by this subpart"),
    "hipaa_password_mgmt": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(D)", "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords."),
    "hipaa_login_monitoring": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(C)", "Procedures for monitoring log-in attempts and reporting discrepancies."),
    "hipaa_malware": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(B)", "Procedures for guarding against, detecting, and reporting malicious software."),
    "hipaa_evaluation": C("L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(8)", "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information"),
    "hipaa_record_confidentiality": C("L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(3)", "The hospital must have a procedure for ensuring the confidentiality of patient records."),
    "cms_med_records_5y": C("L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(1)", "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years."),
    "cms_patient_access": C("L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(d)(2)", "The patient has the right to access their medical records, including current medical records, upon an oral or written request, in the form and format requested by the individual, if it is readily producible in such form and format"),
    "hipaa_clinical_confidentiality": C("L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(d)(1)", "The patient has the right to the confidentiality of his or her clinical records."),
    "cah_records_6y": C("L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(c)", "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding."),
    "cah_release_policies": C("L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(b)(2)", "Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information."),
    "cah_emergency_plan": C("L1-fed-ecfr-42cfr485", "42 CFR 485.625(a)", "The CAH must develop and maintain an emergency preparedness plan that must be reviewed and updated at least every 2 years."),
    "cah_exercises": C("L1-fed-ecfr-42cfr485", "42 CFR 485.625(d)(2)", "The CAH must conduct exercises to test the emergency plan at least twice per year."),
    "cah_medical_documentation": C("L1-fed-ecfr-42cfr485", "42 CFR 485.625(b)(5)", "A system of medical documentation that preserves patient information, protects confidentiality of patient information, and secures and maintains the availability of records."),
    "sec1557_training": C("L1-fed-ecfr-45cfr92", "45 CFR 92.9(b)(1)", "To each relevant employee of the health program or activity as soon as possible, but no later than 30 days following a covered entity's implementation of the policies and procedures required by § 92.8"),
    "sec1557_notice": C("L1-fed-ecfr-45cfr92", "45 CFR 92.10(a)", "A covered entity must provide a notice of nondiscrimination to participants, beneficiaries, enrollees, and applicants of its health programs and activities, and members of the public."),
    "ib_security": C("L1-fed-ecfr-45cfr171", "45 CFR 171.203(a)", "The practice must be directly related to safeguarding the confidentiality, integrity, and availability of electronic health information."),
    "ib_privacy_precondition": C("L1-fed-ecfr-45cfr171", "45 CFR 171.202(b)(2)(i)", "Use reasonable efforts within its control to provide the individual with a consent or authorization form that satisfies all required elements of the precondition"),
    "onc_audit_log": C("L1-fed-ecfr-45cfr170", "45 CFR 170.210(e)(1)(i)", "The audit log must record the information specified in sections 7.1.1 and 7.1.2 and 7.1.6 through 7.1.9 of the standard specified in § 170.210(h) and changes to user privileges when health IT is in use."),
    "onc_audit_log_integrity": C("L1-fed-ecfr-45cfr170", "45 CFR 170.315(d)(2)(iv)", "Actions and statuses recorded in accordance with paragraph (d)(2)(i) of this section must not be capable of being changed, overwritten, or deleted by the technology."),
    "onc_mfa": C("L1-fed-ecfr-45cfr170", "45 CFR 170.315(d)(13)(i)", "the Health IT Module supports the authentication, through multiple elements, of the user's identity with the use of industry-recognized standards"),
    "onc_patient_engagement": C("L1-fed-ecfr-45cfr170", "45 CFR 170.315(e)(1)(i)", "Patients (and their authorized representatives) must be able to use internet-based technology to view, download, and transmit their health information to a 3rd party"),
    "ftc_breach_60": C("L1-fed-ecfr-16cfr318", "16 CFR 318.4(a)", "shall be sent without unreasonable delay and in no case later than 60 calendar days after the discovery of a breach of security"),
    "tx181_training": C("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.101(a)", "provide training to employees of the covered entity regarding the state and federal law concerning protected health information"),
    "tx181_90days": C("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.101(b)", "An employee of a covered entity must complete training described by Subsection (a) not later than the 90th day after the date the employee is hired by the covered entity."),
    "tx181_signed_statement": C("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.101(d)", "A covered entity shall require an employee of the entity who receives training described by Subsection (a) to sign, electronically or in writing, a statement verifying the employee's completion of training."),
    "tx181_access_15": C("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.102(a)", "not later than the 15th business day after the date the health care provider receives a written request from a person for the person's electronic health record"),
    "tx181_website": C("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.105(a)", "a covered entity shall prominently post on the entity's Internet website and at any entity facility detailed instructions for a consumer to:"),
    "tx181_reidentify": C("L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.151", "A person may not reidentify or attempt to reidentify an individual who is the subject of any protected health information without obtaining the individual's consent or authorization if required under this chapter or other state or federal law."),
    "tx_ehr_us_storage": C("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(a)", "A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States."),
    "tx_ehr_access_scope": C("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(b)", "accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations"),
    "tx_ehr_safeguards": C("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(c)", "implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information."),
    "tx_ehr_ai_disclosure": C("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.005(b)", "A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients."),
    "tx_ehr_minor": C("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.006(b)", "allows a minor's parent or, if applicable, the minor's managing conservator or guardian to obtain complete and unrestricted access to the minor's electronic health record immediately"),
    "tx_ehr_no_credit": C("L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.004", "A covered entity may not collect, store, or share any information regarding an individual's credit score or voter registration status in the individual's electronic health record."),
    "tx_hospital_retention_10": C("L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(a)", "A hospital may authorize the disposal of any medical record on or after the 10th anniversary of the date on which the patient who is the subject of the record was last treated in the hospital."),
    "tx_hospital_minor": C("L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(b)", "on or after the date of the patient's 20th birthday or on or after the 10th anniversary of the date on which the patient was last treated, whichever date is later"),
    "tx_hospital_litigation": C("L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(c)", "The hospital may not destroy medical records that relate to any matter that is involved in litigation if the hospital knows the litigation has not been finally resolved."),
    "tx_hospital_notice": C("L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(d)", "provide written notice to a patient, or a patient's legally authorized representative as that term is defined by Section 241.151"),
    "tx_mental_access": C("L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code § 611.0045(a)", "Except as otherwise provided by this section, a patient is entitled to have access to the content of a confidential record made about the patient."),
    "tx_mental_denial": C("L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code § 611.0045(b)", "The professional may deny access to any portion of a record if the professional determines that release of that portion would be harmful to the patient's physical, mental, or emotional health."),
    "tx_mental_grant": C("L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code § 611.0045(i)", "grant access to any portion of the record to which access is not specifically denied under this section within a reasonable time"),
    "tx_breach_disclose": C("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(b)", "shall disclose any breach of system security, after discovering or receiving notification of the breach, to any individual whose sensitive personal information was, or is reasonably believed to have been, acquired by an unauthorized person"),
    "tx_breach_60": C("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(b)", "The disclosure shall be made without unreasonable delay and in each case not later than the 60th day after the date on which the person determines that the breach occurred"),
    "tx_breach_maintainer": C("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(c)", "Any person who maintains computerized data that includes sensitive personal information not owned by the person shall notify the owner or license holder of the information of any breach of system security immediately after discovering the breach"),
    "tx_breach_ag": C("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(i)", "notify the attorney general of that breach as soon as practicable and not later than the 30th day after the date on which the person determines that the breach occurred"),
    "tx_ai_notice": C("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.711(a)", "Each state agency and local government deploying or using an artificial intelligence system that is public-facing or that is a controlling factor in a consequential decision shall include a standardized notice on all related applications, Internet websites, and public computer systems."),
    "tx_ai_health_disclosure": C("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.711(c)", "may satisfy their disclosure requirements by including a generalized statement in the patient consent forms that an artificial intelligence system may be used in the course of their treatment"),
    "tx_local_gov_def_2054": C("L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.003(9)", "Local government means a county, municipality, special district, school district, junior college district, or other political subdivision of the state."),
    "tx_cyber_48h": C("L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.302(a)(2)", "not later than 48 hours after the discovery of the cybersecurity incident, notify: (A) the command, including the chief; or (B) if the cybersecurity incident involves election data, the secretary of state"),
    "tx_cyber_10day": C("L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.302(b)", "notify the command, including the chief, of the details of the cybersecurity incident and include in the notification an analysis of the cause"),
    "tx_cyber_covered": C("L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.001(3)", "Covered entity means a private entity operating critical infrastructure or a local government that the command contracts with in order to provide cybersecurity services under this chapter."),
    "tx_pia_phi": C("L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.002(d)", '"Protected health information" as defined by Section 181.006, Health and Safety Code, is not public information and is not subject to disclosure under this chapter.'),
    "tx_pia_cyber": C("L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.1391(b)(1)", "Information is excepted from the requirements of Section 552.021 if it is information that relates to: (1) a cybersecurity measure, policy, or contract solely intended to protect a critical infrastructure facility located in the jurisdiction of the governmental body"),
    "tx_oma_special_district": C("L3-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code § 551.001(3)(H)", "the governing board of a special district created by law"),
    "tx_oma_hospital_pricing": C("L3-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code § 551.085(a)(1)", "pricing or financial planning information relating to a bid or negotiation for the arrangement or provision of services or product lines to another person"),
    "tx_local_gov_def_201": C("L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code § 201.003(7)", "Local government means a county, including all district and precinct offices of a county, municipality, public school district, appraisal district, or any other special-purpose district or authority."),
    "tx_local_gov_record": C("L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code § 201.003(8)", "Local government record means any document, paper, letter, book, map, photograph, sound or video recording, microfilm, magnetic tape, electronic medium, or other information recording medium"),
    "tx_records_electronic_retention": C("L3-tx-localgov-ch205-records-retention-local-govts", "Tex. Loc. Gov't Code § 205.008(b)", "must be retained by the local government or be available to the local government until the expiration of the retention period"),
    "tslac_hr_patient_10": C("L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Local Schedule HR, item HR4800-04", "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later"),
    "tslac_no_dispose": C("L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Local Schedule HR, Introduction", "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period."),
    "tmb_retention_7": C("L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code § 163.2(c)(1)", "The standard retention period is at least seven years from the date of last treatment by the physician or longer if required by other federal or state law."),
    "tx_traiga_exclusion": C("L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code § 552.001(3)", "The term does not include: (A) a hospital district created under the Health and Safety Code or Article IX, Texas Constitution"),
    "tx_tdpsa_exempt": C("L2-tx-bcc-ch541-consumer-data-protection-tdpsa", "Tex. Bus. & Com. Code § 541.002(b)", "This chapter does not apply to: (1) a state agency or a political subdivision of this state"),
    "tx_hie_security": C("L2-tx-hsc-ch182-electronic-exchange-health-information", "Tex. Health & Safety Code § 182.104(a)(3)", "establish the highest levels of security and protection for access to and control of individually identifiable health information"),
    "tx_sdlc_enabling": C("L3-tx-sdlc-ch1023-eastland-memorial-hospital-district", "Tex. Spec. Dist. Local Laws Code § 1023.003", "The district is a public entity performing an essential public function."),
    "tx_hybrid": C("L1-fed-ecfr-45cfr164", "45 CFR 164.105(a)(2)(ii)", "The covered entity that is a hybrid entity must ensure that a health care component of the entity complies with the applicable requirements of this part."),
    "tx_repro_presumption": C("L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED", "89 FR 32976 (discussion of 45 CFR 164.502(a)(5)(iii))", "permits a regulated entity to presume reproductive health care provided by another person was lawful unless the regulated entity has actual knowledge"),
    "part2_security": C("L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)", "must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information"),
    "part2_breach": C("L1-fed-ecfr-42cfr2", "42 CFR 2.16(b)", "shall apply to part 2 programs with respect to breaches of unsecured records in the same manner as those provisions apply to a covered entity"),
    "part2_use": C("L1-fed-ecfr-42cfr2", "42 CFR 2.13(a)", "may be used or disclosed only as permitted by the regulations in this part"),
    "part2_state": C("L1-fed-ecfr-42cfr2", "42 CFR 2.20", "If a use or disclosure permitted under the regulations in this part is prohibited under state law, neither the regulations in this part nor the authorizing statute may be construed to authorize any violation of that state law."),
    "part2_complaint": C("L1-fed-ecfr-42cfr2", "42 CFR 2.4(b)", "A person may file a complaint to the Secretary for a violation of this part by a part 2 program, covered entity, business associate, qualified service organization, or lawful holder"),
    "part2_access": C("L1-fed-ecfr-42cfr2", "42 CFR 2.23(a)", "These regulations do not prohibit a part 2 program from giving a patient access to their own records, including the opportunity to inspect and copy any records that the part 2 program maintains about the patient."),
    "part2_intermediary": C("L1-fed-ecfr-42cfr2", "42 CFR 2.24(b)(1)", "Respond in 30 or fewer days of receipt of the written request"),
    "part2_sanitize": C("L1-fed-ecfr-42cfr2", "42 CFR 2.19(b)(2)(i)(A)", "Transferred to a portable electronic device with implemented encryption to encrypt the data at rest so that there is a low probability of assigning meaning without the use of a confidential process or key"),
    "part2_deid": C("L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)(1)(i)(E)", "Rendering patient identifying information de-identified in accordance with the requirements of 45 CFR 164.514(b) such that there is no reasonable basis to believe that the information can be used to identify a particular patient."),
    "part2_notice_redisclosure": C("L1-fed-ecfr-42cfr2", "42 CFR 2.22(b)(1)(iii)(A)", "may be further disclosed by that part 2 program, covered entity, or business associate, without the patient's written consent, to the extent the HIPAA regulations permit such disclosure"),
    "part2_court": C("L1-fed-ecfr-42cfr2", "42 CFR 2.22(b)(1)(ii)(H)(1)", "Records, or testimony relaying the content of such records, shall not be used or disclosed in any civil, administrative, criminal, or legislative proceedings against the patient unless based on specific written consent or a court order"),
    "proposed_mfa": C("L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed 45 CFR 164.312(f)(2)(ii)(A)", "proposed 45 CFR 164.312(f)(2)(ii)(A) would require a regulated entity to deploy MFA to all technology assets in its relevant electronic information systems"),
    "final2026_effective": C("L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care", "91 FR 74848 (effective date)", "The effective date of this final rule is 60 days after publication. Accordingly, the final rule is effective on January 19, 2027."),
    "hipaa_contrary": C("L1-fed-ecfr-45cfr160", "45 CFR 160.202 (definition of contrary)", "The provision of State law stands as an obstacle to the accomplishment and execution of the full purposes and objectives"),
    "hipaa_cmp": C("L1-fed-ecfr-45cfr160", "45 CFR 160.402(a)", "the Secretary will impose a civil money penalty upon a covered entity or business associate if the Secretary determines that the covered entity or business associate has violated an administrative simplification provision."),
}


def get_citations(keys):
    out = []
    for key in keys:
        cite = CITATIONS.get(key)
        if cite and cite.get("source_id") in VALID_SOURCE_IDS:
            out.append(dict(cite))
    return out


def split_citations(cites):
    federal = []
    texas = []
    for cite in cites:
        if cite["source_id"].startswith("L1-"):
            federal.append(cite)
        else:
            texas.append(cite)
    return federal, texas


def limit_words(text, limit):
    words = text.split()
    if len(words) <= limit:
        return text
    return " ".join(words[: limit - 1]) + "..."


def word_spans(value):
    return [(m.start(), m.end()) for m in re.finditer(r"\S+", value)]


def trim_span(text, start, end, max_words=40):
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end]
    if not line.strip():
        return ""
    spans = word_spans(line)
    if not spans:
        return ""
    if len(spans) <= max_words:
        return line.strip()
    rel_start = max(0, start - line_start)
    rel_end = min(len(line), end - line_start)
    first = None
    last = None
    for index, (a, b) in enumerate(spans):
        if b > rel_start and first is None:
            first = index
        if a < rel_end:
            last = index
    if first is None:
        first = 0
    if last is None:
        last = first
    count = last - first + 1
    if count >= max_words:
        last = first + max_words - 1
        count = max_words
    extra = max_words - count
    window_start = max(0, first - extra // 2)
    window_end = min(len(spans), window_start + max_words)
    if window_end - window_start < max_words:
        window_start = max(0, window_end - max_words)
    return line[spans[window_start][0]:spans[window_end - 1][1]].strip()


def quote_for_match(text, match):
    return trim_span(text, match.start(), match.end())


def line_quote(line):
    spans = word_spans(line)
    if not spans:
        return ""
    if len(spans) <= 40:
        return line.strip()
    return line[spans[0][0]:spans[39][1]].strip()


def first_nonempty_quote(text):
    for line in text.splitlines():
        if line.strip():
            return line_quote(line)
    return ""


POLICY_TYPES = {
    "privacy_manual": {
        "label": "HIPAA privacy policies and procedures",
        "patterns": [r"privacy\s+(policy|policies|manual|procedures)", r"notice of privacy practices", r"minimum necessary", r"uses and disclosures of"],
    },
    "baa": {
        "label": "business associate agreement",
        "patterns": [r"business associate agreement", r"\bBAA\b", r"business associate contract", r"satisfactory assurance"],
    },
    "workforce_sanctions": {
        "label": "workforce sanctions policy",
        "patterns": [r"workforce sanction", r"sanction policy", r"disciplinary (policy|action)", r"termination of access"],
    },
    "user_auth": {
        "label": "user identification and authentication policy",
        "patterns": [r"user identification", r"authentication", r"multi-factor", r"unique user", r"password"],
    },
    "audit_logging": {
        "label": "audit logging and review policy",
        "patterns": [r"audit log", r"audit trail", r"event log", r"information system activity review", r"log review"],
    },
    "workstation_device": {
        "label": "workstation and device use policy",
        "patterns": [r"workstation", r"mobile device", r"removable media", r"device and media", r"laptop", r"usb"],
    },
    "breach_notification": {
        "label": "breach notification policy",
        "patterns": [r"breach notification", r"breach of unsecured", r"notification to (individuals|media|secretary)", r"60 (calendar )?days"],
    },
    "security_incident": {
        "label": "security incident response policy",
        "patterns": [r"security incident", r"incident response", r"cybersecurity incident", r"ransomware"],
    },
    "data_backup": {
        "label": "data backup policy",
        "patterns": [r"data backup", r"\bbackup\b", r"\brestore\b"],
    },
    "contingency": {
        "label": "contingency planning / disaster recovery policy",
        "patterns": [r"contingency plan", r"disaster recovery", r"emergency mode", r"business continuity"],
    },
    "patient_access_records": {
        "label": "patient access and medical records retention / destruction policy",
        "patterns": [r"patient access", r"right of access", r"medical record(s)? (retention|destruction|request)", r"records? retention", r"release of information", r"designated record set"],
    },
}


def detect_policy_types(text):
    detected = []
    for key, info in POLICY_TYPES.items():
        if any(re.search(pattern, text, re.I | re.S) for pattern in info["patterns"]):
            detected.append(key)
    return detected


def anchor_quote(text, type_key):
    for line in text.splitlines():
        if any(re.search(pattern, line, re.I | re.S) for pattern in POLICY_TYPES[type_key]["patterns"]):
            return line_quote(line)
    return first_nonempty_quote(text)


def W(pattern, category="conflict", severity="high", note="", unless=None):
    return {"pattern": pattern, "category": category, "severity": severity, "note": note, "unless": unless}


def R(key, types, topic, must, cites, severity="medium", wrong=None, condition=None, analysis="", action="", needs_attorney=False):
    return {
        "key": key,
        "types": types,
        "topic": topic,
        "must": must,
        "cites": cites,
        "severity": severity,
        "wrong": wrong or [],
        "condition": condition,
        "analysis": analysis,
        "action": action,
        "needs_attorney": needs_attorney,
    }


RULES = [
    R("risk_analysis", ["privacy_manual", "security_incident"], "Risk analysis and risk management",
      [r"\brisk (analysis|assessment)\b"],
      ["hipaa_risk", "hipaa_risk_mgmt"], "high",
      analysis="HIPAA requires an accurate and thorough risk analysis and a risk management plan; the 2025 Security Rule NPRM would add specificity but is not in force.",
      action="Add or reference a documented risk analysis and risk management plan, with review triggers."),
    R("minimum_necessary", ["privacy_manual", "patient_access_records"], "Minimum necessary",
      [r"minimum necessary"], ["hipaa_minimum"], "medium",
      analysis="The Privacy Rule requires covered entities to apply minimum necessary policies to many uses, disclosures, and requests.",
      action="State how minimum necessary is applied by role and request type."),
    R("workforce_training", ["privacy_manual", "workforce_sanctions", "security_incident"], "Workforce privacy and security training",
      [r"\btrain(ing|ed)?\b"], ["hipaa_training", "tx181_training", "tx181_90days"], "high",
      analysis="Federal and Texas law require workforce training, and Texas requires new employees to be trained within 90 days and to sign a completion statement.",
      action="Specify training content, timing, documentation, and the signed Texas statement."),
    R("privacy_safeguards", ["privacy_manual"], "Privacy safeguards",
      [r"\bsafeguard"], ["hipaa_privacy_safeguards"], "medium",
      analysis="The Privacy Rule requires appropriate administrative, technical, and physical safeguards for the privacy of PHI.",
      action="Describe the safeguards that protect PHI from intentional or unintentional impermissible use or disclosure."),
    R("complaint_process", ["privacy_manual"], "Complaint process",
      [r"\bcomplaint"], ["hipaa_complaint"], "medium",
      analysis="The Privacy Rule requires a process for individuals to complain about privacy policies and practices.",
      action="Add a complaint route, contact information, and documentation of disposition."),
    R("consumer_access_instructions", ["privacy_manual", "patient_access_records"], "Public instructions for requesting records and complaints",
      [r"(request|obtain).{0,40}(records|health information)"], ["tx181_website"], "medium",
      analysis="Texas requires covered entities to post detailed instructions for requesting health records, contacting licensing authorities, and filing complaints.",
      action="Post the required instructions on the website and at facilities, or reference where they are posted."),
    R("part2_sud_records", ["privacy_manual", "patient_access_records", "breach_notification", "security_incident"], "Part 2 SUD records",
      [r"(42 CFR part 2|part 2|substance use disorder)"],
      ["part2_security", "part2_breach", "part2_court"], "high",
      condition=r"(substance use|\bSUD\b|42 CFR part 2|part 2 program)",
      analysis="If the district operates a federally assisted SUD program, Part 2 adds consent, redisclosure, breach-notice, and court-order limits beyond HIPAA; it does not preempt more protective state law.",
      action="Add a Part 2 section covering consent, notice to accompany disclosure, breach notice, and court-order restrictions.",
      needs_attorney=True),
    R("baa_written", ["baa"], "Written business associate agreement",
      [r"(business associate agreement|\bBAA\b|written contract|written arrangement)"],
      ["hipaa_baa_contract", "hipaa_ba_definition"], "high",
      analysis="A covered entity must document satisfactory assurances from a business associate through a written contract or other arrangement.",
      action="Use a written BAA that contains the required Privacy and Security Rule terms."),
    R("baa_incident_report", ["baa"], "Business associate incident reporting",
      [r"report.{0,60}(security incident|breach)"], ["hipaa_baa_report"], "high",
      analysis="A BAA must require the business associate to report security incidents and breaches to the covered entity.",
      action="Add a clear reporting clause with timeframes and contact points."),
    R("baa_subcontractors", ["baa"], "Subcontractor flow-down terms",
      [r"subcontractor"], ["hipaa_baa_subcontractor"], "high",
      wrong=[W(r"subcontractors?\s+(?:do not|don't)\s+need\s+(?:to\s+)?(?:agree|comply|enter)|no\s+(?:business associate agreement|BAA)\s+(?:is required\s+)?(?:with|for)\s+subcontractors?",
              "conflict", "high", "The policy appears to exempt subcontractors from required flow-down assurances.")],
      analysis="Business associates must ensure subcontractors that handle ePHI agree to the applicable requirements through a contract or arrangement.",
      action="Add subcontractor flow-down language and a requirement to execute a BAA before access."),
    R("baa_return_destroy", ["baa"], "Return or destruction of information",
      [r"(return|destroy).{0,60}(information|records)"], ["hipaa_baa_return"], "medium",
      analysis="A BAA must address return or destruction of PHI at termination, if feasible, and extension of protections if not.",
      action="Add return-or-destroy terms and a fallback for infeasible destruction."),
    R("sanctions_policy", ["workforce_sanctions"], "Sanction policy",
      [r"\bsanction"], ["hipaa_sanction_security", "hipaa_sanction_privacy"], "high",
      analysis="HIPAA requires appropriate sanctions for workforce members who violate security or privacy policies.",
      action="Specify sanctionable conduct, a range of sanctions, documentation, and consistent application."),
    R("termination_access", ["workforce_sanctions", "user_auth"], "Termination of access",
      [r"terminat.{0,40}access"], ["hipaa_termination"], "high",
      analysis="Access to ePHI must be terminated when employment or another workforce arrangement ends.",
      action="Add a checklist and a deadline for disabling accounts, badges, and device access."),
    R("unique_user_id", ["user_auth"], "Unique user identification",
      [r"(unique user|unique identifier|unique name)"], ["hipaa_unique_user"], "high",
      wrong=[W(r"(?:permit|allow|use)\s+shared\s+(?:account|login|password|credential)", "conflict", "high",
              "The policy appears to permit shared credentials, which undermines unique user identification.")],
      analysis="Each user must have a unique identifier so activity can be attributed and tracked.",
      action="Prohibit shared accounts and require unique IDs, including for privileged access."),
    R("authentication_process", ["user_auth"], "Authentication of users",
      [r"\bauthenticat"], ["hipaa_authn"], "high",
      analysis="HIPAA requires procedures to verify that a person seeking access to ePHI is the one claimed.",
      action="Describe authentication methods, factors, and exceptions for emergency access."),
    R("automatic_logoff", ["user_auth", "workstation_device"], "Automatic logoff / session timeout",
      [r"(automatic logoff|auto(matic)? log.?off|inactivity)"], ["hipaa_logoff"], "medium",
      analysis="Automatic logoff is an addressable implementation specification that limits access from unattended sessions.",
      action="Set a reasonable inactivity period by role and system, and document the decision."),
    R("emergency_access", ["user_auth", "contingency"], "Emergency access",
      [r"emergency access"], ["hipaa_emergency_access"], "medium",
      analysis="Covered entities must have procedures for obtaining necessary ePHI during an emergency.",
      action="Add break-glass procedures, approval, logging, and post-emergency review."),
    R("audit_logging", ["audit_logging"], "Audit logging",
      [r"(audit log|audit trail|event log|system log)"], ["hipaa_audit", "hipaa_isar"], "high",
      analysis="HIPAA requires mechanisms that record and examine activity in systems that contain or use ePHI.",
      action="Define what is logged, where logs are stored, who reviews them, and how they are protected."),
    R("log_review", ["audit_logging"], "Log review",
      [r"(review|examine).{0,60}(log|audit|activity)"], ["hipaa_isar", "hipaa_audit"], "high",
      analysis="Records of information system activity must be reviewed regularly, not merely retained.",
      action="Add review frequency, responsible roles, escalation triggers, and documentation."),
    R("log_integrity", ["audit_logging"], "Audit log integrity",
      [r"(tamper|protect|integrity).{0,40}(log|audit)"], ["onc_audit_log", "onc_audit_log_integrity"], "medium",
      analysis="Audit records are only useful if they are protected from alteration and deletion.",
      action="Describe access restrictions, retention, and integrity checks for logs."),
    R("workstation_policies", ["workstation_device"], "Workstation use and security",
      [r"workstation"], ["hipaa_workstation_use", "hipaa_workstation_security"], "high",
      analysis="HIPAA requires policies for proper workstation functions and physical safeguards restricting workstation access to authorized users.",
      action="Address on-site, mobile, and remote workstations, including privacy screens and locking."),
    R("device_media_controls", ["workstation_device"], "Device and media controls",
      [r"(device|media).{0,40}(control|removal|disposal|reuse)"], ["hipaa_device_media", "hipaa_disposal", "hipaa_media_reuse"], "high",
      analysis="HIPAA requires controls for receipt, removal, movement, disposal, and reuse of hardware and electronic media containing ePHI.",
      action="Add inventory, transfer, disposal, sanitization, and re-use procedures."),
    R("sanitization_destruction", ["workstation_device", "patient_access_records", "data_backup"], "Secure destruction and sanitization",
      [r"(sanitize|destroy|shred|dispose|non-retrievable)"], ["hipaa_disposal", "hipaa_media_reuse", "part2_sanitize"], "high",
      analysis="Records and media must be destroyed or sanitized so that ePHI cannot be recovered; Part 2 has parallel requirements for SUD records.",
      action="Specify destruction methods, certificates of destruction, and vendor oversight."),
    R("physical_access", ["workstation_device"], "Facility physical access",
      [r"physical access"], ["hipaa_facility_access"], "medium",
      analysis="Policies must limit physical access to electronic information systems and the facilities housing them while allowing authorized access.",
      action="Add badge, visitor, key, and data-center access controls."),
    R("encryption", ["workstation_device", "data_backup", "user_auth"], "Encryption",
      [r"\bencrypt"], ["hipaa_encryption_at_rest", "hipaa_encryption_transmission"], "medium",
      analysis="Encryption and decryption are addressable safeguards; if not implemented, the entity must document why and implement an equivalent measure.",
      action="State where encryption is required, how keys are managed, and how exceptions are documented."),
    R("breach_timeline", ["breach_notification"], "Breach notification deadline",
      [r"(60\s*(calendar\s*)?days|without unreasonable delay)"],
      ["hipaa_breach_60", "hipaa_ba_breach_60", "tx_breach_60", "ftc_breach_60"], "high",
      wrong=[
          W(r"(?:notify|notification|breach).{0,60}(?:within|no later than|by)\s*(?:90|120|180)\s*(?:calendar\s*)?days",
            "conflict", "high", "The policy states a breach-notification period longer than the 60-day outer limit."),
          W(r"(?:notify|notification|breach).{0,60}(?:within|no later than|by)\s*(?:three|four|five|six)\s*months",
            "conflict", "high", "The policy states a breach-notification period longer than the 60-day outer limit."),
      ],
      analysis="HIPAA, Texas, and the FTC breach rules generally use a 60-day outer limit, with shorter periods possible under state law.",
      action="Use 60 calendar days as the outer limit and state when notice will be earlier."),
    R("breach_content", ["breach_notification"], "Breach notice content",
      [r"(describe|description).{0,80}(breach|what happened)"], ["hipaa_breach_content"], "medium",
      analysis="Breach notices must include the required content, including what happened, the information involved, steps for individuals, and contacts.",
      action="Add a content checklist that tracks 45 CFR 164.404(c)."),
    R("breach_media", ["breach_notification"], "Media notice for large breaches",
      [r"\bmedia\b"], ["hipaa_breach_media"], "medium",
      analysis="Breaches involving more than 500 residents of a State or jurisdiction require notice to prominent media outlets.",
      action="Add a media-notice trigger, owner, and timing."),
    R("breach_secretary", ["breach_notification"], "Notice to the Secretary",
      [r"(Secretary|HHS|Department of Health and Human Services)"], ["hipaa_breach_secretary"], "medium",
      analysis="Covered entities must notify the Secretary; smaller breaches may be logged and reported annually.",
      action="Specify how and when HHS is notified, including the annual log for smaller breaches."),
    R("breach_ba_notify", ["breach_notification", "baa"], "Business associate breach notice",
      [r"business associate.{0,80}(notify|notification|report)"], ["hipaa_ba_breach_60"], "high",
      wrong=[W(r"business associate.{0,80}(?:is not|isn't|not)\s+(?:required|obligated)\s+to\s+notify",
              "conflict", "high", "The policy appears to say a business associate need not notify the covered entity.")],
      analysis="A business associate must notify the covered entity of a breach without unreasonable delay and no later than 60 days after discovery.",
      action="Add a business-associate notice clause with a shorter internal deadline if desired."),
    R("breach_risk_assessment", ["breach_notification"], "Breach risk assessment",
      [r"(risk assessment|low probability|compromised)"], ["hipaa_breach_risk"], "high",
      analysis="An impermissible use or disclosure is presumed to be a breach unless a documented risk assessment shows a low probability that PHI was compromised.",
      action="Add the four risk-assessment factors and a documentation requirement."),
    R("breach_texas_ag", ["breach_notification"], "Texas attorney general notice",
      [r"(attorney general|Texas AG)"], ["tx_breach_ag"], "medium",
      analysis="Texas requires notice to the attorney general for breaches involving at least 250 Texas residents, generally by day 30.",
      action="Add the Texas AG trigger, the electronic form, and the required content."),
    R("incident_response_plan", ["security_incident"], "Security incident response plan",
      [r"incident response"], ["hipaa_incident_response"], "high",
      analysis="HIPAA requires policies and procedures to address security incidents, including response and reporting.",
      action="Adopt a written incident response plan with roles, escalation, and notification paths."),
    R("incident_containment", ["security_incident"], "Containment, mitigation, and root cause",
      [r"(contain|mitigat|eradicate|root cause)"], ["hipaa_incident_response"], "high",
      analysis="Incident response should contain, mitigate, eradicate, and analyze the root cause of the incident.",
      action="Add containment steps, root-cause analysis, and corrective action tracking."),
    R("incident_documentation", ["security_incident"], "Incident documentation",
      [r"document"], ["hipaa_incident_response"], "medium",
      analysis="Security incidents and their outcomes must be documented.",
      action="Use an incident log with dates, facts, decisions, notifications, and outcomes."),
    R("cyber_command_report", ["security_incident", "breach_notification"], "Texas Cyber Command notice",
      [r"(48 hours|Texas Cyber Command|command, including the chief)"], ["tx_cyber_48h", "tx_cyber_10day"], "high",
      wrong=[W(r"(?:cyber(?:security)? incident|breach).{0,80}(?:within|after)\s*(?:5|7|10)\s*(?:business\s*)?days",
              "conflict", "high", "The policy states a cybersecurity-incident reporting period longer than the 48-hour Texas requirement.",
              unless=r"48 hours")],
      analysis="Texas local governments must notify the Texas Cyber Command of a cybersecurity incident within 48 hours of discovery and provide a post-incident analysis later.",
      action="Add the 48-hour notice, the 10th-business-day report, and contact details."),
    R("backup_process", ["data_backup", "contingency"], "Data backup",
      [r"backup"], ["hipaa_backup"], "high",
      analysis="HIPAA requires procedures to create and maintain retrievable exact copies of ePHI.",
      action="Specify backup frequency, scope, encryption, storage locations, and ownership."),
    R("backup_restore_test", ["data_backup", "contingency"], "Backup restoration testing",
      [r"(restore|test).{0,60}(backup|data)", r"backup.{0,60}(test|restore)"], ["hipaa_backup", "hipaa_testing_contingency"], "high",
      analysis="Backups are only useful if restoration is tested and documented.",
      action="Add periodic restoration tests, success criteria, and records of results."),
    R("backup_encryption", ["data_backup"], "Backup encryption",
      [r"encrypt"], ["part2_sanitize", "hipaa_encryption_at_rest"], "medium",
      analysis="Backups should be protected with encryption and access controls, especially for portable media and SUD records.",
      action="Require encryption at rest and in transit, with key management described."),
    R("contingency_plan", ["contingency"], "Contingency plan",
      [r"contingency"], ["hipaa_disaster_recovery", "hipaa_emergency_mode"], "high",
      analysis="HIPAA requires a contingency plan for responding to emergencies or other occurrences that damage systems containing ePHI.",
      action="Adopt a written contingency plan with backup, disaster recovery, and emergency mode components."),
    R("disaster_recovery", ["contingency"], "Disaster recovery",
      [r"disaster recovery"], ["hipaa_disaster_recovery"], "high",
      analysis="The contingency plan must include procedures to restore lost data.",
      action="Define recovery priorities, responsibilities, and restoration procedures."),
    R("emergency_mode", ["contingency"], "Emergency mode operations",
      [r"emergency mode"], ["hipaa_emergency_mode"], "high",
      analysis="The contingency plan must enable continuation of critical business processes for protecting ePHI while in emergency mode.",
      action="Identify critical processes, alternate locations, and downtime procedures."),
    R("contingency_testing", ["contingency"], "Contingency plan testing",
      [r"(test|exercise).{0,60}(contingency|emergency|plan)"], ["hipaa_testing_contingency", "cah_exercises"], "high",
      analysis="Contingency plans must be tested periodically; CAH emergency exercises are required at least twice per year.",
      action="Add test scenarios, frequency, documentation, and revision after tests."),
    R("access_request_process", ["patient_access_records"], "Patient access request process",
      [r"(request|access).{0,60}(record|health information)"], ["cms_patient_access", "tx181_access_15"], "high",
      analysis="Patients have a right of access under HIPAA and CMS patient-rights rules, and Texas imposes a specific electronic-record deadline.",
      action="Describe how requests are received, verified, fulfilled, and documented."),
    R("access_timeline", ["patient_access_records"], "Access response timeline",
      [r"(15\s*(business\s*)?days|30\s*days|without unreasonable delay|reasonable time)"], ["tx181_access_15", "cms_patient_access"], "high",
      wrong=[
          W(r"(?:access|records? request|respond).{0,80}(?:within|no later than)\s*(?:45|60|90)\s*(?:calendar\s*)?days",
            "conflict", "high", "The stated access timeline is longer than the Texas electronic-record deadline and longer than HIPAA's outer limit."),
          W(r"(?:access|records? request|respond).{0,80}(?:within|no later than)\s*30\s*(?:calendar\s*)?days",
            "texas_stricter", "medium", "Thirty days may satisfy current HIPAA but is longer than Texas's 15-business-day deadline for electronic health records.",
            unless=r"15\s*business\s*days"),
      ],
      analysis="Texas requires electronic health record access within 15 business days when the system can fulfill the request; HIPAA currently allows up to 30 days with one extension, and the 2026 15-day rule is not yet effective.",
      action="Set a 15-business-day Texas deadline and a shorter internal target.",
      needs_attorney=True),
    R("retention_10_years", ["patient_access_records"], "Medical record retention",
      [r"(10\s*years|10th anniversary|tenth anniversary|20th birthday)"], ["tx_hospital_retention_10", "tslac_hr_patient_10", "tmb_retention_7"], "high",
      wrong=[W(r"(?:medical records?|patient records?).{0,80}(?:destroy|dispose|retain).{0,30}(?:five|5)\s*years",
              "conflict", "high", "The policy appears to allow medical-record destruction before the Texas hospital and TSLAC minimum periods.")],
      analysis="Texas hospital records generally must be kept 10 years past the last service (longer for minors), and TSLAC's hospital schedule matches that period; physician records have a 7-year minimum.",
      action="Apply the longest applicable period by record type and state the litigation-hold exception.",
      needs_attorney=True),
    R("litigation_hold", ["patient_access_records", "data_backup"], "Litigation hold",
      [r"(litigation|legal hold)"], ["tx_hospital_litigation"], "high",
      analysis="Records involved in known litigation may not be destroyed until the matter is finally resolved.",
      action="Add a legal-hold procedure that suspends destruction and covers backups."),
    R("disposal_notice", ["patient_access_records"], "Notice of record disposal",
      [r"notice"], ["tx_hospital_notice"], "medium",
      analysis="Texas hospitals must give written notice of potential record disposal to patients or their legally authorized representatives.",
      action="Add the notice timing, content, and documentation."),
    R("mental_health_access", ["patient_access_records", "privacy_manual"], "Mental health record access",
      [r"(611|harmful|professional may deny)"], ["tx_mental_access", "tx_mental_denial", "tx_mental_grant"], "medium",
      condition=r"(mental health|psychiatric|behavioral health)",
      analysis="Texas Chapter 611 gives patients access to mental health records, with a professional's limited ability to deny harmful portions and a duty to explain the denial.",
      action="Add the Chapter 611 access and denial process, including written statements."),
    R("minor_access", ["patient_access_records", "privacy_manual"], "Minor's record access",
      [r"(parent|guardian|conservator)"], ["tx_ehr_minor"], "high",
      condition=r"\bminor\b|\bchild\b",
      analysis="Texas requires EHR systems to allow a minor's parent, managing conservator, or guardian immediate access unless state or federal law or a court order restricts it.",
      action="State who may access a minor's record and how legal restrictions are applied."),
    R("ehr_us_storage", ["patient_access_records", "privacy_manual", "workstation_device"], "U.S. storage of electronic health records",
      [r"(United States|U\.S\.|territory)"], ["tx_ehr_us_storage"], "high",
      condition=r"(cloud|electronic health record|EHR|vendor|data center)",
      wrong=[W(r"(?:data|records|ehr).{0,40}(?:will be|are|is)\s+(?:stored|hosted|maintained)\s+(?:offshore|outside the United States|in a foreign country)",
              "conflict", "high", "The policy appears to permit storage outside the United States, contrary to Texas's EHR storage requirement.")],
      analysis="Texas requires electronic health records containing patient information to be physically maintained in the United States or a U.S. territory, including cloud and third-party storage.",
      action="Add a U.S.-storage representation for all EHR vendors and cloud services, with a 2026-01-01 implementation date.",
      needs_attorney=True),
    R("ai_disclosure", ["privacy_manual", "patient_access_records", "user_auth"], "AI use notice and disclosure",
      [r"(disclose|notice)"], ["tx_ehr_ai_disclosure", "tx_ai_notice", "tx_ai_health_disclosure"], "medium",
      condition=r"(artificial intelligence|\bAI\b|algorithm)",
      analysis="Texas requires notice for certain public-facing or consequential AI use, and a health care practitioner using AI for diagnosis must disclose that to patients.",
      action="Add patient-facing AI disclosure language and a standardized notice for relevant AI systems.",
      needs_attorney=True),
    R("public_info_phi", ["privacy_manual", "patient_access_records", "breach_notification"], "Public Information Act treatment of PHI",
      [r"(protected health information|552)"], ["tx_pia_phi"], "high",
      condition=r"(public information|open records|records request|Chapter 552)",
      wrong=[W(r"(?:all|any)\s+(?:medical|patient)\s+records?\s+(?:are|is)\s+public",
              "conflict", "high", "The policy appears to treat medical records as public information.")],
      analysis="PHI is not public information under the Public Information Act, and a governmental body must still handle non-PHI records under Chapter 552.",
      action="Add a PIA procedure that identifies PHI, redacts it, and routes requests to the records custodian."),
    R("records_confidentiality", ["security_incident", "workstation_device", "data_backup"], "Confidentiality of records",
      [r"confidential"], ["hipaa_clinical_confidentiality", "tx_pia_cyber", "tx_hie_security"], "medium",
      analysis="Clinical records are confidential, and cybersecurity details can also be excepted from disclosure under Texas law.",
      action="State confidentiality obligations, permitted disclosures, and security exceptions."),
]


LAW_RULES = [
    {"key": "hipaa_security", "law": "HIPAA Security Rule (45 CFR Part 164, Subpart C)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "The district's hospital and clinic are covered entities when they transmit health information electronically for standard transactions.",
     "cite": "hipaa_audit", "always": True},
    {"key": "hipaa_privacy", "law": "HIPAA Privacy Rule (45 CFR Part 164, Subpart E)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "The district maintains protected health information in its hospital and rural health clinic.",
     "cite": "hipaa_training", "always": True},
    {"key": "hipaa_breach", "law": "HIPAA Breach Notification Rule (45 CFR Part 164, Subpart D)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "Covered entities and business associates must notify individuals, HHS, and sometimes media after a breach of unsecured PHI.",
     "cite": "hipaa_breach_60", "always": True},
    {"key": "part2", "law": "42 CFR Part 2 (confidentiality of SUD patient records)", "layer": "federal", "applies": "unclear", "status": "in_force",
     "why": "Part 2 applies only if the district operates a federally assisted substance use disorder program, which the document may not establish.",
     "cite": "part2_security", "always": True},
    {"key": "section1557", "law": "ACA section 1557 (45 CFR Part 92)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "A hospital district receiving federal financial assistance through Medicare or Medicaid is a covered health program or activity.",
     "cite": "sec1557_notice", "always": True},
    {"key": "info_blocking", "law": "Information Blocking (45 CFR Part 171)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "The district is a health care provider and likely a business associate of other actors, so the information blocking rules apply.",
     "cite": "ib_security", "always": True},
    {"key": "hipaa_security_nprm", "law": "HIPAA Security Rule NPRM (90 FR 898)", "layer": "federal", "applies": "yes", "status": "proposed",
     "why": "The NPRM would strengthen Security Rule requirements such as MFA and asset inventories, but no final rule is in the corpus and it is not current law.",
     "cite": "proposed_mfa", "types": ["privacy_manual", "user_auth", "audit_logging", "security_incident", "contingency", "data_backup", "workstation_device"]},
    {"key": "hipaa_privacy_2026", "law": "HIPAA Privacy Rule coordinated-care final rule (91 FR 74848)", "layer": "federal", "applies": "yes", "status": "final_not_yet_effective",
     "why": "The final rule is effective January 19, 2027, with compliance July 19, 2027, so it is not current law for earlier dates.",
     "cite": "final2026_effective", "types": ["privacy_manual", "patient_access_records", "baa"]},
    {"key": "tx181", "law": "Texas Medical Records Privacy Act (Tex. Health & Safety Code ch. 181)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force",
     "why": "The chapter applies to covered entities that assemble, collect, analyze, use, evaluate, store, or transmit PHI in Texas.",
     "cite": "tx181_training", "always": True},
    {"key": "tx183", "law": "Texas Electronic Health Records (Tex. Health & Safety Code ch. 183)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force",
     "why": "The district is a covered entity using electronic health records; the U.S.-storage duty applies from January 1, 2026.",
     "cite": "tx_ehr_us_storage", "always": True},
    {"key": "tx521", "law": "Texas Identity Theft Enforcement and Protection Act (Tex. Bus. & Com. Code ch. 521)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force",
     "why": "A person who owns or licenses computerized data containing sensitive personal information must notify affected individuals after a breach.",
     "cite": "tx_breach_disclose", "always": True},
    {"key": "tx_cyber", "law": "Texas Cyber Command incident reporting (Tex. Gov't Code § 2063.302)", "layer": "texas_local_government", "applies": "yes", "status": "in_force",
     "why": "A local government that owns, licenses, or maintains covered data must report cybersecurity incidents to the Texas Cyber Command within 48 hours.",
     "cite": "tx_cyber_48h", "always": True},
    {"key": "tx_ai_notice", "law": "Texas AI notice for local government (Tex. Gov't Code § 2054.711)", "layer": "texas_privacy_ai", "applies": "unclear", "status": "in_force",
     "why": "The statute applies to a local government deploying or using public-facing or consequential AI; the document may not establish whether it does.",
     "cite": "tx_ai_notice", "always": True},
    {"key": "traiga", "law": "TRAIGA (Tex. Bus. & Com. Code ch. 552)", "layer": "texas_privacy_ai", "applies": "unclear", "status": "in_force",
     "why": "The definition of 'governmental entity' expressly excludes a hospital district, but other deployer or developer duties may still apply.",
     "cite": "tx_traiga_exclusion", "types": ["privacy_manual", "patient_access_records", "user_auth"]},
    {"key": "tdpsa", "law": "Texas Data Privacy and Security Act (Tex. Bus. & Com. Code ch. 541)", "layer": "texas_privacy_ai", "applies": "no", "status": "in_force",
     "why": "The TDPSA exempts political subdivisions and HIPAA covered entities or business associates acting with PHI.",
     "cite": "tx_tdpsa_exempt", "types": ["privacy_manual", "patient_access_records", "user_auth"]},
    {"key": "pia", "law": "Texas Public Information Act (Tex. Gov't Code ch. 552)", "layer": "texas_local_government", "applies": "yes", "status": "in_force",
     "why": "A hospital district is a governmental body subject to the PIA, although PHI is not public information.",
     "cite": "tx_pia_phi", "always": True},
    {"key": "oma", "law": "Texas Open Meetings Act (Tex. Gov't Code ch. 551)", "layer": "texas_local_government", "applies": "yes", "status": "in_force",
     "why": "The hospital district's governing board is a governmental body subject to the Open Meetings Act.",
     "cite": "tx_oma_special_district", "always": True},
    {"key": "local_records", "law": "Local Government Records Act (Tex. Loc. Gov't Code ch. 201)", "layer": "texas_local_government", "applies": "yes", "status": "in_force",
     "why": "A hospital district is a local government whose records are governed by the Local Government Records Act and TSLAC schedules.",
     "cite": "tx_local_gov_def_201", "always": True},
    {"key": "tslac_hr", "law": "TSLAC Local Schedule HR (public health and hospitals)", "layer": "texas_local_government", "applies": "yes", "status": "in_force",
     "why": "The schedule sets mandatory minimum retention periods for hospital district patient records.",
     "cite": "tslac_hr_patient_10", "always": True},
    {"key": "tslac_gr", "law": "TSLAC Local Schedule GR (records common to all local governments)", "layer": "texas_local_government", "applies": "yes", "status": "in_force",
     "why": "The schedule governs common administrative and IT records, including system security records.",
     "cite": "tslac_no_dispose", "always": True},
    {"key": "tmb", "law": "Texas Medical Board record retention (22 Tex. Admin. Code § 163.2)", "layer": "texas_privacy_ai", "applies": "yes", "status": "in_force",
     "why": "Physician and physician-employer records are subject to the TMB's 7-year minimum, longer if other law requires.",
     "cite": "tmb_retention_7", "always": True},
    {"key": "cms_patient_rights", "law": "CMS Conditions of Participation: patient rights (42 CFR 482.13)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "The district's hospital is a Medicare-participating hospital subject to the patient-rights CoP, including record access.",
     "cite": "cms_patient_access", "always": True},
    {"key": "cms_med_records", "law": "CMS Conditions of Participation: medical record services (42 CFR 482.24)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "The hospital must maintain, retain, and protect medical records under the Medicare CoP.",
     "cite": "cms_med_records_5y", "always": True},
    {"key": "cah_records", "law": "CMS Conditions of Participation: critical access hospital clinical records (42 CFR 485.638)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "The district operates a critical access hospital subject to the CAH clinical-records CoP.",
     "cite": "cah_records_6y", "always": True},
    {"key": "cah_emergency", "law": "CMS Conditions of Participation: CAH emergency preparedness (42 CFR 485.625)", "layer": "federal", "applies": "yes", "status": "in_force",
     "why": "The CAH must maintain an emergency preparedness program, including plans, policies, training, and exercises.",
     "cite": "cah_emergency_plan", "types": ["contingency", "security_incident", "data_backup"]},
    {"key": "enabling_act", "law": "Texas hospital district enabling act (e.g., Tex. Spec. Dist. Local Laws Code chs. 1023, 1072, 1073)", "layer": "enabling_act", "applies": "unclear", "status": "in_force",
     "why": "The document does not identify which hospital district it belongs to, so the specific enabling act cannot be selected from the corpus.",
     "cite": "tx_sdlc_enabling", "always": True},
]


def select_law_rules(text, detected):
    selected = []
    seen = set()
    dset = set(detected)
    for item in LAW_RULES:
        if item["key"] in seen:
            continue
        if not item.get("always") and not (set(item.get("types", [])) & dset):
            continue
        if item.get("condition") and not re.search(item["condition"], text, re.I | re.S):
            continue
        cite = CITATIONS.get(item["cite"])
        if not cite or cite.get("source_id") not in VALID_SOURCE_IDS:
            continue
        seen.add(item["key"])
        selected.append({
            "law": item["law"],
            "layer": item["layer"],
            "applies": item["applies"],
            "status": item["status"],
            "why": item["why"],
            "citation": dict(cite),
        })
    return selected


def evaluate_rules(text, detected):
    findings = []
    dset = set(detected)
    seen = set()
    for rule in RULES:
        if rule["key"] in seen:
            continue
        matched_types = sorted(set(rule["types"]) & dset)
        if not matched_types:
            continue
        if rule.get("condition") and not re.search(rule["condition"], text, re.I | re.S):
            continue
        seen.add(rule["key"])
        anchor_type = matched_types[0]
        cites = get_citations(rule["cites"])
        federal, texas = split_citations(cites)
        wrong_hit = None
        wrong_match = None
        for wrong in rule.get("wrong", []):
            if wrong.get("unless") and re.search(wrong["unless"], text, re.I | re.S):
                continue
            found = re.search(wrong["pattern"], text, re.I | re.S)
            if found:
                wrong_hit = wrong
                wrong_match = found
                break
        if wrong_hit and wrong_match:
            plan_quote = quote_for_match(text, wrong_match) or anchor_quote(text, anchor_type)
            analysis = wrong_hit.get("note", "") + " " + rule["analysis"]
            findings.append({
                "id": "F" + str(len(findings) + 1),
                "topic": rule["topic"],
                "plan_quote": plan_quote,
                "category": wrong_hit.get("category", "conflict"),
                "severity": wrong_hit.get("severity", rule["severity"]),
                "analysis": limit_words(analysis.strip(), 120),
                "federal_citations": federal,
                "texas_citations": texas,
                "recommended_action": "Correct the stated value or practice to match the cited requirement. " + rule["action"],
                "needs_attorney": rule["needs_attorney"] or wrong_hit.get("category") == "applicability_question",
            })
            continue
        must_match = None
        for pattern in rule["must"]:
            must_match = re.search(pattern, text, re.I | re.S)
            if must_match:
                break
        if must_match:
            plan_quote = quote_for_match(text, must_match) or anchor_quote(text, anchor_type)
            findings.append({
                "id": "F" + str(len(findings) + 1),
                "topic": rule["topic"],
                "plan_quote": plan_quote,
                "category": "consistent",
                "severity": "none",
                "analysis": limit_words("The document addresses this topic. " + rule["analysis"], 120),
                "federal_citations": federal,
                "texas_citations": texas,
                "recommended_action": "No change needed for this point; keep the documented control and review it on the stated cycle.",
                "needs_attorney": rule["needs_attorney"],
            })
        else:
            plan_quote = anchor_quote(text, anchor_type)
            findings.append({
                "id": "F" + str(len(findings) + 1),
                "topic": rule["topic"],
                "plan_quote": plan_quote,
                "category": "gap",
                "severity": rule["severity"],
                "analysis": limit_words("The document does not appear to address this topic. " + rule["analysis"], 120),
                "federal_citations": federal,
                "texas_citations": texas,
                "recommended_action": rule["action"],
                "needs_attorney": rule["needs_attorney"],
            })
    return findings


def build_attorney_review():
    items = [
        {
            "issue": "Whether the 2025 HIPAA Security Rule NPRM's proposed MFA, asset-inventory, 72-hour restoration, and 48-hour backup requirements are in force.",
            "why": "They are proposed only; the corpus contains no final Security Rule adopting them, so they must not be treated as current law.",
            "citations": get_citations(["proposed_mfa"]),
        },
        {
            "issue": "Whether the 2026 HIPAA Privacy Rule coordinated-care amendments apply to this policy as of its date.",
            "why": "The final rule is effective January 19, 2027, with compliance July 19, 2027, so it is not current law for earlier dates.",
            "citations": get_citations(["final2026_effective"]),
        },
        {
            "issue": "How Texas patient-access and medical-record retention timelines interact with HIPAA.",
            "why": "Texas requires 15 business days for electronic health record requests in some cases, while HIPAA currently allows up to 30 days; the 2026 HIPAA 15-day rule is not yet effective, and hospital, CAH, and physician retention periods differ.",
            "citations": get_citations(["tx181_access_15", "cms_patient_access", "final2026_effective", "tx_hospital_retention_10", "cah_records_6y", "tmb_retention_7"]),
        },
        {
            "issue": "Whether the district operates a 'part 2 program' and how Part 2 consent, breach notice, and redisclosure rules interact with HIPAA.",
            "why": "Part 2 applies only to federally assisted SUD programs and does not preempt more protective state law.",
            "citations": get_citations(["part2_security", "part2_state", "part2_breach"]),
        },
        {
            "issue": "Whether TRAIGA's exclusion of hospital districts from 'governmental entity' leaves other deployer duties, and how the Texas AI notice applies to clinical AI.",
            "why": "The exclusion is definitional, while Tex. Gov't Code § 2054.711 separately addresses local governments and hospital districts.",
            "citations": get_citations(["tx_traiga_exclusion", "tx_ai_notice", "tx_ehr_ai_disclosure"]),
        },
        {
            "issue": "Whether the reproductive-health privacy attestation provisions are in force.",
            "why": "The 2024 rule was vacated except for certain Part 2 notice changes; the corpus marks the source as VACATED.",
            "citations": get_citations(["tx_repro_presumption"]),
        },
        {
            "issue": "Whether the district is a hybrid entity or affiliated covered entity and which components are in its health care component.",
            "why": "The document does not describe the district's HIPAA designation, which affects how policies apply across hospital, clinic, and non-health components.",
            "citations": get_citations(["tx_hybrid"]),
        },
    ]
    out = []
    for item in items:
        if item["citations"]:
            out.append(item)
    return out


def build_entity_analysis(text, detected):
    lower = text.lower()
    parts = []
    if "hospital district" in lower or "district" in lower:
        parts.append("The document describes a Texas hospital district, a political subdivision that operates under Article IX, Section 9, and an enabling act.")
    elif detected:
        labels = ", ".join(POLICY_TYPES[k]["label"] for k in detected)
        parts.append("The document does not clearly identify the entity, but its content matches: " + labels + ".")
    else:
        parts.append("The document does not identify an entity or match a known policy type.")
    if "hipaa" in lower or "covered entity" in lower or "protected health information" in lower:
        parts.append("HIPAA's covered-entity definition includes a health care provider that transmits health information electronically for standard transactions, so the district's hospital and clinic are likely covered entities.")
    if "substance" in lower or "sud" in lower or "part 2" in lower:
        parts.append("42 CFR Part 2 applies only if the district operates a federally assisted SUD program, so the document's SUD references raise an applicability question for counsel.")
    parts.append("Texas TRAIGA's definition of 'governmental entity' expressly excludes a hospital district, although separate local-government AI duties such as Tex. Gov't Code § 2054.711 may still apply; the TDPSA exempts political subdivisions and HIPAA-covered PHI.")
    return " ".join(parts)


def main():
    if len(sys.argv) != 2:
        sys.stderr.write("Usage: python3 checker.py POLICY.md\n")
        return 2
    try:
        with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError as exc:
        sys.stderr.write("Could not read input: " + str(exc) + "\n")
        return 2

    detected = detect_policy_types(text)
    findings = evaluate_rules(text, detected)
    if text.strip() and not detected:
        findings.append({
            "id": "F1",
            "topic": "Policy type not recognized",
            "plan_quote": first_nonempty_quote(text),
            "category": "applicability_question",
            "severity": "low",
            "analysis": "The document did not match any of the eleven policy types in the checker's set. It may be a different policy or a fragment, so the legal checks were not applied.",
            "federal_citations": [],
            "texas_citations": [],
            "recommended_action": "Confirm the policy type or provide the complete document before relying on this review.",
            "needs_attorney": False,
        })

    if not text.strip():
        summary = "The document is empty. No policy type or legal requirement could be detected, so the checker reports only the empty-input result."
    else:
        labels = [POLICY_TYPES[k]["label"] for k in detected]
        if labels:
            summary = "The document is " + str(len(text)) + " characters and matches " + str(len(labels)) + " policy type(s): " + "; ".join(labels) + ". "
        else:
            summary = "The document is " + str(len(text)) + " characters and did not match any of the eleven policy types. "
        if findings:
            consistent = sum(1 for f in findings if f["category"] == "consistent")
            summary += "The review produced " + str(len(findings)) + " findings, including " + str(consistent) + " consistent points and " + str(len(findings) - consistent) + " gaps, conflicts, or questions. "
        summary += "Findings use verbatim policy excerpts and corpus citations; proposed rules are labeled and are not treated as current law."
    result = {
        "document_summary": summary,
        "entity_type_analysis": build_entity_analysis(text, detected),
        "applicable_rules": select_law_rules(text, detected),
        "findings": findings,
        "attorney_review": build_attorney_review(),
        "not_in_corpus": [
            "Whether this district is a HIPAA hybrid entity, affiliated covered entity, or single covered entity.",
            "The district's specific enabling act, boundaries, and tax rate.",
            "Whether the district actually operates a federally assisted substance use disorder program to which 42 CFR Part 2 applies.",
            "Whether the district has adopted a TSLAC records control schedule for its offices and IT systems.",
            "The current status of the 2025 HIPAA Security Rule NPRM; the corpus contains no final Security Rule.",
            "The exact current text of 45 CFR 164.524 in the corpus.",
            "Whether the district has a designated security official, privacy official, or records management officer.",
            "Whether the district's EHR vendors and cloud providers store all patient data in the United States.",
        ],
        "disclaimer": "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.",
    }
    json.dump(result, sys.stdout, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
