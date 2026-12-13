#!/usr/bin/env python3
"""Offline, excerpt-bound policy review. Usage: python3 checker.py POLICY.md."""

import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass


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
VALID = frozenset(SOURCE_ID_TABLE.splitlines())
DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or certification claim. "
    "Every finding must be checked by qualified counsel against the official, current text of each law."
)

H = "L1-fed-ecfr-45cfr164"
S = "L1-fed-ecfr-42cfr2"
N = "L1-fr-proposed-2024-30983-hipaa-security-nprm"
O = "L1-fr-final-2013-01073-hipaa-omnibus-rule"
V = "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED"
F = "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care"
SF = "L1-fr-final-2024-02544-part2-sud-records"
CMS = "L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth"
PI = "L1-fed-ecfr-42cfr495"
HC = "L1-fed-ecfr-42cfr482.24"
REH = "L1-fed-ecfr-42cfr485"
TX = "L2-tx-hsc-ch181-medical-records-privacy"
EHR = "L2-tx-bill-sb1188-enrolled-electronic-health-records"
EHC = "L2-tx-hsc-ch183-electronic-health-records-sb1188"
AI = "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure"
DIR = "L2-tx-gov-ch2054-information-resources-ai-local-government"
CYBER = "L2-tx-gov-ch2063-texas-cyber-command"
TMB = "L2-tx-tac-22-163.1-tmb-medical-records"
TMR = "L2-tx-tac-22-163.2-tmb-medical-record-retention"
COM = "L2-tx-hsc-ch161-public-health-provisions"
MH = "L2-tx-hsc-ch611-mental-health-records"
PH = "L2-tx-hsc-ch81-communicable-diseases"
LIC = "L2-tx-hsc-ch241-hospital-licensing"
EMP = "L2-tx-hsc-ch311-hospital-powers-and-duties"
EX = "L2-tx-hsc-ch182-electronic-exchange-health-information"
LG = "L3-tx-localgov-ch201-records-general"
RM = "L3-tx-localgov-ch203-records-management-local-govts"
EL = "L3-tx-localgov-ch205-records-retention-local-govts"
PUB = "L3-tx-gov-ch552-public-information-act"
GR = "L3-tx-tslac-local-schedule-gr-records-common-to-all"
HR = "L3-tx-tslac-local-schedule-hr-public-health-hospitals"
D81 = "L3-tx-hsc-ch281-hospital-districts-counties-190k"
D82 = "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less"
D85 = "L3-tx-hsc-ch285-special-provisions-hospital-districts"
D86 = "L3-tx-hsc-ch286-hospital-districts-created-by-voter-approval"

C = {}


def cite(key, sid, section, quote):
    C[key] = dict(source_id=sid, section=section, quote=quote)


def hip(key, sec, quote):
    cite(key, H, "45 CFR " + sec, quote)


def sud(key, sec, quote):
    cite(key, S, "42 CFR " + sec, quote)


def tx(key, sid, sec, quote):
    cite(key, sid, sec, quote)


hip("privacy", "164.500(a)", "the standards, requirements, and implementation specifications of this subpart apply to covered entities with respect to protected health information.")
hip("cia", "164.306(a)(1)", "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.")
hip("threats", "164.306(a)(2)", "Protect against any reasonably anticipated threats or hazards to the security or integrity of such information.")
hip("flex", "164.306(b)(1)", "Covered entities and business associates may use any security measures that allow the covered entity or business associate to reasonably and appropriately implement the standards and implementation specifications as specified in this subpart.")
hip("addr", "164.306(d)(3)(i)", "Assess whether each implementation specification is a reasonable and appropriate safeguard in its environment, when analyzed with reference to the likely contribution to protecting electronic protected health information;")
hip("alt", "164.306(d)(3)(ii)(B)", "Document why it would not be reasonable and appropriate to implement the implementation specification;")
hip("alt2", "164.306(d)(3)(ii)(B)", "Implement an equivalent alternative measure if reasonable and appropriate.")
hip("risk", "164.308(a)(1)(ii)(A)", "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.")
hip("manage", "164.308(a)(1)(ii)(B)", "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a).")
hip("ss", "164.308(a)(1)(ii)(C)", "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.")
hip("review", "164.308(a)(1)(ii)(D)", "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.")
hip("official", "164.308(a)(2)", "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.")
hip("workforce", "164.308(a)(3)(i)", "to prevent those workforce members who do not have access under paragraph (a)(4) of this section from obtaining access to electronic protected health information.")
hip("supervise", "164.308(a)(3)(ii)(A)", "Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information or in locations where it might be accessed.")
hip("clear", "164.308(a)(3)(ii)(B)", "Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate.")
hip("revoke", "164.308(a)(3)(ii)(C)", "terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends")
hip("authorize", "164.308(a)(4)(i)", "Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part.")
hip("clearing", "164.308(a)(4)(ii)(A)", "the clearinghouse must implement policies and procedures that protect the electronic protected health information of the clearinghouse from unauthorized access by the larger organization.")
hip("change", "164.308(a)(4)(ii)(C)", "establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.")
hip("training", "164.308(a)(5)(i)", "Implement a security awareness and training program for all members of its workforce (including management).")
hip("malware", "164.308(a)(5)(ii)(B)", "Procedures for guarding against, detecting, and reporting malicious software.")
hip("login", "164.308(a)(5)(ii)(C)", "Procedures for monitoring log-in attempts and reporting discrepancies.")
hip("password", "164.308(a)(5)(ii)(D)", "Procedures for creating, changing, and safeguarding passwords.")
hip("incident_def", "164.304", "Security incident means the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations in an information system.")
hip("incident", "164.308(a)(6)(ii)", "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.")
hip("contain", "164.308(a)(1)(i)", "Implement policies and procedures to prevent, detect, contain, and correct security violations.")
hip("cont", "164.308(a)(7)(i)", "policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.")
hip("backup", "164.308(a)(7)(ii)(A)", "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.")
hip("dr", "164.308(a)(7)(ii)(B)", "Establish (and implement as needed) procedures to restore any loss of data.")
hip("mode", "164.308(a)(7)(ii)(C)", "procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.")
hip("test", "164.308(a)(7)(ii)(D)", "Implement procedures for periodic testing and revision of contingency plans.")
hip("critical", "164.308(a)(7)(ii)(E)", "Assess the relative criticality of specific applications and data in support of other contingency plan components.")
hip("eval", "164.308(a)(8)", "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule")
hip("doc", "164.316(b)(1)(i)", "Maintain the policies and procedures implemented to comply with this subpart in written (which may be electronic) form;")
hip("doc2", "164.316(b)(1)(ii)", "If an action, activity or assessment is required by this subpart to be documented, maintain a written (which may be electronic) record")
hip("six", "164.316(b)(2)(i)", "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later.")
hip("available", "164.316(b)(2)(ii)", "Make documentation available to those persons responsible for implementing the procedures to which the documentation pertains.")
hip("update", "164.316(b)(2)(iii)", "Review documentation periodically, and update as needed, in response to environmental or operational changes affecting the security of the electronic protected health information.")
hip("facility", "164.310(a)(1)", "limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.")
hip("facility_dr", "164.310(a)(2)(i)", "procedures that allow facility access in support of restoration of lost data under the disaster recovery plan and emergency mode operations plan in the event of an emergency.")
hip("facility_plan", "164.310(a)(2)(ii)", "safeguard the facility and the equipment therein from unauthorized physical access, tampering, and theft.")
hip("visitor", "164.310(a)(2)(iii)", "control and validate a person's access to facilities based on their role or function, including visitor control, and control of access to software programs for testing and revision.")
hip("repair", "164.310(a)(2)(iv)", "document repairs and modifications to the physical components of a facility which are related to security")
hip("station", "164.310(b)", "the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings")
hip("physical", "164.310(c)", "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.")
hip("move", "164.310(d)(1)", "govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.")
hip("dispose", "164.310(d)(2)(i)", "address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.")
hip("reuse", "164.310(d)(2)(ii)", "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.")
hip("track", "164.310(d)(2)(iii)", "Maintain a record of the movements of hardware and electronic media and any person responsible therefore.")
hip("precopy", "164.310(d)(2)(iv)", "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.")
hip("ac", "164.312(a)(1)", "to allow access only to those persons or software programs that have been granted access rights as specified in § 164.308(a)(4).")
hip("uid", "164.312(a)(2)(i)", "Assign a unique name and/or number for identifying and tracking user identity.")
hip("emergency", "164.312(a)(2)(ii)", "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.")
hip("logoff", "164.312(a)(2)(iii)", "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.")
hip("crypt", "164.312(a)(2)(iv)", "Implement a mechanism to encrypt and decrypt electronic protected health information.")
hip("audit", "164.312(b)", "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.")
hip("integrity", "164.312(c)(1)", "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.")
hip("check", "164.312(c)(2)", "Implement electronic mechanisms to corroborate that electronic protected health information has not been altered or destroyed in an unauthorized manner.")
hip("authn", "164.312(d)", "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.")
hip("transit", "164.312(e)(1)", "guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network.")
hip("transit_integrity", "164.312(e)(2)(i)", "ensure that electronically transmitted electronic protected health information is not improperly modified without detection until disposed of.")
hip("transit_crypt", "164.312(e)(2)(ii)", "Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate.")

hip("writtenba", "164.308(b)(3)", "through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a).")
hip("basub", "164.314(a)(2)(i)(B)", "agree to comply with the applicable requirements of this subpart by entering into a contract or other arrangement that complies with this section;")
hip("bair", "164.314(a)(2)(i)(C)", "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.")
hip("bauses", "164.504(e)(2)(ii)(A)", "Not use or further disclose the information other than as permitted or required by the contract or as required by law;")
hip("basafe", "164.504(e)(2)(ii)(B)", "Use appropriate safeguards and comply, where applicable, with subpart C of this part with respect to electronic protected health information,")
hip("baphid", "164.504(e)(2)(ii)(C)", "Report to the covered entity any use or disclosure of the information not provided for by its contract of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410;")
hip("baflow", "164.504(e)(2)(ii)(D)", "agree to the same restrictions and conditions that apply to the business associate with respect to such information;")
hip("baaccess", "164.504(e)(2)(ii)(E)", "Make available protected health information in accordance with § 164.524;")
hip("baamend", "164.504(e)(2)(ii)(F)", "Make available protected health information for amendment and incorporate any amendments to protected health information in accordance with § 164.526;")
hip("baaccount", "164.504(e)(2)(ii)(G)", "Make available the information required to provide an accounting of disclosures in accordance with § 164.528;")
hip("badelegate", "164.504(e)(2)(ii)(H)", "comply with the requirements of this subpart that apply to the covered entity in the performance of such obligation.")
hip("basecretary", "164.504(e)(2)(ii)(I)", "available to the Secretary for purposes of determining the covered entity's compliance with this subpart;")
hip("baend", "164.504(e)(2)(ii)(J)", "At termination of the contract, if feasible, return or destroy all protected health information received from, or created or received by the business associate")
hip("bainfeasible", "164.504(e)(2)(ii)(J)", "if such return or destruction is not feasible, extend the protections of the contract to the information and limit further uses and disclosures")
hip("baterm", "164.504(e)(2)(iii)", "Authorize termination of the contract by the covered entity, if the covered entity determines that the business associate has violated a material term of the contract.")
hip("bacure", "164.504(e)(1)(ii)", "unless the covered entity took reasonable steps to cure the breach or end the violation,")
hip("bamou", "164.504(e)(3)(i)(A)", "by entering into a memorandum of understanding with the business associate that contains terms that accomplish the objectives of paragraph (e)(2) of this section and § 164.314(a)(2), if applicable.")
hip("balaw", "164.504(e)(3)(ii)", "documents the attempt and the reasons that such assurances cannot be obtained.")
hip("bamanage", "164.504(e)(4)(ii)(B)", "it will be held confidentially and used or further disclosed only as required by law or for the purposes for which it was disclosed to the person;")
hip("breach", "164.402", "Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.")
hip("factors1", "164.402, Breach (2)(i)", "The nature and extent of the protected health information involved, including the types of identifiers and the likelihood of re-identification;")
hip("factors2", "164.402, Breach (2)(ii)–(iv)", "(ii) The unauthorized person who used the protected health information or to whom the disclosure was made;")
hip("factors3", "164.402, Breach (2)(iii)–(iv)", "Whether the protected health information was actually acquired or viewed;")
hip("factors4", "164.402, Breach (2)(iv)", "The extent to which the risk to the protected health information has been mitigated.")
hip("exclude1", "164.402, Breach (1)(i)", "if such acquisition, access, or use was made in good faith and within the scope of authority and does not result in further use or disclosure")
hip("exclude2", "164.402, Breach (1)(ii)", "Any inadvertent disclosure by a person who is authorized to access protected health information")
hip("exclude3", "164.402, Breach (1)(iii)", "to whom the disclosure was made would not reasonably have been able to retain such information.")
hip("unsecured", "164.402", "not rendered unusable, unreadable, or indecipherable to unauthorized persons through the use of a technology or methodology specified by the Secretary")
hip("badead", "Business-associate notice excerpt, paragraph (b), printed after § 164.404 heading; see § 164.410 cross-reference", "without unreasonable delay and in no case later than 60 calendar days after discovery of a breach.")
hip("badiscover", "Business-associate notice excerpt, paragraph (a)(2)", "breach is known to the business associate or, by exercising reasonable diligence, would have been known to the business associate.")
hip("bacontent", "Business-associate notice excerpt, paragraph (c)(1)", "the identification of each individual whose unsecured protected health information has been, or is reasonably believed by the business associate to have been, accessed, acquired, used, or disclosed during the breach.")
hip("bafollow", "Business-associate notice excerpt, paragraph (c)(2)", "at the time of the notification required by paragraph (a) of this section or promptly thereafter as information becomes available.")
hip("lewrite", "164.412(a)", "delay such notification, notice, or posting for the time period specified by the official;")
hip("leoral", "164.412(b)", "delay the notification, notice, or posting temporarily and no longer than 30 days from the date of the oral statement,")
hip("proof", "164.414(b)", "the burden of demonstrating that all notifications were made as required by this subpart or that the use or disclosure did not constitute a breach, as defined at § 164.402.")
cite("presume", SF, "Preamble, HIPAA Breach Notification Rule discussion", "by demonstrating that there is a low probability that PHI has been compromised")
cite("person60", O, "Preamble, § 164.404 discussion", "than 60 days after discovery of the breach pursuant to § 164.404.")
cite("personprompt", O, "Preamble, § 164.404 discussion", "they must still provide notification of such breaches to affected individuals without unreasonable delay and not later")
cite("med500", O, "Preamble, § 164.406 discussion", "the breach did not involve more than 500 residents of any one State or jurisdiction.")
cite("hhs500", O, "Preamble, § 164.408 discussion", "notification of the breach must be provided to the Secretary concurrently with notification to the affected individuals.")
cite("hhssmall", O, "Preamble, § 164.408(c) discussion", "no later than 60 days after the end of each calendar year.")
cite("breachlog", O, "Preamble, § 164.408(c) and § 164.530(j)(2) discussion", "covered entities must maintain the internal log or other documentation for six years.")

hip("uses", "164.502(a)", "A covered entity or business associate may not use or disclose protected health information, except as permitted or required by this subpart or by subpart C of part 160 of this subchapter.")
hip("tpo", "164.502(a)(1)(ii)", "For treatment, payment, or health care operations, as permitted by and in compliance with § 164.506;")
hip("min", "164.502(b)", "make reasonable efforts to limit protected health information to the minimum necessary to accomplish the intended purpose of the use, disclosure, or request.")
hip("mint", "164.502(b)(2)(i)–(iii)", "Disclosures to or requests by a health care provider for treatment;")
hip("roles", "164.514(d)(2)(i)(A)", "Those persons or classes of persons, as appropriate, in its workforce who need access to protected health information to carry out their duties;")
hip("routine", "164.514(d)(3)(i)", "implement policies and procedures (which may be standard protocols) that limit the protected health information disclosed to the amount reasonably necessary to achieve the purpose of the disclosure.")
hip("nonroutine", "164.514(d)(3)(ii)(B)", "Review requests for disclosure on an individual basis in accordance with such criteria.")
hip("whole", "164.514(d)(5)", "except when the entire medical record is specifically justified as the amount that is reasonably necessary to accomplish the purpose of the use, disclosure, or request.")
hip("authz", "164.508(c)(1)(i)", "A description of the information to be used or disclosed that identifies the information in a specific and meaningful fashion.")
hip("authz_names", "164.508(c)(1)(ii)", "The name or other specific identification of the person(s), or class of persons, authorized to make the requested use or disclosure.")
hip("authz_revoke", "164.508(b)(5)", "An individual may revoke an authorization provided under this section at any time, provided that the revocation is in writing,")
hip("authz_keep", "164.508(b)(6)", "A covered entity must document and retain any signed authorization under this section as required by § 164.530(j).")
hip("authz_cond", "164.508(b)(4)", "A covered entity may not condition the provision to an individual of treatment, payment, enrollment in the health plan, or eligibility for benefits on the provision of an authorization, except:")
hip("verify", "164.514(h)(1)(i)", "verify the identity of a person requesting protected health information and the authority of any such person to have access to protected health information under this subpart,")
hip("deid", "164.514(a)", "Health information that does not identify an individual and with respect to which there is no reasonable basis to believe that the information can be used to identify an individual is not individually identifiable health information.")
hip("deid2", "164.514(b)(2)(ii)", "The covered entity does not have actual knowledge that the information could be used alone or in combination with other information to identify an individual who is a subject of the information.")
hip("duaset", "164.514(e)(3)(i)", "only for the purposes of research, public health, or health care operations.")
hip("dua", "164.514(e)(4)(i)", "satisfactory assurance, in the form of a data use agreement that meets the requirements of this section, that the limited data set recipient will only use or disclose the protected health information for limited purposes.")
hip("duareport", "164.514(e)(4)(ii)(C)(3)", "Report to the covered entity any use or disclosure of the information not provided for by its data use agreement of which it becomes aware;")
hip("restrict", "164.522(a)(1)(vi)", "A covered entity must agree to the request of an individual to restrict disclosure of protected health information about the individual to a health plan if:")
hip("fullpay", "164.522(a)(1)(vi)(A)", "The disclosure is for the purpose of carrying out payment or health care operations and is not otherwise required by law;")
hip("comm", "164.522(b)(1)(i)", "must accommodate reasonable requests by individuals to receive communications of protected health information from the covered health care provider by alternative means or at alternative locations.")
hip("noreason", "164.522(b)(2)(iii)", "A covered health care provider may not require an explanation from the individual as to the basis for the request as a condition of providing communications on a confidential basis.")
hip("designee", "164.524(c)(3)(ii)", "The individual's request must be in writing, signed by the individual, and clearly identify the designated person and where to send the copy of protected health information.")
hip("fee", "164.524(c)(4)", "the covered entity may impose a reasonable, cost-based fee, provided that the fee includes only the cost of:")
hip("copylabor", "164.524(c)(4)(i)", "Labor for copying the protected health information requested by the individual, whether in paper or electronic form;")
hip("partial", "164.524(d)(1)", "give the individual access to any other protected health information requested, after excluding the protected health information as to which the covered entity has a ground to deny access.")
hip("denial", "164.524(d)(2)", "The covered entity must provide a timely, written denial to the individual, in accordance with paragraph (b)(2) of this section.")
hip("amend", "164.526(f)", "A covered entity must document the titles of the persons or offices responsible for receiving and processing requests for amendments by individuals and retain the documentation as required by § 164.530(j).")
hip("amend_in", "164.526(e)", "must amend the protected health information in designated record sets as provided by paragraph (c)(1) of this section.")
hip("account", "164.528(a)(1)", "made by a covered entity in the six years prior to the date on which the accounting is requested, except for disclosures:")
hip("account_tpo", "164.528(a)(1)(i)–(ii)", "(i) To carry out treatment, payment and health care operations as provided in § 164.506;")
hip("account_suspend", "164.528(a)(2)(i)", "The covered entity must temporarily suspend an individual's right to receive an accounting of disclosures to a health oversight agency or law enforcement official,")
hip("ptrain", "164.530(b)(1)", "A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart and subpart D of this part,")
hip("newtrain", "164.530(b)(2)(i)(B)", "to each new member of the workforce within a reasonable period of time after the person joins the covered entity's workforce;")
hip("trainchange", "164.530(b)(2)(i)(C)", "within a reasonable period of time after the material change becomes effective in accordance with paragraph (i) of this section.")
hip("traindoc", "164.530(b)(2)(ii)", "A covered entity must document that the training as described in paragraph (b)(2)(i) of this section has been provided, as required by paragraph (j) of this section.")
hip("psafe", "164.530(c)(1)", "A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information.")
hip("incidental", "164.530(c)(2)(ii)", "A covered entity must reasonably safeguard protected health information to limit incidental uses or disclosures made pursuant to an otherwise permitted or required use or disclosure.")
hip("complain", "164.530(d)(2)", "As required by paragraph (j) of this section, a covered entity must document all complaints received, and their disposition, if any.")
hip("ps", "164.530(e)(1)", "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity")
hip("breach_admin", "164.414(a)", "A covered entity is required to comply with the administrative requirements of § 164.530(b), (d), (e), (g), (h), (i), and (j) with respect to the requirements of this subpart.")
cite("noretal", SF, "Preamble, § 2.4 discussion comparing HIPAA", "Thus, part 2 programs that are also covered entities already have these administrative requirements in place,")
cite("npp", V, "45 CFR 164.520(b)(1)(iv), individual rights excerpt", "The notice must contain a statement of the individual's rights with respect to protected health information and a brief description of how the individual may exercise these rights,")
cite("nppsud", V, "45 CFR 164.520(b)(1)(iii)(D), Part 2 notice text", "A court order authorizing use or disclosure must be accompanied by a subpoena or other legal requirement compelling disclosure before the requested record is used or disclosed;")
cite("retired", V, "Source status note; Purl", "NOT IN FORCE except those NPP changes")
