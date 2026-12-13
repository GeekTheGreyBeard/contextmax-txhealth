#!/usr/bin/env python3
"""Offline, excerpt-based policy crosswalk. Legal snapshot: 2026-12-13.

The checker distinguishes textual evidence, apparent contradictions, and matters
that cannot be resolved from one policy. Its results are not an implementation
audit. Update the curated data and the snapshot together.
"""

import json
import re
import sys
from collections import namedtuple
from decimal import Decimal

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
SOURCE = dict(zip(
    """FTC P2 HRIGHT HREC HGEN CAH CAP F489 PI H160 F162 H HIT IB F92
    OMNI HTI1 CMS CORR P2F ADA VAC ACA TEFCA HTI3 HTI4 IPPS HTI5 FUT ADAIFR
    HHSIFR ACAV NPRM WITHDRAW HTI5P B521 D541 T551 T552 T553 T554 HB SB
    SB815 FAM DIR CY T161 T181 T182 T183 T241 T311 T313 T576 T611 T81
    I1217 I4201 PIECES T111 O159 O160 PEN M1 M2 TDI P2252 OMA PIA
    C281 C282 C285 C286 L201 L203 L205 L262 EAST RUN NORTH GR HR""".split(),
    SOURCE_ID_TABLE.splitlines()
))

# Key | source alias | source section | verbatim span
CITATION_DATA = r"""
provider|H|45 CFR 164.104(a)(3)|A health care provider who transmits any health information in electronic form in connection with a transaction covered by this subchapter.
sec|H|45 CFR 164.302|A covered entity or business associate must comply with the applicable standards, implementation specifications, and requirements of this subpart with respect to electronic protected health information of a covered entity.
privacy|H|45 CFR 164.502(a)|A covered entity or business associate may not use or disclose protected health information, except as permitted or required by this subpart or by subpart C of part 160 of this subchapter.
employment|H160|45 CFR 160.103, Protected health information|In employment records held by a covered entity in its role as employer; and
hybrid|H|45 CFR 164.105(c)(1)|A covered entity must maintain a written or electronic record of a designation as required by paragraphs (a) or (b) of this section.
hybrid2|H|45 CFR 164.105(a)(1)|If a covered entity is a hybrid entity, the requirements of this part, other than the requirements of this section, §§ 164.314, and 164.504, apply only to the health care component(s) of the entity, as specified in this section.
hia|H160|45 CFR 160.103, Business associate|A subcontractor that creates, receives, maintains, or transmits protected health information on behalf of the business associate.
oversightHHS|H160|45 CFR 160.310(b)|A covered entity or business associate must cooperate with the Secretary, if the Secretary undertakes an investigation or compliance review of the policies, procedures, or practices of the covered entity or business associate
cia|H|45 CFR 164.306(a)(1)|Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.
threat|H|45 CFR 164.306(a)(2)|Protect against any reasonably anticipated threats or hazards to the security or integrity of such information.
addr|H|45 CFR 164.306(d)(3)(i)|Assess whether each implementation specification is a reasonable and appropriate safeguard in its environment, when analyzed with reference to the likely contribution to protecting electronic protected health information; and
alt|H|45 CFR 164.306(d)(3)(ii)(B)(1)|Document why it would not be reasonable and appropriate to implement the implementation specification; and
alt2|H|45 CFR 164.306(d)(3)(ii)(B)(2)|Implement an equivalent alternative measure if reasonable and appropriate.
manage|H|45 CFR 164.308(a)(1)(i)|Implement policies and procedures to prevent, detect, contain, and correct security violations.
risk|H|45 CFR 164.308(a)(1)(ii)(A)|Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.
riskm|H|45 CFR 164.308(a)(1)(ii)(B)|Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a).
secrole|H|45 CFR 164.308(a)(2)|Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.
eval|H|45 CFR 164.308(a)(8)|Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information
secwrite|H|45 CFR 164.316(b)(1)(i)|Maintain the policies and procedures implemented to comply with this subpart in written (which may be electronic) form; and
secactivity|H|45 CFR 164.316(b)(1)(ii)|maintain a written (which may be electronic) record of the action, activity, or assessment.
sec6|H|45 CFR 164.316(b)(2)(i)|Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later.
secavail|H|45 CFR 164.316(b)(2)(ii)|Make documentation available to those persons responsible for implementing the procedures to which the documentation pertains.
secupdate|H|45 CFR 164.316(b)(2)(iii)|Review documentation periodically, and update as needed, in response to environmental or operational changes affecting the security of the electronic protected health information.
secsan|H|45 CFR 164.308(a)(1)(ii)(C)|Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.
privsan|H|45 CFR 164.530(e)(1)|A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity
sandoc|H|45 CFR 164.530(e)(2)|As required by paragraph (j) of this section, a covered entity must document the sanctions that are applied, if any.
whistle|H|45 CFR 164.502(j)(1)(ii)(B)|An attorney retained by or on behalf of the workforce member or business associate for the purpose of determining the legal options of the workforce member or business associate
access|H|45 CFR 164.312(a)(1)|allow access only to those persons or software programs that have been granted access rights as specified in § 164.308(a)(4).
accessm|H|45 CFR 164.308(a)(4)(i)|Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part.
clearhouse|H|45 CFR 164.308(a)(4)(ii)(A)|the clearinghouse must implement policies and procedures that protect the electronic protected health information of the clearinghouse from unauthorized access by the larger organization.
supervise|H|45 CFR 164.308(a)(3)(ii)(A)|Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information or in locations where it might be accessed.
clearance|H|45 CFR 164.308(a)(3)(ii)(B)|Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate.
offboard|H|45 CFR 164.308(a)(3)(ii)(C)|Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends
change|H|45 CFR 164.308(a)(4)(ii)(C)|establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.
unique|H|45 CFR 164.312(a)(2)(i)|Assign a unique name and/or number for identifying and tracking user identity.
auth|H|45 CFR 164.312(d)|Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.
emaccess|H|45 CFR 164.312(a)(2)(ii)|Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.
logoff|H|45 CFR 164.312(a)(2)(iii)|Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.
encrypt|H|45 CFR 164.312(a)(2)(iv)|Implement a mechanism to encrypt and decrypt electronic protected health information.
integrity|H|45 CFR 164.312(c)(1)|Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.
hash|H|45 CFR 164.312(c)(2)|Implement electronic mechanisms to corroborate that electronic protected health information has not been altered or destroyed in an unauthorized manner.
trans|H|45 CFR 164.312(e)(1)|Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network.
transint|H|45 CFR 164.312(e)(2)(i)|Implement security measures to ensure that electronically transmitted electronic protected health information is not improperly modified without detection until disposed of.
transenc|H|45 CFR 164.312(e)(2)(ii)|Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate.
secaw|H|45 CFR 164.308(a)(5)(i)|Implement a security awareness and training program for all members of its workforce (including management).
login|H|45 CFR 164.308(a)(5)(ii)(C)|Procedures for monitoring log-in attempts and reporting discrepancies.
password|H|45 CFR 164.308(a)(5)(ii)(D)|Procedures for creating, changing, and safeguarding passwords.
malware|H|45 CFR 164.308(a)(5)(ii)(B)|Procedures for guarding against, detecting, and reporting malicious software.
audit|H|45 CFR 164.312(b)|Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.
reviewlog|H|45 CFR 164.308(a)(1)(ii)(D)|Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.
auditit|HIT|45 CFR 170.315(d)(2)(iv)|Actions and statuses recorded in accordance with paragraph (d)(2)(i) of this section must not be capable of being changed, overwritten, or deleted by the technology.
auditit2|HIT|45 CFR 170.315(d)(2)(v)|Technology must be able to detect whether the audit log has been altered.
auditit3|HIT|45 CFR 170.315(d)(2)(iii)|the ability to do so must be restricted to a limited set of users.
auditit4|HIT|45 CFR 170.315(d)(3)|Enable a user to create an audit report for a specific time period and to sort entries in the audit log
fac|H|45 CFR 164.310(a)(1)|Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.
facdr|H|45 CFR 164.310(a)(2)(i)|Establish (and implement as needed) procedures that allow facility access in support of restoration of lost data under the disaster recovery plan and emergency mode operations plan in the event of an emergency.
facplan|H|45 CFR 164.310(a)(2)(ii)|Implement policies and procedures to safeguard the facility and the equipment therein from unauthorized physical access, tampering, and theft.
facvisitor|H|45 CFR 164.310(a)(2)(iii)|Implement procedures to control and validate a person's access to facilities based on their role or function, including visitor control, and control of access to software programs for testing and revision.
facrepair|H|45 CFR 164.310(a)(2)(iv)|Implement policies and procedures to document repairs and modifications to the physical components of a facility which are related to security
workuse|H|45 CFR 164.310(b)|specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation
worksec|H|45 CFR 164.310(c)|Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.
media|H|45 CFR 164.310(d)(1)|govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.
dispose|H|45 CFR 164.310(d)(2)(i)|Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.
reuse|H|45 CFR 164.310(d)(2)(ii)|Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.
track|H|45 CFR 164.310(d)(2)(iii)|Maintain a record of the movements of hardware and electronic media and any person responsible therefore.
precopy|H|45 CFR 164.310(d)(2)(iv)|Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.
incident|H|45 CFR 164.304, Security incident|the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations in an information system.
response|H|45 CFR 164.308(a)(6)(ii)|Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.
cont|H|45 CFR 164.308(a)(7)(i)|Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.
backup|H|45 CFR 164.308(a)(7)(ii)(A)|Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.
restore|H|45 CFR 164.308(a)(7)(ii)(B)|Establish (and implement as needed) procedures to restore any loss of data.
emode|H|45 CFR 164.308(a)(7)(ii)(C)|Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.
test|H|45 CFR 164.308(a)(7)(ii)(D)|Implement procedures for periodic testing and revision of contingency plans.
critical|H|45 CFR 164.308(a)(7)(ii)(E)|Assess the relative criticality of specific applications and data in support of other contingency plan components.
bawrite|H|45 CFR 164.502(e)(2)|must be documented through a written contract or other written agreement or arrangement with the business associate that meets the applicable requirements of § 164.504(e).
basec|H|45 CFR 164.504(e)(2)(ii)(B)|Use appropriate safeguards and comply, where applicable, with subpart C of this part with respect to electronic protected health information, to prevent use or disclosure of the information other than as provided for by its contract;
basecwrite|H|45 CFR 164.308(b)(3)|through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a).
bause|H|45 CFR 164.504(e)(2)(i)|Establish the permitted and required uses and disclosures of protected health information by the business associate.
balimit|H|45 CFR 164.504(e)(2)(ii)(A)|Not use or further disclose the information other than as permitted or required by the contract or as required by law;
bareport|H|45 CFR 164.504(e)(2)(ii)(C)|Report to the covered entity any use or disclosure of the information not provided for by its contract of which it becomes aware
baincident|H|45 CFR 164.314(a)(2)(i)(C)|Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.
basub|H|45 CFR 164.504(e)(2)(ii)(D)|agree to the same restrictions and conditions that apply to the business associate with respect to such information;
basubsec|H|45 CFR 164.314(a)(2)(i)(B)|agree to comply with the applicable requirements of this subpart by entering into a contract or other arrangement that complies with this section; and
baaccess|H|45 CFR 164.504(e)(2)(ii)(E)|Make available protected health information in accordance with § 164.524;
baamend|H|45 CFR 164.504(e)(2)(ii)(F)|Make available protected health information for amendment and incorporate any amendments to protected health information in accordance with § 164.526;
baaccount|H|45 CFR 164.504(e)(2)(ii)(G)|Make available the information required to provide an accounting of disclosures in accordance with § 164.528;
badeleg|H|45 CFR 164.504(e)(2)(ii)(H)|comply with the requirements of this subpart that apply to the covered entity in the performance of such obligation.
babooks|H|45 CFR 164.504(e)(2)(ii)(I)|the covered entity available to the Secretary for purposes of determining the covered entity's compliance with this subpart; and
bareturn|H|45 CFR 164.504(e)(2)(ii)(J)|At termination of the contract, if feasible, return or destroy all protected health information received from, or created or received by the business associate on behalf of, the covered entity that the business associate still
bafallback|H|45 CFR 164.504(e)(2)(ii)(J)|if such return or destruction is not feasible, extend the protections of the contract to the information and limit further uses and disclosures
baterm|H|45 CFR 164.504(e)(2)(iii)|Authorize termination of the contract by the covered entity, if the covered entity determines that the business associate has violated a material term of the contract.
bacure|H|45 CFR 164.504(e)(1)(ii)|applicable, and, if such steps were unsuccessful, terminated the contract or arrangement, if feasible.
bamou|H|45 CFR 164.504(e)(3)(i)(A)|by entering into a memorandum of understanding with the business associate that contains terms that accomplish the objectives of paragraph (e)(2) of this section and § 164.314(a)(2), if applicable.
balegal|H|45 CFR 164.504(e)(3)(ii)|documents the attempt and the reasons that such assurances cannot be obtained.
baadmin|H|45 CFR 164.504(e)(4)(ii)(B)(1)|it will be held confidentially and used or further disclosed only as required by law or for the purposes for which it was disclosed to the person; and
badat|H|45 CFR 164.504(e)(2)(i)(B)|The contract may permit the business associate to provide data aggregation services relating to the health care operations of the covered entity.
bace|H|45 CFR 164.502(e)(1)(i)|A covered entity is not required to obtain such satisfactory assurances
brdef|H|45 CFR 164.402, Breach|Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.
brpres|H|45 CFR 164.402, Breach (2)|demonstrates that there is a low probability that the protected health information has been compromised based on a risk assessment of at least the following
brf1|H|45 CFR 164.402, Breach (2)(i)|The nature and extent of the protected health information involved, including the types of identifiers and the likelihood of re-identification;
brf2|H|45 CFR 164.402, Breach (2)(ii)|The unauthorized person who used the protected health information or to whom the disclosure was made;
brf3|H|45 CFR 164.402, Breach (2)(iii)|Whether the protected health information was actually acquired or viewed; and
brf4|H|45 CFR 164.402, Breach (2)(iv)|The extent to which the risk to the protected health information has been mitigated.
brx1|H|45 CFR 164.402, Breach (1)(i)|made in good faith and within the scope of authority and does not result in further use or disclosure in a manner not permitted under subpart E of this part.
brx2|H|45 CFR 164.402, Breach (1)(ii)|Any inadvertent disclosure by a person who is authorized to access protected health information at a covered entity or business associate to another person authorized to access protected health information at the same covered entity or business
brx3|H|45 CFR 164.402, Breach (1)(iii)|has a good faith belief that an unauthorized person to whom the disclosure was made would not reasonably have been able to retain such information.
unsecured|H|45 CFR 164.402, Unsecured protected health information|not rendered unusable, unreadable, or indecipherable to unauthorized persons through the use of a technology or methodology specified by the Secretary
discover|H|45 CFR 164.404(a)(2)|as of the first day on which such breach is known to the covered entity, or, by exercising reasonable diligence would have been known to the covered entity.
ind60|H|45 CFR 164.404(b)|without unreasonable delay and in no case later than 60 calendar days after discovery of a breach.
indall|H|45 CFR 164.404(a)(1)|notify each individual whose unsecured protected health information has been, or is reasonably believed by the covered entity to have been, accessed, acquired, used, or disclosed as a result of such breach.
brcontent|H|45 CFR 164.404(c)(1)(A)|A brief description of what happened, including the date of the breach and the date of the discovery of the breach, if known;
brsteps|H|45 CFR 164.404(c)(1)(C)|Any steps individuals should take to protect themselves from potential harm resulting from the breach;
brcontact|H|45 CFR 164.404(c)(1)(E)|Contact procedures for individuals to ask questions or learn additional information, which shall include a toll-free telephone number, an e-mail address, Web site, or postal address.
brplain|H|45 CFR 164.404(c)(2)|The notification required by paragraph (a) of this section shall be written in plain language.
brmail|H|45 CFR 164.404(d)(1)(i)|Written notification by first-class mail to the individual at the last known address of the individual or, if the individual agrees to electronic notice and such agreement has not been withdrawn, by electronic mail.
brdead|H|45 CFR 164.404(d)(1)(ii)|written notification by first-class mail to either the next of kin or personal representative of the individual.
brsubsmall|H|45 CFR 164.404(d)(2)(i)|for fewer than 10 individuals, then such substitute notice may be provided by an alternative form of written notice, telephone, or other means.
brsubbig|H|45 CFR 164.404(d)(2)(ii)(A)|either a conspicuous posting for a period of 90 days on the home page of the Web site of the covered entity involved, or conspicuous notice in major print or broadcast media
brsubphone|H|45 CFR 164.404(d)(2)(ii)(B)|Include a toll-free phone number that remains active for at least 90 days where an individual can learn whether the individual's unsecured protected health information may be included in the breach.
brurgent|H|45 CFR 164.404(d)(3)|the covered entity may provide information to individuals by telephone or other means, as appropriate, in addition to notice provided under paragraph (d)(1) of this section.
brmedia|H|45 CFR 164.406(a)|For a breach of unsecured protected health information involving more than 500 residents of a State or jurisdiction
brmedia60|H|45 CFR 164.406(b)|without unreasonable delay and in no case later than 60 calendar days after discovery of a breach.
brmediac|H|45 CFR 164.406(c)|The notification required by paragraph (a) of this section shall meet the requirements of § 164.404(c).
hhsbig|H|45 CFR 164.408(b)|For breaches of unsecured protected health information involving 500 or more individuals, a covered entity shall, except as provided in § 164.412,
hhsnow|H|45 CFR 164.408(b)|contemporaneously with the notice required by § 164.404(a) and in the manner specified on the HHS Web site.
hhssmall|H|45 CFR 164.408(c)|not later than 60 days after the end of each calendar year, provide the notification required by paragraph (a) of this section for breaches discovered during the preceding calendar year,
hhssmalllog|H|45 CFR 164.408(c)|For breaches of unsecured protected health information involving less than 500 individuals, a covered entity shall maintain a log or other documentation of
ba60|H|45 CFR 164.410(b)|without unreasonable delay and in no case later than 60 calendar days after discovery of a breach.
bacontent|H|45 CFR 164.410(c)(1)|include, to the extent possible, the identification of each individual whose unsecured protected health information has been, or is reasonably believed by the business associate to have been, accessed, acquired, used, or disclosed during the breach.
bafollow|H|45 CFR 164.410(c)(2)|at the time of the notification required by paragraph (a) of this section or promptly thereafter as information becomes available.
bale|H|45 CFR 164.412(b)|temporarily and no longer than 30 days from the date of the oral statement, unless a written statement as described in paragraph (a) of this section is submitted during that time.
balew|H|45 CFR 164.412(a)|If the statement is in writing and specifies the time for which a delay is required, delay such notification, notice, or posting for the time period specified by the official; or
brproof|H|45 CFR 164.414(b)|have the burden of demonstrating that all notifications were made as required by this subpart or that the use or disclosure did not constitute a breach, as defined at § 164.402.
bradmin|H|45 CFR 164.414(a)|A covered entity is required to comply with the administrative requirements of § 164.530(b), (d), (e), (g), (h), (i), and (j) with respect to the requirements of this subpart.
privrole|H|45 CFR 164.530(a)(1)(i)|A covered entity must designate a privacy official who is responsible for the development and implementation of the policies and procedures of the entity.
privcontact|H|45 CFR 164.530(a)(1)(ii)|A covered entity must designate a contact person or office who is responsible for receiving complaints under this section
privtrain|H|45 CFR 164.530(b)(1)|A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart and subpart D of this part,
privnew|H|45 CFR 164.530(b)(2)(i)(B)|to each new member of the workforce within a reasonable period of time after the person joins the covered entity's workforce; and
privchange|H|45 CFR 164.530(b)(2)(i)(C)|within a reasonable period of time after the material change becomes effective in accordance with paragraph (i) of this section.
privsafe|H|45 CFR 164.530(c)(1)|A covered entity must have in place appropriate administrative, technical, and physical safeguards to protect the privacy of protected health information.
privincident|H|45 CFR 164.530(c)(2)(ii)|A covered entity must reasonably safeguard protected health information to limit incidental uses or disclosures made pursuant to an otherwise permitted or required use or disclosure.
privcompl|H|45 CFR 164.530(d)(2)|As required by paragraph (j) of this section, a covered entity must document all complaints received, and their disposition, if any.
privmit|H|45 CFR 164.530(f)|A covered entity must mitigate, to the extent practicable, any harmful effect that is known to the covered entity of a use or disclosure of protected health information
privretal|H|45 CFR 164.530(g)(1)|May not intimidate, threaten, coerce, discriminate against, or take other retaliatory action against any individual for the exercise by the individual of any right established
privwaive|H|45 CFR 164.530(h)|A covered entity may not require individuals to waive their rights under § 160.306 of this subchapter, this subpart, or subpart D of this part
privpolicy|H|45 CFR 164.530(i)(2)(i)|A covered entity must change its policies and procedures as necessary and appropriate to comply with changes in the law
priv6|H|45 CFR 164.530(j)(2)|A covered entity must retain the documentation required by paragraph (j)(1) of this section for six years from the date of its creation or the date when it last was in effect, whichever is later.
min|H|45 CFR 164.502(b)|make reasonable efforts to limit protected health information to the minimum necessary to accomplish the intended purpose of the use, disclosure, or request.
minx|H|45 CFR 164.502(b)(2)(i)|Disclosures to or requests by a health care provider for treatment;
minr|H|45 CFR 164.514(d)(3)(ii)(B)|Review requests for disclosure on an individual basis in accordance with such criteria.
minfull|H|45 CFR 164.514(d)(5)|except when the entire medical record is specifically justified as the amount that is reasonably necessary to accomplish the purpose of the use, disclosure, or request.
tpo|H|45 CFR 164.506(c)(1)|A covered entity may use or disclose protected health information for its own treatment, payment, or health care operations.
tpo2|H|45 CFR 164.506(c)(4)|if each entity either has or had a relationship with the individual who is the subject of the protected health information being requested
deceased|H|45 CFR 164.502(f)|A covered entity must comply with the requirements of this subpart with respect to the protected health information of a deceased individual for a period of 50 years following the death of the individual.
rep|H|45 CFR 164.502(g)(2)|a covered entity must treat such person as a personal representative under this subchapter, with respect to protected health information relevant to such personal representation.
repx|H|45 CFR 164.502(g)(5)(i)(B)|the covered entity, in the exercise of professional judgment, decides that it is not in the best interest of the individual to treat the person as the individual's personal representative.
verify|H|45 CFR 164.514(h)(1)(i)|verify the identity of a person requesting protected health information and the authority of any such person to have access to protected health information under this subpart
hpauth|H|45 CFR 164.508(c)(1)(i)|A description of the information to be used or disclosed that identifies the information in a specific and meaningful fashion.
hpauth2|H|45 CFR 164.508(c)(1)(v)|An expiration date or an expiration event that relates to the individual or the purpose of the use or disclosure.
hpauth3|H|45 CFR 164.508(c)(2)(iii)|The potential for information disclosed pursuant to the authorization to be subject to redisclosure by the recipient and no longer be protected by this subpart.
hprev|H|45 CFR 164.508(b)(5)|An individual may revoke an authorization provided under this section at any time, provided that the revocation is in writing, except to the extent that:
hpcopy|H|45 CFR 164.508(c)(4)|the covered entity must provide the individual with a copy of the signed authorization.
notes|H|45 CFR 164.508(a)(2)|a covered entity must obtain an authorization for any use or disclosure of psychotherapy notes, except:
marketing|H|45 CFR 164.508(a)(3)(i)|a covered entity must obtain an authorization for any use or disclosure of protected health information for marketing, except if the communication is in the form of:
marketpay|H|45 CFR 164.508(a)(3)(ii)|the authorization must state that such remuneration is involved.
sale|H|45 CFR 164.502(a)(5)(ii)(A)|Except pursuant to and in compliance with § 164.508(a)(4), a covered entity or business associate may not sell protected health information.
directory|H|45 CFR 164.510(a)(2)|provide the individual with the opportunity to restrict or prohibit some or all of the uses or disclosures permitted by paragraph (a)(1) of this section.
family|H|45 CFR 164.510(b)(3)|disclose only the protected health information that is directly relevant to the person's involvement with the individual's care or payment related to the individual's health care or needed for notification purposes.
disaster|H|45 CFR 164.510(b)(4)|for the purpose of coordinating with such entities the uses or disclosures permitted by paragraph (b)(1)(ii) of this section.
bylaw|H|45 CFR 164.512(a)(1)|the use or disclosure complies with and is limited to the relevant requirements of such law.
subpoena|H|45 CFR 164.512(e)(1)(ii)(B)|secure a qualified protective order that meets the requirements of paragraph (e)(1)(v) of this section.
court|H|45 CFR 164.512(e)(1)(i)|discloses only the protected health information expressly authorized by such order; or
law|H|45 CFR 164.512(f)(1)(ii)(C)(2)|The request is specific and limited in scope to the extent reasonably practicable in light of the purpose for which the information is sought; and
pubhealth|H|45 CFR 164.512(b)(1)(i)|A public health authority that is authorized by law to collect or receive such information for the purpose of preventing or controlling disease, injury, or disability
research|H|45 CFR 164.512(i)(1)(i)|The covered entity obtains documentation that an alteration to or waiver, in whole or in part, of the individual authorization required by § 164.508 for use or disclosure of protected health information has been approved by either:
researchprep|H|45 CFR 164.512(i)(1)(ii)(B)|No protected health information is to be removed from the covered entity by the researcher in the course of the review; and
threatph|H|45 CFR 164.512(j)(1)(i)(A)|Is necessary to prevent or lessen a serious and imminent threat to the health or safety of a person or the public; and
deid|H|45 CFR 164.514(a)|Health information that does not identify an individual and with respect to which there is no reasonable basis to believe that the information can be used to identify an individual is not individually identifiable health information.
deid2|H|45 CFR 164.514(b)(1)(ii)|Documents the methods and results of the analysis that justify such determination; or
deid3|H|45 CFR 164.514(b)(2)(ii)|The covered entity does not have actual knowledge that the information could be used alone or in combination with other information to identify an individual who is a subject of the information.
lds|H|45 CFR 164.514(e)(3)(i)|A covered entity may use or disclose a limited data set under paragraph (e)(1) of this section only for the purposes of research, public health, or health care operations.
ldsd|H|45 CFR 164.514(e)(4)(ii)(B)-(C)|Establish who is permitted to use or receive the limited data set; and
fund|H|45 CFR 164.514(f)(2)(ii)|a covered entity must provide the individual with a clear and conspicuous opportunity to elect not to receive any further fundraising communications.
npp|H|45 CFR 164.520(b)(1)(i)|“THIS NOTICE DESCRIBES HOW MEDICAL INFORMATION ABOUT YOU MAY BE USED AND DISCLOSED AND HOW YOU CAN GET ACCESS TO THIS INFORMATION. PLEASE REVIEW IT CAREFULLY.”
nppuse|H|45 CFR 164.520(b)(1)(ii)(A)|for each of the following purposes: treatment, payment, and health care operations.
nppright|H|45 CFR 164.520(b)(1)(iv)|The notice must contain a statement of the individual's rights with respect to protected health information and a brief description of how the individual may exercise these rights
nppdut|H|45 CFR 164.520(b)(1)(v)(A)|to maintain the privacy of protected health information, to provide individuals with notice of its legal duties and privacy practices, and to notify affected individuals following a breach of unsecured protected health information;
nppchange|H|45 CFR 164.520(b)(3)|The covered entity must promptly revise and distribute its notice whenever there is a material change to the uses or disclosures, the individual's rights,
nppweb|H|45 CFR 164.520(c)(3)(i)|must prominently post its notice on the web site and make the notice available electronically through the web site.
nppack|H|45 CFR 164.520(e)|any written acknowledgments of receipt of the notice or documentation of good faith efforts to obtain such written acknowledgment, in accordance with paragraph (c)(2)(ii) of this section.
npp2|VAC|45 CFR 164.520(b)(1)(ii)(C)|the description of such use or disclosure must reflect the more stringent law as defined in § 160.202 of this subchapter.
npp2order|H|45 CFR 164.520(b)(1)(iii)(D)|A court order authorizing use or disclosure must be accompanied by a subpoena or other legal requirement compelling disclosure before the requested record is used or disclosed; or
restr|H|45 CFR 164.522(a)(1)(vi)|A covered entity must agree to the request of an individual to restrict disclosure of protected health information about the individual to a health plan if:
restr2|H|45 CFR 164.522(a)(1)(vi)(B)|The protected health information pertains solely to a health care item or service for which the individual, or person other than the health plan on behalf of the individual, has paid the covered entity in full.
confcomm|H|45 CFR 164.522(b)(1)(i)|must accommodate reasonable requests by individuals to receive communications of protected health information from the covered health care provider by alternative means or at alternative locations.
confcomm2|H|45 CFR 164.522(b)(2)(iii)|A covered health care provider may not require an explanation from the individual as to the basis for the request as a condition of providing communications on a confidential basis.
drs|H|45 CFR 164.501, Designated record set|The medical records and billing records about individuals maintained by or for a covered health care provider;
drsright|H|45 CFR 164.524(c)(1)|including inspection or obtaining a copy, or both, of the protected health information about them in designated record sets.
access30|H|45 CFR 164.524(b)(2)(i)|the covered entity must act on a request for access no later than 30 days after receipt of the request as follows.
accessext|H|45 CFR 164.524(b)(2)(ii)|the covered entity may extend the time for such actions by no more than 30 days, provided that:
accessone|H|45 CFR 164.524(b)(2)(ii)(B)|The covered entity may have only one such extension of time for action on a request for access.
accessform|H|45 CFR 164.524(c)(2)(i)|in the form and format requested by the individual, if it is readily producible in such form and format; or, if not, in a readable hard copy form
accessel|H|45 CFR 164.524(c)(2)(ii)|in a readable electronic form and format as agreed to by the covered entity and the individual.
accesssum|H|45 CFR 164.524(c)(2)(iii)(A)-(B)|The individual agrees in advance to the fees imposed, if any, by the covered entity for such summary or explanation.
accessdes|H|45 CFR 164.524(c)(3)(ii)|The individual's request must be in writing, signed by the individual, and clearly identify the designated person and where to send the copy of protected health information.
accessfee|H|45 CFR 164.524(c)(4)|the covered entity may impose a reasonable, cost-based fee, provided that the fee includes only the cost of:
accesslabor|H|45 CFR 164.524(c)(4)(i)|Labor for copying the protected health information requested by the individual, whether in paper or electronic form;
accdeny|H|45 CFR 164.524(d)(2)|The covered entity must provide a timely, written denial to the individual, in accordance with paragraph (b)(2) of this section.
accdanger|H|45 CFR 164.524(a)(3)(i)|the access requested is reasonably likely to endanger the life or physical safety of the individual or another person;
accreview|H|45 CFR 164.524(d)(4)|directly involved in the denial to review the decision to deny access. The covered entity must promptly refer a request for review to such designated reviewing official.
accpartial|H|45 CFR 164.524(d)(1)|give the individual access to any other protected health information requested, after excluding the protected health information as to which the covered entity has a ground to deny access.
accfind|H|45 CFR 164.524(d)(3)|the covered entity must inform the individual where to direct the request for access.
accdoc|H|45 CFR 164.524(e)(2)|The titles of the persons or offices responsible for receiving and processing requests for access by individuals.
amend|H|45 CFR 164.526(b)(2)(i)|The covered entity must act on the individual's request for an amendment no later than 60 days after receipt of such a request, as follows.
amendext|H|45 CFR 164.526(b)(2)(ii)|the covered entity may extend the time for such action by no more than 30 days
amendlink|H|45 CFR 164.526(c)(1)|identifying the records in the designated record set that are affected by the amendment and appending or otherwise providing a link to the location of the amendment.
amenddis|H|45 CFR 164.526(d)(2)|The covered entity must permit the individual to submit to the covered entity a written statement disagreeing with the denial of all or part of a requested amendment and the basis of such disagreement.
account6|H|45 CFR 164.528(a)(1)|An individual has a right to receive an accounting of disclosures of protected health information made by a covered entity in the six years prior to the date on which the accounting is requested,
account60|H|45 CFR 164.528(c)(1)|The covered entity must act on the individual's request for an accounting, no later than 60 days after receipt of such a request, as follows.
accountfee|H|45 CFR 164.528(c)(2)|The covered entity must provide the first accounting to an individual in any 12 month period without charge.
accountba|H|45 CFR 164.528(b)(1)|prior to the date of the request for an accounting, including disclosures to or by business associates of the covered entity.
accountext|H|45 CFR 164.528(c)(1)(ii)|the covered entity may extend the time to provide the accounting by no more than 30 days
p2scope|P2|42 CFR 2.11, Part 2 program|Part 2 program means a federally assisted program (federally assisted as defined in § 2.12(b) and program as defined in this section).
p2unit|P2|42 CFR 2.11, Program (2)|An identified unit within a general medical facility that holds itself out as providing, and provides, substance use disorder diagnosis, treatment, or referral for treatment; or
p2safe|P2|42 CFR 2.16(a)|must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information and to protect against reasonably anticipated threats or hazards to the security of patient identifying information.
p2paper|P2|42 CFR 2.16(a)(1)(i)(C)|Maintaining such records in a secure room, locked file cabinet, safe, or other similar container, or storage facility when not in use;
p2destroy|P2|42 CFR 2.16(a)(1)(ii)(B)|Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;
p2pdestroy|P2|42 CFR 2.16(a)(1)(i)(B)|Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;
p2br|P2|42 CFR 2.16(b)|The provisions of 45 CFR part 160 and subpart D of 45 CFR part 164 shall apply to part 2 programs with respect to breaches of unsecured records
p2compl|P2|42 CFR 2.4(a)|A part 2 program must provide a process to receive complaints concerning the program's compliance with the requirements of this part.
p2npp|P2|42 CFR 2.22(b)|a part 2 program shall provide notice, written in plain language, of the program's legal duties and privacy practices, as specified in this paragraph (b).
p2nppfirst|P2|42 CFR 2.22(c)(1)(i)|No later than the date of the first service delivery, including service delivered electronically, to such patient after the compliance date for the part 2 program; or
p2consent|P2|42 CFR 2.31(a)|A written consent to a use or disclosure under the regulations in this part may be paper or electronic and must include:
p2tpo|P2|42 CFR 2.33(a)(2)|a part 2 program, covered entity, or business associate may use and disclose those records for treatment, payment, and health care operations as permitted by the HIPAA regulations, until such time as the patient revokes such consent in writing.
p2proceed|P2|42 CFR 2.31(d)|cannot be combined with a consent to use and disclose a record for any other purpose.
p2red|P2|42 CFR 2.33(b)(1)|such recipient may further disclose those records in accordance with the HIPAA regulations, except for uses and disclosures for civil, criminal, administrative, and legislative proceedings against the patient.
p2notice|P2|42 CFR 2.32(a)(2)|“42 CFR part 2 prohibits unauthorized use or disclosure of these records.”
p2copy|P2|42 CFR 2.32(b)|Each disclosure made with the patient's written consent must be accompanied by a copy of the consent or a clear explanation of the scope of the consent provided.
p2notes|P2|42 CFR 2.31(b)(2)|A written consent for a use or disclosure of SUD counseling notes may only be combined with another written consent for a use or disclosure of SUD counseling notes.
p2order|P2|42 CFR 2.61(b)(1)|The person may not use or disclose the records in response to the subpoena unless a court of competent jurisdiction enters an authorizing order under the regulations in this part.
p2compel|P2|42 CFR 2.61(a)|This mandate may be entered at the same time as and accompany an authorizing court order entered under the regulations in this part.
p2minor|P2|42 CFR 2.14(a)|written consent for use or disclosure authorized under subpart C of this part may be given only by the minor patient.
p2minor2|P2|42 CFR 2.14(b)(1)|must be given by both the minor and their parent, guardian, or other person authorized under state law to act on
p2state|P2|42 CFR 2.20|However, no state law may either authorize or compel any use or disclosure prohibited by the regulations in this part.
p2access|P2|42 CFR 2.23(a)|The part 2 program is not required to obtain a patient's written consent or other authorization under the regulations in this part in order to provide such access to the patient.
p2restr|P2|42 CFR 2.26(a)(6)|A part 2 program must agree to the request of a patient to restrict disclosure of records about the patient to a health plan if:
p2account|P2F|IV.A, Final Dates|but tolling the effective and compliance dates for that provision until such time as the Department finalizes a revised provision in HIPAA at
p2inter|P2|42 CFR 2.24(b)(1)|Respond in 30 or fewer days of receipt of the written request; and
p2qso|P2|42 CFR 2.11, Qualified service organization (2)(i)|Acknowledges that in receiving, storing, processing, or otherwise dealing with any patient records from the part 2 program, it is fully bound by the regulations in this part; and
p2qso2|P2|42 CFR 2.12(c)(4)|of information needed by the qualified service organization to provide services to or on behalf of the program.
p2lawful|P2|42 CFR 2.33(c)|require such recipients to implement appropriate safeguards to prevent unauthorized
p2em|P2|42 CFR 2.51(a)(1)|Meet a bona fide medical emergency in which the patient's prior written consent cannot be obtained; or
p2emdoc|P2|42 CFR 2.51(c)|Immediately following disclosure, the part 2 program shall document, in writing, the disclosure in the patient's records, including:
p2ph|P2|42 CFR 2.54(b)|The content of the information from the record disclosed has been de-identified in accordance with the requirements of 45 CFR 164.514(b)
p2research|P2|42 CFR 2.52(b)(2)|Must not redisclose patient identifying information except back to the person from whom that patient identifying information was obtained or as permitted under paragraph (c) of this section.
p2audit|P2|42 CFR 2.53(b)(1)(i)-(ii)|Retain records in compliance with applicable federal, state, and local record retention laws; and
p2close|P2|42 CFR 2.19(a)|If a part 2 program discontinues operations or is taken over or acquired by another program, it must remove patient identifying information from its records or destroy its records
p2hold|P2|42 CFR 2.19(a)(2)|There is a legal requirement that the records be kept for a period specified by law which does not expire until after the discontinuation or acquisition of the part 2 program; or
p2closekey|P2|42 CFR 2.19(b)(2)(iv)|The responsible person must store the decryption tools on a device or at a location separate from the data they are used to encrypt or decrypt.
txscope|T181|Sec. 181.001(b)(2)(A)|computer management entity, school, health researcher, health care facility, clinic, health care provider, or person who maintains an Internet site;
txpre|T181|Sec. 181.002(a)|this chapter does not affect the validity of another statute of this state that provides greater confidentiality for information made confidential by this chapter.
txphi|T181|Sec. 181.006(1)|includes any information that reflects that an individual received health care from the covered entity; and
txphi2|PIA|Sec. 552.002(d)|"Protected health information" as defined by Section 181.006, Health and Safety Code, is not public information and is not subject to disclosure under this chapter.
txtrain|T181|Sec. 181.101(b)|An employee of a covered entity must complete training described by Subsection (a) not later than the 90th day after the date the employee is hired by the covered entity.
txtrainchg|T181|Sec. 181.101(c)|within a reasonable period, but not later than the first anniversary of the date the material change in law takes effect.
txtrainsign|T181|Sec. 181.101(d)|to sign, electronically or in writing, a statement verifying the employee's completion of training. The covered entity shall maintain the signed statement until the sixth anniversary of the date the statement is signed.
txehr|T181|Sec. 181.102(a)|not later than the 15th business day after the date the health care provider receives a written request from a person for the person's electronic health record, shall
txehrform|T181|Sec. 181.102(a)|provide the requested record to the person in electronic form unless the person agrees to accept the record in another form.
txehrex|T181|Sec. 181.102(b)|A health care provider is not required to provide access to a person's protected health information that is excepted from access, or to which access may be denied, under 45 C.F.R. Section 164.524.
txpost|T181|Sec. 181.105(a)|a covered entity shall prominently post on the entity's Internet website and at any entity facility detailed instructions for a consumer to:
txpost2|T181|Sec. 181.105(a)(2)|contact the disciplinary or licensing authority for the covered entity; and
txell|T181|Sec. 181.154(a)|A covered entity shall provide notice to an individual for whom the covered entity creates or receives protected health information if the individual's protected health information is subject to electronic disclosure.
txelb|T181|Sec. 181.154(b)|a covered entity may not electronically disclose an individual's protected health information to any person without a separate authorization from the individual or the individual's legally authorized representative for each disclosure.
txelor|T181|Sec. 181.154(b)|An authorization for disclosure under this subsection may be made in written or electronic form or in oral form if it is documented in writing by the covered entity.
txelx|T181|Sec. 181.154(c)|The authorization for electronic disclosure of protected health information described by Subsection (b) is not required if the disclosure is made:
txdeid|T181|Sec. 181.151|A person may not reidentify or attempt to reidentify an individual who is the subject of any protected health information without obtaining the individual's consent or authorization if required under this chapter or other state or federal law.
txmark|T181|Sec. 181.152(a)|A covered entity must obtain clear and unambiguous permission in written or electronic form to use or disclose protected health information for any marketing communication, except if the communication is:
txmark45|T181|Sec. 181.152(c)|shall remove the person's name not later than the 45th day after the date the person receives the request.
txmarkmail|T181|Sec. 181.152(b)|the communication must be sent in an envelope showing only the names and addresses of sender and recipient and must:
txsale|T181|Sec. 181.153(a)|A covered entity may not disclose an individual's protected health information to any other person in exchange for direct or indirect remuneration,
txaudit|T181|Sec. 181.206(b)(1)|require the covered entity to submit to the commission the results of a risk analysis conducted by the covered entity if required by 45 C.F.R. Section 164.308(a)(1)(ii)(A); or
cert|T182|Sec. 182.108(d)|The corporation shall establish a process by which a covered entity may apply for certification by the corporation of a covered entity's past compliance with standards adopted under Subsection (b).
t183scope|T183|Sec. 183.001(2)|"Covered entity" has the meaning assigned by Section 181.001. The term includes a health care practitioner.
t183date|SB|S.B. 1188, SECTION 2(b)|applies to the storage of an electronic health record on or after January 1, 2026, regardless of the date on which the electronic health record was prepared.
t183usa|T183|Sec. 183.002(a)|A covered entity shall ensure that electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States.
t183cloud|T183|Sec. 183.002(a)(1)|electronic health records that are stored by a third-party or subcontracted computing facility or an entity that provides cloud computing services; and
t183role|T183|Sec. 183.002(b)|is accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations.
t183cia|T183|Sec. 183.002(c)|Each covered entity shall implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information.
metabolic|T183|Sec. 183.003|collect and record communications between two or more covered entities related to the individual's metabolic health and diet in the treatment of a chronic disease or illness.
noehr|T183|Sec. 183.004|A covered entity may not collect, store, or share any information regarding an individual's credit score or voter registration status in the individual's electronic health record.
diag|T183|Sec. 183.005(a)(3)|the practitioner reviews all records created with artificial intelligence in a manner that is consistent with medical records standards developed by the Texas Medical Board.
diag2|T183|Sec. 183.005(b)|A health care practitioner who uses artificial intelligence for diagnostic purposes as described by Subsection (a) must disclose the practitioner's use of that technology to the practitioner's patients.
txminor|T183|Sec. 183.006(b)|complete and unrestricted access to the minor's electronic health record immediately, unless access to all or part of the record is restricted under state or federal law or by a court order.
sexfield|T183|Sec. 183.007(a)(1)(A)|an individual's biological sex as either male or female based on the individual's observed biological sex recorded by a health care practitioner at birth; and
sexalgo|T183|Sec. 183.007(a)(2)|any algorithm or decision assistance tool included in an electronic health record to assist a health care practitioner in making medical treatment decisions includes an individual's biological sex as recorded in the space described by Subdivision (1)(A).
sexamend|T183|Sec. 183.008(a)(2)|the individual is diagnosed with a sexual development disorder and the amendment changes the individual's listed biological sex to the opposite biological sex.
sexamend2|T183|Sec. 183.008(b)|the covered entity shall include in the individual's electronic health record information on the individual's sexual development disorder in the space described by Section 183.007(a)(1)(B).
medicalentry|M1|22 TAC 163.1(b)(7)|amendment or correction, with the original text remaining legible; and
phys7|M2|22 TAC 163.2(c)(1)|years from the date of last treatment by the physician or longer if required by other federal or state law.
physminor|M2|22 TAC 163.2(c)(2)|reaches age 21 years old or seven years from the date of last treatment, whichever is longer.
tspecial|DIR|Sec. 2054.003(9)|"Local government" means a county, municipality, special district, school district, junior college district, or other political subdivision of the state.
ainotice|DIR|Sec. 2054.711(a)|Each state agency and local government deploying or using an artificial intelligence system that is public-facing or that is a controlling factor in a consequential decision shall include a standardized notice
ainotice2|DIR|Sec. 2054.711(c)|may satisfy their disclosure requirements by including a generalized statement in the patient consent forms that an artificial intelligence system may be used in the course of their treatment.
traiga|T552|Sec. 552.001(3)(A) (Business & Commerce Code)|a hospital district created under the Health and Safety Code or Article IX, Texas Constitution; or
traiga2|T551|Sec. 551.002 (Business & Commerce Code)|This subtitle applies only to a person who:
aicouncil|T554|Sec. 554.001(a)(8)|offer guidance and recommendations to the legislature on the ethical and legal use of artificial intelligence systems;
aipreempt|HB|Sec. 552.003 (Business & Commerce Code), enacted by H.B. 149|This chapter supersedes and preempts any ordinance, resolution, rule, or other regulation adopted by a political subdivision regarding the use of artificial intelligence systems.
tdpsa|D541|Sec. 541.001(2)|to verify through reasonable means that the consumer who is entitled to exercise the consumer's rights under Subchapter B is the same consumer exercising those consumer rights
cycontract|CY|Sec. 2063.001(3)|"Covered entity" means a private entity operating critical infrastructure or a local government that the command contracts with in order to provide cybersecurity services under this chapter.
cy48|CY|Sec. 2063.302(a)(2)|not later than 48 hours after the discovery of the cybersecurity incident, notify:
cy10|CY|Sec. 2063.302(b)|Not later than the 10th business day after the date of the eradication, closure, and recovery from a cybersecurity incident, a state agency or local government shall notify the command,
cycause|CY|Sec. 2063.302(b)|include in the notification an analysis of the cause of the cybersecurity incident.
cyrule|CY|Sec. 2063.302(a)(3)|comply with all command rules relating to reporting cybersecurity incidents as required by this section.
cyvoid|CY|Sec. 2063.302(e)|Contract language in a cybersecurity insurance contract or other contract for goods or services prohibiting or restricting a state agency's or local government's compliance with this section or otherwise circumventing the requirements of this section is void and unenforceable.
cystate|CY|Sec. 2063.409(b)|At least once every two years, the command shall require each state agency to complete an information security assessment and a penetration test
cyspi|CY|Sec. 2063.302(a)(1)|comply with the notification requirements of Section 521.053, Business & Commerce Code, to the same extent as a person who conducts business in this state;
lgspi|L205|Sec. 205.010(b)|A local government that owns, licenses, or maintains computerized data that includes sensitive personal information shall comply, in the event of a breach of system security,
spidef|B521|Sec. 521.053(a)|including data that is encrypted if the person accessing the data has the key required to decrypt the data.
spiind|B521|Sec. 521.053(b)|later than the 60th day after the date on which the person determines that the breach occurred, except as provided by Subsection (d) or as necessary to determine the scope of the breach and restore
spiag|B521|Sec. 521.053(i)|the 30th day after the date on which the person determines that the breach occurred if the breach involves at least 250 residents of this state.
spiag2|B521|Sec. 521.053(i)(1)|a detailed description of the nature and circumstances of the breach or the use of sensitive personal information acquired as a result of the breach;
spivendor|B521|Sec. 521.053(c)|notify the owner or license holder of the information of any breach of system security immediately after discovering the breach
spile|B521|Sec. 521.053(d)|The notification shall be made as soon as the law enforcement agency determines that the notification will not compromise the investigation.
spimethod|B521|Sec. 521.053(f)|the cost of providing notice would exceed $250,000, the number of affected persons exceeds 500,000, or the person does not have sufficient contact information,
spicra|B521|Sec. 521.053(h)|notify at one time more than 10,000 persons of a breach of system security, the person shall also notify each consumer reporting agency,
spides|B521|Sec. 521.052(b)(3)|otherwise modifying the sensitive personal information in the records to make the information unreadable or indecipherable through any means.
hospital|T241|Sec. 241.003(6)|"Governmental unit" means a political subdivision of the state, including a hospital district, county, or municipality, and any department, division, board, or other agency of a political subdivision.
hospguard|T241|Sec. 241.155|A hospital shall adopt and implement reasonable safeguards for the security of all health care information it maintains.
hospauth|T241|Sec. 241.152(a)|without the written authorization of the patient or the patient's legally authorized representative.
hospauth2|T241|Sec. 241.152(b)(5)|is not contained in the same document that contains the consent to medical treatment obtained from the patient.
hospauth180|T241|Sec. 241.152(c)|A disclosure authorization is valid until the 180th day after the date it is signed unless it provides otherwise or unless it is revoked.
hospperm|T241|Sec. 241.153(2)|to a health care provider who is rendering health care to the patient when the request for the disclosure is made;
hospclergy|T241|Sec. 241.153(4)|to a member of the clergy specifically designated by the patient;
hosp15|T241|Sec. 241.154(a)|as promptly as required under the circumstances but not later than the 15th day after the date the
hosppay|T241|Sec. 241.154(a)(1)|make the information available for examination during regular business hours and provide a copy to the requestor, if requested; or
hospfee|T241|Sec. 241.154(b)(1)|a basic retrieval or processing fee, which must include the fee for providing the first 10 pages of the copies and which may not exceed $30; and
hospfee2|T241|Sec. 241.154(b)(3)(A)|a retrieval or processing fee, which may not exceed $75; and
hosp10|T241|Sec. 241.103(a)|A hospital may authorize the disposal of any medical record on or after the 10th anniversary of the date on which the patient who is the subject of the record was last treated in the hospital.
hosp20|T241|Sec. 241.103(b)|on or after the date of the patient's 20th birthday or on or after the 10th anniversary of the date on which the patient was last treated, whichever date is later.
hosphold|T241|Sec. 241.103(c)|The hospital may not destroy medical records that relate to any matter that is involved in litigation if the hospital knows the litigation has not been finally resolved.
hospnotice|T241|Sec. 241.103(d)|In an emergency treatment situation, the notice shall
forensic|T241|Sec. 241.1031(a)|until the 20th anniversary of the date the record was created.
inspect|T241|Sec. 241.051(b)|The department or a representative of the department is entitled to access to all books, records, or other documents maintained by or on behalf of the hospital to the extent necessary to enforce this chapter,
ca6|CAH|42 CFR 485.638(c)|The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding.
carec|CAH|42 CFR 485.638(a)(2)|The records are legible, complete, accurately documented, readily accessible, and systematically organized.
carole|CAH|42 CFR 485.638(a)(3)|A designated member of the professional staff is responsible for maintaining the records and for ensuring that they are completely and accurately documented, readily accessible, and systematically organized.
cacontent|CAH|42 CFR 485.638(a)(4)(ii)|Reports of physical examinations, diagnostic and laboratory test results, including clinical laboratory services, and consultative findings;
casafe|CAH|42 CFR 485.638(b)(1)|The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.
cawritten|CAH|42 CFR 485.638(b)(2)-(3)|Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information.
caconsent|CAH|42 CFR 485.638(b)(3)|The patient's written consent is required for release of information not required by law.
caadt|CAH|42 CFR 485.638(d)(2)|The system sends notifications that must include at least patient name, treating practitioner name, and sending institution name.
caadt2|CAH|42 CFR 485.638(d)(4)|To the extent permissible under applicable federal and state law and regulations, and not inconsistent with the patient's expressed privacy preferences, the system sends notifications directly, or through an intermediary that facilitates exchange of health information,
caep2|CAP|CAH emergency preparedness excerpt, paragraph (c)|The CAH must develop and maintain an emergency preparedness communication plan that complies with Federal, State, and local laws and must be reviewed and updated at least every 2 years.
caepdoc|CAP|CAH emergency preparedness excerpt, paragraph (c)(4)|A method for sharing information and medical documentation for patients under the CAH's care, as necessary, with other health care providers to maintain the continuity of care.
caeptest|CAP|CAH emergency preparedness excerpt, paragraph (d)(2)|The CAH must conduct exercises to test the emergency plan at least twice per year.
caeptrain|CAP|CAH emergency preparedness excerpt, paragraph (d)(1)(ii)-(v)|If the emergency preparedness policies and procedures are significantly updated, the CAH must conduct training on the updated policies and procedures.
caeptransfer|CAP|CAH emergency preparedness excerpt, paragraph (b)(7)|The development of arrangements with other CAHs or other providers to receive patients in the event of limitations or cessation of operations to maintain the continuity of services to CAH patients.
part482|HREC|42 CFR 482.24(b)(1)|Medical records must be retained in their original or legally reproduced form for a period of at least 5 years.
part482a|HRIGHT|42 CFR 482.13(d)(2)|The patient has the right to access their medical records, including current medical records, upon an oral or written request,
part482e|HGEN|Hospital emergency preparedness excerpt, paragraph (c)(4)|A method for sharing information and medical documentation for patients under the hospital's care, as necessary, with other health care providers to maintain the continuity of care.
pimed|PI|Medicare Promoting Interoperability excerpt, paragraph (e)(4)(iii)|Actions included in the security risk analysis measure may occur any time during the calendar year in which the EHR reporting period occurs.
pisafer|PI|Medicare Promoting Interoperability excerpt, paragraph (e)(4)(iv)|Conduct an annual self- assessment using all nine SAFER Guides at any point during the calendar year in which the EHR reporting period occurs.
t311div|T311|Sec. 311.025(c)|a written summary of the part of the hospital's emergency operations plan that addresses diversions from the hospital's emergency department in the event that the hospital experiences a cyber attack or an electrical power outage.
t31130|T311|Sec. 311.025(d)|submit the updated summary to the commission not later than the 30th day after the date the changes to the plan are adopted by the hospital's governing body or otherwise approved by the appropriate hospital administrator.
t311conf|T311|Sec. 311.025(e)|A summary submitted to the commission under this section is confidential and excepted from public disclosure under Chapter 552, Government Code.
advocate|T311|Sec. 311.083(g)|may not be disciplined for reasonably advocating for patient care.
cmophys|T311|Sec. 311.083(b)(2)|the implementation of a complaint mechanism to process and resolve complaints regarding interference or attempted interference with a physician's independent medical judgment.
priv161|T161|Sec. 161.202(a)|A health care provider or health care facility may not charge a fee for a medical or mental health record requested by a patient or former patient, or by an attorney
priv161c|T161|Sec. 161.202(c)|shall include with the request a statement or document from the department or agency that administers the issuance of the assistance or benefits that confirms the application or appeal.
priv161d|T161|Sec. 161.203|not later than the 30th day after the date on which the provider or facility receives the request.
peer161|T161|Sec. 161.032(a)|The records and proceedings of a medical committee are confidential and are not subject to court subpoena.
peer161f|T161|Sec. 161.032(f)|do not apply to records made or maintained in the regular course of business by a hospital, health maintenance organization, medical organization, university medical center or health science center, hospital district, hospital authority, or extended care facility.
peer161b|T161|Sec. 161.032(b)|the following proceedings may be held in a closed meeting following the procedures prescribed by Subchapter E, Chapter 551, Government Code:
peerocc|O160|Sec. 160.007(a)|each proceeding or record of a medical peer review committee is confidential, and any communication made to a medical peer review committee is privileged.
gun|T161|Sec. 161.041|report the case at once to the law enforcement authority of the municipality or county in which the physician practices or in which the institution is located.
disease|T81|Sec. 81.046(b)|Reports, records, and information relating to cases or suspected cases of diseases or health conditions are not public information under Chapter 552, Government Code,
exposure|T81|Sec. 81.048(c)(2)|by the hospital to the designated infection control officer of the entity that employs or uses the services of the affected emergency response employee or volunteer; and
tele|T111|Sec. 111.003|shall ensure that the confidentiality of the patient's clinical information is maintained as required by Chapter 159, by Subchapter C, Chapter 258, or by other applicable law.
surrogate|T313|Sec. 313.005(b)|Efforts to contact those persons shall be recorded in detail in the patient's medical record.
mental|T611|Sec. 611.002(a)|Communications between a patient and a professional, and records of the identity, diagnosis, evaluation, or treatment of a patient that are created or maintained by a professional, are confidential.
mentalright|T611|Sec. 611.0045(a)|Except as otherwise provided by this section, a patient is entitled to have access to the content of a confidential record made about the patient.
mentaldeny|T611|Sec. 611.0045(c)|The statement must specify the portion of the record to which access is denied, the reason for
mentalre|T611|Sec. 611.0045(d)|shall redetermine the necessity for the denial at each time a request for the denied portion is made.
mental15|T611|Sec. 611.008(a)|as promptly as required under the circumstances but not later than the 15th day after the date of receiving the request, shall:
mentalfac|T576|Sec. 576.005|Records of a mental health facility that directly or indirectly identify a present, former, or proposed patient are confidential unless disclosure is permitted by other state law.
phys|O159|Sec. 159.002(b)|A record of the identity, diagnosis, evaluation, or treatment of a patient by a physician that is created or maintained by a physician is confidential and privileged and may not be disclosed except as provided by this chapter.
physcons|O159|Sec. 159.005(a)|Consent for the release of confidential information must be in writing and signed by:
phys15|O159|Sec. 159.006(d)(1)|not later than the 15th business day after the date of receipt of the written consent for release under Subsection (a) or the written request under Subsection (c); and
phystest|O159|Sec. 159.0062(b)|Sensitive test results may not be disclosed to a patient or patient representative by electronic means before the third day after the date the sensitive test results are finalized.
phystest2|O159|Sec. 159.0062(c)-(d)|A person who administers or controls the electronic health record of a patient is responsible for implementing Subsection (b).
phystest3|O159|Sec. 159.0062(d)|A person is not subject to civil, criminal, or administrative liability or professional disciplinary action for failure to comply with Section 159.006(d)(2) or this section.
block|IB|Preventing Harm exception excerpt, paragraph (b)|The practice must be no broader than necessary to substantially reduce the risk of harm that the practice is implemented to reduce.
block2|IB|Preventing Harm exception excerpt, paragraph (c)(1)|Be determined on an individualized basis in the exercise of professional judgment by a licensed health care professional who has a current or prior clinician-patient relationship with the patient whose electronic health information is affected by the determination; or
block3|HTI3|Protecting Care Access, preamble excerpt|the 45 CFR 164.524 individual right of access, and any actor would still have to comply with other valid, applicable law compelling the actor to make the EHI available for permissible purposes.
piabody|PIA|Sec. 552.003(1)(A)(iv)|a deliberative body that has rulemaking or quasi-judicial power and that is classified as a department, agency, or political subdivision of a county or municipality;
piacat|PIA|Sec. 552.022(a)(3)|information in an account, voucher, or contract relating to the receipt or expenditure of public or other funds by a governmental body;
piacat2|PIA|Sec. 552.022(a)(1)|a completed report, audit, evaluation, or investigation made of, for, or by a governmental body, except as provided by Section 552.108;
piapriv|PIA|Sec. 552.101|Information is excepted from the requirements of Section 552.021 if it is information considered to be confidential by law, either constitutional, statutory, or by judicial decision.
piadev|PIA|Sec. 552.004(b)(1)|forward or transfer the public information to the governmental body or a governmental body server to be preserved as provided by Subsection (a); or
piadev2|PIA|Sec. 552.004(b)(2)|preserve the public information in its original form in a backup or archive and on the privately owned device for the time described under Subsection (a).
piaright|PIA|Sec. 552.023(a)|A person or a person's authorized representative has a special right of access, beyond the right of the general public, to information held by a governmental body that relates to the person
pialog|PIA|Sec. 552.139(b)(4)|information directly arising from a governmental body's routine efforts to prevent, detect, investigate, or mitigate a computer security incident, including information contained in or derived from an information security log.
pialnotify|PIA|Sec. 552.139(b-1)|Subsection (b)(4) does not affect the notification requirements related to a breach of system security as defined by Section 521.053, Business & Commerce Code.
piawork|PIA|Sec. 552.116(a)|If information in an audit working paper is also maintained in another record, that other record is not excepted
piasafety|PIA|Sec. 552.150(b)(1)|request a decision from the attorney general in accordance with Section 552.301 regarding withholding the information; and
piasafety2|PIA|Sec. 552.150(a)(2)|the employee or officer applies in writing to the hospital district's officer for public information to have the information withheld from public disclosure under this section and includes in the application:
piaoffense|PIA|Sec. 552.351(a)|A person commits an offense if the person wilfully destroys, mutilates, removes without permission as provided by this chapter, or alters public information.
piadisclose|PIA|Sec. 552.352(a)|A person commits an offense if the person distributes information considered confidential under the terms of this chapter.
oma|OMA|Sec. 551.001(3)(H)|the governing board of a special district created by law;
oma85|OMA|Sec. 551.085(a)(1)|if disclosure of the information would give advantage to competitors of the hospital, hospital district, or nonprofit health maintenance organization; or
omasec|OMA|Security deliberations excerpt, item (3)|the deployment, or specific occasions for implementation, of security personnel, critical infrastructure, or security devices.
local|L201|Sec. 201.003(7)|"Local government" means a county, including all district and precinct offices of a county, municipality, public school district, appraisal district, or any other special-purpose district or authority.
essential|L201|Sec. 201.003(5)|any local government record necessary to the resumption or continuation of government operations in an emergency or disaster, to the re-creation of the legal and financial status of the government
successor|L201|Sec. 201.006(a)|deliver to the custodian's successor, if there is one, all local government records in custody.
rmp|L203|Sec. 203.021(1)|establish, promote, and support an active and continuing program for the efficient and economical management of all local government records;
rmo|L203|Sec. 203.025(b)|The name, office, or position of the records management officer shall be entered on the minutes of the governing body.
rmofiling|L203|Sec. 203.025(c)|filed by the records management officer with the director and librarian within 30 days after the date of the designation.
rpmfiling|L203|Sec. 203.026(c)|A copy of the ordinance or order must be filed by the records management officer with the director and librarian within 30 days after the date of its adoption.
rmschedule|L203|Sec. 203.041(a)(2)|file with the director and librarian a written certification of compliance that the local government or the elective county office has adopted records control schedules that comply with the minimum requirements
rmmin|L203|Sec. 203.042(b)(1)-(2)|a retention period for the record established on a records retention schedule issued by the commission.
rmessential|L203|Sec. 203.023(5)|in cooperation with custodians, identify and take adequate steps to protect essential local government records;
rmacl|L203|Sec. 203.023(8)(B)|the confidentiality of information in records to which access is restricted by law.
rmindex|L205|Sec. 205.006|An index to local government record data stored electronically must provide the same information that may be required by state law for an index to the source document, if applicable.
rmmigrate|L205|Sec. 205.008(b)|and the hardware and software necessary to provide access to it must be retained by the local government or be available to the local government until the expiration of the retention period for all source documents,
rmvendor|L205|Sec. 205.009|refuse to provide local government record data to the local government in a timely manner in \n\na format accessible and useable by the local government.
grapply|GR|Introduction|This schedule establishes mandatory minimum retention periods for records that are usually found in all local governments, regardless of type.
grlong|GR|Part 5, Retention Note (c)|conversion activities to ensure the retention and stability of electronic records until the expiration of their retention periods.
grhold|GR|Introduction|destroyed until the completion of the action and the resolution of all issues that arise from it.
hrhold|HR|Introduction|the action and the resolution of all issues that arise from it or until the expiration of the retention period of the record, whichever is later.
hrlong|HR|Introduction|the combined record must be retained for the length of time of the component with the longest retention period.
grpol|GR|GR1000-38|5 years. | Retention Note: Review before disposal; some records may merit PERMANENT or long-term retention for historical or legal reasons.
grdisp|GR|GR1000-40b|for authorization to destroy unscheduled records or the originals of permanent records that have been microfilmed. | PERMANENT. |
grcontract|GR|GR1000-25|4 years after the expiration or termination of the instrument according to its terms.
grdiscip|GR|GR1050-07|2 years after case closed or \n\naction taken, as applicable.
grtrain|GR|GR1050-28a|Date of separation + 5 years. | Retention Note: If information
grbadge|GR|GR1050-10a|identification cards, passes, or similar instruments of identification and access. | US, date of expiration, or date of separation + 2 years, as applicable.
grvisit|GR|GR1075-22|registers, or similar records documenting visitors to limited access or restricted areas. | 3 years.
grdevice|GR|GR1075-21|similar records relating to the assignment and use of government-owned vehicles or equipment by employees. | After return or reassignment + 2 years.
graudit|GR|GR5800-01|processed; history files/tapes; records of on-line updates to application files or security logs. | Until audit requirements met.
grusers|GR|GR5825-01a|records, security login information, and password files. | US, date of expiration, or date of separation + 2 years, as applicable.
grsec|GR|GR5825-01b|intrusion detection logs, firewall logs, and related records. Records documenting incidents and investigations involving unauthorized attempted entry, probes and/or attacks on information systems or networks. | AV.
grmon|GR|GR5825-16|May also include levels of storage and network/bandwidth traffic and other documentation related to activities for monitoring and ensuring optimal efficiency of system resource use. | \n\nAV.
graids|GR|GR5800-02|Automated indexes, lists, registers, and other finding aids used to provide access to the hard copy and electronic records. | Until the related hard copy or electronic records have been destroyed.
grsnapshot|GR|GR5800-04, Retention Note (b)|Records managers should ensure that snapshots which support records on this or other commission schedules are retained for the full retention period
grdr|GR|GR5750-07|or other plans used to prepare for or respond to emergencies or disasters. | US.
grpia1|GR|GR1000-34a|Non-exempted records and withdrawn requests. | Date request for records fulfilled or withdrawn + 1 year.
grpia2|GR|GR1000-34b|Date of notification that records requested are exempt from disclosure + 2 years.
grrelease|GR|GR1000-53|Date records produced + 1 year. | Retention Notes: a) For records
grminutes|GR|GR1000-03a|GR1000-03a | MINUTES | Written minutes. | PERMANENT.
grclosed|GR|GR1000-01b|Certified agendas of closed meetings. | 2 years.
hrapply|HR|Introduction|This schedule establishes mandatory minimum retention periods for records of public health agencies.
hr10|HR|HR4800-04|10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.
hrindex|HR|HR4800-02|HR4800-02 | INDEX TO PATIENT MEDICAL RECORDS | | PERMANENT.
hrrhc|HR|HR4775-45|and signatures of the physician or other health care professionals. | 7 years from date \n\nof last entry. | By regulation - 42 CFR 491.10(c).
hrmedf|HR|HR4750-12b|Freestanding Rural Health Clinics (RHCs). | 6 years. | By regulation
hrmedh|HR|HR4750-12c|Hospital-based Rural Health Clinics (RHCs). | 10 years. | By regulation
hrlab|HR|Part 3, Section 3-2, Retention Note|become a part of the patient records, they must be retained for the period listed under Patient Records (see item number HR4800-04).
hrblood|HR|HR4800-21|after the records of processing have been completed or 6 months after the latest expiration date for the individual product, whichever later.
hrpath|HR|HR4800-24|HR4800-24 | PATHOLOGY REPORTS AND SLIDES | | 10 years.
hrrad|HR|HR4800-25|Copies of reports and printouts; films; scans, and other image records, as appropriate. | 5 years.
hrtests|HR|HR4800-28|Test results that do not become part of the patient records excluding those specified elsewhere in this section. | 3 months.
hrtrans|HR|HR4800-05|in a manner that will facilitate its inspection by the Texas Department of State Health Services or other regulatory agencies. | 5 years.
hrsec|HR|HR4800-50a|HR4800-50a | SECURITY RECORDS | Incident reports. | 2 years.
hrlog|HR|HR4800-03b|Includes logs (e.g., delivery room, emergency room, surgery) and registries (e.g., trauma registers). | 5 years.
hrtumor|HR|HR4800-03a|Tumor registry files. | 50 years or until patient’s death, if known, whichever sooner.
c281|C281|Sec. 281.002(a)|A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district
c281rec|C281|Sec. 281.073(a)|The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.
c282|C282|Sec. 282.002(a)|The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts.
c282bid|C282|Sec. 282.045|and the board shall comply with the competitive bidding or proposal procedures prescribed by that Act.
c286|C286|Sec. 286.002|A hospital district may be created and established and, if created, must be maintained, operated, and financed in the manner provided by Article IX, Section 9, of the Texas Constitution and by this chapter.
c285|C285|Sec. 285.091(a)|contract, collaborate, or enter into a joint venture with any public or private entity as necessary to carry out the functions of or provide services to the district.
c285close|C285|Sec. 285.051(a)|The resolution must include a finding by the governing body that the sale, lease, or closing is in the best interest of the residents of the hospital district.
c285salvage|C285|Sec. 285.901(b)|The governing board of a hospital district may dispose of the hospital district's surplus or salvage property in the same way that a commissioners court of a county may dispose of the county's surplus or salvage property
east|EAST|Sec. 1023.003|The district is a public entity performing an essential public function.
eastboard|EAST|Sec. 1023.103|The board shall manage, control, and administer the hospital system and the district's money and resources.
eastperson|EAST|Sec. 1023.062(a)-(b)|The board may contract to provide administrative or other personnel for the operation of the hospital facilities.
north|NORTH|Sec. 1073.002|The North Runnels County Hospital District is created under the authority of Section 9, Article IX, Texas Constitution, and has the rights, powers, and duties provided by this chapter.
northboard|NORTH|Sec. 1073.105|The board may adopt rules governing the operation of the hospital, the hospital system, and the district's staff and employees.
northbid|NORTH|Sec. 1073.113|The district shall comply with the bidding requirements prescribed by Chapter 271, Local Government Code.
northperson|NORTH|Sec. 1073.061(a)-(b)|The board may contract to provide administrative or other personnel for the operation of hospital facilities.
run|RUN|Sec. 1072.002|The Runnels County Hospital District operates and is financed as provided by Section 9, Article IX, Texas Constitution, and by this chapter.
runboard|RUN|Sec. 1072.102|The board shall manage, control, and administer the hospital system and the money and resources of the district.
prop|NPRM|Preamble, Section 164.306(c), Standards and Implementation Specifications|to remove the distinction between “addressable” and “required” implementation specifications.
propmfa|NPRM|Proposed 45 CFR 164.312(f)(2)(ii)(A)|Deploy multi-factor authentication to all technology assets in the covered entity's or business associate's relevant electronic information systems
propinv|NPRM|Preamble, proposed 45 CFR 164.308(a)(1)(i)|technology asset inventory and a network map of its electronic information systems and all technology assets that may affect the confidentiality, integrity, or availability of ePHI.
propaudit|NPRM|Proposed 45 CFR 164.308(a)(14)|Perform and document an audit at least once every 12 months of the covered entity's or business associate's compliance with each standard and implementation specification in this subpart.
proplog|NPRM|Proposed 45 CFR 164.312(d)(2)(ii)|The covered entity or business associate must deploy technology assets and/or technical controls that record in real-time all activity in its relevant electronic information systems.
propenc|NPRM|Proposed 45 CFR 164.312(b)(2)|Encrypt all electronic protected health information at rest and in transit, except to the extent that an exception at paragraph (b)(3) of this section applies.
prop48|NPRM|Proposed 45 CFR 164.312(i)(2)(i)|to ensure retrievable copies of electronic protected health information are no more than 48 hours older than the electronic protected health information maintained
propmonth|NPRM|Proposed 45 CFR 164.312(i)(2)(iv)|and document the results of such test restorations at least monthly.
prop72|NPRM|Proposed 45 CFR 164.308(a)(13)(ii)(D)(1)|critical relevant electronic information systems and data within 72 hours of the loss.
prop24|NPRM|Proposed 45 CFR 164.314(a)(2)(i)(D)|without unreasonable delay, and in no case later than 24 hours after activation of the contingency plan.
propbav|NPRM|Proposed 45 CFR 164.308(b)(2)(ii)|Obtain written verification from the business associate at least once every 12 months that the business associate has deployed the technical safeguards
propoff|NPRM|Proposed 45 CFR 164.308(a)(9)(ii)(C)(2)|A workforce member's access must be terminated as soon as possible but no later than one hour after the employment of, or other arrangement with, a workforce member ends.
propir|NPRM|Proposed 45 CFR 164.308(a)(12)(ii)(B)(3)|Identify and remediate, to the extent practicable, the root cause(s) of security incidents that are suspected or known to the covered entity or business associate.
propsan|NPRM|Proposed 45 CFR 164.308(a)(6)(ii)(B)|Review written sanctions policies and procedures at least once every 12 months, and modify as reasonable and appropriate.
purl|FUT|Preamble, Reductions in Burden Resulting From Court Decision|vacated the attestation requirement introduced in the 2024 Privacy Rule at 45 CFR 164.509,
future15|FUT|Preamble, IV.A, Individual Right of Access|“as soon as practicable,” but no later than 15 calendar days after receipt of a request.
futureext|FUT|Preamble, IV.A, Individual Right of Access|retaining the existing possibility of one 30-calendar-day
futureapp|FUT|45 CFR 164.524(c)(3), as amended|to or through the individual's personal health application, if a copy is readily producible to or through such application.
futuredir|FUT|45 CFR 164.524(d)(1), as amended|in an electronic health record to a person designated by the individual.
futurefee|FUT|45 CFR 164.524(c)(4)(ii)(B), as amended|An individual accesses electronic protected health information maintained by or on behalf of the covered entity using an internet-based method, such as a personal health application.
futurever|FUT|45 CFR 164.514(h)(2)(v), as amended|A covered entity may not impose unreasonable verification measures on an individual that would impede the individual from exercising a right under this part.
futurecontact|FUT|45 CFR 164.520(b)(1)(vii), as amended|The notice must contain the name or title, telephone number, and email address for a designated person or office
futureack|FUT|Preamble, Final Rule, notice of privacy practices|removing the requirement at 45 CFR 164.520(c)(2)(ii) for a covered health care provider with a direct treatment relationship to an individual to obtain a written acknowledgment of receipt of the NPP.
futureba|FUT|45 CFR 164.502(a)(4)(ii), as amended|when specified in the written contract or other written arrangement with a business associate required by § 164.502(e)(2), to the individual or the individual's designee
futurebatr|FUT|45 CFR 164.532(e)(1)(ii), as amended|The contract or other arrangement is not renewed or modified from January 19, 2027, until July 19, 2027.
futurecare|FUT|45 CFR 164.506(c)(6), as amended|A covered entity may disclose an individual's protected health information to a social services agency, community-based organization, home and community based services provider, or similar third party that provides health or human services to
futuretrs|FUT|45 CFR 160.103, Business associate (4)(v), as amended|A provider of telecommunications relay services, as defined in 47 U.S.C. 225(a)(3), with respect to enabling communications through services regulated under 47 CFR part 64.
ftc|FTC|16 CFR 318.4(a)|shall be sent without unreasonable delay and in no case later than 60 calendar days after the discovery of a breach of security.
tefca|TEFCA|45 CFR 172.102, Participant|A U.S. Entity that has entered into the Participant/Subparticipant Terms of Participation in a legally binding contract with a QHIN
cms|CMS|II.A, Interaction With HIPAA Privacy, Security, and Administrative Transaction Rules|all data shared and received via the Provider Access API must be handled in a way that is consistent with all applicable laws and regulations.
aca|ACA|Preamble, discussion of 45 CFR 92.8(c)(2)-(3)|If a section 1557 covered entity maintains grievance records beyond three (3) calendar years, the covered entity may deidentify the information after the records retention period has elapsed.
"""


def load_citations():
    items = {}
    for line in CITATION_DATA.strip().splitlines():
        key, alias, section, quote = line.split("|", 3)
        # Runtime allowlist checking is repeated at serialization, not just load.
        sid = SOURCE.get(alias)
        quote = quote.replace(r"\n", "\n")
        if sid in ALLOWED and 8 <= len(quote.split()) <= 40:
            items[key] = {"source_id": sid, "section": section, "quote": quote}
    return items


CITATIONS = load_citations()


def cites(keys):
    return [
        CITATIONS[key] for key in dict.fromkeys(keys.split())
        if key in CITATIONS and CITATIONS[key]["source_id"] in ALLOWED
    ]


# P privacy, B BAA, S sanctions, U user ID, A audit, W workstation,
# N breach, I incident, D backup, C contingency, R records/access.
TYPES = {
    "P": ("HIPAA privacy policies and procedures",
          r"privacy (?:manual|polic(?:y|ies)|procedures|practices)|hipaa privacy|notice of privacy practices",
          r"privacy officer|minimum necessary|uses? and disclosures?|privacy complaints?"),
    "B": ("business associate agreement",
          r"business associate (?:agreement|contract|addendum|arrangement)|\bbaa\b|qualified service organization agreement",
          r"(?:business associate|\bvendor\b) (?:shall|agrees to|must)|written satisfactory assurances"),
    "S": ("workforce sanctions",
          r"sanctions? (?:polic(?:y|ies)|procedures?)|workforce sanctions?|disciplin(?:e|ary) (?:polic(?:y|ies)|actions?)",
          r"sanctions? (?:will|shall|must|are|may be)|disciplin(?:e|ary action) (?:for|against)|corrective discipline"),
    "U": ("user identification and authentication",
          r"user (?:identification|authentication|access)|(?:identity and )?access (?:control|management) polic|authentication polic|password polic",
          r"unique (?:user ?id|credentials?|accounts?|identifier)|multi.factor authentication|break.glass|shared (?:logins?|accounts?)"),
    "A": ("audit logging and review",
          r"audit (?:log(?:ging|s)?|trail|controls?|review)|information system activity review|security log(?:ging|s)",
          r"(?:review|monitor|retai[nm]|record)\w* (?:the )?(?:audit logs?|system activity|access logs?)"),
    "W": ("workstation and device use",
          r"workstation(?:s| (?:use|security|policy))?|device (?:use|and media|security|management)|acceptable use|bring your own device|\bbyod\b",
          r"removable media|media (?:re.use|sanitiz)|privacy screens?|portable devices?"),
    "N": ("breach notification",
          r"breach (?:notification|reporting|response|policy)|data breach|\bhitech\b",
          r"breach.{0,65}(?:affected individuals|secretary|attorney general|media)|unsecured phi|low probability of compromise"),
    "I": ("security incident response",
          r"(?:cyber(?:security)? |security )?incident (?:response|reporting|management|procedures|plan)|cybersecurity incident",
          r"containment|eradication|suspected incidents?|incident response team|cyber command"),
    "D": ("data backup",
          r"(?:data|ehr|system|electronic records?) backups?|backup(?:s| policy| plan| and recovery)?",
          r"(?:create|maintain|perform|verify|test|encrypted|offsite|offline|nightly|daily|weekly) (?:\w+ ){0,3}backups?|retrievable exact copies"),
    "C": ("contingency planning",
          r"contingency (?:plan|planning|policy)|disaster recovery|emergency mode|emergency (?:operations|preparedness)|continuity of operations|business continuity",
          r"(?:restore|recover) (?:lost data|critical systems)|downtime procedures?|recovery time objective|patient diversion"),
    "R": ("patient access and medical records retention/destruction",
          r"patient (?:right of )?access|(?:medical|health|clinical|patient) (?:records?|information) (?:access|retention|destruction|management|release)|record(?:s)? (?:retention|destruction)|release of (?:medical )?(?:records|information)|right of access",
          r"(?:copy|inspect|request|retain|destroy|purge)\w* (?:\w+ ){0,3}(?:medical|health|patient|clinical) records|designated record set|last (?:entry|treatment)"),
}

# requirement: scopes @ topic @ evidence groups (~ AND; | OR) @ citations
#              @ benchmark/action @ optional contradiction regex @ optional gate
# Gates test the document for a material practice or uncertain condition. A missing
# gated provision is a question, not an unconditional conclusion about applicability.
DATA = r"""
P@Permissible uses and disclosures@(permitted|required|authoriz|prohibit)~(use[sd]?|disclos)@privacy tpo casafe hospguard@Limit uses and disclosures to a valid legal basis. Reconcile HIPAA treatment, payment and operations permissions, recipients' relationships and purposes, CAH written-consent language, and Texas hospital exceptions; obtain counsel approval of the release matrix.@(?:may|will) (?:sell|disclose) (?:any|all) (?:patient|medical|health) (?:records|information) (?:to anyone|on request)
P@Minimum necessary and exceptions@minimum necessary~(role.based|need.to.know|classes of|job duties)~(routine|protocol)~(non.routine|case.by.case|individual basis)@min minx minr minfull t183role@Specify role and PHI categories, routine protocols, individual review for nonroutine disclosures and requests, and an entire-record justification where applicable; preserve the exceptions for treatment requests/disclosures, patient access, valid authorizations, HHS, and required-by-law or HIPAA-required uses/disclosures.
P@Privacy leadership and complaint contact@privacy (?:official|officer)~(complaint|privacy contact)~(designat|responsib|contact|appoint)@privrole privcontact@Designate and document both functions, including who receives complaints and provides notice information.
PN@Privacy and breach training@(train|orientat)~(all (?:workforce|staff)|workforce members|each employee)~(new|hire|onboard)~(material change|policy change|changed duties)~(document|record|track)@privtrain privnew privchange bradmin@Train the workforce on applicable privacy and breach procedures; document training for new workforce members and materially affected staff within a reasonable period.
PSN@Texas PHI training and signed proof@(train|orientat)~(?:state and federal|texas.{0,35}hipaa|hipaa.{0,35}texas|181\.101)~(sign|attest|certif)~(six|6) years|sixth anniversary@txtrain txtrainchg txtrainsign privtrain grtrain@Train employees on applicable state and federal PHI law, by 90 days from hire and within a reasonable period not beyond the first anniversary of an effective material legal change affecting duties. Obtain signed completion proof and retain it six years from signing; apply any longer applicable local schedule.
P@Privacy safeguards and incidental disclosures@administrative~physical~technical~(incidental|overhear|unintentional)@privsafe privincident hospguard t183cia@Implement reasonable safeguards across media, including limiting incidental disclosures from otherwise permitted activity.
PN@Complaints, disposition, and protected rights@complaint~(disposition|resolution|outcome)~(non.retaliat|no retaliation|prohibit\w*.{0,25}retaliat|not retaliat)~(no waiver|not require.{0,30}waiv|without waiv|may not.{0,30}waiv)@privcompl privretal privwaive bradmin@Provide a complaint process and document complaints and their disposition. Prohibit retaliation or conditioning services or benefits on waiver of rights.
PSNI@Mitigation of impermissible PHI handling@mitigat~(harm|effects)~(impermissible|unauthorized|violation|breach)@privmit response@Mitigate known harmful effects of an impermissible use or disclosure by the district or its business associate, to the extent practicable.
PN@Privacy policy maintenance and documentation@(written|electronic)~(polic|procedur)~(revis|updat|amend)~(change.{0,30}law|law.{0,30}change|regulatory change)@privpolicy priv6 grpol@Maintain written procedures and required writings, actions and designations; promptly document and implement changes required by law and coordinate changes to privacy practices with notice revisions.
PNRS@HIPAA privacy documentation retention@(?:6|six) years~(creation|created)~(last.{0,15}(?:effect|effective)|supersed)~(whichever is later|later of)@priv6 grpol@Retain required HIPAA privacy documentation for six years from creation or last effective date, whichever is later; this is not a medical-chart retention schedule.
PR@Notice of privacy practices: contents@notice of privacy practices|\bnpp\b~(treatment.{0,30}payment|tpo)~(accounting|amend)~(complaint|secretary)~(contact|telephone)~effective date@nppright npp nppuse nppdut@Use the prescribed prominent header and plain language. Describe uses with TPO examples, other permitted/required uses, authorization and revocation, individual rights and how to exercise them, privacy and breach duties, complaint routes and nonretaliation, contact and effective date; honor the operative notice.@@P
P@Notice distribution, acknowledgment, and revisions@notice|\bnpp\b~(first service|first visit|at registration|intake)~(post|website)~(good.faith|written acknowledgement|written acknowledgment)~(revis|material change)@nppack nppweb nppchange futureack@Provide and post the notice as applicable, make it available on request, meet electronic delivery and paper fallback rules, document good-faith acknowledgment efforts when applicable under current law, retain notice versions and applicable acknowledgment records, and promptly revise/distribute material changes.
PR@Texas consumer instructions on website and in facilities@(web ?site|online)~(facilit|on.site|physical location|lobby)~(request.{0,45}records|records.{0,45}request)~(licens|disciplinary authority)~complaint@txpost txpost2 nppright@Prominently post detailed records-request, licensing or disciplinary contact, and consumer complaint instructions both on the website and at each facility; a vendor-services exemption does not exempt a direct provider.
P@Authorization elements, conditions, and revocation@written authoriz|signed authoriz~(signature|signed)~expir~revok|revoc~(redisclos|re.disclos)~(purpose|recipient)~(copy.{0,30}authoriz|authoriz.{0,30}copy)@hpauth hpauth2 hpauth3 hprev hpcopy hospauth2 physcons@Define information, sender, recipient, purpose, expiration, signature/date and representative authority. State revocation, conditioning and redisclosure rules; use plain language, give the signed copy, retain it, and distinguish HIPAA compound/conditioning exceptions from Texas hospital and physician requirements.
PBR@Texas electronic disclosure and consent routing@(electronic|electronic disclosure)~(separate authoriz|each disclosure|per.disclosure)~(notice|post)~(exception|required by law|permitted by law|treatment.{0,20}payment)@txell txelb txelor txelx hospauth hospauth2 hospperm@Give electronic-disclosure notice and require separate authorization for each nonexempt disclosure. A documented oral authorization under Chapter 181 does not by itself satisfy an independently applicable written requirement; map covered-to-covered TPO/insurance and other statutory exceptions and the hospital's separate written form, default 180-day duration and revocation.
P@Psychotherapy notes and special authorizations@psychotherapy notes~(authoriz|except)@notes privacy mentalright@Treat separated psychotherapy notes as a distinct class; require authorization except for the specific federal exceptions, and check Texas mental-health access and disclosure law before making blanket denials.
P@Donations and fundraising@fundrais~(opt.out|elect not|unsubscribe)~(notice|each communication)@fund nppdut@If fundraising under the HIPAA permission, limit recipient and data categories, include the notice statement and a clear opt-out with each communication, honor opt-outs, and do not condition treatment or payment on the choice.@@fundrais
P@Marketing and mailing lists@marketing~(authoriz|written permission|electronic permission)~(toll.free|mailing list|envelope|face.to.face|nominal)@marketing marketpay txmark txmarkmail txmark45@Reconcile the two marketing definitions and exceptions; obtain applicable written/electronic permission, disclose third-party payment when required, and use Texas envelope, toll-free contact, mailing-list opt-out, and 45-day removal rules. Document limited oral permission only when independently permitted.@@market(?:ing|ed)|mailing list
P@Sale and remuneration@sale|sell|remunerat~(prohibit|not sell|authoriz|exception)@sale txsale@Prohibit unauthorized sale; distinguish actual statutory exceptions from transfers for value and have counsel verify both laws and the authorization's remuneration statement.@@sale of|sell.{0,30}(?:phi|health information)|remunerat
P@Directory and clergy disclosures@director(?:y|ies)~(opt.out|object|restrict|declin)~(clergy|religious)@directory hospclergy p2state@Explain the directory disclosures, give the chance to object or restrict, limit information and recipients, honor preferences and the Texas clergy rule, and document applicable emergency judgment and later opportunity to object.@@facility director|patient director|clergy
PC@Care involvement, notification, and disaster relief@(family|caregiver|disaster relief)~(directly relevant|limited|minimum necessary)~(best interest|professional judgment|object|patient preference)@family disaster@For family, care/payment, evacuation or disaster-relief disclosures use the relevant permission, limit information, honor known preferences and apply agreement, objection or professional judgment as appropriate.
PR@Representative authority and confidential communications@(personal representative|authorized representative|guardian)~(verify|verification|authority)~(alternative (?:means|address|location)|confidential communication)@rep repx verify confcomm confcomm2@Verify identity and relevant authority, account for minors and endangerment, and accommodate reasonable alternative communications without requiring a reason from the patient.
PR@Deceased patients' PHI and representatives@(deceased|decedent)~(?:50|fifty) years~(executor|administrator|personal representative)@deceased rep phys@Protect HIPAA PHI for 50 years after death, verify representative scope, and do not treat the federal privacy period as a destruction date or automatic public release rule.@@deceased|decedent
PR@Self-pay and other restrictions@restrict~paid in full|self.pay|out.of.pocket~health plan~payment|operations@restr restr2 p2restr@Allow restriction requests; honor the mandatory health-plan restriction for qualifying fully paid services for payment/operations when not required by law, and document restrictions and applicable emergency and termination rules.
PR@Subpoenas, required disclosures, and safety exceptions@(subpoena|court order|legal process)~(protective order|notice to.{0,25}(?:patient|individual)|counsel|legal review)~(scope|limited|minimum necessary|authority)@bylaw subpoena court law threatph hospauth p2order@Distinguish legal compulsion from permission. Verify requester and authority, scope to the lawful demand, apply HIPAA judicial and law-enforcement conditions, and escalate any state privilege or Part 2 issue.@(?:comply with|release.{0,50}(?:in response to|upon)) (?:any|all) subpoenas
P@Public health and mandatory reporting@(?:public health authority|health department|reportable disease)~(authorized|required|mandat|report)~(confidential|limit|minimum necessary)@pubhealth bylaw disease exposure gun p2ph@Route reports to authorized authorities; distinguish reporting from public release, apply confidentiality and limited-disclosure rules, and account for hospital exposure and immediate gunshot reporting where applicable. Do not infer missing reportable conditions or overdose deadlines.
P@Research, oversight, and other exception workflows@(irb|institutional review board|privacy board|health oversight)~(waiver|authoriz|approval|legal authority)~(document|minimum necessary|limit)@research researchprep inspect phys mental@For research document authorization or qualifying board waiver or other specific pathway (including preparatory/decedent conditions); for inspection and oversight verify statutory authority and scope. Check separate Texas and Part 2 limits.@@research|institutional review|oversight|inspection
PBA@De-identification and re-identification@de.identif~(safe harbor|expert determination|164\.514)~(actual knowledge|risk|identifiers|re.identif)@deid deid2 deid3 txdeid p2ph@Use documented expert determination or full safe-harbor removal plus no actual knowledge; protect any re-identification mechanism and obtain consent/authorization when required. Do not equate pseudonyms or a limited data set with de-identification.@@de.identif|re.identif|anonymiz
PB@Limited data sets and data use agreements@limited data set~data use agreement|\bdua\b~(no re.identif|not identify|not contact|prohibit.{0,50}contact)~(research|public health|operations)@lds ldsd min@Restrict purposes, recipients and uses in a data use agreement; require safeguards, reports and agent flow-down, bar identification/contact, and cure material violations or discontinue disclosure and report when required.@@limited data set|data use agreement
PBR@Hybrid or affiliated entity designation@designat~(health care component|affiliated covered)~(document|written)@hybrid hybrid2 priv6@Verify designation, common ownership/control where applicable, documented components and retention, and safeguards for cross-component PHI and personnel with dual roles. Provider status alone does not establish a hybrid entity.@@hybrid entit|affiliated covered entit
B@Written assurances, permitted purposes, and legal limits@(agree|shall|contract|memorandum)~(permitted uses?|authorized purposes?|use.{0,30}only|except as permitted)~(required by law|permitted.{0,30}required)@bawrite basecwrite bause balimit@Obtain written satisfactory assurances before handling PHI; specify permitted and required uses and disclosures and prohibit inconsistent uses or disclosures, including unrestricted vendor reuse.
B@Business associate safeguards and Security Rule@(safeguard|protect)~(security rule|subpart c|164\.3)@basec sec t183cia@Require appropriate PHI safeguards and applicable HIPAA Security Rule compliance for ePHI.
B@Subcontractor flow-down@subcontractor~(written|contract|agreement)~(same restrictions|same obligations|same conditions|flow.down|equivalent)~(security rule|subpart c|safeguard)@hia basub basubsec@Require downstream written assurances, same privacy restrictions and conditions, and applicable Security Rule terms; responsibility follows each contracting tier.
B@Report improper uses and security incidents@(report|notify)~(unauthorized|not permitted|not provided for|impermissible)~(security incident|attempted)~(breach|164\.410)@bareport baincident incident@Require reporting unpermitted uses/disclosures and known security incidents, including attempts, and breach notification under its separate clock.@(?:only (?:confirmed |successful )?breaches.{0,25}(?:report|notif)|(?:report|notif)\w* only (?:confirmed )?breaches|unsuccessful.{0,35}(?:need not|never).{0,15}report)
BN@BA breach reporting: content and follow-up@(?:business associate|\bba\b|vendor)~(?:notify|report|notice)~(identif|list|names).{0,50}(affected|individual|patient)~(promptly there|as.{0,25}(?:available|becomes available)|supplement)@ba60 bacontent bafollow spivendor@Require prompt notice without unreasonable delay and no later than 60 calendar days from actual or constructive discovery; include affected identities to the extent possible and provide available notice details promptly as they become available. Separately require immediate notice for Texas covered nonowner data.
B@Individual rights support by the business associate@(164\.524|access request|individual access|patient access)~(164\.526|amend)~(164\.528|accounting of disclosures)@baaccess baamend baaccount@Require the associate to make PHI available for access and amendment, incorporate amendments, and supply disclosure-accounting information. Set service levels that let the district meet shorter state clocks.
B@HHS access and delegated privacy obligations@(secretary|hhs|ocr)~(books|internal practices|records)~(availab|access|inspect|provi)@babooks badeleg oversightHHS@Make relevant practices, books and records available to the Secretary. If the associate performs a delegated district Privacy Rule obligation, require it to meet the applicable provisions when performing that obligation.
B@Termination, return, destruction, and residual copies@(terminat|expir)~(return|destroy)~(retain no|no copies|all copies)~(infeasib|not feasible|impractic)~(extend|continue|remain).{0,55}(protect|confidential|safeguard)@bareturn bafallback rmmin p2hold@At termination return or destroy PHI with no copies if feasible, subject to mandatory retention and holds. For infeasible return/destruction extend protections and limit uses/disclosures to the reason for infeasibility.@(?:retain|keep) (?:all |the )?(?:phi|patient data) indefinitely for (?:its|our|their) own
B@Material breach and termination authority@(material|breach)~(terminat|cure|remed)@baterm bacure@Reserve the district's right to terminate for a material violation; take reasonable steps to cure a known pattern or end it and terminate if feasible when cure fails, with analogous subcontractor escalation.
B@Other arrangements and vendor own administration@(satisfactory assurances|accomplish.{0,20}objectives|confidential assurances|confidentiality assurance|good faith)~(written|memorandum|contract|assurance)@bamou balegal baadmin badat@Use a governmental MOU or other law only if the parties and terms qualify, and document unsuccessful good-faith assurances in the statutory mandatory-service route. For permitted vendor administrative/legal disclosures require legal compulsion or confidentiality assurances and breach reporting.@@memorandum|governmental business associate|management and administration|data aggregation|mandatory service
BDR@Timely, usable export of local government records@(export|return|provide|deliver)~(timely|prompt|on demand|upon request)~(accessible|usable|useable|readable)@rmvendor graids baaccess@Require timely, accessible and usable delivery of electronic local records by service providers, including transition and continuity access, without a vendor veto.@(?:vendor|provider|associate) (?:may|can) withhold.{0,50}(?:records|data)
BCIN@No contractual veto of Texas cyber reports@(no|not|nothing).{0,50}(?:restrict|limit|prohibit|prevent).{0,60}(?:report|notif)|2063\.302.{0,40}(?:preserv|not restrict)@cyvoid cy48 cy10@Preserve direct Cyber Command reporting despite insurance, notification coordination, or confidentiality clauses; contract language circumventing Section 2063.302 is void.@(?:prior (?:written )?(?:approval|consent)|must obtain.{0,35}approval).{0,70}(?:cyber command|regulatory (?:notice|report))@B
PS@Privacy sanctions, exceptions, and documentation@(sanction|disciplin)~(privacy|breach)~(document|record)~(whistleblow|non.retaliat|protected report|164\.502\(j\))@privsan sandoc whistle privretal grdiscip@Apply and document appropriate workforce sanctions for violations of privacy or breach requirements. Exclude qualifying whistleblower, workforce crime-victim, and protected nonretaliation activities.@(?:disciplin|sanction)\w* (?:anyone|employees?|staff).{0,40}(?:for filing|for reporting to (?:ocr|hhs))
S@HIPAA security sanctions and local disciplinary files@(sanction|disciplin|termination)~(?:security polic|security violat|ephi|security rule)~(apply|impose|subject to|enforce|document|record)@secsan priv6 grdiscip@Apply appropriate workforce sanctions for failure to follow security policies. Keep case-closure/action-based disciplinary retention separate from HIPAA-required sanction or policy evidence and honor holds.
S@Employed physician independent judgment@(independent (?:medical|clinical) judgment|advocat.{0,30}patient)~(not.{0,30}disciplin|protect|non.retaliat|may not)~(complaint|chief medical officer|\bcmo\b)@advocate cmophys@Protect reasonable patient-care advocacy and independent judgment; route interference complaints to the CMO process and preserve medical-staff approval, due process, conflict management, and required board reporting.@@employed physician|medical staff|medical judgment|credentials|clinical privileges
UAWIDC@Security ownership, risk analysis, and periodic evaluation@(?:security (?:officer|official)|\bciso\b)~risk (?:analysis|assessment)~(risk management|remediat|mitigat)~(periodic|annual|regular).{0,45}(?:evaluat|review)|evaluat.{0,45}(?:periodic|annual|regular)@secrole risk riskm eval manage txaudit@Identify the security official and link the policy to documented ePHI-wide risk analysis, risk treatment, and technical/nontechnical evaluation periodically and after relevant environmental or operational changes.
UAWIDCS@Security documentation and maintenance@(written|document)~(periodic|regular|annual|review)~(environment|operational|change)~(responsible|implementer|available)@secwrite secactivity secavail secupdate grpol@Keep security policies and required activity records in writing, make them available to implementers, review and update after relevant changes, and document changes before applying the revised process as appropriate.
UAWIDCSB@Security documentation retention, not raw data@(6|six) years~(creation|created)~(last (?:was )?(?:in effect|effective)|supersed)~(later of|whichever is later)@sec6 grpol graudit@Keep HIPAA Security Rule documentation six years from creation or last effective date, whichever is later. Classify raw logs and local policy versions separately rather than equating every record with HIPAA documentation.
UAWDC@Addressable specifications are not optional@(addressable|risk.based)~(reasonable and appropriate|assess|risk assess)~(document|justif)~(alternative|equivalent|compensating)@addr alt alt2@For each addressable specification assess reasonableness, implement if appropriate, otherwise document why and implement an equivalent alternative if reasonable and appropriate.@addressable.{0,50}(?:is |are )?(?:entirely |simply )?optional|addressable.{0,50}(?:may be ignored|no documentation)
U@Individual IDs and shared accounts@unique|individual|distinct~(?:user ?id|identifi|logins?|accounts?|credentials?)~(?:assign|issue|track|trace|must|shall|require|each)@unique access investigateplaceholder@Assign traceable unique names or numbers for users, including emergency workflows. Do not permit untraceable routine shared accounts.@(?:(?:staff|nurses|users|employees|clinicians) (?:may|can|shall|will|must) share (?:a |one )?(?:single |common )?(?:login|account|credentials)|shared (?:login|accounts?|credentials) (?:is |are )?(?:permitted|allowed|required|used for all))
U@Person or entity authentication@authenticat|verify identity~(identity|credential|password|mfa|multi.factor|certificate)@auth access t183role@Verify the claimed person or entity before granting ePHI access. Use risk-appropriate methods and preserve individual attribution; the current cited HIPAA standard does not expressly prescribe universal MFA.
UP@Entitlement and minimum access@(only authorized|role.based|least privilege|need.to.know|approved access)~(ephi|ehr|protected health information|patient information)@access accessm min t183role@Limit access to granted users and programs consistent with the Privacy Rule; for Texas residents' non-open EHR data implement the employment-duty and TPO access constraint and separately route legally authorized patient/representative access.@(?:all|any) (?:staff|employees|users) (?:may|can|shall) access (?:all|any|every)
U@Workforce clearance, authorization and lifecycle@(clearance|approve|supervis|authoriz)~(provision|grant|establish|create)~(review|recertif)~(modif|role change|transfer)~(revok|deactivat|terminat|offboard)@supervise clearance offboard change accessm grusers@Authorize/supervise and clear workforce access as appropriate, document grants and changes, review rights, and terminate access when work ends or clearance calls for it; document addressable alternatives. The one-hour and linked 24-hour proposal is not current law.
UC@Emergency access to necessary ePHI@break.glass|emergency access|downtime access~(access|retriev|read)~(ephi|ehr|records|protected health information)@emaccess emode t183role@Establish and implement as needed an emergency procedure to obtain necessary ePHI, with appropriately authorized users and accountability.
UW@Automatic logoff and password management@auto.{0,12}(?:log.?off|log.?out|session terminat)|inactiv.{0,30}(?:log.?off|terminat|time.?out)~inactiv|idle~(password|credential)~(safeguard|protect|change|rotat)@logoff password addr@Assess addressable timed session termination and password creation, change and safeguarding; distinguish a screen lock from session termination and justify alternatives. No fixed inactivity interval is prescribed here.
UW@Electronic integrity and transmission safeguards@(transmission|in transit|electronic communications network)~(protect|encrypt|secure)~(integrity|unauthorized alter|tamper|hash)@trans transint transenc integrity hash encrypt t183cia@Guard against unauthorized ePHI access in transmission and improper alteration or destruction. Assess addressable authentication of data, transmission integrity and encryption, and encryption/decryption in the access-control environment.@@transmission|in transit|encrypt|integrity|hash
UAIW@Workforce security awareness and monitoring@(security awareness|security training|cybersecurity training)~(workforce|staff|management)~(malware|malicious software|security reminders|login|log.in|password)@secaw malware login password@Train the workforce including management. Assess periodic security reminders, malicious software prevention/detection/reporting, login monitoring/discrepancies, and password management.
A@Audit control mechanisms and regular activity review@(audit logs?|audit trails?|system logs?|access reports?)~(record|captur|log activity|generat)~(review|examin|monitor)~(regular|periodic|daily|weekly|monthly|quarterly|annual|schedule)@audit reviewlog login@Record and examine activity on systems containing or using ePHI, and schedule regular review of appropriate logs, access reports and incident tracking. Document responsibility, escalation and risk rationale; the excerpts prescribe no single current review interval.@(?:logs?|audit trails?) (?:are|will be) (?:never|not) reviewed|review.{0,30}only after (?:a |an )?(?:confirmed )?(?:breach|incident)
A@Local audit trail and security log retention@(?:audit requirements (?:are )?met|gr5800.01)~(?:administratively valuable|\bav\b|gr5825.01b|gr5825.16)~(hold|preserv|retent)@graudit grsec grmon sec6 grhold@Keep audit-trail records until audit requirements are met; classify account/login/password records separately and keep system security/activity records as administratively valuable where those series apply. Overlay required HIPAA documentation and holds; no fixed universal raw-log lifetime is established.
A@Certified health IT audit capabilities@(tamper|immutable|alteration detection)~(default|enabled)~(privilege change|status|encryption)~(audit report|sortable|sort)@auditit auditit2 auditit3 auditit4@If assessing certified technology, verify relevant auditable events, default enablement, restriction of disablement, tamper resistance/detection and time-bounded sortable reports; distinguish certification capabilities from the district's HIPAA logging duties.@@certified (?:health it|ehr|ehr technology)|cehrt|170\.315
WC@Facility access and physical controls@(facility access|physical access|secure areas?|restricted areas?)~(authoriz|restrict|badge|key)~(visitor|escort|validat)~(repair|maintenance records|modification)@fac facplan facvisitor facrepair grvisit grbadge@Limit physical access while allowing authorized entry, and assess documented facility security, visitor/role validation, software testing access and security-related maintenance records.
W@Workstation functions, manner, and surroundings@(approved|permitted|authorized|prohibit).{0,35}(?:work|function|use|tasks)|business purposes~(screen|position|location|surroundings|public areas?|physical)~(lock|restrict|authorized users|badge|control)@workuse worksec hospguard@Specify permitted functions, manner of use, and physical surroundings for each relevant workstation class. Restrict physical access to authorized users, including applicable mobile or remote work.
W@Device and media movement and accountability@(receipt|receiv|check.in)~(remov|transfer|check.out)~(movement|track|inventory|chain of custody)~(responsib|custodian|owner)@media track grdevice@Control incoming, outgoing and internal movement of ePHI hardware/media, including responsible-person movement records where reasonable and appropriate.
WR@Disposal and safe reuse of devices and media@(dispos|destr|sanitiz|wipe)~(re.use|repurpos|reassign)~(before|prior to|first)~(ephi|phi|patient data|electronic media)@dispose reuse spides grdisp rmmin@Sanitize ePHI before reuse and document lawful final disposition; distinguish sanitizing a device from authorization to destroy its official records. Apply the Texas SPI destruction rule when independently applicable.@(?:reuse|reassign|sell|donate).{0,35}without (?:sanitiz|eras|wip|remov)
WD@Retrievable exact copy before equipment movement@(exact|complete)~(retriev|restor)~(?:before|prior to).{0,30}(?:mov|relocat|transfer)@precopy addr backup@Assess and implement a retrievable exact copy before equipment moves when needed, or document the addressable decision and appropriate alternative.
WUR@Personal devices and preservation of official communications@(transfer|forward|preserv|archive)~(?:official business|public information|official records|government records)~(?:personal|privately owned|byod)@piadev piadev2 local successor@Preserve official business communications on personal devices under the statutory transfer or original-form preservation route, even when departing or remotely wiping devices. Do not equate confidential with disposable.@@personal (?:device|phone|computer|email)|privately owned|\bbyod\b|remote wipe
I@Identify, respond, mitigate, and document incidents@(attempt|suspect)~(identif|triage|detect|report)~(respond|contain|escalat)~(mitigat|harm)~(document|record|track)~(outcome|resolution|close)@incident response manage grsec@Identify and respond to attempted or successful, suspected or known incidents. Mitigate known harmful effects as practicable and document each incident and outcome; separately determine whether PHI breach and Texas cyber/SPI rules trigger notices.@(?:only successful|exclude(?:s|d)? (?:all )?(?:unsuccessful|attempted)|attempts? (?:are|is) not (?:a |security )?incident)
IN@HIPAA presumption and four compromise factors@(presum|presumption)~(?:low probability|low likelihood).{0,40}compromis|compromis.{0,35}(?:low probability|low likelihood)~(nature and extent|identifiers|re.identif)~(unauthorized person|recipient)~(acquired or viewed|actually (?:acquired|viewed)|accessed or viewed)~mitigat@brdef brpres brf1 brf2 brf3 brf4@Presume an impermissible acquisition, access, use or disclosure is a breach unless an exception applies or a documented assessment of all four factors shows low probability of compromise. Do not substitute a significant-harm test.@(?:notify|report)\w* only if.{0,50}(?:significant harm|financial harm|actual harm)|significant risk of (?:financial |reputational )?harm is required
N@HIPAA exceptions and unsecured data@(good faith|good.faith)~(scope of authority|scope of employment)~inadvertent~(unable to retain|could not retain|not.{0,25}able to retain)~(unusable|unreadable|indecipherable|hhs guidance)@brx1 brx2 brx3 unsecured spidef@Distinguish the three narrow HIPAA exclusions and HHS-defined secured data. The first two exclusions require no subsequent impermissible use/disclosure; Texas includes encrypted data if the accessor has the key.
N@Discovery and notice to every affected individual@(reasonable diligence|should have known|reasonably (?:should|would) have known)~(workforce|agent)~(each|all).{0,40}(?:individual|patient)|affected individuals@discover indall ind60@Start the HIPAA clock at actual or reasonably diligent discovery, including imputed workforce/agent knowledge except the person committing the breach, not investigation completion. Notify all affected or reasonably believed affected individuals without unreasonable delay.@(?:clock|period).{0,25}(?:starts?|begins?).{0,45}(?:investigation (?:is )?(?:complete|concluded)|final determination)
N@Individual notice content and plain language@plain language~(what happened|description|nature)~(date of discovery|discovery date)~(date of breach|breach date)~(types of|categories of)~(steps|protect themselves)~(investigat|mitigat)~(prevent|further breach)~(contact|toll.free)@brplain brcontent brsteps brcontact@Provide plain-language notice with known incident/discovery dates, types of unsecured PHI, steps individuals can take, investigation/mitigation/prevention, and at least one prescribed contact channel.
N@Individual notice delivery and substitutes@first.class mail~(agree|consent).{0,45}(?:email|electronic notice)|(?:email|electronic notice).{0,45}(?:agree|consent)~(deceased|next of kin|personal representative)~substitute~(?:10|ten)~(?:90|ninety) days~toll.free@brmail brdead brsubsmall brsubbig brsubphone brurgent@Use first-class mail or agreed, unwithdrawn electronic notice. Address known decedents and missing contact data: fewer than 10 use reasonable alternative notice; 10 or more use 90-day homepage posting or appropriate major media plus a toll-free number active at least 90 days. Urgent calls supplement direct notice.
N@HIPAA media and HHS distinct obligations@(prominent media|media outlets)~(?:more than|over|greater than|>) ?500~(residents|jurisdiction)~(hhs|secretary|\bocr\b)~(?:500 (?:or more|and above)|at least 500|>= ?500|≥ ?500)~(contemporan|simultaneous|at the same time|along with|concurrent)~(calendar year|year.end)~(?:log\b|logging|document)@brmedia brmedia60 brmediac hhsbig hhsnow hhssmall hhssmalllog@Notify prominent media serving the affected state/jurisdiction for more than 500 residents on the HIPAA clock, with individual-notice content. Notify HHS contemporaneously with individual notice for 500 or more individuals total; log smaller breaches and report within 60 days after the discovery year's end.
N@Law enforcement delays: federal and Texas@(law enforcement|criminal investigation)~(written|writing)~oral|verbal~(?:30|thirty) days~(identity|document)@bale balew spile@Apply and document the federal written specified period or oral maximum of 30 days unless timely converted to writing; independently follow Texas law enforcement delay and resume once notice will not compromise the investigation.
NI@Burden of proof and retention of breach evidence@(document|retain|record)~(risk assessment|low probability|exception|not a breach)~(proof|sent|notifications? made|delivery|copies of notices)@brproof priv6 grsec grhold@Preserve evidence of each required notice or basis for no breach, analyses, delays and outcomes, with federal documentation retention and applicable local classification and holds.
IN@Texas SPI trigger and individual notice@(spi|sensitive personal information|521\.053)~(unauthorized acquis|acquired by)~(key|decrypt)~(determin|without unreasonable delay)@spidef spiind lgspi cyspi ind60@Run an independent Texas computerized-SPI assessment, including compromised decryption keys and good-faith acquisition exception only where no unauthorized use/disclosure follows. Notify affected individuals without unreasonable delay within the distinct 60-day determination clock, subject to statutory exceptions.
INB@Texas nonowner notice to owner/license holder@(owner|license holder|district)~(immediate|without delay|as soon as discovered)~(discover|suspect|acqui)@spivendor lgspi ba60@For a qualifying breach of computerized SPI maintained but not owned, notify the owner or license holder immediately upon discovery if unauthorized acquisition is known or reasonably believed; a HIPAA outer limit is not this Texas clock.
IN@Texas Attorney General electronic report@(attorney general|\boag\b)~(?:250|two hundred fifty)~(texas residents|residents of this state)~(electronic|web|portal|online)~(?:30|thirty) (?:calendar )?days|30th day@spiag spiag2 lgspi cyspi@At 250 or more Texas residents, notify the AG electronically as soon as practicable and by day 30 after determination. Include circumstances, affected and notified resident counts, corrective and planned measures, and law-enforcement involvement.
N@Texas notice methods, substitute notice, and credit agencies@(last known address|electronic notice|e.sign|7001)~(substitute|statewide media|insufficient contact)~(?:10,?000|ten thousand)~(consumer reporting agenc|credit bureau)@spimethod spicra spile@Use permitted Texas direct or alternative notice (including timing-compliant policy route); substitute notice only on statutory grounds. Notify nationwide consumer reporting agencies without unreasonable delay when notifying more than 10,000 persons at one time.
INC@Texas Cyber Command initial and closure reports@(?:cyber command|2063\.302)~(?:48 hours|two days|2 days)~discover~(?:10|ten) business days|10th business day~(eradication|closure|recovery)~(root cause|analysis of.{0,10}cause)@cy48 cy10 cycause cyrule cyspi pialnotify@Notify Command including the chief within 48 hours of discovery for covered computerized data; route election incidents to the Secretary of State as specified. Notify Command of details and cause analysis by the tenth business day after eradication, closure and recovery; apply any Command rules and the utility exception if applicable.
D@Backup procedures and exact retrievable ePHI copies@backups?~(create|perform|maintain|take|run)~(exact cop|complete cop|full cop|bit.for.bit)~(retriev|restor|recover)@backup precopy t183cia@Create and maintain exact retrievable copies of ePHI. Document scope and recovery method; select and verify a cadence based on actual recovery needs. Do not confuse backup rotation with official records retention.@(?:ephi|ehr|patient (?:data|records)).{0,45}(?:not|never) backed up|backups? (?:are|is) (?:not|never) (?:retriev|restor)
BDCW@U.S. physical location of controlled EHRs, including copies@(?:united states|u\.s\.|us.only|domestic).{0,50}(?:territor|only|stor|host|data center)|(?:stor|host|data center).{0,50}(?:united states|u\.s\.|us.only|domestic)~(physical|data center|hosting location|region)~(backups?|replica|cloud|subcontractor|third.party|failover)@t183usa t183cloud t183date backup@Verify physical location of all covered EHR storage, including vendor and subcontractor cloud, replicas, backup and failover copies under district control. The storage duty applies from January 1, 2026, regardless of EHR creation date.@(?:may|can|will|shall|are) (?:be )?(?:stored|hosted|replicated|backed up|maintained).{0,50}(?:offshore|outside (?:the )?(?:u\.?s\.?|united states)|in (?:canada|europe|india|mexico|asia))|(?:offshore|foreign|international) (?:storage|hosting|data centers|backup) (?:is |are )?(?:allowed|permitted|used)
CDR@Protection and readability of essential electronic records@(?:essential records|vital records|permanent records|official records)~(hardware|software|readab|usab|accessib)~(migrat|convert|recopy|reformat|preserv)@essential rmessential rmmigrate grlong grsnapshot@Identify essential and permanent records; keep them accessible, with hardware/software, indexes and documentation, through migration and retention. For long-retention records plan disposition and regular recopying/reformatting as applicable; protect snapshots supporting official records.
C@Activation, restoration and emergency mode operations@(activat|invok|declare|trigger)~(?:restore|recover).{0,45}(?:lost|data|systems|backups)~(emergency mode|downtime|continuity)~(protect|secure|confidential|integrity)@cont restore emode backup emaccess@Establish and implement as needed separate data restoration and emergency-mode security procedures, decision authority and triggers, critical operations continuity, backups and emergency ePHI access.
C@Contingency testing/revision and criticality analysis@(test|exercis|drill)~(periodic|annual|regular|quarterly|monthly|schedule)~(revis|updat|corrective)~(criticality|prioriti|tier)~(applications?|systems?)~data@test critical addr ca eptest@Assess and document periodic testing and revision, and application/data criticality; test recovery and update plans. Keep HIPAA's addressable test specification distinct from CAH facility exercise requirements.
C@Emergency facility access and continuity plan retention@(facility access|physical access|emergency entry|access to.{0,20}(?:building|facility))~(authorized|access control|badge|key|security)~(restor|recover|emergency mode)@facdr addr grdr grpol sec6@Assess authorized facility entry to support disaster recovery and emergency mode. Keep recovery plans through supersession under GR5750-07 and longer where another applicable policy/documentation series requires.
C@CAH emergency communications and continuity@communication plan~(alternate|backup).{0,30}(?:communicat|method|contact)~(evacuat|transfer)~(continuity|share.{0,30}(?:records|documentation))~(two|2) years|biennial@caep2 caepdoc caeptransfer disaster@Maintain and update CAH communications at least every two years: contact rosters and alternate means, receiving providers and federal/state/local coordination, lawful evacuation/disaster disclosures, and occupancy/needs reporting. Cross-reference the facility's all-hazards preparedness plan.
C@CAH facility exercises and training@(?:twice|2 times|two times|semi.annual).{0,20}(?:per year|annual|yearly|year)|semi.annual~(full.scale|functional exercise)~(additional|second|tabletop|mock disaster)~(training|train)~(document|record)@caeptest caeptrain caep2@Conduct at least two facility exercises each year including the applicable full-scale/community or facility-based exercise and an additional exercise; document initial and biennial training, demonstrated knowledge and retraining on significant updates. Verify the actual-emergency exemption before relying on it.
CI@Texas emergency diversion summary and updates@diver[st]~(?:power outage|electrical outage|power failure)~(?:cyber.?attack|cyber incident)~(?:written summary|submit.{0,25}(?:hhsc|commission))~(?:30|thirty) days|30th day~confidential@t311div t31130 t311conf@For a Chapter 241 hospital with emergency department or regular emergency services, submit the written cyberattack/power-outage diversion summary to HHSC; resubmit within 30 days of adoption or approval of changes. The submitted summary is confidential.@@C|emergency department|diver[st]|emergency services
PR@Patient access: record-set scope and verification@designated record set|\bdrs\b~(?:inspect|examin)~(?:copy|copies)~(billing|payment records)~(verif|identit)@drs drsright verify txehrex ca rec@Provide inspection and copies of PHI maintained in designated record sets, including billing and decisions records held by or for the district; verify requester identity and authority. Apply defined exclusions, not blanket exclusion of all billing, archived, BA-held, or behavioral-health records.@(?:no access to|exclude all|never release) (?:billing records|archived records|business associate records|mental health records)@R|access requests?|patient rights
R@Access request form, delivery, and summaries@(requested format|form and format|format requested|agreed format)~(readily producible|if available|can produce)~(readable|electronic)~(summary|inspect|mail)@accessform accessel accesssum drsright part482a@Provide the requested form and format if readily producible; for electronically maintained PHI requested electronically, agree on a readable electronic alternative if needed. Arrange convenient access or mail where requested; substitute a summary only with advance agreement to the summary and fees.
R@Access denial, review, and partial access@(?:written denial|denial.{0,20}writ)~(?:basis|reason)~(?:review|appeal)~(?:licensed.{0,35}(?:professional|practitioner)|independent reviewer)~(?:partial|remaining|segregat|other information)~complaint@accdeny accdanger accreview accpartial accfind accdoc mentaldeny@Use defined reviewable/unreviewable grounds, plain-language written reasons with review and complaint routes, independent licensed review where required, partial access and referral to a known holder. Document designated record sets and responsible titles.
R@Third-party patient direction and present-law Ciox issue@(designee|designat.{0,20}(?:person|recipient)|third.party directive)~(signed|signature)~(written|in writing)~(where to send|destination|address)@accessdes futuredir futureba@Distinguish a patient's own request, signed patient direction to a designee, and a third party acting on its own authorization. Have counsel reconcile Ciox with the legacy eCFR words and the 2027 amendments; do not treat third-party fees as identical in every case.
R@Copy fees and separate Texas limits@(?:cost.based|actual cost|no charge|without charge|free)~(copy|copies|inspect|access)@accessfee accesslabor hospfee hospfee2 priv161@For HIPAA individual access, charge at most reasonable costs for allowed copying labor, supplies, requested postage and agreed summary; no search/retrieval fee or inspection fee. Texas hospital caps are not permission to exceed HIPAA or applicable no-fee rules.@(?:charge|assess|collect).{0,32}(?:search fee|retrieval fee|processing fee|inspection fee).{0,45}(?:all|every|hipaa|patient)
R@Disability benefits records without charge@(disability|benefits appeal)~(no (?:fee|charge)|free|without charge|waiv)~(application|appeal)~(confirmation|confirm|agency statement)@priv161 priv161c priv161d accessfee@Provide qualifying disability/benefits records free to the patient, former patient, or authorized requester with agency confirmation, within 30 days; distinguish agency requests and the specified veterans' repeat-copy exception.
R@Immediate access for authorized parents, conservators and guardians@(parent|guardian|managing conservator)~(?:immediately|immediate access|real.time)~(court order|restricted|state or federal law|exceptions?)@txminor rep p2minor p2minor2@Configure each covered EHR system to provide immediate eligible parent, managing-conservator or guardian access unless restricted by law or court order. Check minor consent, representative limits, Part 2 and endangerment instead of using a blanket proxy release.@(?:parents?|guardians?) (?:always|automatically) (?:receive|have|get) (?:full|unrestricted|complete) access|(?:no|never allow) .{0,20}parental access
PR@Mental-health confidentiality, access and denial safeguards@mental health|behavioral health~(confidential|privileg)~(signed|dated|written denial)~(review|redetermin|reconsider|another professional)@mental mentalright mentaldeny mentalre mental15 accdanger accreview mentalfac@Apply Chapter 611 confidentiality, 15-day written-request handling, signed/dated partial denial with reason and duration, reevaluation and treating-professional route; reconcile denial grounds with HIPAA and permit accessible portions. Apply Chapter 576 only to qualifying facilities.@@mental health|behavioral health|psychiatr|psychotherapy
PR@Physician records, consent and release@(?:physician|treating provider)~(consent|authoriz)~(written|signed)~(reason|purpose)~(recipient|person to whom)@phys physcons phys15 access30@Apply Chapter 159 privilege and signed written consent specifying records, purpose and recipient, withdrawal controls and qualifying release exceptions. Route physician requests in 15 business days, with signed dated reasons and chart copy if denied.@@R|physician records
R@Sensitive pathology, radiology and genetic results@(?:sensitive test results|malignanc|genetic marker)~(?:third day|3rd day|three days|3 days)~(finalized|finalisation|finalization)@phystest phystest2 phystest3 block txehr@Scope the electronic delay to the defined sensitive results and consented channels, not all lab results. Route conflicts with information blocking, HIPAA or Texas access clocks to counsel; statutory nonliability language is not blanket immunity.@@test results|pathology|radiology|genetic marker|portal
PR@Amendment decisions, linkage and disagreement@amend~(append|link)~(written denial|written statement)~disagree~(notify|inform)@amend amendlink amenddis medicalentry@Allow requests, act within 60 days or one documented qualifying extension up to 30 days, link accepted amendments and notify relevant persons. Provide plain-language denials, disagreement and rebuttal, and link materials for future disclosures.
PAR@Accounting of disclosures@accounting of disclosures~(?:6|six) years~(business associates|recipients|address)~(first.{0,30}(?:free|without charge)|(?:free|without charge).{0,30}first)@account6 account60 accountba accountfee@Give required written accounting for the prior six years or requested shorter period, including BA disclosures and required fields, subject to exceptions and limited official delay. Act within 60 days with one qualifying 30-day extension, first accounting free per 12 months, and retain supporting documentation.
R@CAH clinical records system and security@(designated.{0,35}(?:staff|professional)|records custodian|health information management)~(accessible|retriev)~(accurate|complete|legible)~(loss|destruction|confidential)~(release|removal)@carec carole cacontent casafe cawritten caconsent hospguard@Assign professional responsibility and maintain organized, accurate, accessible records with required content and dated signatures. Protect against loss, destruction and unauthorized use; document use, removal, release and consent requirements.
R@Hospital retention: adult and minor clocks@(?:10|ten) years~last (?:treatment|treated|service)~(?:21st birthday|age (?:21|twenty.one)|(?:21|twenty.one) years old)~(?:whichever|later of).{0,20}later|later of@hosp10 hosp20 hr10 ca6@Apply all clocks: Texas hospital statute ten years from last treatment and, for minors, age 20 if later; Local Schedule HR requires age 21 if later than ten years from last service. CAH also measures six years from last entry and preserves records needed in pending proceedings.
R@Rural health clinic retention and payer overlays@(?:rural health clinic|\brhc\b)~(?:7|seven) years~last entry~(?:medicaid|freestanding|hospital.based)@hrrhc hrmedf hrmedh phys7 physminor rmmin@Verify record series and clinic certification: Schedule HR lists certified RHC records at seven years from last entry, and Medicaid RHC provider records at six years freestanding or ten years hospital-based. Apply physician and other longer applicable minima; do not assume a clinic model from ownership.
R@Forensic examinations and disposal notice@(?:forensic|sexual assault exam)~(?:20|twenty) years|20th anniversary~(?:creation|created)~(?:written notice|disposal notice|notice of.{0,18}dispos)@forensic hospnotice hosp10 hosphold@Retain qualifying forensic exam records for at least 20 years from creation and longer if another rule or hold controls. Give patients or representatives written hospital disposal notice by treatment or as soon as reasonably practicable after emergency treatment.
R@Permanent patient index and hospital subsidiary record series@(?:patient.{0,25}index|index.{0,25}patient|hr4800.02)~permanent|indefinite~(?:hr4800|lab.{0,30}record|registers|transfer memorand)@hrindex hrlab hrblood hrpath hrrad hrtests hrtrans hrlog hrtumor@Keep the patient index permanently. Separate hospital chart components from standalone lab, imaging, therapy, transfer, and registry series; apply their specific periods rather than adopting a single chart period. Verify blood bank, EEG/EKG and CLIA subseries with records staff.@(?:purge|delete|destroy).{0,35}(?:master patient index|patient master index)|(?:master patient index|patient index).{0,30}(?:purged|deleted|destroyed) after
BR@Records management authority, schedule, and holds@(records management officer|\brmo\b)~(records control schedule|tslac|local schedule)~(legal hold|litigation hold|preservation hold|suspend.{0,30}destruction)~(audit|public information request|administrative review)@rmp rmo rmofiling rpmfiling rmschedule rmmin grhold hrhold hosphold@Use the board-established records program, designation in minutes, required filings and schedule certification. Apply all minima and suspend destruction through final resolution of litigation, claims, negotiations, audits, PIA requests and other applicable actions, and until retention also expires.
RW@Lawful disposition and permanent disposition records@(destruction log|disposition log|destruction register|disposition records)~permanent~(?:approv|authoriz|schedule)~(?:hold|litigation|suspend)@grdisp hrhold hrlong rmmigrate piaoffense@Authorize disposition under the records program and schedules, preserve required electronic access or an authorized surrogate, apply the longest minimum to inseparable records, check holds, and keep disposition records permanently where GR1000-40b applies.
PR@Public information vs patient access@(public information act|\bpia\b|open records|chapter 552)~(?:not public|withhold|confidential|redact)~(?:phi|health information|patient records)~(?:patient access|special right|authorized representative|individual access)@txphi txphi2 piaright piapriv drsright piadisclose@Exclude governmental PHI including information showing receipt of care from public release. Route individual/representative access separately, and review segregable public material instead of treating all district records as PHI.@(?:release|publish|provide).{0,30}(?:all patient records|patient names|unredacted phi).{0,40}(?:public|open records|\bpia\b)
BAICNS@Public contracts, audit materials, security logs and reporting@(?:public information|open records|\bpia\b|552\.139)~(?:confidential|redact|withhold|exempt)~(?:security log|audit|contract|incident)@piacat piacat2 pialog piawork pialnotify cyvoid@Classify before disclosure: contracts involving public funds and completed audits have public-information rules, qualified working papers may be excepted, and qualifying security logs and assessments are protected. Neither a confidentiality label nor an exception cancels breach reporting.@@open records|public information|\bpia\b|public disclos|552\.139
PRI@Medical committee, compliance reports, and closed meetings@(?:peer review|medical committee|compliance officer)~(confidential|closed|privileg)~(regular course|ordinary course|separate|business records)@peer161 peer161f peer161b peerocc oma omasec@Protect qualifying peer-review/medical-committee records and proper-function compliance reports, not ordinary-course records merely submitted to a committee. Use applicable Open Meetings procedures for qualifying deliberation and separate nonpublic material from public board records.@@peer review|medical committee|closed (?:meeting|session)|executive session|board (?:briefing|meeting)
SAR@Personnel safety exception and duty to ask AG@(?:552\.150|employee safety|officer safety)~(?:written application|appl(?:y|ies) in writing)~(?:attorney general|ag decision)@piasafety piasafety2 piacat2@For a Section 552.150 claim, obtain the written description and individualized safety facts, and submit the application with the request for an AG decision where required. Do not make a categorical personnel-file exemption.@@552\.150|employee safety|officer safety
R@Request files, release files, and board records@(?:gr1000.34|pia request|public information request)~(?:fulfilled|withdrawn)~(?:exempt|withheld)~(?:1 year|one year)~(?:2 years|two years)@grpia1 grpia2 grrelease grminutes grclosed@Retain nonexempt/withdrawn PIA request files one year after fulfillment/withdrawal and exempted files two years after notification; classify other release records and board minutes/closed certified agendas separately, with holds and longer applicable minima.@@public information request|open records request|minutes|closed (?:meeting|session)|gr1000
PR@Part 2 notice and complaints@(?:part 2|sud).{0,45}(?:notice|npp)|(?:notice|npp).{0,45}(?:part 2|sud)~(?:first service|admission|intake)~(complaint|non.retaliat)~(consent|proceedings)@p2scope p2npp p2nppfirst p2compl npp2 npp2order@If operating a Part 2 program give the plain-language patient notice at first service, with admission confidentiality information, emergency/capacity exceptions, rights, consent and proceeding restrictions, contacts, posting and revision requirements. A HIPAA covered recipient also needs applicable Part 2 NPP content.@@part2
PB@Part 2 consent, redisclosure and accompaniment@(?:written consent|tpo consent)~(?:revo|expir)~(?:copy of (?:the )?consent|scope of (?:the )?consent)~(?:redisclos|unauthorized use or disclosure)@p2consent p2tpo p2red p2notice p2copy p2notes@Use Part 2-compliant written consent with required names, scope, purposes, expiration, signatures/dates and disclosures about revocation and refusal. A single TPO consent is permissible; attach required statement plus consent copy or clear scope for consent-based disclosure. Apply special SUD counseling-note rules.@@part2
PBR@Part 2 legal proceedings and requests@(?:part 2|sud).{0,90}(?:subpoena|court order|proceedings?)|(?:subpoena|court order|proceedings?).{0,90}(?:part 2|sud)~(?:specific|separate).{0,25}(?:written )?consent~(?:authorizing|part 2).{0,25}(?:court )?order@p2proceed p2red p2order p2compel p2state npp2order@Bar uses in proceedings against the patient absent applicable separate consent or a qualifying Part 2 order. A subpoena alone does not authorize, and an authorizing order alone does not compel. Apply confidential communication and notice/hearing limits and avoid confirming Part 2 patient presence.@@part2
BWDR@Part 2 safeguards and qualified service arrangements@(?:part 2|sud|qsoa?)~(confidential|safeguard|secure)~(written|agreement|procedure)@p2safe p2paper p2destroy p2pdestroy p2qso p2qso2 basec@If a program or qualifying lawful holder, address paper transfer/storage, electronic handling/access, rendering identifying data unretrievable, and HIPAA-standard de-identification. Confirm QSO roles and written obligations, including resisting incompatible disclosure; a generic BAA is not proof that they are addressed.@@part2
IN@Part 2 breach notification overlay@(?:part 2|sud)~(?:unsecured records|breach notification|subpart d|164\.4)@p2br brpres ind60 cy48@Apply HIPAA-style breach procedures to unsecured Part 2 records of a Part 2 program. Distinguish the program from a mere lawful holder and preserve independent HIPAA, contractual and Texas duties.@@part2
PC@Part 2 limited emergency, public health, research, and audit disclosures@bona fide|medical emergency~(document|written)~(de.identif|public health authority)@p2em p2emdoc p2ph p2research p2audit p2state@Limit emergency disclosures to authorized medical personnel, with immediate documentation of parties, time and nature. Use qualifying de-identified public-health disclosures and separate documented research/audit pathways; HIPAA permission does not erase Part 2 restrictions.@@part2
R@Part 2 patient access and record disposition@(?:part 2|sud)~(?:own records|patient access|inspect)~(?:retention|discontinu|acquir)@p2access p2close p2hold p2closekey ca6 hr10@Do not require Part 2 consent for a patient to inspect their own records. If a program is discontinued/acquired, reconcile consented transfer or required retention with de-identification/destruction, sealed labeled custody, encryption and key controls, sanitization of prior media within one year, and final disposition.@@part2
PRB@ADT event notifications and preferences@(?:admission|registration)~(?:discharge|transfer)~(?:patient name|practitioner name|sending institution)~(?:preference|opt.out|privacy choice)@caadt caadt2 txelb p2red@For a CAH with the specified conforming system verify operational notifications, required data, registration/admission and discharge/transfer timing, reasonable recipient effort and privacy preferences, subject to applicable Texas and federal privacy law.@@adt|event notif|admission.{0,35}(?:discharge|transfer).{0,35}notif|170\.205
PRW@EHR content restrictions and amendments@(?:credit score|voter registration)~(?:prohibit|not (?:collect|store|share)|exclude|never)~(?:metabolic|diet)~(?:birth sex|biological sex)~(?:clerical|development disorder)@metabolic noehr sexfield sexamend sexamend2 medicalentry@Support recording inter-entity metabolic/diet communications for chronic treatment; exclude credit-score/voter-registration information from EHRs. Distinguish mandated separate fields, limited recorded-sex amendment, and the agencies' role in enforcing field/tool requirements. Preserve original text and correction provenance where applicable.@@ehr configuration|data fields|credit score|voter registration|metabolic|biological sex|chart amendment
PBRUWAI@Clinical AI: clinician review, scope and disclosure@(?:practitioner|clinician|physician).{0,40}review|human review~(?:all (?:ai.generated )?records|ai.created records|every.{0,25}(?:record|note))~(?:licen|scope of practice)~(?:disclos|inform|notice).{0,35}patient|patient.{0,35}(?:notice|consent)@diag diag2 medicalentry sexalgo@If using diagnostic AI, stay within licensure and applicable law, have the practitioner review all AI-created records to TMB standards, and disclose use to patients. Verify EHR treatment decision tools account for the recorded field under Section 183.007. Do not assume vendor output substitutes for judgment.@(?:ai|algorithm).{0,25}(?:may|will) (?:diagnose|make treatment decisions).{0,40}without (?:human|clinician|physician|practitioner) review@ai
PBRUWAI@Public-facing or consequential AI notice@(?:standardized notice|dir.{0,25}notice)|(?:patient consent form|treatment consent)~(?:ai|artificial intelligence)~(?:website|application|public computer|treatment)@tspecial ainotice ainotice2 traiga diag2@Determine whether AI is public-facing or controlling a consequential decision; use the standardized notice on related public systems where required. For qualifying health care services, a generalized AI statement in patient consent forms is a Section 2054.711 route, not a blanket waiver of Chapter 183 practitioner disclosure.@@ai
PR@Telehealth confidentiality and consent records@(?:telehealth|telemedicine)~(?:confidential|privacy|secure)~(?:consent|document|record)@tele phys txell@Maintain clinical confidentiality across telehealth services and verify applicable consent documentation, formats and retention rules. Do not infer a concrete agency consent format from the statutory delegation.@@telehealth|telemedicine
PRC@Surrogate decisions and representations@(?:surrogate|incapacitat)~(?:diligent|document|record)~(?:authority|priority|capacity)@surrogate rep hospauth p2minor@Document incapacity, proposed treatment and diligent surrogate contact when the Texas treatment-consent statute applies. Verify legal priority and distinguish treatment consent from authority to access or disclose PHI.@@surrogate|incapacit|decision.making capacity
"""

# Use short standalone spans where citation data contain table cells or a source
# line break. Citation keys are independent of the evidence patterns.
# The following selected capsules are intended only for numeric review.
# scopes @ topic @ context regex @ kind @ bound @ citation keys @ benchmark
# kind = max_day, max_business, max_hour, min_year, max_year, min_month,
#        at_least, more_than, exact_day, min_day
NUMERIC = r"""
PSN@Texas new-hire PHI training deadline@(?:train|orientat).{0,100}(?:hire|onboard|new employee)|(?:hire|onboard|new employee).{0,100}(?:train|orientat)@max_day@90@txtrain privnew@Texas completion is due no later than day 90 after hire, and HIPAA independently uses a reasonable period for new workforce members.
PSN@Texas training evidence retention@(?:training (?:records?|attestations?|acknowledg|certificat)|signed (?:statement|training proof)).{0,35}|(?:retain|keep).{0,60}(?:training attest|signed statement)@min_year@6@txtrainsign priv6 grtrain@Keep signed Texas training verification at least six years from signing; compare other record series and clocks.
S@HIPAA sanctions evidence retention@(?:sanctions? (?:records?|documentation)|documentation of (?:hipaa |privacy )?sanctions?)@min_year@6@sandoc priv6 grdiscip@For required Privacy Rule sanctions evidence, six years from the later of creation or last effective date; a shorter ordinary personnel series does not supersede it.
UAWIDCSB@Required security documentation minimum period@(?:hipaa|security|compliance).{0,20}(?:documentation|policy versions|polic(?:y|ies))|(?:documented|written) security polic@min_year@6@sec6 grpol@Six years from creation or last effective date, whichever is later, for required HIPAA Security Rule documentation.
PNR@Required privacy documentation minimum period@(?:hipaa|privacy|breach).{0,20}(?:documentation|policy versions|polic(?:y|ies)|notice records)|breach (?:logs?|notice evidence)@min_year@6@priv6 brproof grpol@Six years from the later of creation or last effective date for required privacy or breach documentation.
N@HIPAA affected-individual notice deadline@(?:(?:notify|notice|notification|inform|letter).{0,95}(?:affected individuals?|affected patients?|individuals?|patients?)|(?:individual|patient) (?:notification|notice|letters?)|(?:individuals?|patients?).{0,65}(?:notif|receiv.{0,10}notice))@max_day@60@ind60 discover spiind@Notify affected individuals without unreasonable delay and within 60 calendar days of HIPAA discovery; evaluate the separate Texas determination clock.
N@HIPAA media deadline@(?:media (?:notice|notification|outlets)|notify.{0,45}media|media.{0,45}(?:notif|report))@max_day@60@brmedia60 brmedia@No unreasonable delay and no later than 60 calendar days after HIPAA discovery, subject to the law enforcement delay.
N@HIPAA media threshold@(?:media|press)@more_than@500@brmedia hhsbig@The media obligation starts above 500 residents of a state or jurisdiction; the HHS trigger is instead at least 500 affected individuals.
N@HIPAA large-breach HHS threshold@(?:\bhhs\b|secretary|federal (?:report|notification)|\bocr\b)@at_least@500@hhsbig hhsnow brmedia@For 500 or more affected individuals notify HHS at the same time as individual notice; do not use the media residency test.
N@HIPAA small-breach annual report deadline@(?:calendar year|year.end|end of (?:the )?year|annual (?:report|submission)).{0,95}(?:\bhhs\b|secretary|\bocr\b)|(?:\bhhs\b|secretary|\bocr\b).{0,100}(?:calendar year|year.end|end of (?:the )?year|annual)@max_day@60@hhssmall hhssmalllog@For fewer than 500 affected individuals, log and report within 60 days after the end of the calendar year of discovery.
N@HIPAA substitute notice and toll-free coverage@(?:substitute notice|toll.free.{0,20}(?:phone|number|line)|home ?page.{0,25}post|post.{0,30}home ?page)@min_day@90@brsubbig brsubphone@For 10 or more individuals with insufficient or stale contact information, the homepage option lasts 90 days and the toll-free number at least 90 days; major media is an alternative to homepage posting.
BN@HIPAA business associate PHI breach outer deadline@(?:business associate|\bba\b|vendor).{0,100}(?:breach.{0,60}(?:notify|notice|report)|(?:report|notify|notifi).{0,65}breach)|(?:business associate|vendor) breach (?:notice|notification|reporting)@max_day@60@ba60 bacontent spivendor@Unsecured PHI breach notice to the covered entity is due without unreasonable delay, no later than 60 calendar days after discovery; the independent Texas SPI rule can require immediate notice.
N@HIPAA oral law enforcement delay limit@(?:oral|verbal).{0,75}(?:law enforcement|delay|statement)|law enforcement.{0,75}(?:oral|verbal)@max_day@30@bale balew spile@An oral qualifying request permits up to 30 days from the statement unless a written statement meeting the rule is provided during that time.
IN@Texas breach notice to individuals deadline@(?:texas|521\.053|spi|sensitive personal information).{0,95}(?:individual|consumer|affected patient)|(?:individual|consumer|affected patient).{0,95}(?:texas|521\.053|spi|sensitive personal information)@max_day@60@spiind lgspi ind60@Apply day 60 after determination, without unreasonable delay, subject to statutory exceptions; do not use this later trigger for HIPAA.
IN@Texas Attorney General deadline@(?:attorney general|\boag\b|\bag portal\b)@max_day@30@spiag lgspi@Report as soon as practicable, within 30 days after determination of a qualifying breach; do not wait for HIPAA notifications.
IN@Texas Attorney General threshold@(?:attorney general|\boag\b|\bag portal\b)@at_least@250@spiag lgspi@The electronic AG report threshold is at least 250 Texas residents.
N@Nationwide consumer reporting agency threshold@(?:consumer reporting agenc|credit bureaus?)@more_than@10000@spicra@The threshold is more than 10,000 persons to be notified at one time; then give agency notice without unreasonable delay.
ICN@Texas Cyber Command discovery clock@(?:cyber command|2063\.302).{0,115}discover|discover.{0,115}(?:cyber command|2063\.302)@max_hour@48@cy48 cyspi@Notify Command including the chief within 48 hours after discovering a qualifying cybersecurity incident; route election data as specified.
ICN@Texas Cyber Command closure clock@(?:cyber command|2063\.302).{0,115}(?:eradication|closure|recovery)|(?:eradication|closure|recovery).{0,115}(?:cyber command|2063\.302)@max_business@10@cy10 cycause@Report details and cause analysis within ten business days after eradication, closure and recovery.
CI@Texas diversion summary update deadline@(?:diver[st]|emergency operations).{0,95}(?:summary|hhsc|commission)|(?:summary|hhsc|commission).{0,95}(?:diver[st]|emergency operations)@max_day@30@t31130 t311div@Updated qualifying diversion summary is due within 30 days after plan changes are adopted or approved.
RP@HIPAA access request outer deadline@(?:access request|records? requests?|request.{0,38}(?:copy|copies|access|medical records)|(?:provide|release|supply|deliver).{0,45}(?:medical|patient|health) records)@max_day@30@access30 accessext txehr hosp15@HIPAA requires action within 30 days of receipt, except one qualifying written extension. Apply separate tighter state routes and distinguish access from amendment or accounting.
R@Single HIPAA access extension length@(?:extend|extensions?).{0,45}(?:access|patient|request)|(?:access|records? request).{0,65}(?:extend|extension)@max_day@30@accessext accessone@One extension of at most 30 days is allowed if timely written reasons and a completion date are provided; it does not extend distinct state clocks.
RP@Texas written electronic health record request deadline@(?:electronic health record|\behr\b|electronic (?:record|cop)|181\.102).{0,100}(?:request|provid|deliver|access)|(?:request|provide|deliver|access).{0,100}(?:electronic health record|\behr\b|electronic (?:record|cop)|181\.102)@max_business@15@txehr txehrform access30@When the EHR can fulfill a written request for the person's own electronic record, provide it by 15 business days from receipt, electronically unless the person agrees otherwise, subject to applicable access exceptions.
R@Texas hospital examination/copy turnaround@(?:hospital|241\.154).{0,85}(?:copy|copies|access|records? request)|(?:copy|examin|records? request).{0,85}(?:hospital|241\.154)@max_day@15@hosp15 hosppay access30@Route qualifying hospital nonpayment-information requests under Section 241.154 as promptly as circumstances require and by day 15 after the request and legally authorized payment are received; do not import state fees into HIPAA.
R@Texas mental-health turnaround@(?:mental health|behavioral health|611\.008).{0,85}(?:copy|copies|access|request|records)|(?:request|access).{0,85}(?:mental health|611\.008)@max_day@15@mental15 mentalright access30@A qualifying written mental-health request under Section 611.008 is due by day 15 from receipt, and promptly as circumstances require.
R@Texas physician records turnaround@(?:physician|159\.006).{0,70}(?:request|copies|release|access)|(?:request|copies|release|access).{0,70}(?:physician|159\.006)@max_business@15@phys15 access30@Physician requests under Section 159.006(d) are due by the 15th business day after receipt of the written consent or request as applicable.
R@Texas disability-benefit record turnaround@(?:disability|161\.202|benefits appeal).{0,100}(?:request|records?|provide)|(?:request|records?|provide).{0,100}(?:disability|161\.202|benefits appeal)@max_day@30@priv161d priv161@Provide qualifying records by day 30 after receipt; apply the separate no-fee rule and any shorter applicable deadline.
PR@HIPAA amendment response time@(?:amendment (?:request|decision)|request.{0,35}amend|act on.{0,35}amend)@max_day@60@amend amendext@Act on amendments within 60 days from receipt, except one qualifying written extension of up to 30 days.
PAR@HIPAA accounting response time@(?:accounting.{0,38}(?:request|provid|deliver| respond|within)|(?:request|provid|deliver|respond).{0,38}accounting)@max_day@60@account60 accountext@Act on accounting requests within 60 days of receipt, with one qualifying extension up to 30 days.
R@Texas hospital chart minimum@(?:hospital (?:medical |clinical |patient )?records|medical records|patient (?:charts|records)|hr4800.04)@min_year@10@hosp10 hosp20 hr10 ca6@Hospital chart disposition requires at least ten years since last treatment/service, the separate minor age-21 schedule rule when later, six years from CAH last entry, and applicable holds.
R@CAH clinical records last-entry minimum@(?:cah|critical access|485\.638).{0,60}(?:retai|retention|clinical record)|(?:retai|retention|clinical record).{0,60}(?:cah|485\.638)@min_year@6@ca6 hosp10 hr10@Retain CAH records six years from last entry, longer if state law or a pending proceeding requires. This is not the general hospital five-year baseline.
R@Forensic medical record minimum@(?:forensic (?:medical |exam)|sexual assault (?:exam|record)|241\.1031)@min_year@20@forensic hrhold@Qualifying sexual assault forensic examination records: at least 20 years from record creation, subject to longer applicable requirements or holds.
R@Certified RHC last-entry minimum@(?:rural health (?:care )?clinic|\brhc\b|hr4775.45).{0,90}(?:last entry|patient records?|medical records?)|(?:last entry|patient records?|medical records?).{0,90}(?:rural health (?:care )?clinic|\brhc\b|hr4775.45)@min_year@7@hrrhc phys7@Schedule HR4775-45 lists seven years from last entry for Medicare-certified RHC records; verify this classification and longer applicable periods.
R@Freestanding Medicaid RHC provider series@(?:free.standing|freestanding).{0,70}(?:medicaid|rhc|clinic)|hr4750.12b@min_year@6@hrmedf hrrhc@Six years under the freestanding Medicaid provider record series; apply overlapping minima separately.
R@Hospital-based Medicaid RHC provider series@hospital.based.{0,70}(?:medicaid|rhc|clinic)|hr4750.12c@min_year@10@hrmedh hrrhc@Ten years under the hospital-based Medicaid provider record series; apply overlapping minima separately.
B@Local contract record minimum@(?:(?:baa|agreement|contract) (?:documentation|files|records|retention)|(?:keep|retain|purge).{0,30}(?:executed |signed )?(?:contracts?|baas?))@min_year@4@grcontract priv6 rmmin@Retain the applicable GR contract records four years after expiration or termination, plus any longer applicable federal period or hold.
W@Restricted area visitor log minimum@(?:visitor (?:logs?|registers?)|gr1075.22)@min_year@3@grvisit facvisitor@Keep qualifying restricted-area visitor control registers at least three years; preserve records needed for investigations.
"""

# A few additional targeted issues are intentionally not inferred as obligations.
REVIEW_TOPICS = (
    ("PBR", "purl", r"reproductive|164\.509|attestation",
     "Reproductive-health attestation and Purl",
     "The corpus reports that Purl vacated the 2024 reproductive-health requirements, including the attestation and specified prohibition. Do not enforce them merely because they remain in the eCFR excerpt; preserve surviving Part 2 notice amendments and verify operative disclosure law."),
    ("PR", "future15 futurever futureapp futurefee futurecontact futureack",
     "", "2026 HIPAA coordinated-care final rule",
     "Final but not yet effective at this snapshot: effective January 19, 2027; compliance July 19, 2027. Plan for the 15-calendar-day access baseline with one conditional 30-calendar-day extension, qualifying designee/app delivery, verification and fee changes, and new NPP contact/header and acknowledgment rules. Do not use the new deadline to grade present compliance."),
    ("B", "futureba futurebatr futuretrs", "", "BAA transition under the 2026 final rule",
     "Final but not yet effective: January 19, 2027; compliance July 19, 2027. Confirm direct-to-patient/designee delegation, the relay-service exclusion, and contract-specific deemed compliance, limited to eligible prepublication arrangements and ending on qualifying renewal/modification or January 18, 2028, whichever is earlier."),
    ("P", "futurecare futuretrs min txelb", r"care coordination|case management|relay",
     "Future care-coordination and relay permissions",
     "The 2026 rule is final but not yet effective (January 19, 2027; compliance July 19, 2027). Verify the specific third-party care-coordination permission, relay-service changes, minimum necessary, and separate Texas and Part 2 limits."),
    ("PBR", "p2account p2inter account6", "part2", "Part 2 accounting vs intermediary lists",
     "The Part 2 final-rule preamble tolls the effective and compliance dates of Section 2.25 until a revised HIPAA accounting provision is finalized; the corpus does not establish that the toll has lifted. Distinguish the Section 2.24 intermediary list (written request, prior three years, 30-day response), HIPAA accounting, and notice content."),
    ("PR", "txminor p2minor p2minor2 rep repx", r"parent|minor|guardian|proxy",
     "Minor access, confidential services and proxy exceptions",
     "Map the parent's or guardian's actual authority, minor consent, endangerment and court orders to portal segmentation and release. Chapter 183 does not override applicable access restrictions; the full Texas minor-consent rules are not supplied."),
    ("PR", "caconsent tpo hospauth hospperm", r"disclos|release|subpoena|\btpo\b",
     "Overlapping CAH, HIPAA and Texas release standards",
     "A HIPAA permission alone does not resolve the CAH written-consent condition or Texas hospital, physician, mental-health, and Part 2 limits. Verify authorization, applicable exceptions, and effect of legal compulsion for each release route."),
    ("INB", "discover ba60 cy48 cy10 spivendor spiag", "", "Incident clock and agency relationships",
     "Map discovery versus determination, imputed vendor knowledge under federal agency law, Texas nonowner notice, and any independent incident reporting. A later HIPAA or Texas breach determination does not restart a different clock."),
    ("PR", "phystest phystest3 block block2 txehr", r"portal|test results|information blocking",
     "Information blocking and Texas sensitive-result delay",
     "Check required-by-law and other applicable Part 171 conditions, clinical facts, requested access, and narrower alternatives. A blanket preventive hold is not justified by the excerpt; the sensitive-result rule is limited to defined results and electronic means."),
    ("BAIS", "piawork pialog piapriv piasafety", r"public information|open records|\bpia\b|executive session",
     "Public information exemptions and board handling",
     "Determine from the particular record whether a confidentiality or disclosure provision applies, whether segregable portions must be released, and whether an Attorney General decision or closed-session procedure is required."),
    ("R", "hr10 hosp20 ca6 hrrhc hrmedh physminor", "",
     "Facility, record series and trigger dates",
     "Identify the separate hospital and RHC record sets, payer status, dates of last entry/service/treatment, age floor, and holds. Neither six years for HIPAA documentation nor a general hospital baseline is a district-wide medical-record destruction date."),
    ("B", "rmvendor cyvoid c285 piacat", r"procure|purchas|vendor|contract|agreement",
     "Vendor terms and district contracting authority",
     "Verify local authorization, competitive procurement if applicable, disclosure of public contract terms, custody/export, and statutory notice carve-outs. A HIPAA BAA does not validate the underlying procurement or excuse Texas duties."),
    ("PC", "c285close p2close p2hold local", r"(?:facility|program|hospital|district).{0,45}(?:closur|dissol|acquir|cease operations)",
     "Closure, sale or discontinuation",
     "Verify the board resolution, best-interest finding, petition/election conditions for sale or closing, successor records custody, continued holds, and any Part 2 consent or special retention procedure."),
    ("PBRUWAI", "traiga traiga2 aipreempt ainotice diag2", "ai",
     "Texas AI roles, exceptions, and local preemption",
     "The district is excluded only from the TRAIGA definition of governmental entity, not automatically from rules for persons, developers or deployers. Chapter 2054 still treats a special district as local government. Check the omitted TRAIGA health care disclosure text and the interaction of local preemption with internal policy."),
    ("PBR", "tdpsa traiga", r"\btdpsa\b|chapter 541|consumer data protection",
     "Texas consumer data protection exemptions",
     "The Chapter 541 source note identifies governmental and HIPAA/PHI exemptions; the operative Sections 541.002–.003 are missing from the excerpt. Verify the entity/activity and any independent vendor or non-PHI activity before concluding exclusion."),
    ("BUR", "cms tefca", r"tefca|\bqhin\b|provider access api|payer.to.payer",
     "Network and payer participation",
     "Confirm any TEFCA participant or subparticipant contract and actual payer/regulated role. Do not apply QHIN designation or impacted-payer API requirements to a hospital merely because it receives data."),
    ("PR", "aca privcompl priv6", r"1557|discrimination grievance",
     "Section 1557 privacy and grievance records",
     "The excerpt describes confidentiality and three-calendar-year retention of applicable grievances for entities required to maintain grievance procedures; check covered program, staffing, overlap with longer retention, and the scope of later vacatur."),
)

PROPOSALS = (
    ("BSUAWIDC", "prop propinv propaudit",
     "Proposed general Security Rule changes",
     "Not current law: proposed removal of the required/addressable distinction, written asset inventory/network map, expanded analysis and evaluation, periodic documentation updates and annual compliance audits."),
    ("BU", "propmfa propoff propenc",
     "Proposed access and authentication changes",
     "Not current law: proposed MFA with limited exceptions, separate privileged identities, asset identifiers, encryption at rest/in transit with limited exceptions, login-attempt controls, segmentation, one-hour offboarding and 24-hour cross-entity notice."),
    ("A", "proplog propaudit",
     "Proposed audit activity controls",
     "Not current law: proposed real-time monitoring and recording, risk-based alerts and retention, review documentation and testing; do not impose those details as current HIPAA audit requirements."),
    ("CD", "prop48 propmonth prop72",
     "Proposed backup and restoration metrics",
     "Not current law: proposed 48-hour maximum backup age, real-time backup failure alerts and logging, monthly sample restoration, systems backup testing, and critical recovery within 72 hours."),
    ("B", "prop24 propbav",
     "Proposed BA verification and activation reporting",
     "Not current law: proposed annual written technical verification and reporting contingency activation without unreasonable delay and within 24 hours, with a proposed transition for certain existing BAAs."),
    ("I", "propir", "Proposed incident response details",
     "Not current law: proposed annual documented plan testing and revision, root-cause remediation, eradication, and more detailed incident investigations."),
    ("S", "propsan", "Proposed sanctions review cadence",
     "Not current law: proposed annual sanctions procedure review and explicit security sanctions documentation. Current privacy sanctions documentation already applies where relevant."),
    ("W", "prop propenc", "Proposed device and physical safeguard changes",
     "Not current law: proposed wider asset/workstation scope, recurring review/testing, revised media handling and deletion of two existing physical specifications; do not omit the existing addressable specifications on that basis."),
)

GATES = {
    "part2": r"\b(?:part\s*2|42\s*cfr\s*2(?:\b|\.)|sud|substance use disorder|qualified service organization|qsoa?)\b",
    "ai": r"\b(?:ai|genai|artificial intelligence|machine learning|predictive dsi|automated decision|clinical algorithm)\b",
}

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or "
    "certification claim. Every finding must be checked by qualified counsel "
    "against the official, current text of each law."
)
SNAPSHOT = "December 13, 2026"
Clause = namedtuple("Clause", "start end norm heading scope")


def rx(pattern):
    return re.compile(pattern, re.IGNORECASE)


def norm(text):
    text = text.translate(str.maketrans("–—‑’", "---'"))
    # Strip inline Markdown emphasis only in the search view, never in quotations.
    text = re.sub(r"[*`]+", "", text)
    return " ".join(text.lower().split())


def raw_quote(text, start, end, focus=None):
    """Return a contiguous raw slice; count words by whitespace."""
    start = max(0, start)
    end = min(len(text), end)
    matches = list(re.finditer(r"\S+", text[start:end]))
    if not matches:
        return text[start:min(end, start + 40)] or text[:1]
    offset = 0
    if len(matches) > 40 and focus is not None:
        i = next((i for i, m in enumerate(matches) if start + m.end() > focus), 0)
        offset = min(max(i - 16, 0), len(matches) - 40)
    chosen = matches[offset:offset + 40]
    return text[start + chosen[0].start():start + chosen[-1].end()]


TITLE = {k: rx(v[1]) for k, v in TYPES.items()}
BODY = {k: rx(v[2]) for k, v in TYPES.items()}
HEADING = rx(r"^\s{0,3}#{1,6}(?:\s|$)")
DIRECTIVE = rx(
    r"\b(?:shall|must|will|agrees?|requires?|prohibits?|may|is to|are to|"
    r"are required|is required|are reviewed|is reviewed|are retained|is retained|"
    r"are stored|is stored|are assigned|is assigned|are protected|is protected|"
    r"maintains?|provides?|designates?|documents?|assigns?|ensures?)\b"
    r"|^\s*(?:[-•]\s*|\d+\.\s*)?(?:retain|keep|ensure|verify|use|limit|record|"
    r"review|report|notify|protect|create|perform|preserve|document|issue|apply|"
    r"train|implement|restore|encrypt|prohibit|do not|allow|make|obtain|post)\b"
    r"|[:|]\s*(?:\d|yes\b|no\b|daily\b|weekly\b|monthly\b|permanent\b)"
)
NEGATIVE = rx(
    r"\b(?:not (?:required|performed|implemented|documented|reviewed|available)|"
    r"never|not applicable|optional|no procedure|do not (?:maintain|retain|"
    r"record|review|report|train|assign|test|encrypt|provide|document)|"
    r"no (?:backup|logging|monitoring|training) (?:is |are )?(?:required|performed))\b"
)
REFERENCE = rx(r"^\s*(?:references?|authority|legal citations?|sources?|see also)\s*[:.]")
FUTURE_TEXT = rx(
    r"\b(?:proposed(?: rule| only| requirement)|nprm|not yet (?:effective|in force)|"
    r"future rule|effective (?:january 19,? 2027|2027-01-19)|"
    r"compliance (?:july 19,? 2027|2027-07-19))\b"
)


def parse(text):
    clauses = []
    headings = []
    type_anchors = {}
    body_hits = {}
    scope = frozenset()
    nonblank = 0
    # Use the original text and offsets to support CRLF and exact excerpts.
    for line_match in re.finditer(r"[^\r\n]+", text):
        a, b = line_match.span()
        raw = line_match.group()
        clean = norm(raw).lstrip("# ").strip()
        if not clean:
            continue
        nonblank += 1
        marks = set(k for k, p in TITLE.items() if p.search(clean))
        is_heading = bool(HEADING.match(raw)) or (
            nonblank <= 4 and len(clean.split()) <= 14
            and bool(marks) and not DIRECTIVE.search(clean)
        )
        if is_heading:
            headings.append((a, b))
            if marks:
                scope = frozenset(marks)
                for k in sorted(marks):
                    type_anchors.setdefault(k, (a, b))
            clauses.append(Clause(a, b, clean, True, scope))
            continue
        # Match spans, not split/rejoin, to keep the original offsets.
        for sm in re.finditer(r".+?(?:[!?;](?=\s|$)|\.(?=\s+[A-Z][a-z]|\s*$)|$)", raw):
            s, e = a + sm.start(), a + sm.end()
            # Bound each regex search window. Overlap accommodates long prose.
            for start in range(s, e, 720):
                stop = min(e, start + 900)
                view = norm(text[start:stop])
                if not view:
                    continue
                clause = Clause(start, stop, view, False, scope)
                clauses.append(clause)
                if FUTURE_TEXT.search(view) or REFERENCE.search(view):
                    continue
                for k, p in BODY.items():
                    if p.search(view) and (DIRECTIVE.search(view) or TITLE[k].search(view)):
                        hits = body_hits.setdefault(k, [])
                        if len(hits) < 3:
                            hits.append((start, stop))
                if nonblank <= 4 and DIRECTIVE.search(view):
                    for k in sorted(marks):
                        # A broad mention of "backup" in a single early sentence
                        # is not by itself a second policy type.
                        if BODY[k].search(view):
                            type_anchors.setdefault(k, (start, stop))
    for k, hits in body_hits.items():
        if k not in type_anchors and (
            len(hits) >= 2 or not type_anchors
            or (k in "BRNI" and TITLE[k].search(norm(text[hits[0][0]:hits[0][1]])))
        ):
            type_anchors[k] = hits[0]
    return clauses, headings, type_anchors


def positive(clause):
    return (
        not clause.heading and not REFERENCE.search(clause.norm)
        and not FUTURE_TEXT.search(clause.norm)
        and bool(DIRECTIVE.search(clause.norm))
        and not NEGATIVE.search(clause.norm)
    )


def evidence_quote(text, clause, pattern=None):
    focus = None
    if pattern:
        match = pattern.search(text[clause.start:clause.end])
        if match:
            focus = clause.start + match.start()
    return raw_quote(text, clause.start, clause.end, focus)


def chosen_anchor(text, spans, headings, scopes):
    for k in scopes:
        if k in spans:
            return raw_quote(text, *spans[k])
    if headings:
        return raw_quote(text, *headings[0])
    if spans:
        return raw_quote(text, *next(iter(spans.values())))
    return raw_quote(text, 0, min(len(text), 2048))


def has_gate(gate, searchable, detected):
    if not gate:
        return True
    # A leading type code followed by "|" can make the trigger unconditional
    # for that policy type while still checking it as a cross-over elsewhere.
    if len(gate) > 2 and gate[0] in TYPES and gate[1] == "|":
        if gate[0] in detected:
            return True
        gate = gate[2:]
    return bool(rx(GATES.get(gate, gate)).search(searchable))


def load_checks():
    result = []
    for line in DATA.strip().splitlines():
        f = line.split("@")
        scope, topic, groups, keys, law = f[:5]
        bad = f[5] if len(f) > 5 else ""
        gate = f[6] if len(f) > 6 else ""
        result.append((scope, topic, tuple(rx(x) for x in groups.split("~")),
                       keys, law, rx(bad) if bad else None, gate))
    return result


CHECKS = load_checks()
NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12,
    "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "forty-five": 45,
    "forty-eight": 48, "fifty": 50, "sixty": 60, "seventy-two": 72,
    "ninety": 90, "one hundred": 100, "two hundred fifty": 250,
    "five hundred": 500, "ten thousand": 10000, "five hundred thousand": 500000,
}
NUM = r"(?:\d{1,9}(?:,\d{3}){0,2}(?:\.\d{1,4})?|" + "|".join(
    sorted(NUMBER_WORDS, key=len, reverse=True)
) + r")"
TIME = rx(
    r"\b(?P<n>" + NUM + r")(?:st|nd|rd|th)?\s*[- ]?\s*"
    r"(?P<q>business|working|calendar)?\s*[- ]?\s*"
    r"(?P<u>hours?|hrs?|days?|weeks?|wks?|months?|mos?|years?|yrs?|anniversary)\b"
)
COUNT = rx(
    r"(?P<op>no fewer than|not less than|at least|more than|greater than|"
    r"over|fewer than|less than|under|>=|=>|>|≥|<=|<|≤)?\s*"
    r"(?<![\d,.])(?P<n>" + NUM + r")\s*"
    r"(?P<post>or more|and (?:more|over|above)|or greater|or fewer|or less|\+)?\s*"
    r"(?:affected |texas |u\.s\. |state |in.state |the affected )?"
    r"(?:individuals?|persons?|people|patients?|residents?|consumers?|records?)\b"
)
CLAIM = rx(
    r"\b(?:within|by|after|no later than|not later than|at most|at least|"
    r"no more than|not more than|no fewer than|for|until|retain\w*|keep\w*|"
    r"destroy\w*|purge\w*|delet\w*|deadline|retention|maximum|minimum|"
    r"days? after|years? from|years? after|shall|must|will|is|are)\b|[:|]"
)


def quantity(value):
    return Decimal(NUMBER_WORDS[value]) if value in NUMBER_WORDS else Decimal(value.replace(",", ""))


def evaluate_number(match, kind, target):
    x = quantity(match["n"])
    if kind in ("at_least", "more_than"):
        op = (match["op"] or "").strip()
        post = (match["post"] or "").strip()
        if op in ("more than", "greater than", "over", ">"):
            return ("ok" if x + 1 == target + (kind == "more_than") else
                    "bad" if x + 1 > target + (kind == "more_than") else "unclear")
        if op in ("at least", "no fewer than", "not less than", ">=", "=>", "≥") or post in (
            "or more", "and more", "and over", "and above", "or greater", "+"
        ):
            return ("ok" if x == target + (kind == "more_than") else
                    "bad" if x > target + (kind == "more_than") else "unclear")
        return "skip"  # A bare count may describe an incident or example.
    relation, unit = kind.split("_")
    u, q = match["u"], match["q"] or ""
    business = q in ("business", "working")
    if u == "anniversary":
        u = "years"
    if unit in ("day", "business", "hour"):
        if u.startswith(("year", "yr", "month", "mo")):
            return "bad" if relation == "max" and x >= 4 else "unclear"
        hours = x * (1 if u.startswith(("hour", "hr")) else
                     168 if u.startswith(("week", "wk")) else 24)
        if (unit == "business" and business and u.startswith("day")):
            val = x
        elif unit == "business":
            if hours <= target * 24:
                val = hours / 24
            else:
                return "unclear"
        elif business:
            if relation == "max" and hours >= target * (1 if unit == "hour" else 24):
                return "bad"
            return "unclear"
        else:
            val = hours if unit == "hour" else hours / 24
    else:
        if u.startswith(("year", "yr")):
            val = x if unit == "year" else x * 12
        elif u.startswith(("month", "mo")):
            val = x / 12 if unit == "year" else x
        else:
            if relation == "min" and x < (365 if unit == "year" else 28) * target:
                return "bad"
            return "unclear"
    if relation == "max":
        return "ok" if val <= target else "bad"
    if relation == "min":
        return "ok" if val >= target else "bad"
    return "ok" if val == target else "bad"


def numerical_candidates(clause, topic, ctx, kind):
    s = clause.norm
    contexts = list(ctx.finditer(s))
    if not contexts or FUTURE_TEXT.search(s) or REFERENCE.search(s):
        return ()
    if kind not in ("at_least", "more_than") and not CLAIM.search(s):
        return ()
    # Do not interchange clocks from a paragraph listing several notices.
    if topic.startswith("HIPAA affected-individual") and rx(
        r"attorney general|cyber command|business associate (?:shall|must|will)|year.end"
    ).search(s):
        return ()
    if topic.startswith("HIPAA access request") and rx(
        r"\b(?:amend|accounting|extension|retain|destruction|destroy|benefits appeal)\w*"
    ).search(s):
        return ()
    if topic.startswith("Texas hospital chart") and rx(
        r"\b(?:rhc|rural health clinic|physician|(?:chart|record) completion)\b"
    ).search(s) and not rx(r"\bhospital (?:medical |patient |clinical )?records\b|hr4800").search(s):
        return ()
    if topic.startswith("Texas hospital chart") and rx(r"request|copy fees?|accounting|access (?:within|request)").search(s):
        return ()
    if "HHS threshold" in topic and rx(r"fewer than|less than|under|annual").search(s):
        return ()
    if "business associate PHI" in topic and rx(r"contingency.{0,25}activat").search(s):
        return ()
    if topic.startswith("HIPAA media deadline") and rx(r"substitute|toll.free").search(s):
        return ()
    if topic.startswith("HIPAA substitute") and rx(r"fewer than (?:10|ten)|less than (?:10|ten)").search(s):
        return ()
    if topic.startswith("Texas Cyber Command discovery") and rx(r"eradication|closure.{0,10}and recovery").search(s):
        return ()
    if kind in ("at_least", "more_than"):
        pattern = COUNT
    else:
        pattern = TIME
    out = []
    for match in pattern.finditer(s):
        if not any(match.start() <= m.end() + 100 and match.end() >= m.start() - 70 for m in contexts):
            continue
        before, after = s[max(0, match.start()-30):match.start()], s[match.end():match.end()+32]
        if kind == "min_year" and (
            rx(r"\bage\s*$|turns?\s*$|younger than\s*$|under\s*$").search(before)
            or rx(r"^\s*old\b").search(after)
        ):
            continue
        # Do not mistake old values being explicitly rejected for policy.
        if rx(r"(?:not (?:the )?|instead of |rather than |formerly |previously )$").search(before):
            if not rx(r"(?:than|least|most)\s*$").search(before):
                continue
        if "closure clock" in topic and rx(r"^\s*(?:from|after) discover").search(after):
            continue
        if "oral law" in topic and rx(r"^\s*(?:for a written|after written)").search(after):
            continue
        out.append(match)
    return out


def applies_rule(out, name, layer, applies, why, key, status="in_force"):
    available = cites(key)
    if available:
        out.append({
            "law": name, "layer": layer, "applies": applies, "status": status,
            "why": why, "citation": available[0],
        })


def entity_facts(searchable):
    east = bool(rx(r"\beastland memorial(?: hospital)?\b|\b1023\.(?:00[123]|10[134])\b").search(searchable))
    north = bool(rx(r"\bnorth runnels(?: county)?(?: hospital)?\b|\b1073\.(?:00[123]|10[345])\b").search(searchable))
    run = bool(rx(r"(?<!north )\brunnels county hospital district\b|\b1072\.(?:00[123]|10[234])\b").search(searchable))
    return east, north, run


def legal_context(detected, searchable):
    out = []
    f, t, l, e = ("federal", "texas_privacy_ai", "texas_local_government", "enabling_act")
    east, north, run = entity_facts(searchable)
    part2 = has_gate("part2", searchable, detected)
    ai = has_gate("ai", searchable, detected)
    security = bool(set(detected) & set("BSUAWIDC"))
    access = bool(set(detected) & set("PRB"))
    breach = bool(set(detected) & set("NIB"))
    a = lambda *args: applies_rule(out, *args)
    a("HIPAA Privacy Rule", f, "yes",
      "The district is assumed to be a covered provider conducting covered electronic transactions, not exempt because it is publicly owned.", "provider")
    if security or not detected:
        a("HIPAA Security Rule", f, "yes",
          "Subpart C covers district ePHI and applicable business associates; small or rural size affects selection of safeguards, not coverage.", "sec")
    if breach or not detected:
        a("HIPAA Breach Notification Rule", f, "yes",
          "A covered entity must evaluate breaches of unsecured PHI and issue notices when triggered; business associates have a separate notice duty.", "indall")
        a("FTC Health Breach Notification Rule", f, "no",
          "Part 318 is not the rule for the district in its HIPAA covered-provider role; a distinct non-HIPAA PHR operation would need separate analysis.", "ftc")
    a("42 CFR Part 2", f, "unclear",
      ("The document refers to potentially relevant SUD records, but a federally assisted program and recipient roles require verification."
       if part2 else "The district may operate a qualifying federally assisted program or hold protected Part 2 records, but neither is established by the assumed facts."), "p2scope")
    if access:
        a("Surviving 2024 HIPAA Part 2 notice amendments", f, "unclear",
          "The Part 2-related notice changes survived the vacatur, with compliance due February 16, 2026, and depend on the district's handling of protected records.", "npp2")
        a("HIPAA coordinated-care final rule, 91 FR 74848", f, "no",
          "The final rule is not yet effective as of the corpus snapshot; it is effective January 19, 2027, with compliance July 19, 2027.", "future15", "final_not_yet_effective")
    if security:
        a("HIPAA Security Rule NPRM, 90 FR 898", f, "no",
          "The proposal is not binding; the retrieved corpus does not identify a final Security Rule adopting it.", "prop", "proposed")
    if access or set(detected) & set("CD"):
        a("CAH clinical records and applicable emergency preparedness conditions", f, "yes",
          "Use the CAH-specific conditions for the designated CAH, rather than substituting the general hospital or Rural Emergency Hospital baseline.", "ca6")
        a("General hospital conditions, 42 CFR Part 482", f, "no",
          "The assumed critical access designation calls for the CAH conditions rather than substituting the general hospital conditions; verify separately certified operations.", "part482")
    if access:
        a("Information blocking, 45 CFR Part 171", f, "yes",
          "Provider access and exchange practices may implicate information blocking independently of whether HIPAA deadlines are met.", "block")
    if security and rx(r"cehrt|certified (?:ehr|health it)|promoting interoperability|safer guides").search(searchable):
        a("Medicare Promoting Interoperability and certified health IT criteria", f, "unclear",
          "Verify the CAH reporting program and year and the relevant certified module; these excerpts do not make all module criteria direct operational HIPAA duties.", "pimed")
    a("Texas Medical Records Privacy Act, Health & Safety Code ch. 181", t, "yes",
      "The district's provider operations handle PHI and fit the broad covered-entity definition, including governmental units and facilities.", "txscope")
    a("Texas EHR rules, Health & Safety Code ch. 183", t, "yes",
      "The CAH and RHC are not among the listed excluded facility categories; the storage rule applies from January 1, 2026, regardless of creation date.", "t183scope")
    if access or security:
        a("Texas Hospital Licensing Law, ch. 241", t, "yes",
          "Hospital records and safeguards apply to the district's hospital; distinct physician and clinic record rules may also govern particular records.", "hospital")
    if access:
        a("Texas physician and mental-health confidentiality", t, "unclear",
          "The statutes attach to covered physician or mental-health records and professionals, not every record held anywhere in the district.", "phys")
    if breach or security:
        a("Texas Cyber Command incident notice, Gov't Code 2063.302", t, "yes",
          "The notification section addresses local governments holding protected computerized data without requiring a Cyber Command service contract.", "cy48")
        if breach:
            a("Texas computerized SPI breach notice, Bus. & Com. Code 521.053", t, "yes",
              "Local Gov't Code 205.010 and Gov't Code 2063.302 incorporate the notice requirements for the district when their predicates are met.", "lgspi")
    if set(detected) & set("CI"):
        a("Texas hospital diversion summary, Health & Safety Code 311.025", t, "unclear",
          "It applies to the Chapter 241 hospital if it has an emergency department or otherwise regularly provides emergency services.", "t311div")
    if ai or set(detected) & set("PUBW"):
        a("Gov't Code 2054.711, public or consequential AI notice", t, "unclear",
          "The district is a local government under Chapter 2054, but notice depends on the deployment and the health-care consent-form option is limited.", "ainotice")
        a("TRAIGA governmental-entity provisions, Bus. & Com. Code ch. 552", t, "no",
          "The hospital district is excluded from the chapter's governmental-entity definition, without a blanket exemption in other roles.", "traiga")
    if ai:
        a("TRAIGA general person/developer/deployer scope", t, "unclear",
          "The Texas activities and capacity of the district or vendor must be assessed separately from the governmental-entity exclusion.", "traiga2")
    a("Texas Public Information Act, Gov't Code ch. 552", l, "yes",
      "The special district's board is a governmental body; its official-business information can be public but governmental PHI is not.", "txphi2")
    a("Texas Open Meetings Act, Gov't Code ch. 551", l, "yes",
      "The board of a special district created by law is included; closed deliberations require an applicable exception and proper procedure.", "oma")
    a("Local Government Records Act, Local Gov't Code chs. 201, 203 and 205", l, "yes",
      "Special-purpose districts are local governments and both public and restricted official records can be subject to custody and disposition duties.", "local")
    a("TSLAC Local Schedule GR", l, "yes",
      "The general local-government schedule applies by record series and does not displace greater independent minima.", "grapply")
    if access or set(detected) & set("WDCIA"):
        a("TSLAC Local Schedule HR", l, "yes",
          "The schedule covers public hospitals and hospital districts, with hospital series in Part 3 and separate clinic and Medicaid classifications.", "hrapply")
    if east:
        a("Eastland Memorial Hospital District enabling act", e, "yes",
          "The document identifies Eastland Memorial, whose board's authority is specifically set out in Chapter 1023; verify the identification.", "east")
    if north:
        a("North Runnels County Hospital District enabling act", e, "unclear",
          "The document identifies North Runnels, but the excerpt does not verify whether a successor district has been constituted.", "north")
    if run or north:
        a("Runnels County Hospital District contingent successor act", e, "unclear",
          "Chapter 1072 exists but actual creation, election and succession have not been verified from the corpus.", "run")
    if east or north or run or not detected or rx(r"\b(?:chapter|ch\.?)\s*(?:281|282|286)\b").search(searchable):
        a("Health & Safety Code ch. 281", l, "no" if (east or north or run) else "unclear",
          "The excerpt's Chapter 281 creation threshold is at least 190,000 inhabitants and the source expressly excludes Eastland and Runnels counties." if (east or north or run)
          else "No county population or evidence of creation under this chapter is established.", "c281")
        a("Health & Safety Code chs. 282 and 286", l, "unclear",
          "Small-county and voter-approved routes are not automatically applicable to a district created under a special act.", "c282")
    if "B" in detected or "W" in detected:
        a("Health & Safety Code ch. 285, district contracting and property", l, "yes",
          "The district may contract under the general or special-law district provision, subject to independently applicable procurement and records rules.", "c285")
    return out


def add_review(out, issue, why, keys=""):
    if not any(item["issue"] == issue for item in out):
        out.append({"issue": issue, "why": why, "citations": cites(keys)})


def finding(items, topic, plan, category, severity, analysis, keys, action, lawyer):
    cs = cites(keys)
    items.append({
        "id": "F" + str(len(items) + 1), "topic": topic, "plan_quote": plan,
        "category": category, "severity": severity, "analysis": analysis,
        "federal_citations": [c for c in cs if c["source_id"].startswith("L1-")],
        "texas_citations": [c for c in cs if not c["source_id"].startswith("L1-")],
        "recommended_action": action, "needs_attorney": lawyer,
    })


def assess(text):
    clauses, headings, anchors = parse(text)
    detected = [k for k in TYPES if k in anchors]
    active = set(detected)
    # Search across clause boundaries for applicability, but not for deadlines.
    searchable = "\n".join(c.norm for c in clauses)
    relevant = [c for c in clauses if not c.heading and not REFERENCE.search(c.norm)]
    operational = [c for c in relevant if positive(c)]
    out, attorney = [], []
    missing = [
        "This is an excerpt set: omitted headings, incorporated rules, subsequent amendments, and case holdings cannot be reconstructed from citations or source IDs alone.",
        "The district's actual enabling instrument, board policies, vendor arrangements, security implementation, and records control schedule are not supplied by the legal corpus.",
        "The operative text of Texas Local Government Code Chapter 202, complete 13 TAC electronic-storage rules, and district-specific schedule approvals are not supplied.",
        "Full current 45 CFR Part 160 preemption text and the Purl and Ciox decisions are not supplied; the corpus includes descriptions and related provisions, not the full holdings.",
    ]
    if not active:
        content = ("The input file is empty." if not text else
                   "No supported policy type could be identified with sufficient textual evidence.")
        summary = content + " The report gives the district-level crosswalk; it does not infer policy gaps for an unidentified document."
    else:
        summary = ("Detected policy type(s): " + "; ".join(TYPES[k][0] for k in detected)
                   + ". The review compares the submitted text with retrieved legal excerpts as of "
                   + SNAPSHOT + ". A gap means the submitted text does not establish the item; another policy or actual operations may address it.")
    for scope, topic, groups, keys, rule, bad, gate in CHECKS:
        if not active.intersection(scope) or not has_gate(gate, searchable, active):
            continue
        support = []
        for pattern in groups:
            support.append(next((c for c in operational if pattern.search(c.norm)), None))
        anchor = chosen_anchor(text, anchors, headings, scope)
        contradiction = next((
            c for c in relevant if bad is not None and bad.search(c.norm)
            and not FUTURE_TEXT.search(c.norm)
            and not rx(r"\b(?:shall|must|may|will) not\b.{0,32}\b(?:allow|permit|authorize)\b").search(c.norm)
        ), None)
        if contradiction:
            finding(out, topic, evidence_quote(text, contradiction, bad), "conflict", "high",
                    "The quoted language appears to state a practice inconsistent with the cited benchmark. Check the full clause, exceptions and related policies before acting.",
                    keys, rule, True)
            add_review(attorney, topic, "Confirm the apparent contradiction, overlapping law, and any applicable exception before adopting or applying the policy.", keys)
        elif all(support):
            strongest = max(dict.fromkeys(support),
                            key=lambda c: sum(bool(p.search(c.norm)) for p in groups))
            if strongest.end - strongest.start > 0:
                idx = next(i for i, c in enumerate(support) if c == strongest)
                plan = evidence_quote(text, strongest, groups[idx])
            else:
                plan = anchor
            # Distributed references alone are not a determination that every
            # conjunct is part of the same obligation.
            finding(out, topic, plan, "consistent", "none",
                    "The policy contains operational language consistent with this requirement; the quotation illustrates the matched text. Conditions, scope and implementation still require verification.",
                    keys, "Preserve the operative language and verify it against the cited provisions.", False)
        else:
            match = next((c for c in support if c is not None), None)
            if match is None:
                # Quote the relevant heading or clause where this topic belongs.
                plan = anchor
                analysis = "No operative language matching this requirement was found in the submitted policy."
            else:
                plan = evidence_quote(text, match, groups[support.index(match)])
                analysis = "The submission addresses part of this topic, but does not establish all parts of the cited benchmark."
            conditional = bool(gate and not (len(gate) > 2 and gate[0] in active and gate[1] == "|"))
            category = "applicability_question" if conditional else "gap"
            sev = "low" if conditional else "medium"
            lawyer = conditional or bool(set(keys.split()) & {
                "txminor", "hospauth", "p2order", "rmmin", "diag2", "ainotice", "peer161",
                "pialog", "phystest", "accessdes", "t311div",
            })
            finding(out, topic, plan, category, sev, analysis, keys, rule, lawyer)
            if lawyer:
                add_review(attorney, topic, "Verify the condition, scope and applicable exceptions, and inspect the controlling companion procedures before concluding that language is missing or unlawful.", keys)

    for line in NUMERIC.strip().splitlines():
        scope, topic, context, kind, bound, keys, benchmark = line.split("@", 6)
        if not active.intersection(scope):
            continue
        ctx, target = rx(context), Decimal(bound)
        choices = {}
        for c in relevant:
            for m in numerical_candidates(c, topic, ctx, kind):
                label = evaluate_number(m, kind, target)
                if label != "skip" and label not in choices:
                    choices[label] = (c, m.group())
            if "bad" in choices:
                break
        label = next((s for s in ("bad", "ok", "unclear") if s in choices), "")
        if not label:
            continue
        c, match_text = choices[label]
        # Cite the claimed value, rather than anchoring to a heading.
        focus = rx(re.escape(match_text).replace(r"\ ", r"\s+"))
        if label == "bad":
            finding(out, topic, evidence_quote(text, c, focus), "conflict", "high",
                    "The stated value appears less protective or less timely than this benchmark. Confirm that it refers to the same record series, audience, event and clock.",
                    keys, benchmark, True)
            add_review(attorney, topic, "Confirm the value, period units and starting event, and whether a narrower rule, statutory exception or separately stated override applies.", keys)
        elif label == "ok":
            finding(out, topic, evidence_quote(text, c, focus), "consistent", "none",
                    "The detected value is compatible with this benchmark for the matched subject. This does not verify the trigger, scope, exceptions or implementation.",
                    keys, "Keep the event, units, recipient and any exceptions explicit.", False)
        else:
            finding(out, topic, evidence_quote(text, c, focus), "applicability_question", "low",
                    "The detected value does not establish a directly comparable statutory period or trigger.",
                    keys, benchmark, True)
            add_review(attorney, topic, "Resolve timing units, competing clocks and exact statutory triggering facts.", keys)

    # Cross-type interpretation checks require contextual evidence rather than
    # simply looking for a proposed control's name.
    targeted = (
        ("BSUAWIDC", r"(?:hipaa|security rule).{0,85}(?:requires|mandates).{0,65}(?:mfa|multi.factor|48.hour backups?|72.hour recover|24.hour contingency|annual penetration)|(?:mfa|multi.factor).{0,50}(?:mandatory under|required by) (?:hipaa|security rule)",
         "Proposed controls presented as current HIPAA law", "prop propmfa prop48 prop72 prop24 auth",
         "A local requirement may be stricter than HIPAA, but this language appears to attribute a proposed control to current federal law.",
         "Label these as district controls or proposals, and retain the separate current standards."),
        ("R", r"(?:hipaa|federal).{0,65}(?:medical records|patient charts|clinical records).{0,45}(?:6|six) years|(?:medical records|patient charts).{0,50}(?:6|six) years.{0,30}(?:hipaa|164\.530|164\.316)",
         "HIPAA documentation mistaken for chart retention", "priv6 sec6 ca6 hosp10 hr10",
         "HIPAA's six-year documentation rule does not set the medical-chart retention period. A distinct CAH six-year last-entry minimum does not displace longer Texas rules.",
         "Separate documentation and clinical record schedules, and enforce all applicable retention triggers and holds."),
        ("R", r"(?:minors?|pediatric).{0,75}(?:age 20|20th birthday)|(?:age 20|20th birthday).{0,75}(?:minors?|pediatric)",
         "Texas local schedule is stricter for hospital minors", "hosp20 hr10 ca6",
         "The hospital statute has an age-20 floor for minors when later than the ten-year period, but the local hospital schedule requires retaining through age 21 if that is later.",
         "Use the later applicable date, including the local age-21 floor and any hold."),
        ("IANC", r"(?:cyber command|2063\.302).{0,85}(?:only.{0,25}confirmed breaches?|only.{0,30}phi breaches?|not required because.{0,40}(?:local|no contract))",
         "Texas cyber notice incorrectly confined to HIPAA breaches", "cy48 cycontract cyspi incident",
         "Section 2063.302 is a separate local-government rule and is not limited to confirmed HIPAA breaches or dependent on contracting with the Command.",
         "Use the Texas cyber incident trigger for covered data and track the initial and post-recovery clocks independently."),
        ("N", r"(?:encrypted|encryption).{0,35}(?:never report|always exempt|automatically exempt|no (?:notice|notification) required)",
         "Encryption and compromised keys", "spidef unsecured lgspi",
         "A blanket encryption exception is not supported for Texas SPI: the definition includes encrypted data where the accessor has the decryption key.",
         "Document whether keys were compromised and assess the federal secured-PHI and Texas SPI tests independently."),
        ("PRB", r"(?:hipaa|federal law).{0,60}(?:requires?|mandates?).{0,30}(?:reproductive.{0,20}attestation|164\.509)|(?:reproductive.{0,20}attestation|164\.509).{0,60}(?:mandatory under|required by) hipaa",
         "Vacated attestation treated as current", "purl npp2",
         "The source reports vacatur of the reproductive-health attestation and prohibition. The surviving Part 2 notice amendments are a separate matter.",
         "Remove the claim of a current federal attestation mandate and have counsel verify operative disclosure restrictions."),
        ("PRB", r"(?:subpoena alone|any subpoena|subpoena is sufficient).{0,50}(?:sud|part 2)|(?:sud|part 2).{0,70}(?:subpoena alone|any subpoena|subpoena is sufficient)",
         "Part 2 subpoena alone", "p2order p2compel p2proceed subpoena",
         "A subpoena alone does not authorize a disclosure of Part 2 records under this pathway.",
         "Route to counsel for specific consent, a qualifying Part 2 authorization order with compulsory process when needed, or another valid Part 2 basis."),
        ("A", r"(?:all|every) (?:audit logs?|security logs?|audit trails?).{0,60}(?:hipaa.{0,25}(?:6|six) years|(?:6|six) years.{0,25}hipaa)",
         "Raw audit-log retention attributed to HIPAA", "audit reviewlog sec6 graudit grsec",
         "The cited HIPAA six-year rule is for required documentation, not an undifferentiated retention period for all raw logs.",
         "Preserve any stricter internal period if appropriate and classify the records under the applicable local series and holds."),
        ("B", r"(?:no baa|required to sign no baa|not a business associate).{0,60}(?:cloud|hosting|storag).{0,50}(?:encrypt|no access)|(?:cloud|hosting|storag).{0,60}(?:not a business associate|no baa).{0,40}(?:encrypt|no access)",
         "Cloud custody and business associate status", "hia bawrite basec t183cloud",
         "Lack of routine human viewing does not by itself resolve whether a service maintains PHI on behalf of the district.",
         "Verify the actual role under the business associate definition, obtain required assurances, and confirm U.S. storage and usable export."),
    )
    for scope, pattern, topic, keys, analysis, action in targeted:
        if not active.intersection(scope):
            continue
        p = rx(pattern)
        c = next((c for c in relevant if p.search(c.norm) and not FUTURE_TEXT.search(c.norm)), None)
        if not c:
            continue
        category = ("texas_stricter" if "stricter" in topic else
                    "applicability_question" if topic in (
                        "Proposed controls presented as current HIPAA law",
                        "Cloud custody and business associate status",
                    ) else "conflict")
        finding(out, topic, evidence_quote(text, c, p), category,
                "low" if topic.startswith("Proposed") else "high",
                analysis, keys, action, True)
        add_review(attorney, topic, analysis, keys)

    for scope, keys, gate, issue, reason in REVIEW_TOPICS:
        if active.intersection(scope) and has_gate(gate, searchable, active):
            add_review(attorney, issue, reason, keys)
    for scope, keys, issue, reason in PROPOSALS:
        if active.intersection(scope):
            add_review(attorney, issue, reason, keys)

    east, north, run = entity_facts(searchable)
    if east or north or run:
        keys = " ".join(k for k, val in (
            ("east eastboard", east), ("north northboard northbid", north), ("run runboard", run or north)
        ) if val)
        add_review(attorney, "Enabling act, delegations and succession",
                   "Verify the legal entity and any Runnels successor election or dissolution before applying special-law personnel, procurement, rulemaking or records-custody provisions.", keys)
        if "B" in active and re.search(r"\bpersonnel (?:contract|services)|staffing (?:contract|agreement)", searchable) and (east or north):
            context = rx(r"(?:personnel|staffing).{0,60}(?:agreement|contract|term)|(?:agreement|contract).{0,60}(?:personnel|staffing)")
            found = None
            for c in relevant:
                for m in numerical_candidates(c, "", context, "max_year"):
                    value = evaluate_number(m, "max_year", Decimal(25))
                    if value in ("ok", "bad") and (found is None or value == "bad"):
                        found = (c, m, value)
            if found:
                c, m, result = found
                topic = "Special-law hospital personnel contract term"
                subkeys = ("eastperson " if east else "") + ("northperson " if north else "")
                finding(out, topic, evidence_quote(text, c, rx(re.escape(m.group()))),
                        "applicability_question" if result == "bad" else "consistent",
                        "high" if result == "bad" else "none",
                        "The enabling acts for Eastland and North Runnels limit qualifying hospital personnel contracts to 25 years. This does not control ordinary vendor BAAs solely because they are BAAs.",
                        subkeys, "Verify the district's current enabling act and whether this is a covered personnel contract.", True)
                add_review(attorney, topic, "Verify the legal entity and the nature and duration of the personnel arrangement.", subkeys)
    elif active:
        add_review(attorney, "District enabling authority",
                   "The document does not establish which creation statute or special act governs; do not infer Chapters 281, 282 or 286 or a named district from critical access status.",
                   "c281 c282 c286 c285")
    if active.intersection("BIA"):
        add_review(attorney, "Texas Cyber Command training and state-only duties",
                   "Check the current text and reconciliation of the referenced AI/cyber training provisions; do not import state-agency assessment, penetration-testing or cloud requirements wholesale onto the political subdivision.",
                   "tspecial cycontract cystate cy48")
    if active.intersection("PR") and not has_gate("part2", searchable, active):
        add_review(attorney, "Part 2 factual applicability",
                   "Confirm whether an identified unit or identified personnel qualify and are federally assisted, and whether the district receives protected Part 2 records even if it does not operate a program.",
                   "p2scope p2unit p2safe p2br")
    if active.intersection("PR"):
        missing.extend([
            "Complete Texas Family Code Chapter 32, hospital fee exceptions in omitted portions of Section 241.154, and detailed Texas physician fee and telehealth rules are not supplied.",
            "Full federal RHC CoP text (42 CFR 491.10) is not supplied; the Schedule HR entry supplies a record-series rule, not a substitute for checking all RHC conditions.",
            "Full 45 CFR Part 171 scope, actor tests, exceptions and later Protecting Care Access status cannot be established from the partial excerpts.",
            "Current agency standards on SB 1188 implementation, EHR format, any waiver/delay, and complete electronic portal requirements are not supplied.",
        ])
    if active.intersection("NIB"):
        missing.append("The Command's reporting rules/forms and the Secretary's complete PHI encryption/destruction safe-harbor guidance are not supplied.")
    if active.intersection("C"):
        missing.append("Full CAH and RHC emergency preparedness conditions, later portions of the CAH exercise requirements, and emergency waiver instruments are not supplied.")
    if active.intersection("SAWBUICD") or has_gate("ai", searchable, active):
        missing.append("The corpus references but does not reproduce operative Gov't Code 2054.0965(c), 2054.5191 and 2063.103 text; no exact local AI review or training cadence is inferred.")
    if has_gate("ai", searchable, active):
        missing.extend([
            "TRAIGA Section 552.051, including the specific health care disclosure subsection, and the operative Texas utilization-review automation provisions are not reproduced.",
            "Full federal Part 92, the 2026 vacatur notice, and the operative HTI-5 amendments are not supplied; confirm decision-support and certification obligations separately.",
        ])
    if rx(r"\btdpsa\b|chapter 541|consumer data protection").search(searchable):
        missing.append("The operative TDPSA applicability and exemption sections are not included; the excerpt metadata is not a substitute for Sections 541.002–.003.")
    if active.intersection("PBRSAIC"):
        missing.append("Full Open Meetings closed-session procedures and the general PIA response, redaction, and AG decision deadlines are not reproduced in the excerpts.")
    if rx(r"accessib|wcag|title ii|patient portal").search(searchable):
        missing.append("The operative ADA web-accessibility standard and the 2026 compliance-date extension are not reproduced; the source note identifies April 26, 2028 for special district governments, to be verified.")
    if rx(r"communicable|immuniz|overdose report", re.I) if False else False:
        pass
    if rx(r"communicable|immuniz|overdose report").search(searchable):
        missing.append("Complete Texas disease, overdose and registry reporting triggers, recipients and deadlines and implementing rules are not reproduced.")
    if rx(r"cehrt|promoting interoperability|tefca|prior authori[sz]ation").search(searchable):
        missing.append("Complete current reporting-year PI measures, incorporation dates and TEFCA participation terms are not reproduced; payer, QHIN and vendor duties are not assumed from hospital status.")

    identity = (
        "The assumed entity is a Texas hospital district, a special-purpose political subdivision operating a CAH and an RHC. "
        "It is a HIPAA covered health care provider by the assumed covered electronic transactions and a Chapter 181 covered governmental provider handling PHI; "
        "employment records held in its employer role are not HIPAA PHI. Chapter 183 covers its hospital/clinic EHRs, not every separately licensed excluded service. "
        "It is a local government for records, Cyber Command reporting and Chapter 2054, not an executive-branch state agency merely because created by statute. "
        "Its board falls under the Public Information and Open Meetings Acts; confidential patient records still require lawful retention. "
        "TRAIGA excludes hospital districts from its governmental-entity definition, not automatically from all developer/deployer rules. "
        "Chapter 182 does not make the district the Texas Health Services Authority; certification is described as application-based. "
        "Part 2 depends on a federally assisted qualifying program or receipt of protected records; ordinary treatment of an overdose does not alone establish a Part 2 program. "
        "HIPAA hybrid status, payer or utilization-review roles, and TEFCA participation are not assumed."
    )
    if east:
        identity += " Eastland Memorial is identified in the text; Chapter 1023 is its named enabling act."
    if north or run:
        identity += " Runnels-area district wording is present; Chapters 1072 and 1073 do not establish from the excerpts that succession occurred."
    if not (east or north or run):
        identity += " The named enabling act is not established."
    return {
        "document_summary": summary,
        "entity_type_analysis": identity,
        "applicable_rules": legal_context(detected, searchable),
        "findings": out,
        "attorney_review": attorney,
        "not_in_corpus": list(dict.fromkeys(missing)),
        "disclaimer": DISCLAIMER,
    }


def main(argv):
    if len(argv) != 2:
        return 2
    try:
        with open(argv[1], "r", encoding="utf-8", errors="surrogateescape", newline="") as handle:
            policy = handle.read()
    except OSError:
        return 2
    sys.stdout.write(json.dumps(assess(policy), ensure_ascii=True, allow_nan=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
