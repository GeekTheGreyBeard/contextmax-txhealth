"""HTML -> text converters for Texas statutes (tcss.legis.texas.gov) and enrolled bills (capitol.texas.gov)."""
import re, html

def statute_to_text(h):
    h=re.sub(r'(?is)<style.*?</style>','',h)
    h=re.sub(r'(?is)<head>.*?</head>','',h)
    h=re.sub(r'(?i)</p>|<br\s*/?>|</div>|</pre>','\n',h)
    h=re.sub(r'(?s)<[^>]+>','',h)
    h=html.unescape(h).replace('\xa0',' ')
    lines=[re.sub(r'[ \t]+',' ',l).strip() for l in h.split('\n')]
    out=[];prev=''
    for l in lines:
        if not l: 
            continue
        out.append(l)
    return "\n\n".join(out)

def bill_to_text(h):
    h=re.sub(r'(?is)<style.*?</style>|<head>.*?</head>','',h)
    rows=re.findall(r'(?is)<tr[^>]*>(.*?)</tr>',h)
    lines=[]
    for r in rows:
        cells=re.findall(r'(?is)<td[^>]*>(.*?)</td>',r)
        txt=[html.unescape(re.sub(r'(?s)<[^>]+>','',c)).replace('\xa0',' ').strip() for c in cells]
        txt=[t for t in txt if t and not re.fullmatch(r'\d{1,3}',t)]
        if txt: lines.append(' '.join(txt))
    # join wrapped lines into paragraphs: break when line starts with SECTION, (a) style marker, or ALL CAPS heading
    paras=[];cur=''
    for l in lines:
        l=re.sub(r'\s+',' ',l)
        if re.match(r'^(SECTION \d+|Sec\. \d|ARTICLE|\([a-z0-9]+\)|\d+\.\s|[A-Z][A-Z ,;\-]{8,}$|SUBCHAPTER|CHAPTER|SUBTITLE)',l) and cur:
            paras.append(cur);cur=l
        else:
            cur=(cur+' '+l).strip()
    if cur: paras.append(cur)
    return "\n\n".join(paras)
