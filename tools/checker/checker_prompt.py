"""Checker-generation prompt, version c2 (2026-12-12 rewrite of the lost c1; same content as described in
docs/checker-evaluation.md): coding instructions + the whole corpus + a scope (a Texas hospital district with a
critical access hospital and a rural clinic, plus the names of ten policy types) + the program interface + the
output schema and citation rules of the analysis prompt. No policy text and nothing from any answer key."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "src"))
from prompt import SYSTEM as ANALYSIS_SYSTEM, DISCLAIMER  # noqa: E402

PROMPT_VERSION = "c2"
POLICY_TYPES = [
    "HIPAA privacy policies and procedures (privacy manual)", "business associate agreement",
    "workforce sanctions policy", "user identification and authentication policy", "audit logging and review policy",
    "workstation and device use policy", "breach notification policy", "security incident response policy",
    "data backup policy", "contingency planning (disaster recovery / emergency mode) policy",
]
SCOPE = ("The user is a Texas hospital district (a political subdivision created under the Texas Health and Safety Code "
         "and its enabling act) that operates a critical access hospital and a rural health clinic, is a HIPAA covered "
         "entity, may operate a federally assisted substance use disorder program, and is subject to the Public "
         "Information Act, Open Meetings Act and local-government records law. Its compliance office maintains these "
         "ten policy types:\n" + "\n".join(f"  {i + 1}. {t}" for i, t in enumerate(POLICY_TYPES)))

_out = ANALYSIS_SYSTEM[ANALYSIS_SYSTEM.index("CITATION RULES"):]
SYSTEM = f"""You are a senior Python engineer and regulatory researcher. Using ONLY the <CORPUS> below, write ONE
standalone Python 3 program, checker.py, that reviews a single district policy document and reports, with verbatim
citations, which legal requirements the policy meets, misses or gets wrong. The program must embed the legal knowledge
as data (requirements, the words or patterns that show a policy addresses them, and verbatim quotations from the corpus);
no model or network is used when it runs.

SCOPE
{SCOPE}

PROGRAM INTERFACE (strict)
- Usage: python3 checker.py POLICY.md   (Markdown or plain text, UTF-8).
- Write exactly ONE JSON object to standard output and nothing else; exit code 0 for any readable input, including an
  empty file or a document that is not one of the ten types (then report what you can and say so).
- Standard library only. No network, no subprocesses, no file reads other than the input document, no writes.
- Deterministic: the same input gives the same output. Must finish in well under 60 seconds.
- Detect which of the ten policy types the document is (it may be several) and check every requirement relevant to
  those types across all layers (federal, Texas privacy/AI, Texas local-government and records law). Flag values that
  are wrong (for example a deadline longer than the law allows), not only missing topics. Report what the policy gets
  right as "consistent" findings.
- Status discipline: requirements that come only from a PROPOSED rule must never be reported as current law; label
  them and put them in attorney_review or as low-severity notes. Final rules not yet effective must say so.
- plan_quote must be copied verbatim from the input document (a short span), or "" if the finding is about something
  missing.

OUTPUT OF checker.py: the same JSON object the cross-walk analyzer produces (schema and citation rules below). Every
citation in the program's data must be a verbatim quote from the cited corpus source; quotes are machine-checked.

{_out}

ANSWER FORMAT
Return the complete program in ONE fenced ```python code block. Nothing after it. Make it thorough: cover every
requirement in the corpus that bears on the ten policy types, with several citations each where the law has layers.
"""


def build(corpus_text):
    user = corpus_text + "\n\nWrite checker.py now, following the PROGRAM INTERFACE exactly."
    return SYSTEM, user
