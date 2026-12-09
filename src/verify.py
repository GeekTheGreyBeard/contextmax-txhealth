"""Mechanical citation check: does each quoted passage actually appear in the cited corpus source?

exact  = the quote appears verbatim after normalizing whitespace, case, curly quotes, dashes and markdown;
near   = >= 80% of the quote's 5-word sequences appear in that source (minor copy differences);
absent = neither (treat as a false or invented quote);
bad_source = source_id is not a corpus file.
Section check: the section number(s) cited (e.g. 183.002, 164.404) occur somewhere in that source.
"""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cache = {}


def norm(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2014", "-").replace("\u2013", "-").replace("\u00a0", " ").replace("\u00ad", "")
    s = re.sub(r"[*_`#>|]", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def words(s):
    return re.findall(r"[a-z0-9§.'()-]+", norm(s))


def source_text(sid):
    if sid not in _cache:
        p = os.path.join(ROOT, "corpus", sid + ".md")
        if not os.path.exists(p):
            p2 = os.path.join(ROOT, "corpus", sid)
            p = p2 if os.path.exists(p2) else None
        if p is None:
            _cache[sid] = None
        else:
            t = open(p, encoding="utf-8").read()
            w = words(t)
            _cache[sid] = (norm(t), set(tuple(w[i:i + 5]) for i in range(len(w) - 4)))
    return _cache[sid]


def check_quote(sid, quote):
    st = source_text(sid.strip().removesuffix(".md"))
    if st is None:
        return "bad_source", 0.0
    full, grams = st
    q = norm(quote).strip(' ."\'')
    if q and q in full:
        return "exact", 1.0
    w = words(quote)
    g = [tuple(w[i:i + 5]) for i in range(len(w) - 4)]
    if not g:
        return ("exact", 1.0) if q and q in full else ("absent", 0.0)
    cov = sum(1 for x in g if x in grams) / len(g)
    return ("near" if cov >= 0.8 else "absent"), round(cov, 2)


def check_section(sid, section):
    st = source_text(sid.strip().removesuffix(".md"))
    if st is None:
        return False
    nums = re.findall(r"\d+\.\d+[a-z]?", section)
    if not nums:
        return None
    return all(n.lower() in st[0] for n in nums)


def verify_result(result, document_text):
    """Annotate every citation in place with 'check' and return summary counts."""
    doc_n = norm(document_text)
    counts = {"exact": 0, "near": 0, "absent": 0, "bad_source": 0, "section_mismatch": 0, "total": 0}
    problems = []

    def do(c, where):
        status, cov = check_quote(c["source_id"], c["quote"])
        sec = check_section(c["source_id"], c["section"])
        c["check"] = {"quote": status, "coverage": cov, "section_found": sec}
        counts[status] += 1
        counts["total"] += 1
        if sec is False:
            counts["section_mismatch"] += 1
        if status in ("absent", "bad_source") or sec is False:
            problems.append({"where": where, "source_id": c["source_id"], "section": c["section"],
                             "quote": c["quote"], "check": c["check"]})

    for r in result.get("applicable_rules", []):
        do(r["citation"], f"applicable_rules: {r['law']}")
    for f in result.get("findings", []):
        for c in f.get("federal_citations", []) + f.get("texas_citations", []):
            do(c, f"finding {f['id']}")
        pq = norm(f.get("plan_quote", "")).strip(' ."\'')
        f["plan_quote_check"] = "exact" if pq and pq in doc_n else "not_verbatim"
    for a in result.get("attorney_review", []):
        for c in a.get("citations", []):
            do(c, f"attorney_review: {a['issue'][:60]}")
    plan_bad = sum(1 for f in result.get("findings", []) if f.get("plan_quote_check") != "exact")
    return {"citations": counts, "plan_quotes_not_verbatim": plan_bad, "problems": problems}
