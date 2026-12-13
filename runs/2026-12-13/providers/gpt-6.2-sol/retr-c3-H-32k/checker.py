#!/usr/bin/env python3
"""Offline, excerpt-limited policy checker. Usage: python3 checker.py POLICY.md."""
import json
import re
import sys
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
VALID_IDS = frozenset(SOURCE_ID_TABLE.splitlines())

H = "L1-fed-ecfr-45cfr164"
O = "L1-fr-final-2013-01073-hipaa-omnibus-rule"
P2 = "L1-fed-ecfr-42cfr2"
F2 = "L1-fr-final-2024-02544-part2-sud-records"
CAH = "L1-fed-ecfr-42cfr485.638"
NPRM = "L1-fr-proposed-2024-30983-hipaa-security-nprm"
FUTURE = "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care"
CMS = "L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth"
TEFCA = "L1-fr-final-2024-29163-hti2-tefca"
TXB = "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice"
TCC = "L2-tx-gov-ch2063-texas-cyber-command"
HR = "L3-tx-tslac-local-schedule-hr-public-health-hospitals"
CH281 = "L3-tx-hsc-ch281-hospital-districts-counties-190k"
CH285 = "L3-tx-hsc-ch285-special-provisions-hospital-districts"
NR = "L3-tx-sdlc-ch1073-north-runnels-county-hospital-district"
CH311 = "L2-tx-hsc-ch311-hospital-powers-and-duties"

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or certification "
    "claim. Every finding must be checked by qualified counsel against the official, "
    "current text of each law."
)
CITATIONS = {}


def cite(key, source_id, section, quote):
    CITATIONS[key] = (source_id, section, quote)
    return key


def citations(keys):
    result = []
    for key in dict.fromkeys(keys.split()):
        record = CITATIONS.get(key)
        if record is None:
            continue
        source_id, section, quote = record
        if source_id in VALID_IDS and 8 <= len(quote.split()) <= 40:
            result.append(dict(source_id=source_id, section=section, quote=quote))
    return result


@dataclass
class Requirement:
    key: str
    types: str
    topic: str
    positive: tuple
    bad: object
    description: str
    refs: str
    severity: str
    gate: str
    addressable: bool
    context: object
    value: str
    action: str


def rx(pattern):
    return re.compile(pattern, re.IGNORECASE)


def groups(pattern):
    return tuple(rx(p.strip()) for p in pattern.split(";;") if p.strip())


REQUIREMENTS = []


def rule(key, types, topic, source, section, quote, positive, description, *,
         bad="", also="", severity="medium", gate="", addr=False, context="",
         value="", action=""):
    cite(key, source, section, quote)
    REQUIREMENTS.append(Requirement(
        key, types, topic, groups(positive), rx(bad) if bad else None,
        description, (key + " " + also).strip(), severity, gate, addr,
        rx(context) if context else None, value, action
    ))


def hip(key, types, topic, subsection, quote, positive, description, **kw):
    rule(key, types, topic, H, "45 CFR " + subsection, quote, positive, description, **kw)


# Security: required standards and specifications; addressable does not mean optional.
cite("addressable", H, "45 CFR 164.306(d), addressable specification excerpt",
     "Document why it would not be reasonable and appropriate to implement the implementation specification; and")
cite("alternative", H, "45 CFR 164.306(d), addressable specification excerpt",
     "(2) Implement an equivalent alternative measure if reasonable and appropriate.")
cite("cia", H, "45 CFR 164.306(a)(1)",
     "Ensure the confidentiality, integrity, and availability of all electronic protected health information the covered entity or business associate creates, receives, maintains, or transmits.")
hip("threat", "X", "Security management process", "164.308(a)(1)(i)",
    "Implement policies and procedures to prevent, detect, contain, and correct security violations.",
    r"prevent|prevention ;; detect|identif ;; contain ;; correct|remediat",
    "Provide for prevention, detection, containment, and correction of security violations.", also="cia")
hip("risk", "IXCD", "Security risk analysis", "164.308(a)(1)(ii)(A)",
    "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.",
    r"risk analy[sz]|risk assess|assess.{0,55}risks ;; e[ -]?phi|electronic protected health|covered systems",
    "Assess risks and vulnerabilities to the confidentiality, integrity, and availability of ePHI.", also="cia")
hip("riskreduce", "IXCD", "Risk management", "164.308(a)(1)(ii)(B)",
    "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a).",
    r"risk management|(?:reduc|mitigat|treat)\w*.{0,48}risk ;; implement|control|remediat|measure|reduc",
    "Use security measures to reduce risks and vulnerabilities to a reasonable and appropriate level.", also="cia")
hip("sanctions", "S", "Security sanctions", "164.308(a)(1)(ii)(C)",
    "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
    r"sanction|disciplin|termination|reprimand ;; workforce|staff|personnel|employee|member ;; violat|non.?complian|fail|breach",
    "Apply appropriate sanctions to workforce members who fail to follow security policies.",
    bad=r"(?:no (?:sanctions?|disciplin(?:e|ary action))|(?:will|shall) not (?:sanction|discipline)).{0,70}(?:violat|noncomp|security)|(?:security violations?).{0,45}(?:never|not) (?:be )?(?:sanctioned|disciplined)")
hip("reviewlogs", "A", "Regular information-system activity review", "164.308(a)(1)(ii)(D)",
    "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
    r"review|examin|monitor ;; audit (?:trail|log)|access report|system activity|security incident track|logs\b ;; regular|periodic|daily|weekly|monthly|quarterly|annual|continuou|every|each (?:day|week|month|quarter|year)|on a schedule|at least",
    "Define a regular review process for information-system activity records, including applicable access and incident reports.",
    bad=r"(?:logs|audit trails?|activity records?).{0,50}(?:reviewed|examined|monitored) only (?:after|upon|when)|(?:do|shall|will) not (?:regularly )?review (?:audit )?logs",
    also="auditcontrols")
hip("secrole", "SIAWXDC", "Assigned Security Official", "164.308(a)(2)",
    "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.",
    r"security (?:official|officer)|\bCISO\b ;; designat|assign|responsib|oversee|appoint|administ",
    "Identify the security official responsible for developing and implementing Security Rule policies.")
hip("workforce", "SI", "Limit workforce access", "164.308(a)(3)(i)",
    "Implement policies and procedures to ensure that all members of its workforce have appropriate access to electronic protected health information, as provided under paragraph (a)(4) of this section, and to prevent those workforce members",
    r"workforce|staff|employees?|personnel ;; appropriate access|least privilege|need.to.know|role.based|only authorized",
    "Provide workforce access appropriate to the assigned duties and prevent unauthorized workforce access.")
hip("authorize", "I", "Workforce authorization or supervision", "164.308(a)(3)(ii)(A)",
    "Implement procedures for the authorization and/or supervision of workforce members who work with electronic protected health information or in locations where it might be accessed.",
    r"authoriz|supervis|approv ;; workforce|staff|personnel|employee ;; access|e[ -]?phi",
    "Address workforce authorization or supervision where ePHI can be accessed.", addr=True)
hip("clearance", "I", "Workforce clearance", "164.308(a)(3)(ii)(B)",
    "Implement procedures to determine that the access of a workforce member to electronic protected health information is appropriate.",
    r"clearance|(?:confirm|verify|determine|assess).{0,45}(?:need|appropriat) ;; workforce|employee|staff|role|access",
    "Determine whether each workforce member's ePHI access is appropriate.", addr=True)
hip("offboard", "I", "Access termination", "164.308(a)(3)(ii)(C)",
    "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends",
    r"revok|disabl|deactivat|terminat|remov ;; access|accounts?|credentials? ;; terminat|separat|offboard|employment ends|departure|no longer authoriz",
    "Address ending workforce ePHI access upon separation or an adverse clearance determination.", addr=True,
    bad=r"(?:retain|keep).{0,32}(?:access|account).{0,38}(?:after termination|after separation)|(?:access|accounts?) (?:will|shall) not be (?:revoked|disabled) (?:upon|after)")
hip("accessmgmt", "PI", "Information access management", "164.308(a)(4)(i)",
    "Implement policies and procedures for authorizing access to electronic protected health information that are consistent with the applicable requirements of subpart E of this part.",
    r"authoriz|approv|grant ;; access ;; privacy rule|subpart E|Privacy (?:Official|Officer)|e[ -]?phi",
    "Authorize ePHI access consistently with applicable Privacy Rule requirements.")
hip("clearing", "IB", "Clearinghouse isolation", "164.308(a)(4)(ii)(A)",
    "If a health care clearinghouse is part of a larger organization, the clearinghouse must implement policies and procedures that protect the electronic protected health information of the clearinghouse from unauthorized access by the larger organization.",
    r"clearinghouse ;; isolat|segregat|separat ;; unauthoriz|access",
    "If the district operates an organizational clearinghouse, isolate its ePHI from unauthorized access by the larger organization.",
    gate="clearing")
hip("grant", "I", "Granting access rights", "164.308(a)(4)(ii)(B)",
    "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.",
    r"grant|provision|approv ;; access|permission|right ;; roles?|workstation|systems?|e[ -]?phi|users?",
    "Specify how ePHI access rights are granted.", addr=True)
hip("modify", "I", "Access establishment and modification", "164.308(a)(4)(ii)(C)",
    "establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.",
    r"roles?|access|permission ;; establish|grant|provision ;; document|record ;; review|recertif ;; modify|chang|adjust",
    "Address establishing, documenting, reviewing, and modifying access rights under the access-authorization policy.", addr=True)
hip("training", "SIXW", "Security awareness and training", "164.308(a)(5)(i)",
    "Implement a security awareness and training program for all members of its workforce (including management).",
    r"secur(?:ity|ing) ;; train|educat|awareness ;; (?:all|every|entire).{0,40}(?:workforce|employee|staff|personnel)|including management",
    "Provide security awareness training for the entire workforce, including management.")
hip("reminders", "S", "Security reminders", "164.308(a)(5)(ii)(A)",
    "(A) Security reminders (Addressable). Periodic security updates.",
    r"secur(?:ity|ing) ;; update|reminder|bulletin ;; period|regular|monthly|quarterly|annual|weekly|ongoing",
    "Address periodic security updates to the workforce.", addr=True)
# The security reminders line alone is seven whitespace-delimited words; this
# supporting span from the standard also covers the training program.
CITATIONS["reminders"] = CITATIONS["training"]
hip("malware", "WX", "Malicious software safeguards", "164.308(a)(5)(ii)(B)",
    "Protection from malicious software (Addressable). Procedures for guarding against, detecting, and reporting malicious software.",
    r"malware|malicious software|antivirus ;; prevent|guard|protect ;; detect|identif ;; report|escalat",
    "Address guarding against, detecting, and reporting malicious software.", addr=True)
hip("loginmonitor", "IA", "Log-in monitoring", "164.308(a)(5)(ii)(C)",
    "Log-in monitoring (Addressable). Procedures for monitoring log-in attempts and reporting discrepancies.",
    r"log[ -]?in|sign[ -]?in ;; monitor|review|detect ;; report|alert|escalat",
    "Address monitoring log-in attempts and reporting discrepancies.", addr=True)
hip("password", "I", "Password management", "164.308(a)(5)(ii)(D)",
    "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords.",
    r"password|passphrase ;; creat|set|issu ;; chang|reset|rotat ;; safeguard|protect|confidential|not shar|never shar",
    "Address password creation, changes, and safeguarding; do not infer a mandatory numerical password setting from the excerpt.", addr=True)
cite("incidentdef", H, "45 CFR Part 164, Security Rule definitions excerpt",
     "Security incident means the attempted or successful unauthorized access, use, disclosure, modification, or destruction of information or interference with system operations in an information system.")
hip("incident", "XN", "Security incident identification and response", "164.308(a)(6)(ii)",
    "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    r"suspect|attempt|potential ;; incident ;; identify|detect|triag|report ;; respond|response|contain|investigat",
    "Identify and respond to suspected as well as known security incidents, including unauthorized attempts that meet the definition.",
    bad=r"only (?:confirmed|successful) (?:security )?incidents?.{0,38}(?:respond|investigat|report|record)|do not (?:respond to|investigate|report) (?:suspected|attempted)",
    also="incidentdef", severity="high")
hip("mitigation", "X", "Incident mitigation", "164.308(a)(6)(ii)",
    "mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    r"mitigat|reduc|limit ;; harm|impact|effect ;; incident|breach",
    "Mitigate harmful effects of known security incidents to the extent practicable.")
hip("incioutcome", "XA", "Record incidents and outcomes", "164.308(a)(6)(ii)",
    "harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    r"document|record|log|retain ;; incident ;; outcome|resolution|disposition|result|closure",
    "Document security incidents and their outcomes.")
hip("contingency", "C", "Contingency plan for emergencies affecting ePHI systems", "164.308(a)(7)(i)",
    "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information.",
    r"emergenc|disaster|outage|system failure ;; activat|respond|invoke|declares?|implement|executes? ;; plan|procedur|downtime",
    "Establish and implement as needed procedures for emergencies affecting systems containing ePHI.")
hip("backup", "DC", "Exact, retrievable ePHI backups", "164.308(a)(7)(ii)(A)",
    "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
    r"back.?up|copies|copy ;; exact|identical|bit.for.bit|complete and accurate ;; retriev|restor|recover ;; e[ -]?phi|protected health information|patient data",
    "Create and maintain exact, retrievable copies of ePHI.",
    bad=r"backups? (?:are|will be) (?:not retrievable|permanently unrecoverable)|(?:no|do not make) (?:e[ -]?phi|patient data) backup",
    severity="high")
hip("restore", "CD", "Disaster recovery and restoring lost data", "164.308(a)(7)(ii)(B)",
    "Disaster recovery plan (Required). Establish (and implement as needed) procedures to restore any loss of data.",
    r"restor|recover ;; lost|loss|disaster|outage|systems? failures? ;; data|e[ -]?phi|records?",
    "Specify procedures to restore lost data and implement them as needed.", also="backup")
hip("emode", "C", "Emergency mode operations", "164.308(a)(7)(ii)(C)",
    "procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
    r"emergency mode|during (?:an )?emergenc|downtime ;; continu|maintain ;; critical|essential ;; e[ -]?phi|confidential|secur|safeguard",
    "Maintain critical processes that protect ePHI security during emergency operations.")
hip("contest", "CD", "Contingency testing and revision", "164.308(a)(7)(ii)(D)",
    "Testing and revision procedures (Addressable). Implement procedures for periodic testing and revision of contingency plans.",
    r"test|exercise|drill ;; revis|updat|modif|corrective ;; periodic|regular|annual|monthly|quarterly|every|schedule",
    "Address periodic testing and revision of contingency plans.", addr=True)
hip("criticality", "CD", "Applications and data criticality", "164.308(a)(7)(ii)(E)",
    "Applications and data criticality analysis (Addressable). Assess the relative criticality of specific applications and data in support of other contingency plan components.",
    r"criticality|prioriti[sz]|tier ;; assess|analy[sz]|classif|rank ;; application|systems? ;; data|datasets?",
    "Assess the relative criticality of applications and data for contingency planning.", addr=True)
hip("evaluate", "IXCD", "Technical and nontechnical evaluations", "164.308(a)(8)",
    "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information",
    r"evaluat|assess ;; technical ;; nontechnical|non.technical ;; periodic|regular|annual|schedule ;; environmental|operational change",
    "Evaluate the program technically and nontechnically on a periodic basis and in response to relevant changes.")
hip("maintain", "SIAXWDC", "Maintain safeguards and update documentation", "164.306(e)",
    "review and modify the security measures implemented under this subpart as needed to continue provision of reasonable and appropriate protection of electronic protected health information, and update documentation of such security measures",
    r"review ;; modify|revis|update ;; safeguard|policy|control|security measures ;; document|record",
    "Review and modify safeguards as needed and update related documentation.")
hip("facility", "W", "Facility access controls", "164.310(a)(1)",
    "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed.",
    r"facilit|premises|server room ;; physical|badge|door|lock ;; restrict|limit|only authoriz|validat",
    "Limit physical access to ePHI systems and their facilities while allowing properly authorized access.")
hip("facilityemer", "WC", "Emergency facility access", "164.310(a)(2)(i)",
    "procedures that allow facility access in support of restoration of lost data under the disaster recovery plan and emergency mode operations plan in the event of an emergency.",
    r"physical|facilit|server room ;; access|entry ;; disaster|recover|emergenc|restor",
    "Address facility access to support disaster recovery and emergency operation.", addr=True)
hip("facilityplan", "W", "Facility security plan", "164.310(a)(2)(ii)",
    "Implement policies and procedures to safeguard the facility and the equipment therein from unauthorized physical access, tampering, and theft.",
    r"facilit|premises|equipment ;; theft|tamper ;; unauthorized|physical|restrict|lock",
    "Address physical safeguards against unauthorized access, tampering, and theft.", addr=True)
hip("visitors", "W", "Facility access validation", "164.310(a)(2)(iii)",
    "Implement procedures to control and validate a person's access to facilities based on their role or function, including visitor control, and control of access to software programs for testing and revision.",
    r"visitor|escort ;; badge|role|function|validat|sign.in|verify ;; access|entry|facilit",
    "Address role-based facility access validation, visitor controls, and software access for testing and revision.", addr=True)
hip("facilitylog", "W", "Facility security maintenance records", "164.310(a)(2)(iv)",
    "Implement policies and procedures to document repairs and modifications to the physical components of a facility which are related to security (for example, hardware, walls, doors, and locks).",
    r"document|log|record ;; repair|modificat|maintenan ;; lock|door|wall|physical security",
    "Address recording repairs and changes to security-related physical components.", addr=True)
hip("wsuse", "W", "Proper workstation use and surroundings", "164.310(b)",
    "the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation",
    r"workstation|desktop|laptop ;; work purposes|authorized functions?|approved (?:functions?|tasks?|uses?)|job duties|business use|patient care ;; location|screen|placement|public view|private area|physical surroundings",
    "Specify proper workstation functions, how to perform them, and appropriate physical surroundings.")
hip("wssecure", "W", "Physical workstation safeguards", "164.310(c)",
    "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
    r"workstation|desktop|laptop ;; physical|cable lock|secured room|locked office|privacy screen ;; authoriz|restrict|lock|secure",
    "Apply physical safeguards that restrict all ePHI workstations to authorized users.")
hip("movement", "W", "Device and media movement", "164.310(d)(1)",
    "govern the receipt and removal of hardware and electronic media that contain electronic protected health information into and out of a facility, and the movement of these items within the facility.",
    r"devices?|hardware|media|equipment ;; receiv|receipt|check.in|enter ;; remov|check.out|off.site|transport ;; movement|transfer|relocat",
    "Control receipt, removal, and internal movement of ePHI hardware and media.")
hip("disposal", "WR", "Final disposition of ePHI and media", "164.310(d)(2)(i)",
    "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
    r"destr|dispos|decommission|sanitiz ;; electronic|e[ -]?phi|hard drives?|media|storage devices?",
    "Specify secure final disposition of ePHI and the hardware or media on which it resides.",
    bad=r"(?:discard|sell|donate|dispose of).{0,60}(?:with e[ -]?phi intact|without (?:wiping|sanitizing|removing e[ -]?phi))")
hip("reuse", "WR", "Remove ePHI before media reuse", "164.310(d)(2)(ii)",
    "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
    r"wip|eliminat|remov|sanitiz|eras ;; re[ -]?us|repurpos|redeploy",
    "Remove ePHI before electronic media are reused.",
    bad=r"re[ -]?us\w*.{0,55}without (?:first )?(?:wip|sanitiz|eras|remov).{0,25}(?:e[ -]?phi|media|data)")
hip("inventory", "W", "Device and media accountability", "164.310(d)(2)(iii)",
    "Maintain a record of the movements of hardware and electronic media and any person responsible therefore.",
    r"track|log|register|record ;; mov|transfer|check.out ;; custod|responsib|person|assignee",
    "Address recording equipment and media movements and the responsible person.", addr=True)
hip("pretravel", "WD", "Copy before equipment movement when needed", "164.310(d)(2)(iv)",
    "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment.",
    r"backup|back up|copy ;; before|prior ;; mov|transport|relocat ;; exact|identical|retriev|recover",
    "Address making a retrievable exact ePHI copy before equipment movement when needed.", addr=True)
hip("techaccess", "IW", "Technical access restriction", "164.312(a)(1)",
    "allow access only to those persons or software programs that have been granted access rights as specified in § 164.308(a)(4).",
    r"access ;; restrict|limit|only|deny ;; roles?|authoriz|grant|permission ;; technical|system|provision|configur|enforce",
    "Enforce granted access rights in ePHI systems for users and software acting on them.")
hip("unique", "IWA", "Unique user identification", "164.312(a)(2)(i)",
    "Assign a unique name and/or number for identifying and tracking user identity.",
    r"unique|individual|distinct|one per ;; user (?:ID|identifier|name)|username|account|log[ -]?in ;; assign|issu|must|shall|require|each|provision",
    "Assign a distinct name or number for each user so that activity is traceable to that user.",
    bad=r"(?:staff|users|employees|workforce|nurses) (?:may|can|must|shall|will) (?:all )?(?:share|use (?:a|the|one) (?:shared|common|generic|same)) (?:a |the )?(?:user ?(?:ID|name)|log[ -]?in|account|credentials?)|(?:shared|generic|common) (?:accounts?|log[ -]?ins?|user ?IDs?) (?:are|is) (?:allowed|permitted|required)|(?:do|shall|will) not assign (?:unique|individual)",
    severity="high", also="auditcontrols")
hip("emergencyaccess", "IC", "Emergency access procedure", "164.312(a)(2)(ii)",
    "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.",
    r"break.glass|emergency access|access.{0,40}(?:during|in an) emergenc ;; authoriz|obtain|activat|enable|grant|request|provision|approv",
    "Provide a procedure for obtaining needed ePHI during an emergency.")
hip("logoff", "IW", "Automatic logoff", "164.312(a)(2)(iii)",
    "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
    r"auto(?:matic\w*|[- ])? ;; log[ -]?(?:off|out)|terminat.{0,40}session ;; inactivity|idle|timeout|time.out|minutes",
    "Address automatically ending electronic sessions after a preset inactive interval.", addr=True)
hip("encrypt", "IWD", "Encryption and decryption", "164.312(a)(2)(iv)",
    "Encryption and decryption (Addressable). Implement a mechanism to encrypt and decrypt electronic protected health information.",
    r"encrypt ;; e[ -]?phi|workstation|device|media|back.?up|data|disk ;; require|must|shall|deploy|configur|using|use|enabled|encrypted|AES",
    "Address encryption and decryption of ePHI.", addr=True)
hip("auditcontrols", "AI", "Record and examine ePHI system activity", "164.312(b)",
    "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
    r"audit|logs?|logging ;; record|captur|generat|enable|collect ;; activity|access|events?|transactions?|actions?",
    "Use mechanisms to record activity in ePHI systems and support examination of that activity.",
    bad=r"(?:audit |activity )?logs? (?:are|is|will be) (?:disabled|not (?:captured|recorded|retained))|(?:do|shall|will) not (?:record|log) (?:e[ -]?phi|user|access|system) activit",
    severity="high", also="reviewlogs")
hip("integrity", "ID", "Protect ePHI integrity", "164.312(c)(1)",
    "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction.",
    r"e[ -]?phi|protected health information|patient data ;; checksum|immutab|integrity|unauthori[sz]ed (?:alter|modif|destr)|improper (?:alter|destr) ;; protect|validat|verif|prevent|restrict|checksum|immutab",
    "Protect ePHI from improper alteration or destruction.")
hip("dataverify", "ID", "Authenticate ePHI integrity", "164.312(c)(2)",
    "Implement electronic mechanisms to corroborate that electronic protected health information has not been altered or destroyed in an unauthorized manner.",
    r"verif|corroborat|validat|compare ;; checksums?|hash|digital signature|integrity check|authenticat.{0,40}data ;; data|e[ -]?phi|file|backup",
    "Address electronic means to corroborate that ePHI has not been altered or destroyed without authorization.", addr=True)
hip("auth", "I", "Person or entity authentication", "164.312(d)",
    "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
    r"verif\w*.{0,42}identit|authenticat|multi.factor|\bMFA\b|single sign.on ;; user|identity|person|entity|credentials|access|login|sign.in ;; require|must|shall|verif|check|validat|uses?|enforce|perform",
    "Verify the identity of persons and entities seeking ePHI access.",
    bad=r"(?:no authentication|no identity verification) (?:is )?(?:needed|required)|(?:can|may) access (?:e[ -]?phi|patient records) without authenticat",
    severity="high")
hip("transmit", "IWD", "Transmission security", "164.312(e)(1)",
    "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network.",
    r"transmi|in transit|over (?:a |the )?network ;; e[ -]?phi|protected health|patient (?:data|records)|backup ;; encrypt|\bTLS\b|\bVPN\b|secure channel|protect",
    "Protect ePHI against unauthorized access during electronic transmission.")


# Business associate agreements, policy administration, and breach response.
cite("ba_priv", O, "78 FR 5566, preamble, response to other public comments",
     "Business associates are required to report to covered entities any security incidents or uses or disclosures of protected health information not provided for by their business associate agreements, which include but are broader than breaches")
hip("bawritten", "B", "Written ePHI safeguarding assurances", "164.308(b)(3)",
    "through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a).",
    r"(?:this|written|execute|sign|enter into).{0,60}(?:agreement|contract|arrangement)|signed BAA ;; safeguard|protect|security rule|164\.314",
    "Document satisfactory ePHI safeguarding assurances in a written contract or other qualifying arrangement.",
    bad=r"(?:oral|verbal) (?:assurance|agreement).{0,35}(?:is sufficient|will suffice)|no written (?:agreement|contract) (?:is )?required",
    also="contract")
hip("subassurance", "B", "Subcontractor safeguarding assurances", "164.308(b)(2)",
    "obtains satisfactory assurances, in accordance with § 164.314(a), that the subcontractor will appropriately safeguard the information.",
    r"subcontractor ;; writt|contract|agreem ;; safeguard|same (?:restrictions|requirements|obligations)|security rule|164\.314|comply",
    "Require the business associate to obtain written safeguarding assurances from ePHI-handling subcontractors.", also="subcontract")
cite("contract", O, "45 CFR 164.314(a)(2)(i), 2013 amendatory text",
     "Business associate contracts. The contract must provide that the business associate will—")
# Use a contiguous lead-in and subparagraph with a sufficient word count.
CITATIONS["contract"] = (O, "45 CFR 164.314(a)(2)(i)(A)–(B), 2013 amendatory text",
    "(A) Comply with the applicable requirements of this subpart;\n\n(B) In accordance with § 164.308(b)(2), ensure that any subcontractors that create, receive, maintain, or transmit electronic protected health information on behalf of the business associate")
rule("basecurity", "B", "Business associate Security Rule compliance", O, "45 CFR 164.314(a)(2)(i)(A)",
     CITATIONS["contract"][2],
     r"business associate|vendor ;; shall|must|agree|required ;; security rule|subpart C|applicable (?:hipaa )?security requirements",
     "Require the business associate to comply with applicable Security Rule requirements.")
rule("subcontract", "B", "Flow down Security Rule obligations", O, "45 CFR 164.314(a)(2)(i)(B)",
     "agree to comply with the applicable requirements of this subpart by entering into a contract or other arrangement that complies with this section; and",
     r"subcontractor ;; contract|writt|agreem ;; same (?:security|restrictions|requirements|obligations)|(?:comply|compliance).{0,55}(?:security rule|subpart C|164\.314)",
     "Flow applicable Security Rule requirements down in compliant contracts or arrangements to ePHI-handling subcontractors.",
     bad=r"subcontractors? (?:are|shall be) exempt from.{0,30}(?:security|safeguard)|(?:no|not require).{0,30}subcontractor.{0,30}(?:agreement|safeguard)",
     also="subassurance")
cite("otherba", O, "45 CFR 164.314(a)(2)(ii)",
     "The covered entity is in compliance with paragraph (a)(1) of this section if it has another arrangement in place that meets the requirements of § 164.504(e)(3).")
rule("bareport", "BXN", "Business associate reporting to the covered entity", O, "45 CFR 164.314(a)(2)(i)(C)",
     "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured electronic protected health information as required by § 164.410.",
     r"report|notif ;; covered entity|district|hospital ;; security incidents? ;; breach ;; business associate|vendor|becomes aware",
     "Require reporting of security incidents and unsecured ePHI breaches to the covered entity; do not limit reporting to breaches.",
     bad=r"(?:business associate|vendor).{0,60}(?:report|notif)\w*.{0,30}only (?:confirmed |unsecured |reportable )?breaches?|security incidents that are not breaches (?:need not|do not have to) be reported",
     severity="high", also="ba_priv")
rule("bauses", "B", "Report noncontractual uses or disclosures", O, "78 FR 5566, preamble, response to other public comments",
     CITATIONS["ba_priv"][2],
     r"report|notif ;; use|disclos ;; not (?:provided|permit|authoriz)|impermissible|unauthorized ;; covered entity|district|hospital",
     "Address reporting uses or disclosures outside the agreement as well as security incidents and breaches.", also="bareport")
rule("polchange", "P", "Document and implement policy changes", O, "45 CFR 164.316(a)",
     "A covered entity or business associate may change its policies and procedures at any time, provided that the changes are documented and are implemented in accordance with this subpart.",
     r"changes|revision|updates ;; document|record|version ;; implement|communicat|effective",
     "Document and implement changes to Security Rule policies in accordance with the Security Rule.")
rule("minimum", "P", "Minimum necessary access and disclosures", O, "78 FR 5566, preamble, minimum necessary discussion",
     "The Privacy Rule requires covered entities to determine and define in their policies",
     r"minimum necessary|least amount ;; limit|restrict|only|reduce ;; access|uses?|disclos",
     "Define how the minimum necessary standard applies to applicable uses and disclosures and to workforce roles.",
     bad=r"(?:all staff|all workforce|every employee) (?:may|can|shall) access (?:all|any) (?:PHI|patient records) (?:regardless|without regard)",
     severity="high")
cite("minexplain", O, "78 FR 5566, preamble, minimum necessary discussion",
     "carry out their duties and to disclose an amount of protected health information reasonably necessary to achieve the purpose of a disclosure.")
cite("breachdef", O, "45 CFR 164.402, definition of breach",
     "the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.")
cite("breachex", O, "45 CFR 164.402(1)(i)",
     "use was made in good faith and within the scope of authority and does not result in further use or disclosure in a manner not permitted under subpart E of this part.")
cite("breachex2", F2, "89 FR 12472, preamble, HIPAA breach exceptions",
     "the covered entity or business associate making the disclosure has a good faith belief that the unauthorized person to whom the impermissible disclosure was made, would not reasonably have been able to retain the")
rule("presume", "NX", "Presume breach unless the applicable standard rebuts it", O,
     "78 FR 5566, preamble, response to other public comments",
     "a breach unless it can be determined through a risk assessment that there is a low probability that the data may be compromised.",
     r"presum|assum|treat.{0,45}as (?:a )?breach ;; low probability ;; compromis ;; risk assess",
     "Presume breach for impermissible uses or disclosures unless an applicable definition exception applies or a risk assessment shows a low probability of compromise.",
     bad=r"(?:significant|substantial|serious|actual) (?:risk of |financial |reputational )?harm.{0,55}(?:required|threshold|must|before)|(?:no breach|not a breach) unless.{0,55}(?:harm|proven compromise)|(?:only|solely) (?:if|when).{0,45}(?:actual harm|risk of harm)",
     severity="high", also="breachdef breachex breachex2")
rule("nobatchwait", "N", "Start the federal clock at knowledge, not confirmation", O,
     "78 FR 5566, preamble, response to other public comments on breach notice",
     "the clock for notifying individuals of breaches begins upon knowledge of the incident, even",
     r"discovery|know(?:n|ledge)|becomes? aware|learns? of ;; clock|deadline|calculat|begins?|start|without unreasonable delay|notify|notification ;; breach|incident",
     "Do not wait for confirmation, risk-assessment completion, or agreement with a vendor to start the federal notification clock.",
     bad=r"(?:clock|deadline|notice period).{0,55}(?:begins?|starts?|runs?|measured).{0,42}(?:after|upon|from|when).{0,36}(?:confirm|final determination|complet\w* (?:the |our |a )?(?:investigation|risk assess))|(?:wait|defer|delay).{0,30}(?:until|pending).{0,45}(?:recover\w*.{0,10}(?:laptop|computer)|risk assess\w* (?:is )?complete)",
     severity="high", also="presume")
rule("recipients", "N", "Federal breach notice recipients", F2,
     "89 FR 12472, preamble, HIPAA Breach Notification Rule",
     "the Secretary, and in some cases the media, following a “breach” of unsecured PHI.",
     r"affected (?:individuals|patients|persons)|notif\w*.{0,32}patients ;; HHS|(?:the )?Secretary|OCR ;; media|press",
     "Provide for notifying affected people, the HHS Secretary, and the media when applicable; the excerpt does not supply all thresholds and deadlines.",
     bad=r"(?:never|will not|shall not) notify (?:affected patients|affected individuals|HHS|the Secretary|(?:the )?media)|notify only (?:the )?(?:hospital|district|board|affected individuals)",
     severity="high", also="bareport")
rule("proof", "NX", "Document risk decisions and proof of notification", O,
     "78 FR 5566, preamble discussing 45 CFR 164.414 and 164.530(j)(1)(iv)",
     "This includes documentation that all required notifications have been provided or that no breach occurred and",
     r"document|retain|record|preserve ;; notices?|notifications? ;; risk assess|no breach|not required|non.notif",
     "Maintain evidence that required notices were given, or documentation supporting the conclusion that notification was unnecessary.",
     severity="high", also="presume")
rule("breachtraining", "N", "Train the workforce in breach procedures", O,
     "78 FR 5566, preamble discussing 45 CFR 164.414",
     "policies and procedures for reporting, analyzing, and documenting a possible breach of unsecured protected health information.",
     r"train|educat ;; workforce|staff|employees ;; breach ;; report|document|analy",
     "Train staff to recognize, report, analyze, and document possible breaches, as discussed in the preamble.")


# Texas breach provisions. The beginning of subsection (b) and the AG provision are absent.
cite("tx60exceptions", TXB, "Sec. 521.053(b), excerpt",
     "except as provided by Subsection (d) or as necessary to determine the scope of the breach and restore")
rule("tx60", "N", "Texas affected-person notice: 60-day outer limit", TXB, "Sec. 521.053(b), excerpt",
     "later than the 60th day after the date on which the person determines that the breach occurred, except as provided by Subsection (d)",
     r"notif|notice ;; affected (?:individuals|persons|residents|patients)|individuals?|residents?|patients?",
     "If § 521.053(b) applies, use its 60-day limit measured from determination, subject to the exceptions visible in the excerpt. Keep this obligation distinct from HIPAA.",
     context=r"texas|521\.053|state law|sensitive personal information|determin\w*.{0,35}(?:breach|occur)",
     value="tx60", severity="high", also="tx60exceptions nobatchwait")
rule("txowner", "BNX", "Immediate Texas notice to owner or license holder", TXB, "Sec. 521.053(c)",
     "shall notify the owner or license holder of the information of any breach of system security immediately after discovering the breach",
     r"owner|license[e ]|licensor ;; report|notif ;; immediat|at once ;; discover|aware",
     "If the district or contracting party maintains covered computerized data it does not own, notify the owner or license holder immediately after discovery when unauthorized acquisition occurred or is reasonably believed.",
     bad=r"(?:no|not) (?:need to )?notif\w*.{0,22}(?:owner|license holder)|(?:notif\w*.{0,48}(?:owner|license holder)|(?:owner|license holder).{0,48}notif\w*).{0,32}(?:within|after) (?:[1-9]\d*|one|two|three|five|ten|thirty|sixty) (?:business |calendar )?(?:days?|weeks?)",
     gate="owner", also="bareport txstay")
rule("txstay", "N", "Texas law-enforcement delay and resumption", TXB, "Sec. 521.053(d)",
     "at the request of a law enforcement agency that determines that the notification will impede a criminal investigation.",
     r"delay|defer|hold ;; law enforcement|police ;; request ;; imped|compromis|interfer ;; resum|as soon|clearance|lift",
     "For a § 521.053(d) delay, require the agency request and determination, then notify as soon as the agency determines notice will not compromise the investigation.",
     bad=r"(?:delay|defer|withhold).{0,50}(?:notice|notification).{0,35}(?:all|any) (?:police|criminal) investigations?",
     also="txresume")
cite("txresume", TXB, "Sec. 521.053(d)",
     "The notification shall be made as soon as the law enforcement agency determines that the notification will not compromise the investigation.")
rule("txnotice", "N", "Texas direct notice methods", TXB, "Sec. 521.053(e)(1)–(2)",
     "(1) written notice at the last known address of the individual;\n\n(2) electronic notice, if the notice is provided in accordance with 15 U.S.C. Section 7001; or",
     r"written notice.{0,60}last known address|(?:electronic|email) notice.{0,62}(?:7001|e.sign)|(?:7001|e.sign).{0,62}electronic notice",
     "If this Texas provision governs, identify last-known-address written notice, compliant electronic notice, or an applicable statutory substitute method.",
     also="txsub")
rule("txsub", "N", "Texas substitute notice eligibility", TXB, "Sec. 521.053(f)",
     "the cost of providing notice would exceed $250,000, the number of affected persons exceeds 500,000, or the person does not have sufficient contact information",
     r"substitute notice|alternative notice|website posting|statewide media ;; exceed.{0,15}\$250,000|more than \$250,000|exceed.{0,15}500,000|more than 500,000|insufficient contact|not have sufficient contact",
     "Use § 521.053(f) only when cost would exceed $250,000, affected people exceed 500,000, or contact data are insufficient.",
     bad=r"substitute notice.{0,90}(?:at least \$250,000|at least 500,000|regardless of (?:cost|the number|contact information))",
     gate="subnotice", value="subnotice", also="txsubmethod")
cite("txsubmethod", TXB, "Sec. 521.053(f)(1)–(3)",
     "electronic mail, if the person has electronic mail addresses for the affected persons;\n\n(2) conspicuous posting of the notice on the person's website; or\n\n(3) notice published in or broadcast on major statewide media.")
rule("txsubmeans", "N", "Texas substitute notice methods", TXB, "Sec. 521.053(f)(1)–(3)",
     CITATIONS["txsubmethod"][2],
     r"conspicuous.{0,45}(?:website|web site)|(?:major statewide media)|(?:electronic mail|e.mail).{0,50}(?:has|available).{0,20}(?:email|addresses)",
     "If eligible, use a method stated in the excerpt: email where addresses exist, conspicuous website posting, or publication or broadcast on major statewide media.",
     gate="subnotice")
rule("txotherstate", "N", "Options for qualifying out-of-state residents", TXB, "Sec. 521.053(b-1)",
     "may be provided under that state's law or under Subsection (b).",
     r"out.of.state|another state|other states?|non.texas ;; resident ;; that state.s law|applicable state law|521\.053|subsection \(b\)",
     "For a resident of another state with the specified notice law, § 521.053(b-1) allows notice under that state's law or subsection (b).",
     gate="otherstate")
rule("txownproc", "N", "Texas use of own notice procedures", TXB, "Sec. 521.053(g)",
     "that complies with the timing requirements for notice under this section complies with this section if the person notifies affected persons in accordance with that policy.",
     r"our own|own notification|internal notice|district.s notification procedures ;; comply|applicable|meet ;; statutory timing|deadlines|timing requirements|521\.053",
     "Do not use an internal notification procedure to displace statutory timing or actual notice to affected persons.",
     gate="ownproc", also="tx60")


# CAH records and public records schedules.
rule("cahsys", "R", "Written CAH clinical records system", CAH, "42 CFR 485.638(a)(1)–(2)",
     "The CAH maintains a clinical records system in accordance with written policies and procedures.\n\n(2) The records are legible, complete, accurately documented, readily accessible, and systematically organized.",
     r"clinical|health|medical ;; records? ;; legib ;; complete|accura ;; accessib ;; organiz|index",
     "Maintain a written CAH clinical records system with legible, complete, accurate, accessible, systematically organized records.")
rule("cahlead", "R", "Designated professional records lead", CAH, "42 CFR 485.638(a)(3)",
     "A designated member of the professional staff is responsible for maintaining the records and for ensuring that they are completely and accurately documented, readily accessible, and systematically organized.",
     r"designat|assign|responsib ;; professional staff|health information manager|records (?:manager|officer|director)|HIM director ;; maintain|record|document",
     "Designate a professional staff member accountable for maintaining and organizing complete, accurate, accessible records.")
rule("cahcontent1", "R", "CAH chart content: identity, consent, and care summary", CAH, "42 CFR 485.638(a)(4)(i)",
     "Identification and social data, evidence of properly executed informed consent forms, pertinent medical history, assessment of the health status and health care needs of the patient, and a brief summary of the episode, disposition,",
     r"identif|demograph|social data ;; consent ;; history|assessment ;; summari|summary|disposition|instructions",
     "Specify applicable identifiers and social data, executed consents, history and assessment, episode summary, disposition, and instructions.")
rule("cahcontent2", "R", "CAH chart content: examinations and results", CAH, "42 CFR 485.638(a)(4)(ii)",
     "Reports of physical examinations, diagnostic and laboratory test results, including clinical laboratory services, and consultative findings;",
     r"physical exam ;; diagnost|laborator|lab results ;; consult",
     "Specify examination and diagnostic/laboratory reports and consultative findings as applicable.")
rule("cahcontent3", "R", "CAH chart content: orders and treatment documentation", CAH, "42 CFR 485.638(a)(4)(iii)",
     "All orders of doctors of medicine or osteopathy or other practitioners, reports of treatments and medications, nursing notes and documentation of complications, and other pertinent information necessary to monitor the patient's progress,",
     r"orders? ;; treatment|medicat ;; nursing notes? ;; complication|progress",
     "Specify practitioner orders, treatment and medication reports, nursing notes, complications, and information needed to monitor progress.")
rule("cahsign", "R", "Dated professional signatures", CAH, "42 CFR 485.638(a)(4)(iv)",
     "Dated signatures of the doctor of medicine or osteopathy or other health care professional.",
     r"dated|date and time|date.{0,32}sign ;; sign|authenticat ;; clinician|physician|doctor|provider|practitioner|professional",
     "Require applicable dated signatures of the doctor or other health care professional.")
rule("cahprotect", "PRWDC", "Safeguard CAH clinical records", CAH, "42 CFR 485.638(b)(1)",
     "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use.",
     r"confidential|unauthoriz ;; safeguards?|protect|restrict|prevent ;; loss|destr|back.?up",
     "Maintain confidentiality and safeguards against loss, destruction, and unauthorized use of CAH record information.",
     also="cia")
rule("cahrelease", "PR", "CAH use, removal, and release of records", CAH, "42 CFR 485.638(b)(2)",
     "Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information.",
     r"use ;; remov|transport|off.site ;; releas|disclos ;; records?|information",
     "Specify written controls for use and removal of CAH records and conditions for releasing information.")
rule("cahconsent", "PR", "Written consent for CAH releases not required by law", CAH, "42 CFR 485.638(b)(3)",
     "The patient's written consent is required for release of information not required by law.",
     r"written (?:consent|authorization) ;; release|disclos ;; required by law|unless (?:law|legally)|not mandated",
     "Require patient written consent for releases not required by law under the CAH text; have counsel reconcile particular disclosures with HIPAA, Part 2, and Texas law.",
     bad=r"(?:verbal|oral) consent.{0,35}(?:is sufficient|will suffice|is accepted).{0,45}(?:releas|disclos)|(?:releas|disclos)\w*.{0,35}records.{0,60}without (?:written )?consent.{0,40}(?:anyone|any purpose|on request)",
     severity="high", also="p2state")
rule("cahretain", "R", "CAH records: six years from last entry", CAH, "42 CFR 485.638(c)",
     "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding.",
     r"retai|retention|destr|purge|keep|preserv",
     "Retain CAH clinical records for at least six years from the last entry, and longer when required by state statute or when needed in a pending proceeding.",
     value="cah", severity="high", also="hold")
rule("hold", "RADC", "Public records holds and pending proceedings", HR, "Local Schedule HR, introductory retention instructions",
     "the action and the resolution of all issues that arise from it or until the expiration of the retention period of the record, whichever is later.",
     r"hold|suspend|not destroy|do not destroy|preserv ;; litigat|pending proceeding|claim ;; audit|administrative review ;; public information request|open records request|PIA request ;; whichever is later|later of|both.{0,50}(?:expir|resolv)|until.{0,65}resolv.{0,65}(?:and|plus).{0,30}(?:retention|expir)",
     "Suspend disposition for covered proceedings, claims, negotiations, audits, public information requests, administrative reviews and other actions until resolution and expiration of the retention period, whichever is later.",
     bad=r"(?:destroy|purge|delete|dispos\w*).{0,45}(?:regardless of|even (?:if|during)|despite).{0,35}(?:hold|litigation|audit|public information request)|(?:legal|litigation|records) holds? (?:do not|never) (?:apply|delay|suspend)",
     severity="high", also="holdstart cahretain")
cite("holdstart", HR, "Local Schedule HR, introductory retention instructions",
     "be destroyed if any litigation, claim, negotiation, audit, public information request, administrative review, or other action involving the record is initiated prior to the destruction of the record until the completion of")
rule("format", "RDC", "Maintain usable records regardless of medium", HR, "Local Schedule HR, introductory retention instructions",
     "record as described in this schedule must be retained, along with the hardware and software necessary to access the data, for the retention period assigned to the record, unless backup copies of the data generated from",
     r"retai|preserv|maintain ;; hardware ;; software ;; access|read|usab",
     "Keep covered electronic data and the hardware and software needed to access it throughout retention, unless qualifying paper or microfilm backup copies are kept for the period.",
     also="cia")
rule("official", "RA", "Identify the official record copy", HR, "Local Schedule HR, introductory retention instructions",
     "applies only to an official record as distinct from convenience or working copies created for informational purposes.",
     r"official (?:record|copy)|record copy ;; convenien|working cop|duplicate|designat",
     "Distinguish official records subject to retention from convenience and working copies; identify the office of record where several copies exist.",
     bad=r"(?:all|every) (?:backup|electronic) (?:copy|record).{0,50}(?:automatically exempt|not subject to retention)")
rule("together", "R", "Retention for inseparable combined records", HR, "Local Schedule HR, introductory retention instructions",
     "maintained together by a local government and are not severable, the combined record must be retained for the length of time of the component with the longest retention period.",
     r"insep|not severable|combined record|commingl ;; longest|maximum ;; retai|retention|keep",
     "Apply the longest component retention period to inseparable combined records.",
     bad=r"(?:inseparable|combined records?).{0,55}(?:shortest|earliest).{0,25}(?:retention|schedule)")
rule("hrclock", "R", "Local Schedule HR clocks", HR, "Local Schedule HR, introductory retention instructions",
     "Unless otherwise stated, the retention period for a record is in calendar years from the date of its creation.",
     r"calendar years ;; crea\w* ;; unless|except|otherwise stated|item.specifi",
     "Use the creation-date default only where the schedule does not state another trigger; track the last-entry rule for bound volumes where applicable.",
     bad=r"(?:all|every) (?:record|retention period).{0,50}(?:always|without exception).{0,35}(?:creation|created)",
     also="bound cahretain")
cite("bound", HR, "Local Schedule HR, introductory retention instructions",
     "bound volume of a type in which pages were not meant to be removed, the retention period, unless otherwise stated, dates from the date of last entry.")
cite("hrpart", HR, "Local Schedule HR, Part 2 retention note (b)",
     "be used for the records of a hospital owned, operated, or leased by a local government (see Part 3: Records of Local Public Hospitals).")
rule("hrmedicaid", "R", "Medicaid provider service records", HR, "Local Schedule HR, HR4750-12a",
     "5 years from date of service or until all audit questions, appeal hearings,",
     r"retai|retention|keep|preserv|destr|purge",
     "For HR4750-12a, track five years from service and the listed unresolved audit, appeal, investigation, and court events. Also honor the schedule's general destruction holds.",
     value="medicaid", gate="medicaid", severity="high", also="hold medicaidevents")
cite("medicaidevents", HR, "Local Schedule HR, HR4750-12a",
     "investigations, or court cases are resolved. | By regulation – 1 TAC 354.1004 and Texas Medicaid Provider Procedures Manual, Chapter 1.")
rule("rhc6", "R", "Freestanding RHC Medicaid records: six years", HR, "Local Schedule HR, HR4750-12b",
     "Freestanding Rural Health Clinics (RHCs). | 6 years. | By regulation – Texas Medicaid Provider Procedures Manual, Chapter 1.",
     r"retai|retention|keep|preserv|destr|purge",
     "Apply the six-year HR4750-12b minimum to applicable freestanding RHC Medicaid provider records.",
     value="rhc6", gate="free", severity="high", also="hold")
rule("rhc10", "R", "Hospital-based RHC Medicaid records: ten years", HR, "Local Schedule HR, HR4750-12c",
     "Hospital-based Rural Health Clinics (RHCs). | 10 years. | By regulation – Texas Medicaid Provider Procedures Manual, Chapter 1.",
     r"retai|retention|keep|preserv|destr|purge",
     "Apply the ten-year HR4750-12c minimum to applicable hospital-based RHC Medicaid provider records.",
     value="rhc10", gate="hospitalrhc", severity="high", also="hold")
rule("access", "RP", "Patient access to the designated record set", F2,
     "89 FR 12472, preamble discussing 45 CFR 164.524 and Part 2 records",
     "The HIPAA Privacy Rule established for an individual the right of access to their PHI in a designated record set.",
     r"patient|individual ;; right|request|provide|shall|may ;; access|copy|copies|inspect ;; designated record set|medical and billing",
     "Provide individuals access to their PHI in the designated record set. Scope includes covered Part 2 records created or received by the covered entity when in that set.",
     bad=r"(?:patients?|individuals?).{0,28}(?:may not|cannot|are not allowed to|have no right to) (?:access|inspect|obtain copies)|(?:never|under no circumstances).{0,26}(?:release|provide|permit access).{0,26}(?:own|part 2) records",
     severity="high", also="p2access")
rule("formataccess", "RP", "Readily producible requested form and format", FUTURE,
     "91 FR 74848, preamble describing existing 45 CFR 164.524(c)(2) and (3)",
     "if it is readily producible in such form and format.",
     r"requested (?:form|format)|(?:form|format) requested ;; readily producible|can (?:readily )?produce",
     "The final-rule preamble describes the existing requested-form-and-format obligation when readily producible. Do not treat the final rule's new clarification as already effective.",
     bad=r"(?:only|exclusively) (?:in )?(?:paper|printed copies|PDF|patient portal).{0,60}(?:regardless|even if).{0,45}(?:request|producible)",
     also="access")
# The two pieces below preserve the line break in the preamble.
CITATIONS["formataccess"] = (FUTURE, "91 FR 74848, preamble describing existing 45 CFR 164.524(c)(2) and (3)",
    "a covered entity must provide an individual with access to their PHI in the form and format requested by the individual, if\n\nit is readily producible in such form and format.")
cite("future", FUTURE, "91 FR 74848, preamble on requested form and format",
     "compliance with the Privacy Rule if other Federal or state law requires an entity to implement a technology or policy that has the effect of providing an individual with access to their PHI in a particular electronic")
cite("app", FUTURE, "91 FR 74848, preamble on personal health apps",
     "a personal health app or its developer, by definition, is not acting on behalf of or at the direction of a regulated entity, and therefore would not be subject")
cite("appsec", FUTURE, "91 FR 74848, preamble on risk of requested transmission mode",
     "on its systems when responding to requests for access under the Privacy Rule. Whether the individual's requested mode of transfer or transmission presents such an unacceptable level of risk to the covered entity's ePHI or")


# Part 2: distinguish program-specific duties from lawful-holder safeguards.
cite("p2state", P2, "42 CFR 2.20",
     "However, no state law may either authorize or compel any use or disclosure prohibited by the regulations in this part.")
cite("p2state2", P2, "42 CFR 2.20",
     "use or disclosure permitted under the regulations in this part is prohibited under state law, neither the regulations in this part nor the authorizing statute may be construed to authorize any violation of that")
cite("p2who", P2, "42 CFR 2.11",
     "Covered entity has the same meaning given that term in 45 CFR 160.103.")
cite("p2access", F2, "89 FR 12472, preamble, patient access discussion",
     "Privacy Rule access requirements. Generally, the HIPAA Privacy Rule gives individuals the right to access all of their PHI in a designated record set.")
rule("p2formal", "PRWXDC", "Part 2 formal safeguards", P2, "42 CFR 2.16(a)",
     "formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information and to protect against reasonably anticipated threats or hazards to the security of patient identifying information.",
     r"part 2|SUD (?:records?|information)|patient identifying information ;; safeguard|protect|restrict ;; threats?|unauthorized|hazards?",
     "A Part 2 program or lawful holder must have formal policies protecting identifying information against unauthorized use or disclosure and anticipated security threats.",
     gate="p2", also="p2state")
rule("p2paper", "PRW", "Part 2 paper movement and secure storage", P2, "42 CFR 2.16(a)(1)(i)(A) and (C)",
     "Maintaining such records in a secure room, locked file cabinet, safe, or other similar container, or storage facility when not in use;",
     r"paper|hard cop|printout ;; part 2|patient identifying|SUD ;; transfer|remov|transport ;; locked|secure room|safe|secure container",
     "Address transfer, removal, and secure storage of Part 2 paper records when not in use.", gate="p2", also="p2formal")
rule("p2paperaccess", "PRWI", "Part 2 access to paper records and storage areas", P2, "42 CFR 2.16(a)(1)(i)(D)",
     "Using and accessing workstations, secure rooms, locked file cabinets, safes, or other similar containers, and storage facilities that use or store such information; and",
     r"part 2|patient identifying|SUD ;; access|restrict|authoriz ;; secure rooms?|cabinets?|safes?|storage (?:areas?|facilit)|workstations?",
     "Address use of and access to relevant workstations, secure rooms, cabinets, safes, and storage areas.", gate="p2")
rule("p2paperdestroy", "PRW", "Part 2 paper destruction and sanitization", P2, "42 CFR 2.16(a)(1)(i)(B)",
     "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable;",
     r"shred|destr|sanitiz ;; paper|hard cop|printout ;; non.retriev|unreadable|irrecoverable ;; (?:hard cop|print).{0,25}media|ribbons?|drums?",
     "Destroy Part 2 paper records and sanitize associated hard-copy media so identifying information is not retrievable.",
     gate="p2", also="hold")
rule("p2deid", "PR", "Part 2 paper de-identification", P2, "42 CFR 2.16(a)(1)(i)(E)",
     "Rendering patient identifying information de-identified in accordance with the requirements of 45 CFR 164.514(b) such that there is no reasonable basis to believe that the information can be used to identify a particular patient.",
     r"de.identif ;; 164\.514|no reasonable basis ;; part 2|SUD|patient identifying",
     "Address de-identification consistent with 45 CFR 164.514(b), not merely removal of names.", gate="p2")
rule("p2electronic", "PRWI", "Part 2 electronic record lifecycle and access", F2, "42 CFR 2.16(a)(1)(ii)(A) and (C)",
     "(C) Using and accessing electronic records or other electronic media containing patient identifying information; and",
     r"electronic|media ;; part 2|SUD|patient identifying ;; creat|receiv ;; maintain|stor ;; transmit|send ;; authoriz|access",
     "Address creating, receiving, maintaining, transmitting, using, and accessing Part 2 electronic records.", gate="p2")
rule("p2ewipe", "PRWD", "Sanitize Part 2 electronic media", F2, "42 CFR 2.16(a)(1)(ii)(B)",
     "Destroying such records, including sanitizing the electronic media on which such records are stored, to render the patient identifying information non-retrievable;",
     r"electronic|media ;; sanitiz|secure eras|wipe ;; non.retriev|irrecoverable|unrecoverable",
     "Destroy Part 2 electronic records and sanitize electronic media to make their identifying information nonretrievable.",
     gate="p2", also="disposal hold")
rule("p2notify", "NX", "Part 2 program breach procedures", F2, "89 FR 12472, preamble, final discussion of 42 CFR 2.16(b)",
     "require part 2 programs to establish and implement policies and procedures for notification of breaches of unsecured part 2 records consistent with the",
     r"part 2|SUD ;; breach ;; notify|notif ;;164|HIPAA|unsecured",
     "A Part 2 program must implement procedures for notices of breaches of unsecured Part 2 records consistent with HIPAA breach notification. Do not infer that every lawful holder is a program.",
     gate="program", severity="high", also="recipients")
rule("p2complaint", "PR", "Part 2 patient complaints process and HHS route", P2, "42 CFR Part 2, complaints excerpt (a)–(b)",
     "A part 2 program must provide a process to receive complaints concerning the program's compliance with the requirements of this part.",
     r"complaint ;; accept|receiv|file|submit|contact ;; part 2|SUD ;; Secretary|HHS|OCR",
     "Provide a way to receive Part 2 complaints and recognize the right to file a complaint with the Secretary.", gate="program",
     also="p2complaintHHS")
cite("p2complaintHHS", P2, "42 CFR Part 2, complaints excerpt (b)",
     "A person may file a complaint to the Secretary for a violation of this part by a part 2 program, covered entity, business associate, qualified service organization, or lawful")
rule("p2rights", "PR", "Part 2 nonretaliation and no waiver", P2, "42 CFR Part 2, complaints excerpt (c)–(d)",
     "A part 2 program may not require patients to waive their right to file a complaint under this section or § 2.3 as a condition of the provision of treatment, payment, enrollment, or eligibility",
     r"no retaliat|not retaliat|non.retaliat|prohibit.{0,30}retaliat ;; no waiver|not require.{0,35}waiv|may not waive|never require.{0,35}waiv",
     "Do not intimidate, discriminate against, or retaliate against people exercising Part 2 rights, or require complaint waivers as a condition of care, payment, enrollment, or eligibility.",
     bad=r"(?:patients? (?:must|shall)|as a condition of (?:care|treatment|payment).{0,25}(?:must|shall)) waive.{0,42}(?:complaint|right to file)",
     gate="program", also="p2retaliation")
cite("p2retaliation", P2, "42 CFR Part 2, complaints excerpt (c)",
     "A part 2 program may not intimidate, threaten, coerce, discriminate against, or take other retaliatory action against any patient for the exercise by the patient of any right established, or for participation in any process")
rule("p2disclose", "PR", "Part 2 and state disclosure restrictions both matter", P2, "42 CFR 2.20",
     CITATIONS["p2state"][2],
     r"part 2 ;; state law|texas|public information ;; prohibited|must comply with both|not disclose|more restrictive|restricted",
     "Do not use state permission or compulsion to disclose information prohibited by Part 2, or Part 2 permission to bypass a state prohibition.",
     bad=r"(?:state law|Texas law|public information act).{0,40}(?:overrides|overrules|supersedes|takes precedence over).{0,22}part 2",
     severity="high", gate="p2", also="p2state2")
rule("p2close", "R", "Disposition on Part 2 discontinuation or acquisition", F2, "89 FR 12472, preamble on 42 CFR 2.19",
     "Section 2.19 requires a part 2 program to remove patient identifying information or destroy the records when a program discontinues services or is acquired by another program, unless patient consent is obtained or another law",
     r"discontinu|acqui|clos(?:e|ure|ing) ;; de.identif|remove.{0,35}identif|destr ;; consent ;; retain|retention|require.{0,25}law",
     "Address removal of identifiers or destruction on discontinuation or acquisition and exceptions for consent, required retention, and qualifying ISDEAA transactions.",
     gate="close", also="p2isdeaa p2cahext")
cite("p2isdeaa", P2, "42 CFR 2.19(a)(3)",
     "The part 2 program is transferred, retroceded, or reassumed pursuant to the Indian Self-Determination and Education Assistance Act (ISDEAA), 25 U.S.C. 5301 et seq., and its implementing regulations in 25 CFR part 900.")
cite("p2cahext", CAH, "42 CFR 485.638(c)",
     "and longer if required by State statute, or if the records may be needed in any pending proceeding.")
rule("closepaper", "R", "Discontinued Part 2 program: required paper retention", P2, "42 CFR 2.19(b)(1)",
     "Sealed in envelopes or other containers labeled as follows: “Records of [insert name of program] required to be maintained under [insert citation to statute, regulation, court order or other legal authority requiring that records",
     r"seal ;; label ;; citation|authority|statute|court order ;; responsib.{0,18}person|custodian ;; destr|sanitiz",
     "Seal and label retained paper records with program, authority and end date; sanitize print media, assign a responsible custodian, and destroy and sanitize as soon as practicable after required retention.",
     gate="closeret", also="closehard hold")
cite("closehard", P2, "42 CFR 2.19(b)(1)(i)(A)",
     "All hard copy media from which the paper records were produced, such as printer and facsimile ribbons, drums, etc., must be sanitized to render the data non-retrievable.")
rule("closeencrypt", "RDC", "Discontinued Part 2 program: encrypted electronic transfer", P2,
     "42 CFR 2.19(b)(2)(i)(A)–(B)",
     "Transferred to a portable electronic device with implemented encryption to encrypt the data at rest so that there is a low probability of assigning meaning without the use of a confidential process or key",
     r"transf|migrat ;; encrypt ;; at rest ;; access controls?|restrict.{0,30}key ;; portable|separate.{0,30}media|backup cop",
     "Transfer required electronic records to an encrypted portable device or to encrypted separate original and backup media, with key-access controls.", gate="closeret")
rule("closetime", "R", "Discontinued Part 2 program: sanitize old electronic media within one year", P2,
     "42 CFR 2.19(b)(2)(ii)",
     "Within one year of the discontinuation or acquisition of the program, all electronic media on which the patient records or patient identifying information resided prior to being transferred to the device specified in paragraph",
     r"sanitiz|wip|secure eras ;; former|prior|old|original|source|legacy|email|all electronic media",
     "Sanitize prior media, including relevant email and communications, within one year of discontinuation or acquisition. This is not permission to destroy the required retained copies.",
     value="closeyear", gate="closeret", severity="high", also="p2ewipe hold")
rule("closecustody", "R", "Discontinued Part 2 program: secure media custody and final sanitization", P2,
     "42 CFR 2.19(b)(2)(iii)–(v)",
     "The responsible person must store the decryption tools on a device or at a location separate from the data they are used to encrypt or decrypt.",
     r"seal|container ;; label ;; custodian|responsible person ;; decrypt ;; separate ;; sanitiz|destroy ;; expir|end of (?:the )?(?:required )?retention",
     "Seal and label media with reader equipment, protect it under a responsible person's custody, grant decryption access with tools stored separately, and sanitize after required retention as soon as practicable.",
     gate="closeret", also="closeend")
cite("closeend", P2, "42 CFR 2.19(b)(2)(v)",
     "As soon as practicable after the end of the required retention period specified on the label, the portable electronic device or the original and backup electronic media must be sanitized")
rule("p2audit", "APBR", "Part 2 audits and evaluations with identifying records", P2, "42 CFR 2.53(a)–(b)",
     "Maintain and destroy the patient identifying information in a manner consistent with the policies and procedures established under § 2.16;",
     r"audit|evaluat ;; writt ;; disclos|redisclos|use limitations ;; retain|destr|sanitiz",
     "Distinguish on-premises review without copies from copying, removal or forwarding. Verify eligible auditors and written limitations; for copies include § 2.16 disposition and all applicable retention laws.",
     gate="p2audit", severity="high", also="p2auditcopy p2auditqualification")
cite("p2auditcopy", P2, "42 CFR 2.53(b)(1)(ii)",
     "Retain records in compliance with applicable federal, state, and local record retention laws; and")
cite("p2auditqualification", P2, "42 CFR 2.53(a)(2)",
     "Is determined by the part 2 program or other lawful holder to be qualified to conduct an audit or evaluation of the part 2 program or other lawful holder.")
rule("p2research", "PR", "Part 2 research protections", P2, "42 CFR Part 2, research excerpt (b)–(c)",
     "Must maintain and destroy patient identifying information in accordance with the security policies and procedures established under § 2.16.",
     r"research ;; retention|retain ;; destroy|sanitiz ;; redisclos|aggregate|de.identif",
     "If using the research pathway, verify disclosure eligibility, restrictions on redisclosure and legal access, aggregate de-identified reporting, § 2.16 security and destruction, retention, and the linkage-specific IRB and law-enforcement safeguards.",
     gate="p2research", also="researchlink researchle")
cite("researchlink", P2, "42 CFR Part 2, research excerpt (c)(1)(i)",
     "Have the request reviewed and approved by an Institutional Review Board (IRB) registered with the Department of Health and Human Services, Office for Human Research Protections in accordance with 45 CFR part 46")
cite("researchle", P2, "42 CFR Part 2, research excerpt (c)(1)(ii)",
     "Ensure that patient identifying information obtained under paragraph (a) of this section is not provided to law enforcement agencies or officials.")


# Narrow role- or identity-dependent rules.
cite("cmsrole", CMS, "89 FR 8758, preamble, payer API discussion",
     "The requirements of that part apply to impacted payers, as described at 45 CFR 92.3.")
cite("cmsprivacy", CMS, "89 FR 8758, preamble, Provider Access API discussion",
     "Our policies will not alter any obligation for providers or payers to comply with applicable law, including obligations for HIPAA covered entities to follow the HIPAA Rules.")
cite("tefrole", TEFCA, "45 CFR 172.201(c)(2)",
     "Maintain adequate written policies and procedures to support meaningful TEFCA Exchange and fulfill all responsibilities of a QHIN in this part;")
rule("tefprivacy", "PIXN", "QHIN privacy, security, and breach policies", TEFCA, "45 CFR 172.201(c)(8)–(9)",
     "(8) Maintain privacy and security policies that permit the entity to support TEFCA Exchange;\n\n(9) Maintain data breach response and management policies that support meaningful TEFCA Exchange; and",
     r"TEFCA ;; privacy ;; security ;; breach ;; polic|procedur|maintain",
     "If actually a QHIN, maintain privacy, security, and breach-response policies supporting meaningful TEFCA exchange.", gate="qhin")
rule("iasconsent", "PR", "QHIN IAS prior express consent and public notice", TEFCA, "45 CFR 172.202(a)–(b)",
     "A QHIN must obtain express consent from any individual before providing Individual Access Services.",
     r"express consent ;; prior|before ;; public|publish ;; privacy ;; security ;; notice",
     "Obtain express consent before providing IAS and make a privacy and security notice meeting minimum TEFCA standards public.", gate="ias",
     also="iasnotice")
cite("iasnotice", TEFCA, "45 CFR 172.202(b)",
     "A QHIN must make publicly available a privacy and security notice that meets minimum TEFCA standards.")
rule("iasdelete", "R", "QHIN IAS deletion and audit-log or legal exceptions", TEFCA, "45 CFR 172.202(c)",
     "upon request by the individual except as prohibited by Applicable Law or where such information is contained in audit logs.",
     r"delet ;; request ;; applicable law|prohibited by law|retention ;; audit logs?",
     "For a QHIN acting as the individual's IAS provider, delete maintained identifying information on request except as prohibited by applicable law or where contained in audit logs.", gate="ias", also="hold")
rule("iasexport", "R", "QHIN IAS computable export", TEFCA, "45 CFR 172.202(d)",
     "A QHIN must permit any Individual to export in a computable format all of the Individual's Individually Identifiable Information maintained by the QHIN as an Individual Access Services provider.",
     r"export ;; computable|machine.readable ;; all ;; identifiable information|individual.s information",
     "Permit the individual to export all identifiable information maintained by the QHIN as IAS provider in a computable format.", gate="ias")
cite("cmd", TCC, "Sec. 2063.001(3)",
     '"Covered entity" means a private entity operating critical infrastructure or a local government that the command contracts with in order to provide cybersecurity services under this chapter.')
cite("contracts", CH285, "Sec. 285.091(a)",
     "contract, collaborate, or enter into a joint venture with any public or private entity as necessary to carry out the functions of or provide services to the district.")
cite("ch281", CH281, "Sec. 281.073(a)",
     "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.")
rule("ch281ret", "R", "Chapter 281 medical records retention overlay", CH281, "Sec. 281.073(b)",
     "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.",
     r"retention|retai ;; executive commissioner|state rules ;; federal ;; state",
     "If Chapter 281 is the governing authority, apply executive-commissioner medical records rules and other applicable state and federal requirements.", gate="chapter281", also="ch281 cahretain")
cite("north", NR, "Sec. 1073.103",
     "The board shall manage, control, and administer:\n\n(1) the hospital and hospital system; and\n\n(2) the district's business, money, and resources.")
cite("northrhc", NR, "Sec. 1073.104(b)",
     "(b) The hospital system may include:\n\n(1) a medical care system;\n\n(2) rural health clinics;")
cite("employ", CH311, "Sec. 311.081(a)",
     "This subchapter applies only to a hospital that employs or seeks to employ a physician and that:")
cite("employcah", CH311, "Sec. 311.081(a)(1)",
     "is designated as a critical access hospital under the authority of and in compliance with 42 U.S.C. Section 1395i-4;")

# Proposal excerpts: never enter the current-law requirement engine.
cite("propS", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(6)(ii)(B)",
     "Review written sanctions policies and procedures at least once every 12 months, and modify as reasonable and appropriate.")
cite("propI", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(8)",
     "In writing, identify the security official who is responsible for the development and implementation of the policies and procedures, written or otherwise, and deployment of technical controls required by this subpart")
cite("propA", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(7)(ii)(F)",
     "Review and test the written policies and procedures required by paragraph (a)(7)(ii)(A) of this section at least once every 12 months and modify as reasonable and appropriate.")
cite("propAlist", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(7)(ii)(B)–(D)",
     "audit trails, event logs, firewall logs, system logs, data backup logs, access reports, anti-malware logs, and security incident tracking reports.")
cite("propAresponse", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(7)(ii)(E)",
     "respond in accordance with the covered entity's or business associate's security incident response plan required by paragraph (a)(12)(ii)(A)(1) of this section.")
cite("propW", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(10)(ii)(E)",
     "Establish and implement written policies and procedures that ensure that a covered entity's or business associate's relevant electronic information systems are segmented to limit access to electronic protected health information to authorized workstations.")
cite("propTrain", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(11)(ii)(B)(1)",
     "to each member of its workforce by no later than the compliance date, and at least once every 12 months thereafter.")
cite("propX", NPRM, "90 FR 898, proposed security incident response text",
     "Identify and remediate, to the extent practicable, the root cause(s) of security incidents that are suspected or known to the covered entity or business associate.")
cite("propXtest", NPRM, "90 FR 898, request for comment (y)",
     "Whether at least once every 12 months is the appropriate frequency for testing security incident response plans, documenting the results, and revising such plans.")
cite("propD", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(13)(ii)(B)",
     "Establish and implement written procedures to create and maintain exact retrievable copies of electronic protected health information, including verification that the electronic protected health information has been copied accurately.")
cite("propDtest", NPRM, "90 FR 898, proposed backup testing text",
     "Restore a representative sample of electronic protected health information backed up as required by paragraph (i)(2)(i) of this section, and document the results of such test restorations at least monthly.")
cite("propDsix", NPRM, "90 FR 898, proposed information systems backup and recovery text (j)",
     "effectiveness of such technical controls at least once every six months or in response to environmental or operational changes, whichever is more frequent, and modify as reasonable and appropriate.")
cite("propC", NPRM, "90 FR 898, proposed 45 CFR 164.308(a)(13)(ii)(D)(1)",
     "Establish (and implement as needed) written procedures to restore loss of the covered entity's or business associate's critical relevant electronic information systems and data within 72 hours of the loss.")
cite("propB", NPRM, "90 FR 898, proposed 45 CFR 164.314(a)(2)(i)(D)",
     "Report to the covered entity activation of its contingency plan under § 164.308(a)(13) without unreasonable delay, and in no case later than 24 hours after activation of the contingency plan.")


# Text analysis. The normalized view is only for matching. Evidence is sliced
# from the original input using a character map, never reconstituted from tokens.
TYPES = {
    "P": ("HIPAA privacy manual", r"privacy (?:manual|polic(?:y|ies)|procedures|practices)|HIPAA privacy|uses? and disclosures? of (?:PHI|protected health)"),
    "B": ("business associate agreement", r"business associate (?:agreement|contract|addendum)|\bBAA\b"),
    "S": ("workforce sanctions", r"(?:workforce|employee|staff|hipaa|security|privacy) (?:sanctions?|disciplin(?:e|ary))|sanctions? (?:policy|and discipline)|^sanctions?$"),
    "I": ("user identification and authentication", r"user (?:identification|authentication|access|account management)|authentication (?:policy|and access)|identity and access management|^authentication$|^access control$"),
    "A": ("audit logging and review", r"audit (?:log(?:ging|s)?|controls|trail|review)|information system activity review|log (?:review|monitoring|retention)|^logging$"),
    "W": ("workstation and device use", r"workstation|device and media|(?:mobile )?device use|acceptable use|media (?:control|re.use|handling)"),
    "N": ("breach notification", r"breach (?:notice|notification|reporting|response)|notification of breaches|^breach(?:es)?$"),
    "X": ("security incident response", r"(?:security |cyber(?:security)? )?incident (?:response|management|handling|procedures)|^security incidents?$"),
    "D": ("data backup", r"(?:data |systems? |ePHI )?back[ -]?ups? (?:and recovery|plan|policy|procedures|and restor)|^(?:(?:data|ePHI) )?back[ -]?ups?$"),
    "C": ("contingency planning", r"contingency plan|disaster recovery|emergency mode|business continuity|downtime (?:plan|procedur)|^contingency$"),
    "R": ("patient access and records retention/destruction", r"patient (?:record )?access|right of access|access to (?:medical|health|clinical|patient) records|records? (?:access|retention|destruction|disposition|management)|retention and destruction|clinical records (?:policy|system)|^medical records$"),
}
TITLE = {k: rx(v[1]) for k, v in TYPES.items()}
BODY = {
    "P": groups(r"protected health information|\bPHI\b ;; minimum necessary|privacy officer|notice of privacy practices ;; use|disclos|privacy"),
    "B": groups(r"business associate ;; subcontractor|covered entity ;; hereby|parties agree|under this agreement|this addendum|business associate shall"),
    "S": groups(r"sanction|disciplin ;; workforce|staff|personnel|employees? ;; violat|non.?complian|misconduct|fail"),
    "I": groups(r"unique (?:user|account)|individual (?:logins?|user IDs?) ;; IDs?|account|credentials|authentication|assign"),
    "A": groups(r"audit (?:logs?|trails?)|activity logs? ;; review|retain|record|captur|monito|collect"),
    "W": groups(r"workstations?|device and media ;; physical|acceptable use|sanitize|lock|hardware|screen|permitted|privacy"),
    "N": groups(r"breach ;; notif(?:y|ied|ication)|notice ;; affected|HHS|Secretary|media|breach of unsecured|determin"),
    "X": groups(r"security incidents?|cyber incidents? ;; respond|mitigat|contain|triag|investigat"),
    "D": groups(r"back[ -]?ups?|retrievable exact copies ;; e[ -]?phi|patient data|restore|retai|verification|daily|off.site|incremental"),
    "C": groups(r"emergency mode|disaster recovery|contingency plan ;; implement|activate|test|restor|maintain|plan|procedure"),
    "R": groups(r"medical records|patient records|clinical records|designated record set|health records|records retention ;; retain|destroy|inspect|copies|access|years|last entry"),
}

BLOCK_HEAD = re.compile(r"^\s{0,3}#{1,6}(?:[ \t]+|$)")
LIST_START = re.compile(r"^\s*(?:[-*+•][ \t]+|\(?\d+[.)][ \t]+|[a-zA-Z][.)][ \t]+)")
UNDERLINE = re.compile(r"^[ \t]*(?:={3,}|-{3,})[ \t]*$")
SPLIT_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9#*\"“])")
WORDS = re.compile(r"\S+")
SPACE = re.compile(r"\s+")
TRANS = str.maketrans({
    "*": " ", "_": " ", "`": " ", "\u200b": " ", "\ufeff": " ",
    "’": "'", "‘": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "‑": "-", "−": "-",
})


@dataclass
class Clause:
    start: int
    end: int
    text: str
    positions: list
    heading: object
    is_heading: bool


def normal_view(raw, origin):
    text = raw.translate(TRANS)
    pieces = []
    pos = []
    end = 0
    for m in SPACE.finditer(text):
        if end < m.start():
            pieces.append(text[end:m.start()])
            pos.extend(range(origin + end, origin + m.start()))
        if pieces:
            pieces.append(" ")
            pos.append(origin + m.start())
        end = m.end()
    if end < len(text):
        pieces.append(text[end:])
        pos.extend(range(origin + end, origin + len(text)))
    elif pieces and pieces[-1] == " ":
        pieces.pop()
        pos.pop()
    return "".join(pieces), pos


def clauses(document):
    rows = document.splitlines(keepends=True)
    starts = []
    off = 0
    for row in rows:
        starts.append(off)
        off += len(row)
    result = []
    heading_stack = []
    block_start = None

    def emit(start, end, is_heading=False, level=1):
        norm, pos = normal_view(document[start:end], start)
        if not norm:
            return
        if is_heading:
            node = Clause(start, end, norm, pos, None, True)
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, node))
            result.append(node)
            return
        heading = heading_stack[-1][1] if heading_stack else None
        cuts = [0] + [m.end() for m in SPLIT_SENTENCE.finditer(norm)] + [len(norm)]
        for a, b in zip(cuts, cuts[1:]):
            while b > a and norm[b-1].isspace():
                b -= 1
            # Bound matching cost even for malformed input with one enormous sentence.
            for i in range(a, b, 1800):
                if b - i <= 1800:
                    j = b
                else:
                    j = min(i + 2000, b)
                if i < j:
                    result.append(Clause(pos[i], pos[j-1]+1, norm[i:j], pos[i:j], heading, False))

    i = 0
    while i < len(rows):
        line = rows[i]
        stripped = line.strip().lstrip("\ufeff")
        atx = BLOCK_HEAD.match(line.lstrip("\ufeff"))
        setext = bool(
            stripped and i+1 < len(rows)
            and UNDERLINE.fullmatch(rows[i+1].rstrip("\r\n"))
            and not LIST_START.match(line) and len(stripped) <= 140
        )
        is_table = stripped.startswith("|")
        plain_title = (
            bool(stripped) and not LIST_START.match(line) and not is_table
            and len(stripped) <= 120 and len(stripped.split()) <= 14
            and not stripped.endswith((".", "?", "!", ";"))
            and (stripped.endswith(":") or
                 ((i == 0 or not rows[i-1].strip()) and
                  (i+1 == len(rows) or not rows[i+1].strip()) and
                  any(p.search(stripped) for p in TITLE.values())))
        )
        if not stripped or atx or setext or plain_title or is_table or LIST_START.match(line):
            if block_start is not None:
                emit(block_start, starts[i])
                block_start = None
        if atx or setext or plain_title:
            level = stripped.count("#", 0, len(stripped)-len(stripped.lstrip("#"))) if atx else 2
            emit(starts[i], starts[i]+len(line), True, max(level, 1))
            i += 2 if setext and not atx else 1
            continue
        if is_table:
            emit(starts[i], starts[i]+len(line))
        elif stripped and block_start is None:
            block_start = starts[i]
        i += 1
    if block_start is not None:
        emit(block_start, len(document))
    return result


def plan_quote(document, clause=None, location=None):
    if not document:
        return ""
    if clause is None:
        span = document
        pivot = 0
    else:
        span = document[clause.start:clause.end]
        pivot = max(0, (location if location is not None else clause.start) - clause.start)
    # Stream words: no full word list for a fallback on a long document.
    previous = []
    for m in WORDS.finditer(span):
        if m.end() > pivot:
            begin = previous[max(0, len(previous)-10)][0] if previous else m.start()
            count = min(10, len(previous)) + 1
            end = m.end()
            if count < 34:
                for tail in WORDS.finditer(span, end):
                    end = tail.end()
                    count += 1
                    if count == 34:
                        break
            return span[begin:end]
        previous.append((m.start(), m.end()))
        if len(previous) > 10:
            previous.pop(0)
    if previous:
        return span[previous[0][0]:previous[-1][1]]
    # Whitespace-only inputs still have a nonempty, verbatim span.
    return span[:40] or document[:40]


def match_all(patterns, text):
    found = [p.search(text) for p in patterns]
    return found if found and all(found) else None


def detect(items):
    result = {}
    nonhead = [c for c in items if not c.is_heading]
    initial = items[0] if items else None
    for k in TYPES:
        direct = next((c for c in items if c.is_heading and TITLE[k].search(c.text)), None)
        if direct is None and initial is not None and len(initial.text) <= 140:
            if TITLE[k].search(initial.text) and not re.search(r"[.!?]$", initial.text):
                direct = initial
        if direct is None:
            direct = next((c for c in nonhead if match_all(BODY[k], c.text)), None)
        if direct is None:
            # Allow named sections inside a compound policy even if not formatted
            # as Markdown headings, but avoid bare cross-references in a sentence.
            direct = next((c for c in nonhead if len(c.text) <= 105
                           and TITLE[k].search(c.text)
                           and re.search(r"\b(?:policy|plan|procedures|agreement|manual)\b", c.text, re.I)
                           and not re.search(r"\b(?:see|refer to|under a separate)\b", c.text, re.I)), None)
        if direct is not None:
            result[k] = direct
    return result


NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
    "forty-five": 45, "sixty": 60, "ninety": 90, "seventy-two": 72,
    "sixtieth": 60, "ninetieth": 90, "thirtieth": 30, "forty-fifth": 45,
}
NUMBER = r"(?:\d{1,8}(?:,\d{3})*(?:\.\d+)?(?:st|nd|rd|th)?|" + "|".join(NUMBER_WORDS) + r")"
DURATION = rx(
    r"\b(?P<n>" + NUMBER + r")(?:\s*\(\s*(?P<n2>" + NUMBER + r")\s*\))?"
    r"[\s-]+(?P<business>business\s+|working\s+|calendar\s+)?(?P<unit>years?|months?|weeks?|days?|hours?)\b"
)
REFERENCE = rx(r"\b(?:policy reference|legal citations?|related (?:documents|policies)|references?)\s*[:|]")
HEDGED = rx(r"\b(?:may consider|consider whether|proposes? to|should consider|could consider|not yet (?:adopted|implemented)|to be determined|TBD)\b")
RECORDS = rx(r"\b(?:clinical|medical|patient|health|hospital|CAH) (?:health )?(?:records?|charts?)\b|\b485\.638\b|\ball (?:district )?records\b")
CLINIC = rx(r"\bRHCs?\b|rural health clinics?|HR4750-12[bc]")
MEDICAID = rx(r"\bMedicaid\b|HR4750-12[a-c]")
FREE = rx(r"\bfree[ -]?standing\b|HR4750-12b")
HOSPITAL_RHC = rx(r"\bhospital[ -]+based\b|HR4750-12c")
NOT_CLINICAL = rx(r"\b(?:audit logs?|payroll|personnel files?|security documentation|backup rotation|transaction logs?|working copies)\b")
LAST_ENTRY = rx(r"\b(?:last|final|most recent) (?:record |chart )?entry\b|\blast documentation entry\b")
SERVICE_DATE = rx(r"\b(?:date of (?:the )?service|(?:the )?service date|after services? (?:were |is |are )?(?:provided|rendered))\b")
WRONG_START = rx(r"\b(?:from|after|following|since)\s+(?:the\s+)?(?:date of\s+)?(?:discharg\w*|admission|creat\w*|birth|encounter|closure|clos(?:e|ing)|death|first entry|first visit)\b")
DETERMINE = rx(r"\b(?:determin\w*|confirm\w*|conclud\w*).{0,70}\b(?:breach|occurred)|\bbreach determination\b")
DISCOVER = rx(r"\bdiscover\w*|\bknowledge\b|\baware\b")
STATE = rx(r"\b(?:Texas|state law|521\.053|sensitive personal information)\b")
TX_EXCEPTION = rx(r"\b(?:law enforcement|scope of the breach|restore.{0,35}integrity|subsection \(d\)|statutory exception)\b")
LEGAL_CAP = rx(r"\b(?:within|no later|not later|no more|at most|maximum|deadline|by the|after|from|in)\b")
MIN_FOR = rx(r"\b(?:at least|minimum|min\.|not less than|no fewer than|retain|retained|retention|preserve|keep|purge|destroy|dispos)\w*\b")
MAX_ONLY = rx(r"\b(?:up to|at most|no more than|not longer than|maximum)\b")
RANGE = rx(r"\b(" + NUMBER + r")\s*(?:-|to)\s*(?=" + NUMBER + r"\b)")


def number(s):
    if s.lower() in NUMBER_WORDS:
        return NUMBER_WORDS[s.lower()]
    return float(re.sub(r"(?:st|nd|rd|th)$", "", s.lower().replace(",", "")))


def interval(m, years=False):
    n = number(m["n"])
    if m["n2"] is not None:
        n2 = number(m["n2"])
    else:
        n2 = n
    unit = m["unit"].lower()[0]
    if years:
        # Whole years and equivalent calendar months can be compared exactly.
        f = {"y": 1, "m": 1/12}
        return (min(n, n2)*f[unit], max(n, n2)*f[unit]) if unit in f else None
    f = {"y": (365, 366), "m": (28, 31), "w": (7, 7), "d": (1, 1), "h": (1/24, 1/24)}
    return min(n, n2)*f[unit][0], max(n, n2)*f[unit][1]


def evidence_pos(c, offset):
    if not c.positions:
        return c.start
    return c.positions[min(max(0, offset), len(c.positions)-1)]


def evaluate_value(req, c, heading, flags):
    """Return (outcome, reason, offset), or None if no scoped assertion."""
    t = c.text
    scope = t + " " + heading
    value = req.value
    pos = match_all(req.positive, t)
    if value == "subnotice":
        if not re.search(r"substitute notice|alternative notice", scope, re.I):
            return None
        for m in re.finditer(r"\b(?:exceeds?|over|more than|at least|greater than|>=)\s*(\$?)\s*(\d[\d,]*)\b", t, re.I):
            n = int(m[2].replace(",", ""))
            if m[1]:
                relevant = bool(re.search(r"cost|expense|threshold", scope, re.I))
                minimum = 250000
            else:
                relevant = bool(re.search(r"affected|persons|people|individuals", scope, re.I))
                minimum = 500000
            includes_equal = m[0].lower().startswith(("at least", ">="))
            if relevant and (n < minimum or (n == minimum and includes_equal)):
                return "bad", "The stated trigger permits this notice method at or below the statutory boundary.", m.start()
        return ("ok", "", pos[0].start()) if pos else None

    if not pos and not (value in {"cah", "medicaid", "rhc6", "rhc10"} and re.search(r"\bretention\b", heading, re.I)):
        return None
    if value == "cah":
        if NOT_CLINICAL.search(t) and not RECORDS.search(t):
            return None
        if CLINIC.search(t) and not RECORDS.search(t):
            return None
        if CLINIC.search(scope) and not rx(r"\bCAH\b|critical access hospital|\ball (?:district|patient|medical) records").search(t):
            if not rx(r"\bCAH\b|critical access hospital").search(heading):
                return None
        if MEDICAID.search(t) and not rx(r"\bCAH\b|critical access hospital|\ball (?:district|patient|medical) records").search(t):
            return None
        if not RECORDS.search(scope) and not re.search(r"\b(?:CAH|critical access hospital)\b", scope, re.I):
            if not re.search(r"last entry|\ball (?:district )?records\b", t, re.I):
                return None
        if re.search(r"\bHIPAA (?:documentation|policies|paperwork)\b", t, re.I) and not RECORDS.search(t):
            return None
    elif value == "medicaid":
        if not MEDICAID.search(scope) or CLINIC.search(scope):
            return None
    elif value in {"rhc6", "rhc10"}:
        selector = FREE if value == "rhc6" else HOSPITAL_RHC
        other = HOSPITAL_RHC if value == "rhc6" else FREE
        if not CLINIC.search(scope) or (other.search(scope) and not selector.search(scope)):
            return None
        if selector.search(t) and other.search(t):
            # A table with both classes in one row is not safely attributable.
            return "unclear", "Separate the two clinic classes into distinct retention rows.", pos[0].start() if pos else 0
        if not MEDICAID.search(scope) and not re.search(r"\ball (?:RHC|clinic|rural health clinic) records\b", scope, re.I):
            return "unclear", "It is unclear whether this clinic provision includes Medicaid provider records.", 0
    elif value == "tx60":
        if not req.context.search(scope):
            return None
        if re.search(r"\b(?:HHS|Secretary|attorney general|media)\b", t, re.I) and not re.search(r"\b(?:affected|resident|individual notice|patient notice)\b", t, re.I):
            return None
        if re.search(r"\b(?:HIPAA|federal)\b", t, re.I) and not STATE.search(t) and not STATE.search(heading):
            return None
    elif value == "closeyear":
        if re.search(r"\b(?:after|following) (?:the )?(?:end|expiration) of (?:the )?(?:required )?retention\b", t, re.I):
            return None

    for m in DURATION.finditer(t):
        start, end = m.span()
        before = t[max(0, start-65):start]
        after = t[end:min(len(t), end+95)]
        around = before + " " + after
        if value in {"cah", "medicaid", "rhc6", "rhc10"}:
            bounds = interval(m, years=True)
            limit = {"cah": 6, "medicaid": 5, "rhc6": 6, "rhc10": 10}[value]
            if not MIN_FOR.search(scope) or re.search(r"\b(?:age|aged|turns?|birthday)\s*$", before, re.I):
                continue
            if re.search(r"\b(?:after|within|every|at age)\b", before[-12:], re.I) and not re.search(r"destroy|purge|dispos|delet", t, re.I):
                continue
            if bounds is None:
                # Safely identify short retention expressed in days/weeks/hours.
                _, upper = interval(m)
                if upper < 365 * limit:
                    return "bad", "The scoped retention period is shorter than the stated minimum.", start
                return "unclear", "Confirm that the fixed duration always covers the required calendar period and starts on the correct event.", start
            low, high = bounds
            range_m = next(RANGE.finditer(before[-25:]), None)
            if range_m:
                low = min(low, number(range_m[1]) * (1/12 if m["unit"].lower().startswith("m") else 1))
            if low < limit:
                if high >= limit and m["n2"] is not None:
                    return "unclear", "The spelled-out and numeric durations disagree.", start
                return "bad", "The stated duration allows retention for less than the applicable minimum.", start
            if MAX_ONLY.search(before[-23:]):
                return "unclear", "A maximum is not an assurance of the minimum retention period.", start
            if value in {"cah", "medicaid"}:
                trigger = LAST_ENTRY if value == "cah" else SERVICE_DATE
                if not trigger.search(t):
                    if WRONG_START.search(around) or (value == "cah" and SERVICE_DATE.search(around)):
                        return "bad", "The stated starting event does not implement the required retention clock.", start
                    return "unclear", "The duration is stated, but the legally relevant starting event was not verified in the clause.", start
            if "whichever is earlier" in t.lower():
                return "bad", "The earlier-of clause can cut short the minimum or a required hold.", start
            return "ok", "", start
        if not LEGAL_CAP.search(around) and not re.search(r"\b(?:deadline|no later|within|by)\b", heading, re.I):
            continue
        if value == "tx60":
            if not (DETERMINE.search(t) or DISCOVER.search(t) or STATE.search(scope)):
                continue
            lo, hi = interval(m)
            if m["business"] and m["business"].lower().startswith(("business", "working")):
                if lo >= 60:
                    return "bad", "Using this many business days can carry the ordinary deadline past the calendar-day limit.", start
                return "unclear", "Verify the business-day or working-day formula against the statutory outer limit.", start
            if lo > 60:
                if TX_EXCEPTION.search(t) and re.search(r"\b(?:only if|unless|exception|as necessary|at the request)\b", t, re.I):
                    return "unclear", "Confirm the stated extension is actually limited to the statutory exception.", start
                return "bad", "The ordinary deadline exceeds the 60-day outer limit in the Texas excerpt.", start
            if hi > 60:
                return "unclear", "The stated duration may cross 60 calendar days.", start
            if not DETERMINE.search(t):
                return "unclear", "Confirm how this clock relates to the Texas determination trigger; the federal knowledge clock is separate.", start
            return "ok", "", start
        if value == "closeyear":
            bounds = interval(m, years=True)
            if bounds:
                lo, hi = bounds
                limit = 1
            else:
                lo, hi = interval(m)
                limit = 365
            if lo > limit:
                if not bounds and lo <= 366:
                    return "unclear", "The fixed-day deadline may not match the one-year anniversary.", start
                return "bad", "The stated sanitization deadline exceeds one year.", start
            if hi > limit or not re.search(r"discontinu|acqui|clos(?:ure|ing)", t, re.I):
                return "unclear", "Confirm that the clock starts at discontinuation or acquisition and does not pass the one-year anniversary.", start
            return "ok", "", start
    return None


def conditions(items):
    """Role evidence, not name-based legal determinations."""
    def has(pattern):
        p = rx(pattern)
        return any(p.search(c.text) for c in items)

    p2 = has(r"\b(?:42 CFR )?part 2\b|\bSUD (?:patients?|records?|program)\b|substance use disorder (?:patient|program|record)")
    program = has(
        r"\b(?:district|hospital|we|facility) (?:operates?|maintains?|is|runs?) (?:its own |an? |the )?(?:federally assisted (?:SUD|substance use disorder) program|part 2 program)\b"
        r"|\bour (?:federally assisted (?:SUD|substance use disorder)|part 2) program\b"
    )
    p2 = p2 or program
    medicaid = has(r"\bMedicaid\b|HR4750-12")
    rhc_free = any((CLINIC.search(c.text) or (c.heading and CLINIC.search(c.heading.text))) and FREE.search(c.text) for c in items)
    rhc_hosp = any((CLINIC.search(c.text) or (c.heading and CLINIC.search(c.heading.text))) and HOSPITAL_RHC.search(c.text) for c in items)
    close = p2 and has(r"\bdiscontinu\w*|(?:acquisition|termination|closure) of (?:a |the |our )?(?:part 2 |SUD )?program")
    qhin = has(r"(?:district|hospital|we) (?:is|are|operates? as) (?:an? |the )?(?:designated )?QHIN\b|(?:district|hospital|we) (?:is|are) designated as (?:an? )?QHIN\b")
    north = has(r"\bnorth runnels county hospital district\b")
    small_named = north or has(r"\beastland memorial hospital district\b|\brunnels county hospital district\b")
    return {
        "p2": p2, "program": program, "close": close,
        "closeret": close and has(r"retention|retained|required by law|must be kept"),
        "p2research": p2 and has(r"\bresearch\b|\bIRB\b"),
        "p2audit": p2 and has(r"program evaluation|management audit|financial audit|§\s*2\.53"),
        "clearing": has(r"(?:district|hospital|we) (?:operates?|runs?|maintains?) (?:an? |the )?(?:health care )?clearinghouse\b"),
        "owner": has(r"license holder|data owner|owner of (?:the )?(?:data|information)|not own(?:ed)?|maintain.{0,45}on behalf|holds? non.owned data"),
        "subnotice": has(r"substitute notice|alternative notice|website posting|statewide media"),
        "ownproc": has(r"own notification procedures|internal (?:notice|notification) procedures in lieu"),
        "otherstate": has(r"out.of.state|another state.s law|non.texas residents"),
        "medicaid": medicaid,
        "free": rhc_free, "hospitalrhc": rhc_hosp,
        "qhin": qhin, "ias": qhin and has(r"individual access services|\bIAS\b"),
        "tefca": qhin or has(r"\bTEFCA\b|\bQHIN\b"),
        "north": north, "small": small_named,
        "chapter281": not small_named and has(r"(?:created|established|organized|governed|operates?) under (?:Texas [^.;]{0,35})?(?:chapter|ch\.)\s*281\b"),
        "cmd": has(r"(?:contract|agreement) with (?:the )?Texas Cyber Command|Texas Cyber Command.{0,45}(?:provides|providing).{0,35}cybersecurity services"),
        "cmdclaim": has(r"\bTexas Cyber Command\b|\b2063\.(?:001|103)\b|\b2054\.5191\b"),
        "physician": has(r"\b(?:employ|employs|employment of|seeks to employ) (?:a |its )?physician"),
        "payer": has(r"patient access API|provider access API|payer.to.payer|CMS.0057.F|promoting interoperability|prior authorization"),
        "app": has(r"personal health app|patient.{0,25}third.party app|requested electronic format|\bAPI\b"),
        "ai": has(r"\bAI\b|artificial intelligence|automated decision|TRAIGA|SB\s*1188|HB\s*149|\b183\.00[0-9]"),
        "pia": has(r"public information act|open records|public information request"),
        "oma": has(r"open meetings act|closed session|executive session"),
        "publichealth": has(r"communicable disease|notifiable disease|bloodborne"),
        "docsix": has(r"\bHIPAA\b.{0,60}\b(?:six|6)[ -]years?\b"),
        "preserve": has(r"permanent|retention|retain|preserv|destroy|disposition|purge|legal hold"),
    }


def applicable(types, f):
    out = []

    def item(law, layer, applies, status, why, ref):
        valid = citations(ref)
        if valid:
            out.append(dict(law=law, layer=layer, applies=applies, status=status,
                            why=why, citation=valid[0]))

    def fed(law, why, ref, applies="yes", status="in_force"):
        item(law, "federal", applies, status, why, ref)

    if set(types) & set("BSIAWXDC") or not types:
        fed("HIPAA Security Rule — general safeguards",
            "The district is assumed to be a covered entity and the rule protects the ePHI it creates, receives, maintains, or transmits.", "cia")
        fed("HIPAA Security Rule — administrative safeguards",
            "Covered-entity security administration applies to the district, with allocation among policies subject to verification.", "risk")
    if set(types) & set("WC"):
        fed("HIPAA Security Rule — physical safeguards", "Applicable facilities and devices must be protected while permitting authorized access.", "facility")
    if set(types) & set("IAWDC"):
        fed("HIPAA Security Rule — technical safeguards", "Systems using or containing ePHI are subject to access and audit safeguards.", "auditcontrols")
    if set(types) & set("BNX"):
        fed("HIPAA business associate security arrangements",
            "Assurances and reporting provisions apply to qualifying business associate relationships, not to every vendor.", "bawritten")
        fed("HIPAA Breach Notification Rule",
            "The district must handle qualifying unsecured PHI breaches under the federal breach rules; the retrieved notice mechanics are incomplete.", "breachdef")
    if set(types) & set("PR"):
        fed("HIPAA Privacy Rule — patient access and minimum necessary",
            "The district is a covered entity, so patient access and applicable minimum-necessary controls are relevant.", "access")
        fed("Coordinated Care HIPAA Privacy Rule amendments, 91 FR 74848",
            "Final but not yet effective as of the corpus snapshot; effective 2027-01-19 with compliance due 2027-07-19.",
            "future", status="final_not_yet_effective")
    fed("42 CFR Part 2 — program and lawful-holder provisions",
        "HIPAA status alone does not establish a federally assisted Part 2 program or which records are held under Part 2.",
        "p2formal", "yes" if f["program"] else "unclear")
    fed("Critical access hospital clinical records, 42 CFR 485.638",
        "The district operates a CAH, so the CAH conditions apply to that hospital's clinical records.", "cahretain")
    if set(types) & set("BSIAWXDC"):
        fed("HIPAA Security Rule NPRM, 90 FR 898",
            "Proposed only; the corpus reports no final rule as of 2026-12-09, so it supplies no current requirements.",
            "propI", "no", "proposed")
    if f["tefca"]:
        fed("HTI-2 — QHIN requirements",
            "The excerpt's QHIN duties depend on designation and, for individual access duties, provision of Individual Access Services.",
            "tefrole", "yes" if f["qhin"] else "unclear")
    if f["payer"] or "R" in types:
        fed("CMS-0057-F — payer-facing API obligations",
            "Operating a CAH and RHC alone does not make the district an impacted payer; the hospital-facing Promoting Interoperability measure is separate.",
            "cmsprivacy", "unclear" if f["payer"] else "no")
    if set(types) & set("NBX"):
        item("Texas Business & Commerce Code § 521.053", "texas_privacy_ai", "unclear", "in_force",
             "The excerpt supplies selected notice rules but not the complete threshold and scope text needed to determine applicability to this incident and district.", "tx60")
    if set(types) & set("BSIAWXDC") or f["cmdclaim"]:
        item("Texas Cyber Command covered-entity definition", "texas_privacy_ai",
             "yes" if f["cmd"] else "unclear", "in_force",
             "Coverage of a local government under this definition turns on a Command cybersecurity services contract, not HIPAA status.", "cmd")
    if f["physician"]:
        item("Texas Health & Safety Code Chapter 311, Subchapter F", "texas_privacy_ai", "unclear", "in_force",
             "The CAH designation is one qualifying criterion, but the physician-employment fact and substantive duties need separate verification.", "employ")
    item("TSLAC Local Schedule HR — local public hospital records", "texas_local_government", "yes", "in_force",
         "The hospital is operated by local government, so the schedule's official-record and hold framework is relevant and Part 2 of the schedule is not the local-hospital schedule.", "hrpart")
    if "R" in types or f["medicaid"]:
        item("Local Schedule HR — RHC Medicaid provider records", "texas_local_government",
             "yes" if f["medicaid"] and (f["free"] or f["hospitalrhc"]) else "unclear", "in_force",
             "The applicable Medicaid row depends on record class and whether the clinic is freestanding or hospital-based.", "rhc10")
    if "B" in types or f["north"]:
        item("Texas Health & Safety Code § 285.091", "texas_local_government", "yes", "in_force",
             "General- or special-law hospital districts may contract for district functions; that authority does not remove health information safeguards.", "contracts")
    if "R" in types or f["small"] or f["chapter281"]:
        if f["small"]:
            why = "The corpus expressly identifies Eastland and Runnels counties as outside the chapter's population scope."
        elif f["chapter281"]:
            why = "The document invokes Chapter 281 as its governing authority, but the enabling authority and population criterion require verification."
        else:
            why = "The corpus describes a county population threshold of at least 190,000; the district's identity and authority are not established."
        item("Texas Health & Safety Code Chapter 281 records overlay", "texas_local_government",
             "no" if f["small"] else "unclear", "in_force", why, "ch281")
    item("North Runnels County Hospital District enabling act, Chapter 1073", "enabling_act",
         "unclear" if f["north"] or not f["small"] else "no", "in_force",
         "This act confers board authority for the named district only; confirm identity and any dissolution or successor before relying on it.", "north")
    return out


def reviews(types, f):
    out = []

    def add(issue, why, refs=""):
        out.append(dict(issue=issue, why=why, citations=citations(refs)))

    add("District identity, governing authority, and public-law overlay",
        "Verify the exact legal district, governing act, current board authority, and any successor. The PIA, Open Meetings Act, and local records duties arise from the stated public status, but their operative texts are missing from the excerpts.",
        "north northrhc ch281 contracts hrpart")
    if set(types) & set("PRBWNXACD"):
        add("Part 2 applicability and disclosure routing",
            "Determine whether the district operates a federally assisted program, receives records as a lawful holder, or has neither role. Distinguish patient access, public-information requests, third-party disclosures, and which entity is responsible for breach notice.",
            "p2who p2formal p2state p2notify p2access")
    if "R" in types:
        add("Classify official records, including CAH, Medicaid, and the RHC",
            "Confirm Medicaid participation and the RHC's freestanding or hospital-based status, get the missing local-hospital schedule rows, and map overlapping minimums, clocks, combined records, and holds before authorizing destruction.",
            "cahretain hrpart hrmedicaid rhc6 rhc10 hold")
    if set(types) & set("PR"):
        add("CAH release rules versus other disclosure permissions",
            "Determine when a release is required by law and when written consent is needed. A HIPAA permission is not automatically a legal command; confirm patient access, exceptions, and any more restrictive state or Part 2 provision.",
            "cahconsent access p2state p2state2")
        add("Pending HIPAA Privacy Rule amendments",
            "Final, not yet effective in this corpus snapshot: effective 2027-01-19, compliance 2027-07-19. Plan for the readily-producible clarification involving other law; the excerpt does not establish all final amendments or current access deadlines and fees.",
            "future formataccess appsec")
    if set(types) & set("NBX"):
        add("Separate federal and Texas breach triggers and recipients",
            "Verify complete notice clocks, acquisition and discovery facts, recipient thresholds, the Texas Attorney General provision if applicable, vendor agency, and available law-enforcement delays; do not wait for agreement or confirmation to start a federal clock.",
            "nobatchwait tx60 txowner txstay recipients bareport")
    if "B" in types:
        add("Contracting authority and form of assurances",
            "Check governing-board and procurement authority, any alternative arrangement under 45 CFR 164.504(e)(3), and the full current Privacy Rule contract terms not reproduced here.",
            "contracts bawritten otherba subcontract")
    if set(types) & set("SIAWXDCB") or f["cmdclaim"]:
        add("Texas cybersecurity and AI training and coverage",
            "Confirm any Command services contract and consult the actual parallel training texts and other state law; the chapter excerpt defines covered entity but does not reproduce either operative training provision.",
            "cmd")
    if f["ai"]:
        add("Texas AI or electronic health record obligations",
            "The document appears to address AI or electronic health record legislation, but the table's identifiers are not statute text; verify coverage, disclosures, prohibited uses, location or access requirements, and procurement separately.")
    if f["tefca"]:
        add("TEFCA designated role and participation terms",
            "Confirm designation, IAS status, and applicable agreements rather than applying QHIN-only requirements to an ordinary Participant or Subparticipant.",
            "tefrole iasconsent iasdelete iasexport")
    if f["payer"] or f["app"]:
        add("Exchange role and requested delivery channels",
            "Separate payer API provisions from provider duties; confirm the CAH's participation, personal app relationship, requested format and transmission risk, and any independent disclosure constraints.",
            "cmsprivacy app appsec future")
    if f["physician"]:
        add("CAH physician employment and other hospital provisions",
            "Confirm the Chapter 311 subchapter and full duties if the policies touch employment or independent medical judgment; the children's fraternal-hospital provisions should not be assumed to govern this CAH.",
            "employ employcah")
    proposed = [
        ("S", "Sanctions review and documentation", "propS propTrain",
         "The proposal describes 12-month sanctions policy review and documentation of sanctions; proposed training timings are not current requirements."),
        ("I", "Security official and security training", "propI propTrain",
         "The proposal adds an express written designation and proposes training timing and content; do not use those provisions to score current compliance."),
        ("A", "Activity review scope, review records, retention, and testing", "propA propAlist propAresponse",
         "Proposed only: expanded log sources including workstation activity, documented risk-appropriate review and retention, incident-plan referral, and 12-month review/testing. The excerpt does not set a fixed current HIPAA log retention period."),
        ("W", "Proposed workstation and technology controls", "propW propI",
         "Network segmentation and the proposal's reorganized workstation and technology-control specifications are not current law; several are shown only as table labels."),
        ("X", "Incident plan tests and root-cause response", "propX propXtest",
         "Proposed root-cause remediation, eradication and investigation documentation, and the request for comment on 12-month tests do not create present quantitative or procedural requirements."),
        ("DC", "Backup verification, restore tests, and contingency recovery", "propD propDtest propDsix propC",
         "Proposed only: accurate backup verification, real-time failure monitoring and recording, monthly sampled restores, six-month systems-backup control tests or sooner on changes, and a 72-hour critical-system restoration target."),
        ("B", "Contingency activation notice to covered entity", "propB",
         "The proposed 24-hour contingency-plan activation report is not a current HIPAA obligation in these excerpts; parties may choose an internal or contractual deadline."),
    ]
    for keys, name, refs, why in proposed:
        if any(k in types for k in keys):
            add("PROPOSED ONLY — " + name, why, refs)
    return out


def unavailable(types, f):
    out = [
        "Texas Public Information Act, Open Meetings Act, and Local Government Code records statutes: operative definitions, exceptions, procedures, deadlines, and destruction approvals are not reproduced; source IDs alone are not authority.",
        "The district's exact enabling act is not established. The corpus gives only a North Runnels enabling-act excerpt, not Eastland or the Runnels successor's operative provisions or verified dissolution status.",
        "Texas Health & Safety Code Chapters 181 and 183, TDPSA, and TRAIGA: operative privacy, EHR, AI obligations and exemptions are not in the retrieved excerpts. Do not infer governmental or HIPAA exclusions from the ID table.",
    ]
    if set(types) & set("RP") or not types:
        out.append("Complete current HIPAA access and Privacy Rule text, including access response days, extensions, denial and review mechanics, authorizations, fees and third-party directives, privacy notice particulars, and documentation periods, is not reproduced.")
        out.append("Texas patient access, hospital licensing, physician retention, minors, mental health, and special confidentiality rules: the operative texts and numerical requirements are not in the excerpts.")
        out.append("Full Local Schedule HR Part 3 hospital retention rows, Local Schedule GR, and any specific log, notice, board, or backup retention series are not reproduced. The six-year CAH rule is not a universal district retention rule.")
    if set(types) & set("NBX") or not types:
        out.append("Complete current HIPAA notice periods, thresholds, methods and contents; the full breach exceptions and risk-factor text; full Texas § 521.053 applicability and Attorney General reporting criteria and deadlines are not reproduced.")
    if "B" in types:
        out.append("Complete current 45 CFR 164.504(e) Privacy Rule BAA terms and alternative-arrangement criteria, and district procurement provisions, are not reproduced; security assurances and selected reporting language are available.")
    if set(types) & set("SIAWXDCB") or f["cmdclaim"]:
        out.append("Texas Gov't Code § 2063.103 and the parallel § 2054.5191 training text are not reproduced. The covered-entity definition in § 2063.001 is not the training applicability test.")
        out.append("The current Security Rule excerpts do not establish fixed log retention, automatic-logoff minutes, password length, a universal MFA rule, prescribed backup frequency, RTO/RPO hours, or a six-year Security Rule documentation period.")
    if set(types) & set("PRNX") or f["p2"]:
        out.append("Full Part 2 eligibility definitions and consent, redisclosure, legal-process, patient-notice, and breach mechanics are not reproduced; absence of a program does not rule out lawful-holder duties.")
    if f["publichealth"]:
        out.append("Chapter 81 excerpt supplies the governmental-unit definition for its bloodborne-pathogen subchapter but not communicable-disease reporting duties, timelines, or privacy exceptions.")
    if f["payer"] or f["app"]:
        out.append("The operative CMS Promoting Interoperability CAH measure and details of its phase-in, provider information-blocking rules, and complete API obligations are not reproduced.")
    if f["docsix"]:
        out.append("A HIPAA six-year assertion needs source verification and record-class mapping; the express six-year medical-record retention provision quoted here is a CAH condition, not HIPAA.")
    return out


def check(document, read_error=None):
    items = clauses(document)
    types = detect(items)
    f = conditions(items)
    laws = applicable(types, f)
    attorney = reviews(types, f)
    missing = unavailable(types, f)
    findings = []
    used_clauses = set()
    seen_review = set()
    body = [c for c in items if not c.is_heading and not REFERENCE.match(c.text)]

    for req in REQUIREMENTS:
        relevant = [types[k] for k in req.types if k in types]
        if not relevant or (req.gate and not f.get(req.gate, False)):
            continue
        start_anchor = min(relevant, key=lambda c: c.start)
        refs = req.refs
        if req.key == "minimum":
            refs += " minexplain"
        if req.addressable:
            refs += " addressable alternative"
        if req.key == "cahconsent" and not f["p2"]:
            refs = refs.replace(" p2state", "")
        cs = citations(refs)
        federal = [c for c in cs if c["source_id"].startswith("L1-")]
        texas = [c for c in cs if not c["source_id"].startswith("L1-")]
        best = None
        rank = {"ok": 1, "alternative": 1, "unclear": 2, "bad": 3}
        for c in body:
            heading = c.heading.text if c.heading is not None else ""
            text = c.text
            if req.context and req.value != "tx60" and not req.context.search(text + " " + heading):
                continue
            state = None
            negative = req.bad.search(text) if req.bad else None
            # Do not score examples describing what is prohibited as a conflict.
            if negative and not re.search(
                r"\b(?:forbidden|prohibited|do not|must not|never)\s*[:(]\s*$",
                text[max(0, negative.start()-30):negative.start()], re.I
            ):
                state = ("bad", "The quoted practice appears inconsistent with the cited provision.", negative.start())
            elif not HEDGED.search(text):
                if req.value:
                    state = evaluate_value(req, c, heading, f)
                else:
                    p = match_all(req.positive, text)
                    if not p and heading:
                        p = match_all(req.positive, text + " " + heading)
                        # A section name can supply context but cannot be the
                        # sole evidence of implementation.
                        if p and not any(m.start() < len(text) for m in p):
                            p = None
                    if p:
                        hit = next((m for m in p if m.start() < len(text)), None)
                        # An explicit unresolved or denied commitment is not
                        # positive evidence even when it repeats rule words.
                        if hit and not re.search(
                            r"\b(?:not implemented|not configured|not performed|not collected|no procedure|not applicable|no plan|not currently)\b",
                            text, re.I
                        ):
                            state = ("ok", "", hit.start())
                    if req.addressable and state is None and req.positive:
                        if (req.positive[0].search(text + " " + heading)
                                and re.search(r"not reasonable and appropriate|not (?:reasonable|appropriate) in", text, re.I)
                                and re.search(r"document(?:ed|s)? (?:why|the rationale|the reason)", text, re.I)
                                and re.search(r"equivalent alternative|equivalent measure", text, re.I)):
                            state = ("alternative", "", 0)
            if state:
                used_clauses.add(c.start)
                if best is None or rank[state[0]] > rank[best[0][0]]:
                    best = (state, c)
                if state[0] == "bad":
                    break

        severity = req.severity
        category = "gap"
        legal = False
        action = req.action or "Add or cross-reference the applicable procedure and identify who implements it."
        desc = req.description
        if best is None:
            anchor, offset = start_anchor, start_anchor.start
            analysis = "No matching operative provision was verified in this document. " + desc
            if req.addressable:
                severity = "low"
                analysis += " Addressable is not optional: assess applicability, document a decision not to implement, and use an equivalent alternative if reasonable and appropriate."
            if req.key in {"tx60", "txnotice", "txstay", "txowner", "txsub", "txsubmeans", "txotherstate", "txownproc", "ch281ret"}:
                category = "applicability_question"
                severity = "medium"
                legal = True
            elif req.key in {"cahcontent1", "cahcontent2", "cahcontent3", "cahsign", "risk", "riskreduce", "secrole", "evaluate", "training", "maintain", "hold", "hrclock", "format", "official", "together"}:
                action = "Verify the controlling district-wide policy or schedule, then add an explicit cross-reference or supply the missing provision."
        else:
            (outcome, reason, column), anchor = best
            offset = evidence_pos(anchor, column)
            if outcome in {"ok", "alternative"}:
                category = "consistent"
                severity = "none"
                if outcome == "alternative":
                    analysis = "The wording recognizes the addressable-specification decision process. " + desc
                    action = "Verify the documented rationale and that the alternative is equivalent where reasonable and appropriate."
                else:
                    analysis = "The quoted language addresses the cited point. " + desc
                    action = "Keep the provision and verify implementation and any companion procedures."
                if req.key.startswith("tx") or req.key == "ch281ret":
                    analysis = "Consistent with the cited text if the provision applies. " + desc
                if req.key in {"rhc6", "rhc10", "hrmedicaid"}:
                    analysis += " Verify the precise Medicaid record class and any longer hold."
            elif outcome == "unclear":
                category = "applicability_question"
                severity = "medium"
                legal = True
                analysis = reason + " " + desc
                action = "Clarify the scope, clock, or trigger in the policy and have counsel verify the result."
            else:
                category = "conflict"
                analysis = reason + " " + desc
                action = "Revise the quoted provision and check exceptions and companion policies against the current official text."
                legal = True
        if req.key in {"cahconsent", "p2disclose"} and category != "consistent":
            legal = True
        if req.key == "cahconsent" and category == "consistent":
            legal = True
        if legal and req.topic not in seen_review:
            seen_review.add(req.topic)
            attorney.append(dict(issue=req.topic, why=analysis, citations=cs))
        findings.append(dict(
            id="F" + str(len(findings) + 1), topic=req.topic,
            plan_quote=plan_quote(document, anchor, offset),
            category=category, severity=severity, analysis=analysis,
            federal_citations=federal, texas_citations=texas,
            recommended_action=action, needs_attorney=legal,
        ))

    # These are excerpt-supported cross-walks, not independent compliance tests.
    def cross(topic, clause, category, severity, analysis, refs, action):
        if clause is None:
            return
        cs = citations(refs)
        findings.append(dict(
            id="F" + str(len(findings)+1), topic=topic,
            plan_quote=plan_quote(document, clause),
            category=category, severity=severity, analysis=analysis,
            federal_citations=[c for c in cs if c["source_id"].startswith("L1-")],
            texas_citations=[c for c in cs if not c["source_id"].startswith("L1-")],
            recommended_action=action, needs_attorney=True,
        ))
        attorney.append(dict(issue=topic, why=analysis, citations=cs))

    def first(pattern):
        p = rx(pattern)
        return next((c for c in items if p.search(c.text)), None)

    if "R" in types and not (f["free"] or f["hospitalrhc"]):
        cross("Which RHC Medicaid records minimum applies?", first(r"\bRHCs?\b|rural health clinic") or types["R"],
              "applicability_question", "medium",
              "The scope includes an RHC, but owning a hospital does not establish that the clinic is hospital-based. The excerpt shows six years for freestanding and ten years for hospital-based RHC Medicaid provider records. Verify which classification and records are covered.",
              "rhc6 rhc10 hold", "Identify the clinic classification and use a separate Medicaid records schedule row.")
    if "R" in types:
        blanket = first(r"(?:all|every) (?:district |medical |patient )?records?.{0,70}(?:purged|deleted|destroyed|disposed).{0,35}(?:automat|routine|upon expir)|(?:any|all) (?:CAH |medical )?records.{0,55}six years.{0,55}(?:regardless|without exception)")
        if blanket:
            cross("Routine disposal versus public-record and CAH holds", blanket, "overlap", "high",
                  "A routine disposal schedule cannot override the later-of hold rule or the CAH extension for pending proceedings and longer applicable state retention. Check that automation suspends disposition for affected records.",
                  "holdstart hold cahretain", "Put a hold check before any automatic disposition, including copies used as the official record.")
    if "B" in types:
        delegated = first(r"(?:vendor|business associate).{0,60}(?:solely responsible|sole responsibility).{0,55}(?:notice|notif)")
        if delegated:
            cite_key = "ceduty"
            cite(cite_key, O, "78 FR 5566, preamble, response to other public comments",
                 "The covered entity is ultimately responsible for providing individuals with notification of breaches and, as indicated above, the clock for notifying individuals of breaches begins upon knowledge of the incident, even")
            cross("Delegating breach notices does not transfer ultimate responsibility", delegated, "conflict", "high",
                  "A business associate can carry out agreed notifications, but the preamble assigns ultimate responsibility for notice to individuals to the covered entity.",
                  "ceduty bareport txowner", "State who sends notices, who verifies completion, and how reports reach the district promptly.")
    if "P" in types or "R" in types:
        pia = first(r"public information act|open records (?:requests?|law)|public information requests?")
        if pia:
            cross("Public-information requests are not patient-access requests", pia, "applicability_question", "medium",
                  "The patient-access right is not general public access to records. Protect CAH confidentiality, preserve responsive records under the applicable hold rule, and screen Part 2 restrictions where applicable. The operative PIA exceptions and procedures are outside the excerpt.",
                  "access cahprotect p2state holdstart", "Route public requests through the district's public-information and privacy review processes.")
    if set(types) & set("SIAWXDCB"):
        proposal_claim = first(
            r"(?:current (?:hipaa|security rule)|(?:hipaa|the security rule) (?:currently )?(?:requires|mandates)).{0,100}"
            r"(?:critical.{0,45}72 hours|72.hour.{0,40}(?:restor|recover)|contingency.{0,55}24 hours|monthly.{0,35}test restoration)"
        )
        if proposal_claim:
            cross("Proposed HIPAA Security Rule provision described as current", proposal_claim, "applicability_question", "low",
                  "The matching quantitative provision appears in the proposed Security Rule excerpts, not as current law. An internal target or negotiated deadline may still be appropriate.",
                  "propC propB propDtest", "Separate internal or contractual targets from legal requirements and label the proposal as nonbinding.")
    if not types:
        if read_error:
            summary = "The input could not be read as a UTF-8 policy document. No document-specific findings were generated."
        elif not document:
            summary = "The input file is empty. No policy type or document-specific provision could be identified."
        elif not document.strip():
            summary = "The input contains only whitespace. No policy type or document-specific provision could be identified."
        else:
            summary = "No supported policy type was identified with sufficient textual evidence. Entity and source-scope information is shown, but no type-specific compliance conclusion is made."
            missing.append("Provide a recognizable policy title or operative text for one of the eleven supported types; an unclassified document is not a passing result.")
    else:
        names = "; ".join(TYPES[k][0] for k in types)
        summary = (
            "Detected policy coverage: " + names + ". "
            "This excerpt-based review reports matched provisions, explicit discrepancies, and topics not verified in this document. "
            "A missing match can reflect wording or a separate procedure; a consistent match does not establish implementation or complete legal compliance."
        )
    if read_error:
        missing.insert(0, read_error)
    if types:
        # Surface active practices the matcher could not adjudicate, without
        # inventing authority or treating them as proved violations.
        unverified = []
        practice = rx(r"\b(?:shall|must|will|may not|required|prohibited|retains?|destroys?|purges?|discloses?|notifies?)\b")
        for c in body:
            if c.start not in used_clauses and practice.search(c.text):
                unverified.append(c)
        for c in unverified[:8]:
            missing.append("Unresolved by the corpus-based matcher; verify scope or supporting authority: " + plan_quote(document, c))
        if len(unverified) > 8:
            missing.append("Additional unmatched operative clauses need manual review; the examples above are not exhaustive.")

    entity = (
        "The stated entity is a Texas hospital district, a political subdivision operating a critical access hospital and a rural health clinic. "
        "Its stipulated HIPAA covered-entity status brings it within the applicable federal privacy, security, and breach rules; CAH clinical-record conditions apply to the hospital. "
        "Part 2 coverage is program-, holder-, and record-specific. Public Information Act, Open Meetings Act, and local records coverage are scope assumptions, not determinations from missing statutory text. "
        "Schedule HR distinguishes local public hospitals from local public health authorities; clinic ownership alone does not establish the RHC Medicaid classification. "
        "The Texas Cyber Command definition treats a local government as covered through a services contract; separate training provisions cannot be inferred from that definition. "
        "District identity, Chapter 281 population and enabling authority, and Texas privacy or AI exclusions must be verified."
    )
    if f["small"]:
        entity += " A named Eastland or Runnels district is outside Chapter 281 on the corpus's population note; that does not resolve its own enabling act."
    if f["north"]:
        entity += " The policy names North Runnels; Chapter 1073 gives its board management authority, but successor or dissolution status is unverified."
    if f["program"]:
        entity += " The document describes a Part 2 program; verify the assertion and scope before relying on it."
    return dict(
        document_summary=summary,
        entity_type_analysis=entity,
        applicable_rules=laws,
        findings=findings,
        attorney_review=attorney,
        not_in_corpus=missing,
        disclaimer=DISCLAIMER,
    )


def main(argv):
    error = None
    contents = ""
    if len(argv) != 2:
        error = "Usage: python3 checker.py POLICY.md"
    else:
        try:
            with open(argv[1], "r", encoding="utf-8", newline="") as policy:
                contents = policy.read()
        except (OSError, UnicodeError):
            error = "The policy path was not readable as UTF-8."
    json.dump(check(contents, error), sys.stdout, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    sys.stdout.write("\n")
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
