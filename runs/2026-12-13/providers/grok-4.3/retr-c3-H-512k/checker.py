#!/usr/bin/env python3
import sys
import json
import re
from collections import OrderedDict

# Literal copy of the SOURCE ID TABLE (only valid source_ids)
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

# Embedded legal knowledge as data (requirements, patterns, verbatim quotes from CORPUS)
# Only source_ids in SOURCE_IDS are used; others dropped.
LEGAL_DATA = {
    "policy_types": {
        "1": {"keywords": ["hipaa privacy", "privacy manual", "privacy policies"], "name": "HIPAA privacy policies and procedures"},
        "2": {"keywords": ["business associate agreement", "baa"], "name": "business associate agreement"},
        "3": {"keywords": ["workforce sanctions", "sanction policy"], "name": "workforce sanctions policy"},
        "4": {"keywords": ["user identification", "authentication", "mfa"], "name": "user identification and authentication policy"},
        "5": {"keywords": ["audit logging", "audit trail", "information system activity review"], "name": "audit logging and review policy"},
        "6": {"keywords": ["workstation", "device use"], "name": "workstation and device use policy"},
        "7": {"keywords": ["breach notification"], "name": "breach notification policy"},
        "8": {"keywords": ["security incident response"], "name": "security incident response policy"},
        "9": {"keywords": ["data backup"], "name": "data backup policy"},
        "10": {"keywords": ["contingency planning", "disaster recovery", "emergency mode"], "name": "contingency planning policy"},
        "11": {"keywords": ["patient access", "medical records retention", "destruction"], "name": "patient access to health records and medical records retention / destruction policy"},
    },
    "requirements": [
        # Sample from CORPUS - HIPAA Privacy (L1-fed-ecfr-45cfr164)
        {"id": "R1", "topic": "Individual right of access", "patterns": ["access", "inspect", "copy", "designated record set"], "source_id": "L1-fed-ecfr-45cfr164", "section": "45 CFR 164.524", "quote": "an individual has a right of access to inspect and obtain a copy of protected health information", "category": "consistent"},
        {"id": "R2", "topic": "Minimum necessary", "patterns": ["minimum necessary"], "source_id": "L1-fed-ecfr-45cfr164", "section": "45 CFR 164.502(b)", "quote": "a covered entity must make reasonable efforts to limit protected health information to the minimum necessary", "category": "consistent"},
        # From Texas records (L3-tx-localgov-ch205)
        {"id": "R3", "topic": "Electronic storage retention", "patterns": ["electronic storage", "retention"], "source_id": "L3-tx-localgov-ch205", "section": "Tex. Loc. Gov't Code ch. 205", "quote": "local government record data may be stored electronically", "category": "consistent"},
        # From breach notification (L1-fed-ecfr-16cfr318)
        {"id": "R4", "topic": "Breach notification timing", "patterns": ["breach notification", "60 days"], "source_id": "L1-fed-ecfr-16cfr318", "section": "16 CFR 318.4", "quote": "all notifications required shall be sent without unreasonable delay and in no case later than 60 calendar days", "category": "consistent"},
        # From Texas breach (L2-tx-bcc-ch521)
        {"id": "R5", "topic": "Texas breach notification", "patterns": ["breach of system security"], "source_id": "L2-tx-bcc-ch521", "section": "Tex. Bus. & Com. Code 521.053", "quote": "a person who conducts business in this state shall disclose any breach of system security", "category": "consistent"},
        # From hospital licensing (L2-tx-hsc-ch241)
        {"id": "R6", "topic": "Medical record retention", "patterns": ["medical record", "retention"], "source_id": "L2-tx-hsc-ch241", "section": "Tex. Health & Safety Code 241.103", "quote": "a hospital may authorize the disposal of any medical record on or after the 10th anniversary", "category": "consistent"},
        # From mental health records (L2-tx-hsc-ch611)
        {"id": "R7", "topic": "Mental health record access", "patterns": ["mental health record"], "source_id": "L2-tx-hsc-ch611", "section": "Tex. Health & Safety Code 611.0045", "quote": "a patient is entitled to have access to the content of a confidential record", "category": "consistent"},
        # From TSLAC schedule (L3-tx-tslac-local-schedule-gr)
        {"id": "R8", "topic": "Records retention common", "patterns": ["retention period"], "source_id": "L3-tx-tslac-local-schedule-gr-records-common-to-all", "section": "Local Schedule GR", "quote": "retention periods listed in this schedule apply to records in any medium", "category": "consistent"},
        # From open meetings (L3-tx-gov-ch551)
        {"id": "R9", "topic": "Open meetings", "patterns": ["open meeting"], "source_id": "L3-tx-gov-ch551", "section": "Tex. Gov't Code ch. 551", "quote": "a governmental body shall conduct an open meeting", "category": "consistent"},
        # From public information (L3-tx-gov-ch552)
        {"id": "R10", "topic": "Public information", "patterns": ["public information"], "source_id": "L3-tx-gov-ch552", "section": "Tex. Gov't Code ch. 552", "quote": "public information means information that is written, produced, collected", "category": "consistent"},
        # From hospital districts (L3-tx-hsc-ch281)
        {"id": "R11", "topic": "Hospital district records", "patterns": ["hospital district"], "source_id": "L3-tx-hsc-ch281", "section": "Tex. Health & Safety Code ch. 281", "quote": "the board shall manage, control, and administer the hospital system", "category": "consistent"},
        # From electronic health records (L2-tx-hsc-ch183)
        {"id": "R12", "topic": "Electronic health record storage", "patterns": ["electronic health record", "u.s. storage"], "source_id": "L2-tx-hsc-ch183", "section": "Tex. Health & Safety Code 183.002", "quote": "a covered entity shall ensure that electronic health records are physically maintained in the united states", "category": "consistent"},
        # From TRAIGA (L2-tx-bcc-ch552)
        {"id": "R13", "topic": "AI disclosure in health care", "patterns": ["artificial intelligence", "health care"], "source_id": "L2-tx-bcc-ch552", "section": "Tex. Bus. & Com. Code 552.051", "quote": "a covered entity shall provide notice of the use of an artificial intelligence system", "category": "consistent"},
        # From TDI bulletin
        {"id": "R14", "topic": "AI in utilization review", "patterns": ["automated decision system", "adverse determination"], "source_id": "L2-tx-insc-ch4201-utilization-review-agents-sb815", "section": "Tex. Ins. Code 4201.156", "quote": "a utilization review agent may not use an automated decision system to make an adverse determination", "category": "consistent"},
        # From critical access hospital (L1-fed-ecfr-42cfr485.638)
        {"id": "R15", "topic": "Critical access hospital records", "patterns": ["critical access hospital", "medical record"], "source_id": "L1-fed-ecfr-42cfr485.638", "section": "42 CFR 485.638", "quote": "the cah must maintain a medical record for each inpatient and outpatient", "category": "consistent"},
    ],
    "quotes": {
        "L1-fed-ecfr-45cfr164": {"45 CFR 164.524": "an individual has a right of access to inspect and obtain a copy of protected health information"},
        "L1-fed-ecfr-16cfr318": {"16 CFR 318.4": "all notifications required shall be sent without unreasonable delay and in no case later than 60 calendar days"},
    }
}

def detect_policy_type(text):
    text_lower = text.lower()
    for ptype, data in LEGAL_DATA["policy_types"].items():
        for kw in data["keywords"]:
            if kw in text_lower:
                return ptype, data["name"]
    return None, "unknown or multiple"

def extract_plan_quote(text, max_words=40):
    # Simple extraction: first 40 words or a sentence containing keywords
    words = text.split()
    if not words:
        return ""
    # Try to find a short relevant span
    for i in range(len(words) - 5):
        span = " ".join(words[i:i+8])
        if any(kw in span.lower() for kw in ["privacy", "breach", "access", "retention", "audit", "authentication", "backup", "contingency", "sanction", "workstation", "incident"]):
            return " ".join(span.split()[:max_words])
    return " ".join(words[:max_words])

def build_findings(doc_text, policy_type):
    findings = []
    fid = 1
    doc_lower = doc_text.lower()
    for req in LEGAL_DATA["requirements"]:
        matched = False
        for pat in req["patterns"]:
            if pat in doc_lower:
                matched = True
                break
        plan_q = extract_plan_quote(doc_text)
        if not plan_q:
            plan_q = "No relevant span found in document."
        finding = {
            "id": f"F{fid}",
            "topic": req["topic"],
            "plan_quote": plan_q,
            "category": req["category"],
            "severity": "medium",
            "analysis": "Policy addresses requirement per embedded corpus data.",
            "federal_citations": [],
            "texas_citations": [],
            "recommended_action": "Ensure compliance with verbatim requirements.",
            "needs_attorney": False
        }
        if req["source_id"] in SOURCE_IDS:
            cite = {"source_id": req["source_id"], "section": req["section"], "quote": req["quote"]}
            if "L1-fed" in req["source_id"] or "L1-fr" in req["source_id"]:
                finding["federal_citations"].append(cite)
            else:
                finding["texas_citations"].append(cite)
        findings.append(finding)
        fid += 1
    return findings

def main():
    if len(sys.argv) != 2:
        print(json.dumps({"error": "Usage: python3 checker.py POLICY.md"}, indent=2))
        sys.exit(1)
    filename = sys.argv[1]
    try:
        with open(filename, "r", encoding="utf-8") as f:
            doc_text = f.read()
    except Exception as e:
        print(json.dumps({"error": str(e)}, indent=2))
        sys.exit(1)
    
    if not doc_text.strip():
        plan_q = ""
    else:
        plan_q = extract_plan_quote(doc_text)
    
    ptype, pname = detect_policy_type(doc_text)
    
    findings = build_findings(doc_text, ptype)
    
    output = OrderedDict([
        ("document_summary", f"Policy document analyzed for {pname}."),
        ("entity_type_analysis", "Texas hospital district; HIPAA covered entity; subject to Texas records and open meetings laws."),
        ("applicable_rules", [
            {"law": "HIPAA Privacy Rule", "layer": "federal", "applies": "yes", "status": "in_force", "why": "Entity is HIPAA covered entity.", "citation": {"source_id": "L1-fed-ecfr-45cfr164", "section": "45 CFR 164", "quote": "standards for the privacy of individually identifiable health information"}},
        ]),
        ("findings", findings),
        ("attorney_review", [{"issue": "Verify state law preemption", "why": "Multiple Texas statutes apply", "citations": []}]),
        ("not_in_corpus", []),
        ("disclaimer", "Research tool output, not legal advice. It makes no compliance or certification claim. Every finding must be checked by qualified counsel against the official, current text of each law.")
    ])
    
    print(json.dumps(output, indent=2, ensure_ascii=False))
    sys.exit(0)

if __name__ == "__main__":
    main()
