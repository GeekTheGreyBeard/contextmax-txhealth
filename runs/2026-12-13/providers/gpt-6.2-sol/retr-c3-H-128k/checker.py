#!/usr/bin/env python3
"""checker.py — offline policy crosswalk for the supplied December 2026 corpus."""

import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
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
DISCLAIMER = ("Research tool output, not legal advice. It makes no compliance or certification claim. "
              "Every finding must be checked by qualified counsel against the official, current text of each law.")

HIP = "L1-fed-ecfr-45cfr164"
DEF = "L1-fed-ecfr-45cfr160"
OMN = "L1-fr-final-2013-01073-hipaa-omnibus-rule"
P2 = "L1-fed-ecfr-42cfr2"
SUD = "L1-fr-final-2024-02544-part2-sud-records"
CAH = "L1-fed-ecfr-42cfr485.638"
IB = "L1-fed-ecfr-45cfr171"
IT = "L1-fed-ecfr-45cfr170"
NPR = "L1-fr-proposed-2024-30983-hipaa-security-nprm"
FUT = "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care"
VAC = "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED"
TEF = "L1-fr-final-2024-29163-hti2-tefca"
CMS = "L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth"
HR = "L3-tx-tslac-local-schedule-hr-public-health-hospitals"
GR = "L3-tx-tslac-local-schedule-gr-records-common-to-all"
TXB = "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice"
TXP = "L2-tx-hsc-ch181-medical-records-privacy"
TXH = "L2-tx-hsc-ch241-hospital-licensing"
TXC = "L2-tx-gov-ch2063-texas-cyber-command"
TXA = "L2-tx-gov-ch2054-information-resources-ai-local-government"
MED = "L2-tx-hsc-ch161-public-health-provisions"
PIA = "L3-tx-gov-ch552-public-information-act"
OMA = "L3-tx-gov-ch551-open-meetings-act"
NORTH = "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district"
CH281 = "L3-tx-hsc-ch281-hospital-districts-counties-190k"
CH282 = "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less"
CH285 = "L3-tx-hsc-ch285-special-provisions-hospital-districts"
CH286 = "L3-tx-hsc-ch286-hospital-districts-created-by-voter-approval"
ADA = "L1-fr-final-2024-07758-ada-title-ii-web-accessibility"

C = {}


def cite(key, source, section, quote):
    C[key] = (source, section, quote)


def h(key, section, quote):
    cite(key, HIP, "45 CFR " + section, quote)


def citations(keys):
    result = []
    for key in dict.fromkeys(keys.split()):
        if key not in C:
            continue
        source, section, quote = C[key]
        if source in ALLOWED and 8 <= len(quote.split()) <= 40:
            result.append({"source_id": source, "section": section, "quote": quote})
    return result


h("cia", "164.306(a)(1)", "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.")
h("threat", "164.306(a)(2)", "Protect against any reasonably anticipated threats or hazards to the security or integrity of such information.")
h("impermissible", "164.306(a)(3)", "Protect against any reasonably anticipated uses or disclosures of such information that are not permitted or required under subpart E of this part.")
h("addr", "164.306(d)(3)", "Document why it would not be reasonable and appropriate to implement the implementation specification; and")
h("alternative", "164.306(d)(3)", "Implement an equivalent alternative measure if reasonable and appropriate.")
h("maint", "164.306(e)", "review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information")
h("process", "164.308(a)(1)(i)", "Implement policies and procedures to prevent, detect, contain, and correct security violations.")
h("risk", "164.308(a)(1)(ii)(A)", "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.")
h("manage", "164.308(a)(1)(ii)(B)", "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a).")
h("sanction", "164.308(a)(1)(ii)(C)", "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.")
h("review", "164.308(a)(1)(ii)(D)", "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.")
h("official", "164.308(a)(2)", "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.")
h("worksec", "164.308(a)(3)(i)", "to prevent those workforce members who do not have access under paragraph (a)(4) of this section from obtaining access to electronic protected health information.")
h("supervise", "164.308(a)(3)(ii)(A)", "Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information or in locations where it might be accessed.")
h("clear", "164.308(a)(3)(ii)(B)", "Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate.")
h("terminate", "164.308(a)(3)(ii)(C)", "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends")
h("authgrant", "164.308(a)(4)(i)", "Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part.")
h("isol", "164.308(a)(4)(ii)(A)", "protect the electronic protected health information of the clearinghouse from unauthorized access by the larger organization.")
h("grant", "164.308(a)(4)(ii)(B)", "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.")
h("change", "164.308(a)(4)(ii)(C)", "establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.")
h("training", "164.308(a)(5)(i)", "Implement a security awareness and training program for all members of its workforce (including management).")
h("remind", "164.308(a)(5)(ii)(A)", "Security reminders (Addressable). Periodic security updates.")
h("malware", "164.308(a)(5)(ii)(B)", "Procedures for guarding against, detecting, and reporting malicious software.")
h("loginmon", "164.308(a)(5)(ii)(C)", "Procedures for monitoring log-in attempts and reporting discrepancies.")
h("password", "164.308(a)(5)(ii)(D)", "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords.")
h("incidentdef", "164.304", "Security incident means the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations in an information system.")
h("response", "164.308(a)(6)(ii)", "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.")
h("cont", "164.308(a)(7)(i)", "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.")
h("backup", "164.308(a)(7)(ii)(A)", "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.")
h("restore", "164.308(a)(7)(ii)(B)", "Establish (and implement as needed) procedures to restore any loss of data.")
h("emode", "164.308(a)(7)(ii)(C)", "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.")
h("drtest", "164.308(a)(7)(ii)(D)", "Implement procedures for periodic testing and revision of contingency plans.")
h("critical", "164.308(a)(7)(ii)(E)", "Assess the relative criticality of specific applications and data in support of other contingency plan components.")
h("evaluation", "164.308(a)(8)", "subsequently, in response to environmental or operational changes affecting the security of electronic protected health information")
h("assure", "164.308(b)(3)", "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate")
h("subassure", "164.308(b)(2)", "the business associate obtains satisfactory assurances, in accordance with § 164.314(a), that the subcontractor will appropriately safeguard the information.")
h("phys", "164.310(a)(1)", "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.")
h("physdr", "164.310(a)(2)(i)", "allow facility access in support of restoration of lost data under the disaster recovery plan and emergency mode operations plan in the event of an emergency.")
h("physplan", "164.310(a)(2)(ii)", "Implement policies and procedures to safeguard the facility and the equipment therein from unauthorized physical access, tampering, and theft.")
h("visitor", "164.310(a)(2)(iii)", "Implement procedures to control and validate a person's access to facilities based on their role or function, including visitor control, and control of access to software programs for testing and revision.")
h("repair", "164.310(a)(2)(iv)", "document repairs and modifications to the physical components of a facility which are related to security (for example, hardware, walls, doors, and locks).")
h("wsuse", "164.310(b)", "specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation")
h("wssecure", "164.310(c)", "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.")
h("media", "164.310(d)(1)", "govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.")
h("dispose", "164.310(d)(2)(i)", "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.")
h("reuse", "164.310(d)(2)(ii)", "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.")
h("track", "164.310(d)(2)(iii)", "Maintain a record of the movements of hardware and electronic media and any person responsible therefore.")
h("movebackup", "164.310(d)(2)(iv)", "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.")
h("access", "164.312(a)(1)", "allow access only to those persons or software programs that have been granted access rights as specified in § 164.308(a)(4).")
h("unique", "164.312(a)(2)(i)", "Assign a unique name and/or number for identifying and tracking user identity.")
h("emaccess", "164.312(a)(2)(ii)", "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.")
h("logoff", "164.312(a)(2)(iii)", "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.")
h("encrypt", "164.312(a)(2)(iv)", "Implement a mechanism to encrypt and decrypt electronic protected health information.")
h("audit", "164.312(b)", "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.")
h("integrity", "164.312(c)(1)", "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.")
h("corroborate", "164.312(c)(2)", "Implement electronic mechanisms to corroborate that electronic protected health information has not been altered or destroyed in an unauthorized manner.")
h("auth", "164.312(d)", "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.")
h("transmit", "164.312(e)(1)", "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network.")
h("transinteg", "164.312(e)(2)(i)", "Implement security measures to ensure that electronically transmitted electronic protected health information is not improperly modified without detection until disposed of.")
h("transenc", "164.312(e)(2)(ii)", "Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate.")
h("bainc", "164.314(a)(2)(i)(C)", "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.")
h("baflow", "164.314(a)(2)(i)(B)", "agree to comply with the applicable requirements of this subpart by entering into a contract or other arrangement that complies with this section; and")
h("baalt", "164.314(a)(2)(ii)", "The covered entity is in compliance with paragraph (a)(1) of this section if it has another arrangement in place that meets the requirements of § 164.504(e)(3).")

cite("workforce", DEF, "45 CFR 160.103", "Workforce means employees, volunteers, trainees, and other persons whose conduct, in the performance of work for a covered entity or business associate, is under the direct control")
cite("provider", OMN, "78 FR 5566, preamble, B.i", "health care providers who conduct \n\ncovered health care transactions electronically, health plans, and health care clearinghouses.")
cite("ba", DEF, "45 CFR 160.103", "creates, receives, maintains, or transmits protected health information for a function or activity regulated by this subchapter")
cite("pdocs", "L1-fr-final-2023-28857-hti1", "45 CFR 164.530(i)(1) (preamble discussion)", "implement policies and procedures with respect to PHI that are designed to comply with the")
cite("tpo", SUD, "89 FR 12472, HIPAA Privacy Rule background", "the permissions for covered entities to use and disclose PHI without written authorization from an individual for TPO;")
cite("authorize", SUD, "89 FR 12472, HIPAA Privacy Rule background", "obtain the written authorization of an individual to use and disclose the individual's PHI unless the use or disclosure is otherwise required or permitted by the HIPAA Privacy Rule.")
cite("minimum", OMN, "78 FR 5566, preamble, minimum necessary", "to disclose an amount of protected health information reasonably necessary to achieve the purpose of a disclosure.")
cite("rights", SUD, "89 FR 12472, HIPAA Privacy Rule background", "request restrictions of certain uses \n\nand disclosures; access (i.e., to inspect and obtain a copy of) their PHI; request an amendment of their PHI; and receive an accounting of certain disclosures of their PHI.")
cite("restriction", "L1-fr-final-2023-28857-hti1", "45 CFR 164.522(a)(1) (preamble discussion)", "it does not require covered entities to accept such requests, except in certain limited circumstances")
cite("selfpay", SUD, "42 CFR 2.26 (preamble comparison with HIPAA)", "disclosures to health plans for services paid in full similar to how the right is structured in the HIPAA Privacy Rule at 45 CFR 164.522 with respect PHI.")
cite("padmin", OMN, "45 CFR 164.414(a) and 164.530 (preamble discussion)", "train workforce members on and have sanctions for failure to \n\ncomply with these policies and procedures, permit individuals to file complaints regarding these policies and procedures or a failure to comply with them")
cite("format", FUT, "45 CFR 164.524(c)(2) and (3) (existing rule described in preamble)", "provide an individual with access to their PHI in the form and format requested by the individual, if")
cite("format2", FUT, "45 CFR 164.524(c)(2) and (3) (existing rule described in preamble)", "requested by the individual, if \n\nit is readily producible in such form and format.")
cite("drs", SUD, "45 CFR 164.524 (preamble discussion)", "Generally, the HIPAA Privacy Rule gives individuals the right to access all of their PHI in a designated record set.")
cite("fees", OMN, "45 CFR 164.524(c)(4) (final rule preamble)", "a covered entity may not charge a retrieval fee (whether it \n\nbe a standard retrieval fee or one based on actual retrieval costs).")
cite("cost", OMN, "45 CFR 164.524(c)(4)(i) (final rule preamble)", "the labor for copying protected health information, whether in paper or electronic form, as one factor that may")
cite("post", OMN, "45 CFR 164.524(c)(4)(iii) (final rule preamble)", "a covered entity is permitted to charge for postage if an individual requests that the covered entity transmit portable media containing an electronic copy through mail or courier")
cite("rep", CMS, "45 CFR 164.502(g) (preamble discussion)", "a personal representative is a person authorized under state or other applicable law to act on behalf of the individual in making health care related")
cite("bacond", OMN, "45 CFR 164.504(e) (final rule preamble)", "a business associate ensure that any subcontractors agree to the same restrictions and conditions that apply to the business associate by")
cite("balimit", OMN, "45 CFR 164.504(e) (final rule preamble)", "a business associate agreement must limit the business associate's uses and disclosures of protected health \n\ninformation to be consistent with the covered entity's minimum necessary policies and procedures.")
cite("badelegate", OMN, "45 CFR 164.504(e)(2)(ii)(H) (final rule preamble)", "if the \n\ncovered entity does not delegate any of its responsibilities under the Privacy Rule to the business associate, then § 164.504(e)(2)(ii)(H) is not applicable")
cite("bareturn", OMN, "45 CFR 164.504(e)(2)(ii)(J) (final rule preamble)", "requires the business associate to return or destroy all protected health information received from, or created or received on")
cite("bareport", OMN, "45 CFR 164.504(e) and 164.314(a) (final rule preamble)", "Business associates are required to report to covered entities any security incidents or uses or disclosures of protected health information not provided for by their business associate agreements, which include but are broader than breaches")
cite("breachdef", OMN, "45 CFR 164.402", "Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.")
cite("presume", OMN, "45 CFR 164.402 (final rule preamble)", "a breach unless it can be determined through a risk assessment that there is a low probability that the data may be compromised.")
cite("harm", OMN, "45 CFR 164.402 (final rule preamble)", "a low probability that the protected health information has been compromised, rather than demonstrate that there is no significant risk of harm to the individual as was provided under the interim final rule.")
cite("bexception", OMN, "45 CFR 164.402(1)(i)", "if such acquisition, access, or use was made in good faith and within the scope of authority and does not result in further use or disclosure in a manner not permitted under subpart E")
cite("bexception2", SUD, "45 CFR 164.402(1) (preamble summary)", "would not reasonably have been able to retain the \n\ninformation.")
cite("bproof", OMN, "45 CFR 164.414(b) (final rule preamble)", "documentation that all required notifications have been provided or that no breach occurred and \n\nnotification was not necessary.")
cite("bind", OMN, "45 CFR 164.404(b) (final rule preamble)", "the breach notification must still be mailed without unreasonable delay and in no case later than 60 calendar days after discovery of the")
cite("bmethod", OMN, "45 CFR 164.404(d) (final rule preamble)", "not affirmatively agree to receive breach notices by email, or that withdraws a prior agreement, has a right to notice by first-class mail.")
cite("bcontent", OMN, "45 CFR 164.404(c) (final rule preamble)", "the circumstances surrounding the breach in a more general manner that still provides the \n\nindividual with pertinent information but that does not provide a roadmap to third parties for future breaches.")
cite("recipients", SUD, "45 CFR 164.404, 164.406, 164.408 (preamble summary)", "the Secretary, and in some cases the media, following a “breach” of unsecured PHI.")
cite("baclock", NPR, "45 CFR 164.410(b) (existing rule described in footnote 824)", "without unreasonable delay and in no case later than 60 days from the discovery")
cite("discovery", OMN, "45 CFR 164.410 (final rule preamble and agency discussion)", "a business associate may not be an agent of the covered entity, it would not be reasonable to impute the business associate's knowledge")
cite("laworal", OMN, "45 CFR 164.412(b) (final rule preamble)", "the official and delay notification for no longer than 30 days, unless a written statement meeting the above requirements is provided during that time.")
cite("lawwrite", OMN, "45 CFR 164.412(a) (final rule preamble)", "entity is required to delay the notification, notice, or posting for the time period specified by the official.")
cite("nodur", SUD, "42 CFR 2.19 (final rule preamble, discussion of HIPAA)", "time period for retention of medical records, but contain requirements for how retained records must be safeguarded.")
cite("secdoc", OMN, "45 CFR 164.316(a)", "may change its policies and procedures at any time, provided that the changes are documented and are implemented in accordance with this subpart.")

cite("cahsys", CAH, "42 CFR 485.638(a)(1)–(2)", "The CAH maintains a clinical records system in accordance with written policies and procedures.")
cite("cahquality", CAH, "42 CFR 485.638(a)(2)", "The records are legible, complete, accurately documented, readily accessible, and systematically organized.")
cite("cahstaff", CAH, "42 CFR 485.638(a)(3)", "A designated member of the professional staff is responsible for maintaining the records and for ensuring that they are completely and accurately documented, readily accessible, and systematically organized.")
cite("cahdata1", CAH, "42 CFR 485.638(a)(4)(i)", "Identification and social data, evidence of properly executed informed consent forms, pertinent medical history, assessment of the health status and health care needs of the patient, and a brief summary of the episode, disposition, and instructions")
cite("cahdata2", CAH, "42 CFR 485.638(a)(4)(ii)–(iii)", "Reports of physical examinations, diagnostic and laboratory test results, including clinical laboratory services, and consultative findings;")
cite("cahdata3", CAH, "42 CFR 485.638(a)(4)(iii)", "All orders of doctors of medicine or osteopathy or other practitioners, reports of treatments and medications, nursing notes and documentation of complications")
cite("cahsign", CAH, "42 CFR 485.638(a)(4)(iv)", "Dated signatures of the doctor of medicine or osteopathy or other health care professional.")
cite("cahsafe", CAH, "42 CFR 485.638(b)(1)", "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.")
cite("cahrelease", CAH, "42 CFR 485.638(b)(2)–(3)", "Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information.")
cite("cahconsent", CAH, "42 CFR 485.638(b)(3)", "The patient's written consent is required for release of information not required by law.")
cite("cahret", CAH, "42 CFR 485.638(c)", "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding.")
cite("adt", CAH, "42 CFR 485.638(d)", "If the CAH utilizes an electronic medical records system or other electronic administrative system, which is conformant with the content exchange standard at 45 CFR 170.205(d)(2)")
cite("adtops", CAH, "42 CFR 485.638(d)(1)–(2)", "The system's notification capacity is fully operational and the CAH uses it in accordance with all State and Federal statutes and regulations applicable to the CAH's exchange of patient health information.")
cite("adtdata", CAH, "42 CFR 485.638(d)(2)", "The system sends notifications that must include at least patient name, treating practitioner name, and sending institution name.")
cite("adtwhen", CAH, "42 CFR 485.638(d)(3)–(4)", "To the extent permissible under applicable federal and state law and regulations, and not inconsistent with the patient's expressed privacy preferences")
cite("adtwho", CAH, "42 CFR 485.638(d)(5)", "The CAH has made a reasonable effort to ensure that the system sends the notifications to all applicable post-acute care services providers and suppliers")
cite("ibfit", IB, "45 CFR 171.203(a)–(c)", "The practice must be tailored to the specific security risk being addressed.")
cite("ibpolicy", IB, "45 CFR 171.203(d)(4)", "Provide objective timeframes and other parameters for identifying, responding to, and addressing security incidents.")
cite("ibalt", IB, "45 CFR 171.203(e)(2)", "There are no reasonable and appropriate alternatives to the practice that address the security risk that are less likely to interfere with access, exchange or use of electronic health information.")
cite("ibinf", IB, "45 CFR 171.204", "when the practice meets one of the conditions in paragraph (a) of this section and meets the requirements in paragraph (b) of this section.")
cite("ibscope", "L1-fr-final-2024-29683-hti3-protecting-care-access", "89 FR 102512, preamble, interaction with HIPAA", "The information blocking regulations are based on statutory authority separate from HIPAA.")
cite("ibcare", "L1-fr-final-2024-29683-hti3-protecting-care-access", "89 FR 102512, Protecting Care Access exception (a)(2)", "The practice is no broader than necessary to reduce the risk of potential exposure to legal action")
cite("itlog", IT, "45 CFR 170.315(d)(2)(iv)–(v)", "Actions and statuses recorded in accordance with paragraph (d)(2)(i) of this section must not be capable of being changed, overwritten, or deleted by the technology.")
cite("itreport", IT, "45 CFR 170.315(d)(3)", "Enable a user to create an audit report for a specific time period and to sort entries in the audit log")
cite("itmfa", IT, "45 CFR 170.315(d)(13)", "Health IT developers must make one of the following attestations and, as applicable, provide the specified accompanying information:")
cite("itencrypt", IT, "45 CFR 170.315(d)(7)(ii)", "Technology is designed to prevent electronic health information from being locally stored on end-user devices after use of the technology on those devices stops.")
cite("itdisclose", IT, "45 CFR 170.210(d)", "The date, time, patient identification, user identification, and a description of the disclosure must be recorded for disclosures for treatment, payment, and health care operations")
cite("payer", CMS, "89 FR 8758, Provider Access API preamble", "this final \n\nrule does not obligate them to incorporate data they access via the Provider Access API into their patient's record.")
cite("tef", TEF, "45 CFR 172.201(c)(2)", "Maintain adequate written policies and procedures to support meaningful TEFCA Exchange and fulfill all responsibilities of a QHIN in this part;")
cite("tefincident", TEF, "45 CFR 172.201(c)(9)", "Maintain data breach response and management policies that support meaningful TEFCA Exchange; and")
cite("ias", TEF, "45 CFR 172.202(a)", "A QHIN must obtain express consent from any individual before providing Individual Access Services.")
cite("iasdelete", TEF, "45 CFR 172.202(c)", "upon request by the individual except as prohibited by Applicable Law or where such information is contained in audit logs.")
cite("iasexport", TEF, "45 CFR 172.202(d)", "A QHIN must permit any Individual to export in a computable format all of the Individual's Individually Identifiable Information maintained by the QHIN as an Individual Access Services provider.")
cite("iasnotice", TEF, "45 CFR 172.202(b)", "A QHIN must make publicly available a privacy and security notice that meets minimum TEFCA standards.")
cite("iasenc", TEF, "45 CFR 172.202(e)(1)", "All Individually Identifiable Information must be encrypted.")
cite("iasclock", TEF, "45 CFR 172.202(e)(2)", "Without unreasonable delay and in no case later than sixty (60) calendar days following discovery of the unauthorized acquisition, access, Disclosure, or Use of Individually Identifiable Information")
cite("iasid", TEF, "45 CFR 172.202(e)(3)", "a qualified, independent third-party credential service provider and must verify, through the credential service provider, the identities of Individuals seeking Individual Access Services prior to the Individuals' first use of such services")
cite("ftc", "L1-fed-ecfr-16cfr318", "16 CFR 318.3(b)", "vendors of personal health records and PHR \n\nrelated entities shall notify third party service providers of their status as vendors of personal health records or PHR related entities subject to this part.")

cite("p2def", P2, "42 CFR 2.11", "Part 2 program means a federally assisted program (federally assisted as defined in § 2.12(b) and program as defined in this section).")
cite("p2hospital", P2, "42 CFR 2.12(e)(1)", "Coverage includes, but is not limited to, those treatment or rehabilitation programs, employee assistance programs, programs within general hospitals, school-based programs, and private practitioners")
cite("p2holder", P2, "42 CFR 2.11", "Lawful holder means a person who is bound by this part because they have received records as the result of one of the following:")
cite("p2complaint", P2, "42 CFR Part 2, complaints excerpt (a)", "A part 2 program must provide a process to receive complaints concerning the program's compliance with the requirements of this part.")
cite("p2retal", P2, "42 CFR Part 2, complaints excerpt (c)–(d)", "A part 2 program may not intimidate, threaten, coerce, discriminate against, or take other retaliatory action against any patient for the exercise by the patient of any right established")
cite("p2paper", P2, "42 CFR 2.16(a)(1)(i)", "Maintaining such records in a secure room, locked file cabinet, safe, or other similar container, or storage facility when not in use;")
cite("p2paperdest", P2, "42 CFR 2.16(a)(1)(i)(B)", "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;")
cite("p2elect", SUD, "42 CFR 2.16(a)(1)(ii)", "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;")
cite("p2form", P2, "42 CFR 2.16(a)", "must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information and to protect against reasonably anticipated threats or hazards")
cite("p2deid", P2, "42 CFR 2.16(a)(1)(i)(E)", "Rendering patient identifying information de-identified in accordance with the requirements of 45 CFR 164.514(b) such that there is no reasonable basis to believe that the information can be used to identify a particular patient.")
cite("p2notify", SUD, "42 CFR 2.16(b) (final rule preamble)", "establish and implement policies and procedures for notification of breaches of unsecured part 2 records consistent with the")
cite("p2legal", P2, "42 CFR 2.13(b)", "the person seeking the information already has it, has other means of obtaining it, is a law enforcement agency or official or other government official, has obtained a subpoena, or asserts any other")
cite("p2reply", P2, "42 CFR 2.13(c)(2)", "Any answer to a request for a disclosure of patient records which is not permissible under the regulations in this part must be made in a way that will not affirmatively reveal that an identified")
cite("p2proceed", P2, "42 CFR 2.12(e)(3)", "The restriction on use and disclosure of records to bring a civil action or criminal charges against a patient")
cite("p2state", P2, "42 CFR 2.20", "However, no state law may either authorize or compel any use or disclosure prohibited by the regulations in this part.")
cite("p2tpo", SUD, "42 CFR 2.31 and 2.33 (final rule preamble)", "disclosures for health care operations that are permitted with a single consent for all \n\nfuture uses and disclosures for TPO under §§ 2.31 and 2.33.")
cite("p2noseg", P2, "42 CFR 2.12(d)(2)(i)(C)", "a business associate that receives records based on a single consent for all treatment, payment, and health care operations is not required to".replace("a business associate", "business associate", 1))
cite("p2notice", SUD, "42 CFR 2.32 (final rule preamble)", "The revisions to the notice accompanying each disclosure of part 2 records made with written consent benefit patients by ensuring that recipients of part 2 records are notified of the expanded prohibition on use of")
cite("p2access", SUD, "42 CFR 2.23 (final rule preamble)", "patient access to their own records, including the opportunity to inspect and copy any records that the part 2 program maintains about the patient.")
cite("p2qso", SUD, "42 CFR 2.11 (final rule preamble)", "QSOA under part 2 should be understood as distinct from business associate agreements required by HIPAA.")
cite("p2audit", P2, "42 CFR 2.53(b)(1)(i)–(ii)", "Maintain and destroy the patient identifying information in a manner consistent with the policies and procedures established under § 2.16;")
cite("p2auditret", P2, "42 CFR 2.53(b)(1)(ii)", "Retain records in compliance with applicable federal, state, and local record retention laws; and")
cite("p2public", SUD, "42 CFR 2.54 (final rule preamble)", "The Department creates a new permission to disclose de-identified records without patient consent for public health activities, consistent with statutory changes.")
cite("p2close", SUD, "42 CFR 2.19 (preamble, baseline rule)", "remove patient identifying information or destroy the records when a program discontinues services or is acquired by another program, unless patient consent is obtained or another law")
cite("p2consent", SUD, "42 CFR 2.19(a)(1)", "gives written consent (meeting the requirements of § 2.31) to a transfer of the records to the acquiring program or to any other program designated in the consent")
cite("p2closedpaper", P2, "42 CFR 2.19(b)(1)(ii)", "as soon as practicable after the end of the required retention period specified on the label, destroy the")
cite("p2closedenc", P2, "42 CFR 2.19(b)(2)(i)(B)", "Transferred, along with a backup copy, to separate electronic media, so that both the records and the backup copy have implemented encryption to encrypt the data at rest")
cite("p2sanitize", P2, "42 CFR 2.19(b)(2)(ii)", "Within one year of the discontinuation or acquisition of the program, all electronic media on which the patient records or patient identifying information resided prior to being transferred")
cite("p2keys", P2, "42 CFR 2.19(b)(2)(iv)", "The responsible person must store the decryption tools on a device or at a location separate from the data they are used to encrypt or decrypt.")
cite("p2label", P2, "42 CFR 2.19(b)(2)(iii)(A)", "Sealed in a container along with any equipment needed to read or access the information, and labeled as follows:")
cite("p2end", P2, "42 CFR 2.19(b)(2)(v)", "As soon as practicable after the end of the required retention period specified on the label, the portable electronic device or the original and backup electronic media must be sanitized")

cite("txcovered", TXP, "Sec. 181.001(b)(2)(A)", "The term includes a business associate, health care payer, governmental unit, information or \n\ncomputer management entity, school, health researcher, health care facility, clinic, health care provider, or person who maintains an Internet site;")
cite("txemployee", TXP, "Sec. 181.001(b)(2)(D)", "is an employee, agent, or contractor of a person described by Paragraph (A), (B), or (C) insofar as the employee, agent, or contractor creates, receives, obtains, maintains, uses, or transmits protected health information.")
cite("txbaseline", TXP, "Sec. 181.001(b)(3)", "means the privacy requirements in existence on September 1, 2011, of the Administrative Simplification subtitle")
cite("txaudit", TXP, "Sec. 181.206(b)(1)", "require the covered entity to submit to the commission the results of a risk analysis conducted by the covered entity if required by 45 C.F.R. Section 164.308(a)(1)(ii)(A); or")
cite("txgov", TXH, "Chapter 241, definitions, item (6)", '"Governmental unit" means a political subdivision of the state, including a hospital district, county, or municipality, and any department, division, board, or other agency of a political subdivision.')
cite("txlic", TXH, "Sec. 241.021", "may not establish, conduct, or maintain a hospital in this state without a license issued under this chapter.")
cite("txind", TXB, "Sec. 521.053(b) (partial excerpt)", "later than the 60th day after the date on which the person determines that the breach occurred, except as provided by Subsection (d)")
cite("txowner", TXB, "Sec. 521.053(c)", "shall notify the owner or license holder of the information of any breach of system security immediately after discovering the breach")
cite("txpolice", TXB, "Sec. 521.053(d)", "The notification shall be made as soon as the law enforcement agency determines that the notification will not compromise the investigation.")
cite("txnotice", TXB, "Sec. 521.053(e)–(g)", "electronic notice, if the notice is provided in accordance with 15 U.S.C. Section 7001; or")
cite("txsub", TXB, "Sec. 521.053(f)", "the cost of providing notice would exceed $250,000, the number of affected persons exceeds 500,000, or the person does not have sufficient contact information")
cite("txcra", TXB, "Sec. 521.053(h)", "If a person is required by this section to notify at one time more than 10,000 persons of a breach of system security, the person shall also notify each consumer reporting agency")
cite("txag", TXB, "Sec. 521.053(i)", "the 30th day after the date on which the person determines that the breach occurred if the breach involves at least 250 residents of this state.")
cite("txagwhen", TXB, "Sec. 521.053(i)", "shall notify the attorney general of that breach as soon as practicable and not later than")
cite("txaghow", TXB, "Sec. 521.053(i)(1)–(6)", "electronically using a form accessed through the attorney general's Internet website and must include:")
cite("txagcontent", TXB, "Sec. 521.053(i)(1)", "a detailed description of the nature and circumstances of the breach or the use of sensitive personal information acquired as a result of the breach;")
cite("hrmin", HR, "Local Schedule HR, introductory retention instructions", "set a retention period that is less than that established for the record in this schedule.")
cite("hrhold", HR, "Local Schedule HR, Introduction", "be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated prior to the destruction of the record until the completion of")
cite("hrholdend", HR, "Local Schedule HR, Introduction", "the action and the resolution of all issues that arise from it or until the expiration of the retention period of the record, whichever is later.")
cite("hraccess", HR, "Local Schedule HR, Introduction", "the hardware and software necessary to access the data, for the retention period assigned to the record, unless backup copies of the data generated from")
cite("hrofficial", HR, "Local Schedule HR, Introduction", "applies only to an official record as distinct from convenience or working copies created for informational purposes.")
cite("hrcombine", HR, "Local Schedule HR, Introduction", "maintained together by a local government and are not severable, the combined record must be retained for the length of time of the component with the longest retention period.")
cite("hrpatient", HR, "Local Schedule HR, HR4800-04", "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.")
cite("hritems", HR, "Local Schedule HR, Part 3, Section 3-2 retention note", "become a part of the patient records, they must be retained for the period listed under Patient Records (see item number HR4800-04).")
cite("hrtransfer", HR, "Local Schedule HR, HR4800-05", "in a manner that will facilitate its inspection by the Texas Department of State Health Services or other regulatory agencies. | 5 years.")
cite("hrblood", HR, "Local Schedule HR, HR4800-21", "after the records of processing have been completed or 6 months after the latest expiration date for the individual product, whichever later.")
cite("hrbloodperm", HR, "Local Schedule HR, HR4800-21", "expiration date, records must be retained PERMANENTLY .")
cite("hrek", HR, "Local Schedule HR, HR4800-22", "HR4800-22 | ELECTROCARDIOGRAMS (EKG) | | 10 years.")
cite("hrmedicare", HR, "Local Schedule HR, HR4750-04", "Billing and cost report materials. | 5 years after the month the cost report is settled.")
cite("hrmedicaid", HR, "Local Schedule HR, HR4750-12a", "5 years from date of service or until all audit questions, appeal hearings, \n\ninvestigations, or court cases are resolved.")
cite("hrrhcf", HR, "Local Schedule HR, HR4750-12b", "Freestanding Rural Health Clinics (RHCs). | 6 years. | By regulation – Texas Medicaid Provider Procedures Manual, Chapter 1.")
cite("hrrhch", HR, "Local Schedule HR, HR4750-12c", "Hospital-based Rural Health Clinics (RHCs). | 10 years. | By regulation – Texas Medicaid Provider Procedures Manual, Chapter 1.")
cite("graudit", GR, "Local Schedule GR, GR5800-01", "processed; history files/tapes; records of on-line updates to application files or security logs. | Until audit requirements met.")
cite("grindex", GR, "Local Schedule GR, GR5800-02", "Automated indexes, lists, registers, and other finding aids used to provide access to the hard copy and electronic records. | Until the related hard copy or electronic records have been destroyed.")
cite("grhardware", GR, "Local Schedule GR, GR5800-03", "any hardware documentation required to retrieve and read the records must also be \n\nretained for the same period.")
cite("grdb", GR, "Local Schedule GR, GR5800-04", "Until electronic records are transferred to and made usable in a new system environment, or the files have met a retention period established in this or other commission schedule, whichever sooner.")
cite("pia", PIA, "Sec. 552.022(a)(1)", "a completed report, audit, evaluation, or investigation made of, for, or by a governmental body, except as provided by Section 552.108;")
cite("piacontract", PIA, "Sec. 552.022(a)(3)", "information in an account, voucher, or contract relating to the receipt or expenditure of public or other funds by a governmental body;")
cite("piastaff", PIA, "Sec. 552.022(a)(2)", "the name, sex, ethnicity, salary, title, and dates of employment of each employee and officer of a governmental body;")
cite("piapolicy", PIA, "Sec. 552.022(a)(13)–(14)", "a policy statement or interpretation that has been adopted or issued by an agency;")
cite("oma", OMA, "Sec. 551.001(3)(H)", "(H) the governing board of a special district created by law;")
cite("quorum", OMA, "Sec. 551.001(2)", '"Deliberation" means a verbal or written exchange between a quorum of a governmental body, or between a quorum of a governmental body and another person, concerning an issue within the jurisdiction of the governmental body.')
cite("committee", MED, "Sec. 161.032(a)", "The records and proceedings of a medical committee are confidential and are not subject to court subpoena.")
cite("closed", MED, "Sec. 161.032(b)", "the following proceedings may be held in a closed meeting following the procedures prescribed by Subchapter E, Chapter 551, Government Code:")
cite("closedwho", MED, "Sec. 161.032(b)(2)", "at which the governing body receives records, information, or reports provided by a medical committee, medical peer review committee, or compliance officer.")
cite("ch281", CH281, "Sec. 281.073(a)–(b)", "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.")
cite("ch282", CH282, "Sec. 282.002(a)", "The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts.")
cite("ch285", CH285, "Sec. 285.091(a)", "contract, collaborate, or enter into a joint venture with any public or private entity as necessary to carry out the functions of or provide services to the district.")
cite("ch286", CH286, "Sec. 286.075", "The board may adopt rules governing the operation of the hospital and hospital system and the duties, functions, and responsibilities of district staff and employees.")
cite("north", NORTH, "Sec. 1073.105", "The board may adopt rules governing the operation of the hospital, the hospital system, and the district's staff and employees.")
cite("cyb", TXC, "Sec. 2063.403(a)", "Each state agency shall develop, and periodically update, an information security plan for protecting the security of the agency's information.")
cite("cybhelp", TXC, "Sec. 2063.202(a)(4)", "loan resources to state agencies and covered entities to promote continuity of operations while the agency or entity restores the systems affected by a cybersecurity incident;")
cite("stateit", TXA, "Sec. 2054.575(a)", "A state agency shall, with available funds, identify information security issues and develop a plan to prioritize the remediation and mitigation of those issues.")
cite("phdistrict", "L2-tx-hsc-ch81-communicable-diseases", "Chapter 81, definitions, item (6)", '"Public health district" means a district created under Chapter 121 (Local Public Health Reorganization Act).')
cite("hiecorp", "L2-tx-hsc-ch182-electronic-exchange-health-information", "Sec. 182.104(a)(1)", "establish appropriate security standards to protect both the transmission and the receipt of individually identifiable health information or health care data;")
cite("physician", "L2-tx-hsc-ch311-hospital-powers-and-duties", "Sec. 311.081(a)(1)", "This subchapter applies only to a hospital that employs or seeks to employ a physician and that:")
cite("judgment", "L2-tx-hsc-ch311-hospital-powers-and-duties", "Sec. 311.083(a)(2)", "adopt, maintain, and enforce policies to ensure that a physician employed by the hospital exercises the physician's independent medical judgment in providing care to patients at the hospital and other health care facilities")
cite("ada", ADA, "89 FR 31320, Policy-Based Approach", "The Department declines to adopt a policy-based approach because, based on the wide range of policies and practices proposed by commenters")
cite("adadate", ADA, "89 FR 31320, corpus status note on later IFR", "were EXTENDED to 2027-04-26 / 2028-04-26 (special district governments: 2028-04-26) by IFR 91 FR 20902")
cite("vac", VAC, "89 FR 32976, corpus status note", "except the notice-of-privacy-practices changes for 42 CFR Part 2 (SUD) records (compliance 2026-02-16)")
cite("futureformat", FUT, "91 FR 74848, right of access preamble", "compliance with the Privacy Rule if other Federal or state law requires an entity to implement a technology or policy that has the effect of providing an individual with access to their PHI")
cite("futuretrs", FUT, "91 FR 74848, business associate definition preamble", "it is necessary to modify the Privacy Rule to expressly exclude TRS providers from the definition of business associate.")
cite("futurebaa", FUT, "45 CFR 164.532(e) (91 FR 74848, final rule preamble)", "up to 1 year beyond the effective date (i.e., 6 months beyond the compliance date) for the revisions to the Privacy Rule made by this final rule.")
cite("futureinspect", FUT, "91 FR 74848, right to inspect, final rule discussion", "The Department is not finalizing the proposed modifications to the right to inspect.")
cite("propstatus", NPR, "90 FR 898, corpus status note", "PROPOSED ONLY — not in force; comment period closed 2025-03-07; no final rule found as of 2026-12-09")


def proposed(key, section, quote):
    cite(key, NPR, "Proposed 45 CFR " + section, quote)


proposed("psan", "164.308(a)(6)(ii)(B)–(C)", "Review written sanctions policies and procedures at least once every 12 months, and modify as reasonable and appropriate.")
proposed("paudit", "164.308(a)(7)(ii)(D)", "for a period of time that is reasonable and appropriate for the type of report or log.")
proposed("paudit2", "164.312(d)(2)(ii)", "must deploy technology assets and/or technical controls that record in real-time all activity in its relevant electronic information systems.")
proposed("paudit3", "164.308(a)(7)(ii)(F)", "Review and test the written policies and procedures required by paragraph (a)(7)(ii)(A) of this section at least once every 12 months and modify as reasonable and appropriate.")
proposed("paudit4", "164.308(a)(14)", "Perform and document an audit at least once every 12 months of the covered entity's or business associate's compliance with each standard and implementation specification in this subpart.")
proposed("pterm", "164.308(a)(9)(ii)(C)(2)", "A workforce member's access must be terminated as soon as possible but no later than one hour after the employment of, or other arrangement with, a workforce member ends.")
proposed("pterm2", "164.308(a)(9)(ii)(D)(2)", "Notification must occur as soon as possible but no later than 24 hours after a change in or termination of a workforce member's authorization")
proposed("pmfa", "164.312(f)(2)(ii)(A)", "Deploy multi-factor authentication to all technology assets in the covered entity's or business associate's relevant electronic information systems")
proposed("pmfaexcept", "164.312(f)(2)(iii)(A)", "establishes and implements a written plan to migrate electronic protected health information to a technology asset that supports multi-factor authentication within a reasonable and appropriate period of time.")
proposed("pid", "164.312(a)(2)(i)–(ii)", "Assign a unique name, number, and/or other identifier for tracking each user and technology asset in the covered entity or business associate's relevant electronic information systems.")
proposed("ptrain", "164.308(a)(11)(ii)(B)(1)", "to each member of its workforce by no later than the compliance date, and at least once every 12 months thereafter.")
proposed("pinc", "164.308(a)(12)(ii)(B)", "Identify and remediate, to the extent practicable, the root cause(s) of security incidents that are suspected or known to the covered entity or business associate.")
proposed("pincdoc", "164.308(a)(12)(ii)(B)(5)", "For suspected and known security incidents, develop and maintain documentation of investigations, analyses, mitigation, and remediation.")
proposed("pback", "164.308(a)(13)(ii)(B)–(C)", "Establish and implement written procedures to create and maintain exact retrievable copies of electronic protected health information, including verification that the electronic protected health information has been copied accurately.")
proposed("pbacktest", "164.312(i)(2)(iv)", "Restore a representative sample of electronic protected health information backed up as required by paragraph (i)(2)(i) of this section, and document the results of such test restorations at least monthly.")
proposed("pbacksys", "164.312(j)", "at least once every six months or in response to environmental or operational changes, whichever is more frequent, and modify as reasonable and appropriate.")
proposed("p72", "164.308(a)(13)(ii)(D)(1)", "Establish (and implement as needed) written procedures to restore loss of the covered entity's or business associate's critical relevant electronic information systems and data within 72 hours of the loss.")
proposed("pdrtest", "164.308(a)(13)(ii)(F)(2)", "Review and test contingency plans required by this paragraph (a)(13) at least once every 12 months, document the results of such tests")
proposed("pwork", "164.310(b)(2)(ii)", "Review and test written policies and procedures at least once every 12 months, and modify as reasonable and appropriate.")
proposed("psanitize", "164.310(d)(2)(ii)", "removal of electronic protected health information from electronic media such that the electronic protected health information cannot be recovered")
proposed("pnotice", "164.314(a)(2)(i)(D)", "Report to the covered entity activation of its contingency plan under § 164.308(a)(13) without unreasonable delay, and in no case later than 24 hours after activation of the contingency plan.")
proposed("pverify", "164.308(b)(2)(ii)", "Obtain written verification from the business associate at least once every 12 months that the business associate has deployed the technical safeguards as required by § 164.312")


# Each test is a separately required evidence pattern; | inside a pattern
# denotes acceptable wording alternatives. Findings describe textual signals,
# not whether a control actually operates. Conditional rows are not mandatory
# gaps unless their triggering facts have textual support.
@dataclass(frozen=True)
class Check:
    types: str
    topic: str
    refs: str
    target: str
    tests: tuple
    wrong: str
    mode: str
    gate: str
    action: str


CHECKS = []


def check(types, topic, refs, target, *tests, wrong="", mode="required", gate="", action=""):
    CHECKS.append(Check(types, topic, refs, target, tests, wrong, mode, gate, action))


def addr(types, topic, ref, target, *tests, wrong=""):
    check(types, topic, ref + " addr alternative", target, *tests, wrong=wrong, mode="addressable")


P, B, S, U, A, W, N, I, D, CTYPE, R = "PBSUAWNIDCR"
SEC = U + A + W + I + D + CTYPE
ALL = P + B + S + U + A + W + N + I + D + CTYPE + R

check(I + CTYPE, "Security management process", "process cia threat impermissible", "Set procedures to prevent, detect, contain and correct security violations affecting ePHI.", r"\bprevent\w*.{0,90}(?:incident|violation|threat)", r"\bdetect\w*.{0,90}(?:incident|violation|threat)|\bmonitor\w*.{0,60}security", r"contain\w*.{0,60}(?:incident|threat)|isolat\w*.{0,60}affected", r"\bremediat\w*|\bcorrect\w*.{0,60}violation")
check(I + CTYPE, "Security risk analysis and management", "risk manage txaudit", "Assess ePHI confidentiality, integrity and availability risks and implement measures to reduce them to a reasonable and appropriate level.", r"conduct\w*|perform\w*|maintain\w*", r"risk (?:analys[ie]s|assessment)", r"mitigat\w*.{0,80}risk|reduce\w*.{0,80}risk|risk management plan")
check(I + CTYPE, "Assigned security responsibility", "official", "Identify who develops and implements the Security Rule policies and procedures.", r"(?:security officer|security official|CISO).{0,95}(?:responsib|oversee|designat|implement)|(?:designat|appoint)\w*.{0,70}(?:security officer|security official|CISO)")
check(I + CTYPE, "Security evaluation and documented maintenance", "evaluation maint secdoc", "Provide for periodic technical and nontechnical evaluation, reevaluation on relevant changes, and documented implementation of changes.", r"technical.{0,35}non[- ]?technical", r"(?:environmental|operational|material) change", r"(?:document|record)\w*.{0,75}(?:changes|revisions|updates)")
check(S, "Apply workforce sanctions", "sanction workforce", "Apply appropriate sanctions for noncompliance with security policies to the HIPAA workforce, not just paid employees.", r"\b(?:apply|impose|issue|administer|result in|subject to|will be)\b.{0,85}(?:sanction|disciplin)|(?:sanctions?|disciplin\w*).{0,80}(?:shall|will|must|imposed|applied)", r"noncompliance|violation|fail\w* to comply|violat\w*", r"workforce|employees.{0,70}volunteers",
      wrong=r"(?:sanctions?|disciplin\w*).{0,50}(?:only (?:paid )?employees|exclude volunteers)|volunteers.{0,40}(?:exempt from|not subject to).{0,30}(?:sanctions?|discipline)")
check(S + P, "Privacy and breach-policy sanctions and training", "padmin sanction workforce", "Provide workforce training on the applicable policies and appropriate sanctions for violations, including breach-policy violations where relevant.", r"train\w*.{0,75}(?:workforce|staff|employees)|(?:workforce|staff|employees).{0,65}train", r"(?:policy|privacy|breach|HIPAA).{0,80}(?:sanction|disciplin)|(?:sanction|disciplin).{0,80}(?:violation|noncompliance)")
check(U + I, "Security awareness for the entire workforce", "training workforce", "Include management and other workforce members in security awareness training.", r"security (?:awareness|training)|cybersecurity training", r"\b(?:all|every|entire)\s+(?:members? of (?:the |its )?)?(?:workforce|staff)|including (?:executives|management|leadership)",
      wrong=r"(?:security|cybersecurity).{0,30}training.{0,45}(?:IT staff only|only IT|optional for management)")
addr(U + I, "Periodic security reminders", "remind", "Provide recurring security reminders or assess and document the addressable specification.", r"(?:periodic|regular|ongoing|monthly|quarterly).{0,50}security (?:updates?|reminders?)")
addr(I, "Malicious software awareness procedures", "malware", "Address prevention, detection and workforce reporting of malicious software.", r"\b(?:malware|malicious software)\b", r"\b(?:prevent|guard|protect)\w*", r"\bdetect\w*", r"\breport\w*")
addr(A + U, "Login monitoring and discrepancies", "loginmon", "Monitor login attempts and report discrepancies, or document the addressable analysis.", r"(?:monitor|review|track)\w*.{0,55}log[- ]?in attempts", r"(?:report|escalat)\w*.{0,55}(?:discrepanc|anomal|failed log)")
addr(U, "Password management", "password", "Address creation, change and safeguarding of passwords, or document the addressable analysis.", r"(?:creat|set|assign)\w*.{0,50}password", r"(?:chang|reset|rotat)\w*.{0,45}password|password chang", r"(?:safeguard|protect|never share|must not share)\w*.{0,40}password|passwords?.{0,40}(?:confidential|must not be shared)")
check(U, "Technical access control and authorization", "access authgrant worksec minimum", "Limit ePHI system access to authorized persons or programs under privacy-compatible access rules.", r"role[- ]based|least privilege|minimum necessary", r"(?:restrict|limit)\w*.{0,75}(?:access|permissions)|only authori[sz]ed|grant\w*.{0,60}(?:access|privileges)")
addr(U, "Workforce authorization and clearance", "supervise clear grant", "Define authorization or supervision, and determine suitability for ePHI access before granting it.", r"(?:approve|authori[sz]|clear|supervis)\w*.{0,60}(?:workforce|staff|users?|access)", r"before (?:granting|provisioning|issu\w*)|verify.{0,50}(?:role|job duties|eligibility)|access request.{0,70}approval")
addr(U, "Access lifecycle and termination", "change terminate", "Document, review and modify permissions as duties change, and terminate access when employment or another workforce arrangement ends.", r"(?:review|recertify)\w*.{0,60}(?:access|privileges|permissions)|access review", r"(?:document|record)\w*.{0,60}(?:access|privileges|permissions)", r"(?:change|modify|adjust|reassess)\w*.{0,65}(?:access|privileges|permissions)|role chang", r"offboard|(?:revok|disabl|terminat|deactivat)\w*.{0,70}(?:access|accounts?).{0,80}(?:termination|separation|ends?)|(?:termination|separation).{0,60}(?:revok|disabl|terminat|deactivat)")
check(U, "Clearinghouse isolation if applicable", "isol", "Isolate an in-house health care clearinghouse's ePHI from unauthorized access by the larger organization.", r"(?:isolat|segregat|segmen|restrict)\w*.{0,75}clearinghouse|clearinghouse.{0,75}(?:isolat|segregat|segmen|unauthorized)", gate="clearing")
check(U, "Unique user identification", "unique workforce", "Assign identifiers individually so user activity can be attributed to the actual user.", r"(?:assign|issu|provid|requir|us)\w*.{0,75}(?:unique|individual|named|individualized).{0,32}(?:user|account|identif|login|credential)|(?:each user|each workforce member).{0,70}(?:unique|individual|own).{0,30}(?:ID|identif|account|credential)",
      wrong=r"(?:may|can|shall|will|must)\s+(?:all\s+)?(?:use|share)\s+(?:an?\s+|the\s+)?(?:common|shared|generic|group)\s+(?:user|account|log[- ]?in|credential|password)|(?:users?|staff|employees) (?:may|can|shall|will|must) share (?:accounts?|log[- ]?ins?|credentials?|passwords?)|shared (?:accounts?|log[- ]?ins?|credentials?) (?:are|is) (?:allowed|permitted|required)")
check(U, "Person or entity authentication", "auth", "Verify the claimed person or entity before granting access; credentials or MFA can be part of the procedure.", r"(?:verif|authenticat)\w*.{0,75}(?:identity|users?|person|credentials|entity)|(?:users?|personnel|entities).{0,65}(?:must|shall|are required to).{0,20}authenticat|\b(?:require|enforce)\w*.{0,45}(?:MFA|multi[- ]factor authentication)",
      wrong=r"(?:no authentication is required|without (?:any |identity )?authentication|authentication is (?:not required|optional) for all)")
check(U + CTYPE, "Emergency access to ePHI", "emaccess emode", "Provide an implementable procedure for obtaining necessary ePHI during an emergency.", r"break[- ]the[- ]glass|emergency access.{0,85}(?:procedure|account|authori|activat)|(?:obtain|access).{0,40}(?:ePHI|records).{0,60}(?:during|in an) emergency")
addr(U + W, "Inactivity termination", "logoff", "Address automatic session termination after a predetermined period of inactivity; document any reasonable alternative.", r"(?:auto\w*|session).{0,35}(?:log[- ]?off|sign[- ]?out|timeout|terminat)|(?:inactiv|idle).{0,55}(?:terminat|log[- ]?off)")
addr(U + W, "Encryption at rest", "encrypt", "Address an ePHI encryption and decryption mechanism; document an addressable decision and any reasonable equivalent alternative.", r"(?:encrypt\w*.{0,45}(?:at rest|stored|disk|device)|(?:at rest|stored|disk|device).{0,45}encrypt\w*)")
check(U + W, "Integrity and transmission safeguards", "integrity transmit corroborate transinteg transenc addr", "Protect ePHI from improper alteration or destruction and network interception; assess addressable integrity verification and transmission encryption.", r"\b(?:integrity|tamper|unauthorized alteration)\b", r"\b(?:TLS|encrypted transmission|encrypt\w* in transit|secure transmission|encrypted channel)\b")
check(A, "Audit recording and examination", "audit review", "Record and examine activity in systems containing or using ePHI; establish regular review of activity records such as logs, access reports and incident tracking reports.", r"(?:record|captur|log)\w*.{0,65}(?:access|events?|activit|transactions?)|\baudit logs? (?:shall|must|will) (?:record|capture)", r"(?:review|examin|monitor)\w*.{0,80}(?:logs?|trail|access reports?|system activity)|(?:logs?|audit trails?).{0,65}(?:reviewed|examined)", r"\b(?:daily|weekly|monthly|quarterly|regularly|periodic\w*|on a schedule)\b|every \d+ (?:days?|weeks?|months?)",
      wrong=r"(?:audit )?logs?.{0,55}(?:never reviewed|not reviewed|reviewed only (?:after|following) (?:a |an )?(?:breach|incident))|(?:only|solely) (?:after|following) (?:a |an )?(?:breach|incident).{0,55}review")
check(A, "Audit trail retention tied to audit needs", "graudit audit", "For official audit-trail records in GR5800-01, retain until audit requirements are met; a rotation interval is not a substitute.", r"(?:audit logs?|audit trails?|security logs?).{0,100}(?:until.{0,25}audit.{0,30}(?:met|complete|satisf)|hold.{0,45}audit)|until audit requirements (?:are )?met",
      wrong=r"(?:audit|security) (?:logs?|trails?).{0,90}(?:regardless of|even (?:if|during)).{0,40}(?:audit|hold)|(?:always|automatically).{0,40}(?:delete|purge|overwrite).{0,60}(?:audit|security) (?:logs?|trails?).{0,55}(?:without exception|regardless)")
check(W, "Facility access controls", "phys txgov", "Limit physical access to systems and facilities and allow properly authorized access.", r"(?:restrict|limit|control)\w*.{0,70}(?:physical access|facility access|server room)|(?:badge|keycard|key card).{0,55}(?:authori|restrict|required)")
addr(W, "Facility security and access validation", "physplan visitor", "Address facility and equipment protection, role and visitor validation, and access to software for testing and revision.", r"(?:visitor|escort|badge).{0,55}(?:escort|log|verify|authori|limit)|role[- ]based physical access", r"tamper|theft|unauthorized entry", r"(?:test|revision).{0,60}(?:software|access)|(?:software|access).{0,60}(?:test|revision)")
addr(W, "Physical security maintenance records", "repair", "Document security-related facility repairs and modifications such as changes to locks and doors.", r"(?:log|record|document)\w*.{0,65}(?:repair|lock change|physical security maintenance)")
addr(W + CTYPE, "Facility access in contingency operations", "physdr", "Provide facility access for authorized personnel during data recovery and emergency mode.", r"(?:facility|server room|physical) access.{0,80}(?:emergency|disaster|recovery)|(?:emergency|disaster|recovery).{0,70}(?:facility|server room|physical) access")
check(W, "Permitted workstation functions, use and surroundings", "wsuse wssecure", "Specify permitted tasks, how to perform them and physical conditions such as screen position, placement, or location for workstation classes.", r"(?:permitted|authorized|approved|proper|business).{0,35}(?:tasks?|functions?|purposes?|workstation use)", r"(?:lock|sign out|log off|never leave|supervis)\w*.{0,55}(?:screen|workstation|device|unattended)|(?:workstation|device).{0,60}(?:lock|log off)", r"privacy screen|screen position|public view|physical surroundings|secure location|restricted area")
check(W, "Physical workstation security", "wssecure phys", "Restrict access to workstations through physical safeguards for authorized users.", r"(?:lock|secure|physically restrict)\w*.{0,65}(?:room|workstation|laptop|device)|(?:workstation|device).{0,60}(?:locked (?:room|cabinet)|cable lock|physical safeguard)")
check(W, "Movement of hardware and electronic media", "media track", "Define receipt, removal and movement within facilities for hardware and media containing ePHI.", r"(?:receipt|receiv|check[- ]in)\w*.{0,75}(?:equipment|hardware|media|devices?)|(?:equipment|hardware|media|device).{0,75}(?:receipt|check[- ]in)", r"(?:remov|off[- ]site|check[- ]out|external transfer)", r"within (?:the )?facilit|internal (?:movement|transfer)|location chang")
addr(W, "Device custody and backup before movement", "track movebackup", "Assess tracking the device or media and responsible custodian, and creating an exact retrievable copy before movement when needed.", r"(?:inventory|log|track|record)\w*.{0,75}(?:movements?|custod|transfer)", r"(?:backup|retrievable.{0,16}cop).{0,75}before.{0,30}(?:mov|transport|transfer)|before.{0,40}(?:mov|transport|transfer).{0,75}(?:backup|retrievable.{0,16}cop)")
check(W + R, "Secure final ePHI disposition and reuse", "dispose reuse hrhold p2elect", "Provide secure final disposal of ePHI and its media and remove ePHI before media reuse; first apply retention and holds.", r"(?:saniti[sz]|securely (?:wipe|erase|destroy)|render.{0,30}non.retrievable).{0,80}(?:media|device|ePHI|data|records?)|(?:media|device|ePHI).{0,65}(?:saniti[sz]|secure erasure|destruct)", r"(?:before|prior to) (?:media )?re[- ]?use|re[- ]?use.{0,60}(?:after|only when).{0,30}(?:wip|erasure|saniti[sz]|removal)",
      wrong=r"(?:re[- ]?use|resell|donate).{0,65}(?:without|before).{0,32}(?:saniti[sz]|wip|eras|remov)")
check(I, "Respond to suspected and known incidents", "response incidentdef", "Identify and respond to suspected or known security incidents, including qualifying attempted interference, not just confirmed breaches.", r"(?:suspected|potential|attempted|known or suspected).{0,50}(?:incidents?|unauthori[sz]ed|compromise)", r"(?:identify|detect|triage|investigat|receiv)\w*.{0,70}(?:incident|reports?|alert)", r"(?:respond|escalat|contain|investigat)\w*.{0,65}(?:incident|reports?|alert)|incident.{0,55}(?:triage|response team|escalat)",
      wrong=r"(?:respond|investigat|report)\w*.{0,40}only (?:to )?(?:confirmed|successful)|(?:ignore|do not investigate|will not respond to).{0,40}(?:suspected|attempted)")
check(I, "Mitigation and incident outcomes", "response cahsafe", "Mitigate practicable harmful effects of known incidents and document incidents and their outcomes.", r"(?:mitigat|contain|minimi[sz])\w*.{0,70}(?:impact|harm|effects?|incident)", r"(?:document|log|record)\w*.{0,75}(?:incident|findings?|outcomes?)", r"outcomes?|lessons learned|resolution|closure report")
check(I + N, "Breach escalation distinct from incident response", "incidentdef response breachdef recipients", "Route possible unsecured-PHI breaches to the breach assessment and notification workflow; keep tracking other security incidents.", r"(?:privacy officer|breach notification|breach risk assessment).{0,75}(?:escalat|refer|report|triage)|(?:escalat|refer|report|triage)\w*.{0,75}(?:privacy officer|breach assessment|potential breach|breach notification)")
check(D + CTYPE, "Retrievable exact ePHI backup copies", "backup cahsafe", "Create and maintain exact, retrievable copies of ePHI, rather than solely configuration backups or partial exports.", r"(?:back[- ]?up|cop(?:y|ies))\w*.{0,65}(?:ePHI|electronic protected health information|patient data|clinical records)|(?:ePHI|patient data|clinical records).{0,60}(?:back[- ]?up|copied)", r"exact|complete (?:copies|backups?)|full (?:copies|backups?)|bit[- ]for[- ]bit", r"retriev\w*|restor\w*",
      wrong=r"(?:backups?|back[- ]?up).{0,60}(?:exclude|omit).{0,25}(?:all )?(?:ePHI|patient (?:data|records))|(?:ePHI|patient records).{0,25}(?:are not|will not be) backed up")
check(D + CTYPE, "Disaster recovery of lost data", "restore cont cahsafe", "Establish and implement a procedure for restoring lost data following events that damage ePHI systems.", r"(?:restor|recover)\w*.{0,65}(?:from backups?|lost data|data loss|systems?|ePHI|records?)|(?:lost data|ePHI).{0,60}(?:restor|recover)\w*", r"(?:disaster|failure|outage|loss|emergency).{0,85}(?:activat|restor|recover|fallback)|\b(?:recovery procedure|restoration procedure|restore sequence)\b")
check(CTYPE, "Protected operation in emergency mode", "emode cahsafe ibinf", "Continue critical business processes while protecting ePHI during emergency or downtime operation.", r"emergency mode|downtime|alternate workflow|continuity of operations", r"(?:continue|maintain|continuity).{0,75}(?:critical|patient care|operations)", r"(?:protect|safeguard|encrypt|secure|restrict).{0,75}(?:ePHI|PHI|confidential|records)")
addr(CTYPE + D, "Contingency testing and revision", "drtest", "Provide periodic testing and revision of the contingency plan, including evaluating backup restoration where appropriate.", r"(?:test|exercis|drill)\w*.{0,65}(?:contingency|recovery|restor|backup|downtime)|(?:contingency|recovery|restor|backup|downtime).{0,55}(?:test|exercise)", r"periodic|regular|annual|monthly|quarterly|semiannual|every \d+ (?:days?|weeks?|months?|years?)", r"(?:revis|updat|modif)\w*.{0,65}(?:plan|procedure)|(?:plan|procedure).{0,50}(?:updated|revised)")
addr(D + CTYPE, "Application and data criticality", "critical", "Assess relative criticality of applications and data to guide restoration and continuity.", r"(?:assess|rank|prioriti[sz]|classify)\w*.{0,75}(?:applications?|systems?|data)|(?:criticality analysis|restoration priorit)")
check(B, "Written business associate assurances", "assure subassure ba baalt ch285", "Use a qualifying written contract or other written arrangement for satisfactory assurances before a business associate handles ePHI.", r"\b(?:agreement|contract|memorandum of understanding)\b", r"(?:business associate|vendor).{0,85}(?:shall|must|agrees?|will).{0,50}(?:safeguard|protect|security)|(?:written agreement|execute a BAA).{0,65}(?:before|prior to|safeguard)",
      wrong=r"(?:oral|verbal) (?:agreement|assurances?).{0,35}(?:suffic|acceptable)|(?:no|not require\w*) (?:a )?(?:written )?(?:BAA|business associate agreement).{0,35}(?:for any|ever)")
check(B, "Business associate Security Rule compliance and subcontractor flow-down", "baflow subassure bacond", "Require applicable Security Rule compliance and written downstream assurances imposing the same applicable privacy restrictions and security requirements.", r"(?:comply|compliance).{0,70}(?:security rule|subpart C|HIPAA security)", r"subcontractors?.{0,90}(?:same restrictions|same obligations|same requirements|written (?:agreement|contract)|agree.{0,30}comply)|(?:agreement|contract).{0,75}subcontractors?",
      wrong=r"subcontractors?.{0,50}(?:need not|not required to).{0,40}(?:safeguard|comply|sign)|subcontractors? (?:may|can) use.{0,50}(?:any purpose|their own purposes)")
check(B, "Contractual limits on PHI uses and disclosures", "balimit authorize minimum", "Define permissible uses and disclosures and align them with applicable minimum-necessary limits; do not give vendors independent unrestricted use.", r"(?:use|disclos)\w*.{0,65}(?:only as|solely|only for|as permitted by|as required by)|permitted uses and disclosures", r"minimum necessary|minimum amount|limit.{0,60}(?:reasonably necessary|necessary for the purpose)",
      wrong=r"(?:vendor|business associate).{0,65}(?:any purpose|unrestricted use|sell PHI)|(?:use|disclose) PHI for (?:any purpose|its own marketing)")
check(B, "Business associate reports to the district", "bainc bareport", "Require reporting to the covered entity of known security incidents, impermissible uses or disclosures, and unsecured-PHI breaches.", r"(?:report|notif)\w*.{0,85}(?:covered entity|district|customer)", r"\bsecurity incidents?\b", r"\bbreach(?:es)? of unsecured (?:e?PHI|protected health information)\b|unsecured (?:e?PHI|protected health information) breach", r"(?:impermissible|unauthori[sz]ed|not provided for).{0,45}(?:use|disclos)|(?:use|disclos)\w*.{0,45}not (?:permitted|provided for)",
      wrong=r"(?:report|notif)\w*.{0,40}only (?:confirmed )?(?:data )?breach|no (?:need|requirement) to report.{0,30}security incident")
check(B, "Delegated Privacy Rule obligations", "badelegate pdocs", "When the BAA delegates a Privacy Rule duty, require the business associate to follow the requirements applicable to the covered entity for that duty.", r"(?:on behalf of|delegated|to the extent).{0,85}(?:privacy rule|individual rights|covered entity)", r"(?:comply|fulfill|perform)\w*.{0,85}(?:applicable|Privacy Rule|164\.52)", gate="delegate")
check(B, "End-of-contract PHI disposition", "bareturn dispose hrhold", "Address return or destruction of PHI on termination; reconcile infeasibility, continuing safeguards, and applicable public-records holds with counsel.", r"(?:return|destroy)\w*.{0,35}(?:or|and).{0,20}(?:return|destroy)|(?:return|destroy)\w*.{0,40}(?:all )?(?:PHI|protected health information).{0,55}(?:termination|expiration)", r"\btermination\b|\bexpiration\b|\bend of (?:the )?(?:contract|agreement)\b",
      wrong=r"(?:retain|keep)\w*.{0,45}(?:all )?PHI.{0,55}(?:indefinitely|for any purpose).{0,35}(?:after|following) termination")
check(P, "Privacy permissions, authorization and minimum necessary", "authorize tpo minimum cahconsent txbaseline", "Distinguish required disclosures, permitted uses and written authorizations. Apply minimum necessary where applicable and separately reconcile the CAH written-consent condition.", r"written (?:patient )?authori[sz]ation|written consent", r"treatment.{0,25}payment.{0,35}(?:health ?care )?operations|\bTPO\b|\brequired by law\b", r"minimum necessary|minimum amount|(?:limit|minimum).{0,60}(?:reasonably necessary|purpose)",
      wrong=r"(?:may|shall|will) disclose (?:all |any )?PHI (?:to anyone|to any requester)|minimum necessary (?:never applies|is optional)")
check(P, "Notice of privacy practices", "rights pdocs", "Provide an adequate notice of privacy practices and describe the district's privacy practices and individuals' rights.", r"(?:provide|publish|give|distribut|post|offer)\w*.{0,75}(?:notice of privacy practices|\bNPP\b)|(?:notice of privacy practices|\bNPP\b).{0,65}(?:available|distributed|provided|posted)")
check(P, "Privacy rights: restrictions, amendment and accounting", "rights restriction selfpay", "Provide procedures for restriction requests, applicable paid-in-full health-plan restrictions, amendment requests and accounting of disclosures.", r"request\w*.{0,45}restrict|restrict\w*.{0,35}requests?", r"paid in full|pay(?:s|ing)? in full|self[- ]pay.{0,60}(?:health plan|restrict)", r"request\w*.{0,40}amend|amendment request", r"accounting of (?:certain )?disclosures",
      wrong=r"(?:never|will not) (?:accept|consider|permit).{0,45}(?:request|restriction|amendment|accounting)")
check(P + N, "Complaint handling and nonretaliation", "padmin pdocs", "Provide a privacy or breach-policy complaint process and bar intimidation or retaliation.", r"(?:file|submit|receiv|investigat|handle)\w*.{0,60}complaints?|complaints?.{0,65}(?:contact|officer|submit|process)", r"non[- ]?retaliation|(?:no|without|prohibit\w*|not).{0,30}(?:retaliat|intimidat)")
check(P + R, "Patient inspection and copies of designated record sets", "drs rights p2access", "Allow inspection and copies of PHI in the designated record set, not just a portal subset, subject to applicable exclusions.", r"(?:inspect|view).{0,65}(?:copy|copies)|(?:copy|copies).{0,65}(?:inspect|view)", r"designated record set|\bDRS\b|medical.{0,20}billing records",
      wrong=r"(?:patients?|individuals?).{0,45}(?:may not inspect|cannot inspect|are denied (?:all )?access)|(?:provide|release|give)\w*.{0,20}only.{0,25}(?:portal summary|discharge summary)")
check(R, "Requested form and format", "format2 drs", "Provide the requested form and format when readily producible, including electronic copies where applicable.", r"requested (?:form|format)|form and format requested", r"readily producible|can (?:readily )?produce", wrong=r"(?:paper|hard cop(?:y|ies)) only|(?:never|will not|do not) (?:provide|release|send) electronic copies")
check(R, "Access-copy fees", "fees cost post", "Limit charges to permissible reasonable cost-based components; do not charge for searching or retrieving the records.", r"reasonable.{0,12}cost[- ]based|actual copying (?:labor|costs?)", r"(?:no|not (?:charge|include)|exclude\w*|prohibit\w*).{0,40}(?:retrieval|search)", wrong=r"(?:charge|assess|add|include)\w*.{0,35}(?:retrieval|search) (?:fee|charge|cost)|\$\s*\d+(?:\.\d+)?\s+(?:search|retrieval)\s+fee")
check(R, "Personal representatives", "rep drs", "Verify representative authority under applicable law and process authorized requests rather than excluding all representatives.", r"(?:verif|confirm|validat)\w*.{0,65}(?:representative|authority|guardianship)|personal representative.{0,55}(?:proof|authority|verification)",
      wrong=r"(?:no|never accept).{0,25}(?:personal )?representative requests|(?:representatives|guardians) (?:cannot|may not) (?:request|access)")
check(P + R, "CAH controls on use, release and removal", "cahrelease cahconsent cahsafe authorize", "Govern record use, removal and release in writing; route disclosures not required by law through the CAH written-consent analysis.", r"(?:record (?:use|handling)|use of (?:clinical |medical )?records)", r"(?:remov|check[- ]out)\w*.{0,70}(?:records?|charts?)|records?.{0,55}(?:remov|check[- ]out)", r"written (?:patient )?consent.{0,80}(?:required by law|release|disclos)|(?:release|disclos).{0,80}written (?:patient )?consent",
      wrong=r"(?:release|disclose).{0,65}(?:with verbal consent only|without consent in all cases)")
check(R, "CAH written clinical records system and professional custodian", "cahsys cahquality cahstaff", "Maintain a written records system with a designated professional and legible, complete, accurate, accessible, organized records.", r"(?:clinical|medical) records system|health information management", r"(?:designat|appoint)\w*.{0,60}(?:professional|custodian|records manager)|(?:custodian|records manager|HIM director).{0,60}(?:responsible|maintain)", r"\blegible\b", r"\baccurate\w*\b", r"\bcomplete\w*\b", r"\baccessible\b", r"\borgani[sz]\w*\b")
check(R, "CAH required clinical content", "cahdata1 cahdata2 cahdata3 cahsign", "Specify applicable identification, consent, history, assessment, disposition and instructions; exams, tests and consults; orders, treatment, medications, nursing and progress information; and dated signatures.", r"(?:patient identification|demographic|social data)", r"informed consent", r"medical history|health history", r"disposition|discharge instructions", r"laboratory|diagnostic test", r"orders?", r"medications?", r"nursing notes|progress notes", r"dated signatures?|signatures?.{0,30}dated", gate="cahcontent")
check(P + R, "CAH electronic admission, discharge and transfer notices", "adt adtops adtdata adtwhen adtwho", "If the CAH uses a conformant system, keep notifications operational; identify patient, treating practitioner and sender; send at registration/admission and at or immediately before discharge/transfer subject to law and privacy preferences, with reasonable recipient outreach.", r"patient name", r"(?:treating practitioner|treating provider) name", r"(?:sending institution|sending facility) name", r"registration|admission", r"discharge|transfer", r"privacy preferences|patient preferences", r"post[- ]acute|primary care", gate="adt")
check(N, "Presumption of breach, assessment and documented exceptions", "breachdef presume harm bexception bexception2", "Presume impermissible PHI use or disclosure is a breach unless a regulatory exception applies or a risk assessment demonstrates a low probability of compromise; do not use the old harm test.", r"presum\w*.{0,50}breach|default.{0,45}breach", r"risk assessment", r"low probability.{0,75}compromis", r"(?:document|record)\w*.{0,60}(?:risk assessment|exception|determination)", wrong=r"(?:notify|report)\w*.{0,55}only.{0,36}(?:significant harm|actual harm|financial harm)|(?:no significant risk of harm|harm standard).{0,55}(?:no notice|no notification|no breach|determines whether|means no)|(?:no|without) (?:actual |significant )?harm.{0,35}(?:no notice|no notification|not a breach)")
check(N, "HIPAA breach recipients and proof of disposition", "recipients bproof bmethod bcontent", "Route unsecured-PHI notices to affected individuals, HHS and, when applicable, media; record notices or the basis for not notifying.", r"(?:notif|mail|send)\w*.{0,70}(?:affected|individuals?|patients?)", r"\b(?:HHS|Secretary|OCR)\b", r"\bmedia\b", r"(?:document|retain|record|log)\w*.{0,85}(?:notice|notifications?|no breach|risk assessment)", wrong=r"(?:HHS|OCR|the Secretary|media).{0,38}(?:never notified|never receives notice)")
check(N, "HIPAA individual breach notice method and content", "bmethod bcontent bind", "Use first-class mail or affirmatively agreed electronic notice as applicable; address substitute notice and meaningful notice content, including circumstances and protective steps.", r"first[- ]class mail", r"(?:affirmativ|consent|opt[- ]in|agree).{0,55}(?:email|electronic)|(?:email|electronic).{0,55}(?:affirmativ|consent|opt[- ]in|agree)", r"substitute notice", r"(?:what happened|description of (?:the breach|what occurred)|circumstances of (?:the )?breach)", r"(?:steps|actions).{0,50}(?:protect|mitigat)",
      wrong=r"(?:email|electronic notice) only.{0,40}(?:all|regardless)|(?:all|every) (?:notice|notification).{0,50}(?:email only|no mail)")
check(N, "Discovery and business associate agency", "bind discovery bainc", "Distinguish discovery from completion of an investigation and assess whether business associate knowledge is imputed to the district under agency principles.", r"(?:discovery|known or reasonably|should have (?:known|discovered))", r"(?:agency|business associate.{0,25}agent|imput\w*)", wrong=r"(?:clock|deadline).{0,60}(?:starts?|begins?|runs?).{0,35}(?:after|upon).{0,35}(?:complet\w* the investigation|final confirmation|board approval)")
check(N, "Law-enforcement delay: separate federal and Texas rules", "laworal lawwrite txpolice", "Specify federal documentation and the oral-delay limit absent a qualifying written instruction; separately track the Texas agency's instruction and clearance if Texas law applies.", r"(?:law enforcement|police).{0,80}(?:delay|impede)|delay.{0,75}law enforcement", r"oral|verbally", r"written (?:statement|request|instruction)", r"(?:document|record)\w*.{0,70}(?:identity|officer|statement)")
check(N + B, "Texas third-party data owner notice", "txowner bainc baclock", "If Texas §521.053(c) applies, report immediately on discovery to the owner or license holder when the acquisition condition is met; do not substitute the federal outer cap.", r"(?:immediate\w*|upon discovery).{0,80}(?:data owner|license holder|licensor)|(?:owner|license holder).{0,80}(?:immediate\w*|upon discovery)", gate="txbreach", mode="conditional")
check(N, "Texas AG submission and content", "txag txagwhen txaghow txagcontent", "For a covered Texas event, report as soon as practicable via the AG's electronic form; include circumstances, Texas counts and direct notices, measures taken/planned and law-enforcement involvement.", r"attorney general|\bOAG\b", r"as soon as practicable|promptly", r"(?:online|electronic|web).{0,40}form|(?:AG|attorney general).{0,40}(?:website|portal)", r"(?:residents?|texans?).{0,50}(?:affected|notified)|(?:number|count).{0,45}(?:affected|residents)", r"law enforcement", r"measures taken|mitigation steps",
      gate="txbreach", mode="conditional")
check(N, "Texas notice methods and substitute prerequisites", "txnotice txsub txind", "If §521.053 applies, distinguish written, qualifying electronic and substitute notice, or a qualifying internal procedure; verify the cost, count or insufficient-contact predicate for substitute notice.", r"last known address|written notice", r"e[- ]?sign|15 U\.?S\.?C\.?.{0,8}7001|electronic notice", r"insufficient contact|not have sufficient contact|\$250,?000|500,?000", gate="txbreach", mode="conditional")
check(N, "Texas consumer reporting agency notice", "txcra txind", "If the rule applies and more than 10,000 people require notice at one time, notify nationwide consumer reporting agencies without unreasonable delay about timing, distribution and content.", r"consumer reporting agenc|credit bureaus?", r"without unreasonable delay|promptly", r"\btiming\b", r"\bdistribution\b", r"\bcontent\b", gate="txbreach", mode="conditional")
check(A + N + I + D + CTYPE + R, "Preservation holds suspend routine destruction", "hrhold hrholdend cahret graudit pia", "Suspend relevant destruction for litigation, claims, negotiations, audits, public-information requests, administrative and other qualifying actions until resolution and the applicable minimum have both been satisfied.", r"(?:suspend|stop|freeze|preserv|hold|not destroy)\w*.{0,75}(?:destruction|deletion|audit|litigat|records?|purge)|(?:litigation|legal|records) holds?", r"litigation|pending proceeding", r"public information (?:act )?request|\bPIA request|\bopen records request", r"\baudit\b", r"resolv|resolution|later of|whichever (?:is )?later",
      wrong=r"(?:delete|destroy|purge|overwrite)\w*.{0,90}(?:regardless of|despite|even during).{0,40}(?:litigation|hold|audit|public information request)|(?:no|not subject to).{0,12}(?:legal|litigation|preservation) holds?")
check(R + D + CTYPE, "Official records, combined records and continued readability", "hrofficial hrcombine hraccess grdb grhardware", "Identify official copies, apply the longest period to inseparable series, and ensure electronic records remain readable and usable through retention and holds.", r"official (?:record|copy)|record copy|system of record", r"longest (?:applicable )?(?:retention|period)|inseparab|not severable", r"(?:readable|usable|retrievable|access)\w*.{0,80}(?:throughout|retention|migrat)|(?:hardware|software).{0,60}(?:retriev|read|access)")
check(A + R, "Finding aids and retrieval dependencies", "grindex grhardware grdb", "Retain finding aids until associated records are destroyed, and preserve needed hardware documentation or a usable migration for retained records.", r"(?:index|finding aid|tracking system).{0,75}until.{0,55}(?:records?|destruction)", r"(?:hardware documentation|configuration|system documentation).{0,60}(?:retain|preserv|migrat|retriev)|retain.{0,80}(?:hardware documentation|configuration)", gate="dependencies")
check(R, "Hospital charts: later of service-based floor and age 21", "hrpatient cahret hrholdend", "Keep hospital records through the later of ten years from last service and age 21, and meet the separate CAH last-entry floor and applicable holds.", r"(?:age|turns?|birthday).{0,12}(?:21|twenty[- ]one)|(?:21(?:st)?|twenty[- ]first).{0,15}birthday", r"whichever (?:is )?later|later of|longer of", wrong=r"(?:until|at) (?:the patient(?:'s)? )?(?:age |turns? )?(?:18|nineteen|eighteen)(?:th)?(?: birthday|\b)|(?:until|at) (?:the patient's )?18th birthday",
      mode="stricter")
check(R, "Chart components and ancillary record series", "hritems hrpatient hrtransfer hrblood hrek", "Apply chart retention to laboratory, therapy and imaging material in the chart; classify separately filed transfer, blood-bank and other standalone series under their own schedules.", r"(?:lab(?:oratory)?|imaging|radiology|therapy).{0,80}(?:part of|incorporat|included|same retention).{0,55}(?:chart|patient record|medical record)", gate="ancillary")
check(R, "Blood bank records without an expiration date", "hrblood hrbloodperm", "Keep blood bank records for the later of ten years from completed processing and six months after latest product expiration; retain permanently if there is no expiration date.", r"(?:no|without an?) expiration date.{0,65}(?:permanent|indefinit)|permanent.{0,65}(?:no|without an?) expiration date", r"whichever (?:is )?later|later of", gate="blood")
check(P + B + S + A + N + I + R, "Public-information routing and protected material", "pia piacontract piapolicy piastaff committee hrhold", "Route requests to the district's public-information process; distinguish policies, public contracts and completed reports from legally confidential content and preserve requested records.", r"(?:public information|open records|\bPIA\b).{0,80}(?:officer|coordinator|request|counsel)|(?:route|refer|forward)\w*.{0,70}(?:public information|open records|\bPIA\b)", r"redact|confidential|withhold",
      wrong=r"(?:all|every) (?:policy|policies|contracts?|audit reports?).{0,60}(?:exempt from|never subject to).{0,35}(?:PIA|public information|disclosure)|(?:release|publish).{0,45}(?:unredacted PHI|all patient records).{0,65}(?:public|PIA)", gate="public")
check(P + S + A + N + I, "Medical committee confidentiality and closed meetings", "committee closed closedwho oma quorum", "Protect qualifying medical committee material. Identify the specific board-meeting exception and use the required closed-meeting procedures; do not treat every privacy or security discussion as automatically closed.", r"(?:medical committee|peer review committee|compliance officer).{0,75}(?:confidential|closed meeting|executive session)|(?:closed meeting|executive session).{0,75}(?:medical committee|peer review committee|compliance officer)", r"subchapter E|551|open meetings", wrong=r"(?:all|every|any) (?:board|compliance|security|privacy) (?:meetings?|discussions?).{0,65}(?:shall|must|automatically).{0,25}(?:closed|executive session)", gate="board")
check(P + R + I + CTYPE + U, "Information blocking: security-based interference", "ibfit ibpolicy ibalt ibscope", "If relying on the security exception, tailor the practice to the specific EHI risk and apply it consistently and nondiscriminatorily; use a written, risk-based, standards-aligned policy with objective parameters or document a fact-specific determination with no less interfering reasonable alternative.", r"(?:tailor|specific).{0,50}(?:security )?risk", r"non[- ]?discriminat", r"(?:objective|defined).{0,35}(?:timeframes?|time frames?|parameters)|(?:no|without).{0,35}less (?:restrictive|interfer)", wrong=r"(?:deny|block|suspend|withhold).{0,50}(?:all|every).{0,45}(?:patient access|EHI (?:access|exchange)).{0,55}(?:indefinitely|until further notice)|(?:any|all) security polic\w*.{0,55}(?:automatically|always).{0,35}(?:exception|exempt)", gate="interfere")
check(P + B + W + I + R, "Part 2 safeguards for paper and electronic records", "p2form p2paper p2paperdest p2elect p2deid cahsafe", "For covered Part 2 records, use formal policies for paper transfer, removal, secure storage, access, destruction and de-identification, and electronic creation, receipt, storage, transmission, access and nonretrievable sanitization.", r"(?:Part 2|SUD).{0,85}(?:records?|information)|(?:records?|information).{0,85}Part 2", r"(?:locked file|secure room|locked cabinet)", r"transmi(?:t|ssion)|transfer", r"saniti[sz]|non[- ]?retrievable", r"de[- ]?identif", gate="holder")
check(P, "Part 2 consent and redisclosure", "p2tpo p2notice p2noseg p2state", "Distinguish an applicable single treatment/payment/operations consent and downstream redisclosure from blanket permission; address the notice and consent-copy or scope requirements when disclosing with consent.", r"single consent|consent.{0,75}(?:\bTPO\b|treatment.{0,25}payment)", r"(?:accompan|include|send|provid)\w*.{0,70}(?:redisclosure notice|notice of disclosure|notice.{0,25}consent|copy of (?:the )?consent)", wrong=r"Part 2 records?.{0,60}(?:may|can).{0,35}(?:freely redisclos|without any restriction)", gate="holder")
check(P + R, "Part 2 requests, proceedings and patient access", "p2legal p2reply p2proceed p2state p2access drs", "Do not release Part 2 records on a subpoena alone or affirm diagnosis in a denial; protect against use in proceedings against the patient and preserve applicable patient access rights.", r"subpoena.{0,65}(?:alone|not sufficient|court order)|Part 2 court order", r"(?:not|without).{0,55}(?:confirm|reveal|acknowledge).{0,55}(?:SUD|substance use|diagnos|patient)", r"(?:proceedings|civil|criminal).{0,65}(?:against (?:the )?patient|Part 2)|against (?:the )?patient.{0,50}(?:proceedings|civil|criminal)", wrong=r"(?:disclose|release).{0,45}Part 2.{0,50}(?:subpoena alone|any subpoena)", gate="holder")
check(P, "Part 2 program complaints and patient restrictions", "p2complaint p2retal selfpay", "Provide program and HHS complaint pathways, prohibit retaliation and waiver, and address Part 2 restriction requests including applicable paid-in-full services.", r"complaints?.{0,60}(?:process|file|submit|officer|Secretary|HHS)|(?:file|submit|receiv)\w*.{0,60}complaint", r"non[- ]?retaliation|(?:not|prohibit\w*).{0,40}retaliat", r"(?:no|not require\w*).{0,30}waiv", r"paid in full|self[- ]pay.{0,60}restrict", gate="program")
check(P, "Surviving Part 2 notice-of-privacy-practices changes", "vac rights p2def", "Screen the district's notice for the surviving Part 2 changes; do not discard them with the vacated reproductive-health provisions.", r"(?:NPP|notice of privacy practices).{0,95}(?:Part 2|SUD)|(?:Part 2|SUD).{0,95}(?:NPP|notice of privacy practices)", gate="holder")
check(B, "Part 2 qualified-service-organization arrangements", "p2qso p2form baflow", "Establish which vendor functions are QSO functions; address Part 2 contract terms separately from the HIPAA analysis.", r"qualified service organization agreement|\bQSOA\b|Part 2.{0,80}(?:written|contractual) (?:agreement|assurances?)", gate="qso")
check(N + I, "Part 2 program breach notification", "p2notify recipients bproof txag", "Apply the HIPAA-aligned notification process to unsecured Part 2 records of a covered program; separately assess recipient and QSO roles.", r"(?:Part 2|SUD).{0,75}(?:breach|notification)|(?:breach|notification).{0,75}(?:Part 2|SUD)", r"unsecured", r"(?:45 CFR (?:160|164)|HIPAA|HHS|Secretary)", gate="program")
check(P + B + A + R, "Part 2 management and government oversight audits", "p2audit p2auditret p2state", "Distinguish §2.53 audits from ordinary security log review and consent-based operations. For applicable disclosures verify auditor qualification, written restrictions, retention, and secure return or destruction where required.", r"(?:agrees?|agreement|assurances?).{0,45}in writing|written (?:agreement|assurances?)", r"(?:limit|prohibit).{0,45}(?:redisclos|further disclosure)", r"(?:retain|retention).{0,60}(?:applicable|schedule|law)", r"secure.{0,35}(?:destruct|saniti[sz])|(?:return|destroy).{0,65}(?:records?|information)", gate="p2audit")
check(R + D, "Disposition on Part 2 program discontinuation or acquisition", "p2close p2consent p2closedpaper p2closedenc p2keys p2label p2end hrhold", "Apply the written-consent, required-retention and applicable statutory exceptions; for legally retained records use the labeled custody, paper sanitization or electronic encryption/key-separation procedures, then sanitize or destroy as required.", r"written consent", r"(?:legal|statutory|required).{0,40}retention|retain\w*.{0,50}required by law", r"\blabel\w*\b", r"\bencrypt\w*\b", r"(?:decryption|keys?).{0,65}(?:separate|apart)|separate.{0,60}(?:key|decrypt)", r"\bsaniti[sz]\w*\b", gate="closure")
check(P + U + N + R, "QHIN Individual Access Services safeguards", "ias iasnotice iasdelete iasexport iasenc iasid iasclock", "For an actual QHIN IAS provider, require express consent and a public notice, qualified independent identity verification, encryption, computable export and deletion subject to applicable law and the audit-log exception.", r"express consent", r"public.{0,45}(?:privacy|security) notice|(?:privacy|security) notice.{0,45}public", r"computable.{0,40}(?:export|format)|export.{0,45}computable", r"delet\w*.{0,65}request", r"audit logs?", r"encrypt", r"independent.{0,45}credential", gate="ias")


@dataclass(frozen=True)
class Limit:
    types: str
    topic: str
    refs: str
    subject: str
    value: int
    unit: str
    direction: str
    trigger: str = ""
    gate: str = ""
    strict: str = ""


LIMITS = [
    Limit(N, "HIPAA individual notice: 60 calendar days from discovery", "bind discovery txind",
          r"(?:notif\w*|notic\w*|inform\w*).{0,75}(?:affected individuals?|patients?|individuals?)|(?:affected individuals?|patients?|individuals?).{0,65}(?:notif\w*|notic\w*)", 60, "day", "max", r"discov|known or reasonably|should have known"),
    Limit(N + B, "HIPAA business associate notice: 60 days from discovery", "bainc baclock txowner",
          r"(?:business associate|\bBA\b|vendor|subcontractor).{0,100}(?:notify|report|notice|notified)|(?:notify|report|notice).{0,65}(?:covered entity|district)", 60, "day", "max", r"discov"),
    Limit(N, "Federal oral law-enforcement delay: no more than 30 days absent qualifying writing", "laworal lawwrite",
          r"(?:oral|verbal).{0,90}(?:law enforcement|officer|delay|request)|(?:law enforcement|officer).{0,70}(?:oral|verbal)", 30, "day", "max", gate="lawdelay"),
    Limit(N, "Texas AG notice: 30 days from determination", "txag txagwhen bind",
          r"\b(?:texas |state )?attorney general\b|\bOAG\b|\bTexas AG\b|\bAG notice\b", 30, "day", "max", r"determin\w*|conclud\w*.{0,30}breach", "txbreach"),
    Limit(N, "Texas AG notice: at least 250 Texas residents", "txag txaghow",
          r"\battorney general\b|\bOAG\b|\bTexas AG\b|\bAG notice\b", 250, "people", "threshold", r"\b(?:Texas|of this state|Texans?)\b", "txbreach", "inclusive"),
    Limit(N, "Texas consumer reporting agencies: more than 10,000 at one time", "txcra",
          r"consumer reporting agenc|credit bureaus?", 10000, "people", "threshold", r"at one time|at once|simultaneous", "txbreach", "exclusive"),
    Limit(N, "Texas affected-person notice: outer 60-day determination limit", "txind bind txpolice",
          r"(?:Texas|521\.053).{0,95}(?:individual|patient|affected person)|(?:affected (?:persons?|individuals?)|patient notice).{0,65}(?:under Texas|521\.053)", 60, "day", "max", r"determin\w*", "txbreach"),
    Limit(N + B, "Texas third-party notice is immediate", "txowner bainc",
          r"\b(?:data owner|information owner|owner or license holder|license holder|licensor)\b", 0, "day", "max", r"discover", "txbreach"),
    Limit(R, "Local hospital chart retention: at least 10 years from last service", "hrpatient cahret hrholdend",
          r"\b(?:hospital (?:medical |patient |clinical )?records?|patient (?:charts?|records?)|medical records?|clinical records?|HR4800-04)\b", 10, "year", "min", r"last (?:date of )?(?:service|encounter|visit|treatment)|last date on which service|last (?:treatment|service) date", strict="texas"),
    Limit(R, "CAH clinical records: at least six years from last entry", "cahret hrpatient",
          r"\b(?:CAH (?:clinical )?records?|clinical records?|medical records?|hospital (?:patient )?records?|patient (?:records?|charts?)|485\.638)\b", 6, "year", "min", r"last (?:record )?entry|last (?:chart )?entry|final entry"),
    Limit(R, "Transfer memoranda: five years", "hrtransfer", r"transfer memorand|HR4800-05", 5, "year", "min", gate="transfer"),
    Limit(R, "Standalone EKG retention: ten years", "hrek hritems", r"\bEKGs?\b|\bECGs?\b|electrocardiograms?|HR4800-22", 10, "year", "min", gate="ekg"),
    Limit(R, "Medicare billing and cost reports: five years after settlement month", "hrmedicare", r"Medicare.{0,55}(?:billing|cost reports?)|cost reports?|HR4750-04", 5, "year", "min", r"(?:month.{0,45}settl|settlement month)", "medicare"),
    Limit(R, "Medicaid provider records: five years from service plus unresolved matters", "hrmedicaid hrholdend", r"Medicaid.{0,60}(?:records?|services?)|HR4750-12a", 5, "year", "min", r"(?:date of service|service date)", "medicaid"),
    Limit(R, "Freestanding Medicaid RHC records: six years", "hrrhcf hrmedicaid", r"free[- ]?standing.{0,45}(?:RHC|rural health clinic)|HR4750-12b", 6, "year", "min", gate="rhcf"),
    Limit(R, "Hospital-based Medicaid RHC records: ten years", "hrrhch hrmedicaid", r"hospital[- ]based.{0,45}(?:RHC|rural health clinic)|HR4750-12c", 10, "year", "min", gate="rhch"),
    Limit(R + D, "Discontinued Part 2 program: prior electronic media sanitization within one year", "p2sanitize p2end", r"saniti[sz]\w*.{0,70}(?:original|prior|source|old|media)|(?:original|prior|source|old) (?:electronic )?media.{0,65}saniti[sz]", 1, "year", "max", r"discontinu|acquisition|closure", "closure"),
    Limit(N, "QHIN IAS individual notice: 60 calendar days from discovery", "iasclock", r"\b(?:IAS|QHIN|Individual Access Services)\b.{0,85}(?:notice|notif)|(?:notice|notif).{0,65}\b(?:IAS|QHIN)\b", 60, "day", "max", r"discov", "ias"),
]


TYPES = {
    P: ("HIPAA privacy policies and procedures", r"privacy (?:manual|polic(?:y|ies)|practices|procedures)|HIPAA privacy|notice of privacy practices",
        (r"\bminimum necessary\b", r"\b(?:treatment,? payment|TPO)\b", r"notice of privacy practices", r"PHI.{0,45}authori[sz]ation")),
    B: ("business associate agreement", r"business associate (?:agreement|contract|addendum)|\bBAA\b",
        (r"business associate (?:shall|agrees|must|will)", r"covered entity.{0,50}business associate", r"subcontractor.{0,60}restrictions")),
    S: ("workforce sanctions policy", r"\bsanctions?\b|disciplin\w* (?:policy|procedure|action)",
        (r"(?:workforce|employees?).{0,55}(?:disciplin|sanction)", r"(?:apply|appropriate|impose).{0,40}sanctions?", r"disciplin\w* (?:up to|including) termination")),
    U: ("user identification and authentication policy", r"authentication|user identif|identity and access|(?:account|access) (?:management|control)|login security",
        (r"unique (?:user|login|account|identif)", r"\b(?:MFA|multi[- ]factor authentication)\b", r"(?:user|account).{0,40}(?:authentication|credentials)", r"(?:shared|individual) (?:accounts|credentials)")),
    A: ("audit logging and review policy", r"audit (?:log|trail|controls?|logging|review)|information system activity review|security logs?",
        (r"\baudit (?:logs?|trails?|logging)\b", r"(?:review|monitor).{0,55}(?:logs|access reports)", r"log.{0,35}(?:retention|events)")),
    W: ("workstation and device use policy", r"workstation|(?:device|media) (?:use|controls?|security|management|disposal)|portable devices|acceptable use",
        (r"\bworkstations?\b", r"portable (?:devices?|media)", r"(?:re[- ]?use|wipe|saniti[sz]).{0,45}media")),
    N: ("breach notification policy", r"\bbreach(?:es)? (?:notification|reporting|response)|^breach(?:es)?$|unsecured PHI breach",
        (r"breach.{0,45}notif", r"\b(?:affected individuals|Texas attorney general)\b", r"\blow probability.{0,40}compromise", r"\b(?:164\.404|521\.053)\b")),
    I: ("security incident response policy", r"incident (?:response|handling|management|procedures)|security incidents?",
        (r"(?:suspected|known) (?:security )?incidents?", r"incident response", r"(?:contain|mitigat|eradicate).{0,45}(?:security )?incidents?")),
    D: ("data backup policy", r"\bback[- ]?ups?\b|backing up|data copies",
        (r"(?:ePHI|data|system).{0,50}back[- ]?ups?", r"\b(?:full|incremental|off.site|immutable) backups?", r"restor\w*.{0,40}backups?")),
    CTYPE: ("contingency planning policy", r"contingency (?:plan|polic)|disaster recovery|emergency mode|downtime (?:plan|procedures)|continuity of operations",
            (r"disaster recovery", r"emergency mode", r"contingency plan", r"(?:restor|recover)\w*.{0,65}(?:disaster|outage|system failure)")),
    R: ("patient records access, retention or destruction policy", r"patient access|right of access|medical records?|records? (?:access|retention|destruction|release|disposition)|release of information|retention schedule",
        (r"designated record set", r"(?:retain|destroy).{0,55}(?:patient|medical|clinical) records", r"(?:patient|individual).{0,65}(?:copy|inspect).{0,55}(?:PHI|records)", r"\bHR4800-04\b", r"(?:medical|patient|clinical) records?.{0,50}\b(?:years|days)\b")),
}

SIGNALS = {
    "program": r"(?:district|hospital|clinic|we)\s+(?:(?:currently|also)\s+)?(?:operates?|runs?|is)\s+(?:an? |its )?(?:federally assisted (?:SUD|substance use disorder)|(?:42 CFR )?Part 2 )|our federally assisted (?:SUD|substance use disorder) program",
    "holder": r"(?:we|district|hospital|clinic)\s+(?:receiv\w*|hold\w*|maintain\w*)\s+(?:covered |confidential )?(?:42 CFR )?Part 2 records|(?:we are|district is|hospital is) (?:a )?lawful holder",
    "sud": r"\b(?:Part 2|substance use disorder|SUD|QSOA)\b",
    "clearing": r"(?:operates?|runs?|includes?|is) (?:an? |its )?(?:health ?care )?clearinghouse",
    "delegate": r"(?:delegate|perform|provide|fulfill|process|handle)\w*.{0,75}(?:access requests?|amendment requests?|accountings?|covered entity's obligation|privacy rule dut)",
    "cahcontent": r"clinical records system|chart content|clinical documentation|patient record contents",
    "adt": r"\b170\.205\(d\)\(2\)|\bADT notifications?\b|admission.{0,50}discharge.{0,45}transfer notifications?",
    "txbreach": r"\b521\.053\b|Texas.{0,40}breach|(?:attorney general|\bOAG\b).{0,60}(?:notif|breach)|\bTexas residents\b",
    "lawdelay": r"law enforcement|oral (?:request|statement)|police.{0,55}delay",
    "dependencies": r"finding aids?|GR5800-0[234]|hardware documentation|(?:system|database) migration",
    "ancillary": r"blood bank|transfer memorand|radiology|laboratory records?|therapy records?|\bEKGs?\b",
    "transfer": r"transfer memorand|HR4800-05",
    "ekg": r"\bEKGs?\b|\bECGs?\b|electrocardiograms?|HR4800-22",
    "blood": r"blood bank|HR4800-21",
    "medicare": r"medicare.{0,55}(?:billing|cost reports?)|cost report|HR4750-04",
    "medicaid": r"medicaid.{0,60}(?:record|provider)|HR4750-12",
    "rhcf": r"free[- ]?standing.{0,45}(?:RHC|rural health clinic)|HR4750-12b",
    "rhch": r"hospital[- ]based.{0,45}(?:RHC|rural health clinic)|HR4750-12c",
    "board": r"executive session|closed meeting|board (?:meeting|agenda)|open meetings|medical (?:peer review )?committee",
    "public": r"public information act|open records|public information requests?|public disclosure|\bPIA\b",
    "interfere": r"information blocking|security exception|(?:suspend|disable|deny|delay|block|withhold)\w*.{0,65}(?:portal|patient access|EHI|exchange|data release)",
    "qso": r"\bQSOA?\b|qualified service organization",
    "p2audit": r"(?:Part 2|SUD).{0,75}(?:audit|evaluat)|(?:audit|evaluat).{0,75}(?:Part 2|SUD)|\b2\.53\b",
    "closure": r"(?:Part 2|SUD).{0,70}(?:discontin|closure|acquisit)|(?:discontin|closure|acquisit).{0,70}(?:Part 2|SUD)|\b2\.19\b",
    "tefca": r"\bTEFCA\b|\bQHIN\b|Individual Access Services",
    "qhrole": r"(?:district|hospital|we) (?:is|are|operates? as) (?:a |the )?(?:designated )?QHIN\b",
    "ias": r"\b(?:Individual Access Services|QHIN IAS)\b",
    "cert": r"\b(?:CEHRT|ONC[- ]certified|certified (?:health IT|EHR)|170\.315)\b",
    "north": r"\bnorth runnels(?: county)? hospital district\b",
    "eastland": r"\beastland(?: memorial hospital district| county)\b",
    "runnels": r"\brunnels county hospital district\b",
    "ch281": r"\b(?:chapter|ch\.)\s*281\b|281\.073",
    "payapi": r"\bCMS[- ]0057\b|Provider Access API|Payer.to.Payer API|Electronic Prior Authorization|Promoting Interoperability",
    "ada": r"\bWCAG\b|patient portal|mobile app|web accessibility",
    "ai": r"\b(?:AI|genAI|generative AI|artificial intelligence|algorithmic|automated decision|decision support|TRAIGA|HB\s*149|SB\s*815)\b",
    "cyber": r"\b(?:2054|2063)\.\d+\b|Texas Cyber Command|\bDIR\b|state agency",
    "vac": r"\b164\.509\b|reproductive.{0,65}attestation|attestation.{0,65}reproductive|\bPurl\b",
    "trs": r"telecommunications relay|\bTRS\b",
    "hie": r"\b(?:HIE|HIN)\b|health information exchange",
    "physician": r"(?:employ\w*.{0,55}physicians?|physicians?.{0,35}employ\w*|independent medical judgment)",
    "communicable": r"reportable disease|communicable disease|immunization registry|disease reporting",
}


@lru_cache(maxsize=None)
def pattern(expr):
    return re.compile(expr, re.IGNORECASE)


SENTENCES = re.compile(r"(?<=[!?])\s+|(?<=\.)[ \t]+(?=[A-Z#*])|;[ \t]+")
WORD = re.compile(r"\S+")
BULLET = re.compile(r"^\s*(?:[-+*]\s+|\d+[.)]\s+|\|)")
MD_HEAD = re.compile(r"^\s{0,3}#{1,6}\s")
OPERATIVE = pattern(
    r"\b(?:must|shall|will|may|require\w*|prohibit\w*|allow\w*|ensure\w*|"
    r"assign\w*|issu\w*|use[sd]?|maintain\w*|provid\w*|implement\w*|"
    r"retain\w*|review\w*|protect\w*|notifi\w*|notif\w*|report\w*|"
    r"document\w*|record\w*|sav\w*|back up|keep\w*|lock\w*|encrypt\w*|"
    r"destroy\w*|saniti[sz]\w*|suspend\w*|restor\w*|perform\w*|conduct\w*|"
    r"verif\w*|follow\w*|test\w*|assess\w*|apply|applie[ds]|"
    r"within|before|after|until|every|at least|later of|no later)\b"
)
HYPOTHETICAL = pattern(r"\b(?:TBD|to be determined|example only|sample language|drafting note|not yet implemented|proposed rule would|consider whether|recommend considering|pending approval)\b")
NEGATED = pattern(r"(?:\b(?:does|do|did|shall|will|must|is|are|was|were|can) not\b|\bnever\b|\bneed not\b|\bnot required to\b)[^,.;]{0,52}$")
ROUTE = pattern(r"\b(?:no notice|no notification|no need to|not required to|never|do not|will not)\b")


@dataclass
class Unit:
    text: str
    title: str
    heading: bool
    operative: bool
    tokens: int


def collect(text):
    # Split without changing any characters in evidence. Join short wrapped
    # lines only within a prose paragraph, retaining original line terminators.
    lines = list(re.finditer(r"[^\r\n]+", text))
    units = []
    title = ""
    previous_end = 0
    pending_start = None
    pending_end = None

    def flush():
        if pending_start is None:
            return
        block = text[pending_start:pending_end]
        start = 0
        for edge in SENTENCES.finditer(block):
            push(block[start:edge.start()])
            start = edge.end()
        push(block[start:])

    def push(raw):
        raw = raw.strip()
        if not raw:
            return
        # Keep searches bounded even on a pathological single line.
        for start in range(0, len(raw), 2400):
            chunk = raw[max(0, start - 160 if start else 0):start + 2400]
            units.append(Unit(chunk, title, False, bool(OPERATIVE.search(chunk) or BULLET.match(chunk)),
                              min(100, len(chunk.split()))))

    for line in lines:
        raw = line.group()
        stripped = raw.strip()
        if not stripped:
            flush()
            pending_start = pending_end = None
            previous_end = line.end()
            continue
        gap = text[previous_end:line.start()]
        if gap.count("\n") > 1 or gap.count("\r") > 1:
            flush()
            pending_start = pending_end = None
        first = not units and pending_start is None
        short = len(stripped) < 145 and len(stripped.split()) <= 17
        heading = bool(MD_HEAD.match(raw) or (
            short and not BULLET.match(raw) and
            (stripped.endswith(":") or
             (not stripped.endswith((".", "!", "?")) and
              (first or stripped.isupper() or
               (not OPERATIVE.search(stripped) and
                any(pattern(t[1]).search(stripped) for t in TYPES.values())))))))
        if heading:
            flush()
            pending_start = pending_end = None
            title = stripped
            units.append(Unit(stripped, stripped, True, False, len(stripped.split())))
        elif pending_start is None:
            pending_start, pending_end = line.start(), line.end()
        elif BULLET.match(raw) or pending_end - pending_start > 3600 or (
                pending_end is not None and text[pending_end - 1:pending_end] in ".!?"):
            flush()
            pending_start, pending_end = line.start(), line.end()
        else:
            pending_end = line.end()
        previous_end = line.end()
    flush()
    return units


def quote_span(raw, at=0):
    words = list(WORD.finditer(raw))
    if not words:
        return raw[:40]
    focus = next((i for i, word in enumerate(words) if word.end() > at), 0)
    start = min(max(0, len(words) - 40), max(0, focus - 10))
    return raw[words[start].start():words[min(start + 39, len(words) - 1)].end()]


def detect(units):
    result = {}
    for code, (_, head, motifs) in TYPES.items():
        heading = next((u.text for u in units if u.heading and pattern(head).search(u.text)), "")
        if heading:
            result[code] = heading
            continue
        matches = []
        for expr in motifs:
            hit = next((u for u in units if u.operative and pattern(expr).search(u.text)), None)
            if hit is not None:
                matches.append(hit)
        if len(matches) >= 2:
            result[code] = matches[0].text
    return result


NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
    "forty-five": 45, "sixty": 60, "seventy-two": 72, "ninety": 90,
    "one hundred": 100, "two hundred fifty": 250, "five hundred": 500,
    "ten thousand": 10000, "five hundred thousand": 500000,
}
NUM = r"(?:\d{1,9}(?:,\d{3})*(?:\.\d{1,3})?|" + "|".join(
    sorted(NUMBER_WORDS, key=lambda s: (-len(s), s))) + ")"
ORDINAL = r"(?:st|nd|rd|th)?"
DURATION = pattern(r"\b(?P<n>" + NUM + r")" + ORDINAL +
                   r"\s*(?:\(\s*\d+\s*\)\s*)?[- ]?(?P<biz>calendar[\s-]+|business[\s-]+|working[\s-]+)?"
                   r"(?P<unit>minutes?|hours?|hrs?|days?|weeks?|months?|years?|yrs?)\b")
PEOPLE = pattern(r"\b(?P<n>" + NUM + r")\s*(?:\(\s*[\d,]+\s*\)\s*)?\+?\s*"
                 r"(?:affected\s+)?(?:Texas\s+)?(?:residents?|persons?|individuals?|people|patients?|Texans?)\b")
AGE_CUE = pattern(r"\b(?:at least|more than|greater than|over|exceeds?|fewer than|less than|minimum of|or more)\b")
MAX_CUE = pattern(r"\b(?:within|by|no later than|not later than|no more than|not more than|maximum|up to|at most|deadline|after|following|in|until)\b")
MIN_CUE = pattern(r"\b(?:retain\w*|keep\w*|preserv\w*|stor\w*|delet\w*|destr\w*|purg\w*|"
                  r"hold\w*|at least|minimum|retention|after|following)\b")
BAD_CLOCK = pattern(r"(?:clock|deadline|within|no later than|not later than).{0,90}"
                    r"(?:after|from|upon).{0,24}(?:final confirmation|completion of (?:the )?investigation|"
                    r"the investigation is complete|board approval|approval of counsel)")
NEGATIVE_POLICY = pattern(r"\b(?:not|no|never|without|prohibit\w*|exclude\w*)\b")


def evidence(expr, units, wrong=False):
    rx = pattern(expr)
    for unit in units:
        if unit.heading:
            continue
        if not (wrong or unit.operative) or HYPOTHETICAL.search(unit.text):
            continue
        for m in rx.finditer(unit.text):
            left = unit.text[max(0, m.start() - 67):m.start()]
            before = unit.text[max(0, m.start() - 125):m.start()]
            if wrong and (NEGATED.search(left) or re.search(
                    r"(?:prohibit\w*|forbid\w*|not permitted to)[^.;]{0,75}$", left, re.I)):
                continue
            if not wrong and NEGATED.search(left) and not NEGATIVE_POLICY.search(m.group()):
                continue
            # Don't credit a bare match quoted as a superseded instruction.
            if re.search(r"\b(?:former|old|superseded) (?:policy|standard|rule)\b[^.;]{0,80}$", before, re.I):
                continue
            return unit, m.start()
    return None


def duration_value(m, comparison_unit):
    raw = m["n"].lower()
    n = Fraction(raw.replace(",", "")) if raw[0].isdigit() else Fraction(NUMBER_WORDS[raw])
    if comparison_unit == "people":
        return n, n, False
    unit = m["unit"].lower()
    if unit.startswith("mo"):
        return (n / 12, n / 12, False) if comparison_unit == "year" else (28 * n, 31 * n, False)
    if unit.startswith(("ye", "yr")):
        return (n, n, False) if comparison_unit == "year" else (365 * n, 366 * n, False)
    factor = (Fraction(1, 1440) if unit.startswith("mi") else Fraction(1, 24)
              if unit.startswith(("h", "hr")) else Fraction(7) if unit.startswith("w") else Fraction(1))
    n *= factor
    business = bool(m["biz"] and not m["biz"].lower().startswith("calendar"))
    return (n / 366, n / 365, business) if comparison_unit == "year" else (n, n, business)


def scoped_limits(rule, units):
    subject = pattern(rule.subject)
    candidates = []
    for u in units:
        if u.heading or not u.operative or HYPOTHETICAL.search(u.text):
            continue
        s = subject.search(u.text)
        if not s and (not u.title or not subject.search(u.title)):
            continue
        if rule.direction == "min" and not MIN_CUE.search(u.text):
            continue
        if rule.direction == "max":
            if re.search(r"\b(?:media only|media notice|annual summary|annual report)\b", u.text, re.I) and "individual notice" in rule.topic.lower():
                continue
            if rule.unit == "day" and rule.value == 0 and re.search(
                    r"\b(?:immediately|immediate notice|upon discovery)\b", u.text, re.I):
                if not ROUTE.search(u.text):
                    candidates.append(("consistent", u, s.start() if s else 0, "The clause states immediate or upon-discovery notice."))
                continue
        ms = list((PEOPLE if rule.unit == "people" else DURATION).finditer(u.text))
        if rule.direction == "min":
            ms = [m for m in ms if not re.search(
                r"\b(?:age|turns?|birthday)\s*$", u.text[max(0, m.start() - 18):m.start()], re.I)]
        if not ms:
            if rule.direction == "max" and BAD_CLOCK.search(u.text):
                candidates.append(("conflict", u, s.start() if s else 0,
                                   "The stated clock appears to start at an internal approval or investigation milestone, rather than the cited trigger."))
            continue
        if rule.direction == "max" and not MAX_CUE.search(u.text) and not re.search(r"\b(?:must|shall|will)\b", u.text, re.I):
            continue
        if ROUTE.search(u.text[:ms[0].start()]) and re.search(r"\b(?:no notice|no notification|no need to|not required to)\b", u.text, re.I):
            candidates.append(("applicability_question", u, ms[0].start(), "The clause states a possible exception or exclusion rather than a clear operational deadline."))
            continue
        if len(ms) > 1:
            # Prefer manual review of mixed timings over attributing an extension,
            # product-expiry period, age, or different recipient's clock to this test.
            candidates.append(("applicability_question", u, ms[0].start(),
                               "This clause has multiple values. Match each value to its recipient, record class, condition and trigger before comparing it."))
            continue
        m = ms[0]
        lo, hi, business = duration_value(m, rule.unit)
        trigger_ok = not rule.trigger or bool(pattern(rule.trigger).search(u.text + " " + u.title))
        left = u.text[max(0, m.start() - 48):m.start()]
        right = u.text[m.end():m.end() + 25]
        kind = "consistent"
        message = "The stated value and recognizable trigger align with the cited floor, cap, or threshold."
        if rule.direction == "threshold":
            exclusive = bool(re.search(r"\b(?:more than|greater than|over|exceeds?)\s*$", left, re.I))
            inclusive = bool(re.search(r"\b(?:at least|minimum of)\s*$", left, re.I) or
                             re.search(r"\bor (?:more|greater)\b", right, re.I) or
                             "+" in m.group())
            if re.search(r"\b(?:no|not)\s+(?:more|greater) than\s*$", left, re.I):
                exclusive = False
            effective = lo + int(exclusive)
            mandated = rule.value + int(rule.strict == "exclusive")
            if (exclusive or inclusive) and effective > mandated:
                kind, message = "conflict", "The threshold starts above the first count requiring notice and would omit covered events if this law applies."
            elif not trigger_ok or not (exclusive or inclusive) or effective != mandated:
                kind, message = "applicability_question", "The comparator, population, or trigger is different or unstated. A lower threshold may be a voluntary choice; confirm the notice and confidentiality consequences."
        elif rule.direction == "max":
            if lo > rule.value:
                kind, message = "conflict", "The stated interval exceeds the cited outer limit if applied to this recipient and trigger."
            elif hi > rule.value or (business and hi > 0):
                kind, message = "applicability_question", "This unit does not guarantee the cited calendar-time limit; confirm the conversion and operational deadline."
            elif BAD_CLOCK.search(u.text):
                kind, message = "conflict", "The clock appears to begin too late, even though the number itself may be within the cap."
            elif not trigger_ok:
                kind, message = "applicability_question", "The number alone does not establish the correct triggering date."
            elif re.search(r"\b(?:wait|waits|waiting)\b.{0,30}$", left, re.I) and rule.value > 0:
                kind, message = "applicability_question", "The clause appears to prescribe waiting rather than an outer limit. Verify any separate promptness requirement."
        else:
            if hi < rule.value:
                kind = "texas_stricter" if rule.strict == "texas" else "conflict"
                message = "The stated period is shorter than the cited minimum for this record series."
            elif lo < rule.value or not trigger_ok or re.search(r"\b(?:up to|at most|no more than)\s*$", left, re.I):
                kind, message = "applicability_question", "The period may be long enough, but the start date, units or wording do not establish a minimum."
        candidates.append((kind, u, m.start(), message))
    # Never let an affirmative hit hide a contradictory clause.
    order = {"conflict": 0, "texas_stricter": 0, "applicability_question": 1, "consistent": 2}
    return min(candidates, key=lambda x: order[x[0]]) if candidates else None


def analyze(text):
    units = collect(text)
    operative = [u for u in units if not u.heading]
    detected = detect(units)
    types = set(detected)
    flags = {name: any(pattern(expr).search(u.text) for u in units)
             for name, expr in SIGNALS.items()}
    if flags["program"]:
        flags["holder"] = True
    flags["runnels"] = flags["runnels"] and not flags["north"]
    flags["ias"] = flags["ias"] and flags["qhrole"]
    if flags["txbreach"] or N in types:
        flags["txbreach"] = True

    fallback = next((u.text for u in units if u.heading), units[0].text if units else text)
    rules, findings, reviews, absent = [], [], [], []
    reviewed = set()

    def anchor(codes=""):
        return next((detected[k] for k in codes if k in detected), fallback)

    def first_signal(key, codes=""):
        expr = SIGNALS[key]
        return next((u.text for u in units if pattern(expr).search(u.text)), anchor(codes))

    def add_rule(law, layer, applies, status, why, refs):
        cs = citations(refs)
        if cs:
            rules.append({"law": law, "layer": layer, "applies": applies,
                          "status": status, "why": why, "citation": cs[0]})

    def review(issue, why, refs=""):
        if issue not in reviewed:
            reviewed.add(issue)
            reviews.append({"issue": issue, "why": why, "citations": citations(refs)})

    def finding(topic, raw, category, severity, analysis, refs, action, attorney=False, at=0):
        cs = citations(refs)
        findings.append({
            "id": "F" + str(len(findings) + 1),
            "topic": topic,
            "plan_quote": quote_span(raw or fallback or text, at) if text else "",
            "category": category,
            "severity": severity,
            "analysis": analysis,
            "federal_citations": [c for c in cs if c["source_id"].startswith("L1-")],
            "texas_citations": [c for c in cs if not c["source_id"].startswith("L1-")],
            "recommended_action": action,
            "needs_attorney": attorney,
        })

    def note(message):
        if message not in absent:
            absent.append(message)

    def active(codes):
        return bool(types.intersection(codes))

    def operative_rule(law, why, refs, applies="yes", layer="federal"):
        add_rule(law, layer, applies, "in_force", why, refs)

    operative_rule("HIPAA Privacy Rule", "The stated district is a covered health care provider; the Privacy Rule addresses PHI, including uses, disclosures and individual rights.", "provider")
    operative_rule("HIPAA Security Rule", "The district's covered-entity status triggers the safeguards for ePHI, independent of whether a product is certified.", "cia")
    if active(N + B + I):
        operative_rule("HIPAA Breach Notification Rule", "Unsecured-PHI breaches can trigger notification, separately from the broader Security Rule response and reporting duties.", "breachdef")
    operative_rule("CAH clinical records condition", "The stated critical access hospital is subject to its own clinical records condition, including confidentiality and retention.", "cahret")
    operative_rule("42 CFR Part 2", "A qualifying federally assisted SUD program or covered receipt of its records triggers role-specific duties; the district's status must be verified.",
                   "p2def", "unclear")
    operative_rule("Texas Health and Safety Code chapter 181", "A governmental health care unit handling PHI falls within the broader Texas covered-entity definition.", "txcovered", layer="texas_privacy_ai")
    operative_rule("Texas hospital licensing, chapter 241", "The licensing provision expressly reaches governmental units operating a hospital, including the stated district.", "txgov", layer="texas_privacy_ai")
    operative_rule("Texas Public Information Act", "The stated district is subject to the Act, and adopted policies and completed audits are among the listed classes requiring disclosure analysis.", "pia", layer="texas_local_government")
    operative_rule("Texas Open Meetings Act", "The statutory definition includes the governing board of a special district created by law.", "oma", layer="texas_local_government")
    operative_rule("TSLAC Local Schedule HR", "The district's public hospital records are subject to applicable series minima and preservation holds.", "hrpatient", layer="texas_local_government")
    operative_rule("TSLAC Local Schedule GR", "District records in applicable common series, including qualifying automated audit trails, have schedule-specific retention requirements.", "graudit", layer="texas_local_government")

    if active(P + S + A + I + N) or flags["board"]:
        operative_rule("Texas medical committee confidentiality", "Only qualifying records and proceedings receive the specific protections and closed-meeting treatment described in the excerpt.",
                       "committee", "unclear", "texas_privacy_ai")
    if active(N + B + I):
        operative_rule("Texas Business and Commerce Code §521.053", "The text supplies timing and recipients but not enough of the coverage definitions and trigger to decide every district or vendor role.",
                       "txag", "unclear", "texas_privacy_ai")
    if active(P + U + I + R + CTYPE):
        operative_rule("45 CFR Part 171: information blocking", "A provider's interference with access, exchange or use of EHI requires a separate analysis from HIPAA.", "ibscope")
    if active(B):
        operative_rule("Texas Health and Safety Code chapter 285", "The excerpt permits district contracting for district functions; it does not replace required PHI assurances.", "ch285", layer="texas_local_government")
    if active(P + B + R):
        add_rule("2026 HIPAA coordinated-care final rule", "federal", "yes", "final_not_yet_effective",
                 "The final rule is not effective on the corpus snapshot; effective January 19, 2027, and general compliance July 19, 2027.", "futureformat")
    if active(SEC + B + S):
        add_rule("2025 HIPAA Security Rule NPRM", "federal", "no", "proposed",
                 "The corpus found no final rule as of December 9, 2026; the proposed amendments do not impose current duties.", "propstatus")
    if active(P) or flags["vac"]:
        operative_rule("Surviving 2024 Part 2 notice-of-privacy-practices amendments",
                       "The corpus reports that these amendments survived Purl and have a February 16, 2026 compliance date, but precise notice obligations need the operative text.",
                       "vac", "unclear")
    if active(N):
        operative_rule("FTC Health Breach Notification Rule", "The rule covers specified non-HIPAA personal health record roles, not the district in the stated HIPAA covered-entity role.", "ftc", "no")
    if active(R + B) or flags["north"] or flags["eastland"] or flags["ch281"]:
        operative_rule("Texas Health and Safety Code chapter 281", "The corpus identifies the population-based chapter as inapplicable to Eastland and Runnels counties; a different district's coverage requires confirmation.",
                       "ch281", "no" if flags["eastland"] or flags["runnels"] or flags["north"] else "unclear", "texas_local_government")
        operative_rule("Texas Health and Safety Code chapter 282", "County population and valuation conditions do not establish that this district was created under this chapter.", "ch282", "unclear", "texas_local_government")
        operative_rule("Texas Health and Safety Code chapter 286", "The excerpt supplies rulemaking authority for districts under chapter 286, not proof that it is this district's creation statute.", "ch286", "unclear", "texas_local_government")
        operative_rule("North Runnels County Hospital District enabling act", "The excerpt authorizes board rules, but district identity and any succession or dissolution must be confirmed before reliance.", "north",
                       "no" if flags["eastland"] and not flags["north"] else "unclear", "enabling_act")
        review("District identity and board authority", "Confirm the legal name, current enabling act, successor status if relevant, and approval or delegation for this policy; do not infer the act from rural status.", "north ch282 ch286 oma")
    if active(SEC) or flags["cyber"] or flags["ai"]:
        operative_rule("Texas Cyber Command state-agency planning provision",
                       "Section 2063.403 says state agency, not every district; its exclusion from this specific duty does not resolve local training or reporting.", "cyb", "no", "texas_privacy_ai")
    if flags["cyber"] or flags["ai"]:
        review("Local cybersecurity and AI duties versus state-agency duties",
               "Resolve which local training, AI review, incident reporting and confidentiality provisions actually apply; the supplied chapter excerpts do not establish those operative duties.", "cyb cybhelp stateit")
    if flags["cert"]:
        operative_rule("ONC health IT certification criteria", "The quoted criteria describe technology or developer capabilities, not a substitute for the district's HIPAA safeguards.", "itlog", "unclear")
    if flags["payapi"]:
        operative_rule("CMS-0057-F payer API duties", "Operating a CAH and a clinic does not establish that the district is an impacted payer.", "payer", "no")
    if flags["tefca"]:
        operative_rule("TEFCA QHIN requirements", "QHIN and optional QHIN IAS duties depend on the entity's designation and role, not ordinary health information exchange.", "tef",
                       "unclear" if flags["qhrole"] else "no")
        review("TEFCA role and agreement", "Confirm any QHIN designation, participant or subparticipant status, Exchange scope, and applicable terms before assigning breach, access, export or deletion duties.", "tef tefincident iasdelete")
    if flags["ada"]:
        operative_rule("ADA Title II web and mobile accessibility", "The district is a special-district public entity; the corpus metadata reports an extended April 26, 2028 technical compliance date for that class.", "adadate")
    if flags["physician"]:
        operative_rule("Texas chapter 311, CAH physician employment", "The CAH designation meets one criterion; confirm employment under the subchapter before applying the independent-judgment and governance duties.", "physician", "unclear", "texas_privacy_ai")
        review("Physician sanctions or policy conflict", "If the policy governs physician employment or discipline under Subchapter F, verify independent medical judgment, peer review and due process, medical-staff approval and conflict resolution.", "physician judgment committee")
    if flags["communicable"]:
        operative_rule("Texas chapter 81 public-health-district definition", "A hospital district is not automatically a Chapter 121 public health district, although separate provider reporting duties may apply.", "phdistrict", "no", "texas_privacy_ai")
    if flags["hie"]:
        operative_rule("Texas chapter 182 §182.104", "The quoted duties attach to the corporation identified by the statute, not to a district simply using an exchange.", "hiecorp", "unclear", "texas_privacy_ai")

    for req in CHECKS:
        if not active(req.types) or (req.gate and not flags[req.gate]):
            continue
        raw = anchor(req.types)
        if req.gate and req.gate in SIGNALS and req.mode == "conditional":
            raw = first_signal(req.gate, req.types)
        contradiction = evidence(req.wrong, operative, wrong=True) if req.wrong else None
        hits = [evidence(expr, operative) for expr in req.tests]
        action = req.action or req.target
        if contradiction:
            u, at = contradiction
            category = "texas_stricter" if req.mode == "stricter" else "conflict"
            finding(req.topic, u.text, category, "high",
                    "This clause appears to contradict the cited requirement. " + req.target,
                    req.refs, action, True, at)
            review(req.topic, "Resolve the apparent contradiction, any exception, and interactions with other policy language before relying on the clause.", req.refs)
        elif all(hits):
            counts = Counter(id(hit[0]) for hit in hits)
            u, at = max(hits, key=lambda hit: counts[id(hit[0])])
            condition = (req.mode == "conditional" or req.gate in
                         {"holder", "program", "qso", "p2audit", "closure", "ias", "adt", "interfere", "board", "public"})
            explanation = "The quoted provision is evidence of the control"
            if len(counts) > 1:
                explanation += "; additional elements were matched elsewhere in the document"
            explanation += ". " + ("Coverage and any exceptions still require confirmation." if condition
                                     else "The check does not establish implementation or complete compliance.")
            finding(req.topic, u.text, "consistent", "none", explanation, req.refs,
                    "Verify the control against the cited text and actual workflows.", condition, at)
            if condition:
                review(req.topic, "Confirm the triggering facts and all conditions before treating the provision as sufficient.", req.refs)
        else:
            partial = next((hit for hit in hits if hit is not None and hit[0].tokens >= 7), None)
            quote = partial[0].text if partial else raw
            at = partial[1] if partial else 0
            if req.mode == "addressable":
                category, severity, lawyer = "applicability_question", "low", True
                detail = ("The document does not clearly show the safeguard. Addressable is not optional: "
                          "assess suitability, implement it if reasonable and appropriate, or document why not and implement a reasonable equivalent where appropriate.")
            elif req.mode == "conditional":
                category, severity, lawyer = "applicability_question", "medium", True
                detail = "The text does not clearly address this conditional duty. Confirm coverage rather than treating this as an established violation."
            else:
                category, severity, lawyer = "gap", "medium", bool(req.gate in
                    {"holder", "program", "qso", "p2audit", "closure", "ias", "adt", "interfere", "board", "public"})
                detail = "One or more elements were not found in operative language in this document. Another policy or an applicable exception may address them."
            finding(req.topic, quote, category, severity, detail, req.refs, action, lawyer, at)
            if lawyer:
                review(req.topic, detail, req.refs)

    for rule in LIMITS:
        if not active(rule.types) or (rule.gate and not flags[rule.gate]):
            continue
        hit = scoped_limits(rule, operative)
        if hit:
            category, u, at, message = hit
            attorney = category != "consistent" or rule.gate in {"txbreach", "ias", "closure"}
            if category == "conflict" and rule.gate == "txbreach":
                message += " Texas applicability and any statutory exception remain open."
            finding(rule.topic, u.text, category,
                    "high" if category in {"conflict", "texas_stricter"} else
                    "medium" if category == "applicability_question" else "none",
                    message, rule.refs, "State the correct clock, unit, trigger and applicable exceptions explicitly.", attorney, at)
            if attorney:
                review(rule.topic, "Verify the record or notice class, actual trigger, calculation and exceptions or holds.", rule.refs)
        else:
            conditional = bool(rule.gate == "txbreach" or rule.gate == "ias" or rule.gate == "closure")
            finding(rule.topic, anchor(rule.types), "applicability_question" if conditional else "gap",
                    "medium", "No clear, attributable value for this clock or threshold was found in the policy.",
                    rule.refs, "State the cited minimum, maximum or threshold and its trigger, or identify the governing procedure.", conditional)
            if conditional:
                review(rule.topic, "Confirm the predicate and identify the applicable clock or threshold in the approved workflow.", rule.refs)

    if active(P + B + R + N + I + W + A + D + CTYPE):
        review("Part 2 scope and role", "Confirm whether there is a federally assisted qualifying program within the district, or whether particular records are held as a covered recipient or lawful holder; an SUD diagnosis alone does not decide scope.", "p2def p2hospital p2holder p2state")
    if flags["sud"] and not flags["holder"] and active(P + B + R + N + I + W):
        finding("Part 2 applicability is not established", first_signal("sud"), "applicability_question",
                "medium", "The document refers to the subject but does not clearly establish a qualifying program or recipient role. Program breach duties and lawful-holder safeguards are not interchangeable.",
                "p2def p2form p2notify", "Identify the covered programs, records, receipt basis and roles before selecting procedures.", True)
    if N in types:
        review("Texas breach coverage and parallel clocks", "Confirm person, ownership or maintenance, covered computerized data, affected population and procedural exceptions under the full statute; compare HIPAA discovery, Texas determination and immediate owner notice separately.", "txind txowner txag bind discovery")
    if active(P + R):
        review("CAH written consent and disclosure authority", "The CAH condition refers to release required by law; do not assume that every HIPAA-permitted disclosure is required by law. Reconcile the authorities for the actual disclosure, including patient access and Part 2.", "cahconsent authorize p2state")
    if flags["interfere"]:
        review("Information blocking during interruptions", "A disaster or security incident is not a blanket exception. Confirm the current exception text, applicable conditions, alternatives and effects on access, exchange and use.", "ibinf ibfit ibpolicy ibalt")
    if flags["vac"]:
        finding("Vacated reproductive-health attestation rule", first_signal("vac"), "applicability_question",
                "medium", "The corpus reports that Purl vacated the reproductive-health measures including the federal attestation requirement; the Part 2 notice changes survived. A reference in a policy or an eCFR snapshot is not enough to establish a current mandate.",
                "vac", "Separate any voluntary or other lawful review from a claim that §164.509 currently requires attestation.", True)
        review("Purl and reproductive-health disclosures", "Verify current court and regulatory status, any other applicable basis for restricting disclosure, and the separate information-blocking exception before retaining or removing controls.", "vac ibcare")
    if flags["cert"]:
        finding("Certification does not establish district compliance", first_signal("cert"), "applicability_question", "low",
                "Part 170 describes product capabilities and developer attestations, including auditable events and MFA; the district remains responsible for deploying and operating appropriate HIPAA controls.",
                "itlog itreport itdisclose itencrypt itmfa audit auth", "Check certification scope and settings separately from policy and implementation.", True)
        review("Certification and pending amendments", "Verify the product, certification criterion and current effective text; confirm the later HTI-5 amendments before relying on the snapshot.", "itlog itmfa")
    if flags["ada"]:
        review("Patient portal and mobile accessibility", "Distinguish the extended special-district technical date from existing accessibility duties and confirm scope and exceptions under the operative rule.", "ada adadate")
    if flags["payapi"]:
        review("Provider versus payer interoperability", "Confirm Medicare promoting-interoperability participation and any separate payer role; do not apply payer API requirements to the hospital as a provider.", "payer")

    if active(P + B + R):
        review("Future HIPAA Privacy Rule amendments — not yet effective",
               "Effective January 19, 2027; general compliance July 19, 2027. Review changes to readily producible formats, TRS exclusions and the limited BAA transition; the proposed expansion of inspection was not finalized.",
               "futureformat futuretrs futurebaa futureinspect")

    proposed_topics = [
        (S, "sanctions documentation and 12-month review", "psan",
         "The proposal would require written sanctions procedures, annual review and documented application."),
        (U, "identification, MFA, training and access termination", "pid pmfa pmfaexcept pterm pterm2 ptrain",
         "The proposal includes user and asset identifiers, separate privileged identities, MFA and exceptions, training timing, a one-hour termination limit and certain 24-hour notices."),
        (A, "activity review and real-time logging", "paudit paudit2 paudit3 paudit4",
         "The proposal includes written review frequencies and scope, documented reviews, reasonable log-specific retention, response, real-time monitoring and recording, annual testing and annual compliance audits."),
        (W, "physical safeguards and device/media changes", "pwork psanitize",
         "The proposal adds review and testing cycles, written workstation controls, and a nonrecoverability standard for media sanitization; do not replace current addressable decisions with proposal text."),
        (I, "investigation, remediation and documentation", "pinc pincdoc",
         "The proposal adds root-cause remediation, eradication and detailed documentation, with separate proposed plan maintenance and testing considerations."),
        (D + CTYPE, "backup verification, critical restoration and plan testing", "pback pbacktest pbacksys p72 pdrtest",
         "The proposal includes accurate-copy verification, system backups, monthly sample ePHI restores, system-backup control testing, 72-hour critical recovery and annual contingency tests."),
        (B, "business associate verification and 24-hour contingency notice", "pnotice pverify",
         "The proposal includes written technical safeguards verification and a 24-hour contingency activation notice; neither replaces current breach or incident reporting."),
    ]
    for codes, topic, refs, detail in proposed_topics:
        if active(codes):
            review("Proposed only — " + topic, detail + " Not in force on the supplied snapshot.", refs)

    if not detected:
        note("No supported policy type was reliably identified. Entity-level applicability is reported, but type-specific silence is not treated as a compliance gap.")
    if active(P + R + B):
        note("The current operative HIPAA Privacy Rule and §160.203 preemption text are not supplied in full. Verify the complete rights, denial/appeal grounds, current access deadlines and extensions, third-party directive and fee boundaries, notice contents, administrative duties, and BAA clauses against current text; the excerpts give only partial evidence.")
    if active(P + R + B + S):
        note("Texas chapter 181 operative training, access, disclosure and related exceptions (including the text of §181.105) and chapter 183/SB 1188 are not supplied. No Texas turnaround, training interval, AI or EHR-location requirement is inferred from source IDs or metadata.")
    if active(N + B + I):
        note("The full §521.053 trigger and covered-person definitions, full HIPAA breach risk-factor and exception text, HHS/media population thresholds and reporting deadlines, and complete notice content/substitute-notice rules are not in the excerpts. Do not borrow a number from another law.")
        note("The corpus describes the current business-associate 60-day breach cap in a footnote to the Security Rule proposal; the cap is attributed to existing §164.410(b), not to the proposed amendments.")
    if active(SEC + S + P + B + N + R):
        note("The operative full HIPAA documentation retention provisions and complete Texas local-government records statutes (chapters 201, 203 and 205) are not supplied; do not apply a documentation period to all patient charts, backups or audit logs.")
    if active(R + D + CTYPE):
        note("The full §241.103, Texas physician records rules, federal RHC conditions, complete schedules and district-approved series classifications are absent. Classify the clinic and each records series; the quoted hospital and Medicaid floors are not blanket retention periods.")
        note("The CAH and RHC emergency-preparedness conditions are not provided as operative excerpts for those facilities; do not borrow timelines from general hospitals, REHs or other provider categories.")
    if active(P + R + I + CTYPE):
        note("The full information-blocking definition and all Privacy, Infeasibility, and Protecting Care Access conditions/current amendments are not present; exception coverage cannot be resolved from the snippets.")
    if active(ALL):
        note("The PIA and Open Meetings Act excerpts do not provide the full request deadlines, exception and attorney-general procedures, meeting notice rules, or closed-meeting procedure. The Eastland and Runnels enabling acts are listed but not supplied, and North Runnels succession is unverified.")
    if flags["ai"] or flags["cyber"] or active(S + U + W + I):
        note("The TRAIGA/HB 149 provisions, Texas EHR AI provisions, §2054.0965(c), §2054.5191 and §2063.103 operative text, and SB 815 rules are missing. The supplied §1557 excerpt describes a proposal, not the operative clinical decision-support standard. No AI disclosure, local training or incident-reporting deadline is inferred.")
    if flags["cert"]:
        note("The HTI-5 final regulatory text is listed but not supplied; no pending certification amendment is scored as current law.")
    if flags["payapi"]:
        note("The operative CAH Promoting Interoperability measure and eligibility, reporting and exceptions are not supplied; the payer-focused CMS excerpt is not a replacement.")
    if flags["communicable"]:
        note("Operative Texas communicable disease and immunization-registry reporting triggers and deadlines are not supplied in the retrieved excerpts.")
    if flags["ada"]:
        note("The ADA web accessibility excerpt does not supply the full technical standard and exceptions or the extending IFR text; the special-district date comes from the supplied status metadata.")
    if flags["sud"]:
        note("Complete Part 2 consent, redisclosure, notice, minor/personal-representative rules and legal-order procedures are not supplied; the surviving HIPAA NPP amendment language is also incomplete.")
    if any(pattern(r"\b(?:chapter 541|TDPSA|consumer data protection|611\.|mental health records|psychotherapy notes|minor consent|physician[- ]patient privilege)\b").search(u.text) for u in units):
        note("The referenced Texas consumer privacy, minor-consent, physician privilege or mental-health record provisions are not supplied as operative text; confirm separately before granting or denying access.")

    if not text:
        intro = "The input document is empty; no policy type was identified."
    elif not units:
        intro = "The document contains only whitespace; no policy type was identified."
    elif types:
        intro = "Detected policy type(s): " + "; ".join(TYPES[k][0] for k in TYPES if k in types) + "."
    else:
        intro = "The document was readable, but no supported policy type was reliably identified."
    summary = (intro + " The offline screen compares policy language with a fixed December 2026 corpus; "
               "an apparent match is not evidence of implementation, and unmatched clauses are not necessarily unlawful.")
    identity = (
        "The assumed entity is a Texas hospital district, a political subdivision operating a critical access hospital and a rural health clinic. "
        "It is a HIPAA covered provider as specified in the scope; electronic covered transactions, not ownership or rural status, are the provider coverage criterion. "
        "Texas chapter 181 includes governmental health care entities handling PHI, and chapter 241 expressly includes hospital districts as governmental units. "
        "The district and its board are subject to local records, public-information and open-meeting laws; those laws do not themselves make confidential PHI public. "
        "Neither a state agency, a Chapter 121 public health district, a payer, a QHIN, nor a Part 2 program is inferred from district status. "
        "The exact enabling act, CAH versus clinic record series, Part 2 roles, and conditional Texas breach coverage require separate confirmation."
    )
    return {
        "document_summary": summary,
        "entity_type_analysis": identity,
        "applicable_rules": rules,
        "findings": findings,
        "attorney_review": reviews,
        "not_in_corpus": absent,
        "disclaimer": DISCLAIMER,
    }


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("Usage: python3 checker.py POLICY.md\n")
        return 2
    try:
        with open(argv[1], "rb") as document:
            data = document.read()
    except OSError:
        sys.stderr.write("checker.py: cannot read the input document\n")
        return 2
    try:
        text = data.decode("utf-8")
        invalid = False
    except UnicodeDecodeError:
        # Surrogate escape preserves the distinction between invalid bytes and
        # actual replacement characters; JSON escapes these code units.
        text = data.decode("utf-8", errors="surrogateescape")
        invalid = True
    result = analyze(text)
    if invalid:
        result["not_in_corpus"].append("The input is not valid UTF-8; validate the source encoding before relying on textual results.")
    sys.stdout.write(json.dumps(result, ensure_ascii=True, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
