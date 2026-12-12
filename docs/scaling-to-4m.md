# Option: growing the corpus toward Savant's 4M-token window

**Update (2026-12-09): built.** All sources below are now in `corpus/` as the `large` set (25 files, about 1.41M tokens;
full-context requests are about 3.50M tokens by the API count). No source had to be dropped. Results:
`docs/large-corpus-evaluation.md`. The text below is the original plan.

The current corpus is about 2.09M tokens (API count), roughly half of the 4,194,304-token window. That window has to
hold input plus output, and the run needs about 120k tokens for output. These are candidate public sources that a
Texas hospital district's counsel would plausibly want, and that the current corpus lacks. Token counts were measured
on 2026-12-09 with tiktoken cl100k_base on text with the markup stripped. They are not yet built into corpus files.

| Source | Why it matters here | ~Tokens |
|---|---|---|
| 2013 HIPAA Omnibus final rule preamble (78 FR 5566) | Business-associate/subcontractor rules, breach risk assessment, sale of PHI; the agency explanations courts and OCR still cite | 208k |
| 2024 Part 2 final rule preamble (89 FR 12472) | Explains the current 42 CFR Part 2 (consent, QSOs, HIPAA alignment); both documents raise Part 2 issues | 226k |
| 2024 Section 1557 final rule preamble (89 FR 37522) + 45 CFR Part 92 | 45 CFR 92.210: nondiscrimination duties for "patient care decision support tools" (AI); also language access for portals and chatbots | 314k + 14k |
| 2024 HIPAA reproductive-health privacy rule (89 FR 32976) | A status trap: a federal court vacated it in 2025, so the tool should say it is not in force | 154k |
| ADA Title II web/app accessibility rule (89 FR 31320) | Hospital-district portals, chatbots and telehealth apps; compliance dates in 2026/2027 | 160k |
| 42 CFR Part 482 (all hospital CoPs), Part 485 (all CAH CoPs), Part 489 (provider agreements / EMTALA), Part 495 (Promoting Interoperability) | The corpus now has only 482.13, 482.24 and 485.638 | 40k + 69k + 30k + 91k |
| 45 CFR Part 162 (HIPAA transactions), 16 CFR Part 318 (FTC Health Breach Notification) | Vendor apps that are not covered entities | 21k + 4k |
| Texas: HSC ch. 81 (communicable disease reporting), ch. 161 (public health provisions), ch. 576 (mental health patient rights), Family Code ch. 32 (minor consent), Occ. Code ch. 111 (telehealth), ch. 160 (peer review), Gov't Code ch. 2252 (contract disclosures), Local Gov't Code ch. 262 (purchasing) | Minors, telehealth, vendor contracting, reporting duties | 52k + 58k + 4k + 5k + 4k + 6k + 13k + 14k |
| TSLAC Local Schedule HR (hospital records) and GR (general) | The binding retention schedules behind the retention findings (not measured yet) | ~50-100k (estimate) |

Total: about 1.45-1.5M tokens, which takes the corpus to about 3.5-3.6M and leaves roughly 400-500k for the document
and the output. That is near the edge of the window, so build it with a token check and drop the FR preambles first if
it runs over.

**Is it worth a run now?** One full-context run on the larger corpus costs one request of about 3.6M tokens (free in the
preview) and 15-25 minutes. It would show that the tool works at about 85% of the window. It would also make the
comparison harder on retrieval, because the controlling text would be a smaller share of the corpus. We have not run
it. The main result does not depend on it, and building the extra sources (fetch, convert, manifest, re-chunk, re-embed)
is about half a day of careful work. It is the natural next step if the judges reward use of the full window.
