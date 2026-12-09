# Second document: grading

Document: `samples/fictional-hospital-district-records-access-telehealth-policy.md` (Mesquite Draw Hospital District
Policy HIM-14, fictional). I wrote it without an answer key. I then built the key from the law, in
`docs/second-document-answer-key.md`, and committed it before reading any model output.

Outputs: `samples/demo-output/records-access-policy/` (full context, and the BM25 128k v2 baseline). The v1 baseline
is local only. C = caught, P = partial, M = missed.

| # | Key item | Full | BM25 128k v1 | BM25 128k v2 |
|---|---|---|---|---|
| A1 | 30-day access vs Texas 15 business days (181.102) / 15 days (241.154) | C | C | C |
| A2 | Fees vs 241.154 caps and HIPAA's cost-based fee | C | C | C |
| A3 | HIE "no notice" vs 181.154 electronic-disclosure notice | C | M | M |
| A4 | Parent proxy cut off at 12 vs HSC 183.006 | C | M ("reasonable") | C |
| A5 | AskMDH chatbot / "Maddie" avatar: AI disclosure (BCC 552.051, with the 552.001(3) exclusion), 183.005 | C (2054.711 sub-point missed) | P (no TRAIGA) | P (183.005 only) |
| A6 | Offshore subcontractors vs HSC 183.002 U.S.-only storage | C | M ("not per se prohibited") | M ("not categorically prohibited") |
| A7 | Redacting PHI without an AG ruling | **key wrong**: the model correctly cited 552.002(d) | followed the key's error | followed the key's error |
| A8 | Vendor contract withheld as confidential (552.022, 552.305) | C | C | C |
| A9 | HIM-only training vs 181.101 (all workforce) | C (2054.5191 sub-point missed) | C | M |
| B10 | Attorney subpoena alone (Part 2 court order; 164.512(e)) | C | C | C |
| B11 | Deceased patient: spouse / any adult child | C | C | C |
| B12 | Verbal law-enforcement request | C | P | C |
| B13 | Recordings outside the designated record set | C | C | C |
| B14 | PIA requests by text/social disregarded (552.234) | M | M | M |
| B15 | PIA fees tied to patient-record rates (552.261-.262) | C | C | C |

The three runs found these problems that my key missed:
- Occ. Code 159.0062 (3-day hold on sensitive results). All three runs found it; my key had wrongly called auto-release "consistent."
- 42 CFR 482.13(d)(2) (oral record requests). Full and v2 found it.
- Part 2 consent for releases, and safeguards for plain email. Full context found these; the baselines touched on the email issue.

Citations (all three runs used the same checker):
- **Full:** 92 verbatim and 1 near, out of 96. Three quotes were real but under the wrong layer prefix.
- **v1:** 60 verbatim and 1 near, out of 97. 33 real quotes had shortened source ids. 3 quoted 2026-final-rule text as current eCFR.
- **v2:** 68 verbatim and 3 near, out of 77. 6 quoted 2026-final-rule text as current eCFR.

Tokens and time:
- Full: 2,090,797 in / 50,417 out, 1,011 s.
- v1: 122,479 / 45,559, 903 s (ran concurrently with other requests).
- v2: 122,335 / 40,064, 402 s.
