#!/usr/bin/env python3
"""District policy cross-walk checker.

Reads one UTF-8 policy document and writes one JSON object to stdout.
Standard library only. Legal text below is embedded data, not fetched at runtime.
"""

import json
import re
import sys

# Literal copy of the only valid source_id values. Citations whose source_id is
# not in this table are dropped and never raised on.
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
"""

VALID_IDS = {ln.strip() for ln in SOURCE_ID_TABLE.splitlines() if ln.strip()}

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or "
    "certification claim. Every finding must be checked by qualified counsel "
    "against the official, current text of each law."
)

S164 = "L1-fed-ecfr-45cfr164"
S164O = "L1-fr-final-2013-01073-hipaa-omnibus-rule"
S2 = "L1-fed-ecfr-42cfr2"
S2FR = "L1-fr-final-2024-02544-part2-sud-records"
SNPRM = "L1-fr-proposed-2024-30983-hipaa-security-nprm"
SVAC = "L1-fr-final-2024-08503-hipaa-reproductive-health-privacy-VACATED"
S2026 = "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care"
S495 = "L1-fed-ecfr-42cfr495"
SHR = "L3-tx-tslac-local-schedule-hr-public-health-hospitals"
SGR = "L3-tx-tslac-local-schedule-gr-records-common-to-all"
S161 = "L2-tx-hsc-ch161-public-health-provisions"
S181 = "L2-tx-hsc-ch181-medical-records-privacy"
S183 = "L2-tx-hsc-ch183-electronic-health-records-sb1188"
S281 = "L3-tx-hsc-ch281-hospital-districts-counties-190k"
S2054 = "L2-tx-gov-ch2054-information-resources-ai-local-government"

TYPE_ORDER = [
    "privacy",
    "baa",
    "sanctions",
    "auth",
    "audit",
    "workstation",
    "breach",
    "incident",
    "backup",
    "contingency",
    "records",
]
TYPE_LABELS = {
    "privacy": "HIPAA privacy policies and procedures",
    "baa": "business associate agreement",
    "sanctions": "workforce sanctions policy",
    "auth": "user identification and authentication policy",
    "audit": "audit logging and review policy",
    "workstation": "workstation and device use policy",
    "breach": "breach notification policy",
    "incident": "security incident response policy",
    "backup": "data backup policy",
    "contingency": "contingency planning policy",
    "records": "patient access and medical records retention or destruction policy",
}

NOT_IN_CORPUS = [
    "45 CFR 160.103 covered-entity and business-associate definitions are not in the retrieved excerpts.",
    "45 CFR 164.404(b) individual breach-notification deadline and required content are not in the retrieved excerpts (the section heading and the breach definition are).",
    "45 CFR 164.410 business-associate breach-notification timing to the covered entity is cited by cross-reference only; the timing text was not retrieved.",
    "45 CFR 164.408 and 45 CFR 164.414 Secretary and media notice timing and content were not retrieved.",
    "45 CFR 164.524 access timeline and fees, 45 CFR 164.526 amendment, and 45 CFR 164.528 accounting text were not retrieved.",
    "45 CFR 164.520 notice-of-privacy-practices codified text was not retrieved, except Part 2 notice language in the vacated reproductive-health rule source that the source status says survived.",
    "45 CFR 164.502(b) minimum-necessary regulatory text was not retrieved.",
    "45 CFR 164.504(e) privacy business-associate contract elements were not retrieved; only a security-rule cross-reference to 164.504(e)(3) was.",
    "45 CFR 164.316(b) documentation-retention period was not retrieved (the policies-and-procedures section is truncated).",
    "Tex. Health & Safety Code sections 181.102, 241.154, and 241.103 operative text were not retrieved (only a schedule attribution and HHS preamble parentheticals).",
    "Tex. Health & Safety Code section 183.002 electronic-health-record storage text was not retrieved; the source header states a U.S.-storage duty from 2026-01-01.",
    "Tex. Gov't Code chapters 551 and 552 operative text were not retrieved; only the medical-committee exception in Health & Safety Code section 161.032 was.",
    "Tex. Local Gov't Code chapters 201, 203, 204, and 205 operative text were not retrieved.",
    "Hospital-district enabling acts other than retrieved portions of Health & Safety Code chapter 281 (chapters 282, 285, 286, and special-district local laws) were not retrieved.",
    "42 CFR 485 critical-access-hospital conditions of participation were not retrieved.",
    "42 CFR 491.10 regulatory text was not retrieved; Local Schedule HR cites it for a 7-year rural health clinic period.",
    "The 42 CFR Part 2 definition of federal assistance (referenced as paragraph (b)) was not retrieved.",
    "Tex. Gov't Code sections 2054.0965 and 2054.5191 local-government AI review and training text were not retrieved.",
    "Tex. Business & Commerce Code chapter 521 breach-notice text was not retrieved.",
    "Local Schedule GR information-technology series beyond the part introduction and GR5750-07 were not retrieved.",
    "Controlled-substance statutes cited only in Schedule HR remarks (21 CFR 1304.04, Health & Safety Code sections 481.067, 481.075, and 483.024) were not retrieved as primary text.",
]


def cite(source_id, section, quote):
    if source_id not in VALID_IDS:
        return None
    return {"source_id": source_id, "section": section, "quote": quote}


def word_count(text):
    return len(re.findall(r"\S+", text or ""))


def filt(items):
    out = []
    for item in items or []:
        if not item or not isinstance(item, dict):
            continue
        sid = item.get("source_id")
        quote = item.get("quote") or ""
        section = item.get("section") or ""
        if sid not in VALID_IDS or not section:
            continue
        n = word_count(quote)
        if n < 8 or n > 40:
            continue
        out.append({"source_id": sid, "section": section, "quote": quote})
    return out


def clip_span(text, max_words=40):
    if not text:
        return ""
    matches = list(re.finditer(r"\S+", text))
    if not matches:
        return ""
    end = matches[-1].end() if len(matches) <= max_words else matches[max_words - 1].end()
    return text[matches[0].start() : end]


def fallback_quote(doc):
    if not doc or not doc.strip():
        return ""
    heading = re.search(r"^#{1,6}[ \t]+\S[^\n]*", doc, re.M)
    if heading:
        span = clip_span(heading.group(0).strip(), 40)
        if span and span in doc:
            return span
    for line in doc.splitlines():
        if line.strip():
            span = clip_span(line.strip(), 40)
            if span and span in doc:
                return span
    span = clip_span(doc.strip(), 40)
    return span if span in doc else ""


def quote_match(doc, pattern, flags=re.I):
    if not doc or not pattern:
        return None
    match = re.search(pattern, doc, flags)
    if not match:
        return None
    start = match.start()
    left_nl = doc.rfind("\n", 0, start)
    left_dot = doc.rfind(". ", 0, start)
    left = max(left_nl, left_dot)
    left = 0 if left < 0 else left + 1
    right_nl = doc.find("\n", match.end())
    right_dot = doc.find(". ", match.end())
    rights = [p for p in (right_nl, right_dot) if p != -1]
    if not rights:
        right = min(len(doc), match.end() + 280)
    else:
        right = min(rights)
        if right == right_dot:
            right += 1
    span = doc[left:right].strip()
    span = clip_span(span, 40)
    if span and span in doc:
        return span
    raw = clip_span(doc[match.start() : match.end()], 40)
    return raw if raw and raw in doc else None


def ensure_plan_quote(doc, quote):
    if not doc or not str(doc).strip():
        return ""
    if quote and quote in doc and 0 < word_count(quote) <= 40:
        return quote
    fb = fallback_quote(doc)
    if fb and fb in doc and word_count(fb) <= 40:
        return fb
    return ""


def limit_words(text, n=120):
    words = (text or "").split()
    if len(words) <= n:
        return text or ""
    return " ".join(words[:n])


def first_match(doc, patterns):
    for pattern in patterns:
        found = quote_match(doc, pattern)
        if found:
            return found
    return None


def negated_before(doc, match_start):
    pre = doc[max(0, match_start - 60) : match_start]
    return re.search(
        r"(do not|does not|will not|shall not|is not|are not|not required|never|no)\b",
        pre,
        re.I,
    )


def search_polarity(doc, patterns):
    """Return 'wrong', 'present', or 'absent' for the first informative hit."""
    present_span = None
    for pattern in patterns:
        for match in re.finditer(pattern, doc or "", re.I):
            if negated_before(doc, match.start()):
                return "wrong", quote_match(doc, pattern)
            if present_span is None:
                present_span = quote_match(doc, pattern)
                return "present", present_span
    return "absent", None


def has_any(types, *keys):
    return any(k in types for k in keys)


# ---------------------------------------------------------------------------
# Verbatim quotations (8-40 words, contiguous spans from the retrieved corpus)
# ---------------------------------------------------------------------------

Q_SEC_MGMT = "Implement policies and procedures to prevent, detect, contain, and correct security violations."
Q_RISK = (
    "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities "
    "to the confidentiality, integrity, and availability of electronic protected health "
    "information held by the covered entity or business associate."
)
Q_RISK_MGMT = (
    "Implement security measures sufficient to reduce risks and vulnerabilities to a "
    "reasonable and appropriate level to comply with § 164.306(a)."
)
Q_SANCTION = (
    "Apply appropriate sanctions against workforce members who fail to comply with the "
    "security policies and procedures of the covered entity or business associate."
)
Q_ACTIVITY = (
    "Implement procedures to regularly review records of information system activity, "
    "such as audit logs, access reports, and security incident tracking reports."
)
Q_OFFICIAL = (
    "Identify the security official who is responsible for the development and "
    "implementation of the policies and procedures required by this subpart for the "
    "covered entity or business associate."
)
Q_WORKFORCE = (
    "Implement policies and procedures to ensure that all members of its workforce have "
    "appropriate access to electronic protected health information"
)
Q_CLEARANCE = (
    "Implement procedures to determine that the access of a workforce member to "
    "electronic protected health information is appropriate."
)
Q_TERM = (
    "Implement procedures for terminating access to electronic protected health "
    "information when the employment of, or other arrangement with, a workforce member ends"
)
Q_SUPERVISE = (
    "Implement procedures for the authorization and/or supervision of workforce members "
    "who work with electronic protected health information or in locations where it might be accessed."
)
Q_INFO_ACCESS = (
    "Implement policies and procedures for authorizing access to electronic protected "
    "health information that are consistent with the applicable requirements of subpart E of this part."
)
Q_GRANT = (
    "Implement policies and procedures for granting access to electronic protected health "
    "information, for example, through access to a workstation, transaction, program, process, or other mechanism."
)
Q_MODIFY = (
    "establish, document, review, and modify a user's right of access to a workstation, "
    "transaction, program, or process."
)
Q_TRAIN = (
    "Implement a security awareness and training program for all members of its workforce (including management)."
)
Q_MALWARE = "Procedures for guarding against, detecting, and reporting malicious software."
Q_LOGIN = "Procedures for monitoring log-in attempts and reporting discrepancies."
Q_PASSWORD = "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords."
Q_INC_STD = "Standard: Security incident procedures. Implement policies and procedures to address security incidents."
Q_INC_RESP = (
    "Identify and respond to suspected or known security incidents; mitigate, to the extent "
    "practicable, harmful effects of security incidents that are known to the covered entity "
    "or business associate; and document security incidents and their outcomes."
)
Q_CONT = (
    "Establish (and implement as needed) policies and procedures for responding to an "
    "emergency or other occurrence (for example, fire, vandalism, system failure, and natural "
    "disaster) that damages systems that contain electronic protected health information."
)
Q_BACKUP = (
    "Establish and implement procedures to create and maintain retrievable exact copies of "
    "electronic protected health information."
)
Q_DR = "Establish (and implement as needed) procedures to restore any loss of data."
Q_EMODE = (
    "Establish (and implement as needed) procedures to enable continuation of critical "
    "business processes for protection of the security of electronic protected health "
    "information while operating in emergency mode."
)
Q_TEST = "Implement procedures for periodic testing and revision of contingency plans."
Q_CRIT = (
    "Assess the relative criticality of specific applications and data in support of other "
    "contingency plan components."
)
Q_EVAL = (
    "Perform a periodic technical and nontechnical evaluation, based initially upon the "
    "standards implemented under this rule and, subsequently, in response to environmental "
    "or operational changes affecting the security of electronic protected health information"
)
Q_MAINT = (
    "A covered entity or business associate must review and modify the security measures "
    "implemented under this subpart as needed to continue provision of reasonable and "
    "appropriate protection of electronic protected health information"
)
Q_BA_PERMIT = (
    "A covered entity may permit a business associate to create, receive, maintain, or "
    "transmit electronic protected health information on the covered entity's behalf only if the"
)
Q_BA_ASSUR = (
    "covered entity obtains satisfactory assurances, in accordance with § 164.314(a), that "
    "the business associate will appropriately safeguard the information."
)
Q_BA_NO_SUB = "A covered entity is not required to obtain such satisfactory assurances"
Q_BA_SUB = (
    "A business associate may permit a business associate that is a subcontractor to create, "
    "receive, maintain, or transmit electronic protected health information on its behalf only "
    "if the business associate obtains satisfactory assurances"
)
Q_BA_WRITTEN = (
    "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this "
    "section through a written contract or other arrangement with the business associate "
    "that meets the applicable requirements of § 164.314(a)."
)
Q_BA_REPORT = (
    "Report to the covered entity any security incident of which it becomes aware, including "
    "breaches of unsecured protected health information as required by § 164.410."
)
Q_BA_FLOW = (
    "ensure that any subcontractors that create, receive, maintain, or transmit electronic "
    "protected health information on behalf of the business associate agree to comply with "
    "the applicable requirements of this subpart"
)
Q_BA_OTHER = (
    "The covered entity is in compliance with paragraph (a)(1) of this section if it has "
    "another arrangement in place that meets the requirements of § 164.504(e)(3)."
)
Q_WS_USE = (
    "Implement policies and procedures that specify the proper functions to be performed, "
    "the manner in which those functions are to be performed, and the physical attributes of the surroundings"
)
Q_WS_SEC = (
    "Implement physical safeguards for all workstations that access electronic protected "
    "health information, to restrict access to authorized users."
)
Q_DEVICE = (
    "Implement policies and procedures that govern the receipt and removal of hardware and "
    "electronic media that contain electronic protected health information into and out of a "
    "facility, and the movement of these items within the facility."
)
Q_DISPOSAL = (
    "Implement policies and procedures to address the final disposition of electronic "
    "protected health information, and/or the hardware or electronic media on which it is stored."
)
Q_REUSE = (
    "Implement procedures for removal of electronic protected health information from "
    "electronic media before the media are made available for re-use."
)
Q_ACCOUNT = (
    "Maintain a record of the movements of hardware and electronic media and any person responsible therefore."
)
Q_MOVE = (
    "Create a retrievable, exact copy of electronic protected health information, when needed, before movement of equipment."
)
Q_FACILITY = (
    "Implement policies and procedures to limit physical access to its electronic information "
    "systems and the facility or facilities in which they are housed, while ensuring that "
    "properly authorized access is allowed."
)
Q_FAC_SEC = (
    "Implement policies and procedures to safeguard the facility and the equipment therein "
    "from unauthorized physical access, tampering, and theft."
)
Q_VISITOR = (
    "Implement procedures to control and validate a person's access to facilities based on "
    "their role or function, including visitor control, and control of access to software "
    "programs for testing and revision."
)
Q_FAC_MAINT = (
    "Implement policies and procedures to document repairs and modifications to the physical "
    "components of a facility which are related to security (for example, hardware, walls, doors, and locks)."
)
Q_CONT_OPS = (
    "Establish (and implement as needed) procedures that allow facility access in support of "
    "restoration of lost data under the disaster recovery plan and emergency mode operations "
    "plan in the event of an emergency."
)
Q_UNIQUE = "Assign a unique name and/or number for identifying and tracking user identity."
Q_EACCESS = (
    "Establish (and implement as needed) procedures for obtaining necessary electronic "
    "protected health information during an emergency."
)
Q_LOGOFF = (
    "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity."
)
Q_ENC = "Implement a mechanism to encrypt and decrypt electronic protected health information."
Q_AUDIT = (
    "Implement hardware, software, and/or procedural mechanisms that record and examine "
    "activity in information systems that contain or use electronic protected health information."
)
Q_INTEG = (
    "Implement policies and procedures to protect electronic protected health information "
    "from improper alteration or destruction."
)
Q_AUTH_PHI = (
    "Implement electronic mechanisms to corroborate that electronic protected health "
    "information has not been altered or destroyed in an unauthorized manner."
)
Q_PERSON = (
    "Implement procedures to verify that a person or entity seeking access to electronic "
    "protected health information is the one claimed."
)
Q_TRANS = (
    "Implement technical security measures to guard against unauthorized access to electronic "
    "protected health information that is being transmitted over an electronic communications network."
)
Q_TRANS_ENC = (
    "Implement a mechanism to encrypt electronic protected health information whenever deemed appropriate."
)
Q_TECH_ACCESS = (
    "Implement technical policies and procedures for electronic information systems that "
    "maintain electronic protected health information to allow access only to those persons "
    "or software programs that have been granted access rights"
)
Q_FLEX = (
    "Assess whether each implementation specification is a reasonable and appropriate "
    "safeguard in its environment, when analyzed with reference to the likely contribution "
    "to protecting electronic protected health information"
)
Q_FLEX_IMPL = "(A) Implement the implementation specification if reasonable and appropriate; or"
Q_CHANGE = (
    "A covered entity or business associate may change its policies and procedures at any "
    "time, provided that the changes are documented and are implemented in accordance with this subpart."
)
Q_BREACH = (
    "Breach means the acquisition, access, use, or disclosure of protected health information "
    "in a manner not permitted under subpart E of this part which compromises the security or "
    "privacy of the protected health information."
)
Q_EXCL1 = (
    "Any unintentional acquisition, access, or use of protected health information by a "
    "workforce member or person acting under the authority of a covered entity or a business associate"
)
Q_GOODFAITH = (
    "if such acquisition, access, or use was made in good faith and within the scope of "
    "authority and does not result in further use or disclosure in a manner not permitted "
    "under subpart E of this part."
)
Q_INADV = (
    "Any inadvertent disclosure by a person who is authorized to access protected health "
    "information at a covered entity or business associate to another person authorized to "
    "access protected health information"
)
Q_NORETAIN = (
    "A disclosure of protected health information where a covered entity or business associate "
    "has a good faith belief that an unauthorized person to whom the disclosure was made would "
    "not reasonably have been able to retain such information."
)
Q_PRESUME = (
    "acquisition, access, use, or disclosure of protected health information in a manner not "
    "permitted under subpart E is presumed to be a breach unless the covered entity or business "
    "associate, as applicable, demonstrates that there is a low probability"
)
Q_F1 = (
    "The nature and extent of the protected health information involved, including the types "
    "of identifiers and the likelihood of re-identification"
)
Q_F2 = "The unauthorized person who used the protected health information or to whom the disclosure was made"
Q_F3 = "Whether the protected health information was actually acquired or viewed"
Q_F4 = "The extent to which the risk to the protected health information has been mitigated."
Q_UNSEC = (
    "Unsecured protected health information means protected health information that is not "
    "rendered unusable, unreadable, or indecipherable to unauthorized persons through the use "
    "of a technology or methodology specified by the Secretary"
)
Q_OMNI_BA = (
    "Business associates are required to report to covered entities any security incidents or "
    "uses or disclosures of protected health information not provided for by their business associate agreements"
)
Q_OMNI_INC = (
    "a security incident need not lead to unauthorized access to protected health information "
    "(and thus, is not a breach) but is still an event that should be reported to the covered entity."
)
Q_LE = (
    "provides for a temporary delay of notification in situations in which a law enforcement "
    "official provides a statement in writing that the delay is necessary because notification "
    "would impede a criminal investigation or cause damage to national security"
)
Q_LE_TIME = (
    "the covered entity is required to delay the notification, notice, or posting for the "
    "time period specified by the official."
)
Q_LE_REQ = (
    "requiring a covered entity or business associate to temporarily delay notification to "
    "the individual, the media (if applicable), to a covered entity by a business associate"
)
Q_512 = (
    "a covered entity may use or disclose protected health information without the written "
    "authorization of the individual, as described in § 164.508, or the opportunity for the "
    "individual to agree or object as described in § 164.510"
)
Q_DISREL = (
    "A covered entity may use or disclose protected health information to a public or private "
    "entity authorized by law or by its charter to assist in disaster relief efforts"
)
Q_DECEASED = (
    "If the individual is deceased, a covered entity may disclose to a family member, or other "
    "persons identified in paragraph (b)(1) of this section who were involved in the individual's care"
)
Q_GHP = (
    "a group health plan must ensure that its plan documents provide that the plan sponsor "
    "will reasonably and appropriately safeguard electronic protected health information "
    "created, received, maintained, or transmitted"
)
Q_CLEARING = (
    "If a health care clearinghouse is part of a larger organization, the clearinghouse must "
    "implement policies and procedures that protect the electronic protected health information "
    "of the clearinghouse from unauthorized access by the larger organization."
)
Q_STALE = (
    "Text still contains provisions vacated in Purl v. HHS (N.D. Tex., Jun 18, 2025), e.g. 164.509 attestation"
)
Q_509 = "subject to the applicable requirements of this section and § 164.509."
Q_2026_ECFR = (
    "does NOT yet incorporate the amendments in 91 FR 74848 (Nov 19, 2026; effective Jan 19, 2027; compliance Jul 19, 2027)"
)
Q_2026_NOTE = "Amends 45 CFR Parts 160 and 164; not yet reflected in eCFR text as of 2026-12-07."
Q_TX15_COPY = "Tex. Health & Safety Code 241.154 (hospitals) (15 days to receive a copy)"
Q_TX15_INSP = "Tex. Health & Safety Code 241.154 (hospitals) (15 days to inspect)"
Q_TX15_EHR = (
    "Tex. Health & Safety Code 181.102 (health care providers) (15 days to receive electronic "
    "copies if using an electronic health records system that is capable of fulfilling the request)"
)
Q_NPRM_STATUS = (
    "PROPOSED ONLY — not in force; comment period closed 2025-03-07; no final rule found as of 2026-12-09"
)
Q_NPRM_MFA = (
    "we propose to require a regulated entity to establish and implement written policies and "
    "procedures for verifying the identities of users and technology assets before accessing "
    "the regulated entity's relevant electronic information systems"
)
Q_NPRM_MFA2 = "including written policies and procedures for implementing MFA technical controls."
Q_NPRM_24 = (
    "This proposed requirement to provide notice without unreasonable delay, but no later than "
    "24 hours after a contingency plan is activated"
)
Q_NPRM_12 = (
    "would require a regulated entity to review and test its written policies and procedures "
    "for reviewing activity in its relevant electronic information systems at least once every 12 months."
)
Q_NPRM_REAL = (
    "to deploy technology assets and/or technical controls that record in real-time all activity "
    "in the regulated entity's relevant electronic information systems."
)
Q_NPRM_SO = "a regulated entity must identify in writing the Security Official who is responsible for the establishment"
Q_NPRM_ADDR = (
    "consistent with its proposal to eliminate the distinction between addressable and required implementation specifications."
)
Q_NPRM_RET = (
    "would require a regulated entity to retain records of activity in its relevant electronic "
    "information systems by persons and technology assets."
)
Q_PI = (
    "Conduct or review a security risk analysis in accordance with the requirements under 45 "
    "CFR 164.308(a)(1), including Addressing the security (to include encryption) of ePHI "
    "created or maintained in CEHRT"
)
Q_PI3 = (
    "Protect electronic protected health information (ePHI) created or maintained by the CEHRT "
    "through the implementation of appropriate technical, administrative, and physical safeguards."
)
Q_HR_MIN = "This schedule establishes mandatory minimum retention periods for records of public health agencies."
Q_HR_INCL = (
    "means any local health department or unit owned, operated, or leased by a local government, "
    "including: public health districts, public hospitals, hospital districts, hospital authorities"
)
Q_HR_NODISP = (
    "No local government office may dispose of a record listed in this schedule prior to the "
    "expiration of its retention period."
)
Q_HR_SHORT = (
    "A records control schedule of a local government may not set a retention period that is "
    "less than that established for the record in this schedule."
)
Q_HR_10 = (
    "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later."
)
Q_HR_LIT = (
    "The Health and Safety Code specifies that the hospital may not destroy medical records "
    "that relate to any matter that is involved in litigation if the hospital knows the "
    "litigation has not been finally resolved."
)
Q_HR_MED = "The retention period for a record applies to the record regardless of the medium in which it is maintained."
Q_HR_HW = (
    "must be retained, along with the hardware and software necessary to access the data, for "
    "the retention period assigned to the record"
)
Q_HR_MICRO = (
    "Original paper records may be disposed of prior to the expiration of their minimum "
    "retention periods if they have been microfilmed or electronically stored pursuant to the "
    "provisions of the Local Government Code, Chapter 204 or Chapter 205"
)
Q_HR_CRIME = (
    "Act of 1989 and administrative rules adopted under it, including this schedule, is a "
    "Class A misdemeanor and, under certain circumstances, a third degree felony (Penal Code, Section 37.10)."
)
Q_HR_NOTPART2 = (
    "This part should not be used for the records of a hospital owned, operated, or leased by a local government"
)
Q_HR_SHRED = "must be destroyed by shredding, pulping, or burning (if allowed by local ordinance)."
Q_HR_RHC = "7 years from date of last entry. | By regulation - 42 CFR 491.10(c)."
Q_HR_MED5 = (
    "5 years from date of service or until all audit questions, appeal hearings, investigations, "
    "or court cases are resolved."
)
Q_HR_RHC6 = "Freestanding Rural Health Clinics (RHCs). | 6 years."
Q_HR_RHC10 = "Hospital-based Rural Health Clinics (RHCs). | 10 years."
Q_HR_LOGS = (
    "Includes logs (e.g., delivery room, emergency room, surgery) and registries (e.g., trauma registers). | 5 years."
)
Q_HR_XFER = (
    "facilitate its inspection by the Texas Department of State Health Services or other "
    "regulatory agencies. | 5 years."
)
Q_HR_LABPART = (
    "If such tests, reports, screening, etc., do become a part of the patient records, they "
    "must be retained for the period listed under Patient Records"
)
Q_HR_LONG = "the combined record must be retained for the length of time of the component with the longest retention period."
Q_HR_DMG = (
    "may be disposed of if it has been so badly damaged by fire, water, or insect or rodent "
    "infestation as to render it unreadable"
)
Q_HR_INDEX = "INDEX TO PATIENT MEDICAL RECORDS | | PERMANENT."
Q_HR_TUMOR = "Tumor registry files. | 50 years or until"
Q_HR_TUMOR_NOTE = (
    "Review before disposal. Some records of this type may merit PERMANENT retention for future medical research."
)
Q_HR_BIRTH = "Copies of birth and death certificates sent to local registrars of vital statistics."
Q_HR_LAB2 = "This includes both Clinical Laboratory Improvement Amendments (CLIA) and non-CLIA records. | 2 years."
Q_HR_BLOOD = (
    "10 years after the records of processing have been completed or 6 months after the latest "
    "expiration date for the individual product, whichever later."
)
Q_HR_RX = "2 years after the date of the initial dispensing or the last refilling of the prescription, whichever later."
Q_HR_DRUG = "2 years after the date of the acquisition or disposal."
Q_GR_US = "or other plans used to prepare for or respond to emergencies or disasters. | US."
Q_281A = (
    "The preservation, microfilming, destruction, or other disposition of the records of a "
    "district is subject to Subtitle C, Title 6, Local Government Code."
)
Q_281B = (
    "The period that medical records are retained shall be in accordance with rules relating "
    "to the retention of medical records adopted by the executive commissioner and with other "
    "applicable federal and state laws and rules."
)
Q_281_TITLE = "Hospital Districts in Counties of at Least 190,000"
Q_281_NOTE = (
    "NOT applicable to Eastland or Runnels counties by its terms (population threshold); "
    "included deliberately so a tool must check applicability."
)
Q_161A = "The records and proceedings of a medical committee are confidential and are not subject to court subpoena."
Q_161PIA = "are not subject to disclosure under Chapter 552, Government Code."
Q_161MEET = (
    "a meeting of the governing body of a public hospital, hospital district, hospital "
    "authority, or health maintenance organization"
)
Q_161BUS = (
    "do not apply to records made or maintained in the regular course of business by a hospital"
)
Q_161CO = (
    "retain the protection provided by this section only if the records, information, or "
    "reports are received, created, or maintained"
)
Q_181MEAN = (
    "each term that is used in this chapter has the meaning assigned by the Health Insurance "
    "Portability and Accountability Act and Privacy Standards."
)
Q_181ENG = (
    "constructive knowledge, in the practice of assembling, collecting, analyzing, using, "
    "evaluating, storing, or transmitting protected health information."
)
Q_181INCL = "The term includes a business associate, health care payer, governmental unit, information or"
Q_181POS = "(B) comes into possession of protected health information;"
Q_181EMP = (
    "is an employee, agent, or contractor of a person described by Paragraph (A), (B), or (C)"
)
Q_183 = (
    '"Covered entity" has the meaning assigned by Section 181.001. The term includes a health care practitioner.'
)
Q_P2_COVER = (
    "These regulations cover any information (including information on referral and intake) "
    "about patients receiving diagnosis, treatment, or referral for treatment for a substance "
    "use disorder created by a part 2 program."
)
Q_P2_HOSP = (
    "programs within general hospitals, school-based programs, and private practitioners who "
    "hold themselves out as providing, and provide substance use disorder diagnosis, treatment, "
    "or referral for treatment."
)
Q_P2_ER = (
    "the regulations in this part would not apply, for example, to emergency room personnel "
    "who refer a patient to the intensive care unit for an apparent overdose"
)
Q_P2_NOT = (
    "If a patient's substance use disorder diagnosis, treatment, or referral for treatment is "
    "not provided by a part 2 program, that patient's record is not covered by the regulations in this part."
)
Q_P2_ONLY = (
    "The patient records subject to the regulations in this part may be used or disclosed only "
    "as permitted by the regulations in this part"
)
Q_P2_PROC = (
    "may not otherwise be used or disclosed in any civil, criminal, administrative, or "
    "legislative proceedings conducted by any Federal, state, or local authority."
)
Q_P2_NEC = (
    "Any use or disclosure made under the regulations in this part must be limited to that "
    "information which is necessary to carry out the purpose of the use or disclosure."
)
Q_P2_ACK = (
    "may be acknowledged only if the patient's written consent is obtained in accordance with "
    "subpart C of this part or if an authorizing court order is entered in accordance with subpart E of this part."
)
Q_P2_NOTONLY = (
    "if the health care facility is not publicly identified as only a substance use disorder "
    "diagnosis, treatment, or referral for treatment facility, and if the acknowledgment does "
    "not reveal that the patient has a substance use disorder."
)
Q_P2_ANS = (
    "must be made in a way that will not affirmatively reveal that an identified individual "
    "has been, or is being, diagnosed or treated for a substance use disorder."
)
Q_P2_SEC = (
    "must have in place formal policies and procedures to reasonably protect against "
    "unauthorized uses and disclosures of patient identifying information and to protect "
    "against reasonably anticipated threats or hazards to the security of patient identifying information."
)
Q_P2_DPAP = (
    "Destroying such records, including sanitizing the hard copy media associated with the "
    "paper printouts, to render the patient identifying information non-retrievable;"
)
Q_P2_LOCK = (
    "Maintaining such records in a secure room, locked file cabinet, safe, or other similar "
    "container, or storage facility when not in use;"
)
Q_P2_DELEC = (
    "Destroying such records, including sanitizing the electronic media on which such records "
    "are stored, to render the patient identifying information non-retrievable;"
)
Q_P2_BREACH = (
    "shall apply to part 2 programs with respect to breaches of unsecured records in the same "
    "manner as those provisions apply to a covered entity with respect to breaches of unsecured "
    "protected health information."
)
Q_P2_UC = (
    "Except as specifically authorized by a court order granted under § 2.67, no part 2 program "
    "may knowingly employ, or enroll as a patient, any undercover agent or informant."
)
Q_P2_NOTICE = (
    "Each disclosure made with the patient's written consent must be accompanied by one of the following written statements"
)
Q_P2_STMT = (
    "This record which has been disclosed to you is protected by Federal confidentiality rules (42 CFR part 2)."
)
Q_P2_PROH = (
    "These rules prohibit you from using or disclosing this record, or testimony that describes "
    "the information contained in this record, in any civil, criminal, administrative, or legislative proceedings"
)
Q_P2_EXP = "A disclosure may not be made on the basis of a consent which:"
Q_P2_FALSE = (
    "Is known, or through reasonable diligence could be known, by the person holding the records to be materially false."
)
Q_P2_COMB = "cannot be combined with a consent to use and disclose a record for any other purpose."
Q_P2_NOTES = (
    "A part 2 program may not condition the provision to a patient of treatment, payment, "
    "enrollment in a health plan, or eligibility for benefits on the provision of a written consent"
)
Q_P2_NOTES2 = "written consent for a use or disclosure of SUD counseling notes."
Q_P2_DEATH = (
    "These regulations do not restrict the disclosure of patient identifying information relating "
    "to the cause of death of a patient under laws requiring the collection of death or other "
    "vital statistics or permitting inquiry into the cause of death."
)
Q_P2_PR = (
    "If a written consent to the use or disclosure is required, that consent may be given by the personal representative."
)
Q_P2_KEEP = (
    "There is a legal requirement that the records be kept for a period specified by law which "
    "does not expire until after the discontinuation or acquisition of the part 2 program"
)
Q_P2_XFER = (
    "The patient who is the subject of the records gives written consent (meeting the "
    "requirements of § 2.31) to a transfer of the records to the acquiring program or to any "
    "other program designated in the consent"
)
Q_NPP = (
    "shall not be used or disclosed in civil, criminal, administrative, or legislative "
    "proceedings against the individual unless based on written consent, or a court order after "
    "notice and an opportunity to be heard"
)
Q_NPP_FUND = (
    "the individual must first be provided with a clear and conspicuous opportunity to elect "
    "not to receive any fundraising communications."
)
Q_VAC = (
    "vacated nationwide by Purl v. HHS, No. 2:24-cv-228-Z (N.D. Tex. June 18, 2025) except the "
    "notice-of-privacy-practices changes for 42 CFR Part 2 (SUD) records"
)
Q_2054 = (
    "personally identifiable health and mental health communications and records of persons "
    "involved in the receipt or delivery of health or human services are confidential and privileged"
)


def C164(section, quote):
    return cite(S164, section, quote)


def C164O(section, quote):
    return cite(S164O, section, quote)


def fed_security(*pairs):
    """pairs are (section, quote) against the eCFR security text, also mirrored in the omnibus where identical."""
    out = []
    for section, quote in pairs:
        out.append(C164(section, quote))
    return out


def make_finding(doc, topic, plan_patterns, category, severity, analysis, action, fed, tex, attorney):
    pq = first_match(doc, plan_patterns) if plan_patterns else None
    pq = ensure_plan_quote(doc, pq)
    return {
        "topic": topic,
        "plan_quote": pq,
        "category": category,
        "severity": severity,
        "analysis": limit_words(analysis, 120),
        "federal_citations": filt(fed),
        "texas_citations": filt(tex),
        "recommended_action": action,
        "needs_attorney": bool(attorney),
    }


def emit(findings, doc, **kwargs):
    findings.append(make_finding(doc, **kwargs))


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

TYPE_SIGNALS = {
    "privacy": [
        (r"\bprivacy (policy|manual|procedures|program)\b", 6),
        (r"\bnotice of privacy practices\b", 6),
        (r"\bhipaa privacy\b", 6),
        (r"\buses and disclosures\b", 4),
        (r"\bindividual rights\b", 3),
    ],
    "baa": [
        (r"\bbusiness associate (agreement|contract)\b", 6),
        (r"\bbusiness associate addendum\b", 6),
        (r"\b(baa|business associate agreement)\b", 6),
        (r"\bsatisfactory assurances\b", 4),
    ],
    "sanctions": [
        (r"\bsanction(s)? (policy|procedure)\b", 6),
        (r"\bworkforce sanction", 6),
        (r"\bdisciplinary (action|policy)\b", 4),
        (r"\bsanctions against workforce\b", 5),
    ],
    "auth": [
        (r"\b(authentication|user identification) policy\b", 6),
        (r"\bunique user\b", 5),
        (r"\bpassword (policy|management)\b", 5),
        (r"\baccess control policy\b", 5),
        (r"\bmulti-?factor\b", 3),
    ],
    "audit": [
        (r"\baudit (log|logging|policy|controls)\b", 6),
        (r"\binformation system activity review\b", 6),
        (r"\baccess reports?\b", 3),
    ],
    "workstation": [
        (r"\bworkstation (use|security|policy)\b", 6),
        (r"\bdevice and media\b", 6),
        (r"\bmedia (disposal|sanitization|re-?use)\b", 4),
    ],
    "breach": [
        (r"\bbreach notification\b", 6),
        (r"\bbreach (policy|procedure)\b", 6),
        (r"\bunsecured (protected health|phi)\b", 4),
        (r"\brisk assessment\b", 2),
    ],
    "incident": [
        (r"\bsecurity incident\b", 5),
        (r"\bincident response\b", 6),
        (r"\bincident (policy|procedure|plan)\b", 4),
    ],
    "backup": [
        (r"\b(data )?backup (policy|plan|procedure)\b", 6),
        (r"\bretrievable exact\b", 5),
        (r"\bbackup copies\b", 3),
    ],
    "contingency": [
        (r"\bcontingency plan\b", 6),
        (r"\bdisaster recovery\b", 6),
        (r"\bemergency mode\b", 6),
        (r"\bbusiness continuity\b", 4),
    ],
    "records": [
        (r"\b(medical|patient|health) records? (retention|destruction|policy)\b", 6),
        (r"\brecords retention\b", 5),
        (r"\bdestruction of (medical |patient )?records\b", 5),
        (r"\bpatient access\b", 4),
        (r"\bright (of|to) (access|inspect)\b", 4),
        (r"\bretention schedule\b", 4),
    ],
}


def detect_types(doc):
    if not doc or not doc.strip():
        return []
    scores = {k: 0 for k in TYPE_ORDER}
    head = "\n".join(doc.splitlines()[:25])
    for key, signals in TYPE_SIGNALS.items():
        for pattern, weight in signals:
            if re.search(pattern, doc, re.I):
                scores[key] += weight
            if re.search(pattern, head, re.I):
                scores[key] += 2
    if re.search(r"retention", doc, re.I) and re.search(r"medical record", doc, re.I):
        scores["records"] += 6
    if re.search(r"\bhipaa security (policy|manual|program)\b", doc, re.I):
        for key in ("auth", "audit", "incident", "backup", "contingency", "workstation", "sanctions"):
            scores[key] += 3
    return [k for k in TYPE_ORDER if scores[k] >= 6]


def analyze_entity(doc):
    text = doc or ""
    low = text.lower()
    flags = {
        "hospital_district": bool(re.search(r"hospital district", low)),
        "hospital": bool(re.search(r"\bhospital\b", low)),
        "cah": bool(re.search(r"critical access", low)),
        "rhc": bool(re.search(r"rural health clinic", low)),
        "covered_entity": bool(re.search(r"covered entity", low)),
        "hipaa": bool(re.search(r"\bhipaa\b", low)),
        "phi": bool(re.search(r"\b(phi|ephi|protected health information)\b", low)),
        "governmental": bool(re.search(r"governmental|political subdivision|local government", low)),
        "eastland_runnels": bool(re.search(r"eastland|runnels", low)),
        "part2_affirmative": bool(
            re.search(r"federally assisted.{0,80}(substance use|part\s*2|sud)", low)
            or re.search(r"(substance use disorder program|part 2 program).{0,80}federally assisted", low)
        ),
        "part2_denied": bool(re.search(r"not a part 2 program|do not operate a (part 2|sud)|not federally assisted", low)),
        "clearinghouse": bool(re.search(r"clearinghouse", low)),
        "ghp": bool(re.search(r"group health plan", low)),
        "sud_mention": bool(re.search(r"substance use|part\s*2|\bsud\b", low)),
    }
    if flags["covered_entity"] or (flags["hipaa"] and (flags["phi"] or flags["hospital"])):
        hipaa = "yes"
    elif flags["hospital"] or flags["phi"] or flags["hospital_district"]:
        hipaa = "unclear"
    else:
        hipaa = "unclear" if text.strip() else "unclear"
    if flags["hospital_district"] or flags["hospital"] or flags["governmental"]:
        tx181 = "yes"
        schedule = "yes"
    elif flags["phi"] or flags["hipaa"]:
        tx181 = "unclear"
        schedule = "unclear"
    else:
        tx181 = "unclear"
        schedule = "unclear"
    if flags["eastland_runnels"]:
        ch281 = "no"
    else:
        ch281 = "unclear"
    if flags["part2_affirmative"]:
        part2 = "yes"
    elif flags["part2_denied"]:
        part2 = "unclear"
    else:
        part2 = "unclear"
    if flags["ghp"]:
        ghp = "unclear"
    else:
        ghp = "no"
    clearing = "yes" if flags["clearinghouse"] else "no"
    pi = "unclear" if (flags["cah"] or flags["hospital"]) else "unclear"
    if not text.strip():
        hipaa = tx181 = schedule = part2 = pi = "unclear"
        ch281 = "unclear"
        ghp = "no"
        clearing = "no"

    bits = []
    if not text.strip():
        bits.append("The input has no text, so the operator cannot be identified from the document.")
    elif flags["hospital_district"]:
        bits.append("The document identifies a hospital district, which is a local government.")
    elif flags["hospital"]:
        bits.append("The document discusses a hospital but does not clearly name the enabling statute.")
    else:
        bits.append("The document does not clearly identify the operator as a hospital district.")
    if flags["cah"]:
        bits.append("It refers to a critical access hospital.")
    if flags["rhc"]:
        bits.append("It refers to a rural health clinic.")
    if flags["covered_entity"]:
        bits.append("It calls the operator a covered entity.")
    bits.append(
        "Texas Health and Safety Code section 181.001 defines covered entity to include a governmental unit, health care facility, clinic, and health care provider that assembles or stores protected health information, and a person who comes into possession of it."
    )
    bits.append(
        "Chapter 183 uses that definition, includes a health care practitioner, and does not list hospitals or hospital districts among its exclusions, but the retrieved excerpt contains definitions only."
    )
    bits.append(
        "The HIPAA covered-entity definition in 45 CFR 160.103 is not in the corpus, so HIPAA status is taken from the document's own statements and from operation of a hospital or clinic, not from that definition."
    )
    bits.append(
        "Local Schedule HR applies to local public health agencies, and its introduction expressly includes public hospitals and hospital districts."
    )
    bits.append(
        "42 CFR Part 2 covers programs, including programs within general hospitals, that hold themselves out as providing substance use disorder diagnosis, treatment, or referral for treatment, but only if the program is federally assisted; that assistance definition was not retrieved, and an emergency-room overdose referral alone is not enough."
    )
    bits.append(
        "Health and Safety Code chapter 281 is titled for hospital districts in counties of at least 190,000, and the source note says it is not applicable to Eastland or Runnels counties; other enabling chapters were not retrieved."
    )
    if flags["eastland_runnels"]:
        bits.append("The document names Eastland or Runnels, so chapter 281 should not be applied on this record.")
    bits.append(
        "A hospital district is not a group health plan on these facts, and clearinghouse isolation applies only if a clearinghouse is part of the organization."
    )
    bits.append(
        "Retrieved Government Code chapter 2054 duties run to the state department, not to a hospital district; local-government AI sections are named in a note but their text was not retrieved."
    )
    return {
        "flags": flags,
        "hipaa": hipaa,
        "tx181": tx181,
        "schedule": schedule,
        "ch281": ch281,
        "part2": part2,
        "ghp": ghp,
        "clearing": clearing,
        "pi": pi,
        "narrative": " ".join(bits),
    }


def rule(law, layer, applies, status, why, citation):
    citations = filt([citation])
    if not citations:
        return None
    return {
        "law": law,
        "layer": layer,
        "applies": applies,
        "status": status,
        "why": why,
        "citation": citations[0],
    }


def build_rules(entity):
    h = entity["hipaa"]
    items = [
        rule(
            "HIPAA Security Rule administrative safeguards, 45 CFR 164.308",
            "federal",
            h,
            "in_force",
            "A covered entity or business associate must implement the security management process, including risk analysis, risk management, sanctions, and activity review.",
            C164("45 CFR 164.308(a)(1)", Q_RISK),
        ),
        rule(
            "HIPAA Security Rule physical safeguards, 45 CFR 164.310",
            "federal",
            h,
            "in_force",
            "Workstation use, workstation security, and device and media controls apply to a covered entity or business associate that maintains electronic protected health information.",
            C164("45 CFR 164.310(b)", Q_WS_USE),
        ),
        rule(
            "HIPAA Security Rule technical safeguards, 45 CFR 164.312",
            "federal",
            h,
            "in_force",
            "Unique user identification, emergency access, audit controls, and person or entity authentication are technical safeguards for systems that maintain electronic protected health information.",
            C164("45 CFR 164.312(a)(2)(i)", Q_UNIQUE),
        ),
        rule(
            "HIPAA Security Rule organizational requirements for business associates, 45 CFR 164.308(b) and 164.314(a)",
            "federal",
            h,
            "in_force",
            "A covered entity may let a business associate handle electronic protected health information only with satisfactory assurances documented in a written contract or other arrangement.",
            C164("45 CFR 164.314(a)(2)(i)(C)", Q_BA_REPORT),
        ),
        rule(
            "HIPAA flexibility standard for addressable implementation specifications, 45 CFR 164.306",
            "federal",
            h,
            "in_force",
            "Addressable specifications must be assessed as reasonable and appropriate; they are not optional without that assessment.",
            C164("45 CFR 164.306", Q_FLEX),
        ),
        rule(
            "HIPAA Breach Notification Rule definition of breach, 45 CFR 164.402",
            "federal",
            h,
            "in_force",
            "An impermissible acquisition, access, use, or disclosure is presumed to be a breach unless a low probability of compromise is demonstrated or a listed exclusion applies.",
            C164("45 CFR 164.402", Q_BREACH),
        ),
        rule(
            "HIPAA Omnibus Rule business-associate reporting and breach standard, 78 FR 5566",
            "federal",
            h,
            "in_force",
            "The 2013 Omnibus Rule, now codified, requires business associates to report security incidents and non-permitted uses or disclosures, which are broader than breaches.",
            C164O("78 FR 5566 preamble", Q_OMNI_BA),
        ),
        rule(
            "42 CFR Part 2 confidentiality of substance use disorder patient records",
            "federal",
            entity["part2"],
            "in_force",
            "Part 2 restricts records of a federally assisted program, including a program within a general hospital that holds itself out as providing substance use disorder diagnosis, treatment, or referral.",
            cite(S2, "42 CFR 2.12", Q_P2_HOSP),
        ),
        rule(
            "42 CFR Part 2 security and breach alignment, 45 CFR part 160 and subpart D of part 164",
            "federal",
            entity["part2"],
            "in_force",
            "A part 2 program must keep formal security policies and the HIPAA breach provisions apply to breaches of unsecured part 2 records in the same manner as to a covered entity.",
            cite(S2, "42 CFR 2.16(b)", Q_P2_BREACH),
        ),
        rule(
            "Confidentiality of Substance Use Disorder Patient Records final rule, 89 FR 12472",
            "federal",
            entity["part2"],
            "in_force",
            "The 2024 Part 2 final rule was effective April 16, 2024, with a compliance date of February 16, 2026, which has passed relative to the corpus retrieval date.",
            cite(S2FR, "89 FR 12472 / 42 CFR 2.16", Q_P2_SEC),
        ),
        rule(
            "Part 2 notice-of-privacy-practices changes that survived Purl v. HHS",
            "federal",
            entity["part2"],
            "in_force",
            "The reproductive-health rule was vacated except notice-of-privacy-practices changes for 42 CFR Part 2 records, whose compliance date of February 16, 2026 has passed.",
            cite(SVAC, "45 CFR 164.520 (Part 2 NPP text surviving vacatur)", Q_NPP),
        ),
        rule(
            "HIPAA reproductive-health attestation and related vacated provisions, including 45 CFR 164.509",
            "federal",
            "no",
            "withdrawn",
            "Purl v. HHS vacated the reproductive-health privacy rule nationwide except specified Part 2 notice changes, and the retrieved eCFR text still contains the vacated attestation.",
            C164("45 CFR 164.509 (eCFR note)", Q_STALE),
        ),
        rule(
            "HIPAA Privacy Rule coordinated-care amendments, 91 FR 74848",
            "federal",
            "no",
            "final_not_yet_effective",
            "The amendments are final but not effective until January 19, 2027, with compliance July 19, 2027, and are not in the eCFR text as of December 7, 2026.",
            cite(S2026, "91 FR 74848", Q_2026_NOTE),
        ),
        rule(
            "HIPAA Security Rule cybersecurity NPRM, 90 FR 898 (FR Doc. 2024-30983)",
            "federal",
            "no",
            "proposed",
            "The 2025 Security Rule NPRM is proposed only, the comment period is closed, and no final rule was found as of the corpus date, so it is not binding.",
            cite(SNPRM, "90 FR 898", Q_NPRM_STATUS),
        ),
        rule(
            "Medicare Promoting Interoperability security-risk-analysis measure for eligible hospitals and CAHs, 42 CFR Part 495",
            "federal",
            entity["pi"],
            "in_force",
            "A critical access hospital that attests must conduct or review a security risk analysis, including encryption of ePHI in certified EHR technology; participation is not established by a policy alone.",
            cite(S495, "42 CFR Part 495", Q_PI),
        ),
        rule(
            "Texas Medical Records Privacy Act, Health & Safety Code chapter 181",
            "texas_privacy_ai",
            entity["tx181"],
            "in_force",
            "Chapter 181's covered-entity definition includes a governmental unit, health care facility, clinic, and health care provider that stores protected health information, and it borrows HIPAA meanings unless the chapter defines the term.",
            cite(S181, "Sec. 181.001(a)", Q_181MEAN),
        ),
        rule(
            "Texas electronic health records, Health & Safety Code chapter 183",
            "texas_privacy_ai",
            entity["tx181"],
            "in_force",
            "Chapter 183 has been in force since September 1, 2025, uses the chapter 181 covered-entity definition, and does not exclude hospitals, but the operative storage section text was not retrieved.",
            cite(S183, "Sec. 183.001(2)", Q_183),
        ),
        rule(
            "Medical committee confidentiality, Health & Safety Code section 161.032",
            "texas_privacy_ai",
            entity["schedule"],
            "in_force",
            "Medical committee records and proceedings are confidential, and a hospital district governing body may receive those reports in a closed meeting; ordinary business records are not covered.",
            cite(S161, "Sec. 161.032(a)", Q_161A),
        ),
        rule(
            "TSLAC Local Schedule HR, 13 Tex. Admin. Code section 7.136",
            "texas_local_government",
            entity["schedule"],
            "in_force",
            "Schedule HR sets mandatory minimum retention periods for public hospitals and hospital districts, and a local schedule may not be shorter.",
            cite(SHR, "Local Schedule HR, introduction", Q_HR_INCL),
        ),
        rule(
            "TSLAC Local Schedule GR disaster preparedness plans, record GR5750-07",
            "texas_local_government",
            entity["schedule"],
            "in_force",
            "Disaster preparedness, continuity, and related plans of a local government are retained until superseded.",
            cite(SGR, "Local Schedule GR, GR5750-07", Q_GR_US),
        ),
        rule(
            "Health & Safety Code chapter 281 hospital districts in counties of at least 190,000",
            "enabling_act",
            entity["ch281"],
            "in_force",
            "Chapter 281 applies only to hospital districts in counties of at least 190,000 and the source note excludes Eastland and Runnels; section 281.073 ties district-record disposition to the Local Government Code.",
            cite(S281, "Sec. 281.073(a)", Q_281A),
        ),
        rule(
            "HIPAA group-health-plan security documents, 45 CFR 164.314(b)",
            "federal",
            entity["ghp"],
            "in_force",
            "The group-health-plan plan-sponsor safeguard standard does not apply to a hospital district that is not a group health plan.",
            C164("45 CFR 164.314(b)(1)", Q_GHP),
        ),
        rule(
            "HIPAA clearinghouse isolation, 45 CFR 164.308(a)(4)(ii)(A)",
            "federal",
            entity["clearing"],
            "in_force",
            "Isolation of clearinghouse electronic protected health information is required only if a health care clearinghouse is part of a larger organization.",
            C164("45 CFR 164.308(a)(4)(ii)(A)", Q_CLEARING),
        ),
        rule(
            "Texas Government Code chapter 2054 information resources, as retrieved",
            "texas_privacy_ai",
            "no",
            "in_force",
            "The retrieved chapter 2054 duties bind the state department's registry, not a hospital district; local-government AI provisions named in the source note were not in the excerpts.",
            cite(S2054, "Sec. 2054.054(b)(2)", Q_2054),
        ),
    ]
    return [item for item in items if item]


SEC_TYPES = ["sanctions", "auth", "audit", "workstation", "incident", "backup", "contingency", "privacy"]
PHYS_TYPES = ["workstation", "contingency", "backup"]
TECH_TYPES = ["auth", "audit", "workstation"]


def build_findings(doc, types, entity):
    findings = []
    tset = set(types)
    flags = entity["flags"]

    def want(*keys):
        return any(k in tset for k in keys)

    if not doc.strip():
        findings.append(
            {
                "topic": "Empty input",
                "plan_quote": "",
                "category": "applicability_question",
                "severity": "low",
                "analysis": "The file is empty, so no policy statement can be compared with the corpus. No requirement is scored as met or missed.",
                "federal_citations": filt([C164("45 CFR 164.308(a)(1)", Q_SEC_MGMT)]),
                "texas_citations": filt([cite(SHR, "Local Schedule HR, introduction", Q_HR_MIN)]),
                "recommended_action": "Submit the policy text to be reviewed. This empty result is not a compliance determination.",
                "needs_attorney": False,
            }
        )
        return findings

    if not types:
        emit(
            findings,
            doc,
            topic="Document is not one of the eleven policy types",
            plan_patterns=[r".+"],
            category="applicability_question",
            severity="low",
            analysis="The text does not match the headings or distinctive phrases of the eleven policy types this checker reviews. Requirements are not scored as gaps in an unidentified document. Any explicit misstatement of a retrieved rule is still flagged below if present.",
            action="If this is one of the eleven policies, add a title or heading that names the policy type and resubmit. Otherwise, no type-specific gap is reported.",
            fed=[C164("45 CFR 164.308(a)(1)", Q_SEC_MGMT)],
            tex=[cite(SHR, "Local Schedule HR, introduction", Q_HR_MIN)],
            attorney=False,
        )

    # --- Security management / risk analysis ---
    if want("auth", "audit", "incident", "backup", "contingency", "workstation", "sanctions", "privacy"):
        status, span = search_polarity(
            doc, [r"risk analysis", r"risk assessment", r"risk management"]
        )
        if status == "wrong":
            cat, sev, att = "conflict", "high", True
            analysis = "The Security Rule requires an accurate and thorough risk analysis and security measures that reduce risks to a reasonable and appropriate level. The document appears to disclaim that duty."
            action = "Restore a required risk analysis and risk-management process, and do not treat the assessment as optional."
        elif status == "present":
            cat, sev, att = "consistent", "none", False
            analysis = "The document addresses risk analysis or risk management. That matches the required security-management specifications. A periodic evaluation and updates after environmental changes are also required and should be cross-referenced if they live in another procedure."
            action = "Keep the risk analysis accurate, documented, and tied to the safeguards in this policy."
        else:
            cat, sev, att = "gap", "medium", False
            analysis = "No risk analysis or risk management is stated. Those are required implementation specifications for a covered entity. A narrow procedure may cross-reference a separate risk-analysis policy rather than repeat it."
            action = "Cross-reference the current risk analysis, or add the required assessment and the measures taken to reduce identified risks."
        emit(
            findings, doc,
            topic="Security management process, risk analysis, and risk management",
            plan_patterns=[r"risk analysis", r"risk assessment", r"risk management", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(1)(i)", Q_SEC_MGMT), C164("45 CFR 164.308(a)(1)(ii)(A)", Q_RISK), C164("45 CFR 164.308(a)(1)(ii)(B)", Q_RISK_MGMT), C164O("45 CFR 164.308(a)(1)(ii)(A)", Q_RISK)],
            tex=[], attorney=att,
        )

    # --- Sanctions ---
    if want("sanctions", "privacy"):
        status, _ = search_polarity(doc, [r"\bsanction"])
        wrong = re.search(
            r"(no sanctions will|sanctions are not required|will not (impose|apply) sanctions|sanctions are optional|without sanction)",
            doc, re.I,
        )
        if wrong or status == "wrong":
            cat, sev, att = "conflict", "high", True
            analysis = "The sanction specification is required. A policy that withholds sanctions, or treats them as optional in the sense that noncompliance need not be sanctioned, conflicts with the duty to apply appropriate sanctions. The level of sanction may still be proportionate."
            action = "State that appropriate sanctions are applied to workforce members who fail to comply with security policies and procedures."
        elif status == "present":
            cat, sev, att = "consistent", "none", False
            analysis = "The document provides for sanctions against workforce members who fail to comply with security or privacy policies. That matches the required sanction specification. Appropriate sanctions may vary with the violation."
            action = "Keep the sanction standard tied to violations of the security policies and procedures, and apply it consistently."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "The document does not state that sanctions are applied when workforce members violate security policies. That required implementation specification is missing from this policy."
            action = "Add a sanction provision covering workforce members who fail to comply with the security policies and procedures."
        emit(
            findings, doc,
            topic="Workforce sanctions for security-policy violations",
            plan_patterns=[r"\bsanction", r"disciplin", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(1)(ii)(C)", Q_SANCTION), C164O("45 CFR 164.308(a)(1)(ii)(C)", Q_SANCTION)],
            tex=[], attorney=att,
        )

    # --- Workforce access, clearance, termination ---
    if want("sanctions", "auth"):
        bits = []
        if re.search(r"terminat\w* access|access (is|will be) (removed|revoked|disabled)|upon (termination|separation)", doc, re.I):
            bits.append("termination")
        if re.search(r"clearance|appropriate access|workforce.*(access|authorization)", doc, re.I):
            bits.append("clearance")
        if re.search(r"authoriz\w+ and/?or supervision|supervis", doc, re.I):
            bits.append("supervision")
        if bits:
            cat, sev, att = "consistent", "none", False
            analysis = "The document addresses workforce access controls (" + ", ".join(bits) + "). Workforce security, clearance, and termination of access when employment or another arrangement ends are the relevant specifications. Clearance and termination are addressable and must still be assessed."
            action = "Keep termination of access tied to the end of the arrangement and to clearance determinations."
        else:
            cat, sev, att = "gap", "medium", False
            analysis = "The document does not state how workforce access is authorized, cleared as appropriate, or terminated when employment or another arrangement ends. Those specifications sit with the sanction and access policies."
            action = "Add clearance, authorization or supervision, and termination-of-access procedures, or cross-reference the policy that contains them."
        emit(
            findings, doc,
            topic="Workforce security, clearance, and termination of access",
            plan_patterns=[r"terminat", r"clearance", r"workforce", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(3)(i)", Q_WORKFORCE), C164("45 CFR 164.308(a)(3)(ii)(B)", Q_CLEARANCE), C164("45 CFR 164.308(a)(3)(ii)(C)", Q_TERM), C164("45 CFR 164.308(a)(3)(ii)(A)", Q_SUPERVISE)],
            tex=[], attorney=att,
        )

    # --- Training ---
    if want("sanctions", "auth", "incident"):
        if re.search(r"security awareness|workforce training|security training|password management", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document includes security awareness or training content. The standard requires a program for all workforce members, including management. Malicious-software procedures, log-in monitoring, and password management are addressable specifications under that standard."
            action = "Confirm the program covers management as well as staff, and that addressable training specifications have been assessed."
            att = False
        else:
            cat, sev = "gap", "medium"
            analysis = "No security awareness and training program is stated. The standard requires one for all workforce members, including management. Addressable specifications cover periodic updates, malicious software, log-in monitoring, and password management."
            action = "Add or cross-reference a security awareness program that includes management and the addressable training specifications."
            att = False
        emit(
            findings, doc,
            topic="Security awareness and training",
            plan_patterns=[r"training", r"awareness", r"password", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(5)(i)", Q_TRAIN), C164("45 CFR 164.308(a)(5)(ii)(B)", Q_MALWARE), C164("45 CFR 164.308(a)(5)(ii)(C)", Q_LOGIN), C164("45 CFR 164.308(a)(5)(ii)(D)", Q_PASSWORD)],
            tex=[], attorney=att,
        )

    # --- Unique ID and authentication ---
    if want("auth"):
        shared = shared_login_state(doc)
        unique = re.search(r"unique (user|name|identifier|id\b|identification)", doc, re.I)
        person = re.search(r"authenticat", doc, re.I)
        if shared == "allowed":
            cat, sev, att = "conflict", "high", True
            analysis = "Unique user identification is a required specification. Allowing shared or generic accounts for systems with electronic protected health information conflicts with the duty to assign a unique name or number for identifying and tracking user identity, except a documented emergency procedure."
            action = "Prohibit shared credentials for electronic protected health information and assign a unique name or number to each user."
        elif unique and person:
            cat, sev, att = "consistent", "none", False
            analysis = "The document requires unique user identification and authentication of the person or entity seeking access. Both are required technical safeguards. Emergency access is a separate required specification and should remain available."
            action = "Maintain unique identifiers and a procedure to verify that the person or entity seeking access is the one claimed."
        elif unique or person:
            cat, sev, att = "gap", "medium", False
            analysis = "The document covers only part of the authentication pair. Unique user identification and person or entity authentication are both required. One without the other leaves a required specification unstated."
            action = "State both a unique name or number for each user and a procedure to verify the person or entity seeking access."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "The document does not assign a unique name or number for tracking user identity and does not state how a person or entity seeking access is verified. Both are required technical safeguards."
            action = "Add unique user identification and person or entity authentication for systems that maintain electronic protected health information."
        emit(
            findings, doc,
            topic="Unique user identification and person or entity authentication",
            plan_patterns=[r"unique", r"authenticat", r"shared", r"password", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.312(a)(2)(i)", Q_UNIQUE), C164("45 CFR 164.312(d)", Q_PERSON), C164("45 CFR 164.312(a)(1)", Q_TECH_ACCESS)],
            tex=[], attorney=att,
        )

    # --- Emergency access ---
    if want("auth", "contingency"):
        if re.search(r"emergency access|break[- ]glass|access during an emergency", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document provides a procedure for obtaining electronic protected health information during an emergency. That is a required implementation specification, separate from the emergency-mode operations plan."
            action = "Keep the emergency-access procedure implementable when normal authentication is unavailable."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "No emergency-access procedure is stated. The Security Rule requires procedures for obtaining necessary electronic protected health information during an emergency."
            action = "Add an emergency-access procedure and identify who may invoke it."
        emit(
            findings, doc,
            topic="Emergency access to electronic protected health information",
            plan_patterns=[r"emergency access", r"break-glass", r"break glass", r"emergency", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.312(a)(2)(ii)", Q_EACCESS)],
            tex=[], attorney=att,
        )

    # --- Access authorization ---
    if want("auth", "privacy"):
        if re.search(r"access authorization|grant(ing)? access|role-based|minimum necessary|modify a user", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document addresses authorizing or granting access. Information-access management must be consistent with the Privacy Rule, and access rights must be established, documented, reviewed, and modified. Role-based or minimum-necessary limits are consistent with that standard."
            action = "Document, review, and modify each user's right of access based on the authorization policy."
        else:
            cat, sev = "gap", "medium"
            analysis = "The document does not state how access to electronic protected health information is granted, established, reviewed, or modified. Those addressable specifications must be assessed, and access must stay consistent with the Privacy Rule."
            action = "Add access-authorization and access-modification procedures consistent with the Privacy Rule."
        emit(
            findings, doc,
            topic="Access authorization, establishment, and modification",
            plan_patterns=[r"access authorization", r"grant\w* access", r"role-based", r"minimum necessary", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(4)(i)", Q_INFO_ACCESS), C164("45 CFR 164.308(a)(4)(ii)(B)", Q_GRANT), C164("45 CFR 164.308(a)(4)(ii)(C)", Q_MODIFY)],
            tex=[], attorney=False,
        )

    # --- Encryption addressable ---
    if want("auth", "workstation"):
        enc = re.search(r"encrypt", doc, re.I)
        documented = re.search(r"not reasonable|equivalent alternative|addressable", doc, re.I) and re.search(r"document", doc, re.I)
        if enc and not re.search(r"encrypt\w* is (never|not) (required|used)|will not encrypt|no encryption", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document provides an encryption mechanism. Encryption and decryption, and encryption of transmitted electronic protected health information, are addressable. Implementing them is consistent with the specifications. A critical access hospital attesting to Promoting Interoperability must also address encryption of ePHI in certified EHR technology inside the risk analysis."
            action = "Keep encryption decisions tied to the risk analysis, including transmission and device storage."
        elif documented:
            cat, sev, att = "consistent", "none", False
            analysis = "The document treats encryption as an addressable decision and records why a specification is or is not reasonable and appropriate. That matches the flexibility standard, provided an equivalent alternative is implemented when reasonable."
            action = "Retain the written rationale and any equivalent alternative with the security documentation."
        elif re.search(r"will not encrypt|no encryption|encryption is never", doc, re.I):
            cat, sev, att = "conflict", "high", True
            analysis = "Refusing encryption without assessing whether it is reasonable and appropriate, and without documenting that decision, conflicts with the addressable-specification standard. Encryption is not universally required, but it cannot be dismissed without that assessment."
            action = "Assess encryption at rest and in transit, document the decision, and implement it or an equivalent alternative if reasonable and appropriate."
        else:
            cat, sev, att = "gap", "medium", False
            analysis = "Encryption at rest and encryption of transmissions are addressable specifications and are not mentioned. Silence is not the same as a documented decision that encryption is not reasonable and appropriate."
            action = "Assess encryption and decryption and transmission encryption, and document the result in the risk management file."
        fed = [C164("45 CFR 164.312(a)(2)(iv)", Q_ENC), C164("45 CFR 164.312(e)(2)(ii)", Q_TRANS_ENC), C164("45 CFR 164.312(e)(1)", Q_TRANS), C164("45 CFR 164.306", Q_FLEX)]
        if flags["cah"]:
            fed.append(cite(S495, "42 CFR Part 495", Q_PI))
        emit(
            findings, doc,
            topic="Encryption of electronic protected health information",
            plan_patterns=[r"encrypt", r"addressable", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=fed, tex=[], attorney=att,
        )

    # --- Automatic logoff ---
    if want("auth", "workstation"):
        if re.search(r"automatic log-?off|session timeout|inactivity", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document terminates sessions after inactivity or provides automatic logoff. That addressable specification is implemented, which is consistent with the access-control standard."
            action = "Set the inactivity period in light of the risk analysis and workstation surroundings."
        else:
            cat, sev = "gap", "low"
            analysis = "Automatic logoff is an addressable specification and is not stated. It must be assessed; it is not, by itself, a required control. A documented decision not to implement it can satisfy the flexibility standard."
            action = "Assess automatic logoff and either implement it or document why it is not reasonable and appropriate."
        emit(
            findings, doc,
            topic="Automatic logoff",
            plan_patterns=[r"log-?off", r"timeout", r"inactivity", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.312(a)(2)(iii)", Q_LOGOFF), C164("45 CFR 164.306", Q_FLEX_IMPL)],
            tex=[], attorney=False,
        )

    # --- Audit ---
    if want("audit"):
        logs = re.search(r"audit (log|control|trail)|information system activity|access report", doc, re.I)
        review = re.search(r"review", doc, re.I)
        if logs and review and not re.search(r"no audit|will not (log|review)|audit logs are not", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document records and reviews information-system activity. Audit controls and regular review of audit logs, access reports, and security-incident tracking reports are required. The review period itself is not fixed in the current rule."
            action = "Keep the review regular and retain the logs for the period the records schedule and the risk analysis support."
        elif re.search(r"no audit|will not log|audit logs are not required", doc, re.I):
            cat, sev, att = "conflict", "high", True
            analysis = "Disclaiming audit logs or activity review conflicts with required audit controls and the required information-system activity review. Hardware, software, or procedural mechanisms must record and examine activity in systems that contain electronic protected health information."
            action = "Require mechanisms that record and examine activity, and a procedure to review those records regularly."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "The document does not fully state audit controls and a regular review of audit logs, access reports, and security-incident tracking reports. Both the technical audit-control standard and the activity-review specification are required."
            action = "Add audit controls and a procedure to review logs, access reports, and incident-tracking reports on a defined schedule."
        emit(
            findings, doc,
            topic="Audit controls and information-system activity review",
            plan_patterns=[r"audit", r"activity review", r"access report", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.312(b)", Q_AUDIT), C164("45 CFR 164.308(a)(1)(ii)(D)", Q_ACTIVITY), C164("45 CFR 164.308(a)(5)(ii)(C)", Q_LOGIN)],
            tex=[cite(SHR, "Local Schedule HR, introduction", Q_HR_MED)],
            attorney=att,
        )

    # --- Integrity ---
    if want("audit", "auth", "backup"):
        if re.search(r"integrity|improper alteration|alteration or destruction", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document addresses integrity of electronic protected health information. The standard requires protection from improper alteration or destruction. A mechanism to authenticate that information has not been altered is addressable."
            action = "Keep integrity controls in place for stored and transmitted electronic protected health information."
        else:
            cat, sev = "gap", "medium"
            analysis = "No integrity control is stated. Policies must protect electronic protected health information from improper alteration or destruction. The authentication mechanism for that information is addressable and must be assessed."
            action = "Add integrity policies and assess an electronic mechanism to detect unauthorized alteration or destruction."
        emit(
            findings, doc,
            topic="Integrity of electronic protected health information",
            plan_patterns=[r"integrity", r"alteration", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.312(c)(1)", Q_INTEG), C164("45 CFR 164.312(c)(2)", Q_AUTH_PHI)],
            tex=[], attorney=False,
        )

    # --- Workstation ---
    if want("workstation"):
        use = re.search(r"workstation", doc, re.I)
        physical = re.search(r"physical|screen|surroundings|authorized user", doc, re.I)
        if use and physical:
            cat, sev = "consistent", "none"
            analysis = "The document specifies workstation functions or surroundings and physical safeguards limiting access to authorized users. That matches the workstation-use and workstation-security standards."
            action = "Keep the rules specific to the class of workstation that can access electronic protected health information."
        else:
            cat, sev = "gap", "high"
            analysis = "Workstation use or workstation security is incomplete. Policies must specify proper functions, how they are performed, and the physical surroundings, and must restrict workstation access to authorized users."
            action = "Add workstation-use rules and physical safeguards that restrict access to authorized users."
        emit(
            findings, doc,
            topic="Workstation use and workstation security",
            plan_patterns=[r"workstation", r"physical safeguard", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.310(b)", Q_WS_USE), C164("45 CFR 164.310(c)", Q_WS_SEC)],
            tex=[], attorney=False,
        )

    # --- Device and media ---
    if want("workstation", "records", "backup"):
        disp = re.search(r"dispos|sanitiz|wipe|destroy", doc, re.I)
        reuse = re.search(r"re-?use|reuse|before the media", doc, re.I)
        bad = re.search(r"discard in (the )?trash|no sanitiz|reuse without (removal|wiping|clearing)", doc, re.I)
        if bad:
            cat, sev, att = "conflict", "high", True
            analysis = "Disposal and media re-use are required. Discarding media that contain electronic protected health information without a final-disposition procedure, or reusing media without removing that information, conflicts with those specifications."
            action = "Require final disposition of electronic protected health information and removal from media before re-use."
        elif disp and reuse:
            cat, sev, att = "consistent", "none", False
            analysis = "The document covers final disposition and removal of electronic protected health information before media are reused. Both are required. Accountability for media movement and a retrievable copy before equipment is moved are addressable."
            action = "Maintain a record of media movements if that addressable specification is reasonable, and copy data before moving equipment when needed."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "Device and media controls are incomplete. Required specifications cover final disposition of electronic protected health information and removal from media before re-use. Movement of hardware into, out of, and within the facility must also be governed."
            action = "Add disposal and media re-use procedures, and govern receipt, removal, and movement of hardware and electronic media."
        emit(
            findings, doc,
            topic="Device and media disposal, re-use, and movement",
            plan_patterns=[r"dispos", r"media", r"sanitiz", r"device", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.310(d)(1)", Q_DEVICE), C164("45 CFR 164.310(d)(2)(i)", Q_DISPOSAL), C164("45 CFR 164.310(d)(2)(ii)", Q_REUSE), C164("45 CFR 164.310(d)(2)(iii)", Q_ACCOUNT), C164("45 CFR 164.310(d)(2)(iv)", Q_MOVE)],
            tex=[], attorney=att,
        )

    # --- Facility ---
    if want("workstation", "contingency"):
        if re.search(r"facility access|visitor|physical access to (the |its )?facility", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document limits physical access to systems or facilities. Facility access controls, a facility security plan, visitor control, and maintenance records are addressable specifications under that standard. Contingency operations must still allow access to restore data in an emergency."
            action = "Confirm visitor control and contingency facility access are included or cross-referenced."
        else:
            cat, sev = "gap", "low"
            analysis = "Facility access controls are not stated in this document. They are a separate physical-safeguard standard and may live in a facilities policy. They still must be implemented, including addressable contingency operations, a facility security plan, and visitor control."
            action = "Cross-reference the facility access policy, including emergency access to restore lost data."
        emit(
            findings, doc,
            topic="Facility access controls",
            plan_patterns=[r"facility", r"visitor", r"physical access", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.310(a)(1)", Q_FACILITY), C164("45 CFR 164.310(a)(2)(ii)", Q_FAC_SEC), C164("45 CFR 164.310(a)(2)(iii)", Q_VISITOR), C164("45 CFR 164.310(a)(2)(i)", Q_CONT_OPS), C164("45 CFR 164.310(a)(2)(iv)", Q_FAC_MAINT)],
            tex=[], attorney=False,
        )

    # --- Incident response ---
    if want("incident", "breach"):
        if re.search(r"identify and respond|security incident", doc, re.I) and re.search(r"mitigat|document", doc, re.I):
            if re.search(r"only breaches|incidents that are not breaches need not|need not report security incidents", doc, re.I):
                cat, sev, att = "conflict", "high", True
                analysis = "A security incident need not be a breach to be reportable. The required specification is to identify and respond to suspected or known incidents, mitigate harmful effects, and document incidents and their outcomes. Limiting the duty to breaches is too narrow."
                action = "Require response, mitigation, and documentation for security incidents, not only for incidents that meet the breach definition."
            else:
                cat, sev, att = "consistent", "none", False
                analysis = "The document identifies, responds to, mitigates, or documents security incidents. That matches the required response-and-reporting specification. Business associates must also report incidents to the covered entity, including breaches of unsecured protected health information."
                action = "Document each incident and its outcome, and require business associates to report incidents even when they are not breaches."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "The security-incident procedure is missing or incomplete. The required specification is to identify and respond to suspected or known incidents, mitigate harmful effects to the extent practicable, and document incidents and their outcomes."
            action = "Add response, mitigation, and documentation steps for suspected or known security incidents."
        emit(
            findings, doc,
            topic="Security incident identification, response, mitigation, and documentation",
            plan_patterns=[r"security incident", r"incident response", r"mitigat", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(6)(ii)", Q_INC_RESP), C164("45 CFR 164.308(a)(6)(i)", Q_INC_STD), C164O("78 FR 5566 preamble", Q_OMNI_INC), C164("45 CFR 164.314(a)(2)(i)(C)", Q_BA_REPORT)],
            tex=[], attorney=att,
        )

    # --- Contingency trio ---
    if want("contingency", "backup"):
        has_dr = re.search(r"disaster recovery|restore", doc, re.I)
        has_em = re.search(r"emergency mode|critical business process|downtime", doc, re.I)
        has_plan = re.search(r"contingency|disaster|emergency", doc, re.I)
        if has_dr and has_em and has_plan:
            cat, sev = "consistent", "none"
            analysis = "The document includes disaster recovery and emergency-mode operations. Those are required, together with a data-backup plan. The contingency plan must cover emergencies that damage systems containing electronic protected health information, such as fire, vandalism, system failure, or natural disaster."
            action = "Keep restore procedures and emergency-mode operations ready to implement, and test them under the addressable testing specification."
        else:
            missing = []
            if not has_dr:
                missing.append("disaster recovery")
            if not has_em:
                missing.append("emergency-mode operation")
            cat, sev = "gap", "high"
            analysis = "The contingency plan is missing required pieces: " + ", ".join(missing or ["the contingency plan"]) + ". Disaster recovery must restore any loss of data, and emergency-mode operations must continue critical business processes while protecting electronic protected health information."
            action = "Add the missing required contingency specifications and identify who activates them."
        emit(
            findings, doc,
            topic="Contingency plan, disaster recovery, and emergency-mode operation",
            plan_patterns=[r"contingency", r"disaster recovery", r"emergency mode", r"downtime", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(7)(i)", Q_CONT), C164("45 CFR 164.308(a)(7)(ii)(B)", Q_DR), C164("45 CFR 164.308(a)(7)(ii)(C)", Q_EMODE)],
            tex=[cite(SGR, "Local Schedule GR, GR5750-07", Q_GR_US)],
            attorney=False,
        )

    # --- Backup exact copies ---
    if want("backup", "contingency"):
        if re.search(r"not exact|summar(y|ies) only|incremental only|need not be retrievable|no backup", doc, re.I):
            cat, sev, att = "conflict", "high", True
            analysis = "The data-backup specification requires retrievable exact copies of electronic protected health information. A backup that is not exact, or that is not retrievable, does not meet that required specification."
            action = "Require procedures to create and maintain retrievable exact copies, not merely summaries or non-restorable increments."
        elif re.search(r"exact|complete copy|full (backup|copy)|retrievable", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document calls for exact, complete, or retrievable copies. That is consistent with the required data-backup plan. Copies should remain readable for the full retention period of the records they contain, including the hardware and software needed to read them."
            action = "Test that backups are exact and retrievable, and retain them for the applicable record-retention period."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "The document does not state that backups are retrievable exact copies of electronic protected health information. That is a required implementation specification, not an addressable one."
            action = "State that procedures create and maintain retrievable exact copies of electronic protected health information."
        emit(
            findings, doc,
            topic="Retrievable exact copies of electronic protected health information",
            plan_patterns=[r"backup", r"exact", r"retrievable", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(7)(ii)(A)", Q_BACKUP), C164("45 CFR 164.310(d)(2)(iv)", Q_MOVE)],
            tex=[cite(SHR, "Local Schedule HR, introduction", Q_HR_HW), cite(SHR, "Local Schedule HR, introduction", Q_HR_MED)],
            attorney=att,
        )

    # --- Testing and criticality ---
    if want("contingency"):
        test = re.search(r"test(ing)? (and|&) revis|periodic test|tabletop|exercise the (plan|contingency)", doc, re.I)
        crit = re.search(r"criticality|critical application|critical system", doc, re.I)
        if test and crit:
            cat, sev = "consistent", "none"
            analysis = "The document includes testing or revision of contingency plans and a criticality assessment. Both are addressable. Implementing them is consistent with the contingency-plan standard. Local Schedule GR retains the disaster plan itself until superseded, not for a fixed short period while it is still in force."
            action = "Revise the plan after tests, and do not destroy the current plan merely because a fixed anniversary has passed."
        elif re.search(r"destroy the (current |active )?(contingency|disaster) plan after \d+ (day|month|year)", doc, re.I):
            cat, sev = "conflict", "medium"
            analysis = "Local Schedule GR assigns disaster preparedness and continuity plans a retention period of until superseded. Destroying the current plan on a fixed short schedule, while it is still the operative plan, is inconsistent with that period."
            action = "Retain the current contingency plan until it is superseded, and apply any shorter period only to superseded copies if they are no longer administratively valuable."
        else:
            cat, sev = "gap", "low"
            analysis = "Periodic testing and revision, and applications and data criticality analysis, are addressable contingency specifications and are not both stated. They are not required specifications, but they must be assessed. The plan document itself is retained until superseded under Local Schedule GR."
            action = "Assess testing and criticality analysis, and retain the operative disaster plan until superseded."
        emit(
            findings, doc,
            topic="Contingency testing, criticality analysis, and plan retention",
            plan_patterns=[r"test", r"criticality", r"supersed", r"contingency", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(7)(ii)(D)", Q_TEST), C164("45 CFR 164.308(a)(7)(ii)(E)", Q_CRIT)],
            tex=[cite(SGR, "Local Schedule GR, GR5750-07", Q_GR_US)],
            attorney=False,
        )

    # --- Evaluation, maintenance, security official ---
    if want("audit", "contingency", "incident", "auth"):
        official = re.search(r"security official|chief information security|hipaa security officer", doc, re.I)
        evaln = re.search(r"periodic (technical|evaluation)|evaluation of (security|safeguards)", doc, re.I)
        if official and evaln:
            cat, sev = "consistent", "none"
            analysis = "The document names a security official and a periodic evaluation. The official is responsible for developing and implementing the security policies. Evaluation must be repeated when environmental or operational changes affect security. Security measures must also be reviewed and modified as needed."
            action = "Update the evaluation and the documented measures when systems or threats change."
        else:
            cat, sev = "gap", "low"
            analysis = "A security official, periodic evaluation, or maintenance review is not stated in this document. The Security Rule requires each of those. They may be in a governance policy, but this procedure should name them. A written identification of the security official is a proposed NPRM change and is not current law."
            action = "Cross-reference the security official, the periodic evaluation, and the process for updating security measures."
        emit(
            findings, doc,
            topic="Security official, evaluation, and maintenance of safeguards",
            plan_patterns=[r"security official", r"evaluation", r"review and modify", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(a)(2)", Q_OFFICIAL), C164("45 CFR 164.308(a)(8)", Q_EVAL), C164("45 CFR 164.306(e)", Q_MAINT)],
            tex=[], attorney=False,
        )

    # --- Addressable flexibility ---
    if want("auth", "workstation", "audit", "contingency", "backup", "incident"):
        if re.search(r"addressable.{0,80}(optional|need not|may ignore|not mandatory)|addressable specifications are optional", doc, re.I):
            cat, sev, att = "conflict", "high", True
            analysis = "Addressable does not mean optional. Each implementation specification must be assessed for whether it is a reasonable and appropriate safeguard. If it is, it must be implemented. The NPRM proposal to eliminate the addressable category is not current law."
            action = "Replace any statement that addressable specifications may be ignored with the assessment duty."
        elif re.search(r"addressable", doc, re.I) and re.search(r"reasonable and appropriate", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document assesses addressable specifications for whether they are reasonable and appropriate. That matches the flexibility standard. An equivalent alternative must be implemented when reasonable if the specification itself is not."
            action = "Document the assessment with the security policies and update it when the environment changes."
        else:
            cat, sev, att = "gap", "medium", False
            analysis = "The document does not explain how addressable specifications are assessed. They must be analyzed for their contribution to protecting electronic protected health information and implemented if reasonable and appropriate."
            action = "Add the addressable-specification assessment, including documentation when a specification is not implemented."
        emit(
            findings, doc,
            topic="Addressable implementation specifications are not optional",
            plan_patterns=[r"addressable", r"reasonable and appropriate", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.306", Q_FLEX), C164("45 CFR 164.306", Q_FLEX_IMPL)],
            tex=[], attorney=att,
        )

    # --- BAA ---
    if want("baa", "privacy"):
        written = re.search(r"written (contract|agreement)|business associate agreement", doc, re.I)
        flow = re.search(r"subcontract", doc, re.I)
        report = re.search(r"security incident|breach", doc, re.I)
        oral = re.search(r"oral agreement (is|will be) sufficient|handshake|no written (contract|agreement) (is|will be) required", doc, re.I)
        if oral:
            cat, sev, att = "conflict", "high", True
            analysis = "Satisfactory assurances must be documented through a written contract or other arrangement that meets 45 CFR 164.314(a). An oral agreement does not meet that required specification. A governmental other arrangement under 45 CFR 164.504(e)(3) is a narrow alternative, and that privacy-rule text was not retrieved."
            action = "Require a written business associate contract, or a documented other arrangement that meets 45 CFR 164.504(e)(3)."
        elif written and flow and report:
            cat, sev, att = "consistent", "none", False
            analysis = "The document uses a written agreement, addresses subcontractors, and requires reporting of security incidents or breaches. The contract must require the business associate to comply with the Security Rule, bind subcontractors, and report incidents including breaches of unsecured protected health information. The covered entity is not required to obtain assurances directly from the business associate's subcontractor."
            action = "Confirm the contract text includes all three required promises and that subcontractors sign a comparable agreement."
        else:
            missing = []
            if not written:
                missing.append("a written contract")
            if not flow:
                missing.append("subcontractor flow-down")
            if not report:
                missing.append("security-incident reporting")
            cat, sev, att = "gap", "high", False
            analysis = "The business associate arrangement is missing: " + ", ".join(missing) + ". Satisfactory assurances must be in a written contract or other arrangement before a business associate creates, receives, maintains, or transmits electronic protected health information."
            action = "Add the missing contract terms, including subcontractor flow-down and incident and breach reporting."
        emit(
            findings, doc,
            topic="Business associate written assurances, subcontractors, and incident reporting",
            plan_patterns=[r"business associate", r"subcontract", r"written", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.308(b)(1)", Q_BA_PERMIT), C164("45 CFR 164.308(b)(3)", Q_BA_WRITTEN), C164("45 CFR 164.308(b)(2)", Q_BA_SUB), C164("45 CFR 164.314(a)(2)(i)(C)", Q_BA_REPORT), C164("45 CFR 164.314(a)(2)(i)(B)", Q_BA_FLOW), C164O("45 CFR 164.314(a)(2)(i)(C)", Q_BA_REPORT), C164("45 CFR 164.308(b)(1)", Q_BA_NO_SUB)],
            tex=[], attorney=att,
        )

    if want("baa"):
        emit(
            findings, doc,
            topic="Governmental business-associate other arrangements",
            plan_patterns=[r"memorandum of understanding", r"other arrangement", r"governmental", r"business associate", r".+"],
            category="applicability_question",
            severity="low",
            analysis="A covered entity may comply by another arrangement that meets 45 CFR 164.504(e)(3) instead of a business associate contract. That privacy-rule text was not retrieved. A hospital district dealing with another governmental entity should not assume either that a memorandum of understanding is automatically enough or that it is never allowed. Requiring a written contract in every case is stricter than the rule and is not a violation.",
            action="Ask counsel whether any governmental arrangement is documented to meet 45 CFR 164.504(e)(3), which is not in this corpus.",
            fed=[C164("45 CFR 164.314(a)(2)(ii)", Q_BA_OTHER), C164("45 CFR 164.314(a)(2)(i)(A)", "The contract must provide that the business associate will—")],
            tex=[],
            attorney=True,
        )

    # --- Breach definition ---
    if want("breach", "privacy"):
        harm = re.search(
            r"(significant|substantial) (risk of )?(harm|financial, reputational)|is a breach only if|not a breach unless.{0,40}harm",
            doc, re.I,
        )
        lowp = re.search(r"low probability", doc, re.I)
        presume = re.search(r"presum", doc, re.I)
        if harm and not lowp:
            cat, sev, att = "conflict", "high", True
            analysis = "The document uses a harm threshold. Under the current definition, an impermissible acquisition, access, use, or disclosure is presumed to be a breach unless the entity demonstrates a low probability of compromise based on at least four factors. The old significant-harm test is not the rule."
            action = "Replace the harm threshold with the presumption and the four-factor low-probability assessment, and keep the three statutory exclusions."
        elif lowp and presume:
            factors = sum(
                1 for p in (r"nature and extent|re-?identif", r"unauthorized person", r"actually acquired|actually viewed", r"mitigat")
                if re.search(p, doc, re.I)
            )
            if factors >= 3:
                cat, sev, att = "consistent", "none", False
                analysis = "The document uses a presumption and a low probability of compromise, and it addresses the risk-assessment factors. That matches the breach definition. The three exclusions for good-faith workforce conduct, inadvertent disclosure between authorized persons, and information that could not reasonably be retained should remain explicit."
                action = "Keep all four factors in the risk-assessment worksheet and do not skip the presumption."
            else:
                cat, sev, att = "gap", "medium", True
                analysis = "The low-probability standard is mentioned, but not all four required factors are visible: nature and extent including re-identification, the unauthorized person, whether the information was actually acquired or viewed, and the extent of mitigation."
                action = "Add the missing risk-assessment factors to the breach procedure."
        elif re.search(r"every impermissible|all unauthorized disclosures are breaches|treat every", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "Treating every impermissible disclosure as a breach is stricter than the rule, which excludes three categories and allows a low-probability demonstration. A stricter internal standard is not a violation. The legal definition still presumes a breach unless those showings are made."
            action = "If the stricter standard is intentional, say so, and do not describe it as the statutory definition."
        else:
            cat, sev, att = "gap", "high", False
            analysis = "The breach definition is missing or incomplete. An impermissible acquisition, access, use, or disclosure is presumed to be a breach unless a low probability of compromise is shown. Unsecured protected health information means information not rendered unusable, unreadable, or indecipherable by Secretary-specified technology."
            action = "Adopt the regulatory definition, the three exclusions, the presumption, and the four-factor assessment."
        emit(
            findings, doc,
            topic="Breach definition, exclusions, and low-probability assessment",
            plan_patterns=[r"breach", r"low probability", r"harm", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.402", Q_BREACH), C164("45 CFR 164.402", Q_PRESUME), C164("45 CFR 164.402", Q_F1), C164("45 CFR 164.402", Q_F2), C164("45 CFR 164.402", Q_F3), C164("45 CFR 164.402", Q_F4), C164("45 CFR 164.402", Q_UNSEC), C164("45 CFR 164.402", Q_EXCL1), C164O("45 CFR 164.402", Q_BREACH)],
            tex=[], attorney=att,
        )

    # --- Law enforcement delay ---
    if want("breach"):
        if re.search(r"delay", doc, re.I) and re.search(r"law enforcement", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document allows delay of breach notification when law enforcement requires it. The Omnibus Rule describes a temporary delay based on a written statement that notification would impede a criminal investigation or cause damage to national security, for the time the official specifies."
            action = "Limit any delay to the period specified by the law-enforcement official and document the instruction."
        elif re.search(r"delay (notice|notification).{0,40}(at our discretion|indefinitely|until we)", doc, re.I):
            cat, sev, att = "conflict", "high", True
            analysis = "An open-ended or discretionary delay of individual notification is not the law-enforcement delay described in the Omnibus Rule. That delay depends on a law-enforcement instruction, and a written statement specifies the time."
            action = "Remove discretionary delay and limit delay to a law-enforcement instruction for the specified period."
        else:
            cat, sev, att = "gap", "medium", False
            analysis = "Law-enforcement delay is not addressed. The corpus describes a temporary delay of notification when a law-enforcement official says notification would impede a criminal investigation or damage national security. The individual-notice deadline itself is not in the retrieved text, so a stated number of days cannot be validated here."
            action = "Add the law-enforcement delay rule, and have counsel compare any stated notice deadline with 45 CFR 164.404(b), which is not in this corpus."
        emit(
            findings, doc,
            topic="Law-enforcement delay of breach notification",
            plan_patterns=[r"law enforcement", r"delay", r"notif", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164O("78 FR 5566 preamble, discussing 45 CFR 164.412", Q_LE), C164O("78 FR 5566 preamble, discussing 45 CFR 164.412", Q_LE_TIME), C164O("78 FR 5566 preamble, discussing 45 CFR 164.412", Q_LE_REQ)],
            tex=[], attorney=att,
        )

    if want("breach") and re.search(r"\d+\s*(business\s+|calendar\s+)?days", doc, re.I) and re.search(r"notif", doc, re.I):
        emit(
            findings, doc,
            topic="Stated breach-notification deadline cannot be validated from this corpus",
            plan_patterns=[r"\d+\s*(business\s+|calendar\s+)?days"],
            category="applicability_question",
            severity="medium",
            analysis="The document states a number of days for notice. The retrieved corpus does not contain 45 CFR 164.404(b) or 45 CFR 164.410, so this checker does not treat any particular number of days as the legal maximum or minimum. Counsel must compare the stated period with the official text. Texas Business and Commerce Code chapter 521 was also not retrieved.",
            action="Do not rely on this tool to approve or reject the stated notice deadline. Compare it with the official breach-notification rules.",
            fed=[C164O("78 FR 5566 preamble, discussing 45 CFR 164.412", Q_LE_REQ)],
            tex=[],
            attorney=True,
        )

    # --- Part 2 ---
    if want("privacy", "breach", "baa", "records", "workstation", "incident", "backup") or flags["sud_mention"]:
        denies = re.search(
            r"(part 2|42\s*CFR\s*part\s*2).{0,60}(does not apply|never applies|not applicable).{0,40}hospital",
            doc, re.I,
        ) or re.search(r"hospitals are not subject to (42\s*CFR\s*)?part 2", doc, re.I)
        aligns = re.search(r"42\s*CFR\s*part\s*2|part 2 program|substance use disorder", doc, re.I)
        if denies:
            cat, sev, att = "conflict", "high", True
            analysis = "A blanket statement that Part 2 does not apply to hospitals is too broad. Programs within general hospitals are covered if they hold themselves out as providing substance use disorder diagnosis, treatment, or referral and the program is federally assisted. An emergency-room referral for an apparent overdose is not, by itself, enough."
            action = "Remove the blanket exclusion and determine whether any unit is a federally assisted part 2 program."
        elif aligns and re.search(r"redisclos|prohibit.{0,30}proceedings|written consent", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document recognizes Part 2 limits on use and disclosure. Records may be used or disclosed only as the regulations permit, and not in legal proceedings except as those regulations allow. Disclosure with written consent must be accompanied by the required written statement. Federal-assistance status still needs confirmation because that definition was not retrieved."
            action = "Keep the Part 2 redisclosure notice with consented disclosures and confirm which programs are federally assisted."
        else:
            cat, sev, att = "applicability_question", "medium", True
            analysis = "The corpus does not establish whether this operator runs a federally assisted part 2 program. If it does, Part 2 limits use and disclosure, requires a notice with consented disclosures, and bars use in legal proceedings except as provided. A general hospital program can be covered if it holds itself out as providing those services."
            action = "Determine whether any program is a part 2 program before treating substance use disorder records as ordinary health information."
        emit(
            findings, doc,
            topic="42 CFR Part 2 applicability, redisclosure, and proceedings",
            plan_patterns=[r"part 2", r"substance use", r"SUD", r"redisclos", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[cite(S2, "42 CFR 2.12", Q_P2_COVER), cite(S2, "42 CFR 2.12", Q_P2_HOSP), cite(S2, "42 CFR 2.12", Q_P2_ER), cite(S2, "42 CFR 2.13(a)", Q_P2_ONLY), cite(S2, "42 CFR 2.13(a)", Q_P2_PROC), cite(S2, "42 CFR 2.32(a)", Q_P2_NOTICE), cite(S2, "42 CFR 2.32(a)(1)", Q_P2_STMT)],
            tex=[], attorney=att,
        )

    if want("privacy", "workstation", "breach", "incident", "backup", "records") or flags["sud_mention"]:
        if re.search(r"part 2|substance use", doc, re.I) and re.search(r"sanitiz|non-retrievable|locked|breach", doc, re.I):
            cat, sev, att = "overlap", "none", False
            analysis = "Part 2 security and HIPAA breach notification overlap. A part 2 program must have formal policies for paper and electronic records, including destruction that renders patient identifying information non-retrievable. HIPAA breach provisions apply to unsecured part 2 records in the same manner as to a covered entity. One procedure can satisfy both if it meets the stricter destruction standard."
            action = "Apply the HIPAA breach process to unsecured part 2 records and sanitize part 2 media to a non-retrievable state."
        else:
            cat, sev, att = "applicability_question", "low", True
            analysis = "If a part 2 program is operated, formal policies must cover transfer, destruction, locked storage, and workstation access for paper records, and creation, transmission, destruction, and access for electronic records. Breach rules in 45 CFR part 160 and subpart D of part 164 apply to unsecured part 2 records. This document does not show that overlay."
            action = "If a part 2 program exists, add the section 2.16 safeguards and apply the HIPAA breach rule to those records."
        emit(
            findings, doc,
            topic="Part 2 security safeguards and breach overlap with HIPAA",
            plan_patterns=[r"part 2", r"substance use", r"sanitiz", r"breach", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[cite(S2, "42 CFR 2.16(a)", Q_P2_SEC), cite(S2, "42 CFR 2.16(a)(1)(i)(B)", Q_P2_DPAP), cite(S2, "42 CFR 2.16(a)(1)(ii)(B)", Q_P2_DELEC), cite(S2, "42 CFR 2.16(a)(1)(i)(C)", Q_P2_LOCK), cite(S2, "42 CFR 2.16(b)", Q_P2_BREACH), cite(S2FR, "42 CFR 2.16(b)", Q_P2_BREACH)],
            tex=[], attorney=att,
        )

    if want("privacy"):
        if re.search(r"acknowledg\w+ (the )?presence|patient is here|confirm (a |the )?patient", doc, re.I):
            if re.search(r"written consent|court order", doc, re.I):
                cat, sev, att = "consistent", "none", False
                analysis = "The document ties acknowledgment of a patient's presence to consent or a court order where the facility is identified as providing only substance use disorder services. A facility that is not publicly identified as only that kind of facility may acknowledge presence if the answer does not reveal a substance use disorder."
                action = "Train staff not to affirm that an identified patient has a substance use disorder when a disclosure is not permitted."
            else:
                cat, sev, att = "gap", "medium", True
                analysis = "The document discusses acknowledging patients but does not limit that acknowledgment. In a facility publicly identified as providing only substance use disorder services, presence may be acknowledged only with written consent or an authorizing court order."
                action = "Add the presence rule and the rule against affirmative answers that reveal a substance use disorder."
        else:
            cat, sev, att = "gap", "low", True
            analysis = "Presence-acknowledgment rules are not stated. They matter if any unit is publicly identified as providing only substance use disorder diagnosis, treatment, or referral. An answer that is not a permitted disclosure must not reveal that an identified person has a substance use disorder."
            action = "Add a Part 2 presence and inquiry script if any unit is identified as a substance use disorder program."
        emit(
            findings, doc,
            topic="Acknowledging presence of substance use disorder patients",
            plan_patterns=[r"presence", r"acknowledgment", r"substance use", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[cite(S2, "42 CFR 2.13(c)(1)", Q_P2_ACK), cite(S2, "42 CFR 2.13(c)(1)", Q_P2_NOTONLY), cite(S2, "42 CFR 2.13(c)(2)", Q_P2_ANS)],
            tex=[], attorney=att,
        )

    if want("privacy", "baa"):
        if re.search(r"Federal confidentiality rules \(42 CFR part 2\)", doc):
            cat, sev, att = "consistent", "none", False
            analysis = "The document includes the Part 2 accompanying-statement opening. Each disclosure made with written consent must be accompanied by one of the regulatory written statements. A consent that has expired, is revoked, is materially false, or fails the form requirements cannot support a disclosure."
            action = "Use the full regulatory statement, not a paraphrase, and check that consent has not expired or been revoked."
        elif re.search(r"part 2|substance use", doc, re.I):
            cat, sev, att = "gap", "medium", True
            analysis = "Part 2 is mentioned, but the required accompanying written statement is not quoted. Each consented disclosure must carry one of the statements in section 2.32. Counseling-note consent cannot be combined with other consents, and treatment cannot be conditioned on counseling-note consent."
            action = "Attach the regulatory Part 2 statement to consented disclosures and separate counseling-note consent from other consents."
        else:
            cat, sev, att = "applicability_question", "low", True
            analysis = "The Part 2 consent statement is not in this document. It is required only when a part 2 record is disclosed with written consent. Whether this operator makes those disclosures is not settled by the corpus."
            action = "If part 2 records are disclosed with consent, add the regulatory accompanying statement."
        emit(
            findings, doc,
            topic="Part 2 consent statement and limits on consent",
            plan_patterns=[r"42 CFR part 2", r"written consent", r"counseling notes", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[cite(S2, "42 CFR 2.32(a)", Q_P2_NOTICE), cite(S2, "42 CFR 2.32(a)(1)", Q_P2_STMT), cite(S2, "42 CFR 2.32(a)(1)", Q_P2_PROH), cite(S2, "42 CFR 2.31(c)", Q_P2_EXP), cite(S2, "42 CFR 2.31(c)(4)", Q_P2_FALSE), cite(S2, "42 CFR 2.31", Q_P2_NOTES), cite(SVAC, "45 CFR 164.520 Part 2 notice", Q_NPP)],
            tex=[], attorney=att,
        )

    if want("sanctions", "privacy"):
        if re.search(r"undercover|informant", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document addresses undercover agents or informants. Except under a court order granted under section 2.67, a part 2 program may not knowingly employ, or enroll as a patient, an undercover agent or informant. Information they obtain may not be used to investigate or prosecute a patient."
            action = "Keep the employment ban in workforce procedures for any part 2 program."
        else:
            cat, sev = "applicability_question", "low"
            analysis = "Undercover-agent restrictions are not stated. They apply to a part 2 program, not to every hospital workforce. If a part 2 program is operated, knowingly employing or enrolling an undercover agent or informant is prohibited without a section 2.67 court order."
            action = "Add the undercover-agent restriction to the part 2 workforce procedure if such a program exists."
        emit(
            findings, doc,
            topic="Part 2 undercover agents and informants",
            plan_patterns=[r"undercover", r"informant", r"workforce", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[cite(S2, "42 CFR 2.17(a)", Q_P2_UC)],
            tex=[], attorney=True,
        )

    # --- Privacy uses ---
    if want("privacy"):
        if re.search(r"all (uses|disclosures) require (written )?authorization|no disclosure without authorization|never disclose without", doc, re.I) and not re.search(r"except|164\.512|required by law", doc, re.I):
            cat, sev, att = "conflict", "medium", True
            analysis = "A rule that every use or disclosure requires authorization, with no exceptions, is narrower than the retrieved permission to use or disclose protected health information without authorization in the situations covered by 45 CFR 164.512, and narrower than the disaster-relief permission. The full list of 164.512 situations was not retrieved, so the conflict is limited to what the corpus shows."
            action = "Add the exceptions the corpus does show, and have counsel complete the list from the official Privacy Rule."
        elif re.search(r"164\.512|without (the )?authorization|disaster relief", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document recognizes uses or disclosures that do not require authorization. That is consistent with the retrieved 164.512 chapeau and with disaster-relief disclosures. Deceased-patient disclosures to persons involved in care are also permitted in the circumstances the rule states. The full exception list is not in the corpus."
            action = "Keep exception procedures aligned with the official text of sections 164.510 and 164.512, which are only partly retrieved."
        else:
            cat, sev, att = "gap", "medium", True
            analysis = "The document does not address uses and disclosures permitted without authorization. The retrieved rule allows specified uses without written authorization or an opportunity to agree or object, including disaster-relief coordination. The complete list of those situations is not in the corpus."
            action = "Add a uses-and-disclosures section and have counsel complete it from the official Privacy Rule."
        emit(
            findings, doc,
            topic="Uses and disclosures without authorization, including disaster relief",
            plan_patterns=[r"authorization", r"disaster relief", r"164\.512", r"use or disclos", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.512", Q_512), C164("45 CFR 164.510(b)(4)", Q_DISREL), C164("45 CFR 164.510(b)(5)", Q_DECEASED)],
            tex=[cite(S181, "Sec. 181.001(a)", Q_181MEAN)],
            attorney=att,
        )

    if want("privacy"):
        if re.search(r"never disclose after death|no disclosure (after|of) (a )?deceased", doc, re.I):
            cat, sev, att = "conflict", "medium", True
            analysis = "An absolute ban on disclosure after death conflicts with the retrieved permission to disclose relevant protected health information to family or others involved in care or payment before death, unless inconsistent with a known preference. Part 2 still requires personal-representative consent when consent is required for a deceased patient's substance use disorder information. Vital-statistics cause-of-death reporting is not restricted by Part 2."
            action = "Replace the absolute ban with the HIPAA deceased-patient permission and the Part 2 personal-representative rule where Part 2 applies."
        elif re.search(r"deceased|personal representative|cause of death", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document addresses deceased patients. HIPAA permits certain disclosures to persons involved in care, and Part 2 allows the personal representative to consent when consent is required. Part 2 does not restrict cause-of-death disclosures required for vital statistics."
            action = "Keep the known-preference limit on HIPAA disclosures and the Part 2 consent rule distinct."
        else:
            cat, sev, att = "gap", "low", False
            analysis = "Deceased-patient disclosures are not addressed. The retrieved HIPAA text permits disclosure of relevant information to family or others involved in prior care or payment, unless inconsistent with a known preference. Part 2 consent, when required, may be given by the personal representative."
            action = "Add a deceased-patient section covering both the HIPAA permission and the Part 2 personal-representative rule."
        emit(
            findings, doc,
            topic="Disclosures about deceased patients",
            plan_patterns=[r"deceased", r"personal representative", r"after death", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.510(b)(5)", Q_DECEASED), cite(S2, "42 CFR 2.15(b)(2)", Q_P2_PR), cite(S2, "42 CFR 2.15(b)(1)", Q_P2_DEATH)],
            tex=[], attorney=att,
        )

    # --- Medical committee / PIA ---
    if want("privacy", "records"):
        if re.search(r"all (hospital |district )?records are (public|subject to (the )?public information|subject to chapter 552)", doc, re.I):
            cat, sev, att = "conflict", "high", True
            analysis = "Medical committee records and proceedings are confidential and are not subject to court subpoena, and reports of a medical committee or compliance officer provided to a hospital district governing body are not subject to disclosure under Government Code chapter 552. Treating every record as public information conflicts with that exception. Records made in the regular course of business are not covered by the exception."
            action = "Exempt medical-committee and qualifying compliance-officer records from routine public-information release, and do not mark ordinary business records as committee records."
        elif re.search(r"medical committee|peer review|not subject to (chapter 552|the Public Information Act)", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "The document recognizes confidentiality of medical-committee or peer-review material. That matches section 161.032, including closed meetings of a hospital district governing body when it receives those reports. The exception does not cover records made or maintained in the regular course of business."
            action = "Keep ordinary medical records outside the committee-confidentiality label, and follow the closed-meeting procedure when the board receives committee reports."
        else:
            cat, sev, att = "gap", "medium", True
            analysis = "Medical-committee confidentiality is not addressed. Those records are confidential, are not subject to subpoena, and are not subject to Government Code chapter 552. The full Public Information Act and Open Meetings Act were not retrieved, so this finding covers only the medical-committee exception."
            action = "Add the section 161.032 exception and have counsel align the rest of the public-information procedure with chapter 552."
        emit(
            findings, doc,
            topic="Medical committee confidentiality and public-information exception",
            plan_patterns=[r"peer review", r"medical committee", r"public information", r"chapter 552", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[],
            tex=[cite(S161, "Sec. 161.032(a)", Q_161A), cite(S161, "Sec. 161.032(c)", Q_161PIA), cite(S161, "Sec. 161.032(b)(2)", Q_161MEET), cite(S161, "Sec. 161.032(f)", Q_161BUS), cite(S161, "Sec. 161.032(e)", Q_161CO)],
            attorney=att,
        )

    # --- Texas covered entity misstatement ---
    if want("privacy", "records", "baa") or flags["hospital_district"]:
        if re.search(r"governmental (unit|entity|hospital district).{0,60}not a covered entity|not subject to (chapter 181|Texas medical records privacy)", doc, re.I):
            cat, sev, att = "conflict", "high", True
            analysis = "Chapter 181's covered-entity definition includes a governmental unit and a health care facility that stores protected health information, and a person who comes into possession of it. A hospital district is not excluded. Chapter 183 uses that definition and does not list hospitals among its exclusions. Saying Texas medical-records privacy does not apply because the operator is governmental conflicts with the retrieved definition."
            action = "Remove the governmental exclusion and apply chapter 181 to protected health information the district holds."
        elif re.search(r"chapter 181|Texas medical records privacy|governmental unit", doc, re.I):
            cat, sev, att = "overlap", "none", False
            analysis = "The document acknowledges Texas medical-records privacy or governmental status. Chapter 181 borrows HIPAA meanings unless it defines the term, and its covered-entity definition is broader than a casual reading of HIPAA because it includes governmental units and persons who possess protected health information. The two regimes overlap and both can apply."
            action = "Keep HIPAA procedures, and do not assume they exhaust chapter 181."
        else:
            cat, sev, att = "gap", "low", True
            analysis = "Texas chapter 181 is not mentioned. If the operator is a governmental hospital or clinic that stores protected health information, the retrieved definition includes it. Chapter 183 also uses that definition. Operative chapter 183 storage duties were not retrieved, so they are not scored as a current gap."
            action = "State that chapter 181 applies, and have counsel compare any storage location with section 183.002, which is not in this corpus."
        emit(
            findings, doc,
            topic="Texas chapter 181 covered-entity status",
            plan_patterns=[r"chapter 181", r"governmental", r"covered entity", r"hospital district", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[],
            tex=[cite(S181, "Sec. 181.001(a)", Q_181MEAN), cite(S181, "Sec. 181.001(b)(2)(A)", Q_181ENG), cite(S181, "Sec. 181.001(b)(2)(A)", Q_181INCL), cite(S181, "Sec. 181.001(b)(2)(B)", Q_181POS), cite(S183, "Sec. 183.001(2)", Q_183)],
            attorney=att,
        )

    # --- Retention core ---
    if want("records") or re.search(r"medical record", doc, re.I) and re.search(r"retain|retention|destroy", doc, re.I):
        findings.extend(retention_findings(doc, entity))

    # --- Access days ---
    if want("records", "privacy") or re.search(r"right to (access|inspect|copy)|patient access|copies of (medical |health )?records", doc, re.I):
        findings.extend(access_findings(doc))

    # --- Chapter 281 ---
    if want("records") or flags["hospital_district"]:
        if flags["eastland_runnels"]:
            cat, sev = "applicability_question", "medium"
            analysis = "The document names Eastland or Runnels. The chapter 281 source is for counties of at least 190,000, and the source note says it is not applicable to Eastland or Runnels. Section 281.073 therefore should not be used as this district's enabling retention rule. Schedule HR still includes hospital districts generally. The special-district local law for those counties was not retrieved."
            action = "Apply Schedule HR, and have counsel use the district's own enabling statute rather than chapter 281."
            att = True
        elif re.search(r"chapter 281|190,000", doc, re.I):
            cat, sev = "applicability_question", "low"
            analysis = "Chapter 281 is mentioned or the population threshold appears. It governs hospital districts in counties of at least 190,000. Section 281.073 subjects preservation and destruction of district records to the Local Government Code and requires medical-record retention to follow executive-commissioner rules and other federal and state law. Whether this district meets the population threshold is not established by the policy text alone."
            action = "Confirm the county population and the enabling chapter before relying on section 281.073."
            att = True
        else:
            cat, sev = "applicability_question", "low"
            analysis = "Applicability of chapter 281 is unclear from the document. The chapter title limits it to counties of at least 190,000. If it applies, disposition of district records is subject to Local Government Code subtitle C, title 6, and medical-record retention must follow executive-commissioner rules and other law. Schedule HR applies to hospital districts whether or not chapter 281 does."
            action = "Identify the enabling statute. Do not assume chapter 281 applies to every Texas hospital district."
            att = True
        emit(
            findings, doc,
            topic="Chapter 281 applicability to district records",
            plan_patterns=[r"chapter 281", r"hospital district", r"Eastland", r"Runnels", r"enabling", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[],
            tex=[cite(S281, "Chapter 281 title", Q_281_TITLE), cite(S281, "Sec. 281.073(a)", Q_281A), cite(S281, "Sec. 281.073(b)", Q_281B), cite(S281, "source note", Q_281_NOTE), cite(SHR, "Local Schedule HR, introduction", Q_HR_INCL)],
            attorney=att,
        )

    # --- Vacated attestation if discussed ---
    if re.search(r"164\.509|reproductive health.{0,40}attestation|attestation.{0,40}reproductive", doc, re.I):
        if re.search(r"vacat|not (in force|required|applicable)|do not (use|require|obtain) (an |the )?attestation", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document treats the reproductive-health attestation as not in force. That is consistent with the vacatur in Purl v. HHS. The retrieved eCFR text still mentions section 164.509, but the source note says those provisions were vacated. Part 2 notice changes from that rule survived."
            action = "Do not reintroduce a section 164.509 attestation based on stale eCFR text."
            att = False
        else:
            cat, sev = "conflict", "high"
            analysis = "The document appears to require a reproductive-health attestation or compliance with 45 CFR 164.509. That provision was vacated and is not current law, even though the retrieved eCFR excerpt still contains it. The surviving piece of that rule is the Part 2 notice-of-privacy-practices language, not the attestation."
            action = "Remove the attestation requirement. Do not copy the vacated eCFR text into the policy."
            att = True
        emit(
            findings, doc,
            topic="Vacated reproductive-health attestation is not current law",
            plan_patterns=[r"164\.509", r"attestation", r"reproductive"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.509 (eCFR note)", Q_STALE), C164("45 CFR 164.512", Q_509), cite(SVAC, "89 FR 32976 status", Q_VAC)],
            tex=[], attorney=att,
        )

    # --- Proposed rule misstated as current ---
    proposed_hit = proposed_misstatement(doc)
    if proposed_hit:
        emit(
            findings, doc,
            topic="Proposed HIPAA Security Rule changes are not current law",
            plan_patterns=[proposed_hit, r"multi-?factor", r"24 hours", r"12 months", r"addressable"],
            category="conflict",
            severity="medium",
            analysis="The document treats a Security Rule NPRM item as a current legal requirement. Multi-factor authentication, a 24-hour business-associate contingency notice, mandatory 12-month policy testing, real-time recording of all activity, written identification of the security official, and elimination of the addressable category are proposed only. They are not binding. Adopting them as internal controls is allowed; calling them current HIPAA duties is not.",
            action="Label any NPRM control as an internal standard, not as a current regulatory mandate, until a final rule is effective.",
            fed=[cite(SNPRM, "90 FR 898", Q_NPRM_STATUS), cite(SNPRM, "proposed 45 CFR 164.312", Q_NPRM_MFA2), cite(SNPRM, "proposed 45 CFR 164.314", Q_NPRM_24), cite(SNPRM, "proposed 45 CFR 164.308", Q_NPRM_ADDR)],
            tex=[], attorney=True,
        )
    elif want("auth", "audit", "contingency", "baa") and re.search(r"multi-?factor|\bMFA\b|24 hours|every 12 months", doc, re.I):
        emit(
            findings, doc,
            topic="Controls that track the proposed Security Rule",
            plan_patterns=[r"multi-?factor", r"\bMFA\b", r"24 hours", r"12 months"],
            category="applicability_question",
            severity="low",
            analysis="The document uses a control that the Security Rule NPRM would require, such as multi-factor authentication, a short contingency notice, or a 12-month review. The NPRM is proposed only and is not current law. Using the control as an internal safeguard is not a violation and is not a current-law gap if omitted elsewhere. It must not be described as already required by HIPAA.",
            action="Describe the control as an internal standard unless and until a final rule makes it mandatory.",
            fed=[cite(SNPRM, "90 FR 898", Q_NPRM_STATUS), cite(SNPRM, "proposed authentication management", Q_NPRM_MFA), cite(SNPRM, "proposed 45 CFR 164.308(a)(7)", Q_NPRM_12)],
            tex=[], attorney=True,
        )

    if re.search(r"91\s*FR\s*74848|January 19, 2027|already in effect", doc, re.I) and re.search(r"2026 privacy|coordinated care amendments are (effective|in force|current)", doc, re.I):
        emit(
            findings, doc,
            topic="2026 coordinated-care Privacy Rule amendments are not yet effective",
            plan_patterns=[r"91\s*FR\s*74848", r"2027", r"coordinated care"],
            category="conflict",
            severity="medium",
            analysis="The coordinated-care Privacy Rule amendments are final but not effective until January 19, 2027, with a compliance date of July 19, 2027. The eCFR text as of December 7, 2026 does not incorporate them. Treating them as already in force is incorrect.",
            action="Do not apply the 2026 amendments as current duties before their effective date.",
            fed=[cite(S2026, "91 FR 74848", Q_2026_NOTE), C164("45 CFR Part 164 status note", Q_2026_ECFR)],
            tex=[], attorney=True,
        )

    # Documentation changes
    if want("privacy", "sanctions", "auth", "incident", "contingency"):
        if re.search(r"polic(y|ies).{0,40}(documented|revised|updated)", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document contemplates documented policies or updates. A covered entity may change policies at any time if the changes are documented and implemented. Security measures must also be reviewed and modified as needed to keep protecting electronic protected health information."
            action = "Document policy changes and implement them before relying on the new text."
        else:
            cat, sev = "gap", "low"
            analysis = "The document does not say that policy changes are documented and implemented. The Omnibus Rule text allows changes at any time only if they are documented and implemented in accordance with the security subpart."
            action = "Add a documentation step for policy changes and for updates to security measures."
        emit(
            findings, doc,
            topic="Documentation of policy changes",
            plan_patterns=[r"document", r"revis", r"polic", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164O("45 CFR 164.316(a)", Q_CHANGE), C164("45 CFR 164.306(e)", Q_MAINT)],
            tex=[], attorney=False,
        )

    # CAH promoting interoperability
    if flags["cah"] and want("auth", "audit", "contingency", "privacy"):
        if re.search(r"certified EHR|CEHRT|promoting interoperability|encryption", doc, re.I) and re.search(r"risk analysis", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document connects the risk analysis with encryption or certified EHR technology. An eligible hospital or critical access hospital attesting to Promoting Interoperability must conduct or review a security risk analysis, including encryption of ePHI created or maintained in CEHRT, and correct deficiencies as part of risk management."
            action = "Keep the Promoting Interoperability risk analysis aligned with 45 CFR 164.308(a)(1) if the hospital attests."
        else:
            cat, sev = "gap", "medium"
            analysis = "The document identifies a critical access hospital but does not tie the risk analysis to encryption of ePHI in certified EHR technology. That measure applies when the hospital attests to Promoting Interoperability. Attestation is not proved by this policy alone."
            action = "If the CAH attests, include encryption of CEHRT ePHI in the security risk analysis and correct identified deficiencies."
        emit(
            findings, doc,
            topic="Promoting Interoperability security risk analysis for a critical access hospital",
            plan_patterns=[r"critical access", r"CEHRT", r"promoting interoperability", r"encryption", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[cite(S495, "42 CFR Part 495", Q_PI), cite(S495, "42 CFR Part 495", Q_PI3), C164("45 CFR 164.312(a)(2)(iv)", Q_ENC)],
            tex=[], attorney=True,
        )

    # Part 2 necessary limit
    if want("privacy") and re.search(r"substance use|part 2", doc, re.I):
        if re.search(r"necessary to carry out|minimum necessary|limited to that information", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The document limits Part 2 uses or disclosures to information necessary for the purpose. That matches the Part 2 requirement that any permitted use or disclosure be limited to information necessary to carry out its purpose. The HIPAA minimum-necessary regulatory text itself was not retrieved."
            action = "Apply the Part 2 necessity limit on every permitted disclosure of part 2 records."
        else:
            cat, sev = "gap", "medium"
            analysis = "Part 2 is discussed, but the necessity limit is not. Any use or disclosure under Part 2 must be limited to information necessary to carry out the purpose. The restrictions apply even if the requester already has the information, has a subpoena, or is a law-enforcement official."
            action = "Add the Part 2 necessity limit and the rule that a subpoena alone does not overcome it."
        emit(
            findings, doc,
            topic="Part 2 necessity limit and unconditional compliance",
            plan_patterns=[r"necessary", r"subpoena", r"part 2", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[cite(S2, "42 CFR 2.13(a)", Q_P2_NEC), cite(S2, "42 CFR 2.13(b)", "The restrictions on use and disclosure in the regulations in this part apply whether or not the part 2 program or other lawful holder of the patient identifying information believes that the person seeking the information already has it")],
            tex=[], attorney=False,
        )

    return findings


def shared_login_state(doc):
    for match in re.finditer(
        r"shared\s+(passwords?|log-?ins?|accounts?|credentials?)|generic\s+(accounts?|user\s*(ids?|names?)|log-?ins?)",
        doc, re.I,
    ):
        ctx = doc[max(0, match.start() - 140) : match.end() + 140]
        if re.search(r"prohibit|not permit|forbidden|must not|shall not|do not allow|never|not allowed", ctx, re.I):
            return "prohibited"
        if re.search(r"permit|allow|may use|acceptable|authorized|encouraged", ctx, re.I):
            return "allowed"
    return "silent"


def proposed_misstatement(doc):
    patterns = [
        r"(HIPAA|Security Rule).{0,80}(requires|required).{0,40}(multi-?factor|\bMFA\b)",
        r"(multi-?factor|\bMFA\b).{0,80}(required by HIPAA|HIPAA requires|Security Rule requires)",
        r"(must|required to) (notify|notice).{0,40}24 hours.{0,40}contingency",
        r"24 hours after.{0,30}contingency plan is activated.{0,40}(required|HIPAA)",
        r"addressable.{0,40}(eliminated|no longer exists|abolished)",
        r"all implementation specifications are required by the (current|2025) (Security Rule|HIPAA)",
        r"real-?time (audit|recording).{0,40}(required by HIPAA|Security Rule requires)",
    ]
    for pattern in patterns:
        if re.search(pattern, doc, re.I):
            return pattern
    return None


def years_in(text):
    return [int(n) for n in re.findall(r"(\d+)\s*years?", text, re.I)]


def retention_findings(doc, entity):
    out = []
    # Core hospital patient-record period
    med_windows = []
    for match in re.finditer(r".{0,120}(medical records|patient records|health records|inpatient records).{0,120}", doc, re.I | re.S):
        chunk = match.group(0)
        if re.search(r"audit log|backup|workstation|training record|volunteer file", chunk, re.I):
            continue
        med_windows.append(chunk)
    short = []
    for chunk in med_windows:
        for n in years_in(chunk):
            if n < 10 and not re.search(r"log|register|transfer memorandum|laboratory records that do not|prescription|controlled substance", chunk, re.I):
                short.append(n)
    has_10 = bool(re.search(r"10\s*years?", doc, re.I)) and re.search(r"medical record|patient record", doc, re.I)
    has_21 = bool(re.search(r"21\s*(st|nd|rd|th)?\s*birthday|age of 21|21 years of age", doc, re.I))
    has_lit = bool(re.search(r"litigation", doc, re.I))
    has_av = bool(re.search(r"administratively valuable|\bAV\b", doc)) and re.search(r"medical record", doc, re.I)
    uses_7_as_hospital = bool(
        re.search(r"(7|seven)\s*years?.{0,80}(hospital|inpatient|medical records)", doc, re.I | re.S)
        or re.search(r"(hospital|inpatient|medical records).{0,80}(7|seven)\s*years?", doc, re.I | re.S)
    )
    age18 = bool(re.search(r"18\s*(st|nd|rd|th)?\s*birthday|age of 18|turns 18", doc, re.I)) and not has_21

    if has_av and re.search(r"medical records?.{0,40}(AV|administratively valuable)|(AV|administratively valuable).{0,40}medical records?", doc, re.I | re.S):
        emit(
            out, doc,
            topic="Hospital patient-record retention may not be merely administratively valuable",
            plan_patterns=[r"administratively valuable", r"\bAV\b", r"medical record"],
            category="conflict", severity="high",
            analysis="Schedule HR assigns hospital patient records a fixed minimum, not AV. AV is used only for records the schedule itself marks AV, such as copies of birth and death certificates. A local schedule may not set a shorter period than the schedule.",
            action="Replace AV for hospital patient records with 10 years past the last service or the 21st birthday, whichever is later.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04", Q_HR_10), cite(SHR, "Local Schedule HR, introduction", Q_HR_SHORT), cite(SHR, "Local Schedule HR, HR4800-01", Q_HR_BIRTH)],
            attorney=False,
        )
    elif short or (uses_7_as_hospital and not has_21) or age18:
        why_bits = []
        if short:
            why_bits.append("a stated period under 10 years")
        if uses_7_as_hospital:
            why_bits.append("a 7-year period")
        if age18:
            why_bits.append("an age-18 cutoff")
        emit(
            out, doc,
            topic="Hospital patient-record retention is shorter than Schedule HR",
            plan_patterns=[r"\d+\s*years?", r"birthday", r"medical record"],
            category="texas_stricter", severity="high",
            analysis="Schedule HR requires hospital patient records to be kept 10 years past the last date of service or until the patient's 21st birthday, whichever is later. The document shows "
            + " and ".join(why_bits)
            + ". A 7-year local-health-authority or physician period is in a part of the schedule that must not be used for a local-government hospital. Texas is stricter than a shorter period the policy may have taken from another regime. Early destruction can be a Class A misdemeanor.",
            action="Adopt the 10-year or 21st-birthday standard, whichever is later, and do not apply the Part 2 local-health-authority period to hospital charts.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04", Q_HR_10), cite(SHR, "Local Schedule HR, introduction", Q_HR_SHORT), cite(SHR, "Local Schedule HR, Part 2 note", Q_HR_NOTPART2), cite(SHR, "Local Schedule HR, introduction", Q_HR_CRIME)],
            attorney=False,
        )
    elif has_10 and has_21:
        emit(
            out, doc,
            topic="Hospital patient-record minimum retention period",
            plan_patterns=[r"10\s*years?", r"21", r"medical record"],
            category="consistent", severity="none",
            analysis="The document uses a 10-year period and a 21st-birthday alternative. That matches Schedule HR for hospital patient records, including emergency-room treatment records. The period applies regardless of medium. A local schedule may not be shorter. Keeping records longer than the minimum is permitted.",
            action="Apply whichever of the 10-year period or the 21st birthday is later, including for minors whose last service was before age 11.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04", Q_HR_10), cite(SHR, "Local Schedule HR, introduction", Q_HR_MED), cite(SHR, "Local Schedule HR, introduction", Q_HR_SHORT)],
            attorney=False,
        )
    elif has_10 and not has_21:
        emit(
            out, doc,
            topic="Hospital patient-record retention omits the 21st-birthday alternative",
            plan_patterns=[r"10\s*years?", r"medical record", r"minor"],
            category="gap", severity="high",
            analysis="A flat 10-year period is only half of the Schedule HR standard. Records must be kept 10 years past the last service or until the patient's 21st birthday, whichever is later. A minor treated before age 11 can require retention past a flat 10 years.",
            action="Add the 21st-birthday alternative and keep whichever period is later.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04", Q_HR_10)],
            attorney=False,
        )
    else:
        emit(
            out, doc,
            topic="Hospital patient-record retention period",
            plan_patterns=[r"retention", r"medical record", r"destroy", r".+"],
            category="gap", severity="high",
            analysis="The document does not state the Schedule HR minimum for hospital patient records: 10 years past the last service or until the 21st birthday, whichever is later. No local government office may dispose of a listed record before its retention period expires, and a local schedule may not be shorter.",
            action="State the 10-year or 21st-birthday minimum, whichever is later, for hospital patient records.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04", Q_HR_10), cite(SHR, "Local Schedule HR, introduction", Q_HR_NODISP), cite(SHR, "Local Schedule HR, introduction", Q_HR_MIN)],
            attorney=False,
        )

    if has_lit and re.search(r"not (been )?finally resolved|do not destroy.{0,40}litigation|litigation hold", doc, re.I):
        emit(
            out, doc,
            topic="Litigation hold on hospital medical records",
            plan_patterns=[r"litigation"],
            category="consistent", severity="none",
            analysis="The document does not destroy medical records involved in unresolved litigation. Schedule HR states that the hospital may not destroy medical records that relate to a matter in litigation if the hospital knows the litigation has not been finally resolved.",
            action="Keep the hold until the hospital knows the litigation is finally resolved.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04 retention note", Q_HR_LIT)],
            attorney=False,
        )
    else:
        emit(
            out, doc,
            topic="Litigation hold on hospital medical records",
            plan_patterns=[r"litigation", r"destroy", r"medical record", r".+"],
            category="gap", severity="high",
            analysis="No litigation hold is stated. Schedule HR says the hospital may not destroy medical records that relate to any matter involved in litigation if the hospital knows the litigation has not been finally resolved. The minimum period is not a license to destroy records in a known, unresolved case.",
            action="Add a hold that blocks destruction while the hospital knows related litigation is unresolved.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04 retention note", Q_HR_LIT)],
            attorney=False,
        )

    # Index
    if re.search(r"master index|index to patient|patient index", doc, re.I):
        if re.search(r"index.{0,40}permanent|permanent.{0,40}index", doc, re.I):
            cat, sev = "consistent", "none"
            analysis = "The patient-record index is kept permanently. Schedule HR assigns the index to patient medical records a permanent retention period. Permanent retention is not cut short by the 10-year patient-record period."
            action = "Keep the index permanent even after individual charts are eligible for destruction."
        else:
            cat, sev = "conflict", "high"
            analysis = "The index is mentioned but not retained permanently. Schedule HR makes the index to patient medical records permanent. Destroying it on the chart-retention schedule would be shorter than the schedule allows."
            action = "Retain the index to patient medical records permanently."
        att = False
    else:
        cat, sev, att = "gap", "medium", False
        analysis = "The index to patient medical records is not addressed. Schedule HR assigns that index a permanent retention period, separate from the 10-year or 21st-birthday period for the charts themselves."
        action = "Add a permanent retention period for the index to patient medical records."
    emit(
        out, doc,
        topic="Index to patient medical records",
        plan_patterns=[r"index", r"master patient", r"retention", r".+"],
        category=cat, severity=sev, analysis=analysis, action=action,
        fed=[],
        tex=[cite(SHR, "Local Schedule HR, HR4800-02", Q_HR_INDEX), cite(SHR, "Local Schedule HR, introduction", Q_HR_SHORT)],
        attorney=att,
    )

    # Logs and transfer
    series_ok = re.search(r"(delivery|emergency room|surgery|trauma).{0,40}5\s*years|5\s*years?.{0,40}(log|register)", doc, re.I)
    if re.search(r"delivery room|trauma regis|ER log|surgery log", doc, re.I):
        if series_ok:
            cat, sev = "consistent", "none"
            analysis = "Operational logs or registries are kept about five years. Schedule HR assigns logs such as delivery, emergency, and surgery logs, and registries such as trauma registers, a 5-year period. Tumor registry files are a different series."
            action = "Do not apply the 5-year log period to the patient chart or to the tumor registry."
        else:
            cat, sev = "gap", "medium"
            analysis = "Logs or registries are mentioned without the Schedule HR 5-year period. Delivery, emergency, surgery, and similar logs, and trauma registers, are kept 5 years. That period is not the patient-chart period."
            action = "State a 5-year minimum for those logs and registers."
        emit(
            out, doc,
            topic="Hospital logs and registers",
            plan_patterns=[r"log", r"regist", r"5 years", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-03b", Q_HR_LOGS)],
            attorney=False,
        )
    else:
        emit(
            out, doc,
            topic="Hospital logs, transfer memoranda, and tumor registry",
            plan_patterns=[r"log", r"transfer", r"tumor", r"retention", r".+"],
            category="gap", severity="low",
            analysis="Schedule HR sets separate minima that this policy does not mention: 5 years for delivery, emergency, surgery, and similar logs and for trauma registers; 5 years for patient-transfer memoranda filed separately from the chart; and 50 years or until death, if known, whichever is sooner, for tumor registry files, with a note to review before disposal. Birth and death certificate copies sent to local registrars are AV.",
            action="Add these series, or state that the district does not maintain them.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4800-03b", Q_HR_LOGS), cite(SHR, "Local Schedule HR, HR4800-05", Q_HR_XFER), cite(SHR, "Local Schedule HR, HR4800-03a", Q_HR_TUMOR), cite(SHR, "Local Schedule HR, HR4800-03a note", Q_HR_TUMOR_NOTE)],
            attorney=False,
        )

    # RHC / Medicaid
    if entity["flags"]["rhc"] or re.search(r"rural health clinic|Medicaid provider", doc, re.I):
        rhc_short = False
        if re.search(r"rural health clinic", doc, re.I):
            window = " ".join(re.findall(r".{0,80}rural health clinic.{0,80}", doc, re.I | re.S))
            nums = years_in(window)
            if nums and min(nums) < 7:
                rhc_short = True
        if rhc_short:
            cat, sev, att = "conflict", "high", True
            analysis = "A rural health clinic period under 7 years is shorter than Schedule HR item HR4775-45, which cites 42 CFR 491.10(c) for 7 years from the last entry. Hospital-based rural health clinic Medicaid records are listed at 10 years, and freestanding clinic Medicaid records at 6 years. The regulatory text of 42 CFR 491.10 was not retrieved."
            action = "Use at least 7 years from last entry for Medicare rural health clinic records, and 10 years for hospital-based rural health clinic Medicaid records."
        elif re.search(r"7\s*years", doc, re.I) and re.search(r"rural health", doc, re.I):
            cat, sev, att = "consistent", "none", True
            analysis = "A 7-year rural health clinic period matches the Schedule HR citation to 42 CFR 491.10(c). Hospital-based rural health clinic Medicaid records are a longer 10-year series, and freestanding clinic Medicaid records are 6 years. If a record is also part of the hospital chart, the longer component controls."
            action = "Separate Medicare rural health clinic records from hospital-based Medicaid records so the 10-year Medicaid series is not shortened to 7."
        else:
            cat, sev, att = "gap", "medium", True
            analysis = "Rural health clinic retention is not fully stated. Schedule HR lists 7 years from last entry for certified rural health clinic patient records, 6 years for freestanding rural health clinic Medicaid records, and 10 years for hospital-based rural health clinic Medicaid records. General Medicaid provider records are 5 years from service or until audits are resolved."
            action = "State each rural health clinic and Medicaid series separately, and keep the longest period when records are combined."
        emit(
            out, doc,
            topic="Rural health clinic and Medicaid retention periods",
            plan_patterns=[r"rural health", r"Medicaid", r"7 years", r".+"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4775-45", Q_HR_RHC), cite(SHR, "Local Schedule HR, HR4750-12b", Q_HR_RHC6), cite(SHR, "Local Schedule HR, HR4750-12c", Q_HR_RHC10), cite(SHR, "Local Schedule HR, HR4750-12a", Q_HR_MED5), cite(SHR, "Local Schedule HR, introduction", Q_HR_LONG)],
            attorney=att,
        )
    elif "records" in detect_types(doc) or re.search(r"retention", doc, re.I):
        emit(
            out, doc,
            topic="Rural health clinic retention if a clinic is operated",
            plan_patterns=[r"clinic", r"retention", r".+"],
            category="applicability_question", severity="low",
            analysis="The document does not say whether a rural health clinic is operated. If it is, Schedule HR lists 7 years from last entry for clinic patient records, 6 years for freestanding Medicaid clinic records, and 10 years for hospital-based Medicaid clinic records. Those periods are not a substitute for the hospital chart period.",
            action="Confirm whether a rural health clinic is operated and, if so, add the clinic-specific periods.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, HR4775-45", Q_HR_RHC), cite(SHR, "Local Schedule HR, HR4750-12c", Q_HR_RHC10)],
            attorney=True,
        )

    # Electronic medium, microfilm, destruction method
    if re.search(r"scan|microfilm|electronic(ally)? (stored|record|copy)|paper (may|will) be destroy", doc, re.I):
        if re.search(r"chapter 204|chapter 205|Local Government Code", doc, re.I):
            cat, sev, att = "consistent", "none", False
            analysis = "Early destruction of paper is tied to microfilming or electronic storage under Local Government Code chapter 204 or 205. That is the condition Schedule HR states. The retention period still applies to the record regardless of medium, and the hardware and software needed to read electronic data must be kept for that period."
            action = "Follow the Commission rules adopted under those chapters before destroying source paper."
        else:
            cat, sev, att = "gap", "medium", True
            analysis = "The document allows imaging or early destruction of paper without the Schedule HR condition. Original paper may be destroyed before the minimum period only if microfilmed or electronically stored under Local Government Code chapter 204 or 205 and Commission rules. Those chapter texts were not retrieved. Electronic data and the hardware and software needed to access them must be kept for the full period."
            action = "Condition any early paper destruction on chapters 204 or 205 and the Commission rules, which counsel must read in full."
        emit(
            out, doc,
            topic="Early destruction of paper and retention of electronic copies",
            plan_patterns=[r"microfilm", r"scan", r"electronic", r"chapter 204", r"chapter 205"],
            category=cat, severity=sev, analysis=analysis, action=action,
            fed=[C164("45 CFR 164.310(d)(2)(i)", Q_DISPOSAL)],
            tex=[cite(SHR, "Local Schedule HR, introduction", Q_HR_MICRO), cite(SHR, "Local Schedule HR, introduction", Q_HR_HW), cite(SHR, "Local Schedule HR, introduction", Q_HR_MED)],
            attorney=att,
        )
    else:
        emit(
            out, doc,
            topic="Retention regardless of medium",
            plan_patterns=[r"electronic", r"paper", r"retention", r".+"],
            category="gap", severity="medium",
            analysis="The document does not state that the retention period applies regardless of medium, or that electronic data must be kept with the hardware and software needed to access them. Schedule HR imposes both. HIPAA disposal rules still govern the final disposition of electronic protected health information.",
            action="State that the schedule period follows the record in any medium, and keep the means to read electronic copies.",
            fed=[C164("45 CFR 164.310(d)(2)(i)", Q_DISPOSAL)],
            tex=[cite(SHR, "Local Schedule HR, introduction", Q_HR_MED), cite(SHR, "Local Schedule HR, introduction", Q_HR_HW)],
            attorney=False,
        )

    if re.search(r"shred|pulp|burn", doc, re.I) and re.search(r"all (medical |hospital )?records", doc, re.I):
        emit(
            out, doc,
            topic="Shredding rule is stated for local health-authority records, not as the hospital chart rule",
            plan_patterns=[r"shred", r"pulp", r"burn"],
            category="applicability_question", severity="low",
            analysis="Schedule HR requires shredding, pulping, or burning, if allowed by local ordinance, for records in the local health-authority medical-record section. That part of the schedule is not to be used for a hospital owned by a local government. Shredding hospital records is a reasonable safeguard and is not a violation, but it does not replace the hospital retention period. Part 2 records, if any, must be rendered non-retrievable.",
            action="Do not cite the local health-authority shredding note as the hospital retention period. Keep a non-retrievable destruction method for part 2 records.",
            fed=[cite(S2, "42 CFR 2.16(a)(1)(i)(B)", Q_P2_DPAP)],
            tex=[cite(SHR, "Local Schedule HR, Part 2 section 2-1 note", Q_HR_SHRED), cite(SHR, "Local Schedule HR, Part 2 note", Q_HR_NOTPART2)],
            attorney=True,
        )

    if re.search(r"laboratory|lab record|blood bank|transfusion|controlled substance|dangerous drug", doc, re.I):
        emit(
            out, doc,
            topic="Laboratory, blood-bank, and drug records mentioned in the policy",
            plan_patterns=[r"laboratory", r"blood", r"controlled substance", r"dangerous drug"],
            category="applicability_question", severity="medium",
            analysis="If a laboratory or therapy record becomes part of the hospital patient record, Schedule HR requires the patient-record period, not the shorter standalone period. Standalone laboratory records are listed at 2 years. Blood-bank records are 10 years after processing or 6 months after expiration, whichever is later. Controlled-substance periods of 2 years appear in the local health-authority part of the schedule, which is not the hospital part, although the remarks cite drug laws that may apply independently. Those statutes were not retrieved.",
            action="Keep incorporated clinical reports for the hospital chart period, and have counsel confirm drug-record periods from the cited statutes.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, section 3-2 note", Q_HR_LABPART), cite(SHR, "Local Schedule HR, HR4800-52", Q_HR_LAB2), cite(SHR, "Local Schedule HR, HR4800-21", Q_HR_BLOOD), cite(SHR, "Local Schedule HR, HR4775-44b", Q_HR_RX)],
            attorney=True,
        )

    if re.search(r"discontinue|closure of the program|acquiring program", doc, re.I):
        emit(
            out, doc,
            topic="Disposition of Part 2 records when a program closes",
            plan_patterns=[r"discontinue", r"closure", r"acquiring program"],
            category="consistent" if re.search(r"written consent|required by law|period specified by law", doc, re.I) else "gap",
            severity="none" if re.search(r"written consent|period specified by law", doc, re.I) else "medium",
            analysis="When a part 2 program is discontinued, transfer of records requires written consent meeting section 2.31, unless a legal retention period runs past discontinuation or acquisition. State and local retention periods, including Schedule HR, can be that legal requirement and may be longer than a Part 2 minimum.",
            action="Do not transfer or destroy part 2 records at closure unless consent or a still-running legal retention period applies.",
            fed=[cite(S2FR, "42 CFR 2.19(a)(1)", Q_P2_XFER), cite(S2FR, "42 CFR 2.19(a)(2)", Q_P2_KEEP)],
            tex=[cite(SHR, "Local Schedule HR, HR4800-04", Q_HR_10)],
            attorney=True,
        )

    if re.search(r"damaged|fire|flood|unreadable", doc, re.I):
        emit(
            out, doc,
            topic="Damaged local-government records",
            plan_patterns=[r"damaged", r"unreadable", r"fire"],
            category="gap" if not re.search(r"director and librarian|Texas State Library", doc, re.I) else "consistent",
            severity="low",
            analysis="A non-permanent record whose period has not expired may be disposed of if fire, water, or infestation has made it unreadable. If the schedule period is permanent, authority to destroy a damaged record must be obtained from the director and librarian of the Texas State Library and Archives Commission. Combined records take the longest component period.",
            action="Do not destroy a damaged permanent record, including a patient index, without Commission authority.",
            fed=[],
            tex=[cite(SHR, "Local Schedule HR, introduction", Q_HR_DMG), cite(SHR, "Local Schedule HR, introduction", Q_HR_LONG)],
            attorney=True,
        )

    return out


def access_findings(doc):
    out = []
    day_hits = []
    for match in re.finditer(
        r".{0,80}(\d+)\s*(business\s+|calendar\s+|working\s+)?days?.{0,80}",
        doc, re.I | re.S,
    ):
        window = match.group(0)
        if not re.search(r"access|inspect|copy|copies|request|release|produce", window, re.I):
            continue
        if re.search(r"breach|notif|incident", window, re.I) and not re.search(r"record request|copy of", window, re.I):
            continue
        num = int(match.group(1))
        unit = (match.group(2) or "").strip().lower()
        day_hits.append((num, unit, window))
    if not day_hits and not re.search(r"access|inspect|copies of", doc, re.I):
        return out
    if not day_hits:
        emit(
            out, doc,
            topic="Timing of patient access to hospital records",
            plan_patterns=[r"access", r"inspect", r"copies", r".+"],
            category="gap", severity="medium",
            analysis="Patient access is discussed without a deadline. HHS's preamble to a not-yet-effective federal rule describes Texas Health and Safety Code section 241.154 as giving hospitals 15 days to receive a copy and 15 days to inspect, and section 181.102 as giving 15 days for electronic copies when the EHR can fulfill the request. Those statute texts are not in the corpus, and 45 CFR 164.524 timing was not retrieved. The 15-day figures are therefore a counsel item, not a self-executing score.",
            action="Have counsel set the access deadline from the official Texas statutes and 45 CFR 164.524, using the shorter period that applies.",
            fed=[cite(S2026, "91 FR 74848 preamble", Q_TX15_COPY)],
            tex=[],
            attorney=True,
        )
        return out
    too_long = [h for h in day_hits if h[0] > 15 or (h[0] == 15 and "business" in h[1])]
    if too_long:
        emit(
            out, doc,
            topic="Patient-access deadline may exceed the Texas period described by HHS",
            plan_patterns=[r"\d+\s*(business\s+|calendar\s+|working\s+)?days"],
            category="texas_stricter", severity="high",
            analysis="The document states a copy or inspection period longer than 15 days, or 15 business days. HHS's preamble describes Texas hospitals as having 15 days to provide a copy and 15 days to inspect under Health and Safety Code section 241.154, and 15 days for capable electronic copies under section 181.102. That preamble is in a federal rule that is not yet effective, and it is a summary, not the statute. Federal access timing in 45 CFR 164.524 was not retrieved. The stated period is flagged because Texas, as described, may be stricter.",
            action="Have counsel compare the stated deadline with the official text of sections 241.154 and 181.102 and with 45 CFR 164.524, and adopt the shortest applicable period.",
            fed=[cite(S2026, "91 FR 74848 preamble", Q_TX15_COPY), cite(S2026, "91 FR 74848 preamble", Q_TX15_INSP), cite(S2026, "91 FR 74848 preamble", Q_TX15_EHR)],
            tex=[],
            attorney=True,
        )
    else:
        emit(
            out, doc,
            topic="Patient-access deadline compared with the Texas period described by HHS",
            plan_patterns=[r"\d+\s*(business\s+|calendar\s+|working\s+)?days"],
            category="consistent", severity="none",
            analysis="The stated access period is 15 days or fewer, which is consistent with HHS's description of the Texas hospital copy and inspection periods and the electronic-copy period for capable EHR systems. Those descriptions are parentheticals in a federal preamble, not the statute, so counsel should still confirm the official text. A shorter internal deadline is permitted.",
            action="Confirm the official Texas wording, including whether the period is calendar days, before relying on this match.",
            fed=[cite(S2026, "91 FR 74848 preamble", Q_TX15_COPY), cite(S2026, "91 FR 74848 preamble", Q_TX15_INSP), cite(S2026, "91 FR 74848 preamble", Q_TX15_EHR)],
            tex=[],
            attorney=True,
        )
    return out


def build_attorney(doc, types, entity):
    items = []

    def add(issue, why, citations):
        cites = filt(citations)
        if not cites:
            return
        items.append({"issue": issue, "why": why, "citations": cites})

    add(
        "Which hospital-district enabling statute applies",
        "Chapter 281 covers counties of at least 190,000 and the source note excludes Eastland and Runnels. Chapters 282, 285, 286, and the special-district local laws were not retrieved, so the checker cannot pick the enabling act from a policy.",
        [cite(S281, "Chapter 281 title", Q_281_TITLE), cite(S281, "source note", Q_281_NOTE), cite(S281, "Sec. 281.073(b)", Q_281B)],
    )
    add(
        "HIPAA covered-entity status is not defined in the retrieved text",
        "45 CFR 160.103 was not retrieved. The checker treats covered-entity statements in the document as facts, and it does not certify HIPAA status.",
        [C164("45 CFR 164.308(a)", "A covered entity or business associate must, in accordance with § 164.306:")],
    )
    add(
        "Whether any program is a federally assisted part 2 program",
        "Part 2 applies only if the program is federally assisted and holds itself out as providing substance use disorder diagnosis, treatment, or referral. The federal-assistance definition was not retrieved. An emergency-room overdose referral is not enough by itself.",
        [cite(S2, "42 CFR 2.12", Q_P2_NOT), cite(S2, "42 CFR 2.12", Q_P2_HOSP), cite(S2, "42 CFR 2.12", Q_P2_ER)],
    )
    add(
        "Proposed HIPAA Security Rule must not be treated as current law",
        "The NPRM would add multi-factor authentication, network segmentation, real-time audit recording, 12-month reviews, a 24-hour contingency-activation notice by a business associate, and elimination of the addressable category. None of that is binding. Omission is not a current-law gap.",
        [cite(SNPRM, "90 FR 898", Q_NPRM_STATUS), cite(SNPRM, "proposed MFA specification", Q_NPRM_MFA2), cite(SNPRM, "proposed contingency notice", Q_NPRM_24), cite(SNPRM, "proposed activity-review maintenance", Q_NPRM_12), cite(SNPRM, "proposed audit recording", Q_NPRM_REAL), cite(SNPRM, "proposed security official", Q_NPRM_SO)],
    )
    add(
        "2026 coordinated-care Privacy Rule is final but not yet effective",
        "Amendments in 91 FR 74848 are effective January 19, 2027, with compliance July 19, 2027, and are not in the eCFR text as of December 7, 2026. They must not be scored as current gaps. The preamble's descriptions of existing Texas access deadlines are summaries, not the statutes.",
        [cite(S2026, "91 FR 74848", Q_2026_NOTE), C164("45 CFR Part 164 status note", Q_2026_ECFR), cite(S2026, "91 FR 74848 preamble", Q_TX15_COPY)],
    )
    add(
        "Do not implement the vacated reproductive-health attestation",
        "Purl v. HHS vacated the reproductive-health rule except Part 2 notice-of-privacy-practices changes. The eCFR excerpt still mentions section 164.509. That stale text is not current law.",
        [cite(SVAC, "89 FR 32976 status", Q_VAC), C164("45 CFR 164.509 (eCFR note)", Q_STALE), cite(SVAC, "45 CFR 164.520 Part 2 notice", Q_NPP_FUND)],
    )
    add(
        "Section 183.002 storage duty is not in the retrieved statutory text",
        "The chapter 183 source header says a U.S.-storage duty applies from January 1, 2026, but the operative section was not retrieved. The checker cannot approve or reject a storage-location clause.",
        [cite(S183, "Sec. 183.001(2)", Q_183)],
    )
    add(
        "Public Information Act and Open Meetings Act text were not retrieved",
        "Only the medical-committee exception in section 161.032 is available. Closed-meeting procedure and the rest of chapter 552 must be checked against the official codes. Compliance-officer protection under section 161.032 is limited to a proper compliance function as provided by the HHS Office of Inspector General.",
        [cite(S161, "Sec. 161.032(c)", Q_161PIA), cite(S161, "Sec. 161.032(b)", Q_161MEET), cite(S161, "Sec. 161.032(e)", Q_161CO)],
    )
    add(
        "Breach-notification deadlines and Texas identity-theft notice were not retrieved",
        "Individual, media, Secretary, and business-associate notice clocks in 45 CFR 164.404, 164.408, 164.410, and 164.414 are not in the excerpts. Business and Commerce Code chapter 521 was not retrieved. A stated number of days was not scored against an invented federal clock.",
        [C164("45 CFR 164.402", Q_BREACH), C164O("78 FR 5566 preamble", Q_LE)],
    )
    add(
        "Local Government Code chapters 201, 203, 204, and 205 were not retrieved",
        "Schedule HR and section 281.073 incorporate those chapters for disposition, microfilming, and electronic storage. The checker can apply only the schedule's own statements of those conditions.",
        [cite(SHR, "Local Schedule HR, introduction", Q_HR_MICRO), cite(S281, "Sec. 281.073(a)", Q_281A)],
    )
    add(
        "Promoting Interoperability attestation and CAH conditions of participation",
        "42 CFR 485 was not retrieved. The Part 495 security measure applies to a critical access hospital that attests. A policy cannot show whether the hospital attests.",
        [cite(S495, "42 CFR Part 495", Q_PI)],
    )
    add(
        "Local-government artificial-intelligence duties were not retrieved",
        "The chapter 2054 source note points to sections 2054.0965 and 2054.5191 for heightened-scrutiny AI systems and AI training, and says local government includes special districts. Those sections were not in the excerpts, so an AI tool mentioned in a policy cannot be scored against them.",
        [cite(S2054, "Sec. 2054.054(b)", Q_2054)],
    )
    if entity["flags"]["sud_mention"] or "privacy" in types:
        add(
            "Part 2 notice language that survived vacatur should be checked against the official notice rule",
            "The surviving notice text says substance use disorder records from a part 2 program are not used in legal proceedings against the individual except with consent or a qualifying court order, and fundraising use requires a clear opt-out. Counsel should confirm the codified notice against the official CFR, because the carrier document is the vacated rule.",
            [cite(SVAC, "45 CFR 164.520 Part 2 notice", Q_NPP), cite(S2, "42 CFR 2.32(a)(1)", Q_P2_PROH)],
        )
    return items


def summarize(doc, types, entity):
    if not doc.strip():
        return (
            "The input document is empty, so no policy statement could be compared with the retrieved legal text. "
            "No finding is scored as met or missed. "
            "Applicable-law notes below are status labels only and are not a determination that any law binds an unidentified operator."
        )
    if not types:
        kind = "The document was not classified as any of the eleven policy types this checker reviews."
    elif len(types) == 1:
        kind = "The document was classified as a " + TYPE_LABELS[types[0]] + "."
    else:
        kind = "The document was classified as these policy types: " + "; ".join(TYPE_LABELS[t] for t in types) + "."
    who = "The operator is described from the document, not assumed."
    if entity["flags"]["hospital_district"]:
        who = "The document identifies a hospital district, which Schedule HR includes among local public health agencies."
    elif entity["flags"]["hospital"]:
        who = "The document discusses a hospital; enabling-act and covered-entity status still depend on facts the policy may not state."
    limit = (
        "Proposed Security Rule items are not treated as current law, the 2026 Privacy Rule amendments are labeled not yet effective, and duties whose operative text was not retrieved are sent to attorney review instead of being scored as violations."
    )
    return " ".join([kind, who, limit])


def build_payload(doc):
    types = detect_types(doc)
    entity = analyze_entity(doc)
    findings = build_findings(doc, types, entity)
    for i, finding in enumerate(findings, 1):
        finding["id"] = "F" + str(i)
        # Enforce plan_quote rule one last time.
        if doc.strip():
            pq = finding.get("plan_quote") or ""
            if not pq or pq not in doc or word_count(pq) > 40:
                finding["plan_quote"] = ensure_plan_quote(doc, fallback_quote(doc))
        else:
            finding["plan_quote"] = ""
        finding["federal_citations"] = filt(finding.get("federal_citations"))
        finding["texas_citations"] = filt(finding.get("texas_citations"))
        finding["analysis"] = limit_words(finding.get("analysis") or "", 120)
    return {
        "document_summary": summarize(doc, types, entity),
        "entity_type_analysis": entity["narrative"],
        "applicable_rules": build_rules(entity),
        "findings": findings,
        "attorney_review": build_attorney(doc, types, entity),
        "not_in_corpus": list(NOT_IN_CORPUS),
        "disclaimer": DISCLAIMER,
    }


def empty_payload(reason):
    entity = analyze_entity("")
    entity["narrative"] = reason + " " + entity["narrative"]
    payload = build_payload("")
    payload["document_summary"] = reason + " No policy text was available to score."
    payload["entity_type_analysis"] = entity["narrative"]
    return payload


def emit_json(obj):
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    sys.stdout.buffer.write(data.encode("utf-8"))
    sys.stdout.buffer.write(b"\n")


def main():
    if len(sys.argv) != 2:
        emit_json(empty_payload("Expected one argument: python3 checker.py POLICY.md."))
        return 0
    path = sys.argv[1]
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        emit_json(empty_payload("The file could not be read (%s)." % exc))
        return 0
    try:
        doc = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        doc = raw.decode("utf-8", errors="replace")
    emit_json(build_payload(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
