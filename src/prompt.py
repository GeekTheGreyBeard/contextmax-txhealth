"""Builds the ONE long-context request: instructions + full corpus (stable source labels) + user document.

No network, no credentials. Shared by src/analyze.py (live call) and src/build_prompt.py (offline dry run).
"""
import glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS = os.path.join(ROOT, "corpus")
PROMPT_VERSION = "v2"

DISCLAIMER = ("Research tool output, not legal advice. It makes no compliance or certification claim. "
              "Every finding must be checked by qualified counsel against the official, current text of each law.")

SYSTEM = """You are a regulatory research assistant producing a CITED cross-walk for a Texas hospital district.

INPUTS
- <CORPUS> holds the complete source material: federal rules (HIPAA, 42 CFR Part 2, ONC/ASTP health IT and
  information blocking, CMS interoperability), Texas privacy and AI-in-health-care statutes, Texas
  hospital-district, open-government and records law, and district enabling acts. Each source is wrapped in
  <SOURCE id="..." citation="..." status="..."> and its id is stable. Use ONLY the corpus; do not rely on
  memory of the law. Statute text in the corpus overrides anything you remember.
- <DOCUMENT> is the user's document (a policy, contract, or plan). It is the thing being reviewed, not law.

METHOD (do all of this before answering)
1. Identify the entity type the document concerns (e.g., a hospital district = political subdivision /
   governmental unit that also operates as a health care provider and HIPAA covered entity).
2. For each law that might apply, read its DEFINITIONS and scope sections and decide whether this entity
   and activity is actually covered. Look for definitions that expressly include or EXCLUDE this kind of
   entity, and say so with a quote. An applicability doubt is itself a finding.
3. Go through the document statement by statement. For every practice it describes (storage location,
   vendor access, disclosure to patients, clinician review of AI output, training, minors and parental
   access, retention and destruction, ownership of records and public-information requests, how the
   governing body approves things, breach notification, special categories of records such as substance
   use disorder or mental health, secondary use of data), compare it against EVERY layer: federal, Texas
   privacy/AI, Texas local-government and records law, and the enabling act.
4. Classify each finding:
   - "texas_stricter": federal law is satisfied (or silent) but Texas law requires more or something different;
   - "conflict": the document, or federal vs Texas law, cannot both be satisfied as written;
   - "gap": the document fails a requirement (any layer) that is not just a stricter-state point;
   - "overlap": federal and Texas both apply and point the same way;
   - "consistent": the document's practice appears consistent with the cited rule;
   - "applicability_question": whether a rule reaches this entity/activity is genuinely unclear.
5. Status discipline: mark anything PROPOSED (not law), FINAL BUT NOT YET EFFECTIVE, withdrawn, guidance,
   or a settlement as such, using the status attribute and the source text. Prefer codified statute text
   (Texas code chapters) over enrolled bill text when both are present.

CITATION RULES (strict; every quote is machine-checked against the corpus afterward)
- Every citation gives: source_id (exactly as in the SOURCE id attribute), section (e.g., "Sec. 183.002(a)"
  or "45 CFR 164.404(b)"), and quote.
- quote must be copied VERBATIM from that source: contiguous words, same spelling and punctuation, 8 to 40
  words, no ellipses, no paraphrase, no added brackets. If you cannot quote it exactly, do not cite it.
- Never cite a section that is not in the corpus. If the corpus does not answer a question, put it in
  not_in_corpus instead of guessing.
- plan_quote must be copied verbatim from the DOCUMENT.

OUTPUT
Return ONE JSON object and nothing else (no markdown fences, no text before or after), with keys in this order:
{
 "document_summary": "2-4 sentences",
 "entity_type_analysis": "who the entity is and which laws' definitions include or exclude it, with reasons",
 "applicable_rules": [ {"law": "...", "layer": "federal|texas_privacy_ai|texas_local_government|enabling_act",
     "applies": "yes|no|unclear", "status": "in_force|final_not_yet_effective|proposed|withdrawn|guidance|settlement",
     "why": "one sentence", "citation": CITE} ],
 "findings": [ {"id": "F1", "topic": "...", "plan_quote": "verbatim from DOCUMENT",
     "category": "texas_stricter|conflict|gap|overlap|consistent|applicability_question",
     "severity": "high|medium|low|none", "analysis": "at most 120 words",
     "federal_citations": [CITE, ...], "texas_citations": [CITE, ...],
     "recommended_action": "one or two sentences", "needs_attorney": true|false} ],
 "attorney_review": [ {"issue": "...", "why": "...", "citations": [CITE, ...]} ],
 "not_in_corpus": ["..."],
 "disclaimer": "..."
}
where CITE = {"source_id": "...", "section": "...", "quote": "verbatim, 8-40 words"}.
Cover every material practice in the document, including what it gets RIGHT (as "consistent" findings);
typically 15-30 findings and 10-25 applicable_rules. Put anything needing a lawyer's judgment in
attorney_review with the reason. Use plain JSON strings (escape quotes and newlines). Set disclaimer to exactly:
""" + DISCLAIMER

CITE = {"type": "object", "additionalProperties": False,
        "required": ["source_id", "section", "quote"],
        "properties": {"source_id": {"type": "string"}, "section": {"type": "string"}, "quote": {"type": "string"}}}

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["document_summary", "entity_type_analysis", "applicable_rules", "findings",
                 "attorney_review", "not_in_corpus", "disclaimer"],
    "properties": {
        "document_summary": {"type": "string"},
        "entity_type_analysis": {"type": "string"},
        "applicable_rules": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["law", "layer", "applies", "status", "why", "citation"],
            "properties": {
                "law": {"type": "string"},
                "layer": {"type": "string", "enum": ["federal", "texas_privacy_ai", "texas_local_government", "enabling_act"]},
                "applies": {"type": "string", "enum": ["yes", "no", "unclear"]},
                "status": {"type": "string", "enum": ["in_force", "final_not_yet_effective", "proposed", "withdrawn", "guidance", "settlement"]},
                "why": {"type": "string"},
                "citation": CITE}}},
        "findings": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["id", "topic", "plan_quote", "category", "severity", "analysis",
                         "federal_citations", "texas_citations", "recommended_action", "needs_attorney"],
            "properties": {
                "id": {"type": "string"},
                "topic": {"type": "string"},
                "plan_quote": {"type": "string"},
                "category": {"type": "string", "enum": ["texas_stricter", "conflict", "gap", "overlap", "consistent", "applicability_question"]},
                "severity": {"type": "string", "enum": ["high", "medium", "low", "none"]},
                "analysis": {"type": "string"},
                "federal_citations": {"type": "array", "items": CITE},
                "texas_citations": {"type": "array", "items": CITE},
                "recommended_action": {"type": "string"},
                "needs_attorney": {"type": "boolean"}}}},
        "attorney_review": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["issue", "why", "citations"],
            "properties": {"issue": {"type": "string"}, "why": {"type": "string"},
                           "citations": {"type": "array", "items": CITE}}}},
        "not_in_corpus": {"type": "array", "items": {"type": "string"}},
        "disclaimer": {"type": "string"},
    },
}


def load_manifest():
    return {e["file"]: e for e in json.load(open(os.path.join(CORPUS, "manifest.json"), encoding="utf-8"))}


def corpus_set():
    """CONTEXTMAX_CORPUS=base -> only the files of the earlier 2.09M corpus (manifest set 'base'); default: all files."""
    return os.environ.get("CONTEXTMAX_CORPUS", "all")


def in_set(entry):
    return corpus_set() != "base" or entry.get("set", "base") == "base"


def source_files(layers):
    man = load_manifest()
    files = []
    for layer in layers:
        files += [f for f in sorted(glob.glob(os.path.join(CORPUS, f"L{layer}-*.md")))
                  if in_set(man.get(os.path.basename(f), {}))]
    return files


def _attr(s):
    return str(s).replace('"', "'").replace("\n", " ")


def build(document_text, layers=(1, 2, 3)):
    """Return (system_text, user_text, source_ids)."""
    man = load_manifest()
    parts, ids = ["<CORPUS>"], []
    for f in source_files(layers):
        fn = os.path.basename(f)
        sid = fn[:-3]
        m = man.get(fn, {})
        ids.append(sid)
        parts.append(f'<SOURCE id="{sid}" citation="{_attr(m.get("citation", ""))}" status="{_attr(m.get("status", ""))}">\n'
                     f'{open(f, encoding="utf-8").read()}\n</SOURCE>')
    parts.append("</CORPUS>")
    parts.append("<DOCUMENT>\n" + document_text + "\n</DOCUMENT>")
    parts.append("Produce the cross-walk for the DOCUMENT above as one JSON object, following the METHOD and CITATION RULES.")
    return SYSTEM, "\n\n".join(parts), ids
