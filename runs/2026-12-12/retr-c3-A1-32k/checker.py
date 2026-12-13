#!/usr/bin/env python3
"""
checker.py -- reviews one Texas hospital district policy document against the
legal material embedded below from the supplied corpus. Standard library only.
Usage: python3 checker.py POLICY.md
"""

import json
import re
import sys

# ---------------------------------------------------------------------------
# Literal copy of the SOURCE ID TABLE. Any citation whose source_id is not in
# this set is dropped, never raised on.
# ---------------------------------------------------------------------------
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

SOURCE_IDS = set(SOURCE_ID_TABLE.split())

DISCLAIMER = (
    "Research tool output, not legal advice. It makes no compliance or certification claim. "
    "Every finding must be checked by qualified counsel against the official, current text of each law."
)


def _c(source_id, section, quote):
    return {"source_id": source_id, "section": section, "quote": quote}


# ---------------------------------------------------------------------------
# Verbatim corpus quotations. Every quote is 8-40 words and comes from the
# cited source. They are filtered again at output time.
# ---------------------------------------------------------------------------
CITATIONS = {
    "RISK": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(1)(ii)(A)",
        "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate.",
    ),
    "SANCTION": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(1)(ii)(C)",
        "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate.",
    ),
    "ACTIVITY": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(1)(ii)(D)",
        "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports.",
    ),
    "SECOFF": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(2)",
        "Identify the security official who is responsible for the development and implementation of the policies and procedures required by this subpart for the covered entity or business associate.",
    ),
    "TERM": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(3)(ii)(C)",
        "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends",
    ),
    "ACCESS_AUTH": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(4)(ii)(B)",
        "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism.",
    ),
    "ACCESS_MOD": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(4)(ii)(C)",
        "Implement policies and procedures that, based upon the covered entity's or the business associate's access authorization policies, establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process.",
    ),
    "LOGIN": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(5)(ii)(C)",
        "Log-in monitoring (Addressable). Procedures for monitoring log-in attempts and reporting discrepancies.",
    ),
    "INCIDENT": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(6)(ii)",
        "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes.",
    ),
    "BACKUP": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(A)",
        "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information.",
    ),
    "DR": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(B)",
        "Establish (and implement as needed) procedures to restore any loss of data.",
    ),
    "EMERG": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(C)",
        "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode.",
    ),
    "TEST": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(7)(ii)(D)",
        "Implement procedures for periodic testing and revision of contingency plans.",
    ),
    "EVAL": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(a)(8)",
        "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information",
    ),
    "WORKSTATION": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(b)",
        "Implement policies and procedures that specify the proper functions to be performed, the manner in which those functions are to be performed, and the physical attributes of the surroundings of a specific workstation or class of workstation",
    ),
    "WS_SEC": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(c)",
        "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users.",
    ),
    "DISPOSAL": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(d)(2)(i)",
        "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored.",
    ),
    "MEDIA_REUSE": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.310(d)(2)(ii)",
        "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use.",
    ),
    "UNIQUE": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(i)",
        "Assign a unique name and/or number for identifying and tracking user identity.",
    ),
    "EMERG_ACCESS": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(ii)",
        "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency.",
    ),
    "AUTOLOGOFF": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(iii)",
        "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity.",
    ),
    "ENCRYPT": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(a)(2)(iv)",
        "Implement a mechanism to encrypt and decrypt electronic protected health information.",
    ),
    "AUDIT": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(b)",
        "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information.",
    ),
    "AUTH": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.312(d)",
        "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed.",
    ),
    "BA_CONTRACT": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.308(b)(3)",
        "Document the satisfactory assurances required by paragraph (b)(1) or (b)(2) of this section through a written contract or other arrangement with the business associate that meets the applicable requirements of § 164.314(a).",
    ),
    "BA_REPORT": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.314(a)(2)(i)(C)",
        "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410.",
    ),
    "BREACH_DEF": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402",
        "Breach means the acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E of this part which compromises the security or privacy of the protected health information.",
    ),
    "UNSECURED": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402",
        "Unsecured protected health information means protected health information that is not rendered unusable, unreadable, or indecipherable to unauthorized persons through the use of a technology or methodology specified by the Secretary",
    ),
    "ADDRESSABLE": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.306(d)(3)(i)",
        "Assess whether each implementation specification is a reasonable and appropriate safeguard in its environment, when analyzed with reference to the likely contribution to protecting electronic protected health information",
    ),
    "P2_CONF": _c(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.13(a)",
        "The patient records subject to the regulations in this part may be used or disclosed only as permitted by the regulations in this part",
    ),
    "P2_SEC": _c(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.16(a)",
        "The part 2 program or other lawful holder of patient identifying information must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information",
    ),
    "P2_NOTICE": _c(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.32(a)(1)",
        "This record which has been disclosed to you is protected by Federal confidentiality rules (42 CFR part 2).",
    ),
    "P2_DESTROY": _c(
        "L1-fed-ecfr-42cfr2",
        "42 CFR 2.16(a)(1)(i)(B)",
        "Destroying such records, including sanitizing the hard copy media associated with the paper printouts, to render the patient identifying information non-retrievable",
    ),
    "HR_PATIENT": _c(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, HR4800-04",
        "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later.",
    ),
    "HR_NO_DISPOSE": _c(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, introduction",
        "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period.",
    ),
    "HR_CONTROL": _c(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, introduction",
        "A records control schedule of a local government may not set a retention period that is less than that established for the record in this schedule.",
    ),
    "HR_DESTRUCTION": _c(
        "L3-tx-tslac-local-schedule-hr-public-health-hospitals",
        "Local Schedule HR, introduction",
        "Destruction of local government records contrary to the provisions of the Local Government Records Act of 1989 and administrative rules adopted under it, including this schedule, is a Class A misdemeanor",
    ),
    "HSC281_RECORDS": _c(
        "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "Tex. Health & Safety Code §281.073(a)",
        "The preservation, microfilming, destruction, or other disposition of the records of a district is subject to Subtitle C, Title 6, Local Government Code.",
    ),
    "HSC281_MED": _c(
        "L3-tx-hsc-ch281-hospital-districts-counties-190k",
        "Tex. Health & Safety Code §281.073(b)",
        "The period that medical records are retained shall be in accordance with rules relating to the retention of medical records adopted by the executive commissioner and with other applicable federal and state laws and rules.",
    ),
    "HSC161": _c(
        "L2-tx-hsc-ch161-public-health-provisions",
        "Tex. Health & Safety Code §161.032(a)",
        "The records and proceedings of a medical committee are confidential and are not subject to court subpoena.",
    ),
    "HSC181_GOV": _c(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code §181.001(b)(2)(A)",
        "The term includes a business associate, health care payer, governmental unit, information or computer management entity, school, health researcher, health care facility, clinic, health care provider",
    ),
    "HSC181_POSSESS": _c(
        "L2-tx-hsc-ch181-medical-records-privacy",
        "Tex. Health & Safety Code §181.001(b)(2)(C)",
        "obtains or stores protected health information under this chapter",
    ),
    "HSC183_COVERED": _c(
        "L2-tx-hsc-ch183-electronic-health-records-sb1188",
        "Tex. Health & Safety Code §183.001(2)",
        "\"Covered entity\" has the meaning assigned by Section 181.001. The term includes a health care practitioner.",
    ),
    "GR_DISASTER": _c(
        "L3-tx-tslac-local-schedule-gr-records-common-to-all",
        "Local Schedule GR, GR5750-07",
        "Disaster preparedness, continuity of operations, business continuity, or other plans used to prepare for or respond to emergencies or disasters.",
    ),
    "BA_PREAMBLE": _c(
        "L1-fr-final-2013-01073-hipaa-omnibus-rule",
        "78 FR 5566, preamble",
        "Business associates are required to report to covered entities any security incidents or uses or disclosures of protected health information not provided for by their business associate agreements",
    ),
    "BREACH_PRESUME": _c(
        "L1-fed-ecfr-45cfr164",
        "45 CFR 164.402(2)",
        "an acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E is presumed to be a breach unless the covered entity or business associate",
    ),
    "NPRM_AUDIT": _c(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "90 FR 898 (proposed 45 CFR 164.308(a)(7))",
        "The Department proposes five implementation specifications for the proposed standard for information system activity review.",
    ),
    "NPRM_MFA": _c(
        "L1-fr-proposed-2024-30983-hipaa-security-nprm",
        "90 FR 898 (proposed 45 CFR 164.308(a)(10)(ii)(C))",
        "we propose to require a regulated entity to establish and implement written policies and procedures for verifying the identities of users and technology assets before accessing the regulated entity's relevant electronic information systems",
    ),
    "CFR495_RISK": _c(
        "L1-fed-ecfr-42cfr495",
        "42 CFR 495(d)(1)(ii)(B)",
        "Conduct or review a security risk analysis in accordance with the requirements under 45 CFR 164.308(a)(1), including addressing the security (including encryption) of data created or maintained by CEHRT",
    ),
    "FINAL2026_TXACCESS": _c(
        "L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care",
        "91 FR 74848, n.463",
        "Texas, Tex. Health & Safety Code 241.154 (hospitals) (15 days to inspect)",
    ),
}


def clean_cites(cites):
    """Drop invalid source ids and any quote outside the 8-40 word window."""
    out = []
    seen = set()
    for c in cites:
        if not c:
            continue
        sid = c.get("source_id")
        if sid not in SOURCE_IDS:
            continue
        quote = c.get("quote", "")
        n = len(quote.split())
        if n < 8 or n > 40:
            continue
        key = (sid, c.get("section", ""), quote)
        if key in seen:
            continue
        seen.add(key)
        out.append({"source_id": sid, "section": c.get("section", ""), "quote": quote})
    return out


def split_cites(cites):
    federal, texas = [], []
    for c in cites:
        if c["source_id"].startswith("L1-"):
            federal.append(c)
        else:
            texas.append(c)
    return federal, texas


def trim_words(s, limit=40):
    s = s.strip()
    if not s:
        return ""
    matches = list(re.finditer(r"\S+", s))
    if len(matches) <= limit:
        return s
    return s[: matches[limit - 1].end()]


def limit_words(s, limit):
    words = s.split()
    if len(words) <= limit:
        return s
    return " ".join(words[:limit])


# ---------------------------------------------------------------------------
# The eleven maintained policy types, plus broad detection vocabulary.
# ---------------------------------------------------------------------------
POLICY_TYPES = [
    {
        "key": "privacy",
        "label": "HIPAA privacy policies and procedures",
        "patterns": [r"\bhipaa\b", r"\bprivacy\b", r"protected health information", r"\bphi\b"],
        "anchor_keywords": ["privacy", "hipaa", "protected health"],
    },
    {
        "key": "baa",
        "label": "business associate agreement",
        "patterns": [r"business associate", r"\bbaa\b", r"subcontractor"],
        "anchor_keywords": ["business associate", "baa"],
    },
    {
        "key": "workforce_sanctions",
        "label": "workforce sanctions policy",
        "patterns": [r"sanction", r"disciplinary", r"workforce"],
        "anchor_keywords": ["sanction", "workforce", "disciplinary"],
    },
    {
        "key": "user_auth",
        "label": "user identification and authentication policy",
        "patterns": [r"authentication", r"unique user", r"password", r"log-?in", r"multi-factor", r"\bmfa\b"],
        "anchor_keywords": ["authentication", "password", "unique user", "login", "log-in"],
    },
    {
        "key": "audit",
        "label": "audit logging and review policy",
        "patterns": [r"\baudit\b", r"logging", r"activity review", r"audit trail"],
        "anchor_keywords": ["audit", "logging", "activity review"],
    },
    {
        "key": "workstation",
        "label": "workstation and device use policy",
        "patterns": [r"workstation", r"\bdevice\b", r"\bmedia\b", r"laptop", r"portable"],
        "anchor_keywords": ["workstation", "device", "media"],
    },
    {
        "key": "breach",
        "label": "breach notification policy",
        "patterns": [r"\bbreach\b", r"notification", r"unsecured"],
        "anchor_keywords": ["breach", "notification"],
    },
    {
        "key": "incident",
        "label": "security incident response policy",
        "patterns": [r"security incident", r"incident response", r"incident"],
        "anchor_keywords": ["incident", "response"],
    },
    {
        "key": "backup",
        "label": "data backup policy",
        "patterns": [r"\bbackup\b", r"data backup", r"retrievable exact"],
        "anchor_keywords": ["backup", "restore"],
    },
    {
        "key": "contingency",
        "label": "contingency planning (disaster recovery / emergency mode) policy",
        "patterns": [r"contingency", r"disaster", r"emergency mode", r"continuity of operations"],
        "anchor_keywords": ["contingency", "disaster", "emergency mode", "continuity"],
    },
    {
        "key": "patient_access_retention",
        "label": "patient access to health records and medical records retention / destruction policy",
        "patterns": [
            r"patient access",
            r"right of access",
            r"retention",
            r"destroy",
            r"destruction",
            r"medical records",
            r"inspect",
            r"copy",
        ],
        "anchor_keywords": ["patient access", "retention", "medical records", "destruction", "inspect"],
    },
]

POLICY_TYPE_BY_KEY = {t["key"]: t for t in POLICY_TYPES}


def detect_types(text):
    low = text.lower()
    found = []
    for t in POLICY_TYPES:
        for p in t["patterns"]:
            if re.search(p, low, re.I | re.M):
                found.append(t["key"])
                break
    return found


def anchor_quote(text, detected):
    if not text.strip():
        return ""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    keywords = []
    for k in detected:
        keywords.extend(POLICY_TYPE_BY_KEY[k].get("anchor_keywords", []))
    if keywords:
        for ln in lines:
            low = ln.lower()
            if any(k in low for k in keywords):
                return trim_words(ln.strip(), 40)
    if lines:
        return trim_words(lines[0].strip(), 40)
    return trim_words(text.strip(), 40)


def plan_quote_for_match(text, m):
    if not text.strip():
        return ""
    start = m.start()
    end = text.find("\n", m.end())
    if end == -1:
        end = len(text)
    dot = text.find(".", m.end(), min(end, m.end() + 320))
    if dot != -1:
        end = dot + 1
    span = text[start:end].strip()
    if not span:
        span = m.group(0)
    return trim_words(span, 40)


# ---------------------------------------------------------------------------
# Rule base. Each rule carries the words/patterns that show a policy addresses
# it, the citations that support it, and how to report a match or a gap.
# ---------------------------------------------------------------------------
RULES = [
    {
        "id": "R-RISK",
        "types": ["privacy", "audit", "contingency", "incident"],
        "topic": "Security risk analysis and risk management",
        "patterns": [r"risk analysis", r"risk assessment", r"security risk"],
        "citations": ["RISK", "CFR495_RISK"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses security risk analysis, which is the required first step in the HIPAA Security Rule's security management process.",
        "missing_analysis": "The policy does not appear to require an accurate and thorough security risk analysis. HIPAA treats risk analysis and risk management as required implementation specifications.",
        "recommended_action": "Add a documented annual or change-triggered risk analysis and a risk-management plan with owners and deadlines.",
    },
    {
        "id": "R-SANCTION",
        "types": ["workforce_sanctions", "privacy"],
        "topic": "Workforce sanctions for security and privacy violations",
        "patterns": [r"sanction", r"disciplinary", r"corrective action"],
        "bad_patterns": [
            {
                "pattern": r"\bno sanctions?\b|\bsanctions? (?:are|is) optional\b|\bwill not sanction\b",
                "analysis": "The policy appears to say sanctions are absent or optional. HIPAA requires a sanction policy for workforce members who violate security policies and procedures.",
                "severity": "high",
                "citation_keys": ["SANCTION"],
            }
        ],
        "citations": ["SANCTION"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy describes workforce sanctions, which supports the HIPAA sanction-policy requirement.",
        "missing_analysis": "The policy does not appear to describe sanctions for workforce members who violate security or privacy policies.",
        "recommended_action": "Add a graduated sanction process, documentation, and appeal or review steps.",
    },
    {
        "id": "R-ACTIVITY",
        "types": ["audit"],
        "topic": "Information system activity review",
        "patterns": [r"audit log", r"activity review", r"log review", r"review.*logs"],
        "citations": ["ACTIVITY", "AUDIT"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses review of information system activity, including audit logs or access reports.",
        "missing_analysis": "The policy does not appear to require regular review of information system activity such as audit logs, access reports, and security incident tracking reports.",
        "recommended_action": "Specify what is reviewed, by whom, how often, how reviews are documented, and how exceptions are escalated.",
    },
    {
        "id": "R-SECOFF",
        "types": ["privacy", "incident", "audit"],
        "topic": "Assigned security responsibility",
        "patterns": [r"security official", r"security officer", r"privacy officer", r"assigned security"],
        "citations": ["SECOFF"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy identifies a security official or equivalent role responsible for security policies and procedures.",
        "missing_analysis": "The policy does not clearly identify the security official responsible for developing and implementing security policies and procedures.",
        "recommended_action": "Name the security official by role, describe authority, and include a succession or delegation provision.",
    },
    {
        "id": "R-TERM",
        "types": ["workforce_sanctions", "user_auth"],
        "topic": "Termination and offboarding of access",
        "patterns": [r"termination", r"offboarding", r"de-?provision", r"access.*ends", r"separation"],
        "citations": ["TERM"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses terminating access when employment or another workforce arrangement ends.",
        "missing_analysis": "The policy does not appear to require timely termination of access when a workforce member separates or changes roles.",
        "recommended_action": "Add time limits, responsible roles, and evidence retention for de-provisioning.",
    },
    {
        "id": "R-ACCESS-AUTH",
        "types": ["user_auth"],
        "topic": "Access authorization and least privilege",
        "patterns": [r"access authorization", r"grant.*access", r"role-based", r"least privilege"],
        "citations": ["ACCESS_AUTH"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses authorization for access to electronic protected health information.",
        "missing_analysis": "The policy does not appear to describe how access is authorized, such as by role or least privilege.",
        "recommended_action": "Define who approves access, the role basis, and the minimum-necessary standard.",
    },
    {
        "id": "R-ACCESS-MOD",
        "types": ["user_auth", "audit"],
        "topic": "Access establishment, review, and modification",
        "patterns": [r"modify.*access", r"access review", r"provisioning", r"re-?certif", r"access change"],
        "citations": ["ACCESS_MOD"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses establishing, reviewing, or modifying user access rights.",
        "missing_analysis": "The policy does not appear to require periodic review or documented modification of user access rights.",
        "recommended_action": "Add a periodic access recertification process and documented changes for role changes and terminations.",
    },
    {
        "id": "R-LOGIN",
        "types": ["user_auth", "audit"],
        "topic": "Log-in monitoring and failed-attempt handling",
        "patterns": [r"log-?in attempt", r"failed log", r"login monitoring", r"unsuccessful log"],
        "citations": ["LOGIN"],
        "core": False,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses monitoring log-in attempts or reporting discrepancies.",
        "missing_analysis": "The policy does not appear to address monitoring log-in attempts and reporting discrepancies.",
        "recommended_action": "Add thresholds, alerting, lockout or review steps, and a record of follow-up.",
    },
    {
        "id": "R-INCIDENT",
        "types": ["incident"],
        "topic": "Security incident response and documentation",
        "patterns": [r"incident response", r"security incident", r"mitigat", r"document.*incident"],
        "bad_patterns": [
            {
                "pattern": r"\bno incident response\b|\bincidents? (?:are|is) not (?:documented|reported)\b",
                "analysis": "The policy appears to say incident response is absent or undocumented. HIPAA requires identifying, responding to, mitigating, and documenting security incidents.",
                "severity": "high",
                "citation_keys": ["INCIDENT"],
            }
        ],
        "citations": ["INCIDENT", "BA_REPORT"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy describes security incident response, mitigation, or documentation.",
        "missing_analysis": "The policy does not appear to require identifying, responding to, mitigating, and documenting security incidents.",
        "recommended_action": "Add severity triage, containment, notification, evidence preservation, and after-action review.",
    },
    {
        "id": "R-BACKUP",
        "types": ["backup", "contingency"],
        "topic": "Data backup plan",
        "patterns": [r"\bbackup\b", r"retrievable exact", r"exact copies"],
        "bad_patterns": [
            {
                "pattern": r"\bno backups?\b|\bbackups? (?:are|is) not (?:performed|required)\b",
                "analysis": "The policy appears to disclaim backups. HIPAA requires a data backup plan that creates and maintains retrievable exact copies of electronic protected health information.",
                "severity": "high",
                "citation_keys": ["BACKUP"],
            }
        ],
        "citations": ["BACKUP"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses creating or maintaining backup copies of electronic protected health information.",
        "missing_analysis": "The policy does not appear to require retrievable exact copies of electronic protected health information.",
        "recommended_action": "Specify backup frequency, encryption, retention, restoration testing, and the data covered.",
    },
    {
        "id": "R-DR",
        "types": ["contingency"],
        "topic": "Disaster recovery",
        "patterns": [r"disaster recovery", r"restore.*data", r"data restoration", r"recover"],
        "citations": ["DR"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses restoring lost data after a disaster or system failure.",
        "missing_analysis": "The policy does not appear to require procedures to restore any loss of data.",
        "recommended_action": "Add restoration priorities, recovery time objectives, roles, and test results.",
    },
    {
        "id": "R-EMERG",
        "types": ["contingency"],
        "topic": "Emergency mode operation",
        "patterns": [r"emergency mode", r"continuation of critical", r"critical business", r"downtime"],
        "citations": ["EMERG"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses continuation of critical business processes while in emergency mode.",
        "missing_analysis": "The policy does not appear to address emergency mode operation for critical business processes.",
        "recommended_action": "Describe how ePHI security is maintained during downtime, who authorizes emergency mode, and how normal operations resume.",
    },
    {
        "id": "R-TEST",
        "types": ["contingency", "backup"],
        "topic": "Testing and revision of contingency plans",
        "patterns": [r"test.*contingency", r"contingency.*test", r"exercise", r"testing and revision", r"tabletop"],
        "citations": ["TEST"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses testing or revising contingency plans.",
        "missing_analysis": "The policy does not appear to require periodic testing and revision of contingency plans.",
        "recommended_action": "Add a test schedule, scenarios, success criteria, and a correction log.",
    },
    {
        "id": "R-EVAL",
        "types": ["privacy", "audit", "incident", "contingency"],
        "topic": "Periodic security evaluation",
        "patterns": [r"\bevaluation\b", r"periodic.*review", r"annual review", r"risk assessment"],
        "citations": ["EVAL"],
        "core": False,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses periodic evaluation or review of security measures.",
        "missing_analysis": "The policy does not appear to require a periodic technical and nontechnical evaluation of security measures.",
        "recommended_action": "Add an evaluation schedule and a process for acting on environmental or operational changes.",
    },
    {
        "id": "R-WORKSTATION",
        "types": ["workstation"],
        "topic": "Workstation use",
        "patterns": [r"workstation use", r"workstation functions", r"physical attributes", r"workstation.*policy"],
        "citations": ["WORKSTATION"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses proper workstation functions or the physical surroundings of workstations.",
        "missing_analysis": "The policy does not appear to specify proper workstation functions and physical surroundings.",
        "recommended_action": "Describe approved uses, physical placement, privacy screens, and prohibited activities.",
    },
    {
        "id": "R-WS-SEC",
        "types": ["workstation"],
        "topic": "Workstation security",
        "patterns": [r"workstation security", r"locked", r"restrict.*workstation", r"screen lock", r"unattended"],
        "bad_patterns": [
            {
                "pattern": r"\bworkstations? (?:are|is) not (?:locked|secured)\b|\bno workstation security\b",
                "analysis": "The policy appears to say workstations need not be secured. HIPAA requires physical safeguards restricting workstation access to authorized users.",
                "severity": "high",
                "citation_keys": ["WS_SEC"],
            }
        ],
        "citations": ["WS_SEC"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses physical workstation security or restricting access to authorized users.",
        "missing_analysis": "The policy does not appear to require physical safeguards for workstations that access ePHI.",
        "recommended_action": "Add locking, secure placement, visitor controls, and a process for reporting tampering.",
    },
    {
        "id": "R-DISPOSAL",
        "types": ["workstation", "patient_access_retention"],
        "topic": "Device and media disposal",
        "patterns": [r"disposal", r"sanitiz", r"destroy.*media", r"final disposition", r"wipe"],
        "citations": ["DISPOSAL", "P2_DESTROY"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses final disposition or sanitization of devices and media.",
        "missing_analysis": "The policy does not appear to address final disposition of ePHI and the hardware or media on which it is stored.",
        "recommended_action": "Add approved sanitization methods, certificates of destruction, and a media inventory.",
    },
    {
        "id": "R-MEDIA-REUSE",
        "types": ["workstation"],
        "topic": "Media re-use",
        "patterns": [r"re-?use", r"media.*sanitiz", r"remove.*media"],
        "citations": ["MEDIA_REUSE"],
        "core": False,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses removal of ePHI before media are re-used.",
        "missing_analysis": "The policy does not appear to address removal of ePHI before electronic media are re-used.",
        "recommended_action": "Add a re-use approval step and documentation of sanitization.",
    },
    {
        "id": "R-UNIQUE",
        "types": ["user_auth"],
        "topic": "Unique user identification",
        "patterns": [r"unique user", r"unique name", r"unique number", r"unique id"],
        "bad_patterns": [
            {
                "pattern": r"\bshared (?:user )?(?:id|account|login)\b|\bgeneric account\b",
                "analysis": "The policy appears to permit shared or generic accounts. HIPAA requires a unique name and/or number for identifying and tracking user identity.",
                "severity": "high",
                "citation_keys": ["UNIQUE"],
            }
        ],
        "citations": ["UNIQUE"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy requires unique user identification for access.",
        "missing_analysis": "The policy does not appear to require unique user identification.",
        "recommended_action": "Prohibit shared accounts, except documented emergency access, and tie every action to a unique identity.",
    },
    {
        "id": "R-EMERG-ACCESS",
        "types": ["user_auth", "contingency"],
        "topic": "Emergency access procedure",
        "patterns": [r"emergency access", r"break-?glass", r"emergency.*access"],
        "citations": ["EMERG_ACCESS"],
        "core": False,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses obtaining necessary ePHI during an emergency.",
        "missing_analysis": "The policy does not appear to describe emergency access to ePHI.",
        "recommended_action": "Add who may invoke emergency access, how it is logged, and how it is reviewed afterward.",
    },
    {
        "id": "R-AUTOLOGOFF",
        "types": ["user_auth", "workstation"],
        "topic": "Automatic logoff and session timeout",
        "patterns": [r"automatic logoff", r"auto-?logoff", r"inactivity", r"timeout", r"session lock"],
        "bad_patterns": [
            {
                "pattern": r"\bno automatic logoff\b|\bauto-?logoff (?:is )?not required\b",
                "analysis": "The policy appears to say automatic logoff is not required. Automatic logoff is an addressable specification, so it must be assessed and implemented or an equivalent alternative documented.",
                "severity": "medium",
                "citation_keys": ["AUTOLOGOFF", "ADDRESSABLE"],
            }
        ],
        "citations": ["AUTOLOGOFF"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses automatic logoff or session timeout.",
        "missing_analysis": "The policy does not appear to address automatic logoff after inactivity.",
        "recommended_action": "Set a timeout by system risk, require re-authentication, and document any exception.",
    },
    {
        "id": "R-ENCRYPT",
        "types": ["user_auth", "workstation", "backup"],
        "topic": "Encryption and decryption",
        "patterns": [r"encrypt", r"encryption"],
        "bad_patterns": [
            {
                "pattern": r"\bno encryption\b|\bnot encrypt\b|\bwithout encryption\b|\bencryption (?:is )?not required\b",
                "analysis": "The policy appears to say encryption is not required. Encryption is addressable: the district must assess it, implement it where reasonable, or document why not and use an equivalent alternative.",
                "severity": "medium",
                "citation_keys": ["ENCRYPT", "ADDRESSABLE"],
            }
        ],
        "citations": ["ENCRYPT"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses encryption of ePHI.",
        "missing_analysis": "The policy does not appear to address encryption or decryption of ePHI.",
        "recommended_action": "State where encryption is required, where it is addressable, and how exceptions are documented.",
    },
    {
        "id": "R-AUDIT",
        "types": ["audit"],
        "topic": "Audit controls",
        "patterns": [r"audit controls", r"audit trail", r"record and examine", r"log retention"],
        "citations": ["AUDIT"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses hardware, software, or procedural audit controls.",
        "missing_analysis": "The policy does not appear to require mechanisms that record and examine activity in systems containing ePHI.",
        "recommended_action": "Specify logged events, log protection, retention, review frequency, and escalation.",
    },
    {
        "id": "R-AUTH",
        "types": ["user_auth"],
        "topic": "Person or entity authentication",
        "patterns": [r"authenticate", r"identity verification", r"multi-factor", r"\bmfa\b", r"two-factor"],
        "citations": ["AUTH"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses verifying that a person or entity seeking access is the one claimed.",
        "missing_analysis": "The policy does not appear to require authentication of persons or entities seeking access to ePHI.",
        "recommended_action": "Require strong authentication, especially for remote and privileged access, and describe credential proofing.",
    },
    {
        "id": "R-BA-CONTRACT",
        "types": ["baa", "privacy"],
        "topic": "Written business associate agreement",
        "patterns": [r"written contract", r"business associate agreement", r"\bbaa\b", r"satisfactory assurances"],
        "bad_patterns": [
            {
                "pattern": r"\bno business associate agreement\b|\bbaa (?:is )?not required\b|\bwithout a written contract\b",
                "analysis": "The policy appears to say a business associate agreement is not required. HIPAA requires documented satisfactory assurances through a written contract or other arrangement.",
                "severity": "high",
                "citation_keys": ["BA_CONTRACT"],
            }
        ],
        "citations": ["BA_CONTRACT"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses written business associate agreements or satisfactory assurances.",
        "missing_analysis": "The policy does not appear to require a written business associate agreement or other documented satisfactory assurances.",
        "recommended_action": "Add a BAA template, review and renewal process, and subcontractor flow-down requirements.",
    },
    {
        "id": "R-BA-REPORT",
        "types": ["baa", "incident", "breach"],
        "topic": "Business associate incident and breach reporting",
        "patterns": [r"report.*security incident", r"notify.*covered entity", r"breach.*business associate", r"business associate.*report"],
        "citations": ["BA_REPORT", "BA_PREAMBLE"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses reporting security incidents or breaches by a business associate.",
        "missing_analysis": "The policy does not appear to require a business associate to report security incidents and breaches to the district.",
        "recommended_action": "Require immediate reporting, a written report, and cooperation with breach assessment and notification.",
    },
    {
        "id": "R-BREACH-DEF",
        "types": ["breach"],
        "topic": "Breach definition and risk assessment",
        "patterns": [r"\bbreach\b", r"compromise", r"risk assessment", r"low probability"],
        "citations": ["BREACH_DEF", "BREACH_PRESUME"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses breach or the risk assessment used to determine whether a breach occurred.",
        "missing_analysis": "The policy does not appear to define a breach or require the four-factor risk assessment.",
        "recommended_action": "Include the breach definition, exclusions, presumption of breach, and four-factor risk assessment documentation.",
    },
    {
        "id": "R-BREACH-NOTIFY",
        "types": ["breach"],
        "topic": "Breach notification",
        "patterns": [r"notify", r"notification", r"individual", r"secretary", r"media"],
        "bad_patterns": [
            {
                "pattern": r"\bno notification\b|\bwill not notify\b|\bno breach notice\b",
                "analysis": "The policy appears to disclaim breach notification. A covered entity must notify affected individuals, the Secretary, and the media where required after a breach of unsecured PHI.",
                "severity": "high",
                "citation_keys": ["BREACH_DEF", "BA_REPORT"],
            }
        ],
        "citations": ["BREACH_DEF", "BA_REPORT"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses breach notification to individuals, the Secretary, media, or business associates.",
        "missing_analysis": "The policy does not appear to describe who is notified after a breach and how notice is documented.",
        "recommended_action": "Add notice content, timelines, responsible roles, and a log of all notifications.",
    },
    {
        "id": "R-UNSECURED",
        "types": ["breach", "backup", "workstation"],
        "topic": "Unsecured protected health information",
        "patterns": [r"unsecured", r"indecipherable", r"encrypt", r"destroy"],
        "citations": ["UNSECURED"],
        "core": False,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses whether PHI is unsecured or rendered unusable, unreadable, or indecipherable.",
        "missing_analysis": "The policy does not appear to explain when PHI is considered unsecured.",
        "recommended_action": "Reference the HHS guidance on encryption and destruction and document how the district renders PHI unusable.",
    },
    {
        "id": "R-P2-CONF",
        "types": ["privacy", "patient_access_retention"],
        "topic": "42 CFR Part 2 confidentiality",
        "patterns": [r"substance use", r"\bsud\b", r"42 CFR Part 2", r"part 2 program"],
        "citations": ["P2_CONF"],
        "core": False,
        "missing_severity": "low",
        "matched_analysis": "The policy refers to substance use disorder records or 42 CFR Part 2.",
        "missing_analysis": "The policy does not mention 42 CFR Part 2 or substance use disorder records.",
        "recommended_action": "If the district operates a federally assisted SUD program, add Part 2 consent, redisclosure, and segregation rules.",
        "needs_attorney": True,
    },
    {
        "id": "R-P2-SEC",
        "types": ["privacy", "breach"],
        "topic": "42 CFR Part 2 security and destruction",
        "patterns": [r"substance use", r"\bsud\b", r"42 CFR Part 2", r"part 2 program"],
        "citations": ["P2_SEC", "P2_DESTROY"],
        "core": False,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses security or destruction of Part 2 records.",
        "missing_analysis": "The policy does not appear to address the security or destruction requirements for Part 2 records.",
        "recommended_action": "Add Part 2-specific storage, access, destruction, and breach provisions.",
        "needs_attorney": True,
    },
    {
        "id": "R-P2-NOTICE",
        "types": ["breach", "privacy"],
        "topic": "42 CFR Part 2 redisclosure notice",
        "patterns": [r"42 CFR Part 2", r"\bsud\b", r"part 2"],
        "citations": ["P2_NOTICE"],
        "core": False,
        "missing_severity": "low",
        "matched_analysis": "The policy addresses the Part 2 redisclosure notice.",
        "missing_analysis": "The policy does not appear to include the Part 2 redisclosure notice.",
        "recommended_action": "Add the required notice to disclosures of Part 2 records.",
        "needs_attorney": True,
    },
    {
        "id": "R-HR-RETENTION",
        "types": ["patient_access_retention"],
        "topic": "Medical records retention",
        "patterns": [r"retention", r"retain", r"destroy", r"medical record"],
        "bad_patterns": [
            {
                "pattern": r"(?:destroy|dispose of|retain)[^.]{0,80}(?:patient|medical)\s+records?[^.]{0,80}\b(?:3|5|7)\s*years?\b",
                "analysis": "The policy appears to set a 3-, 5-, or 7-year retention period for patient or medical records. Local Schedule HR lists 10 years for hospital patient records, so this may be too short unless the record is an RHC record with a different schedule.",
                "severity": "medium",
                "citation_keys": ["HR_PATIENT", "HSC281_MED"],
            }
        ],
        "citations": ["HR_PATIENT", "HSC281_MED"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses retention of patient or medical records.",
        "missing_analysis": "The policy does not appear to state a retention period for patient or medical records.",
        "recommended_action": "Adopt Local Schedule HR periods, identify the record type, and add a litigation hold.",
    },
    {
        "id": "R-HR-NO-DISPOSE",
        "types": ["patient_access_retention"],
        "topic": "No disposal before the retention period expires",
        "patterns": [r"destroy", r"dispose", r"retention"],
        "bad_patterns": [
            {
                "pattern": r"destroy[^.]{0,60}(?:immediately|upon request|without retention)",
                "analysis": "The policy appears to allow immediate destruction. A local government office may not dispose of a listed record before its retention period expires.",
                "severity": "high",
                "citation_keys": ["HR_NO_DISPOSE", "HR_CONTROL"],
            }
        ],
        "citations": ["HR_NO_DISPOSE", "HR_CONTROL"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses disposal or retention controls.",
        "missing_analysis": "The policy does not appear to prohibit disposal before the retention period expires.",
        "recommended_action": "Add a destruction-approval step, a retention check, and a certificate of destruction.",
    },
    {
        "id": "R-HR-DESTRUCTION",
        "types": ["patient_access_retention", "workstation"],
        "topic": "Lawful destruction and sanitization",
        "patterns": [r"destroy", r"destruction", r"shred", r"sanitiz"],
        "citations": ["HR_DESTRUCTION"],
        "core": False,
        "missing_severity": "medium",
        "matched_analysis": "The policy addresses destruction or sanitization.",
        "missing_analysis": "The policy does not appear to describe lawful destruction methods.",
        "recommended_action": "Specify shredding, pulping, burning where allowed, or validated electronic sanitization, plus documentation.",
    },
    {
        "id": "R-PATIENT-ACCESS",
        "types": ["patient_access_retention"],
        "topic": "Patient access to records",
        "patterns": [r"right of access", r"patient access", r"inspect", r"copy", r"request.*record", r"amendment"],
        "bad_patterns": [
            {
                "pattern": r"\bwill not provide copies?\b|\bno patient access\b|\bdeny all requests?\b",
                "analysis": "The policy appears to deny access categorically. Individuals have rights to inspect and copy their records, subject to limited exceptions.",
                "severity": "high",
                "citation_keys": ["HSC181_GOV"],
            }
        ],
        "citations": ["HSC181_GOV"],
        "core": True,
        "missing_severity": "high",
        "matched_analysis": "The policy addresses patient access, inspection, or copies of records.",
        "missing_analysis": "The policy does not appear to address the individual's right to inspect or copy records.",
        "recommended_action": "Add request intake, identity verification, fees, denial and appeal, and deadline tracking.",
        "needs_attorney": True,
    },
    {
        "id": "R-HSC281",
        "types": ["patient_access_retention"],
        "topic": "Hospital district records disposition",
        "patterns": [r"records", r"retention", r"medical record"],
        "citations": ["HSC281_RECORDS"],
        "core": False,
        "missing_severity": "low",
        "matched_analysis": "The policy addresses records disposition, which for a hospital district is subject to the Local Government Code.",
        "missing_analysis": "The policy does not appear to address hospital district records disposition.",
        "recommended_action": "Confirm county population and apply Health & Safety Code ch. 281 if it applies.",
        "needs_attorney": True,
    },
    {
        "id": "R-HSC161",
        "types": ["privacy", "patient_access_retention"],
        "topic": "Medical committee and compliance officer confidentiality",
        "patterns": [r"medical committee", r"peer review", r"compliance officer"],
        "citations": ["HSC161"],
        "core": False,
        "missing_severity": "low",
        "matched_analysis": "The policy addresses medical committee, peer review, or compliance officer records.",
        "missing_analysis": "The policy does not mention medical committee or compliance officer confidentiality.",
        "recommended_action": "Keep peer review and compliance records separate from records released under the Public Information Act.",
        "needs_attorney": True,
    },
    {
        "id": "R-HSC181",
        "types": ["privacy"],
        "topic": "Texas medical records privacy covered entity",
        "patterns": [r"covered entity", r"protected health information", r"\bphi\b"],
        "citations": ["HSC181_GOV", "HSC181_POSSESS"],
        "core": True,
        "missing_severity": "medium",
        "matched_analysis": "The policy uses covered-entity or PHI concepts consistent with Texas medical records privacy law.",
        "missing_analysis": "The policy does not appear to identify the district's status as a Texas covered entity handling PHI.",
        "recommended_action": "Add a short applicability section citing both HIPAA and Texas Health & Safety Code ch. 181.",
    },
    {
        "id": "R-HSC183",
        "types": ["privacy", "patient_access_retention"],
        "topic": "Texas electronic health records",
        "patterns": [r"electronic health record", r"\behr\b", r"covered entity"],
        "citations": ["HSC183_COVERED"],
        "core": False,
        "missing_severity": "low",
        "matched_analysis": "The policy refers to electronic health records or covered-entity status.",
        "missing_analysis": "The policy does not mention electronic health records under Texas law.",
        "recommended_action": "Add a cross-reference to Health & Safety Code ch. 183 if the district maintains electronic health records.",
    },
    {
        "id": "R-GR-DISASTER",
        "types": ["contingency"],
        "topic": "Retention of disaster and continuity plans",
        "patterns": [r"disaster", r"continuity", r"emergency"],
        "citations": ["GR_DISASTER"],
        "core": False,
        "missing_severity": "low",
        "matched_analysis": "The policy addresses disaster or continuity planning records.",
        "missing_analysis": "The policy does not address retention of disaster or continuity plans.",
        "recommended_action": "Retain plans as long as administratively valuable and keep superseded versions for audit.",
    },
    {
        "id": "R-ADDRESSABLE",
        "types": ["privacy", "user_auth", "workstation", "backup", "contingency", "incident"],
        "topic": "Addressable implementation specifications",
        "patterns": [r"addressable"],
        "bad_patterns": [
            {
                "pattern": r"addressable[^.]{0,80}\boptional\b|\boptional\b[^.]{0,80}addressable",
                "analysis": "The policy appears to treat addressable specifications as optional. Addressable means the district must assess the specification and either implement it or document why not and implement an equivalent alternative.",
                "severity": "medium",
                "citation_keys": ["ADDRESSABLE"],
            }
        ],
        "citations": ["ADDRESSABLE"],
        "core": False,
        "missing_severity": "low",
        "matched_analysis": "The policy uses the addressable concept.",
        "missing_analysis": "The policy does not discuss addressable implementation specifications.",
        "recommended_action": "Replace 'optional' with the assess-implement-document-equivalent process.",
    },
]


# ---------------------------------------------------------------------------
# Applicable rules for the entity. Some are always relevant to a Texas
# hospital district; others depend on the policy type or a fact question.
# ---------------------------------------------------------------------------
APPLICABLE_DEFS = [
    {
        "law": "HIPAA Security Rule (45 CFR Part 164, Subpart C)",
        "layer": "federal",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "The district is a HIPAA covered entity operating a critical access hospital and a rural health clinic, so the administrative, physical, and technical safeguards apply.",
        "cite": "RISK",
    },
    {
        "law": "HIPAA Privacy Rule and business associate requirements (45 CFR Parts 160 and 164)",
        "layer": "federal",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "The district is a covered entity and must obtain satisfactory assurances from business associates.",
        "cite": "BA_CONTRACT",
    },
    {
        "law": "HIPAA Breach Notification Rule (45 CFR 164.402 and 164.404)",
        "layer": "federal",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "A covered entity must assess and notify breaches of unsecured protected health information.",
        "cite": "BREACH_DEF",
    },
    {
        "law": "42 CFR Part 2 (confidentiality of substance use disorder records)",
        "layer": "federal",
        "always": True,
        "applies": "unclear",
        "status": "in_force",
        "why": "Part 2 applies only if the district operates a federally assisted substance use disorder program; the document must establish that fact.",
        "cite": "P2_SEC",
    },
    {
        "law": "42 CFR Part 495 meaningful use security risk analysis",
        "layer": "federal",
        "always": True,
        "applies": "unclear",
        "status": "in_force",
        "why": "The measure applies to eligible hospitals and critical access hospitals participating in the Medicare or Medicaid EHR incentive program.",
        "cite": "CFR495_RISK",
    },
    {
        "law": "Texas Health & Safety Code ch. 181 (medical records privacy)",
        "layer": "texas_privacy_ai",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "The Texas definition of covered entity expressly includes governmental units, health care facilities, and clinics that handle protected health information.",
        "cite": "HSC181_GOV",
    },
    {
        "law": "Texas Health & Safety Code ch. 183 (electronic health records)",
        "layer": "texas_privacy_ai",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "The district is a covered entity under Section 181.001 and is not one of the facility types excluded by Chapter 183.",
        "cite": "HSC183_COVERED",
    },
    {
        "law": "Texas Health & Safety Code ch. 281 (hospital districts in counties of at least 190,000)",
        "layer": "texas_local_government",
        "always": True,
        "applies": "unclear",
        "status": "in_force",
        "why": "The records provisions apply only if the district is in a county meeting the population threshold; the corpus notes Chapter 281 is not applicable to Eastland or Runnels counties by its terms.",
        "cite": "HSC281_RECORDS",
    },
    {
        "law": "TSLAC Local Schedule HR (records of public health agencies and public hospitals)",
        "layer": "texas_local_government",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "A hospital district is a local public health agency subject to Local Schedule HR's mandatory minimum retention periods.",
        "cite": "HR_NO_DISPOSE",
    },
    {
        "law": "TSLAC Local Schedule GR (records common to all local governments)",
        "layer": "texas_local_government",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "Disaster preparedness and recovery plans are listed local-government records with an as-long-as-administratively-valuable retention period.",
        "cite": "GR_DISASTER",
    },
    {
        "law": "Texas Health & Safety Code §161.032 (medical committee confidentiality)",
        "layer": "texas_local_government",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "Records of a hospital district medical committee or compliance officer are confidential and not subject to Public Information Act disclosure.",
        "cite": "HSC161",
    },
    {
        "law": "HIPAA 2013 Omnibus Rule (business associate and breach provisions)",
        "layer": "federal",
        "always": True,
        "applies": "yes",
        "status": "in_force",
        "why": "The Omnibus Rule is the source of the business associate reporting duty and the breach risk-assessment framework.",
        "cite": "BA_PREAMBLE",
    },
    {
        "law": "HIPAA Privacy Rule coordinated-care final rule (91 FR 74848)",
        "layer": "federal",
        "always": True,
        "applies": "unclear",
        "status": "final_not_yet_effective",
        "why": "The final rule is effective 2027-01-19 with a compliance date of 2027-07-19, so it is not current law for this review.",
        "cite": "FINAL2026_TXACCESS",
    },
]


def build_applicable_rules(detected):
    out = []
    seen = set()
    for a in APPLICABLE_DEFS:
        if not a.get("always"):
            if not (set(a.get("types", [])) & set(detected)):
                continue
        cites = clean_cites([CITATIONS.get(a["cite"])])
        if not cites:
            continue
        key = (a["law"], a["layer"])
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "law": a["law"],
                "layer": a["layer"],
                "applies": a["applies"],
                "status": a["status"],
                "why": a["why"],
                "citation": cites[0],
            }
        )
    return out[:25]


def build_attorney_review(text, detected):
    items = []

    def add(issue, why, keys):
        cites = clean_cites([CITATIONS.get(k) for k in keys])
        items.append({"issue": issue, "why": why, "citations": cites})

    if set(detected) & {"privacy", "breach", "patient_access_retention"} or re.search(
        r"substance use|\bsud\b|42 CFR Part 2", text, re.I
    ):
        add(
            "42 CFR Part 2 scope and interaction with HIPAA",
            "Part 2 is more restrictive than HIPAA for substance use disorder records. Confirm whether the district operates a federally assisted Part 2 program and whether those records are segregated.",
            ["P2_CONF", "P2_SEC"],
        )
    if re.search(r"addressable", text, re.I) or set(detected) & {
        "privacy",
        "user_auth",
        "workstation",
        "backup",
        "contingency",
        "incident",
    }:
        add(
            "Addressable implementation specifications",
            "Addressable is not optional. The district must assess each specification, implement it where reasonable and appropriate, or document why not and implement an equivalent alternative.",
            ["ADDRESSABLE"],
        )
    if "patient_access_retention" in detected:
        add(
            "Health & Safety Code ch. 281 population threshold",
            "Chapter 281 applies by its terms only in counties of at least 190,000. The corpus notes it is not applicable to Eastland or Runnels counties, so counsel should confirm the county population.",
            ["HSC281_RECORDS"],
        )
        add(
            "Patient access deadline",
            "The corpus excerpt does not contain the current federal or Texas deadline for responding to a patient access request. Counsel should verify the policy's deadline against current law.",
            ["HSC281_MED"],
        )
    if "breach" in detected:
        add(
            "Breach notification deadline",
            "The corpus excerpt does not contain the 60-day breach notification deadline text. Counsel should verify the policy's deadline and notification triggers.",
            ["BREACH_DEF"],
        )
    if set(detected) & {"privacy", "audit", "user_auth"}:
        add(
            "Proposed HIPAA Security Rule changes",
            "The 2025 HIPAA Security NPRM is proposed only and is not current law. Monitor for a final rule before changing policy.",
            ["NPRM_AUDIT", "NPRM_MFA"],
        )
    if re.search(r"medical committee|peer review", text, re.I):
        add(
            "Medical committee confidentiality",
            "Confirm that peer review and compliance-officer records are kept separate from records produced under the Public Information Act.",
            ["HSC161"],
        )
    return items


def build_findings(text, detected):
    raw = []
    for idx, rule in enumerate(RULES):
        if not (set(rule["types"]) & set(detected)):
            continue

        bad_hit = None
        for bp in rule.get("bad_patterns", []):
            m = re.search(bp["pattern"], text, re.I | re.M | re.S)
            if m:
                bad_hit = (bp, m)
                break

        if bad_hit:
            bp, m = bad_hit
            pq = plan_quote_for_match(text, m) or anchor_quote(text, detected)
            cites = clean_cites(
                [CITATIONS.get(k) for k in rule.get("citations", [])]
                + [CITATIONS.get(k) for k in bp.get("citation_keys", [])]
            )
            raw.append(
                {
                    "topic": rule["topic"],
                    "plan_quote": pq,
                    "category": "conflict",
                    "severity": bp.get("severity", "high"),
                    "analysis": limit_words(bp["analysis"], 120),
                    "citations": cites,
                    "recommended_action": rule.get(
                        "recommended_action", "Revise the policy to match the legal requirement."
                    ),
                    "needs_attorney": rule.get("needs_attorney", False) or bp.get("severity") == "high",
                    "_priority": 0,
                    "_order": idx,
                }
            )
            continue

        m = None
        for p in rule.get("patterns", []):
            m = re.search(p, text, re.I | re.M)
            if m:
                break

        if m:
            pq = plan_quote_for_match(text, m) or anchor_quote(text, detected)
            raw.append(
                {
                    "topic": rule["topic"],
                    "plan_quote": pq,
                    "category": "consistent",
                    "severity": "none",
                    "analysis": limit_words(rule["matched_analysis"], 120),
                    "citations": clean_cites([CITATIONS.get(k) for k in rule.get("citations", [])]),
                    "recommended_action": "No action; maintain the current language and review it when law or operations change.",
                    "needs_attorney": rule.get("needs_attorney", False),
                    "_priority": 1,
                    "_order": idx,
                }
            )
        elif rule.get("core"):
            pq = anchor_quote(text, detected)
            sev = rule.get("missing_severity", "medium")
            raw.append(
                {
                    "topic": rule["topic"],
                    "plan_quote": pq,
                    "category": "gap",
                    "severity": sev,
                    "analysis": limit_words(rule["missing_analysis"], 120),
                    "citations": clean_cites([CITATIONS.get(k) for k in rule.get("citations", [])]),
                    "recommended_action": rule.get(
                        "recommended_action", "Add the missing requirement to the policy."
                    ),
                    "needs_attorney": rule.get("needs_attorney", False),
                    "_priority": 2 if sev == "high" else (3 if sev == "medium" else 4),
                    "_order": idx,
                }
            )

    if not raw:
        if not text.strip():
            raw.append(
                {
                    "topic": "Empty document",
                    "plan_quote": "",
                    "category": "applicability_question",
                    "severity": "low",
                    "analysis": "The document is empty; no policy text was available to review.",
                    "citations": [],
                    "recommended_action": "Provide the policy document for review.",
                    "needs_attorney": False,
                    "_priority": 0,
                    "_order": 0,
                }
            )
        else:
            raw.append(
                {
                    "topic": "Unrecognized policy type",
                    "plan_quote": anchor_quote(text, detected),
                    "category": "applicability_question",
                    "severity": "low",
                    "analysis": "The document does not match one of the eleven maintained policy types, so no type-specific legal requirements were applied. Entity-level rules are still listed.",
                    "citations": clean_cites([CITATIONS["HSC181_GOV"]]),
                    "recommended_action": "Confirm the policy type or provide the relevant policy for a targeted review.",
                    "needs_attorney": False,
                    "_priority": 5,
                    "_order": 0,
                }
            )

    raw.sort(key=lambda x: (x["_priority"], x["_order"]))
    raw = raw[:32]

    findings = []
    for i, r in enumerate(raw, 1):
        fed, tx = split_cites(r["citations"])
        findings.append(
            {
                "id": "F%d" % i,
                "topic": r["topic"],
                "plan_quote": r["plan_quote"],
                "category": r["category"],
                "severity": r["severity"],
                "analysis": r["analysis"],
                "federal_citations": fed,
                "texas_citations": tx,
                "recommended_action": r["recommended_action"],
                "needs_attorney": bool(r["needs_attorney"]),
            }
        )
    return findings


def build_document_summary(text, detected, findings):
    if not text.strip():
        return (
            "The document is empty. No policy text was available, so no type-specific requirement could be checked."
        )
    labels = [POLICY_TYPE_BY_KEY[k]["label"] for k in detected]
    if labels:
        first = "The document matches these maintained policy types: " + "; ".join(labels) + "."
    else:
        first = "The document does not match one of the eleven maintained policy types."
    consistent = sum(1 for f in findings if f["category"] == "consistent")
    gaps = sum(1 for f in findings if f["category"] == "gap")
    conflicts = sum(1 for f in findings if f["category"] == "conflict")
    second = "It contains about %d words and produced %d findings: %d consistent practices, %d gaps, and %d conflicts." % (
        len(text.split()),
        len(findings),
        consistent,
        gaps,
        conflicts,
    )
    third = "Each finding is tied to a verbatim policy quotation and to corpus citations where the corpus supplies them."
    return " ".join([first, second, third])


ENTITY_TYPE_ANALYSIS = (
    "The district is a Texas hospital district, a political subdivision and governmental unit. "
    "It is a HIPAA covered entity when it transmits health information electronically in covered transactions, and Texas Health & Safety Code ch. 181 expressly includes governmental units and health care facilities in its covered-entity definition. "
    "42 CFR Part 2 applies only if the district operates a federally assisted substance use disorder program. "
    "Health & Safety Code ch. 281 applies by its terms only in counties of at least 190,000; the corpus notes it is not applicable to Eastland or Runnels counties, so the county population must be confirmed."
)

NOT_IN_CORPUS = [
    "The full text of 45 CFR 164.404's breach-notification deadline and 45 CFR 164.524's patient-access deadline is not in the retrieved corpus excerpts.",
    "The operative Texas artificial-intelligence provisions in Government Code ch. 2054 are not in the retrieved excerpt.",
    "The district's county population, and therefore whether Health & Safety Code ch. 281 applies, is not in the corpus.",
    "The district's enabling act is not in the retrieved corpus.",
    "The 2025 HIPAA Security NPRM is proposed only; its full text is not in the corpus.",
]


def main():
    if len(sys.argv) != 2:
        sys.stderr.write("Usage: python3 checker.py POLICY.md\n")
        return 2

    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        sys.stderr.write("Cannot read %s: %s\n" % (path, exc))
        return 2

    detected = detect_types(text)
    findings = build_findings(text, detected)
    applicable = build_applicable_rules(detected)
    attorney = build_attorney_review(text, detected)

    output = {
        "document_summary": build_document_summary(text, detected, findings),
        "entity_type_analysis": ENTITY_TYPE_ANALYSIS,
        "applicable_rules": applicable,
        "findings": findings,
        "attorney_review": attorney,
        "not_in_corpus": NOT_IN_CORPUS,
        "disclaimer": DISCLAIMER,
    }

    sys.stdout.write(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
