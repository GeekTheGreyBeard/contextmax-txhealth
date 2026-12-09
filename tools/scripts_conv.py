"""Convert Federal Register XML and eCFR XML to clean markdown-ish text."""
import re,sys,json
from bs4 import BeautifulSoup, NavigableString

def txt(el):
    # inline text, footnote refs removed (keep text), collapse whitespace
    for t in el.find_all(['E','SU','FTREF']):
        pass
    s=el.get_text(' ',strip=False)
    s=re.sub(r'\s+',' ',s).strip()
    s=re.sub(r'\s+([,.;:)])',r'\1',s); s=re.sub(r'\(\s+',r'(',s)
    return s

def table(el):
    rows=[]
    for tr in el.find_all('ROW'):
        cells=[txt(c) for c in tr.find_all(['ENT'])]
        rows.append('| '+' | '.join(cells)+' |')
    return "\n".join(rows)

def fr_to_md(xml,meta):
    soup=BeautifulSoup(xml,'lxml-xml')
    out=[]
    out.append(f"# {meta['title']}\n")
    out.append(f"Federal Register citation: {meta['citation']}; document number {meta['document_number']}; type: {meta['type']}; published {meta['publication_date']}; effective: {meta.get('effective_on')}.\n")
    out.append(f"Source: {meta['html_url']}\n")
    root=soup.find(['RULE','PRORULE','NOTICE'])
    def walk(el):
        for ch in el.children:
            if isinstance(ch,NavigableString): continue
            n=ch.name
            if n in ('PRTPAGE','GPH','GID','FTREF','PRTPAGE','SIG','FRDOC','BILCOD','EDNOTE','AUTH' ) and n!='AUTH':
                continue
            if n=='HD':
                lvl={'HED':'##','HD1':'##','HD2':'###','HD3':'####','HD4':'#####','HD5':'#####','HD6':'#####'}.get(ch.get('SOURCE','HD3'),'####')
                t=txt(ch)
                if t: out.append(f"\n{lvl} {t}\n")
            elif n in ('P','FP','EXTRACT_P','PSPACE','NOTE','FTNT','HED','SUBJECT','AGENCY','DATES','CFR','RIN'):
                if n=='FTNT':
                    out.append("[Footnote] "+txt(ch)); continue
                t=txt(ch)
                if t: out.append(t+"\n")
            elif n=='GPOTABLE':
                tt=ch.find('TTITLE')
                if tt: out.append("Table: "+txt(tt))
                out.append(table(ch)+"\n")
            elif n=='SECTNO':
                out.append("\n### "+txt(ch)+" ")
            elif n=='SUBJECT':
                out.append(txt(ch)+"\n")
            elif n in('TTITLE','BOXHD','CHED','ROW','ENT','TNOTE','TDESC','TNOTE','STUB','COLHD'):
                continue
            else:
                walk(ch)
    if root: walk(root)
    s="\n".join(out)
    s=re.sub(r'\n{3,}','\n\n',s)
    return s

def ecfr_to_md(xml,citation,title,url,asof):
    soup=BeautifulSoup(xml,'lxml-xml')
    out=[f"# {title}\n",f"Citation: {citation}\nSource: {url}\nCurrent as of: {asof} (eCFR; see MANIFEST for pending amendments not yet incorporated)\n"]
    def walk(el):
        for ch in el.children:
            if isinstance(ch,NavigableString): continue
            n=ch.name
            if n=='HEAD':
                depth=len([p for p in ch.parents if p.name and p.name.startswith('DIV')])
                out.append("\n"+"#"*min(1+depth,6)+" "+txt(ch)+"\n")
            elif n in('P','FP','NOTE','EXTRACT','PSPACE','CITA','AUTH','SOURCE','EDNOTE','XREF','SECAUTH','APPRO','FTNT'):
                if n in ('XREF',): 
                    t=txt(ch); 
                    if t: out.append("[eCFR note] "+t+"\n")
                elif n in('AUTH','SOURCE','CITA','EXTRACT','NOTE','SECAUTH','EDNOTE','FTNT'):
                    t=txt(ch)
                    if t: out.append(t+"\n")
                else:
                    t=txt(ch)
                    if t: out.append(t+"\n")
            elif n=='TABLE' or n=='GPOTABLE':
                out.append(table(ch)+"\n")
            elif n in('HED','HEAD'): pass
            elif n.startswith('DIV'):
                walk(ch)
            else:
                walk(ch)
    walk(soup)
    s="\n".join(out)
    return re.sub(r'\n{3,}','\n\n',s)
