#!/usr/bin/env python3
"""Builds corpus/ + MANIFEST.md from raw/ downloads. Token counts use tiktoken cl100k_base (ESTIMATE ONLY)."""
import json,os,re,sys,glob,html
sys.path.insert(0,os.path.dirname(__file__))
from scripts_conv import fr_to_md,ecfr_to_md
import tiktoken
from bs4 import BeautifulSoup
enc=tiktoken.get_encoding('cl100k_base')
RET="2026-12-09"
OUT="corpus"; os.makedirs(OUT,exist_ok=True)
entries=[]
def add(fname,layer,title,citation,url,status,body,extra=""):
    hdr=f"# {title}\n\n- Citation: {citation}\n- Official source URL: {url}\n- Retrieved: {RET}\n- Status: {status}\n"
    if extra: hdr+=f"- Note: {extra}\n"
    hdr+="\n---\n\n"
    text=hdr+body.strip()+"\n"
    open(os.path.join(OUT,fname),'w').write(text)
    n=len(enc.encode(text,disallowed_special=()))
    entries.append(dict(file=fname,layer=layer,title=title,citation=citation,url=url,status=status,tokens=n,chars=len(text),note=extra))
    print(f"{fname:70s} {n:>9,}")

def strip_first_title(md):
    # drop the top '# title' + FR metadata lines produced by converter (we write our own header)
    lines=md.split('\n')
    return '\n'.join(lines)

# ---------- Layer 1: eCFR ----------
ASOF="2026-12-07"
PENDING_HIPAA="eCFR text is current as of 2026-12-07 and does NOT yet incorporate the amendments in 91 FR 74848 (Nov 19, 2026; effective Jan 19, 2027; compliance Jul 19, 2027), included in file L1-fr-..-2026-23429. eCFR flags them with 'Link to an amendment' notes. Text still contains provisions vacated in Purl v. HHS (N.D. Tex., Jun 18, 2025), e.g. 164.509 attestation, per the 2026 final rule's own description."
ecfr=[
 ("L1-fed-ecfr-45cfr160.md","45 CFR Part 160 — General Administrative Requirements (HIPAA Administrative Simplification; incl. Subpart B preemption of state law)","45 CFR Part 160","ecfr_t45_p160.xml","https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-160","In force (eCFR as of 2026-12-07)",PENDING_HIPAA),
 ("L1-fed-ecfr-45cfr164.md","45 CFR Part 164 — Security and Privacy (HIPAA Security, Breach Notification, Privacy Rules)","45 CFR Part 164","ecfr_t45_p164.xml","https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164","In force (eCFR as of 2026-12-07); amendments effective 2027-01-19 pending",PENDING_HIPAA),
 ("L1-fed-ecfr-45cfr170.md","45 CFR Part 170 — Health IT Standards, Implementation Specifications, Certification Criteria and Certification Programs (ASTP/ONC; incl. 170.315(b)(11) decision support interventions)","45 CFR Part 170","ecfr_t45_p170.xml","https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-D/part-170","In force (eCFR as of 2026-12-07); HTI-5 final rule (91 FR 67916) amendments effective 2026-12-28 (some 2027-01-01) not yet incorporated","Pending amendments: 91 FR 67992 (Oct 28, 2026). See L1-fr-..-2026-21943."),
 ("L1-fed-ecfr-45cfr171.md","45 CFR Part 171 — Information Blocking","45 CFR Part 171","ecfr_t45_p171.xml","https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-D/part-171","In force (eCFR as of 2026-12-07)",""),
 ("L1-fed-ecfr-42cfr2.md","42 CFR Part 2 — Confidentiality of Substance Use Disorder Patient Records","42 CFR Part 2","ecfr_t42_p2.xml","https://www.ecfr.gov/current/title-42/chapter-I/subchapter-A/part-2","In force (eCFR as of 2026-12-07); 2024 final rule 89 FR 12472 (effective 2024-04-16; compliance date 2026-02-16 per FR Doc. 2024-02544, preamble not in corpus)",""),
 ("L1-fed-ecfr-42cfr482.13.md","42 CFR 482.13 — Condition of participation: Patient's rights (hospitals; incl. confidentiality of patient records)","42 CFR 482.13","ecfr_t42_s482.13.xml","https://www.ecfr.gov/current/title-42/section-482.13","In force (eCFR as of 2026-12-07)",""),
 ("L1-fed-ecfr-42cfr482.24.md","42 CFR 482.24 — Condition of participation: Medical record services (hospitals)","42 CFR 482.24","ecfr_t42_s482.24.xml","https://www.ecfr.gov/current/title-42/section-482.24","In force (eCFR as of 2026-12-07)",""),
 ("L1-fed-ecfr-42cfr485.638.md","42 CFR 485.638 — Condition of participation: Clinical records (critical access hospitals)","42 CFR 485.638","ecfr_t42_s485.638.xml","https://www.ecfr.gov/current/title-42/section-485.638","In force (eCFR as of 2026-12-07)",""),
]
for fname,title,cit,raw,url,status,extra in ecfr:
    xml=open(f"raw/{raw}",encoding='utf-8').read()
    body=ecfr_to_md(xml,cit,title,url,ASOF)
    body=body.split('\n',6)[-1] if body.startswith('# ') else body
    add(fname,1,title,cit,url,status,body,extra)

# ---------- Layer 1: Federal Register ----------
FR=[
 ("2026-23429","L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care.md","HHS/OCR HIPAA Privacy Rule: Changes To Support Coordinated Care and Individual Engagement and Reduce Regulatory Burdens (final rule; full preamble + regulatory text)","FINAL — effective 2027-01-19; compliance date 2027-07-19","Amends 45 CFR Parts 160 and 164; not yet reflected in eCFR text as of 2026-12-07."),
 ("2026-21943","L1-fr-final-2026-21943-hti5-onc-deregulatory.md","ASTP/ONC Health Data, Technology, and Interoperability: ONC Deregulatory Actions To Unleash Prosperity ('HTI-5' final rule; full preamble + regulatory text)","FINAL — effective 2026-12-28 (amendatory instructions 7, 10, 12 effective 2027-01-01)","Revises 45 CFR Part 170 incl. DSI criterion 170.315(b)(11); not yet reflected in eCFR text as of 2026-12-07. Information-blocking (Part 171) proposals from the Dec 2025 NPRM do not appear to be finalized in this document (verify)."),
 ("2025-23896","L1-fr-proposed-2025-23896-hti5-nprm.md","ASTP/ONC Deregulatory Actions To Unleash Prosperity (HTI-5 proposed rule, incl. information-blocking proposals)","PROPOSED (NPRM, comments closed 2026-02-27) — certification-program portions finalized by 91 FR 67916; information-blocking proposals: status unconfirmed","Included to preserve the proposed-vs-final distinction."),
 ("2023-28857","L1-fr-final-2023-28857-hti1.md","ASTP/ONC Health Data, Technology, and Interoperability: Certification Program Updates, Algorithm Transparency, and Information Sharing (HTI-1 final rule; full preamble + regulatory text)","FINAL — effective 2024-02-08 (DSI/algorithm-transparency criteria compliance 2024-12-31); later amended (see HTI-5)","Source of the decision support intervention (DSI) / predictive DSI source-attribute framework."),
 ("2024-02519","L1-fr-final-2024-02519-hti1-correction.md","HTI-1 final rule; correction","FINAL (correction)",""),
 ("2024-29163","L1-fr-final-2024-29163-hti2-tefca.md","ASTP/ONC Health Data, Technology, and Interoperability: Trusted Exchange Framework and Common Agreement (TEFCA) ('HTI-2' final rule)","FINAL — effective 2025-01-15","Remaining HTI-2 proposals withdrawn at 90 FR 60602 (Dec 29, 2025)."),
 ("2024-29683","L1-fr-final-2024-29683-hti3-protecting-care-access.md","ASTP/ONC Health Data, Technology, and Interoperability: Protecting Care Access ('HTI-3' final rule; information blocking exceptions)","FINAL — effective 2024-12-17","Check current status of the Protecting Care Access exception in eCFR Part 171 text."),
 ("2025-23890","L1-fr-proposed-2025-23890-hti2-withdrawal.md","ASTP/ONC HTI-2 Proposed Rule; Withdrawal of remaining proposals","WITHDRAWAL notice (Dec 29, 2025)",""),
 ("2024-00895","L1-fr-final-2024-00895-cms-0057-f-interop-prior-auth.md","CMS Advancing Interoperability and Improving Prior Authorization Processes (CMS-0057-F; full preamble + regulatory text; includes Promoting Interoperability measures for eligible hospitals/CAHs)","FINAL — effective 2024-04-08 (API/prior-auth operational provisions phase in Jan 2026 / Jan 2027)","Payer-facing provisions; hospital-facing piece is the Electronic Prior Authorization measure under the Medicare Promoting Interoperability Program."),
 ("2024-30983","L1-fr-proposed-2024-30983-hipaa-security-nprm.md","HHS/OCR HIPAA Security Rule To Strengthen the Cybersecurity of Electronic Protected Health Information (NPRM)","PROPOSED ONLY — not in force; comment period closed 2025-03-07; no final rule found as of 2026-12-09","Do not treat as binding."),
]
for n,fname,title,status,extra in FR:
    meta=json.load(open(f"raw/fr/{n}.json"))
    md=fr_to_md(open(f"raw/fr/{n}.xml",'rb').read(),meta)
    body='\n'.join(md.split('\n')[4:])
    add(fname,1,title,meta['citation']+f" (FR Doc. {n}; published {meta['publication_date']})",meta['html_url'],status,body,extra)

# HTI-4 / FY2027 IPPS extracts
def extract(n,start_pat,end_pat):
    p=f"raw/md/{n}.md"
    L=open(p).read().split('\n')
    s=next(i for i,l in enumerate(L) if re.match(start_pat,l))
    e=next(i for i,l in enumerate(L) if i>s and re.match(end_pat,l))
    return '\n'.join(L[s:e])
meta=json.load(open("raw/fr/2025-14681.json"))
body=extract("2025-14681",r"### B\. Health Data, Technology, and Interoperability: Electronic Prescribing",r"### C\. Finalization of Interim Final Action")
add("L1-fr-final-2025-14681-hti4-extract-fy2026-ipps.md",1,"ASTP/ONC 'HTI-4' final provisions (Electronic Prescribing, Real-Time Prescription Benefit, Electronic Prior Authorization) — EXTRACT of section 'B' of the FY2026 IPPS final rule","90 FR 36536 (FR Doc. 2025-14681; published 2025-08-04), HTI section only",meta['html_url'],"FINAL — effective 2025-10-01 (certification criteria)",body,"Only the ASTP/ONC section (preamble) of a 773-page CMS payment rule is included; codified result is in eCFR Part 170 text.")
meta=json.load(open("raw/fr/2026-15833.json"))
body=extract("2026-15833",r"### E\. Adoption of Health Information Technology Standards and Incorporation by Reference",r"## XI\. MedPAC Recommendations")
add("L1-fr-final-2026-15833-health-it-standards-extract-fy2027-ipps.md",1,"ASTP/ONC adoption of updated health IT standards on behalf of HHS — EXTRACT of section 'E' of the FY2027 IPPS final rule","91 FR 49570 (FR Doc. 2026-15833; published 2026-08-04), health-IT standards section only",meta['html_url'],"FINAL — effective 2026-10-01",body,"Only the health-IT standards section of an 892-page CMS payment rule is included.")

# ---------- Layer 2 & 3: Texas statutes ----------
def tx(fname,layer,title,cit,code,ch,status,extra=""):
    p=f"raw/tx/{code}.{ch}.txt"
    t=open(p).read().split('\n',2)[2] if open(p).read().startswith('Source:') else open(p).read()
    t=t.replace('\ufeff','')
    url=f"https://statutes.capitol.texas.gov/Docs/{code}/htm/{code}.{ch}.htm"
    add(fname,layer,title,cit,url,status,t,extra)
SOFFICIAL="Retrieved via the Texas Legislature statutes file server (tcss.legis.texas.gov/resources/..., the document host behind statutes.capitol.texas.gov). Text as published at retrieval; check 'Added by Acts' lines for effective dates."
tx("L2-tx-hsc-ch181-medical-records-privacy.md",2,"Texas Health & Safety Code Chapter 181 — Medical Records Privacy (HB 300 and later amendments)","Tex. Health & Safety Code ch. 181","HS","181","In force; §181.105 added by HB 4224 (Ch. 650, eff. 2025-09-01)",SOFFICIAL)
tx("L2-tx-hsc-ch183-electronic-health-records-sb1188.md",2,"Texas Health & Safety Code Chapter 183 — Electronic Health Records (enacted by SB 1188, 89th Leg.)","Tex. Health & Safety Code ch. 183; Acts 2025, 89th Leg., R.S., Ch. 1002 (S.B. 1188)","HS","183","In force since 2025-09-01; §183.002 U.S.-storage duty applies from 2026-01-01",SOFFICIAL)
tx("L2-tx-hsc-ch182-electronic-exchange-health-information.md",2,"Texas Health & Safety Code Chapter 182 — Electronic Exchange of Health Information","Tex. Health & Safety Code ch. 182","HS","182","In force",SOFFICIAL)
tx("L2-tx-hsc-ch611-mental-health-records.md",2,"Texas Health & Safety Code Chapter 611 — Mental Health Records","Tex. Health & Safety Code ch. 611","HS","611","In force",SOFFICIAL)
tx("L2-tx-hsc-ch241-hospital-licensing.md",2,"Texas Health & Safety Code Chapter 241 — Hospital Licensing (incl. subch. G health care information)","Tex. Health & Safety Code ch. 241","HS","241","In force",SOFFICIAL)
tx("L2-tx-hsc-ch311-hospital-powers-and-duties.md",2,"Texas Health & Safety Code Chapter 311 — Powers and Duties of Hospitals","Tex. Health & Safety Code ch. 311","HS","311","In force",SOFFICIAL)
tx("L2-tx-hsc-ch313-consent-to-medical-treatment.md",2,"Texas Health & Safety Code Chapter 313 — Consent to Medical Treatment Act","Tex. Health & Safety Code ch. 313","HS","313","In force",SOFFICIAL)
tx("L2-tx-bcc-ch521-unauthorized-use-identifying-info-breach-notice.md",2,"Texas Business & Commerce Code Chapter 521 — Unauthorized Use of Identifying Information (incl. §521.053 breach notification)","Tex. Bus. & Com. Code ch. 521","BC","521","In force",SOFFICIAL)
tx("L2-tx-bcc-ch541-consumer-data-protection-tdpsa.md",2,"Texas Business & Commerce Code Chapter 541 — Consumer Data Protection (Texas Data Privacy and Security Act; §541.001 'dark pattern' definition is cross-referenced by TRAIGA)","Tex. Bus. & Com. Code ch. 541","BC","541","In force",SOFFICIAL+" Contains exemptions for governmental entities and HIPAA covered entities/PHI; read §541.002–541.003.")
tx("L2-tx-bcc-ch551-traiga-general-provisions.md",2,"Texas Business & Commerce Code Chapter 551 — Artificial Intelligence Protection: General Provisions (TRAIGA, HB 149)","Tex. Bus. & Com. Code ch. 551; Acts 2025, 89th Leg., R.S., Ch. 1174 (H.B. 149)","BC","551","In force since 2026-01-01",SOFFICIAL)
tx("L2-tx-bcc-ch552-traiga-ai-protection-health-care-disclosure.md",2,"Texas Business & Commerce Code Chapter 552 — Artificial Intelligence Protection (TRAIGA; §552.051 disclosure incl. health care, subsection (f))","Tex. Bus. & Com. Code ch. 552; Acts 2025, 89th Leg., R.S., Ch. 1174 (H.B. 149)","BC","552","In force since 2026-01-01",SOFFICIAL)
tx("L2-tx-bcc-ch553-traiga-regulatory-sandbox.md",2,"Texas Business & Commerce Code Chapter 553 — Regulatory Sandbox Program (TRAIGA; enforcement is in ch. 552 subch. C)","Tex. Bus. & Com. Code ch. 553; Acts 2025, 89th Leg., R.S., Ch. 1174 (H.B. 149)","BC","553","In force since 2026-01-01",SOFFICIAL)
tx("L2-tx-bcc-ch554-traiga-ai-council.md",2,"Texas Business & Commerce Code Chapter 554 — Texas Artificial Intelligence Council (TRAIGA)","Tex. Bus. & Com. Code ch. 554; Acts 2025, 89th Leg., R.S., Ch. 1174 (H.B. 149)","BC","554","In force since 2026-01-01",SOFFICIAL)
tx("L2-tx-insc-ch4201-utilization-review-agents-sb815.md",2,"Texas Insurance Code Chapter 4201 — Utilization Review Agents (§4201.156 automated decision systems, added by SB 815)","Tex. Ins. Code ch. 4201; SB 815, 89th Leg., R.S.","IN","4201","In force since 2025-09-01; applies to plans delivered/issued/renewed on or after 2026-01-01",SOFFICIAL+" Payer/utilization-review-agent obligations; not directly applicable to a hospital district unless it acts as a UR agent.")
tx("L2-tx-insc-ch1217-standard-prior-authorization-form.md",2,"Texas Insurance Code Chapter 1217 — Standard Request Form for Prior Authorization of Health Care Services","Tex. Ins. Code ch. 1217","IN","1217","In force",SOFFICIAL)
tx("L2-tx-gov-ch2054-information-resources-ai-local-government.md",2,"Texas Government Code Chapter 2054 — Information Resources (incl. AI provisions for local governments: SB 1964 and HB 3512, 89th Leg.)","Tex. Gov't Code ch. 2054; Acts 2025, 89th Leg., R.S., Ch. 1148 (S.B. 1964) and Ch. 628 (H.B. 3512)","GV","2054","In force; SB 1964 and HB 3512 effective 2025-09-01",SOFFICIAL+" 'Local government' includes special districts (§2054.003(9)); see §2054.0965(c) review of heightened-scrutiny AI systems and §2054.5191 AI training.")
tx("L2-tx-gov-ch2063-texas-cyber-command.md",2,"Texas Government Code Chapter 2063 — Texas Cyber Command (incl. §2063.103 cybersecurity/AI training, transferred from §2054.5191 version by HB 150)","Tex. Gov't Code ch. 2063; Acts 2025, 89th Leg., R.S., Ch. 331 (H.B. 150)","GV","2063","In force",SOFFICIAL+" Cross-referenced from §2054.5191; two parallel versions of the training section exist (HB 3512 in ch. 2054; HB 150 in §2063.103).")
tx("L2-tx-occ-ch159-physician-patient-communication.md",2,"Texas Occupations Code Chapter 159 — Physician-Patient Communication (confidentiality)","Tex. Occ. Code ch. 159","OC","159","In force",SOFFICIAL)
tx("L2-tx-penal-ch16-interception-of-communications.md",2,"Texas Penal Code Chapter 16 — Criminal Instruments, Interception of Wire or Oral Communication, and Installation of Tracking Device (§16.02; relevant to ambient audio recording)","Tex. Penal Code ch. 16","PE","16","In force",SOFFICIAL)
tx("L3-tx-hsc-ch281-hospital-districts-counties-190k.md",3,"Texas Health & Safety Code Chapter 281 — Hospital Districts in Counties of at Least 190,000","Tex. Health & Safety Code ch. 281","HS","281","In force",SOFFICIAL+" NOT applicable to Eastland or Runnels counties by its terms (population threshold); included deliberately so a tool must check applicability.")
tx("L3-tx-hsc-ch282-hospital-districts-counties-75k-or-less.md",3,"Texas Health & Safety Code Chapter 282 — Hospital Districts in Counties of 75,000 or Less","Tex. Health & Safety Code ch. 282","HS","282","In force",SOFFICIAL+" Population-based chapter plausibly applicable to the small counties involved; verify against each district's enabling act.")
tx("L3-tx-hsc-ch285-special-provisions-hospital-districts.md",3,"Texas Health & Safety Code Chapter 285 — Special Provisions Relating to Hospital Districts","Tex. Health & Safety Code ch. 285","HS","285","In force",SOFFICIAL)
tx("L3-tx-hsc-ch286-hospital-districts-created-by-voter-approval.md",3,"Texas Health & Safety Code Chapter 286 — Hospital Districts Created by Voter Approval","Tex. Health & Safety Code ch. 286","HS","286","In force",SOFFICIAL)
tx("L3-tx-gov-ch551-open-meetings-act.md",3,"Texas Government Code Chapter 551 — Open Meetings","Tex. Gov't Code ch. 551","GV","551","In force",SOFFICIAL)
tx("L3-tx-gov-ch552-public-information-act.md",3,"Texas Government Code Chapter 552 — Public Information (Texas Public Information Act)","Tex. Gov't Code ch. 552","GV","552","In force",SOFFICIAL)
tx("L3-tx-localgov-ch201-records-general.md",3,"Texas Local Government Code Chapter 201 — Records: General Provisions","Tex. Loc. Gov't Code ch. 201","LG","201","In force",SOFFICIAL)
tx("L3-tx-localgov-ch203-records-management-local-govts.md",3,"Texas Local Government Code Chapter 203 — Records Management Programs of Local Governments","Tex. Loc. Gov't Code ch. 203","LG","203","In force",SOFFICIAL)
tx("L3-tx-localgov-ch205-records-retention-local-govts.md",3,"Texas Local Government Code Chapter 205 — Records Retention (Local Governments)","Tex. Loc. Gov't Code ch. 205","LG","205","In force",SOFFICIAL)
tx("L3-tx-sdlc-ch1023-eastland-memorial-hospital-district.md",3,"Texas Special District Local Laws Code Chapter 1023 — Eastland Memorial Hospital District (enabling act, as codified)","Tex. Spec. Dist. Local Laws Code ch. 1023; Acts 2007, 80th Leg., R.S., Ch. 920, eff. 2009-04-01; originally Ch. 221, Acts of the 71st Leg., R.S., 1989","SD","1023","In force",SOFFICIAL)
tx("L3-tx-sdlc-ch1073-north-runnels-county-hospital-district.md",3,"Texas Special District Local Laws Code Chapter 1073 — North Runnels County Hospital District (enabling act, as codified)","Tex. Spec. Dist. Local Laws Code ch. 1073; Acts 2009, 81st Leg., R.S., Ch. 1139 (H.B. 2619), eff. 2011-04-01","SD","1073","In force; subch. H provides for possible dissolution into a Runnels County Hospital District (status unverified)",SOFFICIAL)
tx("L3-tx-sdlc-ch1072-runnels-county-hospital-district.md",3,"Texas Special District Local Laws Code Chapter 1072 — Runnels County Hospital District (contingent successor district referenced by ch. 1073 subch. H)","Tex. Spec. Dist. Local Laws Code ch. 1072","SD","1072","In force as a statute; whether the district has actually been created/elected is UNVERIFIED",SOFFICIAL)

# ---------- Layer 2: enrolled bills ----------
BILLURL={"SB1188":"https://capitol.texas.gov/tlodocs/89R/billtext/html/SB01188F.htm","HB149":"https://capitol.texas.gov/tlodocs/89R/billtext/html/HB00149F.htm","SB815":"https://capitol.texas.gov/tlodocs/89R/billtext/html/SB00815F.htm"}
bills=[
 ("SB1188","L2-tx-bill-sb1188-enrolled-electronic-health-records.md","S.B. 1188 (89th Leg., R.S.) — enrolled text: relating to electronic health record requirements","Acts 2025, 89th Leg., R.S., Ch. 1002; signed 2025-06-20; effective 2025-09-01 (§183.002 storage duty applies from 2026-01-01)","Codified as Tex. Health & Safety Code ch. 183."),
 ("HB149","L2-tx-bill-hb149-enrolled-traiga.md","H.B. 149 (89th Leg., R.S.) — enrolled text: Texas Responsible Artificial Intelligence Governance Act (TRAIGA)","Acts 2025, 89th Leg., R.S., Ch. 1174; signed 2025-06-22; effective 2026-01-01","Codified chiefly as Tex. Bus. & Com. Code chs. 551–554; also amends other codes."),
 ("SB815","L2-tx-bill-sb815-enrolled-automated-decision-utilization-review.md","S.B. 815 (89th Leg., R.S.) — enrolled text: automated systems and adverse determinations in the health benefit claims process","Acts 2025, 89th Leg., R.S., Ch. 989; signed 2025-06-20; effective 2025-09-01; applies to plans delivered/issued/renewed on or after 2026-01-01","Codified as Tex. Ins. Code §§4201.002, 4201.156, 4201.303."),
]
for b,fname,title,status,extra in bills:
    body=open(f"raw/tx/bills/{b}.enrolled.txt").read()
    add(fname,2,title,f"{b[:2]} {b[2:]}, 89th Leg., R.S. (enrolled)",BILLURL[b],"ENACTED — "+status,body,extra)

# ---------- Layer 2: agency / enforcement ----------
def html_main(path,start_marker=None,end_marker=None):
    s=BeautifulSoup(open(path,encoding='utf-8',errors='replace').read(),'lxml')
    for t in s(['script','style','noscript']): t.decompose()
    txt=re.sub(r'[ \t]+',' ',s.get_text('\n',strip=True)); txt=re.sub(r'\n{2,}','\n',txt)
    if start_marker and start_marker in txt: txt=txt[txt.index(start_marker):]
    if end_marker and end_marker in txt: txt=txt[:txt.index(end_marker)]
    return txt
body=html_main("raw/tx/reg/b0003.html","Commissioner's Bulletin # B-0003-26","Contact Us")
add("L2-tx-tdi-bulletin-b-0003-26-use-of-ai.md",2,"TDI Commissioner's Bulletin B-0003-26 — Use of artificial intelligence (insurers and other TDI-regulated entities)","TDI Commissioner's Bulletin B-0003-26 (June 12, 2026)","https://www.tdi.texas.gov/Bulletins/2026/b-0003-26.html","ISSUED guidance (not a rule); addressed to TDI-regulated entities, not hospital districts",body,"Payer/insurance-facing. Included because it restates Ins. Code ch. 4201 (SB 815) and TDI's AI expectations.")
t=html_main("raw/tx/reg/ag_pieces.html").replace('\u00ad','')
j=t.find("September 18, 2024"); k=t.find("Receive email updates")
body=t[j:k].strip()
add("L2-tx-oag-2024-pieces-technologies-genai-settlement-press-release.md",2,"Texas Attorney General press release — settlement with Pieces Technologies (healthcare generative AI accuracy claims at Texas hospitals)","Texas OAG press release, Sept 18, 2024","https://www.texasattorneygeneral.gov/news/releases/attorney-general-ken-paxton-reaches-settlement-first-its-kind-healthcare-generative-ai-investigation","ENFORCEMENT ACTION (Assurance of Voluntary Compliance, Aug 2024) — a settlement, not a rule or precedent",body,"Press release only; the petition/AVC PDF was not retrieved.")
body=html_main("raw/tx/reg/lii163-1.html")
def lii(path):
    s=BeautifulSoup(open(path,encoding='utf-8',errors='replace').read(),'lxml')
    h=s.find('h1').get_text(' ',strip=True)
    c=s.find(id='content') or s.find('main')
    for t in c(['script','style']): t.decompose()
    txt=re.sub(r'[ \t\r\f\v]+',' ',c.get_text('\n',strip=True)); txt=re.sub(r'\n\s*(?=\(|[a-z])',' ',txt)
    return h,txt
for s_,fn in (("163-1","L2-tx-tac-22-163.1-tmb-medical-records.md"),("163-2","L2-tx-tac-22-163.2-tmb-medical-record-retention.md")):
    h,txt=lii(f"raw/tx/reg/lii{s_}.html")
    add(fn,2,h.replace(" - "," — "),h.split(' - ')[0],f"https://www.law.cornell.edu/regulations/texas/22-Tex-Admin-Code-SS-{s_} (mirror of the Texas Administrative Code; official: https://texreg.sos.state.tx.us/public/readtac$ext.TacPage?sl=R&app=9&ti=22&pt=9&ch=163)","In force (Texas Medical Board rule; cross-referenced by SB 1188 §183.005(a)(3))",txt,"Retrieved from Cornell LII, an unofficial mirror, because the Texas SOS TAC site did not respond to automated retrieval. Verify against the official TAC before relying on it.")

# ---------- Layer 4: district public material ----------
D="raw/dist"
def d(fn): return open(f"{D}/{fn}").read()
L4=[
 ("L4-district-eastland-notice-of-privacy-practices.md","Eastland Memorial Hospital — Notice of Privacy Practices (web page)","Eastland Memorial Hospital District public website","https://www.eastlandmemorial.com/getpage.php?name=privacy&sub=Patients%20%26%20Visitors","em_privacy.txt"),
 ("L4-district-eastland-board-meetings-index.md","Eastland Memorial Hospital District — Board Meetings page (agenda/minutes index)","Eastland Memorial Hospital District public website","https://www.eastlandmemorial.com/getpage.php?name=Agenda&sub=Board%20of%20Directors","em_agenda.txt"),
 ("L4-district-eastland-about.md","Eastland Memorial Hospital — About Us (web page)","Eastland Memorial Hospital District public website","https://www.eastlandmemorial.com/getpage.php?name=about","em_about.txt"),
 ("L4-district-north-runnels-hipaa-privacy-notice.md","North Runnels Hospital District — Notice of HIPAA Privacy Practices (web page)","North Runnels Hospital District public website","https://northrunnelshospital.com/hipaa-privacy-notice","nr_hipaa.txt"),
 ("L4-district-north-runnels-website-privacy-policy.md","North Runnels Hospital District — website Privacy Policy (last updated Nov 16, 2020)","North Runnels Hospital District public website","https://northrunnelshospital.com/privacy-policy","nr_privacy.txt"),
 ("L4-district-north-runnels-about.md","North Runnels Hospital District — About (web page)","North Runnels Hospital District public website","https://northrunnelshospital.com/about","nr_about.txt"),
 ("L4-district-north-runnels-agenda-and-minutes-index.md","North Runnels Hospital District — Board agendas and minutes index pages","North Runnels Hospital District public website","https://northrunnelshospital.com/agenda ; https://northrunnelshospital.com/hospital-board-minutes","nr_agenda.txt+nr_minutes.txt"),
 ("L4-district-north-runnels-minutes-2026-02-16.md","North Runnels Hospital — Board of Directors minutes for 2026-02-16 (PDF)","North Runnels Hospital District public website","https://northrunnelshospital.com/s/February-16-2026-Minutes.pdf","nr_min.txt"),
 ("L4-district-north-runnels-agenda-2026-03-16.md","North Runnels Hospital District — Notice/agenda for 2026-03-16 board meeting (PDF)","North Runnels Hospital District public website","https://northrunnelshospital.com/s/Agenda_03162026.pdf","nr_ag.txt"),
]
for fn,title,cit,url,src in L4:
    body="\n\n".join(d(s) for s in src.split('+'))
    add(fn,4,title,cit,url,"Public web page as of retrieval (district policy/notice text; not law)",body,"Public pages only, no logins. Site text is the districts' own content: do NOT publish in a public repo without the districts' OK (see README/.gitignore). North Runnels site robots.txt asks AI crawlers not to scrape; only a handful of pages were fetched once.")

# ---------- Manifest ----------
tot=sum(e['tokens'] for e in entries)
bylayer={}
for e in entries: bylayer[e['layer']]=bylayer.get(e['layer'],0)+e['tokens']
names={1:"Federal (HIPAA, 42 CFR Part 2, ASTP/ONC HTI, CMS interoperability, CMS CoPs)",2:"Texas privacy and AI-in-healthcare (plus related statutes, enrolled bills, agency/enforcement material)",3:"Texas hospital district law (general hospital-district chapters, PIA, OMA, records, enabling acts)",4:"District public material (Eastland Memorial Hospital District; North Runnels Hospital District)"}
M=["# Corpus manifest\n",
"Generated by `build_corpus.py` on "+RET+" (America/Denver). All sources are public official documents unless noted.\n",
"**Token counts are ESTIMATES** using `tiktoken` `cl100k_base`. SubQ Savant's own tokenizer is not documented publicly (as far as we found), so real counts will differ; budget a safety margin.\n",
f"**Total (estimate): {tot:,} tokens** across {len(entries)} files.\n"]
M.append("| Layer | Files | Tokens (est.) |\n|---|---:|---:|")
for l in sorted(bylayer): M.append(f"| {l}. {names[l]} | {sum(1 for e in entries if e['layer']==l)} | {bylayer[l]:,} |")
M.append(f"| **Total** | **{len(entries)}** | **{tot:,}** |\n")
WINDOW=4194304
M.append("## Fit against SubQ Savant's context window\n")
M.append(f"- Documented window: **4,194,304 tokens (4M), shared between input and output** (SubQ docs FAQ, https://docs.subq.ai/using-the-api/faq/ — \"4M tokens, shared between input and output\"; model `subq-savant-1.4`, https://docs.subq.ai/using-the-api/generate-text/; launch post https://subq.ai/ ).")
M.append(f"- Estimated corpus: {tot:,} tokens = {tot/WINDOW:.0%} of the window. Leaves about {WINDOW-tot:,} tokens for the user document, instructions, reasoning tokens and the answer (reasoning tokens count as output and share the window).")
M.append("- Margin: cl100k_base is not Savant's tokenizer; treat counts as +/-15% until measured against the API's reported usage.")
M.append("- Default API limits for `subq-savant-1.4` (https://docs.subq.ai/using-the-api/rate-limits/): 5,000,000 input tokens/min and 5,000,000 concurrent input tokens, 250 requests/min. A ~2.1M-token request is under both, but only about two such requests fit per minute.\n")
for l in sorted(bylayer):
    M.append(f"\n## Layer {l} — {names[l]}\n")
    M.append("| File | Title | Citation | Official URL | Retrieved | Status | Tokens (est.) |\n|---|---|---|---|---|---|---:|")
    for e in [x for x in entries if x['layer']==l]:
        M.append(f"| `{e['file']}` | {e['title']} | {e['citation']} | {e['url']} | {RET} | {e['status']} | {e['tokens']:,} |")
    notes=[e for e in entries if e['layer']==l and e['note']]
    if notes:
        M.append("\nNotes:")
        for e in notes: M.append(f"- `{e['file']}`: {e['note']}")
open(os.path.join(OUT,"MANIFEST.md"),'w').write("\n".join(M)+"\n")
json.dump(entries,open(os.path.join(OUT,"manifest.json"),"w"),indent=1)
print("TOTAL",tot)
