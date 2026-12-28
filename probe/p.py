import urllib.request as U,json,re
UA={'User-Agent':'Mozilla/5.0 (company list data refresh)'}
def g(u,n=300000,t=60):
    try:
        r=U.urlopen(U.Request(u,headers=UA),timeout=t);return r.status,dict(r.headers),r.read(n)
    except Exception as e:return getattr(e,'code',0),{},str(e)[:150].encode()
Q={'CCB':('data.oregon.gov','g77e-6bhs',''),'ILlic':('data.illinois.gov','pzzh-kp68',"&$where=business=%27Y%27"),'CTlic':('data.ct.gov','ngch-56tr',"&$where=businessname%20is%20not%20null"),'COlic':('data.colorado.gov','7s5z-vewr',''),'NYcon':('data.ny.gov','i4jv-zkey',''),'DEprof':('data.delaware.gov','pjnv-eaih',''),'TDLR':('data.texas.gov','7358-krk7',''),'WA':('data.wa.gov','m8qx-ubtq','')}
for k,(d,i,w) in Q.items():
    s,h,b=g(f'https://{d}/resource/{i}.json?$limit=1&$offset=500{w}')
    try:print('T S',k,json.dumps(json.loads(b))[:1500])
    except Exception:print('T S',k,s,b[:200])
    s,h,b=g(f'https://{d}/api/views/{i}.json',900000)
    try:print('T COL',k,[c['fieldName'] for c in json.loads(b)['columns'] if c['fieldName'][0]!=':'])
    except Exception as e:print('T COL',k,e)
for d,i in [('data.texas.gov','9cir-efmm'),('data.ny.gov','n9v6-gdp6'),('data.pa.gov','xvd7-5r2c'),('data.colorado.gov','4ykn-tg5h'),('data.ct.gov','n7gp-d28j'),('data.oregon.gov','tckn-sxa6')]:
    j=json.loads(g(f'https://{d}/api/views/{i}.json',900000)[2]);print('T LIC',d,(j.get('license') or {}).get('name'),re.sub(r'\s+',' ',j.get('description') or '')[:700]);print('T DESC',[(c['fieldName'],re.sub(r'\s+',' ',c.get('description') or '')[:420]) for c in j['columns'] if re.search('status|right_to|creation|date|jurisd',c['fieldName'])])
for x in json.loads(g('https://data.virginia.gov/api/3/action/package_search?q=scc+business&rows=20',3000000)[2])['result']['results']:
    for r in x['resources']:
        if re.search(r'(corp|llc|lp)\.csv',r['url']):
            s,h,b=g(r['url'],1500);print('T VA',r['url'].split('/')[-1],h.get('Last-Modified') or h.get('last-modified'),h.get('Content-Length') or h.get('content-length'),r.get('last_modified'),x.get('license_title'),b.decode(errors='replace')[:900].replace('\r','').replace('\n',' // '))
