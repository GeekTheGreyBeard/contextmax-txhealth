"""Runs on the GPU machine (no API key, no network calls except the one-time model download).
Dense (BGE-M3) + BM25 hybrid with reciprocal-rank fusion per query, then a bge-reranker-v2-m3 cross-encoder.

usage: python gd_retrieve.py chunks.jsonl queries.json OUT.json [--cand 150]
queries.json: {"variant": name, "queries": [{"qid":..., "text":..., "sources": [sid,...] (optional)}]}
"""
import argparse, hashlib, json, math, os, re, sys, time
from collections import Counter, defaultdict
import numpy as np

DENSE, RERANK = "BAAI/bge-m3", "BAAI/bge-reranker-v2-m3"
STOP = set("""a an the and or of to in for on by with is are be as at from that this these those it its any all
may shall must not no under such which who whom whose than then there their they will would can could each other
section sec subsection paragraph chapter""".split())

def _stem(w):
    if w[0].isdigit() or len(w) <= 4: return w
    for suf in ("ations", "ation", "ments", "ment", "ings", "ing", "ies", "ied", "ers", "er", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4: return w[: -len(suf)]
    return w

def toks(s):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)*", s.lower()) if w not in STOP and (len(w) > 1 or w.isdigit())]

class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.post = defaultdict(list); N = len(docs)
        self.len = np.array([len(d) for d in docs], float); avg = self.len.mean()
        for i, d in enumerate(docs):
            for w, f in Counter(d).items(): self.post[w].append((i, f))
        self.idf = {w: math.log(1 + (N - len(p) + 0.5) / (len(p) + 0.5)) for w, p in self.post.items()}
        self.norm = k1 * (1 - b + b * self.len / avg); self.k1 = k1; self.N = N
    def scores(self, q):
        s = np.zeros(self.N)
        for w in set(q):
            for i, f in self.post.get(w, ()):
                s[i] += self.idf[w] * f * (self.k1 + 1) / (f + self.norm[i])
        return s

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("chunks"); ap.add_argument("queries"); ap.add_argument("out")
    ap.add_argument("--cand", type=int, default=400); ap.add_argument("--keep", type=int, default=200)
    a = ap.parse_args()
    import torch
    from sentence_transformers import SentenceTransformer, CrossEncoder
    C = [json.loads(l) for l in open(a.chunks, encoding="utf-8")]
    texts = [c["embed_text"] for c in C]
    sid = np.array([c["sid"] for c in C])
    cache = f"{a.chunks}.{hashlib.sha1(open(a.chunks, 'rb').read()).hexdigest()[:16]}.bge-m3.npy"
    t0 = time.time()
    emb = SentenceTransformer(DENSE, device="cuda", model_kwargs={"torch_dtype": torch.float16}); emb.max_seq_length = 1024
    if os.path.exists(cache):
        E = np.load(cache)
    else:
        E = emb.encode(texts, batch_size=16, normalize_embeddings=True, show_progress_bar=False, convert_to_numpy=True).astype(np.float32)
        np.save(cache, E)
    t_embed = time.time() - t0
    bm = BM25([toks(c["text"]) for c in C])          # BM25 on the chunk text only (prefix would inflate scores)
    Q = json.load(open(a.queries))
    qs = Q["queries"]
    emb.max_seq_length = 8192                          # queries: no truncation
    QE = emb.encode([q["text"] for q in qs], batch_size=8, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
    del emb; torch.cuda.empty_cache()
    rr = CrossEncoder(RERANK, device="cuda", max_length=2048, model_kwargs={"torch_dtype": torch.float16})
    out, hybrid, scores = {}, {}, {}
    t1 = time.time()
    for q, qe in zip(qs, QE):
        mask = np.isin(sid, q["sources"]) if q.get("sources") else np.ones(len(C), bool)
        def fused(m):
            d = E @ qe; d[~m] = -9; b = bm.scores(toks(q["text"])); b[~m] = -1
            f = defaultdict(float)
            for arr in (d, b):
                for r, i in enumerate(np.argsort(-arr)[: a.cand], start=1):
                    if m[i]: f[int(i)] += 1 / (60 + r)
            return [i for i, _ in sorted(f.items(), key=lambda x: -x[1])][: a.cand]
        cand = fused(mask)
        if q.get("sources"):                      # source-targeted query: also search the whole corpus
            seen = set(cand); cand += [i for i in fused(np.ones(len(C), bool)) if i not in seen][: a.cand // 2]
        hybrid[q["qid"]] = cand
        qtext = q["text"][:1200]                  # long query: keep its head so the passage is not truncated
        sc = rr.predict([(qtext, texts[i]) for i in cand], batch_size=32, show_progress_bar=False)
        order = np.argsort(-sc)[: a.keep]
        out[q["qid"]] = [cand[i] for i in order]; scores[q["qid"]] = [round(float(sc[i]), 4) for i in order]
    json.dump({"variant": Q["variant"], "models": {"dense": DENSE, "reranker": RERANK, "bm25": "k1=1.2 b=0.75",
               "fusion": "RRF k=60 (dense top-%d + BM25 top-%d)" % (a.cand, a.cand)},
               "chunks_total": len(C), "cand": a.cand, "keep": a.keep, "queries": out, "hybrid_no_rerank": hybrid, "scores": scores, "weights": Q.get("weights"),
               "timing_s": {"embed_corpus": round(t_embed, 1), "query+rerank": round(time.time() - t1, 1)},
               "gpu": torch.cuda.get_device_name(0)}, open(a.out, "w"))
    print(Q["variant"], len(qs), "queries", {"embed_corpus_s": round(t_embed, 1), "rerank_s": round(time.time() - t1, 1)})

if __name__ == "__main__":
    main()
