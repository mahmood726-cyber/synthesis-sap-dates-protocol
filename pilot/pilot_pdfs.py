import json,urllib.request,subprocess,re,os,sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
os.makedirs('pdfs',exist_ok=True); os.makedirs('txt',exist_ok=True)
S=json.load(open('pilot.json'))
M=dict(jan=1,feb=2,mar=3,apr=4,may=5,jun=6,jul=7,aug=8,sep=9,oct=10,nov=11,dec=12)
def dates(t):
    out=[]
    for d,m,y in re.findall(r'\b(\d{1,2})[\s\-]*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?[\s\-,]*((?:19|20)\d\d)',t,re.I): out.append('%s-%02d-%02d'%(y,M[m.lower()],int(d)))
    for m,d,y in re.findall(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*((?:19|20)\d\d)',t,re.I): out.append('%s-%02d-%02d'%(y,M[m.lower()],int(d)))
    out+=['%s-%s-%s'%x for x in re.findall(r'\b(20\d\d)-(\d\d)-(\d\d)\b',t)]
    num=re.findall(r'\b\d{1,2}[/.]\d{1,2}[/.](?:20)?\d\d\b',t)
    return out,num
for s in S:
    n=s['protocolSection']['identificationModule']['nctId']
    for d in s['documentSection']['largeDocumentModule']['largeDocs']:
        if not d.get('hasSap'):continue
        fn=d['filename'];p='pdfs/%s_%s'%(n,fn)
        if not os.path.exists(p):
            try: open(p,'wb').write(urllib.request.urlopen(urllib.request.Request('https://cdn.clinicaltrials.gov/large-docs/%s/%s/%s'%(n[-2:],n,fn),headers={'User-Agent':'research-client'}),timeout=90).read())
            except Exception as e: print(n,'FAIL',e);continue
        tx='txt/%s_%s.txt'%(n,fn)
        subprocess.run(['pdftotext','-layout',p,tx],capture_output=True)
        t=open(tx,encoding='utf-8',errors='replace').read() if os.path.exists(tx) else ''
        pages=t.split('\f');head='\f'.join(pages[:2])
        hd,hn=dates(head);ad,an=dates(t)
        vh=bool(re.search(r'(version|revision|document|amendment)\s+history|summary of (changes|amendments)|history of (changes|amendments)',t,re.I))
        print(n,d['typeAbbrev'],'reg',d['date'],'up',d['uploadDate'][:10],'pc',s['protocolSection']['statusModule']['primaryCompletionDateStruct']['date'][:4],'pages',len(pages),'chars',len(t),'| inhead',d['date'] in hd,'anywhere',d['date'] in ad,'| head',sorted(set(hd))[:4],hn[:3],'| earlier',sorted(x for x in set(ad) if x<d['date'])[-3:],'vh',vh)
