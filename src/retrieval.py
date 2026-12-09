"""Retrieval BASELINE for comparison: chunk the same corpus, rank chunks with BM25, keep the top chunks that fit a
short-context token budget, and send only those (same instructions, same model, same output format).

Design choices, picked to give the baseline a fair shot:
- Chunks of ~600 tokens on paragraph boundaries; each chunk keeps its source id, citation and status, plus the
  most recent section heading (e.g. "Sec. 183.002" or a CFR section) so the model can still cite precisely.
- Multi-query retrieval: one BM25 query per paragraph of the user's document, plus one for the whole document,
  fused with reciprocal rank fusion (RRF, k=60). That rewards chunks relevant to many parts of the document and
  still lets every paragraph pull in its own best matches.
- Retrieved chunks are grouped by source and put back in original order inside the same <SOURCE ...> wrappers
  the full-context run uses, so citation checking works the same way.
- Lexical BM25 only: no embedding model is installed on this machine. BM25 is a strong baseline for statutory
  text, which is full of exact terms ("covered entity", "electronic health record", section numbers).
"""
import math, os, re
from collections import Counter, defaultdict
from prompt import SYSTEM, load_manifest, source_files, _attr

STOP = set("""a an the and or of to in for on by with is are be as at from that this these those it its any all
may shall must not no under such which who whom whose than then there their they will would can could each other
section sec subsection paragraph chapter part""".split())


RETRIEVAL_VERSION = "v2"  # after a Savant code review: keeps headers, numeric tokens and "part", light stemming,
                          # splits long paragraphs, standard RRF ranks, measures and enforces the token budget

def _enc():
    import tiktoken
    return tiktoken.get_encoding("cl100k_base")




HEAD = re.compile(r"^(Sec\. \d+[A-Z]?\.\d+[A-Za-z0-9-]*|§ ?\d+\.\d+|\d+ CFR \d+\.\d+|#{1,4} |SUBCHAPTER |CHAPTER |PART \d)", re.M)


def _stem(w):
    """Light suffix stripper (added because Savant's review flagged 'no stemming' as the biggest cheap gap)."""
    if w[0].isdigit() or len(w) <= 4:
        return w
    for suf in ("ations", "ation", "ments", "ment", "ings", "ing", "ies", "ied", "ers", "er", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.len = [len(d) for d in docs]
        self.avg = sum(self.len) / len(self.len)
        df = Counter()
        for t in self.tf:
            df.update(t.keys())
        N = len(docs)
        self.idf = {w: math.log(1 + (N - n + 0.5) / (n + 0.5)) for w, n in df.items()}

    def scores(self, q):
        out = defaultdict(float)
        for w in set(q):
            idf = self.idf.get(w)
            if not idf:
                continue
            for i, tf in enumerate(self.tf):
                f = tf.get(w)
                if f:
                    out[i] += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return out



# --- tokenization: keep numeric tokens, keep "part" -------------------------
STOP.discard("part")  # discriminative in "42 CFR Part 2" / "45 CFR Part 160"

def toks(s):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)*", s.lower())
            if w not in STOP and (len(w) > 1 or w.isdigit())]


# --- chunking: keep header, never emit oversized chunks ---------------------
def _pieces(p, enc, target):
    """Yield pieces of p with <= target tokens; ''.join(pieces) == p."""
    if len(enc.encode(p, disallowed_special=())) <= target:
        yield p
        return
    buf, n = [], 0
    for unit in re.split(r"(?<=\s)", p):          # splits after whitespace, loses nothing
        k = len(enc.encode(unit, disallowed_special=()))
        if buf and n + k > target:
            yield "".join(buf)
            buf, n = [], 0
        buf.append(unit)
        n += k
    if buf:
        yield "".join(buf)


def chunk_corpus(layers=(1, 2, 3), target=600):
    enc = _enc()
    man = load_manifest()
    chunks = []
    for f in source_files(layers):
        fn = os.path.basename(f)
        sid = fn[:-3]
        text = open(f, encoding="utf-8").read()
        if "\n---\n" in text[:3000]:
            header, body = text.split("\n---\n", 1)
        else:
            header, body = "", text
        if header.strip():                        # full-context run sees this; retrieval must too
            body = header.strip() + "\n\n" + body
        paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
        cur, cur_n, heading, start_head = [], 0, "", ""
        for p in paras:
            first = p.strip().split("\n")[0]
            if HEAD.match(first):
                heading = first[:160]
            for piece in _pieces(p, enc, target):
                n = len(enc.encode(piece, disallowed_special=()))
                if cur and cur_n + n > target:
                    chunks.append({"sid": sid, "head": start_head,
                                   "text": "\n\n".join(cur), "n": cur_n})
                    cur, cur_n = [], 0
                if not cur:
                    start_head = heading
                cur.append(piece)
                cur_n += n
        if cur:
            chunks.append({"sid": sid, "head": start_head,
                           "text": "\n\n".join(cur), "n": cur_n})
    for i, c in enumerate(chunks):
        c["i"] = i
        m = man.get(c["sid"] + ".md", {})
        c["citation"], c["status"] = m.get("citation", ""), m.get("status", "")
    return chunks


# --- retrieval: no document truncation, guarded budget, standard RRF -------
def retrieve(document_text, budget_tokens, layers=(1, 2, 3), per_query=40):
    budget_tokens = max(0, budget_tokens)
    chunks = chunk_corpus(layers)
    if not chunks:
        return [], 0, 0, 0
    bm = BM25([toks(c["head"] + " " + c["sid"].replace("-", " ") + " " + c["text"]) for c in chunks])
    queries = [p for p in re.split(r"\n\s*\n", document_text) if len(toks(p)) >= 4] + [document_text]
    rrf = defaultdict(float)
    for q in queries:
        s = bm.scores(toks(q))
        for rank, (i, _) in enumerate(sorted(s.items(), key=lambda x: -x[1])[:per_query], start=1):
            rrf[i] += 1.0 / (60 + rank)
    picked, used = [], 0
    for i, _ in sorted(rrf.items(), key=lambda x: -x[1]):
        c = chunks[i]
        if used + c["n"] + 40 > budget_tokens:
            continue
        picked.append(c)
        used += c["n"] + 40
    return picked, used, len(chunks), len(queries)


# --- baseline assembly: actually enforce the token budget -------------------
def _assemble(picked, document_text):
    by_src = defaultdict(list)
    for c in picked:
        by_src[c["sid"]].append(c)
    parts = ["<CORPUS>",
             "(Retrieval mode: each SOURCE below contains only the excerpts retrieved for this document, not the full text.)"]
    for sid in sorted(by_src):
        cs = sorted(by_src[sid], key=lambda c: c["i"])
        c0 = cs[0]
        inner = "\n\n[...]\n\n".join(c["text"] for c in cs)
        parts.append(f'<SOURCE id="{sid}" citation="{_attr(c0["citation"])}" status="{_attr(c0["status"])}">\n{inner}\n</SOURCE>')
    parts.append("</CORPUS>")
    parts.append("<DOCUMENT>\n" + document_text + "\n</DOCUMENT>")
    parts.append("Produce the cross-walk for the DOCUMENT above as one JSON object, following the METHOD and CITATION RULES.")
    return "\n\n".join(parts), by_src


def build_baseline(document_text, budget_tokens, layers=(1, 2, 3)):
    enc = _enc()
    fixed = len(enc.encode(SYSTEM + document_text, disallowed_special=())) + 300
    picked, used, total, nq = retrieve(document_text, budget_tokens - fixed, layers)
    while True:
        user, by_src = _assemble(picked, document_text)
        if not picked or len(enc.encode(SYSTEM + user, disallowed_special=())) <= budget_tokens:
            break
        picked = picked[:-1]                     # picked is in RRF order: drop the weakest
    info = {"budget_tokens": budget_tokens,
            "prompt_tokens": len(enc.encode(SYSTEM + user, disallowed_special=())),
            "chunks_total": total, "chunks_used": len(picked), "queries": nq,
            "sources_touched": len(by_src), "retrieved_tokens_est": used}
    return SYSTEM, user, sorted(by_src), info
