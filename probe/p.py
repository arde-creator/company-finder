import urllib.request as U,json,re
UA={'User-Agent':'Mozilla/5.0 (company list data refresh)'}
def g(u,n=300000,t=60,h=None):
    try:
        r=U.urlopen(U.Request(u,headers={**UA,**(h or {})}),timeout=t);return r.status,r.headers,r.read(n)
    except Exception as e:return getattr(e,'code',0),{},str(e)[:150].encode()
S={'NY':('data.ny.gov','n9v6-gdp6'),'CO':('data.colorado.gov','4ykn-tg5h'),'CT':('data.ct.gov','n7gp-d28j'),'OR':('data.oregon.gov','tckn-sxa6'),'TXtax':('data.texas.gov','9cir-efmm'),'PA':('data.pa.gov','xvd7-5r2c'),'WAc':('data.wa.gov','m8qx-ubtq'),'TDLR':('data.texas.gov','7358-krk7'),'CCB':('data.oregon.gov','g77e-6bhs'),'DElic':('data.delaware.gov','5zy2-grhr')}
for k,(d,i) in S.items():
    s,h,b=g(f'https://{d}/resource/{i}.json?$limit=2&$offset=70000')
    print('T S',k,s,json.dumps(json.loads(b)[:2]) if s==200 else b)
s,h,b=g('https://data.iowa.gov/api/catalog/v1?q=business%20entities',9000);print('T IA',s,b[:1500])
for u in ['https://data.iowa.gov/','https://datahub.iowa.gov/','https://opendata.dc.gov/api/search/v1/collections/all/items?q=corporate%20registration&limit=10','https://opendata.dc.gov/api/search/v1/collections/all/items?q=corporate&limit=20','https://apiprod.dol.gov/v4/datasets','https://cis.scc.virginia.gov/DataSales/DownloadBEDataSalesFile','https://www.cslb.ca.gov/onlineservices/dataportal/ContractorList','https://www2.myfloridalicense.com/instant-public-records/','https://dos.fl.gov/sunbiz/other-services/data-downloads/quarterly-data/','https://data.ct.gov/api/catalog/v1?q=business%20registry&limit=10']:
    s,h,b=g(u,900000);t=b.decode(errors='replace')
    if 'dc.gov' in u or 'dol.gov' in u:
        try:
            j=json.loads(t);print('T J',u,[ (x['properties'].get('title'),x['properties'].get('url')) for x in j['features']] if 'features' in j else [(x['name'],x['tablename'],x.get('api_url')) for x in j['datasets'] if re.search('(?i)osha|whd|wage',str(x))][:20]);continue
        except Exception as e:print('T Je',e)
    if 'catalog' in u:
        try:print('T J',[(r['resource']['name'],r['resource']['id']) for r in json.loads(t)['results']]);continue
        except Exception:pass
    print('T U',u,s,[x for x in dict.fromkeys(re.findall(r'(?:href|action)="([^"]+)"',t)) if re.search(r'(?i)\.(zip|csv|txt)|download|data|sftp|extract',x)][:30],re.sub(r'\s+',' ',re.sub(r'<(script|style).*?</\1>|<[^>]+>',' ',t,flags=re.S))[:900])
