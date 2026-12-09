#!/usr/bin/env python3
"""Re-download the PUBLIC corpus sources (layers 1-3) from official URLs into raw/.

Then run `python tools/build_corpus.py` (from the repo root) to rebuild corpus/ + MANIFEST.md.

- No credentials, no accounts, no API keys. Plain HTTPS GETs to public government sites
  (eCFR, Federal Register, Texas Legislature) plus two pages that are only available as
  agency web pages (TDI bulletin, Texas OAG press release) and a mirror of two TAC rules
  (Cornell LII; the official Texas SOS TAC site did not answer automated requests).
- Layer 4 (the hospital districts' own web pages) is intentionally NOT fetched here:
  that text stays local; see docs/district-links.md.
- eCFR text is pinned to a point-in-time date (default 2026-12-07) so the corpus is reproducible.

Usage:
    python tools/fetch_corpus.py                 # everything (layers 1-3)
    python tools/fetch_corpus.py --only ecfr fr  # subsets: ecfr fr tx bills agency
    python tools/fetch_corpus.py --raw /tmp/raw  # write somewhere else
"""
import argparse, gzip, json, os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
UA = "contextmax-txhealth corpus fetcher (research; contact via repo)"

ECFR = [  # (raw filename, title, query)
    ("ecfr_t45_p160.xml", 45, "part=160"),
    ("ecfr_t45_p164.xml", 45, "part=164"),
    ("ecfr_t45_p170.xml", 45, "part=170"),
    ("ecfr_t45_p171.xml", 45, "part=171"),
    ("ecfr_t42_p2.xml", 42, "part=2"),
    ("ecfr_t42_s482.13.xml", 42, "part=482&section=482.13"),
    ("ecfr_t42_s482.24.xml", 42, "part=482&section=482.24"),
    ("ecfr_t42_s485.638.xml", 42, "part=485&section=485.638"),
]
FR_DOCS = ["2026-23429", "2026-21943", "2025-23896", "2023-28857", "2024-02519", "2024-29163",
           "2024-29683", "2025-23890", "2024-00895", "2024-30983", "2025-14681", "2026-15833"]
FR_EXTRACT_MD = ["2025-14681", "2026-15833"]  # build_corpus.py extracts sections from these as markdown
TX = [("HS", c) for c in ("181", "182", "183", "241", "311", "313", "611", "281", "282", "285", "286")] + \
     [("BC", c) for c in ("521", "541", "551", "552", "553", "554")] + \
     [("IN", "4201"), ("IN", "1217"), ("GV", "2054"), ("GV", "2063"), ("GV", "551"), ("GV", "552"),
      ("OC", "159"), ("PE", "16"), ("LG", "201"), ("LG", "203"), ("LG", "205"),
      ("SD", "1023"), ("SD", "1072"), ("SD", "1073")]
BILLS = {"SB1188": "SB01188F", "HB149": "HB00149F", "SB815": "SB00815F"}
AGENCY = [
    ("tx/reg/b0003.html", "https://www.tdi.texas.gov/Bulletins/2026/b-0003-26.html"),
    ("tx/reg/ag_pieces.html", "https://www.texasattorneygeneral.gov/news/releases/attorney-general-ken-paxton-reaches-settlement-first-its-kind-healthcare-generative-ai-investigation"),
    ("tx/reg/lii163-1.html", "https://www.law.cornell.edu/regulations/texas/22-Tex-Admin-Code-SS-163-1"),
    ("tx/reg/lii163-2.html", "https://www.law.cornell.edu/regulations/texas/22-Tex-Admin-Code-SS-163-2"),
]

def get(url, tries=4, wait=20):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
            # federalregister.gov sometimes answers with an HTML "Request Access" page instead of data
            if b"Request Access" in data[:5000] and b"federalregister" in url.encode():
                raise IOError("rate-limit page")
            return data
        except Exception as e:  # noqa: BLE001
            print(f"  retry {i+1}/{tries} {url}: {type(e).__name__}", file=sys.stderr)
            time.sleep(wait)
    raise SystemExit(f"FAILED: {url}")

def write(raw, rel, data):
    p = os.path.join(raw, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data)
    print(f"  {rel} ({len(data):,} bytes)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=os.path.join(ROOT, "raw"))
    ap.add_argument("--ecfr-date", default="2026-12-07")
    ap.add_argument("--only", nargs="*", default=["ecfr", "fr", "tx", "bills", "agency"])
    a = ap.parse_args()
    raw = a.raw
    if "ecfr" in a.only:
        print("eCFR (point-in-time", a.ecfr_date + ")")
        for fn, title, q in ECFR:
            write(raw, fn, get(f"https://www.ecfr.gov/api/versioner/v1/full/{a.ecfr_date}/title-{title}.xml?{q}"))
    if "fr" in a.only:
        print("Federal Register")
        from scripts_conv import fr_to_md
        for n in FR_DOCS:
            meta = json.loads(get(f"https://www.federalregister.gov/api/v1/documents/{n}.json"))
            y, m, d = meta["publication_date"].split("-")
            xml = get(f"https://www.federalregister.gov/documents/full_text/xml/{y}/{m}/{d}/{n}.xml")
            write(raw, f"fr/{n}.xml", xml)
            write(raw, f"fr/{n}.json", json.dumps(meta).encode())
            if n in FR_EXTRACT_MD:
                write(raw, f"md/{n}.md", fr_to_md(xml, meta).encode())
            time.sleep(2)
    if "tx" in a.only:
        print("Texas statutes (tcss.legis.texas.gov = file host behind statutes.capitol.texas.gov)")
        from txconv import statute_to_text
        for code, ch in TX:
            url = f"https://tcss.legis.texas.gov/resources/{code}/htm/{code}.{ch}.htm"
            txt = statute_to_text(get(url).decode("utf-8", "replace"))
            write(raw, f"tx/{code}.{ch}.txt", f"Source: {url}\n\n{txt}".encode())
            time.sleep(1)
    if "bills" in a.only:
        print("Enrolled bills (capitol.texas.gov)")
        from txconv import bill_to_text
        for b, f in BILLS.items():
            h = get(f"https://capitol.texas.gov/tlodocs/89R/billtext/html/{f}.htm")
            write(raw, f"tx/bills/{f}.htm", h)
            write(raw, f"tx/bills/{b}.enrolled.txt", (bill_to_text(h.decode("latin-1")) + "\n").encode())
    if "agency" in a.only:
        print("Agency pages / TAC mirror")
        for rel, url in AGENCY:
            write(raw, rel, get(url))
    print("done. Next: python tools/build_corpus.py")

if __name__ == "__main__":
    main()
