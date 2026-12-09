"""STRONG retrieval baseline (dense + BM25 hybrid, cross-encoder rerank, optional agentic query planning).

Split of work:
- Box (this file): cut the corpus into overlapping, citation-tagged chunks (`export`), build the query sets,
  and turn the final ranking into a prompt that fits the token budget (`build_from_ranking`).
- Greydesk GPU (`tools/gd_retrieve.py`): BGE-M3 dense embeddings, BM25, reciprocal-rank fusion per query, then
  a bge-reranker-v2-m3 cross-encoder over each query's fused candidates. Its output is a ranked chunk list per query.

Chunking: each source is split into "units" (paragraphs, long ones cut to <=160 tokens). A chunk is a window of
consecutive units of about 512 tokens; the next window starts so that about 128 tokens overlap. Every chunk carries
source id, citation, status and the nearest section heading. When chunks are packed into the prompt, overlapping
or adjacent chunks of the same source are merged at the unit level, so overlap never costs budget twice and
contiguous text reads as contiguous.
"""
import json, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(__file__))
from prompt import SYSTEM, load_manifest, source_files, _attr
from retrieval import HEAD, _enc, _pieces

STRONG_VERSION = "s2"   # s2 = after Savant design review (see docs/savant-contributions.md)
CHUNK, OVERLAP, UNIT = 512, 128, 80


def units_and_chunks(layers=(1, 2, 3)):
    enc = _enc()
    man = load_manifest()
    units, chunks = [], []      # units: {sid, j (index within source), text, n, head}
    for f in source_files(layers):
        sid = os.path.basename(f)[:-3]
        text = open(f, encoding="utf-8").read()
        header, body = (text.split("\n---\n", 1) if "\n---\n" in text[:3000] else ("", text))
        heading, su = "", []
        if header.strip():   # file header (title, citation, version/status note): always sent with any excerpt
            su.append({"sid": sid, "j": 0, "text": header.strip(), "hdr": True,
                       "n": len(enc.encode(header.strip(), disallowed_special=())), "head": ""})
        for p in [p for p in re.split(r"\n\s*\n", body) if p.strip()]:
            first = p.strip().split("\n")[0]
            if HEAD.match(first):
                heading = first[:160]
            for piece in _pieces(p, enc, UNIT):
                su.append({"sid": sid, "j": len(su), "text": piece,
                           "n": len(enc.encode(piece, disallowed_special=())), "head": heading})
        units.extend(su)
        m = man.get(sid + ".md", {})
        a = 0
        while a < len(su):
            b, n = a, 0
            while b < len(su) and (n + su[b]["n"] <= CHUNK or b == a):
                n += su[b]["n"]; b += 1
            chunks.append({"cid": len(chunks), "sid": sid, "a": a, "b": b, "n": n, "head": su[a]["head"],
                           "citation": m.get("citation", ""), "status": m.get("status", ""),
                           "text": "\n\n".join(u["text"] for u in su[a:b])})
            if b >= len(su):
                break
            # next start: back off from b until ~OVERLAP tokens overlap (at least one unit of progress)
            nb, back = b, 0
            while nb - 1 > a and (back == 0 or back + su[nb - 1]["n"] <= OVERLAP):
                nb -= 1; back += su[nb]["n"]
            a = max(nb, a + 1)
    return units, chunks


def export(path, layers=(1, 2, 3)):
    units, chunks = units_and_chunks(layers)
    with open(path, "w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps({"cid": c["cid"], "sid": c["sid"], "head": c["head"], "citation": c["citation"],
                                 "status": c["status"], "n": c["n"], "text": c["text"],
                                 # what the embedder / reranker / BM25 see: citation tag + heading + text
                                 "embed_text": f'{c["citation"]} | {c["head"]}\n{c["text"]}'}, ensure_ascii=False) + "\n")
    return len(units), len(chunks)


def paragraph_queries(document_text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", document_text) if len(p.split()) >= 3]
    return [{"qid": f"p{i}", "text": p} for i, p in enumerate(paras)] + [{"qid": "doc", "text": document_text}]


QWEIGHT = {"doc": 0.5, "p": 0.7, "a": 1.5, "b": 2.0}   # set a priori (Savant review), never tuned on results


def qweight(qid):
    return QWEIGHT["doc"] if qid == "doc" else QWEIGHT.get(qid[0], 1.0)


def fuse(ranking, weights=None, k=60, depth=200):
    """ranking: {qid: [cid, ...] reranked}. Cross-query reciprocal-rank fusion -> ordered unique cids."""
    s = defaultdict(float)
    for qid, cids in ranking.items():
        w = (weights or {}).get(qid, qweight(qid))
        for r, cid in enumerate(cids[:depth], start=1):
            s[cid] += w / (k + r)
    return [c for c, _ in sorted(s.items(), key=lambda x: -x[1])]


def _assemble(selected_units, units_by_sid, chunk_meta, document_text, sid_rank=None):
    parts = ["<CORPUS>",
             "(Retrieval mode: each SOURCE below contains only the excerpts retrieved for this document, not the full text.)"]
    for sid in sorted(selected_units, key=lambda s: ((sid_rank or {}).get(s, 10**9), s)):   # most relevant source first
        js = sorted(selected_units[sid]); su = units_by_sid[sid]
        runs, cur = [], [js[0]]
        for j in js[1:]:
            if j == cur[-1] + 1: cur.append(j)
            else: runs.append(cur); cur = [j]
        runs.append(cur)
        inner = "\n\n[...]\n\n".join("\n\n".join(su[j]["text"] for j in r) for r in runs)
        m = chunk_meta[sid]
        parts.append(f'<SOURCE id="{sid}" citation="{_attr(m["citation"])}" status="{_attr(m["status"])}">\n{inner}\n</SOURCE>')
    parts.append("</CORPUS>")
    parts.append("<DOCUMENT>\n" + document_text + "\n</DOCUMENT>")
    parts.append("Produce the cross-walk for the DOCUMENT above as one JSON object, following the METHOD and CITATION RULES.")
    return "\n\n".join(parts)


def build_from_ranking(document_text, budget_tokens, ranking_path, layers=(1, 2, 3)):
    """ranking file: {"variant": ..., "queries": {qid: [cid,...]}, "weights": {...}} produced by gd_retrieve.py."""
    enc = _enc()
    R = json.load(open(ranking_path))
    units, chunks = units_and_chunks(layers)
    ubs = defaultdict(list)
    for u in units: ubs[u["sid"]].append(u)
    if R.get("chunks_total") is not None:
        assert R["chunks_total"] == len(chunks), "ranking was built from a different chunk export"
    meta = {}
    for c in chunks: meta.setdefault(c["sid"], c)
    order = fuse(R["queries"], R.get("weights"))
    sid_rank = {}
    for cid in order: sid_rank.setdefault(chunks[cid]["sid"], len(sid_rank))
    fixed = len(enc.encode(SYSTEM + document_text, disallowed_special=())) + 400
    excerpt_budget = budget_tokens - fixed
    cap = max(4000, int(0.15 * excerpt_budget))     # pass 1: no source may take >15% of the budget (diversity)
    sel, used, used_by, nchunks = defaultdict(set), 0, defaultdict(int), 0
    for capped in (True, False):                    # pass 2: fill what is left without the cap
        for cid in order:
            c = chunks[cid]; su = ubs[c["sid"]]
            new = [j for j in range(c["a"], c["b"]) if j not in sel[c["sid"]]]
            if not sel[c["sid"]] and su and su[0].get("hdr") and 0 not in new:
                new = [0] + new                     # first excerpt of a source brings its header
            if not new:
                continue
            cost = sum(su[j]["n"] + 2 for j in new) + (60 if not sel[c["sid"]] else 8)
            if capped and used_by[c["sid"]] and used_by[c["sid"]] + cost > cap:
                continue
            if used + cost > excerpt_budget:
                continue
            sel[c["sid"]].update(new); used += cost; used_by[c["sid"]] += cost; nchunks += 1
    sel = {k: v for k, v in sel.items() if v}
    user = _assemble(sel, ubs, meta, document_text, sid_rank)
    while sel and len(enc.encode(SYSTEM + user, disallowed_special=())) > budget_tokens:   # safety: trim largest source
        big = max(sel, key=lambda s: len(sel[s])); sel[big].discard(max(sel[big]))
        if not sel[big]: del sel[big]
        user = _assemble(sel, ubs, meta, document_text, sid_rank)
    info = {"strong_version": STRONG_VERSION, "variant": R.get("variant"), "budget_tokens": budget_tokens,
            "prompt_tokens": len(enc.encode(SYSTEM + user, disallowed_special=())),
            "chunks_total": len(chunks), "chunks_used": nchunks, "queries": len(R["queries"]),
            "sources_touched": len(sel), "models": R.get("models"), "ranking_file": os.path.basename(ranking_path)}
    return SYSTEM, user, sorted(sel), info


if __name__ == "__main__":
    nu, nc = export(sys.argv[1])
    print(f"units={nu} chunks={nc} -> {sys.argv[1]}")
