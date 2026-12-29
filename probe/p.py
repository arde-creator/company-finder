import urllib.request as u,json,zipfile,io,time,re
UA={'User-Agent':'BuyWorthy company finder rickylazarde@gmail.com'}
try:u.urlopen(u.Request('https://www.sec.gov/files/company_tickers_exchange.json',headers={'User-Agent':'BuyWorthy'}))
except Exception as e:print('T body',' '.join(re.sub('<[^>]+>',' ',e.read().decode('utf8','replace')).split())[:900])
def o(x):return u.urlopen(u.Request(x,headers=UA),timeout=300)
def T(*a):print('T',*a)
try:
    j=json.load(o('https://www.sec.gov/files/company_tickers_exchange.json'));D=j['data'];T(j['fields'],len(D),len({r[0] for r in D}),D[:3]);import collections;T(collections.Counter(r[3] for r in D))
except Exception as e:T('ERR tick',e)
for n in ['xbrl/companyfacts','bulkdata/submissions']:
    x='https://www.sec.gov/Archives/edgar/daily-index/'+n+'.zip'
    try:
        t=time.time();r=o(x);T(x,r.status,r.headers.get('content-length'),r.headers.get('last-modified'),r.headers.get('etag'))
        with open('f.zip','wb') as f:
            while b:=r.read(1<<22):f.write(b)
        z=zipfile.ZipFile('f.zip');L=z.infolist();T('sec',round(time.time()-t),len(L),sum(i.file_size for i in L)//10**6,'MB')
        a=json.loads(z.read('CIK0000105634.json'))
        if 'facts' in a:
            T(a['entityName'],list(a['facts']),{k:list(v)[:4] for k,v in a['facts'].items()});g=a['facts']['us-gaap'];T(len(g))
            for k in ['Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','OperatingIncomeLoss','DepreciationDepletionAndAmortization','LongTermDebtNoncurrent']:T(k,json.dumps(g[k]['units']['USD'][-2:]) if k in g else None)
            T(json.dumps(a['facts']['dei'])[:700])
        else:T({k:(v if not isinstance(v,(dict,list)) else str(v)[:300]) for k,v in a.items()});T([k for k in a['filings']['recent']])
    except Exception as e:T('ERR',x,e)
try:
    h=o('https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data').read().decode();f=re.findall(r'href="([^"]*cnsfails[^"]*)"',h);T(len(f),f[:4]);z=zipfile.ZipFile(io.BytesIO(o('https://www.sec.gov'+f[0]).read()));t=z.read(z.namelist()[0]).decode('latin1').split('\n');T(len(t),t[:4],len({l.split('|')[2] for l in t if l.count('|')>4}))
except Exception as e:T('ERR ftd',e)
