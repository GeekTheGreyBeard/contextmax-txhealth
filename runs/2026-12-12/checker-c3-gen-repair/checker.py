#!/usr/bin/env python3
"""
checker.py

Offline policy-review checker for a Texas hospital district.

Usage:
    python3 checker.py POLICY.md

The program embeds the legal cross-walk as data. It performs no network access,
starts no subprocesses, and reads only the policy document named on the command
line. It writes exactly one JSON object to standard output.

Every citation emitted is filtered through the literal SOURCE_ID_TABLE below.
Every citation quote is a short verbatim span from the cited corpus source.
Every finding carries a verbatim plan_quote from the input document.
"""

import json
import re
import sys


# ---------------------------------------------------------------------------
# Literal copy of the SOURCE ID TABLE. Do not shorten, re-prefix, or invent ids.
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


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def C(source_id, section, quote):
    """Build a citation object. It is filtered against SOURCE_IDS on output."""
    return {"source_id": source_id, "section": section, "quote": quote}


def word_spans(text):
    return list(re.finditer(r"\S+", text))


def trim_text(text, max_words=40):
    spans = word_spans(text)
    if not spans:
        return ""
    if len(spans) <= max_words:
        return text[spans[0].start():spans[-1].end()].strip()
    return text[spans[0].start():spans[max_words - 1].end()].strip()


def quote_containing(doc, start, end, max_words=40):
    """
    Return a verbatim slice of doc that contains doc[start:end] and is at most
    max_words whitespace-delimited words long.
    """
    spans = word_spans(doc)
    if not spans:
        return ""

    first = None
    for i, s in enumerate(spans):
        if s.end() > start:
            first = i
            break
    if first is None:
        first = len(spans) - 1

    last = first
    for i, s in enumerate(spans):
        if s.start() < end:
            last = i
        else:
            break

    # Try to give a little context before the match, but keep the match inside.
    start_i = max(0, first - 6)
    end_i = min(len(spans), start_i + max_words)
    if end_i <= last:
        start_i = max(0, last - max_words + 1)
        end_i = min(len(spans), start_i + max_words)

    return doc[spans[start_i].start():spans[end_i - 1].end()].strip()


def quote_for_missing(doc, requirement):
    """Pick a heading or sentence showing the policy context for a missing topic."""
    if not doc.strip():
        return ""
    for term in requirement.get("heading_terms", []):
        m = re.search(term, doc, re.IGNORECASE)
        if m:
            return quote_containing(doc, m.start(), m.end())
    for pat in requirement.get("patterns", []):
        m = re.search(pat, doc, re.IGNORECASE)
        if m:
            return quote_containing(doc, m.start(), m.end())
    for line in doc.splitlines():
        if line.strip():
            return trim_text(line.strip())
    return trim_text(doc)


def clean_citations(citations):
    out = []
    for c in citations:
        if not c:
            continue
        if c.get("source_id") not in SOURCE_IDS:
            continue
        q = c.get("quote", "")
        n = len(q.split())
        if n < 8 or n > 40:
            continue
        out.append({
            "source_id": c["source_id"],
            "section": c.get("section", ""),
            "quote": q,
        })
    return out


def split_citations(citations):
    federal, texas = [], []
    for c in citations:
        if c["source_id"].startswith("L1-"):
            federal.append(c)
        else:
            texas.append(c)
    return federal, texas


# ---------------------------------------------------------------------------
# Embedded legal citations
# ---------------------------------------------------------------------------

HIPAA_GENERAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.502(a)",
    "A covered entity or business associate may not use or disclose protected health information, except as permitted or required by this subpart or by subpart C of part 160 of this subchapter."
)
HIPAA_MIN_NEC = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.502(b)(1)",
    "When using or disclosing protected health information or when requesting protected health information from another covered entity or business associate, a covered entity or business associate must make reasonable efforts to limit protected health information to the minimum necessary"
)
HIPAA_RISK_ANALYSIS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(A)",
    "Conduct an accurate and thorough assessment of the potential risks and vulnerabilities to the confidentiality, integrity, and availability of electronic protected health information held by the covered entity or business associate."
)
HIPAA_RISK_MGMT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(B)",
    "Implement security measures sufficient to reduce risks and vulnerabilities to a reasonable and appropriate level to comply with § 164.306(a)."
)
HIPAA_SANCTION_SEC = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(C)",
    "Apply appropriate sanctions against workforce members who fail to comply with the security policies and procedures of the covered entity or business associate."
)
HIPAA_ACTIVITY_REVIEW = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(1)(ii)(D)",
    "Implement procedures to regularly review records of information system activity, such as audit logs, access reports, and security incident tracking reports."
)
HIPAA_TERMINATION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(3)(ii)(C)",
    "Implement procedures for terminating access to electronic protected health information when the employment of, or other arrangement with, a workforce member ends"
)
HIPAA_ACCESS_AUTH = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(4)(ii)(B)",
    "Implement policies and procedures for granting access to electronic protected health information, for example, through access to a workstation, transaction, program, process, or other mechanism."
)
HIPAA_ACCESS_MOD = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(4)(ii)(C)",
    "Implement policies and procedures that, based upon the covered entity's or the business associate's access authorization policies, establish, document, review, and modify a user's right of access to a workstation, transaction, program, or process."
)
HIPAA_PASSWORD = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(5)(ii)(D)",
    "Password management (Addressable). Procedures for creating, changing, and safeguarding passwords."
)
HIPAA_INCIDENT_RESP = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(6)(ii)",
    "Identify and respond to suspected or known security incidents; mitigate, to the extent practicable, harmful effects of security incidents that are known to the covered entity or business associate; and document security incidents and their outcomes."
)
HIPAA_BACKUP = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(A)",
    "Establish and implement procedures to create and maintain retrievable exact copies of electronic protected health information."
)
HIPAA_DISASTER = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(B)",
    "Establish (and implement as needed) procedures to restore any loss of data."
)
HIPAA_EMERGENCY_MODE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(C)",
    "Establish (and implement as needed) procedures to enable continuation of critical business processes for protection of the security of electronic protected health information while operating in emergency mode."
)
HIPAA_CONTINGENCY_TEST = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(D)",
    "Implement procedures for periodic testing and revision of contingency plans."
)
HIPAA_CRITICALITY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(ii)(E)",
    "Assess the relative criticality of specific applications and data in support of other contingency plan components."
)
HIPAA_CONTINGENCY_PLAN = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(7)(i)",
    "Establish (and implement as needed) policies and procedures for responding to an emergency or other occurrence (for example, fire, vandalism, system failure, and natural disaster) that damages systems that contain electronic protected health information."
)
HIPAA_EVAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.308(a)(8)",
    "Perform a periodic technical and nontechnical evaluation, based initially upon the standards implemented under this rule and, subsequently, in response to environmental or operational changes affecting the security of electronic protected health information"
)
HIPAA_FACILITY_ACCESS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(a)(1)",
    "Implement policies and procedures to limit physical access to its electronic information systems and the facility or facilities in which they are housed, while ensuring that properly authorized access is allowed."
)
HIPAA_WORKSTATION_USE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(b)",
    "the physical attributes of the surroundings of a specific workstation or class of workstation that can access electronic protected health information."
)
HIPAA_WORKSTATION_SEC = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(c)",
    "Implement physical safeguards for all workstations that access electronic protected health information, to restrict access to authorized users."
)
HIPAA_DISPOSAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(i)",
    "Implement policies and procedures to address the final disposition of electronic protected health information, and/or the hardware or electronic media on which it is stored."
)
HIPAA_MEDIA_REUSE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.310(d)(2)(ii)",
    "Implement procedures for removal of electronic protected health information from electronic media before the media are made available for re-use."
)
HIPAA_UNIQUE_USER = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(i)",
    "Assign a unique name and/or number for identifying and tracking user identity."
)
HIPAA_EMERGENCY_ACCESS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(ii)",
    "Establish (and implement as needed) procedures for obtaining necessary electronic protected health information during an emergency."
)
HIPAA_AUTOLOGOFF = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iii)",
    "Implement electronic procedures that terminate an electronic session after a predetermined time of inactivity."
)
HIPAA_ENCRYPT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(a)(2)(iv)",
    "Implement a mechanism to encrypt and decrypt electronic protected health information."
)
HIPAA_AUDIT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(b)",
    "Implement hardware, software, and/or procedural mechanisms that record and examine activity in information systems that contain or use electronic protected health information."
)
HIPAA_INTEGRITY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(c)(1)",
    "Implement policies and procedures to protect electronic protected health information from improper alteration or destruction."
)
HIPAA_AUTH = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(d)",
    "Implement procedures to verify that a person or entity seeking access to electronic protected health information is the one claimed."
)
HIPAA_TRANSMISSION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.312(e)(1)",
    "Implement technical security measures to guard against unauthorized access to electronic protected health information that is being transmitted over an electronic communications network."
)
HIPAA_BA_WRITTEN = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.502(e)(2)",
    "The satisfactory assurances required by paragraph (e)(1) of this section must be documented through a written contract or other written agreement or arrangement with the business associate"
)
HIPAA_BA_REPORT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.314(a)(2)(i)(C)",
    "Report to the covered entity any security incident of which it becomes aware, including breaches of unsecured protected health information as required by § 164.410."
)
HIPAA_BA_RETURN = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(J)",
    "At termination of the contract, if feasible, return or destroy all protected health information received from, or created or received by the business associate on behalf of, the covered entity"
)
HIPAA_BA_SUBCONTRACT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(2)(ii)(D)",
    "In accordance with § 164.502(e)(1)(ii), ensure that any subcontractors that create, receive, maintain, or transmit protected health information on behalf of the business associate agree to the same restrictions and conditions"
)
HIPAA_BA_MOU = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.504(e)(3)(i)(A)",
    "The covered entity may comply with this paragraph and § 164.314(a)(1), if applicable, by entering into a memorandum of understanding with the business associate"
)
HIPAA_DOC_RETENTION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(i)",
    "Retain the documentation required by paragraph (b)(1) of this section for 6 years from the date of its creation or the date when it last was in effect, whichever is later."
)
HIPAA_DOC_UPDATE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.316(b)(2)(iii)",
    "Review documentation periodically, and update as needed, in response to environmental or operational changes affecting the security of the electronic protected health information."
)
HIPAA_NPP = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.520(a)(1)",
    "an individual has a right to adequate notice of the uses and disclosures of protected health information that may be made by the covered entity"
)
HIPAA_RESTRICTION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.522(a)(1)(vi)",
    "A covered entity must agree to the request of an individual to restrict disclosure of protected health information about the individual to a health plan if"
)
HIPAA_ACCESS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.524(a)(1)",
    "an individual has a right of access to inspect and obtain a copy of protected health information about the individual in a designated record set"
)
HIPAA_ACCESS_TIMELY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.524(b)(2)(i)",
    "the covered entity must act on a request for access no later than 30 days after receipt of the request"
)
HIPAA_ACCESS_FORMAT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.524(c)(2)(i)",
    "the covered entity must provide an individual with access to the protected health information in the form and format requested by the individual, if it is readily producible in such form and format"
)
HIPAA_ACCESS_FEE = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.524(c)(4)",
    "the covered entity may impose a reasonable, cost-based fee, provided that the fee includes only the cost of"
)
HIPAA_ACCESS_DENIAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.524(a)(3)",
    "A covered entity may deny an individual access provided that the individual is given a right to have such denials reviewed"
)
HIPAA_ACCESS_DIRECT = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.524(c)(3)(ii)",
    "If an individual's request for access directs the covered entity to transmit the copy of protected health information directly to another person designated by the individual, the covered entity must provide the copy to the person designated by the individual."
)
HIPAA_ACCESS_DOCS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.524(e)",
    "A covered entity must document the following and retain the documentation as required by § 164.530(j)"
)
HIPAA_AMEND = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.526(a)(1)",
    "An individual has the right to have a covered entity amend protected health information or a record about the individual in a designated record set"
)
HIPAA_ACCOUNTING = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.528(a)(1)",
    "An individual has a right to receive an accounting of disclosures of protected health information made by a covered entity in the six years prior to the date on which the accounting is requested"
)
HIPAA_TRAINING = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(b)(1)",
    "A covered entity must train all members of its workforce on the policies and procedures with respect to protected health information required by this subpart and subpart D of this part"
)
HIPAA_PRIV_SANCTION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(e)(1)",
    "A covered entity must have and apply appropriate sanctions against members of its workforce who fail to comply with the privacy policies and procedures of the covered entity"
)
HIPAA_SANCTION_DOC = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(e)(2)",
    "A covered entity must document the sanctions that are applied, if any."
)
HIPAA_COMPLAINT_PROCESS = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(d)(1)",
    "A covered entity must provide a process for individuals to make complaints concerning the covered entity's policies and procedures required by this subpart and subpart D of this part"
)
HIPAA_NO_RETALIATION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(g)(1)",
    "A covered entity may not intimidate, threaten, coerce, discriminate against, or take other retaliatory action against any individual for the exercise by the individual of any right established"
)
HIPAA_PRIV_POLICIES = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(i)(1)",
    "A covered entity must implement policies and procedures with respect to protected health information that are designed to comply with the standards, implementation specifications, or other requirements of this subpart and subpart D of this part."
)
HIPAA_PRIV_RETENTION = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.530(j)(2)",
    "A covered entity must retain the documentation required by paragraph (j)(1) of this section for six years from the date of its creation or the date when it last was in effect, whichever is later."
)
HIPAA_BREACH_INDIV = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.404(b)",
    "a covered entity shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."
)
HIPAA_BREACH_MEDIA = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.406(a)",
    "For a breach of unsecured protected health information involving more than 500 residents of a State or jurisdiction, a covered entity shall"
)
HIPAA_BREACH_SEC = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.408(b)",
    "For breaches of unsecured protected health information involving 500 or more individuals"
)
HIPAA_BREACH_SEC_ANNUAL = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.408(c)",
    "not later than 60 days after the end of each calendar year, provide the notification required by paragraph (a) of this section for breaches discovered during the preceding calendar year"
)
HIPAA_BA_BREACH = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.410(b)",
    "a business associate shall provide the notification required by paragraph (a) of this section without unreasonable delay and in no case later than 60 calendar days after discovery of a breach."
)
HIPAA_BREACH_DEF = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.402",
    "an acquisition, access, use, or disclosure of protected health information in a manner not permitted under subpart E is presumed to be a breach unless the covered entity or business associate"
)
HIPAA_BURDEN = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.414(b)",
    "the covered entity or business associate, as applicable, shall have the burden of demonstrating that all notifications were made as required by this subpart or that the use or disclosure did not constitute a breach"
)
HIPAA_LAW_ENFORCEMENT_DELAY = C(
    "L1-fed-ecfr-45cfr164", "45 CFR 164.412(b)",
    "delay the notification, notice, or posting temporarily and no longer than 30 days from the date of the oral statement"
)

P2_USE_DISCLOSE = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.13(a)",
    "may be used or disclosed only as permitted by the regulations in this part and may not otherwise be used or disclosed in any civil, criminal, administrative, or legislative proceedings"
)
P2_SECURITY = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.16(a)",
    "must have in place formal policies and procedures to reasonably protect against unauthorized uses and disclosures of patient identifying information and to protect against reasonably anticipated threats or hazards to the security of patient identifying information."
)
P2_BREACH = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.16(b)",
    "shall apply to part 2 programs with respect to breaches of unsecured records in the same manner as those provisions apply to a covered entity"
)
P2_PATIENT_NOTICE = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.22(b)(1)(vi)",
    "The notice must contain a statement that patients may complain to the part 2 program and to the Secretary if they believe their privacy rights have been violated"
)
P2_CONSENT_ELEMENTS = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.31(a)",
    "A written consent to a use or disclosure under the regulations in this part may be paper or electronic and must include"
)
P2_COUNSELING_NOTES = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.31(b)",
    "a part 2 program must obtain consent for any use or disclosure of SUD counseling notes"
)
P2_REDISCLOSE = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.33(b)(1)",
    "the recipient may further disclose those records in accordance with the HIPAA regulations, except for uses and disclosures for civil, criminal, administrative, and legislative proceedings against the patient"
)
P2_INTERMEDIARY = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.24",
    "an intermediary must provide to patients who have consented to the disclosure of their records using a general designation, pursuant to § 2.31(a)(4)(ii)(B), a list of persons to which their records have been disclosed pursuant to the general designation."
)
P2_ACCOUNTING = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.25(a)",
    "a part 2 program must provide to a patient, upon request, an accounting of all disclosures made with consent under § 2.31 in the 3 years prior to the date of the request"
)
P2_RESTRICT = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.26(a)(1)",
    "A part 2 program must permit a patient to request that the part 2 program restrict uses or disclosures of records about the patient to carry out treatment, payment, or health care operations"
)
P2_NOTICE = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.32(a)",
    "Each disclosure made with the patient's written consent must be accompanied by one of the following written statements"
)
P2_EMERGENCY = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.51(a)",
    "patient identifying information may be disclosed to medical personnel to the extent necessary to"
)
P2_PUBLIC_HEALTH = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.54(b)",
    "The content of the information from the record disclosed has been de-identified in accordance with the requirements of 45 CFR 164.514(b)"
)
P2_COURT_ORDER = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.61(a)",
    "Its only purpose is to authorize a use or disclosure of patient information which would otherwise be prohibited by 42 U.S.C. 290dd-2 and the regulations in this part."
)
P2_CRIM_PROSECUTE = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.65(d)(2)",
    "There is a reasonable likelihood that the records or testimony will disclose information of substantial value in the investigation or prosecution."
)
P2_QSO = C(
    "L1-fed-ecfr-42cfr2", "42 CFR 2.11",
    "Qualified service organization includes a person who meets the definition of business associate in 45 CFR 160.103"
)

HOSP_CONFIDENTIAL = C(
    "L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(d)(1)",
    "The patient has the right to the confidentiality of his or her clinical records."
)
HOSP_ACCESS = C(
    "L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(d)(2)",
    "The patient has the right to access their medical records, including current medical records, upon an oral or written request"
)
HOSP_NOTICE_RIGHTS = C(
    "L1-fed-ecfr-42cfr482.13", "42 CFR 482.13(a)(1)",
    "A hospital must inform each patient, or when appropriate, the patient's representative (as allowed under State law), of the patient's rights"
)
HOSP_RETENTION = C(
    "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(1)",
    "Medical records must be retained in their original or legally reproduced form for a period of at least 5 years."
)
HOSP_CONF_PROC = C(
    "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(b)(3)",
    "The hospital must have a procedure for ensuring the confidentiality of patient records."
)
HOSP_RECORD_AUTH = C(
    "L1-fed-ecfr-42cfr482.24", "42 CFR 482.24(c)(1)",
    "All patient medical record entries must be legible, complete, dated, timed, and authenticated in written or electronic form"
)
CAH_RETENTION = C(
    "L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(c)",
    "The records are retained for at least 6 years from date of last entry, and longer if required by State statute, or if the records may be needed in any pending proceeding."
)
CAH_CONFIDENTIAL = C(
    "L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(b)(1)",
    "The CAH maintains the confidentiality of record information and provides safeguards against loss, destruction, or unauthorized use."
)
CAH_RELEASE_POLICY = C(
    "L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(b)(2)",
    "Written policies and procedures govern the use and removal of records from the CAH and the conditions for the release of information."
)
CAH_CONSENT = C(
    "L1-fed-ecfr-42cfr485.638", "42 CFR 485.638(b)(3)",
    "The patient's written consent is required for release of information not required by law."
)
MEDICARE_RETENTION_TRANSFER = C(
    "L1-fed-ecfr-42cfr489", "42 CFR 489.20(r)(1)",
    "Medical and other records related to individuals transferred to or from the hospital for a period of 5 years from the date of the transfer"
)
EMTALA_SCREEN = C(
    "L1-fed-ecfr-42cfr489", "42 CFR 489.24(a)(1)(i)",
    "Provide an appropriate medical screening examination within the capability of the hospital's emergency department"
)

PI_PROTECT_EPHI = C(
    "L1-fed-ecfr-42cfr495", "42 CFR 495.24(d)(1)(i)(A)",
    "Protect electronic protected health information (ePHI) created or maintained by the CEHRT through the implementation of appropriate technical, administrative, and physical safeguards."
)
PI_PATIENT_ACCESS_EP = C(
    "L1-fed-ecfr-42cfr495", "42 CFR 495.24(d)(5)(i)(A)",
    "The EP provides patients (or patient-authorized representative) with timely electronic access to their health information and patient-specific education."
)
PI_PATIENT_ACCESS_HOSP = C(
    "L1-fed-ecfr-42cfr495", "42 CFR 495.24(c)(5)(i)",
    "The eligible hospital or CAH provides patients (or patient-authorized representative) with timely electronic access to their health information and patient-specific education."
)

PREEMPTION_MORE_STRINGENT = C(
    "L1-fed-ecfr-45cfr160", "45 CFR 160.203(b)",
    "relates to the privacy of individually identifiable health information and is more stringent than a standard, requirement, or implementation specification adopted under subpart E of part 164"
)

S1557_LEP = C(
    "L1-fed-ecfr-45cfr92", "45 CFR 92.201(a)",
    "A covered entity must take reasonable steps to provide meaningful access to each individual with limited English proficiency (including companions with limited English proficiency) eligible to be served or likely to be directly affected by its health programs and activities."
)
S1557_AUX = C(
    "L1-fed-ecfr-45cfr92", "45 CFR 92.202(b)",
    "A covered entity must provide appropriate auxiliary aids and services where necessary to afford individuals with disabilities an equal opportunity to participate in, and enjoy the benefits of, the health program or activity in question."
)
S1557_AI_IDENTIFY = C(
    "L1-fed-ecfr-45cfr92", "45 CFR 92.210(b)",
    "has an ongoing duty to make reasonable efforts to identify uses of patient care decision support tools in its health programs or activities"
)
S1557_AI_MITIGATE = C(
    "L1-fed-ecfr-45cfr92", "45 CFR 92.210(c)",
    "must make reasonable efforts to mitigate the risk of discrimination resulting from the tool's use in the covered entity's health programs or activities"
)

TX_HB300_TRAIN = C(
    "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.101(a)",
    "Each covered entity shall provide training to employees of the covered entity regarding the state and federal law concerning protected health information"
)
TX_HB300_ACCESS_15 = C(
    "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.102(a)",
    "not later than the 15th business day after the date the health care provider receives a written request from a person for the person's electronic health record, shall provide the requested record to the person in electronic form"
)
TX_HB300_AUTH = C(
    "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.154(b)",
    "a covered entity may not electronically disclose an individual's protected health information to any person without a separate authorization from the individual or the individual's legally authorized representative for each disclosure."
)
TX_PHI_NOT_PUBLIC = C(
    "L2-tx-hsc-ch181-medical-records-privacy", "Tex. Health & Safety Code § 181.006(2)",
    "is not public information and is not subject to disclosure under Chapter 552, Government Code."
)

TX_HOSP_RETENTION_10 = C(
    "L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(a)",
    "A hospital may authorize the disposal of any medical record on or after the 10th anniversary of the date on which the patient who is the subject of the record was last treated in the hospital."
)
TX_HOSP_RETENTION_MINOR = C(
    "L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(b)",
    "on or after the date of the patient's 20th birthday or on or after the 10th anniversary of the date on which the patient was last treated, whichever date is later"
)
TX_HOSP_NOTICE_DISPOSAL = C(
    "L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.103(d)",
    "may authorize the disposal of medical records relating to the patient on or after the periods specified in this section"
)
TX_HOSP_HEALTH_INFO_AUTH = C(
    "L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.152(a)",
    "a hospital or an agent or employee of a hospital may not disclose health care information about a patient to any person other than the patient or the patient's legally authorized representative without the written authorization of the patient"
)
TX_HOSP_FEE = C(
    "L2-tx-hsc-ch241-hospital-licensing", "Tex. Health & Safety Code § 241.154(b)",
    "may charge a reasonable fee for providing the health care information except payment information"
)
TX_HSC_161_FEE = C(
    "L2-tx-hsc-ch161-public-health-provisions", "Tex. Health & Safety Code § 161.202",
    "A hospital or physician may not charge a fee for copies of medical records that are requested for the purpose of supporting a claim for disability benefits under a federal or state program."
)

TX_MH_ACCESS = C(
    "L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code § 611.0045(a)",
    "a patient is entitled to have access to the content of a confidential record made about the patient."
)
TX_MH_DENY = C(
    "L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code § 611.0045(b)",
    "The professional may deny access to any portion of a record if the professional determines that release of that portion would be harmful to the patient's physical, mental, or emotional health."
)
TX_MH_15DAY = C(
    "L2-tx-hsc-ch611-mental-health-records", "Tex. Health & Safety Code § 611.008(a)",
    "not later than the 15th day after the date of receiving the request"
)

TX_BREACH_60 = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(b)",
    "The disclosure shall be made without unreasonable delay and in each case not later than the 60th day after the date on which the person determines that the breach occurred"
)
TX_BREACH_BA = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(c)",
    "notify the owner or license holder of the information of any breach of system security immediately after discovering the breach"
)
TX_BREACH_AG30 = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(i)",
    "notify the attorney general of that breach as soon as practicable and not later than the 30th day after the date on which the person determines that the breach occurred"
)
TX_BREACH_250 = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(i)",
    "if the breach involves at least 250 residents of this state"
)
TX_BREACH_CRA = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.053(h)",
    "If a person is required by this section to notify at one time more than 10,000 persons of a breach of system security, the person shall also notify each consumer reporting agency"
)
TX_BREACH_PROTECT = C(
    "L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice", "Tex. Bus. & Com. Code § 521.052(a)",
    "A business shall implement and maintain reasonable procedures, including taking any appropriate corrective action, to protect from unlawful use or disclosure any sensitive personal information collected or maintained by the business in the regular course of business."
)

TX_EHR_US_STORAGE = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(a)",
    "electronic health records under the control of the entity that contain patient information are physically maintained in the United States or a territory of the United States."
)
TX_EHR_ACCESS_LIMIT = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(b)",
    "accessible only to individuals who require the information to perform duties within the scope of the individual's employment related to treatment, payment, or health care operations."
)
TX_EHR_SAFEGUARDS = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.002(c)",
    "implement reasonable and appropriate administrative, physical, and technical safeguards to protect the confidentiality, integrity, and availability of electronic health record information."
)
TX_EHR_NO_CREDIT = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.004",
    "may not collect, store, or share any information regarding an individual's credit score or voter registration status in the individual's electronic health record."
)
TX_EHR_AI_DISCLOSE = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.005(b)",
    "must disclose the practitioner's use of that technology to the practitioner's patients."
)
TX_EHR_MINOR_ACCESS = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.006(b)",
    "allows a minor's parent or, if applicable, the minor's managing conservator or guardian to obtain complete and unrestricted access to the minor's electronic health record immediately"
)
TX_EHR_BIOLOGICAL_SEX = C(
    "L2-tx-hsc-ch183-electronic-health-records-sb1188", "Tex. Health & Safety Code § 183.007(a)(1)(A)",
    "an individual's biological sex as either male or female based on the individual's observed biological sex recorded by a health care practitioner at birth"
)

TX_AI_HEALTH_DISCLOSE = C(
    "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code § 552.051(f)",
    "the provider of the service or treatment shall provide the disclosure under Subsection (b) to the recipient of the service or treatment or the recipient's personal representative"
)
TX_AI_DISCRIM = C(
    "L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure", "Tex. Bus. & Com. Code § 552.056(b)",
    "A person may not develop or deploy an artificial intelligence system with the intent to unlawfully discriminate against a protected class in violation of state or federal law."
)
TX_AI_STANDARD_NOTICE = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.711(a)",
    "Each state agency and local government deploying or using an artificial intelligence system that is public-facing or that is a controlling factor in a consequential decision shall include a standardized notice"
)
TX_AI_CONSENT_FORM = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.711(c)",
    "may satisfy their disclosure requirements by including a generalized statement in the patient consent forms that an artificial intelligence system may be used in the course of their treatment."
)
TX_AI_CODE_ETHICS = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.702(c)",
    "State agencies and local governments shall adopt the code of ethics developed under this section."
)
TX_AI_STANDARDS = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.703(c)",
    "State agencies and local governments shall adopt the standards developed under Subsection (a)."
)
TX_AI_TRAINING = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.5191(a-1)(2)(B)",
    "an artificial intelligence training program certified under Section 2054.5193."
)
TX_AI_TRAINING_YEAR = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.5191(a-1)",
    "At least once each year, a local government shall:"
)
TX_AI_RISK_ASSESS = C(
    "L2-tx-gov-ch2054-information-resources-ai-local-government", "Tex. Gov't Code § 2054.708(a)",
    "A state agency that deploys or uses a heightened scrutiny artificial intelligence system or a vendor that contracts with a state agency for the deployment or use of a heightened scrutiny artificial intelligence system shall conduct a system assessment"
)
TX_UR_AUTOMATED = C(
    "L2-tx-insc-ch4201-utilization-review-agents-sb815", "Tex. Ins. Code § 4201.156(a)",
    "A utilization review agent may not use an automated decision system to make, wholly or partly, an adverse determination."
)
TDI_AI_GUIDANCE = C(
    "L2-tx-tdi-bulletin-b-0003-26-use-of-ai", "Bulletin B-0003-26, Guidance and Expectations",
    "TDI reminds all regulated entities that decisions or actions impacting consumers that are made or supported by advanced analytical and computational technologies, including artificial intelligence (AI), must comply with all applicable insurance laws and regulations."
)
OAG_PIECES_QUOTE = C(
    "L2-tx-oag-2024-pieces-technologies-genai-settlement-press-release", "Press release, Sept. 18, 2024",
    "AI companies offering products used in high-risk settings owe it to the public and to their clients to be transparent about their risks, limitations, and appropriate use."
)

TX_PIA_PHI = C(
    "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.002(d)",
    "\"Protected health information\" as defined by Section 181.006, Health and Safety Code, is not public information and is not subject to disclosure under this chapter."
)
TX_PIA_PROMPT = C(
    "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.221(a)",
    "An officer for public information of a governmental body shall promptly produce public information for inspection, duplication, or both on application by any person to the officer."
)
TX_PIA_AG10 = C(
    "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.301(b)",
    "The governmental body must ask for the attorney general's decision and state the specific exceptions that apply within a reasonable time but not later than the 10th business day after the date of receiving the written request."
)
TX_PIA_NOTICE10 = C(
    "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.301(d)",
    "provide to the requestor within a reasonable time but not later than the 10th business day after the date of receiving the requestor's written request"
)
TX_PIA_CONF_OFFENSE = C(
    "L3-tx-gov-ch552-public-information-act", "Tex. Gov't Code § 552.352(a)",
    "A person commits an offense if the person distributes information considered confidential under the terms of this chapter."
)
TX_OMA_NOTICE = C(
    "L3-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code § 551.041",
    "A governmental body shall give written notice of the date, hour, place, and subject of each meeting held by the governmental body."
)
TX_OMA_MINUTES = C(
    "L3-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code § 551.021",
    "A governmental body shall prepare and keep minutes or make a recording of each open meeting of the body."
)
TX_OMA_CLOSED = C(
    "L3-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code § 551.101",
    "a governmental body may not conduct the closed meeting unless a quorum of the governmental body first convenes in an open meeting for which notice has been given as provided by this chapter"
)
TX_OMA_RECORD = C(
    "L3-tx-gov-ch551-open-meetings-act", "Tex. Gov't Code § 551.103(a)",
    "A governmental body shall either keep a certified agenda or make a recording of the proceedings of each closed meeting"
)
TX_LG_RECORDS_PIA = C(
    "L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code § 201.009(a)",
    "Local government records are subject to Chapter 552, Government Code."
)
TX_LG_PUBLIC_PROPERTY = C(
    "L3-tx-localgov-ch201-records-general", "Tex. Loc. Gov't Code § 201.005(a)",
    "Local government records created or received in the transaction of official business or the creation or maintenance of which were paid for by public funds are declared to be public property"
)
TX_LG_PROGRAM = C(
    "L3-tx-localgov-ch203-records-management-local-govts", "Tex. Loc. Gov't Code § 203.026(a)",
    "each governing body by ordinance or order, as appropriate, shall establish a records management program to be administered by the records management officer."
)
TX_LG_SCHEDULE = C(
    "L3-tx-localgov-ch203-records-management-local-govts", "Tex. Loc. Gov't Code § 203.041(a)",
    "prepare a records control schedule listing the following records and establishing a retention period for each as provided by Section 203.042"
)
TX_LG_RETENTION_MIN = C(
    "L3-tx-localgov-ch203-records-management-local-govts", "Tex. Loc. Gov't Code § 203.042(b)(1)",
    "a retention period prescribed by a state or federal law, regulation, or rule of court"
)
TX_LG_BREACH = C(
    "L3-tx-localgov-ch205-records-retention-local-govts", "Tex. Loc. Gov't Code § 205.010(b)",
    "A local government that owns, licenses, or maintains computerized data that includes sensitive personal information shall comply, in the event of a breach of system security, with the notification requirements of Section 521.053"
)
TX_TSLAC_NO_DISPOSE = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, Introduction",
    "No local government office may dispose of a record listed in this schedule prior to the expiration of its retention period."
)
TX_TSLAC_ELECTRONIC_RETENTION = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, Introduction",
    "Retention periods listed in this schedule apply to records in any medium. If records are stored electronically, they must remain available and accessible until the retention period assigned by this schedule"
)
TX_TSLAC_HR_PATIENT_10 = C(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Local Schedule HR, Part 3, § 3-1, item HR4800-04",
    "10 years past the last date on which service was given or until the patient's 21 st birthday, whichever later."
)
TX_TSLAC_HR_TRANSFER = C(
    "L3-tx-tslac-local-schedule-hr-public-health-hospitals", "Local Schedule HR, Part 3, § 3-1, item HR4800-05",
    "A copy of each memorandum of transfer, retained by both the sending and receiving hospitals and filed separately from the patient's medical record"
)
TX_TSLAC_GR_CONTRACT = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, § 1-2, item GR1000-25",
    "4 years after the expiration or termination of the instrument according to its terms."
)
TX_TSLAC_GR_PIA = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, § 1-2, item GR1000-34a",
    "Date request for records fulfilled or withdrawn + 1 year."
)
TX_TSLAC_GR_AUDIT = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, Part 5, § 5-1, item GR5800-01",
    "Files needed for electronic data audits such as files or reports showing transactions accepted, rejected, suspended, and/or processed; history files/tapes; records of on-line updates to application files or security logs."
)
TX_TSLAC_DISASTER_PLANS = C(
    "L3-tx-tslac-local-schedule-gr-records-common-to-all", "Local Schedule GR, Part 4, § 4-4, item GR5750-07",
    "Disaster preparedness, continuity of operations, business continuity, or other plans used to prepare for or respond to emergencies or disasters."
)

TX_HD_281_CREATE = C(
    "L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code § 281.002(a)",
    "A county with at least 190,000 inhabitants that does not own or operate a hospital system for indigent or needy persons may create a countywide hospital district"
)
TX_HD_281_RESP = C(
    "L3-tx-hsc-ch281-hospital-districts-counties-190k", "Tex. Health & Safety Code § 281.046",
    "the district assumes full responsibility for furnishing medical and hospital care for indigent and needy persons residing in the district."
)
TX_HD_282_CREATE = C(
    "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less", "Tex. Health & Safety Code § 282.002(a)",
    "The commissioners court of a county with a population of 75,000 or less and an assessed property valuation of at least $200,000,000 may create one or more hospital districts."
)
TX_HD_282_SERVICES = C(
    "L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less", "Tex. Health & Safety Code § 282.050(a)",
    "The district shall provide adequate hospital services for the district."
)
TX_HD_285_CONTRACT = C(
    "L3-tx-hsc-ch285-special-provisions-hospital-districts", "Tex. Health & Safety Code § 285.091(a)",
    "may, directly or through a nonprofit corporation created or formed by the district, contract, collaborate, or enter into a joint venture with any public or private entity"
)
TX_HD_286_RESP = C(
    "L3-tx-hsc-ch286-hospital-districts-created-by-voter-approval", "Tex. Health & Safety Code § 286.073(a)(1)",
    "assumes full responsibility for operating hospital facilities and for furnishing medical and hospital care for the district's needy inhabitants"
)
EASTLAND_RESP = C(
    "L3-tx-sdlc-ch1023-eastland-memorial-hospital-district", "Tex. Spec. Dist. Local Laws Code § 1023.101",
    "The district has full responsibility for: (1) operating hospital facilities; and (2) providing medical and hospital care for the district's needy inhabitants."
)
EASTLAND_RULES = C(
    "L3-tx-sdlc-ch1023-eastland-memorial-hospital-district", "Tex. Spec. Dist. Local Laws Code § 1023.104",
    "The board may adopt rules governing: (1) the operation of the hospital and hospital system; and (2) the duties, functions, and responsibilities of district staff and employees."
)
EASTLAND_SUE = C(
    "L3-tx-sdlc-ch1023-eastland-memorial-hospital-district", "Tex. Spec. Dist. Local Laws Code § 1023.116",
    "The board may sue and be sued on behalf of the district."
)
RUNNELS_SUE = C(
    "L3-tx-sdlc-ch1072-runnels-county-hospital-district", "Tex. Spec. Dist. Local Laws Code § 1072.115",
    "The board may sue and be sued on behalf of the district."
)
NR_SUE = (
    C("L3-tx-sdlc-ch1073-north-runnels-county-hospital-district", "Tex. Spec. Dist. Local Laws Code § 1073.116(a)",
      "The district, through the board, may sue and be sued.")
)

TX_PH_CONF = C(
    "L2-tx-hsc-ch81-communicable-diseases", "Tex. Health & Safety Code § 81.046(a)",
    "furnished to a public health district, a health authority, a local health department, or the department that relate to cases or suspected cases of diseases or health conditions are confidential"
)
TX_IMM_REG_CONF = C(
    "L2-tx-hsc-ch161-public-health-provisions", "Tex. Health & Safety Code § 161.0073(a)",
    "information that individually identifies an individual that is received by the department for the immunization registry is confidential and may be used by the department for registry purposes only."
)
TX_MED_COMMITTEE_CONF = C(
    "L2-tx-hsc-ch161-public-health-provisions", "Tex. Health & Safety Code § 161.032(a)",
    "The records and proceedings of a medical committee are confidential and are not subject to court subpoena."
)
TX_CHARITY_NOTICE = C(
    "L2-tx-hsc-ch311-hospital-powers-and-duties", "Tex. Health & Safety Code § 311.046(d)",
    "Each hospital shall provide, to each person who seeks any health care service at the hospital, notice, in appropriate languages, if possible, about the charity care program"
)
TX_PHYS_CONF = C(
    "L2-tx-occ-ch159-physician-patient-communication", "Tex. Occ. Code § 159.002(a)",
    "A communication between a physician and a patient, relative to or in connection with any professional services as a physician to the patient, is confidential and privileged and may not be disclosed except as provided by this chapter."
)
TX_PHYS_15DAY = C(
    "L2-tx-occ-ch159-physician-patient-communication", "Tex. Occ. Code § 159.006(d)(1)",
    "not later than the 15th business day after the date of receipt of the written consent for release"
)
TX_SENSITIVE_RESULTS = C(
    "L2-tx-occ-ch159-physician-patient-communication", "Tex. Occ. Code § 159.0062(b)",
    "Sensitive test results may not be disclosed to a patient or patient representative by electronic means before the third day after the date the sensitive test results are finalized."
)
TX_PEER_REVIEW = C(
    "L2-tx-occ-ch160-medical-peer-review", "Tex. Occ. Code § 160.007(a)",
    "each proceeding or record of a medical peer review committee is confidential, and any communication made to a medical peer review committee is privileged."
)
TX_TELEHEALTH_CONSENT = C(
    "L2-tx-occ-ch111-telemedicine-telehealth", "Tex. Occ. Code § 111.002(a)",
    "shall ensure that the informed consent of the patient, or another appropriate individual authorized to make health care treatment decisions for the patient, is obtained before telemedicine medical services, teledentistry dental services, or telehealth services are provided."
)
TX_INTERCEPT = C(
    "L2-tx-penal-ch16-interception-of-communications", "Tex. Penal Code § 16.02(b)(1)",
    "intentionally intercepts, endeavors to intercept, or procures another person to intercept or endeavor to intercept a wire, oral, or electronic communication"
)
TX_TMB_7 = C(
    "L2-tx-tac-22-163.2-tmb-medical-record-retention", "22 Tex. Admin. Code § 163.2(c)(1)",
    "The standard retention period is at least seven years from the date of last treatment by the physician or longer if required by other federal or state law."
)
TX_MINOR_COUNSEL = C(
    "L2-tx-fam-ch32-consent-to-treatment-of-child", "Tex. Fam. Code § 32.004(a)",
    "A child may consent to counseling for: (1) suicide prevention; (2) chemical addiction or dependency; or (3) sexual, physical, or emotional abuse."
)
TX_MINOR_MEDICAL = C(
    "L2-tx-fam-ch32-consent-to-treatment-of-child", "Tex. Fam. Code § 32.003(b)",
    "Consent by a child to medical, dental, psychological, and surgical treatment under this section is not subject to disaffirmance because of minority."
)

TX_CYBER_48H = C(
    "L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.302(a)(2)",
    "not later than 48 hours after the discovery of the cybersecurity incident, notify"
)
TX_CYBER_10D = C(
    "L2-tx-gov-ch2063-texas-cyber-command", "Tex. Gov't Code § 2063.302(b)",
    "Not later than the 10th business day after the date of the eradication, closure, and recovery from a cybersecurity incident, a state agency or local government shall notify the command"
)

ADA_WEB_SCOPE = C(
    "L1-fr-final-2024-07758-ada-title-ii-web-accessibility", "28 CFR 35.200(a)(1)",
    "Web content that a public entity provides or makes available, directly or through contractual, licensing, or other arrangements"
)
ADA_WCAG = C(
    "L1-fr-final-2024-07758-ada-title-ii-web-accessibility", "28 CFR 35.200(b)(1)",
    "comply with Level A and Level AA success criteria and conformance requirements specified in WCAG 2.1"
)
ADA_EXTENSION = C(
    "L1-fr-ifr-2026-07663-ada-title-ii-web-compliance-date-extension", "28 CFR 35.200(b)(1)",
    "The compliance date for State and local government entities with a total population of 50,000 or more is extended from April 24, 2026, to April 26, 2027."
)
HHS504_EXTENSION = C(
    "L1-fr-ifr-2026-09266-hhs-section-504-web-compliance-date-extension", "45 CFR 84.84(b)(1)",
    "The compliance date for recipients with fifteen (15) or more employees is extended from May 11, 2026, to May 11, 2027."
)

IB_DEF = C(
    "L1-fed-ecfr-45cfr171", "45 CFR 171.103",
    "a practice that except as required by law or covered by an exception set forth in subparts B, C, or D of this part, is likely to interfere with access, exchange, or use of electronic health information"
)
IB_MANNER = C(
    "L1-fed-ecfr-45cfr171", "45 CFR 171.301(a)(1)",
    "An actor must fulfill a request for electronic health information in any manner requested, unless the actor is technically unable to fulfill the request or cannot reach agreeable terms with the requestor"
)
IB_SEGMENT = C(
    "L1-fed-ecfr-45cfr171", "45 CFR 171.204(a)(2)",
    "The actor cannot fulfill the request for access, exchange, or use of electronic health information because the actor cannot unambiguously segment the requested electronic health information"
)
IB_PROTECT_CARE = C(
    "L1-fed-ecfr-45cfr171", "45 CFR 171.206(a)(2)",
    "The practice is no broader than necessary to reduce the risk of potential exposure to legal action"
)
IB_FEES = C(
    "L1-fed-ecfr-45cfr171", "45 CFR 171.302(a)(1)(i)",
    "Based on objective and verifiable criteria that are uniformly applied for all similarly situated classes of persons or entities and requests"
)
IB_LICENSE = C(
    "L1-fed-ecfr-45cfr171", "45 CFR 171.303(a)(1)",
    "Begin license negotiations with the requestor within 10 business days from receipt of the request"
)

ONC_API_PATIENT = C(
    "L1-fed-ecfr-45cfr170", "45 CFR 170.315(g)(10)(i)(A)",
    "Respond to requests for a single patient's data according to the standards and implementation specifications adopted in 170.215(a) and in § 170.215(b)(1)"
)
ONC_VDT = C(
    "L1-fed-ecfr-45cfr170", "45 CFR 170.315(e)(1)(i)",
    "Patients (and their authorized representatives) must be able to use internet-based technology to view, download, and transmit their health information to a 3rd party in the manner specified in this paragraph"
)

HOSP_EP = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15",
    "The hospital must develop and maintain a comprehensive emergency preparedness program that meets the requirements of this section, utilizing an all-hazards approach."
)
HOSP_EP_COMM = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15(c)",
    "The hospital must develop and maintain an emergency preparedness communication plan that complies with Federal, State, and local laws"
)
HOSP_EP_TEST = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15(d)(2)",
    "The hospital must conduct exercises to test the emergency plan at least twice per year."
)
HOSP_EP_POWER = C(
    "L1-fed-ecfr-42cfr482", "42 CFR 482.15(e)",
    "The hospital must implement emergency and standby power systems based on the emergency plan"
)
CAH_EP = C(
    "L1-fed-ecfr-42cfr485", "42 CFR 485.625",
    "The CAH must develop and maintain a comprehensive emergency preparedness program, utilizing an all-hazards approach."
)
CAH_EP_TEST = C(
    "L1-fed-ecfr-42cfr485", "42 CFR 485.625(d)(2)",
    "The CAH must conduct exercises to test the emergency plan at least twice per year."
)

PROP_SEC_RULE = C(
    "L1-fr-proposed-2024-30983-hipaa-security-nprm", "III. Justification",
    "the proposed modifications would explicitly codify those activities that are critical to protecting the security of ePHI as requirements and provide greater detail for such requirements in the regulatory text."
)


# ---------------------------------------------------------------------------
# Policy types maintained by the compliance office
# ---------------------------------------------------------------------------

TYPES = [
    ("hipaa_privacy", "HIPAA privacy policies and procedures (privacy manual)",
     [r"notice of privacy practices", r"\bprivacy (policy|policies|manual)\b",
      r"uses and disclosures", r"minimum necessary", r"protected health information"]),
    ("baa", "business associate agreement",
     [r"business associate", r"\bBAA\b"]),
    ("workforce_sanctions", "workforce sanctions policy",
     [r"sanction", r"workforce.*disciplin", r"corrective action.*employee"]),
    ("user_auth", "user identification and authentication policy",
     [r"authentication", r"unique user", r"multi.?factor", r"password", r"access control"]),
    ("audit_logging", "audit logging and review policy",
     [r"audit (log|trail|control)", r"log review", r"system log", r"information system activity"]),
    ("workstation_device", "workstation and device use policy",
     [r"workstation", r"portable (device|media)", r"\bUSB\b", r"mobile device",
      r"media (re-?use|sanitization)"]),
    ("breach_notification", "breach notification policy",
     [r"\bbreach\b", r"unauthorized acquisition",
      r"notification.*(individual|media|secretary)"]),
    ("incident_response", "security incident response policy",
     [r"security incident", r"incident response", r"cybersecurity incident"]),
    ("data_backup", "data backup policy",
     [r"\bbackup\b", r"restore.*data", r"data recovery"]),
    ("contingency", "contingency planning (disaster recovery / emergency mode) policy",
     [r"contingency", r"disaster recovery", r"emergency mode", r"business continuity",
      r"emergency preparedness"]),
    ("patient_access_retention",
     "patient access to health records and medical records retention / destruction policy",
     [r"right of access", r"patient access", r"record (retention|destruction)",
      r"medical records", r"release of information"]),
]

TYPE_LABEL = {k: label for k, label, _ in TYPES}


def detect_types(doc):
    low = doc.lower()
    found = []
    for key, label, patterns in TYPES:
        score = 0
        for pat in patterns:
            if re.search(pat, low, re.IGNORECASE):
                score += 1
        if score:
            found.append((key, score))
    return [k for k, _ in found]


# ---------------------------------------------------------------------------
# Requirements
# ---------------------------------------------------------------------------

def R(rid, types, topic, patterns, cites, *, critical=True, severity="high",
      summary="", action="", heading_terms=None, value_checks=None,
      kind="required", category_if_missing=None, needs_attorney=False):
    return {
        "id": rid,
        "types": types,
        "topic": topic,
        "patterns": patterns,
        "citations": cites,
        "critical": critical,
        "severity": severity,
        "summary": summary,
        "action": action,
        "heading_terms": heading_terms or [],
        "value_checks": value_checks or [],
        "kind": kind,
        "category_if_missing": category_if_missing,
        "needs_attorney": needs_attorney,
    }


REQUIREMENTS = [
    # --- HIPAA privacy manual -------------------------------------------------
    R("PRIV-01", ["hipaa_privacy"], "general limits on uses and disclosures and the minimum-necessary standard",
      [r"minimum necessary", r"minimum amount necessary", r"limit.*protected health information",
       r"uses and disclosures"],
      [HIPAA_GENERAL, HIPAA_MIN_NEC],
      summary="The HIPAA Privacy Rule prohibits uses and disclosures except as permitted or required, and requires reasonable efforts to limit PHI to the minimum necessary for most purposes.",
      action="State the general prohibition, list the permitted categories, and require minimum-necessary review for non-treatment uses.",
      heading_terms=[r"\bprivacy\b", r"uses and disclosures"]),
    R("PRIV-02", ["hipaa_privacy"], "the Notice of Privacy Practices and individual rights",
      [r"notice of privacy practices", r"\bNPP\b", r"right to adequate notice"],
      [HIPAA_NPP],
      summary="Covered entities must provide adequate notice of uses, disclosures, individual rights, and legal duties.",
      action="Adopt a current NPP and describe how patients receive it and how rights are exercised.",
      heading_terms=[r"notice of privacy practices", r"\bNPP\b"]),
    R("PRIV-03", ["hipaa_privacy"], "the right to request restrictions on disclosures",
      [r"request.*restriction", r"restriction.*use or disclosure", r"opt out.*disclosure"],
      [HIPAA_RESTRICTION],
      summary="Individuals may request restrictions, and covered entities must agree in the limited circumstances stated in the Privacy Rule.",
      action="Describe acceptance and denial of restriction requests and the mandatory self-pay restriction.",
      heading_terms=[r"restriction", r"opt out"]),
    R("PRIV-04", ["hipaa_privacy"], "amendment and accounting rights",
      [r"amend.*record", r"amendment.*protected health information", r"accounting of disclosures"],
      [HIPAA_AMEND, HIPAA_ACCOUNTING],
      summary="Individuals have rights to request amendment and to receive an accounting of certain disclosures.",
      action="Include request procedures, response deadlines, denial and appeal rights, and records to retain.",
      heading_terms=[r"amend", r"accounting"]),
    R("PRIV-05", ["hipaa_privacy", "workforce_sanctions"], "workforce privacy training",
      [r"train.*workforce", r"workforce.*training", r"privacy training"],
      [HIPAA_TRAINING, TX_HB300_TRAIN],
      summary="HIPAA requires workforce training on privacy policies and procedures, and Texas HB 300 separately requires covered entities to train employees on state and federal health privacy law.",
      action="Specify role-based training, timing, documentation, and retention.",
      heading_terms=[r"training", r"workforce"]),
    R("PRIV-06", ["hipaa_privacy"], "complaint handling and non-retaliation",
      [r"complaint.*privacy", r"file a complaint", r"retaliat"],
      [HIPAA_COMPLAINT_PROCESS, HIPAA_NO_RETALIATION],
      summary="Covered entities must provide a complaint process, and individuals must not be retaliated against for exercising privacy rights.",
      action="Provide a complaint channel and state that no retaliation is permitted.",
      heading_terms=[r"complaint", r"retaliat"]),
    R("PRIV-07", ["hipaa_privacy"], "written privacy policies and documentation retention",
      [r"policies and procedures", r"documentation.*six years", r"6 years"],
      [HIPAA_PRIV_POLICIES, HIPAA_PRIV_RETENTION],
      summary="Privacy policies must be written and documentation retained for six years.",
      action="Identify the written policy set, owner, review cycle, and six-year retention rule.",
      heading_terms=[r"policies and procedures", r"documentation"]),
    R("PRIV-08", ["hipaa_privacy"], "42 CFR Part 2 substance use disorder records",
      [r"42 CFR part 2", r"part 2", r"substance use disorder record"],
      [P2_USE_DISCLOSE, P2_CONSENT_ELEMENTS],
      critical=False, severity="low", category_if_missing="applicability_question", needs_attorney=True,
      summary="If the district operates a federally assisted SUD program, Part 2 imposes stricter consent and redisclosure rules than HIPAA.",
      action="Confirm Part 2 status and, if applicable, add Part 2 consent, redisclosure, and patient-rights procedures.",
      heading_terms=[r"substance", r"part 2"]),
    R("PRIV-09", ["hipaa_privacy"], "language access and effective communication",
      [r"language assistance", r"interpreter", r"auxiliary aid", r"effective communication"],
      [S1557_LEP, S1557_AUX],
      summary="Section 1557 requires meaningful access for individuals with limited English proficiency and effective communication for individuals with disabilities.",
      action="Describe free language assistance, qualified interpreters, auxiliary aids, and complaint rights.",
      heading_terms=[r"language", r"interpreter", r"communication"]),
    R("PRIV-10", ["hipaa_privacy"], "Texas authorization requirement for electronic disclosures",
      [r"authorization.*electronic disclosure", r"electronic disclosure.*authorization",
       r"separate authorization"],
      [TX_HB300_AUTH],
      summary="Texas HB 300 generally requires a separate authorization for each electronic disclosure of PHI, subject to the treatment, payment, and operations exceptions.",
      action="Distinguish the Texas authorization rule from HIPAA permissions and explain the exceptions.",
      heading_terms=[r"authorization", r"electronic disclosure"]),
    R("PRIV-11", ["hipaa_privacy"], "AI disclosure and nondiscrimination in patient care",
      [r"artificial intelligence", r"\bAI\b", r"predictive model", r"machine learning"],
      [TX_AI_HEALTH_DISCLOSE, S1557_AI_IDENTIFY, S1557_AI_MITIGATE, TX_AI_DISCRIM],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Texas TRAIGA and section 1557 impose disclosure, nondiscrimination, and mitigation duties when AI or patient care decision support tools are used.",
      action="If AI is used, document disclosure, input variables, risk analysis, and mitigation; if not used, say so.",
      heading_terms=[r"artificial intelligence", r"\bAI\b"]),

    # --- Business associate agreement ----------------------------------------
    R("BAA-01", ["baa"], "a written business associate agreement before PHI is disclosed",
      [r"business associate agreement", r"\bBAA\b", r"written contract.*business associate"],
      [HIPAA_BA_WRITTEN],
      summary="A covered entity must document satisfactory assurances through a written contract or other written arrangement with each business associate.",
      action="Require an executed BAA before any disclosure and identify who may sign it.",
      heading_terms=[r"business associate", r"\bBAA\b"]),
    R("BAA-02", ["baa"], "required business-associate contract provisions",
      [r"permitted and required uses", r"return or destroy", r"subcontractor", r"termination"],
      [HIPAA_BA_REPORT, HIPAA_BA_RETURN, HIPAA_BA_SUBCONTRACT],
      summary="The BAA must limit uses and disclosures, require safeguards, require breach and security-incident reports, cover subcontractors, and address return or destruction.",
      action="Use a checklist for every required BAA provision and retain the executed agreement.",
      heading_terms=[r"business associate", r"contract"]),
    R("BAA-03", ["baa"], "governmental-entity arrangements",
      [r"memorandum of understanding", r"\bMOU\b", r"governmental entity"],
      [HIPAA_BA_MOU],
      critical=False, severity="medium",
      summary="Governmental covered entities may use an MOU or other law that accomplishes the BAA objectives.",
      action="If an MOU is used, document how it accomplishes the BAA objectives.",
      heading_terms=[r"memorandum", r"governmental"]),
    R("BAA-04", ["baa"], "qualified service organization agreement for Part 2 records",
      [r"qualified service organization", r"\bQSOA\b", r"QSO agreement"],
      [P2_QSO, P2_SECURITY],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="A Part 2 program must use a written QSOA for services from a qualified service organization; business associate status may overlap.",
      action="Determine Part 2 status and use a QSOA where required in addition to any BAA.",
      heading_terms=[r"qualified service", r"QSO"]),
    R("BAA-05", ["baa"], "BA documentation retention",
      [r"retain.*agreement", r"six years", r"6 years"],
      [HIPAA_DOC_RETENTION],
      summary="HIPAA documentation supporting BAA compliance must be retained for six years.",
      action="State the six-year retention period and where agreements are stored.",
      heading_terms=[r"retention", r"documentation"]),

    # --- Workforce sanctions -------------------------------------------------
    R("WF-01", ["workforce_sanctions"], "a written sanction policy",
      [r"sanction", r"discipline", r"corrective action"],
      [HIPAA_SANCTION_SEC, HIPAA_PRIV_SANCTION],
      summary="The HIPAA Security and Privacy Rules require appropriate sanctions for workforce members who violate security or privacy policies.",
      action="Adopt a written policy with a range of sanctions and a clear owner.",
      heading_terms=[r"sanction", r"discipline"]),
    R("WF-02", ["workforce_sanctions"], "documentation of sanctions applied",
      [r"document.*sanction", r"sanction.*record", r"disciplinary file"],
      [HIPAA_SANCTION_DOC],
      summary="Covered entities must document the sanctions that are applied, if any.",
      action="Require a sanction log and specify retention.",
      heading_terms=[r"documentation", r"record"]),
    R("WF-03", ["workforce_sanctions"], "access termination and offboarding",
      [r"terminate.*access", r"access.*terminat", r"separat.*employment", r"offboard"],
      [HIPAA_TERMINATION],
      summary="Access to ePHI must be terminated when employment or the workforce arrangement ends.",
      action="Tie sanctions to same-day or time-limited access termination and document completion.",
      heading_terms=[r"termination", r"access"]),
    R("WF-04", ["workforce_sanctions"], "non-retaliation for reports and complaints",
      [r"retaliat", r"whistleblower", r"intimidat"],
      [HIPAA_NO_RETALIATION],
      summary="A covered entity may not retaliate against an individual for exercising rights under the Privacy Rule, including filing a complaint.",
      action="State that good-faith reports are protected and identify a reporting channel.",
      heading_terms=[r"retaliation", r"complaint"]),

    # --- User identification and authentication -----------------------------
    R("AUTH-01", ["user_auth"], "unique user identification",
      [r"unique user", r"unique identifier", r"individual user account", r"no shared account"],
      [HIPAA_UNIQUE_USER],
      summary="Access must be tied to a unique user identity so activity can be attributed and tracked.",
      action="Prohibit shared accounts and require unique credentials for every user.",
      heading_terms=[r"unique user", r"account"]),
    R("AUTH-02", ["user_auth"], "emergency access procedures",
      [r"emergency access", r"break.?glass", r"emergency account"],
      [HIPAA_EMERGENCY_ACCESS],
      summary="Procedures must exist for obtaining necessary ePHI during an emergency.",
      action="Describe emergency access, approval, logging, and post-event review.",
      heading_terms=[r"emergency access", r"break"]),
    R("AUTH-03", ["user_auth"], "automatic logoff",
      [r"automatic logoff", r"auto.*logoff", r"session timeout", r"inactivity"],
      [HIPAA_AUTOLOGOFF],
      summary="Electronic sessions should terminate after a predetermined period of inactivity.",
      action="Set role-based inactivity timeouts and document them.",
      heading_terms=[r"logoff", r"timeout", r"inactivity"]),
    R("AUTH-04", ["user_auth"], "role-based access authorization and modification",
      [r"role.?based access", r"access authorization", r"least privilege", r"privilege"],
      [HIPAA_ACCESS_AUTH, HIPAA_ACCESS_MOD, TX_EHR_ACCESS_LIMIT],
      summary="Access must be granted and revised based on role and business need, and Texas SB 1188 limits EHR access to individuals who require it for treatment, payment, or operations.",
      action="Document role definitions, approval, periodic review, and revocation.",
      heading_terms=[r"role", r"access"]),
    R("AUTH-05", ["user_auth"], "password and credential management",
      [r"password", r"passphrase", r"credential"],
      [HIPAA_PASSWORD],
      summary="Policies must address creating, changing, and safeguarding passwords and credentials.",
      action="Specify password rules, storage, sharing prohibitions, and reset procedures.",
      heading_terms=[r"password", r"credential"]),
    R("AUTH-06", ["user_auth", "workforce_sanctions"], "timely removal of access",
      [r"terminat.*access", r"deprovision", r"offboard", r"separation"],
      [HIPAA_TERMINATION, HIPAA_ACCESS_MOD],
      summary="Access must be promptly removed when a workforce member separates or changes roles.",
      action="Require a documented offboarding checklist and time limit.",
      heading_terms=[r"termination", r"offboarding"]),

    # --- Audit logging and review -------------------------------------------
    R("AUDIT-01", ["audit_logging"], "audit controls that record and examine activity",
      [r"audit log", r"audit trail", r"system log", r"event log"],
      [HIPAA_AUDIT],
      summary="Covered entities must implement hardware, software, or procedural mechanisms that record and examine activity in systems containing ePHI.",
      action="Identify what is logged, where logs are stored, and who can access them.",
      heading_terms=[r"audit", r"log"]),
    R("AUDIT-02", ["audit_logging"], "regular review of information-system activity",
      [r"review.*log", r"log.*review", r"monitor.*activity", r"access report"],
      [HIPAA_ACTIVITY_REVIEW],
      summary="Policies and procedures must provide for regular review of information system activity such as audit logs, access reports, and incident tracking reports.",
      action="Set review frequencies, responsible roles, escalation paths, and documentation.",
      heading_terms=[r"review", r"monitor"]),
    R("AUDIT-03", ["audit_logging"], "retention of audit records",
      [r"retain.*log", r"log.*retention", r"audit.*records"],
      [HIPAA_DOC_RETENTION, TX_TSLAC_GR_AUDIT],
      summary="HIPAA documentation must be retained six years, and local-government audit files must remain available until audit requirements are met.",
      action="Specify retention periods, legal holds, and storage media.",
      heading_terms=[r"retention", r"records"]),
    R("AUDIT-04", ["audit_logging"], "alerting and response to suspicious activity",
      [r"alert", r"suspicious activity", r"security incident"],
      [HIPAA_ACTIVITY_REVIEW, HIPAA_INCIDENT_RESP],
      summary="Log review must feed incident detection and response.",
      action="Describe automated alerts, triage, and escalation to the incident response plan.",
      heading_terms=[r"alert", r"incident"]),

    # --- Workstation and device use -----------------------------------------
    R("WS-01", ["workstation_device"], "workstation use policies",
      [r"workstation"],
      [HIPAA_WORKSTATION_USE],
      summary="Policies must specify proper workstation functions, how they are performed, and the physical attributes of the workstation environment.",
      action="Define permitted workstation uses, physical settings, and user responsibilities.",
      heading_terms=[r"workstation"]),
    R("WS-02", ["workstation_device"], "workstation security and physical access",
      [r"workstation.*secur", r"physical access.*workstation", r"locked screen", r"privacy screen"],
      [HIPAA_WORKSTATION_SEC, HIPAA_FACILITY_ACCESS],
      summary="Workstations that access ePHI must be physically safeguarded and restricted to authorized users.",
      action="Address locks, screens, badge access, and visitor controls.",
      heading_terms=[r"physical", r"security"]),
    R("WS-03", ["workstation_device"], "disposal of devices and media",
      [r"dispose", r"disposal", r"sanitize", r"destroy.*device"],
      [HIPAA_DISPOSAL],
      summary="Policies must address the final disposition of ePHI and the hardware or media on which it is stored.",
      action="Specify sanitization methods, certificates of destruction, and a disposal log.",
      heading_terms=[r"disposal", r"device"]),
    R("WS-04", ["workstation_device"], "media re-use",
      [r"reuse", r"re-use", r"wipe.*media"],
      [HIPAA_MEDIA_REUSE],
      summary="ePHI must be removed from media before the media is re-used.",
      action="Require sanitization before re-use and document it.",
      heading_terms=[r"media", r"reuse"]),
    R("WS-05", ["workstation_device"], "portable-device encryption",
      [r"encrypt.*portable", r"laptop.*encrypt", r"mobile device.*encrypt", r"encryption.*device"],
      [HIPAA_ENCRYPT],
      summary="Encryption is an addressable access-control specification and is a reasonable safeguard for portable devices and media.",
      action="Require encryption or document why it is not reasonable and what equivalent is used.",
      heading_terms=[r"encryption", r"portable"]),
    R("WS-06", ["workstation_device"], "recording capabilities and consent",
      [r"record", r"ambient", r"microphone", r"camera"],
      [TX_INTERCEPT, HIPAA_MIN_NEC],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Texas interception law and HIPAA minimum-necessary rules are implicated if devices record conversations or images.",
      action="Address consent, notice, purpose, retention, and access if recording is enabled.",
      heading_terms=[r"record", r"camera", r"microphone"]),

    # --- Breach notification -------------------------------------------------
    R("BR-01", ["breach_notification"], "breach risk assessment",
      [r"risk assessment", r"four factors", r"low probability"],
      [HIPAA_BREACH_DEF],
      summary="An impermissible use or disclosure is presumed to be a breach unless a four-factor risk assessment demonstrates a low probability of compromise.",
      action="Document the four factors and the conclusion for every potential breach.",
      heading_terms=[r"risk", r"breach"]),
    R("BR-02", ["breach_notification"], "individual notification within 60 days",
      [r"60 (calendar )?days", r"sixty days", r"notify.*individual"],
      [HIPAA_BREACH_INDIV, TX_BREACH_60],
      value_checks=[{
          "regex": r"(?:breach|notify|notification)[^.\n]{0,120}?(\d{1,3})\s+(?:calendar\s+)?days",
          "max": 60,
          "message": "The policy appears to allow more than 60 days for individual breach notice; HIPAA and Texas both use a 60-day outer limit.",
          "severity": "high",
          "category": "conflict",
          "cites": [HIPAA_BREACH_INDIV, TX_BREACH_60],
      }],
      summary="Individual notice must be provided without unreasonable delay and no later than 60 calendar days after discovery.",
      action="State the 60-day outer limit and the discovery rule.",
      heading_terms=[r"individual", r"notification"]),
    R("BR-03", ["breach_notification"], "media notice for 500 or more residents",
      [r"media", r"500 residents", r"prominent media"],
      [HIPAA_BREACH_MEDIA],
      summary="Media notice is required for breaches involving more than 500 residents of a State or jurisdiction.",
      action="Explain when media notice is triggered and who sends it.",
      heading_terms=[r"media", r"500"]),
    R("BR-04", ["breach_notification"], "notice to the Secretary",
      [r"secretary", r"500 individuals", r"annual log"],
      [HIPAA_BREACH_SEC, HIPAA_BREACH_SEC_ANNUAL],
      summary="Breaches involving 500 or more individuals are reported contemporaneously; smaller breaches are logged and reported annually.",
      action="Describe both the immediate and annual log reporting paths.",
      heading_terms=[r"secretary", r"annual"]),
    R("BR-05", ["breach_notification"], "business-associate breach reporting",
      [r"business associate.*notif", r"BA.*breach", r"subcontractor.*breach"],
      [HIPAA_BA_BREACH],
      summary="A business associate must notify the covered entity without unreasonable delay and within 60 days of discovery.",
      action="Specify the BA reporting time, content, and escalation contact.",
      heading_terms=[r"business associate", r"breach"]),
    R("BR-06", ["breach_notification"], "Texas attorney-general and consumer-reporting notices",
      [r"attorney general", r"consumer reporting agency", r"250 residents", r"10,000 persons"],
      [TX_BREACH_AG30, TX_BREACH_250, TX_BREACH_CRA],
      value_checks=[{
          "regex": r"(?:attorney general)[^.\n]{0,120}?(\d{1,3})\s+days",
          "max": 30,
          "message": "The policy appears to allow more than 30 days to notify the Texas attorney general; § 521.053(i) requires notice as soon as practicable and not later than 30 days for breaches involving 250 or more Texas residents.",
          "severity": "high",
          "category": "conflict",
          "cites": [TX_BREACH_AG30, TX_BREACH_250],
      }],
      summary="Texas requires notice to the attorney general within 30 days for breaches involving at least 250 residents, and notice to consumer reporting agencies for more than 10,000 persons.",
      action="Add the 250-resident attorney-general trigger and the 10,000-person consumer-reporting trigger.",
      heading_terms=[r"attorney general", r"consumer reporting"]),
    R("BR-07", ["breach_notification"], "Part 2 breach obligations",
      [r"part 2", r"substance use disorder", r"42 CFR part 2"],
      [P2_BREACH],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Part 2 programs must apply the HIPAA Breach Notification Rule to breaches of unsecured Part 2 records.",
      action="Confirm Part 2 status and add Part 2-specific breach procedures.",
      heading_terms=[r"part 2", r"substance"]),
    R("BR-08", ["breach_notification"], "documentation and burden of proof",
      [r"document", r"burden of proof", r"evidence"],
      [HIPAA_BURDEN],
      summary="The covered entity or business associate bears the burden of demonstrating that notifications were made or that no breach occurred.",
      action="Require a breach file with the risk assessment, notifications, and approvals.",
      heading_terms=[r"documentation", r"investigation"]),
    R("BR-09", ["breach_notification"], "law-enforcement delay",
      [r"law enforcement.*delay", r"delay.*law enforcement"],
      [HIPAA_LAW_ENFORCEMENT_DELAY],
      critical=False, severity="medium",
      summary="Notification may be delayed when a law enforcement official determines that notice would impede an investigation, with limits.",
      action="Describe written and oral delay requests and the 30-day limit on oral requests.",
      heading_terms=[r"law enforcement", r"delay"]),

    # --- Security incident response -----------------------------------------
    R("INC-01", ["incident_response"], "identifying, responding to, mitigating, and documenting incidents",
      [r"incident response", r"respond.*incident", r"mitigat.*incident", r"security incident"],
      [HIPAA_INCIDENT_RESP],
      summary="Policies must address identification, response, mitigation, and documentation of security incidents.",
      action="Define incident levels, responders, containment, notification, evidence, and closure.",
      heading_terms=[r"incident", r"response"]),
    R("INC-02", ["incident_response", "baa"], "business-associate incident reporting",
      [r"business associate.*report", r"report.*covered entity", r"vendor.*incident"],
      [HIPAA_BA_REPORT],
      summary="Business associate agreements must require reports of security incidents, including breaches.",
      action="Specify reporting timelines and a contact for business associates and subcontractors.",
      heading_terms=[r"business associate", r"vendor"]),
    R("INC-03", ["incident_response"], "Texas Cyber Command notification",
      [r"48 hours", r"Texas Cyber Command", r"Department of Information Resources"],
      [TX_CYBER_48H, TX_CYBER_10D],
      summary="Local governments must notify the Texas Cyber Command within 48 hours of discovering a reportable cybersecurity incident and provide a closure report within 10 business days after recovery.",
      action="Add the 48-hour and 10-business-day state notifications to the incident timeline.",
      heading_terms=[r"48 hours", r"cyber"]),
    R("INC-04", ["incident_response", "breach_notification"], "breach determination and integration",
      [r"breach.*determin", r"determin.*breach", r"risk assessment"],
      [HIPAA_BREACH_DEF, HIPAA_BURDEN],
      summary="Incident response must feed the breach risk assessment and notification decision.",
      action="Include a documented handoff from incident response to the privacy/breach team.",
      heading_terms=[r"breach", r"determination"]),
    R("INC-05", ["incident_response"], "Part 2 security safeguards",
      [r"part 2", r"substance use disorder"],
      [P2_SECURITY],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Part 2 programs must have formal policies and procedures for protecting patient identifying information.",
      action="If applicable, integrate Part 2 security and breach rules into the incident plan.",
      heading_terms=[r"part 2", r"substance"]),

    # --- Data backup ---------------------------------------------------------
    R("BACKUP-01", ["data_backup"], "data backup plan",
      [r"backup", r"retrievable", r"exact cop"],
      [HIPAA_BACKUP],
      summary="Contingency planning must include procedures to create and maintain retrievable exact copies of ePHI.",
      action="Specify backup scope, frequency, locations, encryption, and restore ownership.",
      heading_terms=[r"backup"]),
    R("BACKUP-02", ["data_backup"], "disaster recovery restore procedures",
      [r"disaster recovery", r"restore.*data", r"recovery"],
      [HIPAA_DISASTER],
      summary="Procedures must exist to restore any loss of data.",
      action="Document restore procedures, roles, and validation.",
      heading_terms=[r"recovery", r"restore"]),
    R("BACKUP-03", ["data_backup", "contingency"], "emergency mode operations",
      [r"emergency mode", r"continuity of operations", r"business continuity"],
      [HIPAA_EMERGENCY_MODE],
      summary="Procedures must enable continuation of critical business processes while operating in emergency mode.",
      action="Identify critical processes and how ePHI protection continues during an emergency.",
      heading_terms=[r"emergency mode", r"continuity"]),
    R("BACKUP-04", ["data_backup"], "testing and revision of backups",
      [r"test.*backup", r"restore test", r"backup.*test"],
      [HIPAA_CONTINGENCY_TEST],
      summary="Contingency plans, including backups and restoration, must be periodically tested and revised.",
      action="Set test frequency, sample restoration, success criteria, and corrective action.",
      heading_terms=[r"testing", r"test"]),
    R("BACKUP-05", ["data_backup"], "criticality analysis for applications and data",
      [r"criticality", r"critical application", r"\bRTO\b", r"\bRPO\b"],
      [HIPAA_CRITICALITY],
      critical=False, severity="medium",
      summary="The relative criticality of applications and data should inform contingency planning.",
      action="Rank systems and data and set recovery time/point objectives.",
      heading_terms=[r"criticality", r"priority"]),
    R("BACKUP-06", ["data_backup"], "retention of electronic records and backups",
      [r"retention", r"retain.*backup", r"records retention"],
      [TX_TSLAC_ELECTRONIC_RETENTION],
      critical=False, severity="medium",
      summary="Electronic records, including backups that are the official record, must remain available and accessible for the scheduled retention period.",
      action="Align backup retention with the records retention schedule and legal holds.",
      heading_terms=[r"retention"]),

    # --- Contingency planning ------------------------------------------------
    R("CONT-01", ["contingency"], "a written contingency plan",
      [r"contingency plan", r"emergency plan", r"disaster plan"],
      [HIPAA_CONTINGENCY_PLAN],
      summary="Policies and procedures must address response to emergencies or other occurrences that damage systems containing ePHI.",
      action="Adopt a written plan with activation criteria, roles, and recovery phases.",
      heading_terms=[r"contingency", r"disaster"]),
    R("CONT-02", ["contingency"], "hospital or CAH emergency preparedness program",
      [r"all.?hazard", r"emergency preparedness", r"risk assessment"],
      [HOSP_EP, CAH_EP],
      summary="Hospital and critical access hospital conditions of participation require an all-hazards emergency preparedness program.",
      action="Align the district contingency plan with the hospital and CAH CoP requirements.",
      heading_terms=[r"emergency", r"preparedness"]),
    R("CONT-03", ["contingency"], "communication plan",
      [r"communication plan", r"alternate.*communication", r"contact information"],
      [HOSP_EP_COMM],
      summary="The emergency preparedness program must include a communication plan for staff, patients, physicians, and emergency management partners.",
      action="Include primary and alternate communication methods and contact lists.",
      heading_terms=[r"communication"]),
    R("CONT-04", ["contingency"], "training and testing exercises",
      [r"training", r"exercise", r"drill", r"tabletop"],
      [HOSP_EP_TEST, CAH_EP_TEST],
      summary="Hospitals and CAHs must conduct exercises to test the emergency plan at least twice per year and train staff.",
      action="Schedule, document, and evaluate exercises; update the plan after each.",
      heading_terms=[r"training", r"exercise", r"drill"]),
    R("CONT-05", ["contingency", "workstation_device"], "emergency and standby power",
      [r"generator", r"emergency power", r"standby power"],
      [HOSP_EP_POWER],
      summary="Emergency and standby power systems must be implemented based on the emergency plan.",
      action="Describe generator testing, fuel, and critical loads.",
      heading_terms=[r"power", r"generator"]),
    R("CONT-06", ["contingency"], "essential records and disaster recovery for records",
      [r"essential records", r"vital records", r"disaster recovery.*records"],
      [TX_TSLAC_DISASTER_PLANS],
      critical=False, severity="medium",
      summary="Local governments should maintain disaster preparedness and continuity plans, including for records.",
      action="Identify essential records and how they will be protected and restored.",
      heading_terms=[r"essential", r"records"]),

    # --- Patient access, retention, and destruction --------------------------
    R("ACC-01", ["patient_access_retention"], "the HIPAA right of access and a timely response",
      [r"right of access", r"request.*records", r"access.*request"],
      [HIPAA_ACCESS, HIPAA_ACCESS_TIMELY],
      value_checks=[{
          "regex": r"(?:access|request)[^.\n]{0,120}?(\d{1,3})\s+(?:calendar\s+)?days",
          "max": 30,
          "message": "The policy appears to allow more than 30 days to act on an access request; the current HIPAA outer limit is 30 days with one 30-day extension.",
          "severity": "high",
          "category": "conflict",
          "cites": [HIPAA_ACCESS, HIPAA_ACCESS_TIMELY],
      }],
      summary="Covered entities must act on access requests within 30 days, with one possible 30-day extension under the current rule.",
      action="State the 30-day rule, extension conditions, and documentation.",
      heading_terms=[r"access", r"request"]),
    R("ACC-02", ["patient_access_retention"], "the shorter Texas deadline for electronic health records",
      [r"15th business day", r"15 business days", r"15-day"],
      [TX_HB300_ACCESS_15, TX_PHYS_15DAY],
      severity="medium", category_if_missing="texas_stricter",
      summary="Texas requires a health care provider to provide an electronic health record within 15 business days, and the Texas Medical Board applies a 15-business-day standard for physicians.",
      action="Add the Texas 15-business-day standard and explain how it interacts with the longer HIPAA outer limit.",
      heading_terms=[r"15", r"business day"]),
    R("ACC-03", ["patient_access_retention"], "form and format, including electronic copies",
      [r"form and format", r"electronic copy", r"patient portal", r"\bAPI\b", r"personal health app"],
      [HIPAA_ACCESS_FORMAT, ONC_API_PATIENT, ONC_VDT],
      summary="Individuals may request access in a form and format, including electronic formats that are readily producible, and may direct a copy to another person.",
      action="Describe electronic delivery options, patient app access, and addressable format negotiation.",
      heading_terms=[r"format", r"electronic"]),
    R("ACC-04", ["patient_access_retention"], "access fees",
      [r"fee", r"cost", r"charge"],
      [HIPAA_ACCESS_FEE, TX_HOSP_FEE, TX_HSC_161_FEE],
      summary="HIPAA limits access fees to permitted cost-based components, and Texas law separately limits hospital fees and prohibits fees for records used in disability benefit applications.",
      action="Post a fee schedule and state when records are free.",
      heading_terms=[r"fee", r"charge"]),
    R("ACC-05", ["patient_access_retention"], "denial and review rights",
      [r"deny", r"denial", r"review.*denial"],
      [HIPAA_ACCESS_DENIAL, TX_MH_DENY],
      summary="Access may be denied only on specified grounds; reviewable denials must be reviewed by a licensed professional who was not involved in the original decision.",
      action="List the grounds for denial and the review process.",
      heading_terms=[r"denial", r"deny"]),
    R("ACC-06", ["patient_access_retention"], "medical-record retention",
      [r"retain", r"retention", r"destroy"],
      [TX_HOSP_RETENTION_10, HOSP_RETENTION, CAH_RETENTION, TX_TSLAC_HR_PATIENT_10, TX_TMB_7],
      value_checks=[{
          "regex": r"(?:medical|patient|clinical)\s+records?[^.\n]{0,120}?(\d{1,3})\s+years?",
          "min": 10,
          "message": "The policy states a medical-record retention period shorter than the 10-year Texas hospital standard; the longest applicable period controls.",
          "severity": "high",
          "category": "conflict",
          "cites": [TX_HOSP_RETENTION_10, HOSP_RETENTION, CAH_RETENTION],
      }, {
          "regex": r"(\d{1,3})\s+years?[^.\n]{0,120}?(?:medical|patient|clinical)\s+records?",
          "min": 10,
          "message": "The policy states a medical-record retention period shorter than the 10-year Texas hospital standard; the longest applicable period controls.",
          "severity": "high",
          "category": "conflict",
          "cites": [TX_HOSP_RETENTION_10, HOSP_RETENTION, CAH_RETENTION],
      }],
      summary="Texas requires hospitals to retain medical records at least 10 years (and longer for minors), while federal, CAH, physician, and local-schedule periods may also apply; the longest period controls.",
      action="State the longest applicable retention period and the exception for pending litigation or public-information requests.",
      heading_terms=[r"retention", r"destroy"]),
    R("ACC-07", ["patient_access_retention"], "notice about potential record disposal",
      [r"notice.*disposal", r"disposal.*notice", r"destroy.*notice"],
      [TX_HOSP_NOTICE_DISPOSAL],
      critical=False, severity="medium",
      summary="Texas hospitals must notify patients that records may be disposed of after the specified periods.",
      action="Describe when and how patients are notified.",
      heading_terms=[r"notice", r"disposal"]),
    R("ACC-08", ["patient_access_retention"], "secure destruction and media sanitization",
      [r"shred", r"destroy", r"sanitize", r"secure destruction"],
      [HIPAA_DISPOSAL, TX_BREACH_PROTECT],
      summary="Records containing sensitive personal information must be protected and securely destroyed, and ePHI media must be sanitized before disposal.",
      action="Specify destruction methods, certificates, and vendor oversight.",
      heading_terms=[r"destruction", r"disposal"]),
    R("ACC-09", ["patient_access_retention"], "public-information requests for records",
      [r"public information", r"open records", r"attorney general"],
      [TX_PIA_PHI, TX_PIA_PROMPT, TX_PIA_AG10],
      value_checks=[{
          "regex": r"(?:attorney general)[^.\n]{0,100}?(\d{1,3})\s+business\s+days",
          "max": 10,
          "message": "The policy appears to allow more than 10 business days to request an attorney-general decision; § 552.301(b) requires the request within 10 business days.",
          "severity": "high",
          "category": "conflict",
          "cites": [TX_PIA_AG10],
      }],
      summary="PHI is not public information, and a governmental body that seeks to withhold records must request an attorney-general decision within 10 business days.",
      action="Explain routing to the public-information officer and the 10-business-day decision request.",
      heading_terms=[r"public information", r"open records"]),
    R("ACC-10", ["patient_access_retention"], "mental-health records",
      [r"mental health", r"chapter 611", r"611"],
      [TX_MH_ACCESS, TX_MH_DENY, TX_MH_15DAY],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Texas Chapter 611 provides special access and denial rules for mental-health records.",
      action="If the district maintains mental-health records, add the Chapter 611 access and denial process.",
      heading_terms=[r"mental health", r"611"]),
    R("ACC-11", ["patient_access_retention"], "substance-use-disorder record access and accounting",
      [r"42 CFR part 2", r"part 2", r"substance use"],
      [P2_ACCOUNTING, P2_RESTRICT, P2_INTERMEDIARY],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Part 2 provides separate consent, accounting, restriction, and intermediary rules for SUD records.",
      action="Confirm Part 2 status and add the Part 2 access, accounting, and restriction procedures.",
      heading_terms=[r"substance", r"part 2"]),
    R("ACC-12", ["patient_access_retention"], "minor and personal-representative access",
      [r"minor", r"parent", r"guardian", r"personal representative"],
      [TX_EHR_MINOR_ACCESS, TX_MINOR_COUNSEL, TX_MINOR_MEDICAL],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Parental and minor access depends on state and federal law, including the HIPAA personal-representative rules and Texas minor-consent statutes.",
      action="State how requests from parents, guardians, and minors are evaluated under applicable law.",
      heading_terms=[r"minor", r"parent"]),
    R("ACC-13", ["patient_access_retention"], "directing a copy to a designated person",
      [r"designated person", r"third party", r"direct.*copy", r"transmit.*designee"],
      [HIPAA_ACCESS_DIRECT],
      summary="Individuals have a right to direct an electronic copy of PHI in an electronic health record to a person they designate, subject to the statutory limits and the current court decision.",
      action="Describe the written request, identity verification, and the limits of the right to direct.",
      heading_terms=[r"designated", r"third party"]),
    R("ACC-14", ["patient_access_retention"], "access documentation and retention",
      [r"document", r"retain.*access", r"access.*records"],
      [HIPAA_ACCESS_DOCS, HIPAA_PRIV_RETENTION],
      summary="The covered entity must document designated record sets, responsible offices, and retain access documentation for six years.",
      action="Define the access log and its six-year retention.",
      heading_terms=[r"documentation", r"retention"]),
    R("ACC-15", ["patient_access_retention"], "EHR storage inside the United States",
      [r"United States", r"U\.S\. territory", r"cloud.*stor", r"data center"],
      [TX_EHR_US_STORAGE],
      critical=False, severity="medium",
      summary="Texas SB 1188 requires EHRs containing patient information, including cloud-stored records, to be physically maintained in the United States or a U.S. territory.",
      action="Add a storage-location requirement for the EHR and its vendors.",
      heading_terms=[r"storage", r"cloud"]),
    R("ACC-16", ["patient_access_retention"], "EHR safeguards and prohibited data",
      [r"safeguards", r"credit score", r"voter registration"],
      [TX_EHR_SAFEGUARDS, TX_EHR_NO_CREDIT],
      kind="prohibition",
      severity="medium",
      summary="Texas SB 1188 requires safeguards for EHR information and prohibits collecting credit-score or voter-registration data in the EHR.",
      action="State the safeguards and the prohibited data elements.",
      heading_terms=[r"credit score", r"voter registration", r"safeguards"]),
    R("ACC-17", ["patient_access_retention"], "AI diagnostic use and patient disclosure",
      [r"artificial intelligence", r"\bAI\b", r"diagnostic"],
      [TX_EHR_AI_DISCLOSE, TX_AI_HEALTH_DISCLOSE],
      critical=False, severity="medium", category_if_missing="applicability_question", needs_attorney=True,
      summary="Texas SB 1188 and TRAIGA require disclosure when AI is used for diagnosis or health care treatment, and SB 1188 requires practitioner review of AI-created records.",
      action="If AI is used diagnostically, require practitioner review and patient disclosure.",
      heading_terms=[r"artificial intelligence", r"diagnostic"]),
    R("ACC-18", ["patient_access_retention"], "biological-sex documentation and decision-tool input",
      [r"biological sex", r"decision assistance tool", r"algorithm"],
      [TX_EHR_BIOLOGICAL_SEX],
      critical=False, severity="medium",
      summary="Texas SB 1188 requires EHR space for biological sex and for any sexual-development disorder, and requires decision-support tools to include recorded biological sex.",
      action="Address the required EHR fields and decision-tool configuration.",
      heading_terms=[r"biological sex", r"decision"]),
]


# ---------------------------------------------------------------------------
# Applicable-rule catalog
# ---------------------------------------------------------------------------

def rule(key, law, layer, status, applies, why, citation, types=None, priority=50):
    return {
        "key": key,
        "law": law,
        "layer": layer,
        "status": status,
        "applies": applies,
        "why": why,
        "citation": citation,
        "types": types or ["*"],
        "priority": priority,
    }


RULES = [
    rule("hipaa-privacy", "HIPAA Privacy Rule (45 CFR Parts 160 and 164, subpart E)",
         "federal", "in_force", "yes",
         "The district is a covered entity if it transmits health information electronically in connection with a standard transaction, and the Privacy Rule governs its uses and disclosures of PHI.",
         HIPAA_GENERAL, priority=1),
    rule("hipaa-security", "HIPAA Security Rule (45 CFR Part 160 and Part 164, subpart C)",
         "federal", "in_force", "yes",
         "The Security Rule applies to ePHI that the district creates, receives, maintains, or transmits, and to business associates acting for it.",
         HIPAA_RISK_ANALYSIS, priority=1),
    rule("hipaa-breach", "HIPAA Breach Notification Rule (45 CFR Part 164, subpart D)",
         "federal", "in_force", "yes",
         "The district must notify affected individuals, the media where applicable, and the Secretary following a breach of unsecured PHI.",
         HIPAA_BREACH_INDIV, priority=1),
    rule("part2", "42 CFR Part 2 (Confidentiality of Substance Use Disorder Patient Records)",
         "federal", "in_force", "unclear",
         "Part 2 applies only if the district operates a federally assisted SUD program; the document alone may not establish that status.",
         P2_USE_DISCLOSE, priority=2),
    rule("section-1557", "ACA § 1557 (45 CFR Part 92)",
         "federal", "in_force", "yes",
         "As a recipient of Federal financial assistance from HHS, the district must provide nondiscriminatory access, language assistance, and effective communication.",
         S1557_LEP, priority=1),
    rule("hospital-cop", "Medicare Hospital Conditions of Participation (42 CFR Part 482)",
         "federal", "in_force", "yes",
         "The district operates a hospital and must meet the Medicare conditions of participation, including patient rights and medical-record requirements.",
         HOSP_ACCESS, priority=1),
    rule("cah-cop", "Medicare Critical Access Hospital Conditions of Participation (42 CFR Part 485, subpart F)",
         "federal", "in_force", "yes",
         "The district operates a critical access hospital, so the CAH conditions of participation, including clinical records and emergency preparedness, apply.",
         CAH_RETENTION, priority=1),
    rule("promoting-interop", "Medicare Promoting Interoperability Program (42 CFR Part 495)",
          "federal", "in_force", "yes",
          "If the district participates in Medicare Promoting Interoperability, its certified health IT must protect ePHI and support patient access.",
          PI_PROTECT_EPHI, types=["user_auth", "audit_logging", "patient_access_retention"], priority=4),
    rule("preemption", "HIPAA preemption (45 CFR Part 160, subpart B)",
         "federal", "in_force", "yes",
         "HIPAA is a floor, not a ceiling; more stringent Texas privacy laws generally are not preempted.",
         PREEMPTION_MORE_STRINGENT, priority=2),
    rule("info-blocking", "ONC Information Blocking Regulations (45 CFR Part 171)",
         "federal", "in_force", "yes",
         "As a health care provider actor, the district may not engage in practices likely to interfere with access, exchange, or use of EHI except as required by law or covered by an exception.",
         IB_DEF, types=["patient_access_retention", "hipaa_privacy"], priority=3),
    rule("onc-cert", "ONC Health IT Certification Program (45 CFR Part 170)",
         "federal", "in_force", "unclear",
         "The district's vendors may use ONC-certified health IT; certification obligations fall on developers, while the district must understand the certified capabilities it relies on.",
         ONC_API_PATIENT, types=["patient_access_retention", "user_auth", "audit_logging"], priority=5),
    rule("ada-web", "ADA Title II Web Accessibility Rule (28 CFR 35.200)",
         "federal", "in_force", "yes",
         "The district is a public entity, and its web content and mobile apps must meet the title II accessibility requirements; the compliance dates were extended by the April 2026 IFR.",
         ADA_EXTENSION, types=["hipaa_privacy", "patient_access_retention"], priority=2),
    rule("hhs-504-web", "Section 504 Web Accessibility Rule (45 CFR 84.84)",
         "federal", "in_force", "yes",
         "The district receives HHS financial assistance, so the section 504 web and mobile accessibility requirements apply; the compliance dates were extended by the May 2026 IFR.",
         HHS504_EXTENSION, types=["hipaa_privacy", "patient_access_retention"], priority=2),
    rule("emiala", "EMTALA (42 CFR 489.24)",
         "federal", "in_force", "unclear",
         "If the hospital has an emergency department or dedicated emergency department, EMTALA imposes screening and stabilization duties; the policy document may not establish that fact.",
         EMTALA_SCREEN, priority=5),
    rule("tx-hb300", "Texas Medical Records Privacy Act (Tex. Health & Safety Code Chapter 181)",
         "texas_privacy_ai", "in_force", "yes",
         "The district is a covered entity under Texas HB 300 when it handles protected health information, and Chapter 181 imposes training, authorization, access, and enforcement duties.",
         TX_HB300_TRAIN, priority=1),
    rule("tx-breach", "Texas Identity Theft Enforcement and Protection Act (Tex. Bus. & Com. Code Chapter 521)",
         "texas_privacy_ai", "in_force", "yes",
         "The district conducts business in Texas and maintains computerized data containing sensitive personal information, so the breach notification and protection duties apply.",
         TX_BREACH_60, priority=1),
    rule("tx-pia", "Texas Public Information Act (Tex. Gov't Code Chapter 552)",
         "texas_local_government", "in_force", "yes",
         "The district is a governmental body subject to the Public Information Act, and PHI is not public information.",
         TX_PIA_PHI, priority=1),
    rule("tx-oma", "Texas Open Meetings Act (Tex. Gov't Code Chapter 551)",
         "texas_local_government", "in_force", "yes",
         "The district's governing body is a governmental body subject to the Open Meetings Act.",
         TX_OMA_NOTICE, priority=2),
    rule("tx-lg-records", "Texas Local Government Records Act (Tex. Loc. Gov't Code Chapters 201-205)",
         "texas_local_government", "in_force", "yes",
         "The district is a local government required to maintain a records management program and follow TSLAC retention schedules.",
         TX_LG_PROGRAM, priority=1),
    rule("tx-hd-general", "Texas hospital-district enabling statutes (Tex. Health & Safety Code Chapters 281-286)",
         "enabling_act", "in_force", "unclear",
         "Which chapter applies depends on the district's population and creation; the document may not identify the district's enabling act.",
         TX_HD_281_CREATE, priority=3),
    rule("tx-sdlc-eastland", "Eastland Memorial Hospital District enabling act (Tex. Spec. Dist. Local Laws Code Chapter 1023)",
         "enabling_act", "in_force", "unclear",
         "This chapter applies only if the district is the Eastland Memorial Hospital District, which the document may or may not identify.",
         EASTLAND_RESP, priority=4),
    rule("tx-sdlc-runnels", "Runnels County Hospital District enabling act (Tex. Spec. Dist. Local Laws Code Chapter 1072)",
         "enabling_act", "in_force", "unclear",
         "This chapter applies only if the district is the Runnels County Hospital District, and whether that district has been created is unverified.",
         RUNNELS_SUE, priority=4),
    rule("tx-sdlc-north-runnels", "North Runnels County Hospital District enabling act (Tex. Spec. Dist. Local Laws Code Chapter 1073)",
         "enabling_act", "in_force", "unclear",
         "This chapter applies only if the district is the North Runnels County Hospital District; subchapter H provides for a possible dissolution into a Runnels County Hospital District.",
         NR_SUE, priority=4),
    rule("tx-traiga", "Texas Responsible Artificial Intelligence Governance Act (Tex. Bus. & Com. Code Chapters 551-554)",
         "texas_privacy_ai", "in_force", "yes",
         "TRAIGA regulates developers and deployers of artificial intelligence systems in Texas, although its 'governmental entity' definition excludes hospital districts from certain provisions; health-care disclosure and antidiscrimination duties still matter.",
         TX_AI_HEALTH_DISCLOSE, types=["hipaa_privacy", "patient_access_retention"], priority=3),
    rule("tx-ai-gov", "Texas AI governance for local governments (Tex. Gov't Code Chapter 2054)",
         "texas_privacy_ai", "in_force", "yes",
         "The district is a local government and must adopt the state AI code of ethics and standards, train staff, and provide notices for certain public-facing or consequential AI systems.",
         TX_AI_CODE_ETHICS, types=["hipaa_privacy", "patient_access_retention"], priority=3),
    rule("tx-sb1188", "Texas electronic health record requirements (Tex. Health & Safety Code Chapter 183)",
         "texas_privacy_ai", "in_force", "yes",
         "The district is a covered entity that maintains electronic health records and must meet Texas storage, safeguard, access, prohibited-data, AI-disclosure, minor-access, and biological-sex documentation requirements.",
         TX_EHR_US_STORAGE, types=["hipaa_privacy", "patient_access_retention", "workstation_device"], priority=2),
    rule("tx-sb815", "Texas utilization review automated-decision prohibition (Tex. Ins. Code § 4201.156)",
         "texas_privacy_ai", "in_force", "unclear",
         "SB 815 applies to utilization review agents and insurers; the district is covered only if it acts in that role.",
         TX_UR_AUTOMATED, types=["hipaa_privacy", "incident_response"], priority=5),
    rule("tx-tdi-bulletin", "TDI Commissioner's Bulletin B-0003-26 (AI use by regulated entities)",
         "texas_privacy_ai", "guidance", "no",
         "The bulletin is addressed to TDI-regulated insurance entities, not a hospital district unless it operates as an issuer or other regulated entity.",
         TDI_AI_GUIDANCE, types=["hipaa_privacy"], priority=6),
    rule("tx-oag-pieces", "Texas Attorney General assurance of voluntary compliance with Pieces Technologies",
         "texas_privacy_ai", "settlement", "unclear",
         "The settlement binds the company involved, not the district, but it is a warning to purchasers of clinical AI to demand accurate claims and training.",
         OAG_PIECES_QUOTE, types=["hipaa_privacy", "patient_access_retention"], priority=6),
    rule("tx-mh-records", "Texas mental-health records law (Tex. Health & Safety Code Chapter 611)",
         "texas_privacy_ai", "in_force", "yes",
         "Chapter 611 governs confidentiality and access to mental-health records maintained by professionals.",
         TX_MH_ACCESS, types=["hipaa_privacy", "patient_access_retention"], priority=3),
    rule("tx-phys-priv", "Texas physician-patient confidentiality (Tex. Occ. Code Chapter 159)",
         "texas_privacy_ai", "in_force", "yes",
         "Physician-patient communications and records are confidential and subject to the release and retention rules in Chapter 159.",
         TX_PHYS_CONF, types=["hipaa_privacy", "patient_access_retention"], priority=3),
    rule("tx-minor-consent", "Texas minor-consent laws (Tex. Fam. Code Chapter 32)",
         "texas_privacy_ai", "in_force", "yes",
         "Texas law permits minors to consent to certain types of care, which affects how a hospital treats a parent or minor as a personal representative.",
         TX_MINOR_MEDICAL, types=["hipaa_privacy", "patient_access_retention"], priority=4),
]


# ---------------------------------------------------------------------------
# Finding generation
# ---------------------------------------------------------------------------

def match_requirement(req, doc):
    """
    Return (state, match) where state is 'consistent', 'conflict', or 'missing'.
    The state 'conflict' is only used for prohibition-type requirements.
    """
    for pat in req["patterns"]:
        for m in re.finditer(pat, doc, re.IGNORECASE):
            context = doc[max(0, m.start() - 100):m.end() + 100]
            negated = re.search(
                r"\b(?:not|no|never|without|prohibit(?:ed|s)?|does not|do not|may not|cannot)\b",
                context, re.IGNORECASE
            )
            if req["kind"] == "prohibition":
                return ("consistent" if negated else "conflict"), m
            if not negated:
                return "consistent", m
    return "missing", None


def find_value_violation(req, doc):
    for chk in req.get("value_checks", []):
        for m in re.finditer(chk["regex"], doc, re.IGNORECASE):
            try:
                value = int(m.group(1))
            except (IndexError, ValueError):
                continue
            bad = False
            if "max" in chk and value > chk["max"]:
                bad = True
            if "min" in chk and value < chk["min"]:
                bad = True
            if bad:
                return chk, m
    return None, None


def make_finding(seq, req, category, severity, plan_quote, analysis, citations,
                 needs_attorney):
    c = clean_citations(citations)
    fed, tx = split_citations(c)
    return {
        "id": "F%d" % seq,
        "topic": req["topic"],
        "plan_quote": plan_quote,
        "category": category,
        "severity": severity,
        "analysis": analysis,
        "federal_citations": fed,
        "texas_citations": tx,
        "recommended_action": req["action"] or "Update the policy to address this requirement.",
        "needs_attorney": needs_attorney,
    }


def build_findings(doc, detected):
    findings = []
    seq = 1
    for req in REQUIREMENTS:
        if not set(req["types"]) & set(detected):
            continue

        state, match = match_requirement(req, doc)

        # Explicit numeric limits are checked even if the topic sentence matched.
        chk, vm = find_value_violation(req, doc)
        if vm is not None:
            pq = quote_containing(doc, vm.start(), vm.end())
            analysis = chk.get("message", "A stated value appears to exceed the legal limit.")
            if len(analysis.split()) > 120:
                analysis = trim_text(analysis, 120)
            findings.append(make_finding(
                seq, req, chk.get("category", "conflict"),
                chk.get("severity", req["severity"]), pq, analysis,
                chk.get("cites", req["citations"]), True
            ))
            seq += 1
            continue

        if state == "consistent":
            pq = quote_containing(doc, match.start(), match.end())
            analysis = "The policy addresses %s and does not state a conflicting value in the reviewed text." % req["topic"]
            if req["summary"]:
                analysis += " " + req["summary"]
            if len(analysis.split()) > 120:
                analysis = trim_text(analysis, 120)
            findings.append(make_finding(
                seq, req, "consistent", "none", pq, analysis,
                req["citations"], False
            ))
            seq += 1
            continue

        if state == "conflict":
            pq = quote_containing(doc, match.start(), match.end())
            analysis = "The policy appears to permit conduct that the cited prohibition forbids with respect to %s." % req["topic"]
            if len(analysis.split()) > 120:
                analysis = trim_text(analysis, 120)
            findings.append(make_finding(
                seq, req, "conflict", req["severity"], pq, analysis,
                req["citations"], True
            ))
            seq += 1
            continue

        # Missing.
        if not req["critical"] and not req["category_if_missing"]:
            continue
        pq = quote_for_missing(doc, req)
        category = req["category_if_missing"] or "gap"
        severity = "low" if category == "applicability_question" else req["severity"]
        if category == "applicability_question":
            analysis = "The document does not resolve whether %s applies. %s" % (req["topic"], req["summary"])
        else:
            analysis = "The policy does not appear to address %s. %s" % (req["topic"], req["summary"])
        if len(analysis.split()) > 120:
            analysis = trim_text(analysis, 120)
        findings.append(make_finding(
            seq, req, category, severity, pq, analysis,
            req["citations"], req["needs_attorney"] or category == "applicability_question"
        ))
        seq += 1

    if not findings:
        # Always produce at least one finding, with an empty plan_quote only for an empty document.
        if not doc.strip():
            findings.append({
                "id": "F1",
                "topic": "Empty policy document",
                "plan_quote": "",
                "category": "gap",
                "severity": "low",
                "analysis": "The document is empty, so no policy type or requirement could be identified.",
                "federal_citations": [],
                "texas_citations": [],
                "recommended_action": "Provide the policy text to the checker.",
                "needs_attorney": False,
            })
        else:
            findings.append({
                "id": "F1",
                "topic": "Policy type not identified",
                "plan_quote": trim_text(doc),
                "category": "applicability_question",
                "severity": "low",
                "analysis": "The document does not match any of the eleven policy types maintained by the compliance office, so no type-specific legal cross-walk could be applied.",
                "federal_citations": [],
                "texas_citations": [],
                "recommended_action": "Classify the document as one of the eleven policy types or route it for manual review.",
                "needs_attorney": False,
            })
    return findings


# ---------------------------------------------------------------------------
# Main output
# ---------------------------------------------------------------------------

def build_rules(detected):
    out = []
    for r in sorted(RULES, key=lambda x: (x["priority"], x["key"])):
        if "*" not in r["types"] and not (set(r["types"]) & set(detected)):
            continue
        c = clean_citations([r["citation"]])
        if not c:
            continue
        out.append({
            "law": r["law"],
            "layer": r["layer"],
            "applies": r["applies"],
            "status": r["status"],
            "why": r["why"],
            "citation": c[0],
        })
    return out[:25]


def entity_analysis(doc):
    parts = []
    parts.append(
        "The entity is a Texas hospital district, a political subdivision of the State, operating a critical access hospital and rural health clinic."
    )
    parts.append(
        "Under HIPAA it is a covered entity if it transmits health information electronically in connection with a standard transaction, and its vendors handling PHI for it are business associates."
    )
    parts.append(
        "Under Texas law it is a local government for the Public Information Act, Open Meetings Act, and Local Government Records Act, and a public entity for ADA title II."
    )
    low = doc.lower()
    named = []
    if "eastland" in low:
        named.append("Eastland Memorial Hospital District (Chapter 1023)")
    if "north runnels" in low:
        named.append("North Runnels County Hospital District (Chapter 1073)")
    if "runnels" in low and "north runnels" not in low:
        named.append("Runnels County Hospital District (Chapter 1072)")
    if named:
        parts.append("The document identifies " + "; ".join(named) + "; confirm the current status and enabling act with counsel.")
    else:
        parts.append(
            "The document does not identify which hospital district or enabling act applies; Chapters 281, 282, 285, and 286 of the Health and Safety Code and a special-law chapter may be relevant depending on population and creation."
        )
    parts.append(
        "A federally assisted substance use disorder program would separately be a 42 CFR Part 2 program, and TRAIGA's 'governmental entity' definition expressly excludes hospital districts from some, but not all, of its provisions."
    )
    return " ".join(parts)


def doc_summary(doc, detected):
    if not doc.strip():
        return "The document is empty. No policy type was identified and no legal cross-walk could be applied."
    if not detected:
        return (
            "The document does not match any of the eleven policy types maintained by the compliance office. "
            "The checker therefore reports an applicability question rather than guessing a policy type. "
            "A human should classify the document before relying on any legal cross-walk."
        )
    labels = [TYPE_LABEL[d] for d in detected]
    return (
        "The document appears to be: %s. " % "; ".join(labels) +
        "It is approximately %d words long. " % len(doc.split()) +
        "The checker applied the embedded cross-walk for HIPAA, 42 CFR Part 2 where relevant, Texas privacy/AI, hospital-district, and local-government records law."
    )


ATTORNEY_REVIEW = [
    {
        "issue": "Proposed HIPAA Security Rule enhancements are not in force.",
        "why": "The Security Rule NPRM would impose new requirements for asset inventories, risk analysis, encryption, MFA, vulnerability management, incident response, contingency planning, business-associate verification, and compliance audits, but it remains a proposed rule. Do not represent these as current legal requirements.",
        "citations": clean_citations([PROP_SEC_RULE]),
    },
    {
        "issue": "Whether the district is a federally assisted SUD program subject to 42 CFR Part 2.",
        "why": "Part 2 applicability depends on whether the district provides SUD diagnosis, treatment, or referral and is federally assisted. If it applies, consent, redisclosure, patient rights, security, and breach rules are stricter and require Part 2-specific forms and workflows.",
        "citations": clean_citations([P2_USE_DISCLOSE, P2_SECURITY, P2_QSO]),
    },
    {
        "issue": "Which Texas hospital-district enabling act governs.",
        "why": "The specific statute may be one of the general chapters (281, 282, 285, or 286) or a special-law chapter such as Eastland or Runnels. The document may not identify the district, and the checker cannot assume one.",
        "citations": clean_citations([TX_HD_281_CREATE, TX_HD_282_CREATE, EASTLAND_RESP, NR_SUE]),
    },
    {
        "issue": "Whether AI systems used in care are 'patient care decision support tools' and how to mitigate discrimination.",
        "work": "",
        "why": "Section 155.210 requires reasonable efforts to identify tools that use race, color, national origin, sex, age, or disability and to mitigate discrimination. Whether a particular model is in scope, and what mitigation is reasonable, are fact-specific. TRAIGA and SB 1188 add disclosure and documentation duties.",
        "citations": clean_citations([S1557_AI_IDENTIFY, S1557_AI_MITIGATE, TX_AI_HEALTH_DISCLOSE, TX_EHR_AI_DISCLOSE]),
    },
    {
        "issue": "Whether SB 815's automated adverse-determination prohibition applies to the district.",
        "why": "SB 815 applies to utilization review agents and insurers. A hospital district is covered only if it acts in that role or operates a health plan subject to Chapter 4201.",
        "citations": clean_citations([TX_UR_AUTOMATED]),
    },
]

NOT_IN_CORPUS = [
    "Whether the district operates a federally assisted substance use disorder program, which determines 42 CFR Part 2 applicability.",
    "The district's specific enabling act, tax rate, board structure, and current managed-care or payer contracts.",
    "Whether the district participates in TEFCA or which ONC-certified health IT products it uses.",
    "The full text of WCAG 2.1 and of the ADA title II and section 504 web rules; the corpus contains the adopting rules, not the incorporated standards.",
    "Whether TDI has jurisdiction over any health plan the district operates.",
]


def main():
    if len(sys.argv) != 2:
        sys.stderr.write("Usage: python3 checker.py POLICY.md\n")
        sys.exit(2)

    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            doc = fh.read()
    except OSError as exc:
        sys.stderr.write("Unable to read %s: %s\n" % (path, exc))
        sys.exit(2)

    detected = detect_types(doc)
    findings = build_findings(doc, detected)
    rules = build_rules(detected)

    result = {
        "document_summary": doc_summary(doc, detected),
        "entity_type_analysis": entity_analysis(doc),
        "applicable_rules": rules,
        "findings": findings,
        "attorney_review": ATTORNEY_REVIEW,
        "not_in_corpus": NOT_IN_CORPUS,
        "disclaimer": (
            "Research tool output, not legal advice. It makes no compliance or certification claim. "
            "Every finding must be checked by qualified counsel against the official, current text of each law."
        ),
    }

    sys.stdout.write(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
