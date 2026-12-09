# Option: growing the corpus toward Savant's 4M-token window

The current corpus is about 2.09M tokens (API count), roughly half of the 4,194,304-token window. That window has to
hold input plus output, and a run needs about 120k tokens for output. These are candidate public sources that a
Texas hospital district's counsel would plausibly want, and that the current corpus lacks. Token counts were measured
on 2026-12-09 with tiktoken cl100k_base on text with the markup stripped, from the eCFR, Federal Register and Texas
Legislature file hosts. Nothing here is built into corpus files, and no run has used it.

| Source | Why it matters here | ~Tokens |
|---|---|---|
| 2013 HIPAA Omnibus final rule (78 FR 5566) | Business-associate/subcontractor rules, breach risk assessment, sale of PHI, with the agency's explanations | 208k |
| 2024 Part 2 final rule (89 FR 12472) | Explains the current 42 CFR Part 2 (consent, QSOs, HIPAA alignment); both test documents raise Part 2 issues | 226k |
| 2024 Section 1557 final rule (89 FR 37522) + 45 CFR Part 92 | 45 CFR 92.210 covers "patient care decision support tools" (AI) and language access | 314k + 14k |
| 2024 HIPAA reproductive-health privacy rule (89 FR 32976) | A status trap: a federal court vacated it in 2025, so the tool should say it is not in force | 154k |
| ADA Title II web/app accessibility rule (89 FR 31320) | Hospital-district portals, chatbots and telehealth apps | 160k |
| 42 CFR Parts 482, 485, 489, 495 (all hospital and CAH CoPs, EMTALA, Promoting Interoperability) | The corpus now has only 482.13, 482.24 and 485.638 | 40k + 69k + 30k + 91k |
| 45 CFR Part 162 (HIPAA transactions), 16 CFR Part 318 (FTC Health Breach Notification) | Vendor apps that are not covered entities | 21k + 4k |
| Texas: HSC ch. 81, 161, 576; Family Code ch. 32; Occ. Code ch. 111 (telehealth) and 160 (peer review); Gov't Code ch. 2252; Local Gov't Code ch. 262 | Minors, telehealth, vendor contracting, reporting duties | about 52k + 58k + 4k + 5k + 4k + 6k + 13k + 14k |
| TSLAC local-government retention schedules | The binding schedules behind the retention findings (not measured) | ~50-100k (estimate) |

Total: about 1.45-1.5M tokens. That takes the corpus to roughly 3.5-3.6M and leaves 400-500k for the document and the
output. It is near the edge of the window, so build it with a token check and drop the Federal Register preambles first
if it runs over.

**Is it worth a run now?** One full-context request of about 3.6M tokens (free in the preview) and 15-25 minutes would
show the tool working at about 85% of the window, and it would make retrieval's job harder, because the controlling
text would be a smaller share of the corpus. We have not built or run it. The main result doesn't depend on it, and
building it (fetch, convert, manifest, re-chunk, re-embed) is about half a day of careful work. It is the natural next
step if the judges reward use of the full window.
