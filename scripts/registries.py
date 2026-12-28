"""State business registries and license boards that publish their records as open data.
Called by match.py. A company matches when the same cleaned-up name is registered in its own state (one entity only,
or one at the same city or ZIP area), or in another state under an address in the company's own city or ZIP area.
Names of officers, owners and agents are never read."""
import os,csv,time,json,urllib.request,urllib.parse,concurrent.futures as F
T0=os.environ.get('REG_BASE','')  # tests point this at stand-in files
UA={'User-Agent':'Mozilla/5.0 (company list data refresh)'}
d=lambda c:f"left({c},10)"
# code: host, dataset, columns to fetch, then how to read each field
REG={
'NY':('data.ny.gov','n9v6-gdp6','dos_id,current_entity_name,initial_dos_filing_date,jurisdiction,entity_type,dos_process_city,dos_process_state,dos_process_zip','',
 dict(id='dos_id',nm='current_entity_name',dt=d('initial_dos_filing_date'),raw="'Active'",ok='1',ty='entity_type',ju='jurisdiction',city='dos_process_city',st='dos_process_state',zip='dos_process_zip')),
'CO':('data.colorado.gov','4ykn-tg5h','entityid,entityname,principalcity,principalstate,principalzipcode,entitystatus,jurisdictonofformation,entitytype,entityformdate','',
 dict(id='entityid',nm="regexp_replace(entityname,', (Dissolved|Delinquent|Withdrawn|Colorado Authority).*$','')",dt=d('entityformdate'),raw='entitystatus',ok="CASE WHEN entitystatus IN ('Good Standing','Exists') THEN 1 WHEN entitystatus IN ('Delinquent','Noncompliant','Registered Agent Resigned') THEN 2 ELSE 0 END",ty="''",ju='jurisdictonofformation',city='principalcity',st='principalstate',zip='principalzipcode')),
'CT':('data.ct.gov','n7gp-d28j','accountnumber,name,status,sub_status,business_type,billingcity,billingstate,billingpostalcode,date_registration,state_or_territory_formation','',
 dict(id='accountnumber',nm='name',dt=d('date_registration'),raw='status',ok="CASE WHEN status LIKE 'Active%' THEN 1 ELSE 0 END",ty='business_type',ju='state_or_territory_formation',city='billingcity',st='billingstate',zip='billingpostalcode')),
'OR':('data.oregon.gov','tckn-sxa6','registry_number,business_name,entity_type,registry_date,associated_name_type,city,state,zip,jurisdiction',"associated_name_type='PRINCIPAL PLACE OF BUSINESS'",
 dict(id='registry_number',nm='business_name',dt=d('registry_date'),raw="'Active'",ok='1',ty='entity_type',ju='jurisdiction',city='city',st='state',zip='zip')),
'PA':('data.pa.gov','xvd7-5r2c','filing_number,business_name,city,state,zip,typeofbusinessregistration,creationdate','',
 dict(id='filing_number',nm='business_name',dt=d('creationdate'),raw="'Active'",ok='1',ty='typeofbusinessregistration',ju="''",city='city',st='state',zip='zip')),
'TX':('data.texas.gov','9cir-efmm','taxpayer_number,taxpayer_name,taxpayer_city,taxpayer_state,taxpayer_zip,taxpayer_organizational_type,responsibility_beginning_date,sos_charter_date,right_to_transact_business_code','',
 dict(id='taxpayer_number',nm='taxpayer_name',dt=d("coalesce(nullif(sos_charter_date,''),responsibility_beginning_date)"),raw="CASE WHEN trim(right_to_transact_business_code)='A' THEN 'Active' ELSE 'Not listed as active to do business' END",ok="CASE WHEN trim(right_to_transact_business_code)='A' THEN 1 ELSE 2 END",ty="''",ju="''",city='taxpayer_city',st='taxpayer_state',zip='taxpayer_zip')),
}
DC=dict(id='FILE_NUMBER',nm='BUSINESS_NAME',dt='EFFECTIVE_DATE',raw="'Active'",ok='1',ty='MODELTYPE',ju="CASE WHEN LOCALE='Domestic' THEN 'DC' ELSE '' END",city='BUSINESS_CITY',st='BUSINESS_STATE',zip='ZIPCODE')
LIC={
'WA':('data.wa.gov','m8qx-ubtq','businessname,contractorlicensenumber,contractorlicensetypecodedesc,specialtycode1desc,city,state,zip,licenseeffectivedate,licenseexpirationdate,contractorlicensestatus','',
 dict(nm='businessname',no='contractorlicensenumber',ty='contractorlicensetypecodedesc',iss=d('licenseeffectivedate'),ex=d('licenseexpirationdate'),ok="contractorlicensestatus='ACTIVE'",raw='contractorlicensestatus',dis="''",city='city',st='state',zip='zip')),
'OR':('data.oregon.gov','g77e-6bhs','full_name,license_number,endorsement_text,orig_regis_date,lic_exp_date,city,state,zip_code','',
 dict(nm='full_name',no='license_number',ty="'Contractor, '||coalesce(endorsement_text,'')",iss='orig_regis_date',ex='lic_exp_date',ok='true',raw="'Active'",dis="''",city='city',st='state',zip='zip_code')),
'IL':('data.illinois.gov','pzzh-kp68','business_name,license_number,description,original_issue_date,expiration_date,license_status,ever_disciplined,city,state,zip',"business='Y' and business_name<>''",
 dict(nm='business_name',no='license_number',ty='description',iss='original_issue_date',ex='expiration_date',ok="license_status='ACTIVE'",raw='license_status',dis="CASE WHEN ever_disciplined='Y' THEN 'D' ELSE '' END",city='city',st='state',zip='zip')),
'CT':('data.ct.gov','ngch-56tr','businessname,fullcredentialcode,credential,issuedate,expirationdate,active,status,city,state,zip',"businessname is not null and credentialtype<>'SE'",
 dict(nm='businessname',no='fullcredentialcode',ty='credential',iss=d('issuedate'),ex=d('expirationdate'),ok="active='1'",raw='status',dis="''",city='city',st='state',zip='zip')),
'CO':('data.colorado.gov','7s5z-vewr','entityname,licensenumber,licensetype,subcategory,title,licensefirstissuedate,licenseexpirationdate,licensestatusdescription,programaction,city,state,mailzipcode','entityname is not null',
 dict(nm='entityname',no='licensenumber',ty="coalesce(nullif(subcategory,''),nullif(title,''),licensetype)",iss=d('licensefirstissuedate'),ex=d('licenseexpirationdate'),ok="licensestatusdescription LIKE 'Active%'",raw='licensestatusdescription',dis="CASE WHEN programaction<>'' THEN 'D' ELSE '' END",city='city',st='state',zip='mailzipcode')),
'DE':('data.delaware.gov','5zy2-grhr','business_name,license_number,category,current_license_valid_from,current_license_valid_to,city,state,zip','',
 dict(nm='business_name',no='license_number',ty='category',iss="''",ex=d('current_license_valid_to'),ok='true',raw="'Active'",dis="''",city='city',st='state',zip='zip')),
'NY':('data.ny.gov','i4jv-zkey','business_name,certificate_number,issued_date,expiration_date,status,city,state,zip_code,business_has_outstanding_wage_assessments,business_has_been_debarred,business_has_final_determination_for_violation_of_labor_or_tax_law,business_has_final_determination_safety_standard_violations','',
 dict(nm='business_name',no='certificate_number',ty="'Public works contractor'",iss=d('issued_date'),ex=d('expiration_date'),ok="status='Active'",raw='status',dis="(CASE WHEN business_has_outstanding_wage_assessments='Yes' THEN 'W' ELSE '' END)||(CASE WHEN business_has_been_debarred='Yes' THEN 'B' ELSE '' END)||(CASE WHEN business_has_final_determination_for_violation_of_labor_or_tax_law='Yes' THEN 'L' ELSE '' END)||(CASE WHEN business_has_final_determination_safety_standard_violations='Yes' THEN 'S' ELSE '' END)",city='city',st='state',zip='zip_code')),
'TX':('data.texas.gov','7358-krk7','business_name,license_number,license_type,license_expiration_date_mmddccyy,business_city_state_zip',"business_city_state_zip is not null and license_type not like '%25Apprentice%25'",
 dict(nm='business_name',no='license_number',ty='license_type',iss="''",ex='license_expiration_date_mmddccyy',ok='true',raw="'Active'",dis="''",city="regexp_extract(business_city_state_zip,'^(.*?),? +[A-Z]{2} +[0-9]',1)",st="regexp_extract(business_city_state_zip,' ([A-Z]{2}) +[0-9]',1)",zip="regexp_extract(business_city_state_zip,'([0-9]{5})',1)")),
}
def get(u,f,n=4):
    for i in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=300) as r,open(f,'wb') as o:
                while b:=r.read(1<<20):o.write(b)
            if os.path.getsize(f)<40:raise OSError('empty')
            return True
        except Exception as e:
            err=e;time.sleep(float(os.environ.get('WAIT_S',8))*(i+1))
    print('SKIPPED',u[:90],err);return False
def fetch(T):
    J=[]
    for k,G in(('reg',REG),('lic',LIC)):
        for s,(h,i,cols,where,_) in G.items():
            u=f'{T0}/{k}_{s}.csv' if T0 else f"https://{h}/resource/{i}.csv?$select={cols}&$limit=9000000"+('&$where='+urllib.parse.quote(where,safe="%'<>=")if where else '')
            J.append((k,s,u,f'{T}/{k}_{s}.csv'))
    with F.ThreadPoolExecutor(5) as p:ok={(k,s) for (k,s,u,f),r in zip(J,p.map(lambda j:get(j[2],j[3]),J)) if r}
    # D.C. publishes through a map server, 2,000 records at a time
    B=(T0+'/dc?') if T0 else 'https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/Business_Licensing_and_Grants_WebMercator/FeatureServer/0/query?'
    q=lambda o:B+urllib.parse.urlencode({'where':"ENTITY_STATUS LIKE 'Active%'",'outFields':'FILE_NUMBER,ENTITY_STATUS,LOCALE,MODELTYPE,BUSINESS_NAME,BUSINESS_CITY,BUSINESS_STATE,ZIPCODE,EFFECTIVE_DATE','returnGeometry':'false','orderByFields':'OBJECTID','resultOffset':o,'resultRecordCount':2000,'f':'json'})
    def page(o):
        for i in range(4):
            try:
                j=json.load(urllib.request.urlopen(urllib.request.Request(q(o),headers=UA),timeout=90))
                if 'features' in j:return [x['attributes'] for x in j['features']]
            except Exception:pass
            time.sleep(float(os.environ.get('WAIT_S',4))*(i+1))
        raise OSError('D.C. did not answer')
    try:
        R=[];o=0
        with F.ThreadPoolExecutor(4) as p:
            while o<900000:
                P=list(p.map(page,range(o,o+16000,2000)));R+=sum(P,[]);o+=16000
                if len(P[-1])<2000:break
        for a in R:a['EFFECTIVE_DATE']=time.strftime('%Y-%m-%d',time.gmtime(a['EFFECTIVE_DATE']/1000)) if a.get('EFFECTIVE_DATE') and a['EFFECTIVE_DATE']>-3e12 else ''
        with open(T+'/reg_DC.csv','w',newline='') as f:w=csv.DictWriter(f,['FILE_NUMBER','ENTITY_STATUS','LOCALE','MODELTYPE','BUSINESS_NAME','BUSINESS_CITY','BUSINESS_STATE','ZIPCODE','EFFECTIVE_DATE'],quoting=csv.QUOTE_ALL,extrasaction='ignore');w.writeheader();w.writerows(R)
        ok.add(('reg','DC')) if R else None
    except Exception as e:print('SKIPPED D.C.',e)
    return ok
def run(c,T,CSV,out,grouped):
    ok=fetch(T);rs=sorted(s for k,s in ok if k=='reg');ls=sorted(s for k,s in ok if k=='lic')
    if len(rs)<5:raise SystemExit('Too few state registries answered: '+','.join(rs)+'. The old data stays.')
    c.execute("CREATE TABLE cx AS SELECT id,st,city,zip,key(CASE WHEN lower(name) LIKE '% dba %' THEN split_part(lower(name),' dba ',1) ELSE name END) k FROM co")
    S=[]
    for s in rs:
        m=DC if s=='DC' else REG[s][4];S.append(f"SELECT '{s}' reg,{m['id']} id,key({m['nm']}) k,{m['dt']} dt,{m['raw']} raw,{m['ok']} ok,{m['ty']} ty,{m['ju']} ju,lower({m['city']}) city,upper({m['st']}) st,{m['zip']} zip FROM {CSV%(f'{T}/reg_{s}.csv')}")
    c.execute("CREATE TABLE rg AS SELECT reg,id,k,max(dt) dt,max(raw) raw,max(ok)::INT ok,max(ty) ty,max(ju) ju,city,st,left(zip,5) zip FROM ("+' UNION ALL '.join(S)+") WHERE k<>'' AND k IN (SELECT k FROM cx) GROUP BY reg,id,k,city,st,left(zip,5)")
    print('REGISTRY',c.execute("SELECT reg,count(DISTINCT id) FROM rg GROUP BY 1 ORDER BY 1").fetchall())
    c.execute("""CREATE TABLE hit AS SELECT c.id cid,r.*,c.st=r.reg home,(r.st=c.st AND (r.city=c.city OR (c.zip<>'' AND left(c.zip,3)=left(r.zip,3)))) near FROM cx c JOIN rg r ON c.k=r.k AND (r.reg=c.st OR (r.st=c.st AND (r.city=c.city OR (c.zip<>'' AND left(c.zip,3)=left(r.zip,3)))))""")
    c.execute("""CREATE TABLE one AS SELECT cid,reg,count(DISTINCT id) n,count(DISTINCT CASE WHEN ok=1 THEN id END) a FROM hit WHERE home GROUP BY 1,2""")
    c.execute("CREATE TABLE names AS SELECT st,k,count(*) n FROM cx GROUP BY 1,2")
    # the best entity per registry: near and active first; an entity elsewhere in the state counts only if it is the only one with that name
    q="""SELECT cid,reg,id,dt,ok,raw,ty,ju,home::INT FROM (SELECT h.*,row_number() OVER (PARTITION BY h.cid,h.reg ORDER BY near DESC,(ok=1) DESC,ok DESC,dt) rn FROM hit h LEFT JOIN one o ON o.cid=h.cid AND o.reg=h.reg JOIN cx c ON c.id=h.cid JOIN names nn ON nn.st=c.st AND nn.k=c.k WHERE near OR (home AND nn.n=1 AND length(h.k)>=6 AND ((ok=1 AND o.a=1) OR o.n=1))) WHERE rn=1 ORDER BY cid,home DESC,(ok=1) DESC,dt"""
    out('reg',grouped(q,6))
    L=[]
    for s in ls:
        m=LIC[s][4];L.append(f"SELECT '{s}' reg,key({m['nm']}) k,{m['no']} no,{m['ty']} ty,{m['iss']} iss,{m['ex']} ex,({m['ok']})::INT ok,{m['raw']} raw,{m['dis']} dis,lower({m['city']}) city,upper({m['st']}) st,left({m['zip']},5) zip FROM {CSV%(f'{T}/lic_{s}.csv')}")
    if L:
        c.execute("CREATE TABLE lc AS SELECT DISTINCT * FROM ("+' UNION ALL '.join(L)+") WHERE k<>'' AND k IN (SELECT k FROM cx)")
        out('lic',grouped("SELECT c.id,x.reg,x.no,x.ty,x.iss,x.ex,x.ok,x.raw,x.dis FROM cx c JOIN lc x ON x.k=c.k AND x.st=c.st AND (x.city=c.city OR (c.zip<>'' AND left(c.zip,3)=left(x.zip,3))) WHERE x.ok=1 OR x.dis<>'' ORDER BY c.id,x.ok DESC,x.dis DESC,x.ex DESC",6))
    else:out('lic',[])
    json.dump({'reg':rs,'lic':ls},open(T+'/states.json','w'))
