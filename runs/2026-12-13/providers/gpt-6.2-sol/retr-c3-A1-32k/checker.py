#!/usr/bin/env python3
"""Offline policy-to-excerpt checker. The legal snapshot is fixed at 2026-12-13."""

import json
import re
import sys
from dataclasses import dataclass
from functools import lru_cache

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
ALLOWED = frozenset(SOURCE_ID_TABLE.splitlines())
DISCLAIMER = ("Research tool output, not legal advice. It makes no compliance or "
              "certification claim. Every finding must be checked by qualified "
              "counsel against the official, current text of each law.")

HIP = "L1-fed-ecfr-45cfr164"
SUD = "L1-fed-ecfr-42cfr2"
SUD_FINAL = "L1-fr-final-2024-02544-part2-sud-records"
OMNI = "L1-fr-final-2013-01073-hipaa-omnibus-rule"
NPRM = "L1-fr-proposed-2024-30983-hipaa-security-nprm"
VAC = "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED"
FUTURE = "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care"
CMS = "L1-fed-ecfr-42cfr495"
HR = "L3-tx-tslac-local-schedule-hr-public-health-hospitals"
GR = "L3-tx-tslac-local-schedule-gr-records-common-to-all"
TX181 = "L2-tx-hsc-ch181-medical-records-privacy"
TX183 = "L2-tx-hsc-ch183-electronic-health-records-sb1188"
TX161 = "L2-tx-hsc-ch161-public-health-provisions"
TXAI = "L2-tx-gov-ch2054-information-resources-ai-local-government"
CH281 = "L3-tx-hsc-ch281-hospital-districts-counties-190k"

QUOTES = {}


def cite(key, source, section, quote):
    QUOTES[key] = (source, section, quote)


def h(key, section, quote):
    cite(key, HIP, "45 CFR " + section, quote)


def s(key, section, quote):
    cite(key, SUD, "42 CFR " + section, quote)


def hr(key, section, quote):
    cite(key, HR, "Local Schedule HR, " + section, quote)


def citations(keys):
    result = []
    for key in keys.split():
        item = QUOTES.get(key)
        if item is not None:
            source, section, quote = item
            if source in ALLOWED and 8 <= len(quote.split()) <= 40:
                result.append({"source_id": source, "section": section, "quote": quote})
    return result


h("address", "164.306(d)(3)", "Document why it would not be reasonable and appropriate to implement the implementation specification; and")
h("alternative", "164.306(d)(3)", "Implement an equivalent alternative measure if reasonable and appropriate.")
h("maintain", "164.306(e)", "must review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information")
h("management", "164.308(a)(1)(i)", "Implement policies and procedures to prevent, detect, contain, and correct security violations.")
h("risk", "164.308(a)(1)(ii)(A)", "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.")
h("reduce", "164.308(a)(1)(ii)(B)", "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a).")
h("sanction", "164.308(a)(1)(ii)(C)", "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.")
h("review", "164.308(a)(1)(ii)(D)", "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.")
h("official", "164.308(a)(2)", "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart")
h("workforce", "164.308(a)(3)(i)", "to prevent those workforce members who do not have access under paragraph (a)(4) of this section from obtaining access to electronic protected health information.")
h("supervise", "164.308(a)(3)(ii)(A)", "Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information or in locations where it might be accessed.")
h("clear", "164.308(a)(3)(ii)(B)", "Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate.")
h("terminate", "164.308(a)(3)(ii)(C)", "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends")
h("authz", "164.308(a)(4)(i)", "Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part.")
h("isolate", "164.308(a)(4)(ii)(A)", "the clearinghouse must implement policies and procedures that protect the electronic protected health information of the clearinghouse from unauthorized access by the larger organization.")
h("grant", "164.308(a)(4)(ii)(B)", "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.")
h("change", "164.308(a)(4)(ii)(C)", "establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.")
h("train", "164.308(a)(5)(i)", "Implement a security awareness and training program for all members of its workforce (including management).")
h("remind", "164.308(a)(5)(ii)(A)", "(A) Security reminders (Addressable). Periodic security updates.")
h("malware", "164.308(a)(5)(ii)(B)", "Procedures for guarding against, detecting, and reporting malicious software.")
h("login", "164.308(a)(5)(ii)(C)", "Procedures for monitoring log-in attempts and reporting discrepancies.")
h("pw", "164.308(a)(5)(ii)(D)", "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords.")
h("incident", "164.308(a)(6)(ii)", "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.")
h("contingency", "164.308(a)(7)(i)", "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.")
h("backup", "164.308(a)(7)(ii)(A)", "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.")
h("restore", "164.308(a)(7)(ii)(B)", "Establish (and implement as needed) procedures to restore any loss of data.")
h("emergency", "164.308(a)(7)(ii)(C)", "procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.")
h("test", "164.308(a)(7)(ii)(D)", "Implement procedures for periodic testing and revision of contingency plans.")
h("critical", "164.308(a)(7)(ii)(E)", "Assess the relative criticality of specific applications and data in support of other contingency plan components.")
h("evaluate", "164.308(a)(8)", "and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information")
h("eval2", "164.308(a)(8)", "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule")
h("sub_assure", "164.308(b)(2)", "the business associate obtains satisfactory assurances, in accordance with § 164.314(a), that the subcontractor will appropriately safeguard the information.")
h("written", "164.308(b)(3)", "through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a).")
h("facility", "164.310(a)(1)", "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.")
h("facility_cont", "164.310(a)(2)(i)", "procedures that allow facility access in support of restoration of lost data under the disaster recovery plan and emergency mode operations plan in the event of an emergency.")
h("facility_plan", "164.310(a)(2)(ii)", "Implement policies and procedures to safeguard the facility and the equipment therein from unauthorized physical access, tampering, and theft.")
h("visitors", "164.310(a)(2)(iii)", "including visitor control, and control of access to software programs for testing and revision.")
h("maintenance", "164.310(a)(2)(iv)", "Implement policies and procedures to document repairs and modifications to the physical components of a facility which are related to security")
h("ws_use", "164.310(b)", "specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation")
h("ws_security", "164.310(c)", "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.")
h("media", "164.310(d)(1)", "govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.")
h("disposal", "164.310(d)(2)(i)", "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.")
h("reuse", "164.310(d)(2)(ii)", "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.")
h("track", "164.310(d)(2)(iii)", "Maintain a record of the movements of hardware and electronic media and any person responsible therefore.")
h("pre_move", "164.310(d)(2)(iv)", "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.")
h("restrict", "164.312(a)(1)", "to allow access only to those persons or software programs that have been granted access rights as specified in § 164.308(a)(4).")
h("unique", "164.312(a)(2)(i)", "Assign a unique name and/or number for identifying and tracking user identity.")
h("em_access", "164.312(a)(2)(ii)", "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.")
h("logoff", "164.312(a)(2)(iii)", "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.")
h("encrypt", "164.312(a)(2)(iv)", "Encryption and decryption (Addressable). Implement a mechanism to encrypt and decrypt electronic protected health information.")
h("audit", "164.312(b)", "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.")
h("integrity", "164.312(c)(1)", "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.")
h("ep_auth", "164.312(c)(2)", "Implement electronic mechanisms to corroborate that electronic protected health information has not been altered or destroyed in an unauthorized manner.")
h("identify", "164.312(d)", "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.")
h("tx_secure", "164.312(e)(1)", "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network.")
h("tx_integrity", "164.312(e)(2)(i)", "Implement security measures to ensure that electronically transmitted electronic protected health information is not improperly modified without detection until disposed of.")
h("tx_encrypt", "164.312(e)(2)(ii)", "Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate.")
h("ba_security", "164.314(a)(2)(i)", "(i) Business associate contracts. The contract must provide that the business associate will—")
h("ba_flow", "164.314(a)(2)(i)(B)", "agree to comply with the applicable requirements of this subpart by entering into a contract or other arrangement that complies with this section; and")
h("ba_report", "164.314(a)(2)(i)(C)", "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.")
h("ba_arr", "164.314(a)(2)(ii)", "if it has another arrangement in place that meets the requirements of § 164.504(e)(3).")
h("breach_def", "164.402", "Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.")
h("presume", "164.402, breach (2)", "demonstrates that there is a low probability that the protected health information has been compromised based on a risk assessment of at least the following")
h("nature", "164.402, breach (2)(i)", "The nature and extent of the protected health information involved, including the types of identifiers and the likelihood of re-identification;")
h("recipient", "164.402, breach (2)(ii)", "The unauthorized person who used the protected health information or to whom the disclosure was made;")
h("viewed", "164.402, breach (2)(iii)", "Whether the protected health information was actually acquired or viewed; and")
h("mitigated", "164.402, breach (2)(iv)", "The extent to which the risk to the protected health information has been mitigated.")
h("good_faith", "164.402, breach (1)(i)", "was made in good faith and within the scope of authority and does not result in further use or disclosure in a manner not permitted under subpart E of this part.")
h("inadvertent", "164.402, breach (1)(ii)", "to another person authorized to access protected health information at the same covered entity or business")
h("not_retained", "164.402, breach (1)(iii)", "has a good faith belief that an unauthorized person to whom the disclosure was made would not reasonably have been able to retain such information.")
h("unsecured", "164.402, unsecured protected health information", "not rendered unusable, unreadable, or indecipherable to unauthorized persons through the use of a technology or methodology specified by the Secretary")
h("relief", "164.510(b)(4)", "A covered entity may use or disclose protected health information to a public or private entity authorized by law or by its charter to assist in disaster")
h("deceased", "164.510(b)(5)", "any prior expressed preference of the individual that is known to the covered entity.")
cite("delay", OMNI, "Preamble, Law Enforcement Delay, discussion of 45 CFR 164.412(a)",
     "a statement in writing that the delay is necessary because notification would impede a criminal investigation or cause damage to national security, and specifies the time for which a delay is required.")
cite("delay_timing", OMNI, "Preamble, Law Enforcement Delay, discussion of 45 CFR 164.412(a)",
     "entity is required to delay the notification, notice, or posting for the time period specified by the official.")
cite("notify_channels", OMNI, "Preamble, Law Enforcement Delay, discussion of 45 CFR 164.412",
     "requiring a covered entity or business associate to temporarily delay notification to the individual, the media (if applicable), to a covered entity by a business associate,")
cite("ba_broader", OMNI, "Preamble, response on BA reporting",
     "a security incident need not lead to unauthorized access to protected health information (and thus, is not a breach) but is still an event that should")
cite("doc_changes", OMNI, "45 CFR 164.316(a), 2013 amendment",
     "A covered entity or business associate may change its policies and procedures at any time, provided that the changes are documented and are implemented in accordance with this subpart.")

s("p2_scope", "2.12(e)(1)", "These regulations cover any information (including information on referral and intake) about patients receiving diagnosis, treatment, or referral for treatment for a substance use")
s("p2_federal", "2.12(e)(2)", "that patient's record would not be covered by the regulations in this part unless the program itself received federal assistance as defined by paragraph (b) of this section.")
s("p2_receipt", "2.12(d)(2)(i)(C)", "Persons who receive records directly from a part 2 program, covered entity, business associate, intermediary, or other lawful holder of patient identifying information and who are notified of the prohibition on redisclosure")
s("p2_nosegment", "2.12(d)(2)(i)(C)", "a single consent for all treatment, payment, and health care operations is not required to")
s("p2_not_program", "2.12(d)(2)(ii)", "its treatment does not by itself render a medical record which is created by a treating provider who is not subject to this part, subject to the restrictions of this part.")
s("p2_permit", "2.2(b)(1)", "The regulations in this part prohibit the use and disclosure of records unless certain circumstances exist.")
s("p2_necessary", "2.13(a)", "necessary to carry out the purpose of the use or disclosure.")
s("p2_subpoena", "2.13(b)", "the person seeking the information already has it, has other means of obtaining it, is a law enforcement agency or official or other government official, has obtained a subpoena, or asserts any other")
s("p2_presence", "2.13(c)(1)", "or if an authorizing court order is entered in accordance with subpart E of this part.")
s("p2_reply", "2.13(c)(2)", "the regulations in this part must be made in a way that will not affirmatively reveal that an identified")
s("p2_capacity", "Part 2, excerpt on temporary incapacity, paragraph (a)(2)",
  "subpart C of this part for the sole purpose of obtaining payment for services from a third-party payer or health plan.")
s("p2_vital", "Part 2, excerpt on deceased patients, paragraph (b)(1)",
  "These regulations do not restrict the disclosure of patient identifying information relating to the cause of death of a patient under laws requiring the collection of death or other vital statistics or permitting inquiry into the cause of death.")
s("p2_deceased", "Part 2, excerpt on deceased patients, paragraph (b)(2)",
  "If a written consent to the use or disclosure is required, that consent may be given by the personal representative.")
s("p2_security", "2.16(a)", "must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information")
s("p2_paper", "2.16(a)(1)(i)(B)", "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;")
s("p2_lock", "2.16(a)(1)(i)(C)", "Maintaining such records in a secure room, locked file cabinet, safe, or other similar container, or storage facility when not in use;")
s("p2_areas", "2.16(a)(1)(i)(D)", "Using and accessing workstations, secure rooms, locked file cabinets, safes, or other similar containers, and storage facilities that use or store such information; and")
s("p2_p_deid", "2.16(a)(1)(i)(E)", "in accordance with the requirements of 45 CFR 164.514(b) such that there is no reasonable basis to believe that the information can be used to identify a particular patient.")
s("p2_e_flow", "2.16(a)(1)(ii)(A)-(B)", "Creating, receiving, maintaining, and transmitting such records;")
s("p2_e", "2.16(a)(1)(ii)(B)", "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;")
s("p2_e_access", "2.16(a)(1)(ii)(C)", "Using and accessing electronic records or other electronic media containing patient identifying information; and")
s("p2_e_deid", "2.16(a)(1)(ii)(D)", "Rendering the patient identifying information de-identified in accordance with the requirements of 45 CFR 164.514(b)")
s("p2_breach", "2.16(b)", "The provisions of 45 CFR part 160 and subpart D of 45 CFR part 164 shall apply to part 2 programs with respect to breaches of unsecured records")
s("p2_agents", "2.17(a)", "Except as specifically authorized by a court order granted under § 2.67, no part 2 program may knowingly employ, or enroll as a patient, any undercover agent or informant.")
s("p2_no_prosecute", "2.17(b)", "may be used or disclosed to criminally investigate or prosecute any patient.")
s("p2_notes_separate", "Part 2, consent excerpt, counseling notes paragraph (2)",
  "A written consent for a use or disclosure of SUD counseling notes may only be combined with another written consent for a use or disclosure of SUD counseling notes.")
s("p2_notes_condition", "Part 2, consent excerpt, counseling notes paragraph (3)",
  "A part 2 program may not condition the provision to a patient of treatment, payment, enrollment in a health plan, or eligibility for benefits on the provision of a written consent")
s("p2_consent", "Part 2, consent excerpt, paragraph (c)",
  "Is known, or through reasonable diligence could be known, by the person holding the records to be materially false.")
s("p2_separate", "Part 2, consent excerpt, paragraph (d)",
  "in a civil, criminal, administrative, or legislative investigation or proceeding cannot be combined with a consent to use and disclose a record for any other purpose.")
s("p2_notice", "2.32(a)", "Each disclosure made with the patient's written consent must be accompanied by one of the following written statements")
s("p2_research", "Part 2, research excerpt, paragraphs (b)(4)-(5)",
  "Must retain records in compliance with applicable federal, state, and local record retention laws.")
s("p2_aggregate", "Part 2, research excerpt, paragraph (b)(3)",
  "May include data under this part in research reports only in aggregate form in which patient identifying information has been de-identified")
s("p2_redisclose", "Part 2, research excerpt, paragraph (b)(2)",
  "Must not redisclose patient identifying information except back to the person from whom that patient identifying information was obtained or as permitted under paragraph (c) of this section.")
s("p2_irb", "Part 2, research excerpt, paragraph (c)(1)(i)",
  "Have the request reviewed and approved by an Institutional Review Board (IRB) registered with the Department of Health and Human Services, Office for Human Research Protections")
s("p2_no_le", "Part 2, research excerpt, paragraph (c)(1)(ii)",
  "Ensure that patient identifying information obtained under paragraph (a) of this section is not provided to law enforcement agencies or officials.")
cite("p2_end_consent", SUD_FINAL, "42 CFR 2.19(a)(1)",
     "The patient who is the subject of the records gives written consent (meeting the requirements of § 2.31) to a transfer of the records to the acquiring program or to any other program designated in the consent")
cite("p2_end_hold", SUD_FINAL, "42 CFR 2.19(a)(2)",
     "There is a legal requirement that the records be kept for a period specified by law which does not expire until after the discontinuation or acquisition of the part 2 program; or")
cite("npp_case", VAC, "Surviving Part 2 notice text, paragraph (D)",
     "A court order authorizing use or disclosure must be accompanied by a subpoena or other legal requirement compelling disclosure before the requested record is used or disclosed; or")
cite("npp_fund", VAC, "Surviving Part 2 notice text, paragraph (E)",
     "the individual must first be provided with a clear and conspicuous opportunity to elect not to receive any fundraising communications.")
cite("vac_status", VAC, "Source status note",
     "still contains the vacated provisions (e.g., 164.502(a)(5)(iii), 164.509 attestation). Do not treat them as current law.")
cite("tx_copy", FUTURE, "Preamble, state-law copy deadline examples",
     "Texas, Tex. Health & Safety Code 241.154 (hospitals) (15 days to receive a")
cite("tx_inspect", FUTURE, "Preamble, footnote 463",
     "Texas, Tex. Health & Safety Code 241.154 (hospitals) (15 days to inspect);")
cite("tx_e_copy", FUTURE, "Preamble, state-law electronic copy deadline example",
     "Tex. Health & Safety Code 181.102 (health care providers) (15 days to receive electronic copies if using an electronic")
cite("tx_e_capable", FUTURE, "Preamble, state-law electronic copy deadline example",
     "health records system that is capable of fulfilling the request);")
cite("future_status", HIP, "Source note on pending amendments",
     "does NOT yet incorporate the amendments in 91 FR 74848 (Nov 19, 2026; effective Jan 19, 2027; compliance Jul 19, 2027),")
cite("cms_history", CMS, "Meaningful use excerpts, paragraph (e)(1)(ii)(B)",
     "Conduct or review a security risk analysis in accordance with the requirements under 45 CFR 164.308(a)(1), including Addressing the security (to include encryption) of")
cite("cms_stage", CMS, "Stage 3 objectives, paragraph (d)(1)(ii)(A)",
     "Protect electronic protected health information (ePHI) created or maintained by the CEHRT through the implementation of appropriate technical, administrative, and physical safeguards.")

cite("tx_ce", TX181, "Sec. 181.001(b)(2)(A)",
     "computer management entity, school, health researcher, health care facility, clinic, health care provider, or person who maintains an Internet site;")
cite("tx_gov", TX181, "Sec. 181.001(b)(2)(A)",
     "The term includes a business associate, health care payer, governmental unit, information or")
cite("tx_agent", TX181, "Sec. 181.001(b)(2)(D)",
     "is an employee, agent, or contractor of a person described by Paragraph (A), (B), or (C) insofar as the employee, agent, or contractor creates, receives, obtains, maintains, uses, or transmits protected health information.")
cite("tx_ehr", TX183, "Sec. 183.001(2)",
     '"Covered entity" has the meaning assigned by Section 181.001. The term includes a health care practitioner. The term does not include:')
cite("tx_ai", TXAI, "Source note on local-government AI provisions",
     "'Local government' includes special districts (§2054.003(9)); see §2054.0965(c) review of heightened-scrutiny AI systems and §2054.5191 AI training.")
cite("tx_committee", TX161, "Sec. 161.032(a)",
     "The records and proceedings of a medical committee are confidential and are not subject to court subpoena.")
cite("tx_closed", TX161, "Sec. 161.032(b)",
     "the following proceedings may be held in a closed meeting following the procedures prescribed by Subchapter E, Chapter 551, Government Code:")
cite("tx_board", TX161, "Sec. 161.032(b)(2)",
     "at which the governing body receives records, information, or reports provided by a medical committee, medical peer review committee, or compliance officer.")
cite("tx_pia", TX161, "Sec. 161.032(c)",
     "to the governing body of a public hospital, hospital district, or hospital authority are not subject to disclosure under Chapter 552, Government Code.")
cite("tx_function", TX161, "Sec. 161.032(e)",
     "only if the records, information, or reports are received, created, or maintained in the exercise of a proper function of the compliance officer")
cite("tx_proper", TX161, "Sec. 161.032(d)",
     "The records and proceedings may be used by the committee and the committee members only in the exercise of proper committee functions.")
cite("tx_regular", TX161, "Sec. 161.032(f)",
     "do not apply to records made or maintained in the regular course of business by a hospital, health maintenance organization, medical organization, university medical center or health science center, hospital district, hospital authority, or extended care facility.")
cite("ch281", CH281, "Sec. 281.073(a)",
     "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.")
cite("ch281_med", CH281, "Sec. 281.073(b)",
     "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.")

hr("hr_entities", "scope", "public health districts, public hospitals, hospital districts, hospital authorities, animal control departments, animal shelters,")
hr("hr_mins", "scope", "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period.")
hr("hr_paper", "scope", "microfilmed or electronically stored pursuant to the provisions of the Local Government Code, Chapter 204 or Chapter 205, as applicable, and rules of the Texas State Library and Archives Commission adopted under those")
hr("hr_dispose", "scope", "Actual disposal of such records by a local government is subject to the policies and procedures of its records management program.")
hr("hr_media", "introduction", "The retention period for a record applies to the record regardless of the")
hr("hr_readable", "introduction", "along with the hardware and software necessary to access the data, for the retention period assigned to the record")
hr("hr_combined", "introduction", "the combined record must be retained for the length of time of the component with the longest retention period.")
hr("hr_damaged", "introduction", "to dispose of the damaged record must be obtained from the director and librarian of the Texas State Library and Archives Commission.")
hr("hr_av", "introduction", "the retention period of AV (as long as administratively valuable).")
hr("hr_no_p2", "Part 2 scope, retention note (b)", "be used for the records of a hospital owned, operated, or leased by a local government (see Part 3: Records of Local Public Hospitals).")
hr("hr_medicaid", "HR4750-12a", "5 years from date of service or until all audit questions, appeal hearings,")
hr("hr_rhc6", "HR4750-12b", "Freestanding Rural Health Clinics (RHCs). | 6 years. | By regulation")
hr("hr_rhc10", "HR4750-12c", "Hospital-based Rural Health Clinics (RHCs). | 10 years. | By regulation")
hr("hr_rhc7", "HR4775-45", "of last entry. | By regulation - 42 CFR 491.10(c).")
hr("hr_rhc7a", "HR4775-45", "signatures of the physician or other health care professionals. | 7 years from date")
hr("hr_birth", "HR4800-01", "Copies of birth and death certificates sent to local registrars of vital statistics. | AV.")
hr("hr_index", "HR4800-02", "INDEX TO PATIENT MEDICAL RECORDS | | PERMANENT. | |")
hr("hr_tumor", "HR4800-03a", "50 years or until patient’s death, if known, whichever sooner. | Retention Note: Review before disposal.")
hr("hr_tumor2", "HR4800-03a", "Some records of this type may merit PERMANENT retention")
hr("hr_logs", "HR4800-03b", "Includes logs (e.g., delivery room, emergency room, surgery) and registries (e.g., trauma registers). | 5 years.")
hr("hr_patient", "HR4800-04", "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.")
hr("hr_er", "HR4800-04", "for emergency room. | 10 years past the last date on which service was given")
hr("hr_hold", "HR4800-04", "the hospital may not destroy medical records that relate to any matter that is involved in litigation if the hospital knows the litigation has not been finally resolved.")
hr("hr_transfer", "HR4800-05", "in a manner that will facilitate its inspection by the Texas Department of State Health Services or other regulatory agencies. | 5 years.")
hr("hr_transfer2", "HR4800-05", "A copy of each memorandum of transfer, retained by both the sending and receiving hospitals and filed separately from the patient's medical record")
hr("hr_lab_chart", "Section 3-2 retention note", "become a part of the patient records, they must be retained for the period listed under Patient Records")
hr("hr_blood", "HR4800-21", "after the records of processing have been completed or 6 months after the latest expiration date for the individual product, whichever later.")
hr("hr_blood2", "HR4800-21", "to"? "")
