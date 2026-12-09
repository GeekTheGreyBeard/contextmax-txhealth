# District public pages (links only)

The two hospital districts' own web pages are **not reproduced in this repository**. They are the districts'
content, so this repo links to them instead. A maintainer can save local copies (`corpus/L4-*`, gitignored)
and add them to a run with `--layers 1 2 3 4`; the published demo output was produced from layers 1–3 only.

Links are the public pages that were reviewed on 2026-12-09. Sites change; check the live page.

## Eastland Memorial Hospital District (Eastland County)

Enabling act: Tex. Spec. Dist. Local Laws Code ch. 1023 (in the corpus).

| Page | URL |
|---|---|
| Notice of Privacy Practices | https://www.eastlandmemorial.com/getpage.php?name=privacy&sub=Patients%20%26%20Visitors |
| Board of Directors: agendas and meetings | https://www.eastlandmemorial.com/getpage.php?name=Agenda&sub=Board%20of%20Directors |
| About | https://www.eastlandmemorial.com/getpage.php?name=about |

## North Runnels County Hospital District (Runnels County)

Enabling act: Tex. Spec. Dist. Local Laws Code ch. 1073 (in the corpus; see also ch. 1072, Runnels County
Hospital District, the contingent successor district).

| Page | URL |
|---|---|
| HIPAA Privacy Notice | https://northrunnelshospital.com/hipaa-privacy-notice |
| Website privacy policy | https://northrunnelshospital.com/privacy-policy |
| About | https://northrunnelshospital.com/about |
| Board agendas | https://northrunnelshospital.com/agenda |
| Board minutes | https://northrunnelshospital.com/hospital-board-minutes |
| Example: minutes, Feb 16, 2026 (PDF) | https://northrunnelshospital.com/s/February-16-2026-Minutes.pdf |
| Example: agenda, Mar 16, 2026 (PDF) | https://northrunnelshospital.com/s/Agenda_03162026.pdf |

The North Runnels site's robots.txt asks AI crawlers not to scrape it. This project does not crawl either
site; `tools/fetch_corpus.py` fetches only layers 1–3 (public law).
