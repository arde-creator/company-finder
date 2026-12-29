"""Matches the company list to outside records. Usage: match.py TMP_DIR PLACES
A match needs the same cleaned-up name in the same state, plus the same city or ZIP area.
Websites can also match on the exact phone number, if the names or the web address agree."""
import sys,json,re,glob,os,duckdb
T,PL=sys.argv[1:3];c=duckdb.connect();c.execute("SET preserve_insertion_order=false;SET memory_limit='9GB';SET temp_directory='%s/dd'"%T)
c.execute(r"""CREATE MACRO key(s) AS regexp_replace(regexp_replace(replace(lower(s),'&','and'),'\b(incorporated|inc|llc|llp|ltd|co|corp|corporation|company|the|pc|pllc)\b','','g'),'[^a-z0-9]+','','g')""")
c.execute(f"CREATE TABLE co AS SELECT * FROM read_csv('{T}/companies.tsv',delim='\t',header=false,quote='',escape='',columns={{'id':'VARCHAR','st':'VARCHAR','k':'VARCHAR','city':'VARCHAR','zip':'VARCHAR','ph':'VARCHAR','name':'VARCHAR'}})")
c.execute("CREATE TABLE solo AS SELECT st,k FROM co GROUP BY 1,2 HAVING count(*)=1 AND length(k)>=12")
NEAR="c.st=x.st AND c.k=x.k AND c.k<>'' AND (c.city=lower(x.city) OR (c.zip<>'' AND left(c.zip,3)=left(x.zip,3)))"
def out(n,rows):
    with open(f'{T}/{n}.json','w') as f:
        for r in rows:f.write(json.dumps(r,separators=(',',':'),default=str)+'\n')
def grouped(q,cap):
    d={}
    for r in c.execute(q).fetchall():d.setdefault(r[0],[]).append(list(r[1:]))
    return [{'id':i,'a':a[:cap]} for i,a in d.items()]
CSV="read_csv('%s',header=true,all_varchar=true,quote='\"',escape='\"',ignore_errors=true,strict_mode=false,max_line_size=4000000)"
# state registries and licenses
import registries
registries.run(c,T,CSV,out,grouped)
# OSHA inspections and wage cases
import labor
labor.run(c,T,CSV,out,grouped)
# SBA 7(a) and 504 loans
parts=[]
for f in sorted(glob.glob(T+'/sba_*')):
    p='504' if '504' in os.path.basename(f) else '7(a)'
    cols={r[0] for r in c.execute(f"DESCRIBE SELECT * FROM {CSV%f}").fetchall()}
    g=lambda n,d="''":f'"{n}"' if n in cols else d
    parts.append(f"""SELECT key({g('BorrName')}) k,{g('BorrState')} st,{g('BorrCity')} city,{g('BorrZip')} zip,'{p}' prog,left({g('ApprovalDate')},10) d,round(try_cast({g('GrossApproval')} AS DOUBLE)) amt,{g('BankName',g('CDC_Name'))} bank,round(try_cast({g('TermInMonths')} AS DOUBLE)) term,try_cast({g('InitialInterestRate')} AS DOUBLE) rate,{g('LoanStatus')} status,round(try_cast({g('JobsSupported')} AS DOUBLE)) jobs,{g('BusinessAge')}='Change of Ownership' chg,{g('FranchiseName')} fr FROM {CSV%f}""")
c.execute("CREATE TABLE ln AS SELECT * FROM ("+' UNION ALL '.join(parts)+") WHERE amt>0 AND status NOT ILIKE '%CANCLD%'")
out('loans',grouped(f"SELECT c.id,x.prog,x.d,x.amt::BIGINT,x.bank,x.term::INT,x.rate,x.status,x.jobs::INT,coalesce(x.chg,false)::INT,x.fr FROM co c JOIN ln x ON {NEAR} ORDER BY c.id,x.d DESC",8))
# 2020 and 2021 payroll loans. Owners' race, sex and veteran status are never read.
c.execute(f"""CREATE TABLE pp AS SELECT key(BorrowerName) k,BorrowerState st,BorrowerCity city,BorrowerZip zip,strftime(try_strptime(DateApproved,'%m/%d/%Y'),'%Y-%m-%d') d,round(try_cast(CurrentApprovalAmount AS DOUBLE)) amt,round(try_cast(JobsReported AS DOUBLE)) jobs,ServicingLenderName bank,ProcessingMethod m,BusinessType bt,FranchiseName fr FROM {CSV%(T+'/ppp.csv')} WHERE coalesce(NonProfit,'')<>'Y'""")
c.execute("CREATE TABLE psolo AS SELECT st,k FROM pp GROUP BY 1,2 HAVING count(*)<=2 AND count(DISTINCT lower(city))=1")
out('ppp',grouped(f"SELECT DISTINCT c.id,x.d,x.amt::BIGINT,x.jobs::INT,x.bank,x.bt,x.fr FROM co c JOIN pp x ON c.st=x.st AND c.k=x.k AND c.k<>'' AND (c.city=lower(x.city) OR (c.zip<>'' AND left(c.zip,3)=left(x.zip,3)) OR ((c.st,c.k) IN (SELECT (st,k) FROM solo) AND (x.st,x.k) IN (SELECT (st,k) FROM psolo))) WHERE x.amt>0 ORDER BY c.id,x.d",2))
# EPA: permits, inspections and penalties
c.execute(f"""CREATE TABLE ep AS SELECT key(FAC_NAME) k,FAC_STATE st,FAC_CITY city,FAC_ZIP zip,REGISTRY_ID rid,FAC_STREET street,FAC_ACTIVE_FLAG act,try_cast(FAC_INSPECTION_COUNT AS INT) ins,FAC_DATE_LAST_INSPECTION li,try_cast(FAC_FORMAL_ACTION_COUNT AS INT) fa,try_cast(replace(replace(FAC_TOTAL_PENALTIES,'$',''),',','') AS DOUBLE) pen,FAC_DATE_LAST_PENALTY lp,FAC_COMPLIANCE_STATUS cs,(CASE WHEN AIR_FLAG='Y' THEN 'A' ELSE '' END)||(CASE WHEN NPDES_FLAG='Y' THEN 'W' ELSE '' END)||(CASE WHEN RCRA_FLAG='Y' THEN 'H' ELSE '' END)||(CASE WHEN TRI_FLAG='Y' THEN 'T' ELSE '' END) pr FROM {CSV%(T+'/epa.csv')} WHERE FAC_NAME IS NOT NULL""")
out('epa',grouped(f"SELECT c.id,x.rid,x.street,x.city,x.pr,x.ins,x.li,x.fa,x.pen::BIGINT,x.lp,x.cs FROM co c JOIN ep x ON {NEAR} ORDER BY c.id,coalesce(x.pen,0) DESC,coalesce(x.ins,0) DESC",5))
# websites, from the Overture Maps open map of places
if PL.startswith('release/'):
    c.execute("INSTALL httpfs;LOAD httpfs;SET s3_region='us-west-2'");src=f"read_parquet('s3://overturemaps-us-west-2/{PL}/theme=places/type=place/*')"
else:src=f"read_parquet('{PL}')"
c.execute(f"""CREATE TABLE pl AS SELECT row_number() OVER () n,names.primary nm,key(names.primary) k,websites,socials,right(regexp_replace(coalesce(phones[1],''),'[^0-9]','','g'),10) ph,addresses[1].freeform a,addresses[1].locality city,right(addresses[1].region,2) st,left(coalesce(addresses[1].postcode,''),5) zip,confidence cf,operating_status os,basic_category cat FROM {src} WHERE bbox.xmin BETWEEN -180 AND -64 AND bbox.ymin BETWEEN 13 AND 72 AND addresses[1].country IN ('US','PR','GU','VI')""")
print('PLACES',c.execute('SELECT count(*),count(websites) FROM pl').fetchall())
BAD=re.compile(r'(^|\.)(facebook|instagram|linkedin|linktr|yelp|google|goo|youtube|twitter|x|tiktok|pinterest|yellowpages|mapquest|bbb|manta|foursquare|tripadvisor|angi|angieslist|homeadvisor|thumbtack|houzz|nextdoor|groupon|bit|t|wa|apple|amazonaws|dramacat|opentable|doordash|ubereats|grubhub|toasttab|clover|vagaro|booksy|indeed|zillow|realtor|healthgrades|webmd|zocdoc|vitals|g|sites|wikipedia)\.(com|ee|gl|be|me|co|org|page|ly|net|link)$',re.I)
WORD=re.compile(r'[a-z0-9]+');STOP=set('the and of inc llc co corp company services service group a an for in at american national first united general new all pro'.split())
def dom(u):
    m=re.match(r'^(?:https?://)?([^/:?#\s]+)',(u or '').strip(),re.I)
    if not m:return ''
    d=m.group(1).lower();d=d[4:] if d.startswith('www.') else d
    return '' if BAD.search(d) or not re.match(r'^[a-z0-9-]+(\.[a-z0-9-]+)+$',d) or d.endswith(('.gov','.mil')) else d
def words(s):return [w for w in WORD.findall(s.lower().replace('&',' ').replace("'",'')) if w not in STOP]
def agree(a,b,d):
    x,y=words(a),words(b);j=''.join(x[:2]);h=d.split('.')[0].replace('-','')
    if len(set(x)&set(y))>=min(2,len(set(x)),max(1,len(set(y)))) and x and y:return True
    return bool(x) and ((len(x[0])>=4 and x[0] in h) or (len(j)>=5 and j in h) or (len(h)>=3 and h=='' .join(w[0] for w in WORD.findall(a.lower()))[:len(h)]))
q=f"""SELECT c.id,c.name,x.nm,x.websites,x.socials,x.a,x.city,x.st,x.zip,x.cat,x.os,x.cf,1 how,c.k=x.k AS same FROM co c JOIN pl x ON c.ph=x.ph AND length(c.ph)=10 AND c.st=x.st
UNION ALL SELECT c.id,c.name,x.nm,x.websites,x.socials,x.a,x.city,x.st,x.zip,x.cat,x.os,x.cf,2,true FROM co c JOIN pl x ON {NEAR}"""
best={}
for i,name,nm,ws,so,a,city,st,z,cat,os_,cf,how,same in c.execute(q).fetchall():
    d=next((x for x in map(dom,ws or []) if x),'')
    if not (same or agree(name,nm or '',d)):continue
    s=(bool(d),how==1,bool(same),cf or 0)
    if i not in best or s>best[i][0]:best[i]=(s,{'id':i,'u':d,'n':nm,'a':a or '','c':city or '','z':z or '','k':(cat or '').replace('_',' '),'so':next((x for x in (so or []) if re.match(r'https?://(www\.)?(linkedin|facebook)\.com/',x)),''),'o':1 if os_=='permanently_closed' else 0,'h':how})
# a site shared by many companies belongs to a brand or a vendor, not to the company
n={}
for s,r in best.values():
    if r['u']:n[r['u']]=n.get(r['u'],0)+1
for s,r in best.values():
    if n.get(r['u'],0)>8:r['u']=''
out('web',[r for s,r in best.values()])
print('WEB',sum(1 for s,r in best.values() if r['u']),'closed',sum(r['o'] for s,r in best.values()))
