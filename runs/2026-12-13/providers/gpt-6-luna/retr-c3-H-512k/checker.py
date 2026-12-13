#!/usr/bin/env python3
"""Offline, deterministic review of one Texas hospital-district policy document."""

import json
import re
import sys


# Literal copy of the supplied SOURCE ID TABLE. Citations with any other ID
# are silently discarded when output is assembled.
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

VALID_SOURCE_IDS = set(SOURCE_ID_TABLE.splitlines())

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or certification claim. "
    "Every finding must be checked by qualified counsel against the official, current text of each law."
)

# Policy type identifiers and strong textual indicators. A document can match
# more than one type.
POLICY_TYPES = [
    ("privacy_manual", "HIPAA privacy policies and procedures (privacy manual)",
     [r"\bprivacy manual\b", r"\bHIPAA privacy polic", r"\bprivacy policies and procedures\b",
      r"\bprivacy rule\b", r"\bnotice of privacy practices\b"]),
    ("baa", "business associate agreement",
     [r"\bbusiness associate agreement\b", r"\bBAA\b", r"\bsubcontractor agreement\b"]),
    ("sanctions", "workforce sanctions policy",
     [r"\bsanction policy\b", r"\bworkforce sanctions\b", r"\bsecurity sanctions\b",
      r"\bdisciplinary sanctions\b"]),
    ("authentication", "user identification and authentication policy",
     [r"\buser identification\b", r"\bauthentication polic", r"\bunique user identifier\b",
      r"\bpassword polic", r"\buser access control\b"]),
    ("audit", "audit logging and review policy",
     [r"\baudit logging\b", r"\baudit log review\b", r"\baudit controls?\b",
      r"\binformation system activity review\b"]),
    ("workstation", "workstation and device use policy",
     [r"\bworkstation polic", r"\bworkstation use\b", r"\bdevice use polic",
      r"\bdevice and media controls?\b", r"\bmedia sanitization\b"]),
    ("breach", "breach notification policy",
     [r"\bbreach notification\b", r"\bnotification of breaches\b", r"\bbreach response policy\b"]),
    ("incident", "security incident response policy",
     [r"\bsecurity incident response\b", r"\bincident response plan\b",
      r"\bsecurity incident procedures\b"]),
    ("backup", "data backup policy",
     [r"\bdata backup polic", r"\bbackup and recovery polic", r"\bbackup policy\b"]),
    ("contingency", "contingency planning (disaster recovery / emergency mode) policy",
     [r"\bcontingency plan", r"\bdisaster recovery", r"\bemergency mode operation"]),
    ("records", "patient access to health records and medical records retention / destruction policy",
     [r"\bmedical records retention\b", r"\bpatient access to (?:health )?records\b",
      r"\brecord retention and destruction\b", r"\bmedical record destruction\b",
      r"\bpatient records access\b"]),
]

SECURITY_TYPES = {
    "baa", "sanctions", "authentication", "audit", "workstation",
    "breach", "incident", "backup", "contingency",
}
SUD_TERMS = re.compile(r"\b(?:SUD|substance use disorder|42\s*CFR\s*part\s*2|part 2 records)\b", re.I)
AI_TERMS = re.compile(r"\b(?:artificial intelligence|generative AI|\bAI\b|algorithm|automated decision)\b", re.I)


def cite(source_id, section, quote):
    return {"source_id": source_id, "section": section, "quote": quote}


C = cite

# Each citation quote below is an exact, contiguous excerpt from the supplied
# corpus. Citation filtering at output time drops unknown IDs and invalid quote
# lengths instead of raising.
C_HIPAA_SCOPE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.302",
    "A covered entity or business associate must comply with the applicable standards, implementation specifications, and requirements of this subpart with respect to electronic protected health information of a covered entity."
)
C_RISK = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(A)",
    "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate."
)
C_SECURITY_OFFICIAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(2)",
    "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate."
)
C_SECURITY_SANCTION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(C)",
    "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate."
)
C_PRIVACY_SANCTION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(e)(1)",
    "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity."
)
C_UNIQUE_ID = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(i)",
    "Assign a unique name and/or number for identifying and tracking user identity."
)
C_AUTH = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(d)",
    "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed."
)
C_ACCESS_CONTROL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(1)",
    "Implement technical policies and procedures for electronic information systems that maintain electronic protected health information to allow access only to those persons or software programs that have been granted access rights"
)
C_AUTOLOGOFF = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iii)",
    "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity."
)
C_AUDIT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(b)",
    "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information."
)
C_ACTIVITY_REVIEW = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(D)",
    "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports."
)
C_PHYSICAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(a)(1)",
    "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed."
)
C_WORKSTATION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(b)",
    "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed"
)
C_DISPOSAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(i)",
    "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored."
)
C_MEDIA_REUSE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(ii)",
    "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use."
)
C_SECURITY_DOCS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(i)",
    "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later."
)
C_WRITTEN_SECURITY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(1)",
    "Maintain the policies and procedures implemented to comply with this subpart in written (which may be electronic) form"
)
C_PRIVACY_SAFEGUARDS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(c)(1)",
    "A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information."
)
C_MINIMUM_NECESSARY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.514(d)(2)(ii)",
    "A covered entity must make reasonable efforts to limit the access of such persons or classes identified in paragraph (d)(2)(i)(A) of this section to protected health information consistent with paragraph (d)(2)(i)(B) of this section."
)
C_PRIVACY_COMPLAINTS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(d)(1)",
    "A covered entity must provide a process for individuals to make complaints concerning the covered entity's policies and procedures required by this subpart and subpart D of this part"
)
C_BAA_SAFEGUARDS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(b)(1)",
    "A covered entity may permit a business associate to create, receive, maintain, or transmit electronic protected health information on the covered entity's behalf only if the covered entity obtains satisfactory assurances"
)
C_BAA_TERMS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)",
    "The contract must provide that the business associate will—"
)
C_BAA_REPORT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(C)",
    "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410."
)
C_BAA_SUBCONTRACTORS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(B)",
    "ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate agree to comply with the applicable requirements of this subpart"
)
C_INCIDENT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(i)",
    "Implement policies and procedures to address security incidents."
)
C_INCIDENT_RESPONSE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(ii)",
    "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes."
)
C_CONTINGENCY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(i)",
    "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence"
)
C_BACKUP = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(A)",
    "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information."
)
C_RECOVERY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(B)",
    "Establish (and implement as needed) procedures to restore any loss of data."
)
C_EMERGENCY_MODE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(C)",
    "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode."
)
C_ENCRYPTION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iv)",
    "Implement a mechanism to encrypt and decrypt electronic protected health information."
)
C_BREACH_60 = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.404(b)",
    "without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."
)
C_BREACH_CONTENT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.404(c)(1)",
    "A brief description of what happened, including the date of the breach and the date of the discovery of the breach, if known"
)
C_BREACH_MEDIA = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.406(a)",
    "For a breach of unsecured protected health information involving more than 500 residents of a State or jurisdiction, a covered entity shall, following the discovery of the breach"
)
C_BREACH_SECRETARY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.408(c)",
    "not later than 60 days after the end of each calendar year, provide the notification required by paragraph (a) of this section for breaches discovered during the preceding calendar year"
)
C_RISK_ASSESSMENT_BREACH = C(
    "L1-fr-final-2013-01073-hipaa-omnibus-rule", "45 CFR 164.402",
    "there is a low probability that the protected health information has been compromised"
)
C_HIPAA_ACCESS_30 = C(
    "L1-fr-final-2013-01073-hipaa-omnibus-rule", "45 CFR 164.524(b)",
    "The final rule modifies the timeliness requirements for right to access and to obtain a copy of protected health information at § 164.524(b)."
)
C_ACCESS_FUTURE = C(
    "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care", "Section IV.A",
    "Because most states do not impose time limits on covered entities that are as short as 15 days, access to PHI in such states will be markedly improved."
)
C_PART2_PROGRAM = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.12(b)",
    "A program is considered to be federally assisted if:"
)
C_PART2_SECURITY = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)",
    "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures"
)
C_PART2_BREACH = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.16(b)",
    "shall apply to part 2 programs with respect to breaches of unsecured records in the same manner as those provisions apply to a covered entity"
)
C_PART2_ACCESS = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.23(a)",
    "These regulations do not prohibit a part 2 program from giving a patient access to their own records, including the opportunity to inspect and copy any records that the part 2 program maintains about the patient."
)
C_PART2_SECURITY_SCOPE = C(
    "L1-fr-final-2024-02544-part2-sud-records", "Section 2.16",
    "We are not making any additional modifications to align the HIPAA Security Rule and part 2 at this time"
)
C_CAH_RECORD = C(
    "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)",
    "Medical records must be accurately written, promptly completed, properly filed and retained, and accessible."
)
C_CAH_RETENTION = C(
    "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(1)",
    "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years."
)
C_CAH_EMERGENCY = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15(a)(1)",
    "Be based on and include a documented, facility-based and community-based risk assessment, utilizing an all-hazards approach."
)
C_CAH_PLAN = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15(a)",
    "The hospital must develop and maintain an emergency preparedness plan that must be reviewed, and updated at least every 2 years."
)
C_CAH_EXERCISE = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15(d)(2)",
    "The hospital must conduct exercises to test the emergency plan at least twice per year."
)
C_CAH_RECORD_AVAILABILITY = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15(b)(5)",
    "A system of medical documentation that preserves patient information, protects confidentiality of patient information, and secures and maintains the availability of records."
)
C_TEXAS_ACCESS = C(
    "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.102(a)",
    "not later than the 15th business day after the date the health care provider receives a written request from a person for the person's electronic health record, shall provide the requested record to the person in electronic form"
)
C_TEXAS_TRAINING = C(
    "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.101(b)",
    "An employee of a covered entity must complete training described by Subsection (a) not later than the 90th day after the date the employee is hired by the covered entity."
)
C_EHR_US = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(a)",
    "A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States."
)
C_EHR_ROLE = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(b)",
    "electronic health record information of this state's residents, other than open data, is accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations."
)
C_EHR_SAFEGUARDS = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(c)",
    "Each covered entity shall implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information."
)
C_TX_BREACH = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(b)",
    "The disclosure shall be made without unreasonable delay and in each case not later than the 60th day after the date on which the person determines that the breach occurred"
)
C_TX_AG = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(i)",
    "not later than the 30th day after the date on which the person determines that the breach occurred if the breach involves at least 250 residents of this state."
)
C_LOCAL_GOV = C(
    "L3-tx-localgov-ch201-records-general", "Tex. Local Gov't Code § 201.003(7)",
    "Local government means a county, including all district and precinct offices of a county, municipality, public school district, appraisal district, or any other special-purpose district or authority."
)
C_LOCAL_HOLD = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, Introduction",
    "A local government record whose retention period expires during any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record may not be destroyed until the completion of the action and the resolution of all issues that arise from it."
)
C_LOCAL_POLICY_RETENTION = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, GR1000-38",
    "procedures, rules, and regulations governing the operations or activities of a local government as a whole or any of its departments, programs, services, or projects. | US, expired, or discontinued + 5 years."
)
C_LOCAL_SECURITY_LOGS = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, GR5825-01b",
    "threat and risk assessments, technical security reviews, patch management logs, intrusion detection logs, firewall logs, and related records. | AV."
)
C_LOCAL_HEALTH_RECORD_RETENTION = C(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Local Schedule HR, HR4800-04",
    "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later."
)
C_HOSPITAL_RETENTION = C(
    "L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(a)",
    "A hospital may authorize the disposal of any medical record on or after the 10th anniversary of the date on which the patient who is the subject of the record was last treated."
)
C_HOSPITAL_MINOR_RETENTION = C(
    "L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(b)",
    "on or after the date of the patient's 20th birthday or on or after the 10th anniversary of the date on which the patient was last treated, whichever date is later."
)
C_RHC_RETENTION = C(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Local Schedule HR, HR4775-45",
    "reports of physical examinations, diagnostic and laboratory test results; physician's orders, reports of treatments and medications; and signatures of the physician or other health care professionals. | 7 years from date of last entry."
)
C_TX_CYBER_REPORT = C(
    "L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.302(a)",
    "A state agency or local government that owns, licenses, or maintains computerized data that includes sensitive personal information, confidential information, or information the disclosure of which is regulated by law shall, in the event of a cybersecurity incident:"
)
C_TX_CYBER_48 = C(
    "L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.302(a)(2)",
    "not later than 48 hours after the discovery of the cybersecurity incident, notify:"
)
C_TX_CYBER_RECOVERY = C(
    "L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.302(b)",
    "Not later than the 10th business day after the date of the eradication, closure, and recovery from a cybersecurity incident, a state agency or local government shall notify the command"
)
C_TX_AI_NOTICE = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.711(a)",
    "Each state agency and local government deploying or using an artificial intelligence system that is public-facing or that is a controlling factor in a consequential decision shall include a standardized notice on all related applications, Internet websites, and public computer systems."
)
C_TRAIGA_EXCLUSION = C(
    "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code § 552.001(3)",
    "The term does not include: (A) a hospital district created under the Health and Safety Code or Article IX, Texas Constitution"
)
C_AI_DISCLOSURE = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.005(b)",
    "A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients."
)
C_AI_REVIEW = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.005(a)(3)",
    "the practitioner reviews all records created with artificial intelligence in a manner that is consistent with medical records standards developed by the Texas Medical Board."
)
C_PIA_SCOPE = C(
    "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.002(a)",
    "information that is written, produced, collected, assembled, or maintained under a law or ordinance or in connection with the transaction of official business"
)
C_PIA_PHI = C(
    "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.002(d)",
    "Protected health information as defined by Section 181.006, Health and Safety Code, is not public information and is not subject to disclosure under this chapter."
)
C_PROPOSED_MFA = C(
    "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed § 164.312(f)(2)(ii)",
    "We propose to expressly require MFA, as recommended by NCVHS"
)
C_PROPOSED_48H = C(
    "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed § 164.312(i)(2)(i)",
    "no more than 48 hours older than the ePHI maintained in the regulated entity's relevant electronic information systems"
)
C_PROPOSED_72H = C(
    "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed § 164.308(a)(13)(ii)(D)",
    "restore both its critical relevant electronic information systems and data within 72 hours of the loss"
)
C_PROPOSED_ANNUAL_AUDIT = C(
    "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Proposed § 164.308(a)(14)",
    "perform and document an audit of their compliance with each standard and implementation specification of the Security Rule at least once every 12 months."
)
C_PROPOSED_STATUS = C(
    "L1-fr-proposed-2024-30983-hipaa-security-nprm", "Status",
    "PROPOSED ONLY — not in force"
)


def words(text):
    return len(re.findall(r"\S+", text))


def filtered_citation(item):
    if not isinstance(item, dict):
        return None
    sid = item.get("source_id")
    section = item.get("section")
    quote = item.get("quote")
    if sid not in VALID_SOURCE_IDS or not isinstance(section, str) or not isinstance(quote, str):
        return None
    if not section.strip() or not 8 <= words(quote) <= 40:
        return None
    return {"source_id": sid, "section": section, "quote": quote}


def filtered_citations(items):
    result = []
    seen = set()
    for item in items:
        c = filtered_citation(item)
        if c is None:
            continue
        key = (c["source_id"], c["section"], c["quote"])
        if key not in seen:
            seen.add(key)
            result.append(c)
    return result


def trim_verbatim(text, start=0, end=None, limit=40):
    """Return a short, verbatim substring without rebuilding whitespace."""
    if end is None:
        end = len(text)
    tokens = list(re.finditer(r"\S+", text[start:end]))
    if not tokens:
        return ""
    if len(tokens) <= limit:
        return text[start + tokens[0].start():start + tokens[-1].end()]
    midpoint = 0
    for i, tok in enumerate(tokens):
        if start + tok.start() <= (start + end) // 2:
            midpoint = i
    lo = max(0, min(midpoint - limit // 2, len(tokens) - limit))
    hi = lo + limit
    return text[start + tokens[lo].start():start + tokens[hi - 1].end()]


def plan_quote(text, match=None, fallback_heading=""):
    if not text.strip():
        return ""
    if match:
        line_start = text.rfind("\n", 0, match.start()) + 1
        line_end = text.find("\n", match.end())
        if line_end < 0:
            line_end = len(text)
        line = text[line_start:line_end]
        if line.strip():
            return trim_verbatim(text, line_start, line_end)
    if fallback_heading:
        pos = text.find(fallback_heading)
        if pos >= 0:
            end = text.find("\n", pos)
            if end < 0:
                end = len(text)
            return trim_verbatim(text, pos, end)
    for line_start, line in enumerate(text.splitlines(keepends=True)):
        if line.strip():
            start = sum(len(x) for x in text.splitlines(keepends=True)[:line_start])
            return trim_verbatim(text, start, start + len(line))
    return ""


def detect_types(text):
    found = []
    for key, label, indicators in POLICY_TYPES:
        if any(re.search(pattern, text, re.I) for pattern in indicators):
            found.append((key, label))
    return found


def fallback_heading(text, detected):
    lines = text.splitlines()
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            return stripped
    for key, _ in detected:
        indicators = next(x[2] for x in POLICY_TYPES if x[0] == key)
        for line in lines:
            if any(re.search(p, line, re.I) for p in indicators):
                return line.strip()
    return next((line.strip() for line in lines if line.strip()), "")


def make_rule(key, types, topic, evidence, federal=(), texas=(), layer="federal",
              law="HIPAA Security Rule", status="in_force", applies="yes",
              why=None, severity="medium", action=None, needs=False,
              deadline=None, conditional=None, category=None):
    return {
        "key": key, "types": set(types), "topic": topic, "evidence": evidence,
        "federal": list(federal), "texas": list(texas), "layer": layer,
        "law": law, "status": status, "applies": applies,
        "why": why or "This requirement applies to the identified policy type within the stated entity scope.",
        "severity": severity,
        "action": action or "Add or confirm a written procedure addressing this requirement and assign an accountable owner.",
        "needs": needs, "deadline": deadline, "conditional": conditional,
        "category": category,
    }


ALL_TYPES = {x[0] for x in POLICY_TYPES}
SECURITY_SET = SECURITY_TYPES
RULES = [
    make_rule(
        "hipaa_risk", SECURITY_SET,
        "HIPAA risk analysis and risk management",
        r"\b(risk analysis|risk assessment|threats? and vulnerabilities|risk management)\b",
        federal=[C_RISK],
        why="The current Security Rule requires an accurate and thorough assessment of risks and vulnerabilities to ePHI.",
        severity="high",
        action="Document a risk analysis covering all ePHI and use its results to select and implement risk-management measures."
    ),
    make_rule(
        "security_official", SECURITY_SET,
        "Assigned security responsibility",
        r"\b(security official|security officer|information security officer|CISO)\b",
        federal=[C_SECURITY_OFFICIAL],
        why="The Security Rule requires identification of a security official responsible for required policies and procedures.",
        severity="medium",
        action="Identify the responsible security official in writing and define the role's accountability."
    ),
    make_rule(
        "written_security_docs", SECURITY_SET,
        "Written security policies and six-year compliance documentation",
        r"\b(written polic|document(?:ation|ed|ation)|records? retained|six years|6 years)\b",
        federal=[C_WRITTEN_SECURITY, C_SECURITY_DOCS],
        texas=[C_LOCAL_POLICY_RETENTION, C_LOCAL_HOLD],
        layer="texas_local_government", law="HIPAA documentation and Texas local-government records law",
        why="HIPAA requires written Security Rule policies and six-year retention of required compliance documentation; local policy records also follow the adopted local schedule and holds.",
        severity="high",
        action="Specify the applicable HIPAA documentation retention period and preserve records under the local schedule and any active hold."
    ),
    make_rule(
        "ehr_us_storage", ALL_TYPES,
        "Texas electronic-health-record location and safeguards",
        r"\b(United States|U\.S\.|territory of the United States|data location|cloud|administrative safeguards|physical safeguards|technical safeguards)\b",
        texas=[C_EHR_US, C_EHR_SAFEGUARDS],
        layer="texas_privacy_ai", law="Texas Health & Safety Code ch. 183",
        why="Texas law requires covered entities to keep controlled electronic health records in the United States and protect their confidentiality, integrity, and availability; the storage provision applies from 2026-01-01.",
        severity="high",
        action="Document the U.S.-storage requirement, including cloud and subcontracted storage, and confirm safeguards for the EHR environment."
    ),
    make_rule(
        "ehr_role_limitation", {"privacy_manual", "authentication", "workstation", "audit", "records"},
        "Texas EHR access limited to work duties",
        r"\b(role[- ]based|minimum necessary|least privilege|need to know|authorized access|job function)\b",
        texas=[C_EHR_ROLE],
        layer="texas_privacy_ai", law="Texas Health & Safety Code ch. 183",
        why="Texas EHR law limits access to people who need the information for duties related to treatment, payment, or health care operations.",
        severity="high",
        action="Tie EHR permissions to documented job duties and review access when duties change."
    ),
    make_rule(
        "privacy_minimum", {"privacy_manual", "baa"},
        "Minimum-necessary access and disclosures where applicable",
        r"\b(minimum necessary|minimum-necessary|limit(?:ed|ing)? access|minimum amount)\b",
        federal=[C_MINIMUM_NECESSARY],
        why="The Privacy Rule requires reasonable efforts to limit workforce access consistent with identified duties and permitted access conditions.",
        severity="high",
        action="State how workforce access and applicable non-treatment uses or disclosures are limited to the minimum necessary."
    ),
    make_rule(
        "privacy_safeguards", {"privacy_manual"},
        "Privacy safeguards and complaints",
        r"\b(privacy safeguard|complaint process|privacy complaint|complaints concerning|privacy officer)\b",
        federal=[C_PRIVACY_SAFEGUARDS, C_PRIVACY_COMPLAINTS],
        why="The Privacy Rule requires appropriate safeguards and a process for individuals to complain about privacy policies or compliance.",
        severity="medium",
        action="Describe safeguards and how individuals may submit and have privacy complaints documented and resolved."
    ),
    make_rule(
        "privacy_patient_rights", {"privacy_manual", "records"},
        "Patient access rights and privacy practices",
        r"\b(right of access|patient access|inspect(?:ion)? and cop(?:y|ies)|designated record set|access request)\b",
        federal=[C_HIPAA_ACCESS_30],
        texas=[C_TEXAS_ACCESS],
        layer="texas_privacy_ai", law="HIPAA Privacy Rule and Texas Health & Safety Code ch. 181",
        why="The policy should reconcile the federal access process with Texas's 15-business-day electronic-record rule where the provider's system can fulfill the request.",
        severity="high",
        action="State the applicable deadline and process for access, including written requests under Texas law and any shorter applicable deadline."
    ),
    make_rule(
        "texas_training", {"privacy_manual", "sanctions"},
        "Texas medical-privacy training and completion records",
        r"\b(training|trained|education|completion statement|training records)\b",
        texas=[C_TEXAS_TRAINING],
        layer="texas_privacy_ai", law="Texas Health & Safety Code ch. 181",
        why="Texas law requires covered-entity employees to complete applicable privacy training within 90 days of hire and requires a signed completion statement retained six years.",
        severity="medium",
        action="Include the Texas 90-day deadline and signed completion-record retention, alongside any other applicable training rules."
    ),
    make_rule(
        "sanction_security", {"sanctions"},
        "Security sanctions for workforce noncompliance",
        r"\b(sanction|disciplin|corrective action|consequence|termination)\b",
        federal=[C_SECURITY_SANCTION],
        why="HIPAA requires appropriate sanctions for workforce members who fail to comply with security policies and procedures.",
        severity="high",
        action="Define a fair, documented process for applying appropriate sanctions to security-policy violations."
    ),
    make_rule(
        "sanction_privacy", {"sanctions", "privacy_manual"},
        "Privacy sanctions",
        r"\b(privacy sanction|sanction.*privacy|privacy polic.*disciplin|privacy violation.*consequence)\b",
        federal=[C_PRIVACY_SANCTION],
        why="The HIPAA Privacy Rule separately requires appropriate sanctions for violations of privacy policies and procedures.",
        severity="medium",
        action="Address privacy as well as security violations in the workforce-sanctions framework."
    ),
    make_rule(
        "unique_user_id", {"authentication"},
        "Unique user identification",
        r"\b(unique (?:user )?(?:id|identifier|identification)|individual user account|named user account|no shared account)\b",
        federal=[C_UNIQUE_ID],
        why="The current Security Rule requires unique user identification for identifying and tracking user identity.",
        severity="high",
        action="Require a unique identifier for each user and prohibit shared credentials except for tightly controlled documented exceptions."
    ),
    make_rule(
        "authentication", {"authentication"},
        "Identity authentication",
        r"\b(authenticat|verify identity|credential verification|password|passphrase)\b",
        federal=[C_AUTH],
        why="The current Security Rule requires verification that a person seeking access is the person claimed.",
        severity="high",
        action="Describe authentication controls, credential safeguards, and procedures for suspected credential compromise."
    ),
    make_rule(
        "access_authorization", {"authentication", "workstation"},
        "Role-based access authorization and emergency access",
        r"\b(role[- ]based|access authorization|access rights|privileged access|emergency access)\b",
        federal=[C_ACCESS_CONTROL],
        texas=[C_EHR_ROLE],
        layer="texas_privacy_ai", law="HIPAA Security Rule and Texas Health & Safety Code ch. 183",
        why="Access controls must limit ePHI access to granted rights; Texas separately ties EHR access to work duties.",
        severity="high",
        action="Document approval, role-based provisioning, periodic review, emergency access, and prompt removal of access."
    ),
    make_rule(
        "automatic_logoff", {"authentication", "workstation"},
        "Session termination after inactivity",
        r"\b(automatic logoff|auto(?:matic)? log[- ]?out|inactivity timeout|session timeout)\b",
        federal=[C_AUTOLOGOFF],
        why="The current HIPAA Security Rule includes an addressable automatic-logoff implementation specification.",
        severity="medium",
        action="Set and document an inactivity timeout that is reasonable for the system and care setting."
    ),
    make_rule(
        "audit_controls", {"audit"},
        "Technical audit controls",
        r"\b(audit log|audit trail|audit control|system log|logging|log retention)\b",
        federal=[C_AUDIT, C_ACTIVITY_REVIEW],
        texas=[C_LOCAL_SECURITY_LOGS],
        layer="texas_local_government", law="HIPAA Security Rule and Texas local-government records schedule",
        why="HIPAA requires mechanisms that record and examine system activity and regular review; Texas's local schedule lists security logs as local records.",
        severity="high",
        action="Identify systems and events logged, responsibilities, review frequency, escalation, and retention under the local schedule."
    ),
    make_rule(
        "audit_review", {"audit"},
        "Regular activity-log review",
        r"\b(review.*log|log.*review|access report|security incident tracking|audit review)\b",
        federal=[C_ACTIVITY_REVIEW],
        why="The existing HIPAA Security Rule requires regular review of information-system activity records.",
        severity="high",
        action="Specify who reviews relevant logs, how often, what exceptions are investigated, and how review is documented."
    ),
    make_rule(
        "workstation_controls", {"workstation"},
        "Workstation use and physical security",
        r"\b(workstation|screen lock|privacy screen|physical security|secure area|remote work|mobile device)\b",
        federal=[C_WORKSTATION, C_PHYSICAL],
        why="HIPAA requires workstation-use policies and physical safeguards restricting workstation access to authorized users.",
        severity="high",
        action="Cover permitted functions, surroundings, unattended sessions, mobile/off-site workstations, and authorized physical access."
    ),
    make_rule(
        "device_disposal", {"workstation"},
        "Device disposal and media sanitization",
        r"\b(disposal|destroy|sanitiz|wipe|erase|media re[- ]use|re-use|decommission)\b",
        federal=[C_DISPOSAL, C_MEDIA_REUSE],
        why="HIPAA requires procedures for final disposition of ePHI and removal of ePHI before media are reused.",
        severity="high",
        action="Specify approved sanitization or destruction, verification, custody, and documentation before reuse or disposal."
    ),
    make_rule(
        "baa_satisfactory_assurances", {"baa"},
        "Business-associate satisfactory assurances and written arrangement",
        r"\b(satisfactory assurances|business associate agreement|BAA|written arrangement)\b",
        federal=[C_BAA_SAFEGUARDS, C_BAA_TERMS],
        why="A covered entity must obtain satisfactory assurances and document the business-associate arrangement in writing.",
        severity="high",
        action="Confirm the agreement requires applicable Security Rule compliance and appropriately safeguards ePHI."
    ),
    make_rule(
        "baa_subcontractors", {"baa"},
        "Business-associate subcontractor protections",
        r"\b(subcontractor|downstream vendor|subcontract)\b",
        federal=[C_BAA_SUBCONTRACTORS],
        why="Business-associate agreements must require applicable subcontractor agreements for subcontractors handling ePHI.",
        severity="high",
        action="Require the business associate to bind relevant subcontractors to applicable HIPAA safeguards and flow-down terms."
    ),
    make_rule(
        "baa_incidents", {"baa"},
        "Business-associate security-incident and breach reporting",
        r"\b(report|notify|notification|security incident|breach)\b",
        federal=[C_BAA_REPORT],
        why="The agreement must require reporting of known security incidents, including breaches of unsecured PHI.",
        severity="high",
        action="Specify practical incident-reporting channels and contract deadlines that preserve the covered entity's ability to meet its legal deadlines."
    ),
    make_rule(
        "breach_investigation", {"breach"},
        "Breach presumption and documented risk assessment",
        r"\b(risk assessment|risk analysis|low probability|compromised|breach presumption|four factors)\b",
        federal=[C_RISK_ASSESSMENT_BREACH],
        why="An impermissible use or disclosure is presumed to be a breach unless the covered entity documents a low probability of compromise under the applicable rule.",
        severity="high",
        action="Require a documented, fact-specific assessment and retain the basis for any no-notice determination."
    ),
    make_rule(
        "breach_federal_deadline", {"breach"},
        "HIPAA individual breach-notice deadline",
        r"\b(notify|notification|notice|breach)\b",
        federal=[C_BREACH_60],
        why="HIPAA requires notice without unreasonable delay and imposes a 60-calendar-day outside limit after discovery, subject to the rule's exceptions.",
        severity="high",
        action="State the 60-calendar-day outer limit, prompt-action obligation, discovery rule, and applicable law-enforcement delay procedure.",
        deadline={"context": r"\b(breach|notify|notification|notice)\b", "max": 60, "unit": r"(?:calendar\s+)?days?"},
        category="conflict"
    ),
    make_rule(
        "breach_content", {"breach"},
        "Required breach-notice content",
        r"\b(what happened|date of breach|date of discovery|types of information|steps.*protect|contact procedures|toll[- ]free)\b",
        federal=[C_BREACH_CONTENT],
        why="HIPAA requires specified content in individual notices, including a description of what happened and relevant dates when known.",
        severity="medium",
        action="List the required notice elements and ensure notices use plain language and provide contact procedures."
    ),
    make_rule(
        "breach_media", {"breach"},
        "HIPAA media notice threshold",
        r"\b(media|prominent media|500 residents|500 or more)\b",
        federal=[C_BREACH_MEDIA],
        why="HIPAA requires notice to prominent media outlets when a breach affects more than 500 residents of a state or jurisdiction.",
        severity="medium",
        action="Include the media-notice trigger and assign responsibility for determining resident counts."
    ),
    make_rule(
        "breach_secretary", {"breach"},
        "HHS Secretary reporting for breaches affecting fewer than 500 people",
        r"\b(secretary|HHS|OCR|annual log|annual report|60 days after.*calendar year)\b",
        federal=[C_BREACH_SECRETARY],
        why="For breaches involving fewer than 500 individuals, HIPAA requires a log and annual reporting within 60 days after the calendar year ends.",
        severity="medium",
        action="Describe the small-breach log and annual submission process, as well as contemporaneous reporting for larger breaches."
    ),
    make_rule(
        "breach_texas_notice", {"breach"},
        "Texas sensitive-personal-information notice",
        r"\b(Texas|Texas law|sensitive personal information|60th day|60 days)\b",
        texas=[C_TX_BREACH],
        layer="texas_privacy_ai", law="Texas Business & Commerce Code ch. 521",
        why="Texas law independently requires notice of a covered system-security breach without unreasonable delay and no later than 60 days after determination.",
        severity="high",
        action="Address Texas notice duties separately from HIPAA, including the applicable trigger, individuals, and law-enforcement delay."
    ),
    make_rule(
        "breach_texas_ag", {"breach"},
        "Texas Attorney General breach report",
        r"\b(attorney general|Texas attorney general|250 residents|30th day|30 days)\b",
        texas=[C_TX_AG],
        layer="texas_privacy_ai", law="Texas Business & Commerce Code § 521.053(i)",
        why="A breach affecting at least 250 Texas residents requires electronic notice to the Texas Attorney General within 30 days after determination.",
        severity="high",
        action="Add a threshold check, 30-day reporting deadline, required report contents, and an accountable reporting owner.",
        deadline={"context": r"\b(attorney general|Texas attorney general|AG report|250 residents)\b", "max": 30, "unit": r"(?:calendar\s+)?days?"},
        category="conflict"
    ),
    make_rule(
        "incident_response", {"incident", "breach"},
        "Security-incident identification, response, mitigation, and documentation",
        r"\b(identify|detect|respond|mitigat|document|investigat|root cause|eradicate|incident)\b",
        federal=[C_INCIDENT, C_INCIDENT_RESPONSE],
        why="The current Security Rule requires policies and procedures to address incidents, including identification, response, practicable mitigation, and documentation.",
        severity="high",
        action="Define reporting, triage, containment, mitigation, documentation, escalation, and post-incident review."
    ),
    make_rule(
        "texas_cyber_48", {"incident"},
        "Texas local-government cybersecurity incident report within 48 hours",
        r"\b(cybersecurity incident|cyber incident|Texas Cyber Command|command)\b",
        texas=[C_LOCAL_GOV, C_TX_CYBER_REPORT, C_TX_CYBER_48],
        layer="texas_local_government", law="Texas Government Code § 2063.302",
        why="A hospital district is a special-purpose local government; if it owns, licenses, or maintains covered computerized data, it must report a cybersecurity incident to the command within 48 hours of discovery.",
        severity="high",
        action="Add the separate Texas Cyber Command report, 48-hour clock, internal escalation, and applicable command-rule reporting steps.",
        deadline={"context": r"\b(cybersecurity incident|cyber incident|command|Texas Cyber Command)\b", "max": 48, "unit": r"hours?"},
        category="conflict"
    ),
    make_rule(
        "texas_cyber_recovery", {"incident"},
        "Texas post-recovery cybersecurity incident report",
        r"\b(eradication|closure|recovery|cause analysis|root cause|Texas Cyber Command|command)\b",
        texas=[C_LOCAL_GOV, C_TX_CYBER_RECOVERY],
        layer="texas_local_government", law="Texas Government Code § 2063.302",
        why="After eradication, closure, and recovery, a local government must submit incident details and cause analysis within 10 business days.",
        severity="high",
        action="Include the post-recovery report and assign responsibility for documenting the cause and submitting it on time."
    ),
    make_rule(
        "backup_exact", {"backup"},
        "Retrievable exact copies of ePHI",
        r"\b(exact retrievable|retrievable exact|backup|back-up|restore|restoration)\b",
        federal=[C_BACKUP, C_RECOVERY],
        why="The current HIPAA contingency specifications require retrievable exact copies of ePHI and procedures to restore lost data.",
        severity="high",
        action="Specify backup scope, retrieval, restoration procedures, responsibilities, and verification that copies are usable."
    ),
    make_rule(
        "backup_systems", {"backup"},
        "Backup and preservation of systems and records",
        r"\b(system backup|backup.*system|offline backup|immutable|backup copy|restore test)\b",
        federal=[C_BACKUP],
        texas=[C_CAH_RECORD_AVAILABILITY],
        layer="texas_privacy_ai", law="HIPAA Security Rule and CAH conditions of participation",
        why="HIPAA requires retrievable ePHI copies; CAH emergency planning must preserve confidentiality and availability of patient documentation.",
        severity="high",
        action="Cover backup scope, secure storage, restoration testing, and continuity of access to clinical documentation."
    ),
    make_rule(
        "contingency_plan", {"contingency"},
        "Written contingency and emergency-mode procedures",
        r"\b(contingency|disaster recovery|emergency mode|emergency operation|business continuity|downtime)\b",
        federal=[C_CONTINGENCY, C_EMERGENCY_MODE],
        texas=[C_CAH_PLAN, C_CAH_EMERGENCY, C_CAH_EXERCISE],
        layer="texas_privacy_ai", law="HIPAA Security Rule and CAH conditions of participation",
        why="HIPAA requires contingency procedures; a CAH must maintain an all-hazards plan, review it at least every two years, and test it at least twice yearly.",
        severity="high",
        action="Include an all-hazards risk assessment, emergency mode, continuity, recovery, communications, responsibilities, and CAH-required exercise cadence."
    ),
    make_rule(
        "contingency_records", {"contingency"},
        "Clinical-record availability during emergencies",
        r"\b(patient information|medical records|clinical records|availability of records|downtime|emergency documentation)\b",
        texas=[C_CAH_RECORD_AVAILABILITY],
        layer="texas_privacy_ai", law="CAH conditions of participation",
        why="The CAH must plan for medical documentation that preserves patient information, protects confidentiality, and maintains availability.",
        severity="high",
        action="Define downtime documentation, access to essential records, reconciliation, and protection of confidentiality during recovery."
    ),
    make_rule(
        "records_retention", {"records"},
        "Texas hospital record retention and litigation hold",
        r"\b(retention|retain|destroy|destruction|10 years|21st birthday|20th birthday|litigation hold)\b",
        federal=[C_CAH_RETENTION],
        texas=[C_HOSPITAL_RETENTION, C_HOSPITAL_MINOR_RETENTION,
               C_LOCAL_HEALTH_RECORD_RETENTION, C_LOCAL_HOLD],
        layer="texas_local_government", law="Texas hospital and local-government records law",
        why="The corpus includes a hospital statute and Local Schedule HR with different age cutoffs; the longer schedule minimum and any hold must be evaluated before destruction.",
        severity="high",
        action="Use the applicable hospital, CAH, RHC, and local schedule periods; apply the longer applicable minimum and suspend destruction during a hold.",
        needs=True
    ),
    make_rule(
        "rhc_retention", {"records"},
        "Rural health clinic record retention",
        r"\b(rural health clinic|RHC|clinic records|clinic retention)\b",
        texas=[C_RHC_RETENTION],
        layer="texas_local_government", law="Texas Local Schedule HR",
        why="The supplied local schedule specifies a seven-year period for Medicare-certified rural health clinic records.",
        severity="high",
        action="Confirm the clinic's certification and use the applicable RHC retention period, while applying any longer requirement."
    ),
    make_rule(
        "records_access", {"records"},
        "Texas electronic health-record access deadline",
        r"\b(15 business days|business day|electronic health record|access request|written request)\b",
        federal=[C_HIPAA_ACCESS_30],
        texas=[C_TEXAS_ACCESS],
        layer="texas_privacy_ai", law="HIPAA Privacy Rule and Texas Health & Safety Code § 181.102",
        why="Texas requires qualifying electronic records within 15 business days after a written request; federal access timing and applicable exceptions also matter.",
        severity="high",
        action="State the 15-business-day Texas deadline for qualifying EHR requests and preserve any shorter deadline imposed by other law."
    ),
    make_rule(
        "records_ch183_storage", {"records", "backup", "contingency", "workstation"},
        "U.S. storage and access controls for electronic health records",
        r"\b(United States|U\.S\.|cloud|data location|role[- ]based|authorized access|encryption)\b",
        texas=[C_EHR_US, C_EHR_ROLE, C_EHR_SAFEGUARDS],
        layer="texas_privacy_ai", law="Texas Health & Safety Code ch. 183",
        why="Chapter 183 requires U.S.-located EHR storage, access limited to work duties, and reasonable safeguards.",
        severity="high",
        action="Address geographic storage, vendor and cloud controls, role-based access, and safeguards for EHR data."
    ),
    make_rule(
        "local_records_policy", ALL_TYPES,
        "Retention of policy and procedure records under the local schedule",
        r"\b(records management|retention schedule|records retention|policy and procedure documentation|destruction hold)\b",
        texas=[C_LOCAL_POLICY_RETENTION, C_LOCAL_HOLD],
        layer="texas_local_government", law="Texas local-government records law",
        why="District policy and procedure documents are local-government records; the adopted schedule and holds govern their disposition.",
        severity="medium",
        action="Assign the policy to the records-control schedule and retain it through the superseded/discontinued period and any applicable hold."
    ),
    make_rule(
        "records_confidential_public", {"privacy_manual", "breach", "records", "baa"},
        "Public-information requests and protected health information",
        r"\b(Public Information Act|public information|Chapter 552|552\.|public records|confidentiality)\b",
        texas=[C_PIA_SCOPE, C_PIA_PHI],
        layer="texas_local_government", law="Texas Public Information Act",
        why="District records can be public information, but protected health information is excluded from public disclosure under the cited provision.",
        severity="medium",
        action="Explain referral of public-information requests to the records officer and separation/redaction of confidential patient information."
    ),
    make_rule(
        "part2_applicability", {"privacy_manual", "baa", "breach", "records"},
        "Conditional applicability of 42 CFR part 2",
        r"\b(SUD|substance use disorder|42\s*CFR\s*part\s*2|part 2 records)\b",
        federal=[C_PART2_PROGRAM],
        texas=[],
        layer="federal", law="42 CFR Part 2",
        applies="unclear",
        why="Part 2 applies only if the relevant program and records meet its federal-assistance and program definitions; that fact is not established by a policy title.",
        severity="low",
        action="Document whether the district operates a federally assisted Part 2 program and identify affected records, recipients, and workflows.",
        needs=True,
        conditional="sud"
    ),
    make_rule(
        "part2_security_scope", {"privacy_manual", "baa", "workstation", "backup", "contingency"},
        "Part 2 security requirements and HIPAA overlap",
        r"\b(SUD|substance use disorder|42\s*CFR\s*part\s*2|part 2 records)\b",
        federal=[C_PART2_SECURITY, C_PART2_SECURITY_SCOPE],
        layer="federal", law="42 CFR Part 2 and HIPAA",
        applies="unclear",
        why="Part 2 has its own record-security requirements; the 2024 final rule states it did not extend the HIPAA Security Rule to Part 2-only programs.",
        severity="medium",
        action="Separate duties applicable because the district is a HIPAA covered entity from duties applicable to any Part 2 program or lawful holder.",
        needs=True,
        conditional="sud"
    ),
    make_rule(
        "part2_breach", {"breach"},
        "Part 2 breach-notification overlap",
        r"\b(SUD|substance use disorder|42\s*CFR\s*part\s*2|part 2 records)\b",
        federal=[C_PART2_BREACH],
        layer="federal", law="42 CFR Part 2 and HIPAA Breach Notification Rule",
        applies="unclear",
        why="Part 2 programs must apply the HIPAA breach-notification provisions to breaches of unsecured Part 2 records; applicability depends on program status.",
        severity="high",
        action="If applicable, integrate Part 2 breach workflows with HIPAA notice duties while identifying which entity is responsible for each notice.",
        needs=True,
        conditional="sud"
    ),
    make_rule(
        "part2_access", {"records"},
        "Part 2 patient-access distinction",
        r"\b(SUD|substance use disorder|42\s*CFR\s*part\s*2|part 2 records)\b",
        federal=[C_PART2_ACCESS],
        layer="federal", law="42 CFR Part 2",
        applies="unclear",
        why="Part 2 does not itself require a Part 2 program to provide access, although HIPAA access rights can apply to covered-entity records in a designated record set.",
        severity="medium",
        action="Distinguish Part 2 access rules from HIPAA access obligations for records held by the covered entity.",
        needs=True,
        conditional="sud"
    ),
    make_rule(
        "ai_tx_health_record", {"privacy_manual", "authentication", "audit", "records"},
        "Texas clinical AI review and patient disclosure",
        r"\b(artificial intelligence|\bAI\b|algorithm|automated decision)\b",
        texas=[C_AI_REVIEW, C_AI_DISCLOSURE],
        layer="texas_privacy_ai", law="Texas Health & Safety Code § 183.005",
        why="When a practitioner uses AI diagnostically, Texas requires practitioner review of AI-created records and disclosure of the use to patients.",
        severity="high",
        action="If clinical AI is used, define practitioner review and patient disclosure workflows and preserve the resulting records.",
        needs=True,
        conditional="ai"
    ),
    make_rule(
        "ai_local_notice", {"privacy_manual", "authentication", "audit", "records"},
        "Texas local-government notice for certain AI systems",
        r"\b(artificial intelligence|\bAI\b|algorithm|automated decision)\b",
        texas=[C_LOCAL_GOV, C_TX_AI_NOTICE],
        layer="texas_privacy_ai", law="Texas Government Code § 2054.711",
        why="A local government using an AI system that is public-facing or controls a consequential decision must include a standardized notice on related applications, websites, and public computer systems.",
        severity="medium",
        action="Assess whether the system is public-facing or a controlling factor in a consequential decision and, if so, use the required notice form.",
        needs=True,
        conditional="ai"
    ),
]


def rule_is_relevant(rule, detected, text):
    keys = {key for key, _ in detected}
    if not rule["types"].intersection(keys):
        return False
    if rule["conditional"] == "sud":
        return True
    if rule["conditional"] == "ai":
        return bool(AI_TERMS.search(text))
    return True


def scan_deadline(rule, text):
    spec = rule.get("deadline")
    if not spec:
        return None
    context = re.compile(spec["context"], re.I)
    time_re = re.compile(
        r"\b(\d{1,4})\s*(calendar\s+|business\s+)?(" + spec["unit"] + r")\b",
        re.I
    )
    for m in time_re.finditer(text):
        line_start = text.rfind("\n", 0, m.start()) + 1
        line_end = text.find("\n", m.end())
        if line_end < 0:
            line_end = len(text)
        line = text[line_start:line_end]
        if context.search(line) and int(m.group(1)) > spec["max"]:
            return m
    return None


def cite_lists(rule):
    federal = filtered_citations(rule["federal"])
    texas = filtered_citations(rule["texas"])
    for item in filtered_citations(rule["federal"] + rule["texas"]):
        if item["source_id"].startswith("L1-"):
            if item not in federal:
                federal.append(item)
        else:
            if item not in texas:
                texas.append(item)
    return federal, texas


def finding_from_rule(rule, text, heading, matched, override=None, override_match=None):
    quote = plan_quote(text, override_match or matched, heading)
    if not quote and text.strip():
        quote = plan_quote(text, None, heading)
    category, severity, analysis = override if override else (
        rule["category"] or "consistent",
        "none",
        "The policy addresses this topic. The cited requirement is consistent with the practice described, subject to implementation and the full legal text."
    )
    federal, texas = cite_lists(rule)
    if not federal and not texas:
        return None
    return {
        "id": "",
        "topic": rule["topic"],
        "plan_quote": quote,
        "category": category,
        "severity": severity,
        "analysis": analysis[:1200],
        "federal_citations": federal,
        "texas_citations": texas,
        "recommended_action": rule["action"],
        "needs_attorney": bool(rule["needs"]),
    }


def make_findings(text, detected, heading):
    findings = []
    applicable = []
    attorney = []
    used_keys = set()
    selected_rules = [r for r in RULES if rule_is_relevant(r, detected, text)]

    for rule in selected_rules:
        evidence_match = re.search(rule["evidence"], text, re.I)
        if rule["conditional"] == "sud" and not SUD_TERMS.search(text):
            evidence_match = None
        elif rule["conditional"] == "ai" and not AI_TERMS.search(text):
            continue

        wrong_match = scan_deadline(rule, text)
        if wrong_match:
            detail = (
                "The policy states a numerical deadline longer than the cited legal maximum. "
                "The longer deadline should not be used for this reporting duty."
            )
            item = finding_from_rule(
                rule, text, heading, evidence_match,
                override=("conflict", "high", detail),
                override_match=wrong_match,
            )
            if item:
                findings.append(item)
        elif evidence_match:
            item = finding_from_rule(rule, text, heading, evidence_match)
            if item:
                findings.append(item)
        else:
            # Applicability questions are not treated as a legal violation.
            if rule["conditional"] == "sud":
                category = "applicability_question"
                severity = "low"
                analysis = (
                    "The document does not identify whether a federally assisted Part 2 program or "
                    "covered Part 2 records are involved. The rule is conditional, not assumed to apply."
                )
            else:
                category = "gap"
                severity = rule["severity"]
                analysis = (
                    "No matching policy language was found for this requirement. The quoted heading "
                    "identifies the policy being reviewed; absence from this document is not proof of "
                    "noncompliance elsewhere."
                )
            item = finding_from_rule(
                rule, text, heading, None,
                override=(category, severity, analysis),
            )
            if item:
                findings.append(item)

        if rule["key"] not in used_keys:
            used_keys.add(rule["key"])
            valid = filtered_citations(rule["federal"] + rule["texas"])
            if valid:
                cite0 = valid[0]
                applicable.append({
                    "law": rule["law"],
                    "layer": rule["layer"],
                    "applies": rule["applies"],
                    "status": rule["status"],
                    "why": rule["why"],
                    "citation": cite0,
                })

        if rule["needs"]:
            issue = {
                "issue": rule["topic"],
                "why": rule["why"],
                "citations": filtered_citations(rule["federal"] + rule["texas"]),
            }
            if issue["citations"]:
                attorney.append(issue)

    # A distinct, explicit note prevents NPRM recommendations from being
    # misreported as current law.
    if SECURITY_TYPES.intersection({k for k, _ in detected}):
        proposed_match = re.search(
            r"\b(MFA|multi[- ]factor|72\s*hours?|48\s*hours?|penetration test|annual compliance audit)\b",
            text, re.I
        )
        if proposed_match:
            proposal_cites = filtered_citations([C_PROPOSED_MFA, C_PROPOSED_STATUS])
            if proposal_cites:
                findings.append({
                    "id": "",
                    "topic": "Proposed HIPAA Security Rule changes (not current law)",
                    "plan_quote": plan_quote(text, proposed_match, heading),
                    "category": "applicability_question",
                    "severity": "low",
                    "analysis": (
                        "The document mentions a security measure also discussed in the 2025 HIPAA "
                        "Security Rule NPRM. That NPRM is proposed only and is not binding current law; "
                        "this finding does not treat it as a present requirement."
                    ),
                    "federal_citations": proposal_cites,
                    "texas_citations": [],
                    "recommended_action": (
                        "Keep any such control as an organizational choice if desired; do not describe "
                        "the NPRM proposal as current law without checking for a later final rule."
                    ),
                    "needs_attorney": True,
                })
                applicable.append({
                    "law": "Proposed HIPAA Security Rule NPRM",
                    "layer": "federal",
                    "applies": "unclear",
                    "status": "proposed",
                    "why": "The cited security enhancements are proposals only and are not binding current law.",
                    "citation": proposal_cites[0],
                })
                attorney.append({
                    "issue": "Whether to prepare for proposed HIPAA Security Rule changes",
                    "why": "The NPRM is not in force; verify the status of any later final rule before treating a proposal as mandatory.",
                    "citations": proposal_cites,
                })

    # Upcoming HIPAA access-rule amendments have a future effective/compliance
    # date, so they are not treated as current requirements.
    if any(k == "records" for k, _ in detected):
        access_match = re.search(r"\b(30\s*(?:calendar\s+)?days?|15\s*days?)\b", text, re.I)
        if access_match:
            fc = filtered_citations([C_ACCESS_FUTURE])
            if fc:
                findings.append({
                    "id": "",
                    "topic": "Upcoming HIPAA access-timing amendment",
                    "plan_quote": plan_quote(text, access_match, heading),
                    "category": "applicability_question",
                    "severity": "low",
                    "analysis": (
                        "A final HIPAA Privacy Rule amendment is scheduled to take effect in 2027, "
                        "after this program's current date. This note is prospective and does not "
                        "treat the amendment as presently effective."
                    ),
                    "federal_citations": fc,
                    "texas_citations": [],
                    "recommended_action": (
                        "Calendar the final rule's compliance date and update the access workflow by "
                        "then, while meeting any shorter currently applicable Texas deadline."
                    ),
                    "needs_attorney": True,
                })
                applicable.append({
                    "law": "2026 HIPAA Privacy Rule final amendment",
                    "layer": "federal",
                    "applies": "yes",
                    "status": "final_not_yet_effective",
                    "why": "The final amendment has a future effective and compliance date; it is not a current deadline on 2026-12-13.",
                    "citation": fc[0],
                })
                attorney.append({
                    "issue": "Transition to the final HIPAA access-timing amendment",
                    "why": "Confirm effective and compliance dates and reconcile them with Texas's shorter electronic-record access deadline.",
                    "citations": fc,
                })

    # Add conditional Part 2 review where the document has a relevant type but
    # no Part 2 terminology. This is an applicability question, not a finding
    # that the district operates such a program.
    if not SUD_TERMS.search(text):
        relevant_part2 = [
            r for r in selected_rules
            if r["conditional"] == "sud"
        ]
        if relevant_part2:
            part2_rule = relevant_part2[0]
            item = finding_from_rule(
                part2_rule, text, heading, None,
                override=(
                    "applicability_question", "low",
                    "The policy does not say whether the district operates a federally assisted "
                    "substance-use-disorder program. Part 2 applicability depends on program and "
                    "record facts, not the policy title."
                ),
            )
            if item:
                findings.append(item)
                attorney.append({
                    "issue": "Whether 42 CFR Part 2 applies to this district's records or program",
                    "why": "The district's program-level federal-assistance and program-status facts are not established in the policy text.",
                    "citations": filtered_citations([C_PART2_PROGRAM]),
                })

    # Limit repetitive findings and applicable rules while preserving order.
    findings = findings[:30]
    applicable = applicable[:25]
    attorney = attorney[:20]
    for index, item in enumerate(findings, 1):
        item["id"] = f"F{index}"
    return findings, applicable, attorney


def build_output(text):
    detected = detect_types(text)
    heading = fallback_heading(text, detected)

    if not text.strip():
        summary = (
            "The input document is empty. No policy type or substantive practice could be identified. "
            "No document-based findings can be made."
        )
        entity_analysis = (
            "The stated review scope is a Texas hospital district that is a HIPAA covered entity and "
            "operates a critical access hospital and rural health clinic. This empty input provides no "
            "document-specific facts to assess; Part 2 applicability remains conditional."
        )
        return {
            "document_summary": summary,
            "entity_type_analysis": entity_analysis,
            "applicable_rules": [],
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": [
                "The input is empty, so no policy type or document practice can be assessed."
            ],
            "disclaimer": DISCLAIMER,
        }

    if not detected:
        first = heading or "No identifiable policy heading was found."
        summary = (
            "The document could not be reliably classified as one of the eleven supported policy types. "
            f"The available text begins with or is headed by: {first[:240]}. "
            "Only the entity and legal scope can be described; no type-specific compliance findings are generated."
        )
        entity_analysis = (
            "The stated scope is a Texas hospital district, a political subdivision and local government, "
            "operating a critical access hospital and rural health clinic and acting as a HIPAA covered entity. "
            "Texas's TRAIGA definition of governmental entity expressly excludes a hospital district; separate "
            "Texas Government Code provisions use a broader local-government definition. Whether a federally "
            "assisted substance-use-disorder program exists is fact-dependent."
        )
        return {
            "document_summary": summary,
            "entity_type_analysis": entity_analysis,
            "applicable_rules": [],
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": [
                "The document does not identify one of the eleven supported policy types; type-specific requirements cannot be selected reliably.",
                "The corpus does not establish the district's exact enabling act, current program structure, or whether it operates a federally assisted Part 2 program."
            ],
            "disclaimer": DISCLAIMER,
        }

    findings, applicable, attorney = make_findings(text, detected, heading)
    labels = [label for _, label in detected]
    summary = (
        "The document was classified as: " + "; ".join(labels) + ". "
        f"The checker found {len(findings)} document-based requirement observations, including missing-topic "
        "checks and any explicit deadline conflicts detected by deterministic text matching. "
        "These findings do not certify compliance or assess implementation outside the submitted text."
    )
    entity_analysis = (
        "The review scope identifies the entity as a Texas hospital district, political subdivision, "
        "HIPAA covered entity, critical access hospital, and operator of a rural health clinic. The Texas "
        "Local Government Code definition includes special-purpose districts, supporting local-government "
        "records and incident-reporting analysis. The supplied TRAIGA definition of governmental entity "
        "expressly excludes hospital districts, while other Texas Government Code provisions separately "
        "refer to local governments. Part 2 applies only if the district's program and records meet its "
        "federal-assistance and program tests; that status cannot be inferred from the entity label alone."
    )

    not_in_corpus = [
        "The corpus is a set of retrieved excerpts, not the complete or official current text of every cited law; verify each conclusion against official current sources.",
        "The corpus does not establish the district's exact enabling act, county population, current district boundaries, or whether any contingent successor district has been created.",
        "The corpus does not provide the complete Texas records schedules or every specialty-specific retention rule; the specific record series and any applicable amendments must be verified.",
        "The corpus does not provide the full text of all Texas Government Code Chapter 2054 AI provisions or implementing rules; do not infer unquoted duties.",
        "A policy review cannot establish whether systems, vendors, workforce practices, or operational controls actually implement the written policy."
    ]
    return {
        "document_summary": summary,
        "entity_type_analysis": entity_analysis,
        "applicable_rules": applicable,
        "findings": findings,
        "attorney_review": attorney,
        "not_in_corpus": not_in_corpus,
        "disclaimer": DISCLAIMER,
    }


def main():
    if len(sys.argv) != 2:
        obj = {
            "document_summary": "No policy document was supplied, so no policy type or practice could be assessed.",
            "entity_type_analysis": (
                "The stated scope is a Texas hospital district, a HIPAA covered entity, a critical access "
                "hospital, and a rural health clinic. Part 2 applicability is conditional on program facts."
            ),
            "applicable_rules": [],
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": ["Usage is: python3 checker.py POLICY.md"],
            "disclaimer": DISCLAIMER,
        }
        sys.stdout.write(json.dumps(obj, ensure_ascii=False))
        return
    try:
        with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as policy_file:
            text = policy_file.read()
        result = build_output(text)
    except OSError as exc:
        # A readable input is required for substantive review; still emit one
        # JSON object rather than diagnostics on stdout.
        result = {
            "document_summary": "The specified input could not be read, so no policy content was assessed.",
            "entity_type_analysis": (
                "The stated scope is a Texas hospital district and HIPAA covered entity operating a critical "
                "access hospital and rural health clinic."
            ),
            "applicable_rules": [],
            "findings": [],
            "attorney_review": [],
            "not_in_corpus": [f"The input could not be read: {exc.__class__.__name__}."],
            "disclaimer": DISCLAIMER,
        }
    sys.stdout.write(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
