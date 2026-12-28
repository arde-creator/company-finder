import urllib.request as U,json,re,http.cookiejar as K,urllib.parse as P
UA={'User-Agent':'Mozilla/5.0 (company list data refresh)'}
op=U.build_opener(U.HTTPCookieProcessor(K.CookieJar()))
def g(u,n=300000,t=60,d=None):
    try:
        r=op.open(U.Request(u,headers=UA,data=d),timeout=t);return r.status,r.headers,r.read(n)
    except Exception as e:return getattr(e,'code',0),{},str(e)[:150].encode()
for k,(d,i) in {'CCB':('data.oregon.gov','g77e-6bhs'),'ILlic':('data.illinois.gov','pzzh-kp68'),'CTlic':('data.ct.gov','ngch-56tr'),'COlic':('data.colorado.gov','7s5z-vewr'),'DEprof':('data.delaware.gov','pjnv-eaih'),'NYcon':('data.ny.gov','i4jv-zkey'),'ORbcd':('data.oregon.gov','vhbr-cuaq'),'TXsales':('data.texas.gov','jrea-zgmq'),'NYstatus':('data.ny.gov','3gg2-jgnp'),'NYall':('data.ny.gov','63wc-4exh'),'COhist':('data.colorado.gov','casm-dbbj')}.items():
    s,h,b=g(f'https://{d}/resource/{i}.json?$limit=1&$offset=900');c=g(f'https://{d}/resource/{i}.json?$select=count(*)')[2][:40]
    print('T S',k,s,c.decode(),b.decode(errors='replace').replace('\n','')[:1100])
s,h,b=g('https://data.illinois.gov/resource/pzzh-kp68.json?$select=license_type,count(*)&$where=business=%27Y%27&$group=license_type&$order=count(*)%20desc&$limit=40');print('T IL',s,b.decode().replace('\n','')[:1500])
s,h,b=g('https://data.texas.gov/resource/9cir-efmm.json?$select=right_to_transact_business_code,sos_status_code,count(*)&$group=right_to_transact_business_code,sos_status_code&$order=count(*)%20desc&$limit=30');print('T TX',b.decode().replace('\n','')[:1800])
s,h,b=g('https://data.texas.gov/resource/9cir-efmm.json?$select=taxpayer_state,count(*)&$group=taxpayer_state&$order=count(*)%20desc&$limit=12');print('T TX',b.decode().replace('\n','')[:700])
s,h,b=g('https://data.colorado.gov/resource/4ykn-tg5h.json?$select=entitystatus,count(*)&$group=entitystatus&$order=count(*)%20desc&$limit=20');print('T CO',b.decode().replace('\n','')[:1200])
s,h,b=g('https://data.ct.gov/resource/n7gp-d28j.json?$select=status,count(*)&$group=status&$limit=20');print('T CT',b.decode().replace('\n','')[:700])
s,h,b=g('https://data.pa.gov/resource/xvd7-5r2c.json?$select=party_type,count(*)&$group=party_type&$order=count(*)%20desc&$limit=12');print('T PA',b.decode().replace('\n','')[:700])
u='https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/Business_Licensing_and_Grants_WebMercator/FeatureServer/0'
s,h,b=g(u+'?f=json');
try:j=json.loads(b);print('T DC',j.get('maxRecordCount'),[f['name'] for f in j['fields']])
except Exception as e:print('T DC',s,b[:200])
print('T DC',g(u+'/query?where=1%3D1&outFields=*&resultRecordCount=1&f=json&returnGeometry=false')[2][-1500:],g(u+'/query?where=1%3D1&returnCountOnly=true&f=json')[2])
for q in range(1,8):
    s,h,b=g(f'https://apiprod.dol.gov/v4/datasets?page={q}',2000000)
    try:j=json.loads(b);print('T DOL',q,[(x['name'],x.get('api_url')) for x in j['datasets']][:40],{k:v for k,v in j.items() if k!='datasets'})
    except Exception as e:print('T DOL',s,b[:150]);break
for u in ['https://data.iowa.gov/catalog/dataset/554','https://www.cslb.ca.gov/onlineservices/dataportal/ContractorList','https://cis.scc.virginia.gov/DataSales/DownloadBEDataSalesFile','https://data.virginia.gov/api/3/action/package_search?q=scc+business&rows=10','https://www.ohiosos.gov/business/business-reports/','https://bizfileonline.sos.ca.gov/data-requests','https://comptroller.texas.gov/taxes/franchise/account-status/search/32003805085','https://www.sos.state.co.us/biz/BusinessEntityDetail.do?masterFileId=19871598326']:
    s,h,b=g(u,900000);t=b.decode(errors='replace');print('T U',u,s,[x for x in dict.fromkeys(re.findall(r'(?:href|action|url)"?[=:]\s*"([^"]+)"',t)) if re.search(r'(?i)\.(zip|csv|txt)|download|resource|export',x)][:20],re.findall(r'<input[^>]+>|<select[^>]+>|<button[^>]+>',t)[:12],re.sub(r'\s+',' ',re.sub(r'<(script|style).*?</\1>|<[^>]+>',' ',t,flags=re.S))[:700])
