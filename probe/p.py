import urllib.request as U,json,urllib.parse as P,re,concurrent.futures as F
UA={'User-Agent':'Mozilla/5.0 (company list data refresh)'}
def g(u,n=3000,t=45,h=None):
    try:
        r=U.urlopen(U.Request(u,headers={**UA,**(h or {})}),timeout=t);return r.status,dict(r.headers),r.read(n)
    except Exception as e:return getattr(e,'code',0),{},str(e)[:150].encode()
S={'NY active':('data.ny.gov','n9v6-gdp6'),'CO':('data.colorado.gov','4ykn-tg5h'),'CT':('data.ct.gov','n7gp-d28j'),'OR':('data.oregon.gov','tckn-sxa6'),'IA':('data.iowa.gov','ez5t-3qay'),'TX tax':('data.texas.gov','9cir-efmm'),'PA':('data.pa.gov','xvd7-5r2c'),'WA contractors':('data.wa.gov','m8qx-ubtq'),'TX TDLR':('data.texas.gov','7358-krk7'),'OR CCB':('data.oregon.gov','g77e-6bhs')}
for k,(d,i) in S.items():
    s,h,b=g(f'https://{d}/resource/{i}.json?$limit=1',2500);c=g(f'https://{d}/resource/{i}.json?$select=count(*)')[2][:60];m=g(f'https://{d}/api/views/{i}.json',400000)[2]
    try:j=json.loads(m);nm=j.get('name'),j.get('rowsUpdatedAt')
    except Exception:nm=''
    print('T S',k,s,nm,c.decode(),b.decode(errors='replace')[:1700])
seen=set()
for q in ['business entities registered','corporations active secretary of state','business registry entity','active business entities','contractor licenses active','corporation filings','professional licenses active','franchise tax permit','sales tax permit business location','business licenses statewide']:
    s,h,b=g('https://api.us.socrata.com/api/catalog/v1?only=datasets&limit=60&q='+P.quote(q),4000000)
    try:R=json.loads(b)['results']
    except Exception as e:print('T cat',q,s,b[:100]);continue
    for r in R:
        x=r['resource'];d=r['metadata']['domain']
        if x['id'] in seen or not re.search(r'data\.[a-z]+\.gov|\.state\.|opendata|data\.[a-z]{2}\.gov',d):continue
        seen.add(x['id']);n=x['name']
        if re.search(r'(?i)corporat|business|entit|licen|permit holder|contractor',n) and (x.get('page_views') or {}).get('page_views_total',0)>1500:print('T C',d,x['id'],x['data_updated_at'][:10],n[:90])
for k,u in {'VA':'https://cis.scc.virginia.gov/DataSales/DownloadBEDataSalesFile','VA2':'https://www.scc.virginia.gov/businesses/business-resources/bulk-data/','AK':'https://www.commerce.alaska.gov/cbp/DBDownloads/CorporationsDownload.CSV','AK lic':'https://www.commerce.alaska.gov/cbp/DBDownloads/BusinessLicenseDownload.CSV','OH':'https://www.ohiosos.gov/businesses/business-reports/','OH2':'https://publicfiles.ohiosos.gov/','FL':'https://dos.fl.gov/sunbiz/other-services/data-downloads/','WY':'https://wyobiz.wyo.gov/Business/Database.aspx','CA cslb':'https://www.cslb.ca.gov/onlineservices/dataportal/ContractorList','FL dbpr':'https://www2.myfloridalicense.com/instant-public-records/','OSHA ITA':'https://www.osha.gov/Establishment-Specific-Injury-and-Illness-Data','DOL enf':'https://enforcedata.dol.gov/views/data_summary.php','DOL enf2':'https://enfxfr.dol.gov/data_catalog/OSHA/','DOL api':'https://apiprod.dol.gov/v4/datasets','WV':'https://apps.sos.wv.gov/business/corporations/','ME':'https://www.maine.gov/sos/cec/corp/','NC':'https://www.sosnc.gov/online_services/imaging/download_ready_reports','DC':'https://opendata.dc.gov/api/search/v1/collections/dataset/items?q=corporate%20registrations','VT':'https://bizfilings.vermont.gov/','ID':'https://sosbiz.idaho.gov/','KY':'https://web.sos.ky.gov/bulkdata/','AR':'https://www.sos.arkansas.gov/business-commercial-services-bcs/bulk-data-download','MN':'https://www.sos.mn.gov/business-liens/business-help/','MS':'https://corp.sos.ms.gov/','UT':'https://opendata.utah.gov/','DE':'https://data.delaware.gov/resource/5zy2-grhr.json?$limit=1','MO':'https://data.mo.gov/resource/ew3h-q8a3.json?$limit=1','NJ':'https://data.nj.gov/','IL':'https://data.illinois.gov/','IL lic':'https://data.illinois.gov/resource/pzzh-kp68.json?$limit=1','GLEIF':'https://api.gleif.org/api/v1/lei-records?page[size]=1&filter[entity.legalAddress.country]=US'}.items():
    s,h,b=g(u,300000);t=b.decode(errors='replace');l=[x for x in set(re.findall(r'(?:href|src)="([^"]+)"',t)) if re.search(r'(?i)\.(zip|csv|txt|xlsx?)|download|bulk|sftp',x)]
    print('T U',k,s,h.get('Content-Type'),h.get('Content-Length'),h.get('Last-Modified'),'|',l[:14],'|',re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t))[:260 if not k.startswith(('AK','DE','MO','IL')) else 900])
