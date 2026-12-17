import json,urllib.request,urllib.parse,random,sys,io,collections,re,time
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research-client'}),timeout=90))
B='https://clinicaltrials.gov/api/v2/studies?'
base='AREA[DesignAllocation]RANDOMIZED AND AREA[DesignMasking]NONE AND AREA[LargeDocHasSAP]true'
F='NCTId,PrimaryCompletionDate,PrimaryCompletionDateType,LargeDocumentModule'
def fetch(q,extra):
    out=[];tok=None
    while True:
        p={'query.term':q,'filter.advanced':extra,'aggFilters':'results:with','fields':F,'pageSize':1000,'countTotal':'true'}
        if tok:p['pageToken']=tok
        d=get(B+urllib.parse.urlencode({k:v for k,v in p.items() if k!='query.term'}))
        out+=d['studies'];tok=d.get('nextPageToken')
        if not tok:return out
# eligible COUNT only (no outcome)
def count(f): return get(B+urllib.parse.urlencode({'filter.advanced':f,'aggFilters':'results:with','countTotal':'true','pageSize':1,'fields':'NCTId'}))['totalCount']
el=base+' AND AREA[PrimaryCompletionDate]RANGE[2018-01-01,2025-12-31]'
print('eligible open-label',count(el))
print('masked comparison',count(el.replace('AREA[DesignMasking]NONE','(AREA[DesignMasking]SINGLE OR AREA[DesignMasking]DOUBLE OR AREA[DesignMasking]TRIPLE OR AREA[DesignMasking]QUADRUPLE)')))
# pilot pool: outside the eligibility window
pool=fetch(None,base+' AND (AREA[PrimaryCompletionDate]RANGE[2017-01-18,2017-12-31] OR AREA[PrimaryCompletionDate]RANGE[2026-01-01,MAX])')
print('pilot pool',len(pool))
pool.sort(key=lambda s:s['protocolSection']['identificationModule']['nctId'])
S=random.Random(63).sample(pool,60)
json.dump(S,open('pilot.json','w'))
c=collections.Counter()
for s in S:
    docs=s['documentSection']['largeDocumentModule']['largeDocs']
    sap=[d for d in docs if d.get('hasSap')]
    pc=s['protocolSection']['statusModule'].get('primaryCompletionDateStruct',{})
    c['pcd_len_%d'%len(pc.get('date',''))]+=1; c['pcdtype_'+str(pc.get('type'))]+=1
    c['nsapdocs_%d'%len(sap)]+=1
    for d in sap:
        c['type_'+d['typeAbbrev']]+=1
        c['has_date']+= 'date' in d; c['docs']+=1
        if 'date' in d:
            c['date_len_%d'%len(d['date'])]+=1
            u=d.get('uploadDate','')[:10]
            c['date_eq_upload' if d['date']==u else 'date_before_upload' if d['date']<u else 'date_after_upload']+=1
for k in sorted(c): print(k,c[k])
