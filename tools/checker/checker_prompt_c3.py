"""Checker-generation prompt, version c3 (2026-12-12, after the c2 results were known). Differs from c2
(tools/checker/checker_prompt.py, unchanged) in exactly three ways:
 1. an eleventh policy type: patient access to records and records retention / destruction;
 2. a fixed SOURCE-ID TABLE (all ids exactly as in the corpus) and a rule that every citation uses an id from it;
 3. every finding must quote the district document text it relies on (plan_quote non-empty and verbatim; for a
    missing topic, quote the heading or sentence that shows the policy type or the place the topic is missing from).
Everything else (corpus, scope wording, program interface, schema, citation rules) is identical to c2. No policy text and
nothing from the answer key is given. NOTE: c3 was designed after c2's scores on the same key were seen, so that key is
no longer blind for c3."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import checker_prompt as c2  # noqa: E402

PROMPT_VERSION = "c3"
POLICY_TYPES = c2.POLICY_TYPES + ["patient access to health records and medical records retention / destruction policy"]
SCOPE = c2.SCOPE.replace("ten policy types", "eleven policy types")
SCOPE = SCOPE[:SCOPE.index("  1. ")] + "\n".join(f"  {i + 1}. {t}" for i, t in enumerate(POLICY_TYPES))

SYSTEM = c2.SYSTEM.replace(c2.SCOPE, SCOPE).replace("the ten policy types", "the eleven policy types").replace(
    "one of the ten types", "one of the eleven types").replace("one of the ten policy types", "one of the eleven policy types")
SYSTEM = SYSTEM.replace("which of the ten policy types", "which of the eleven policy types")
import re  # noqa: E402
assert not re.search(r"\bten\b", SYSTEM), "stale 'ten' in prompt"

_EXTRA = """- plan_quote rule (strict): EVERY finding, including consistent findings and findings about something missing, must
  carry a non-empty plan_quote copied verbatim from the input document (a short span, at most 40 words): the text the
  finding relies on. For a missing topic, quote the heading or sentence that shows which policy type this is, or the
  section where the topic should have been. Only if the document is empty may plan_quote be "".
- Source ids (strict): every citation's source_id must be copied character for character from the SOURCE ID TABLE below.
  The id includes its layer prefix (L1-, L2-, L3-, L4-); never shorten, re-prefix or invent one. The program must contain a
  literal copy of the table and, when it builds its output, must DROP (never raise on) any citation whose source_id is not
  in that copy. Every embedded quote must be a verbatim span of that source.
"""
_OLD = """- plan_quote must be copied verbatim from the input document (a short span), or "" if the finding is about something
  missing.
"""
assert _OLD in SYSTEM
SYSTEM = SYSTEM.replace(_OLD, "")
SYSTEM = SYSTEM.replace("OUTPUT OF checker.py:", _EXTRA + "\nOUTPUT OF checker.py:", 1)


def table(ids):
    return "SOURCE ID TABLE (the only valid source_id values)\n" + "\n".join(ids)


def build(corpus_text, ids):
    user = corpus_text + "\n\n" + table(ids) + "\n\nWrite checker.py now, following the PROGRAM INTERFACE exactly."
    return SYSTEM, user
