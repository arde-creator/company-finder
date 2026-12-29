"""OSHA inspections and wage cases, from the Labor Department's open data files. No key or account is needed.
Called by match.py. A company matches on the same cleaned-up name in its own state, at the same city or ZIP area
(OSHA's mailing address counts too, because crews are often inspected at a job site). OSHA covers the last ten years;
wage cases go back to October 2004. Workers' details are never read."""
import os,glob,zipfile,json,time,urllib.request
B=os.environ.get('LABOR','https://data.dol.gov/data-catalog');UA={'User-Agent':'Mozilla/5.0 (company list data refresh)'}
F={'insp':'OSHA/inspection/OSHA_inspection','viol':'OSHA/violation/OSHA_violation','inj':'OSHA/accident_injury/OSHA_accident_injury','wage':'WHD/enforcement/WHD_enforcement'}
def get(k,T):
    for i in range(5):
        try:
            z=f'{T}/{k}.zip'
            with urllib.request.urlopen(urllib.request.Request(f'{B}/{F[k]}.zip',headers=UA),timeout=300) as r,open(z,'wb') as o:
                while b:=r.read(1<<20):o.write(b)
            d=f'{T}/{k}';zipfile.ZipFile(z).extractall(d);os.remove(z);n=sorted(os.path.basename(x) for x in glob.glob(d+'/*.csv'))
            if not n:raise OSError('no files inside')
            return n[-1][:10]
        except Exception as e:err=e;time.sleep(float(os.environ.get('WAIT_S',15))*(i+1))
    raise OSError(f'{k}: {err}')
def run(c,T,CSV,out,grouped):
    day="left(%s,10)";num="coalesce(try_cast(%s AS DOUBLE),0)";near="c.st=x.st AND c.k=x.k AND c.k<>'' AND (c.city=x.city OR (c.zip<>'' AND left(c.zip,3)=left(x.zip,3)) OR c.city=x.mcity OR (c.zip<>'' AND left(c.zip,3)=left(x.mzip,3)))"
    asof={}
    try:
        asof['osha']=get('insp',T);get('viol',T);get('inj',T);src=lambda k:CSV%f'{T}/{k}/*.csv'
        # scope D means the inspector never carried out an inspection
        c.execute(f"""CREATE TABLE oi AS SELECT DISTINCT ON (nr) * FROM (SELECT ACTIVITY_NR nr,key(regexp_replace(ESTAB_NAME,'^[A-Z]{{2}}[0-9]+ - ','')) k,coalesce(nullif(SITE_STATE,''),MAIL_STATE) st,lower(SITE_CITY) city,SITE_ZIP zip,CASE WHEN MAIL_STATE=SITE_STATE OR SITE_STATE IS NULL THEN lower(MAIL_CITY) END mcity,CASE WHEN MAIL_STATE=SITE_STATE OR SITE_STATE IS NULL THEN MAIL_ZIP END mzip,{day%'OPEN_DATE'} d FROM {src('insp')} WHERE coalesce(INSP_SCOPE,'')<>'D' AND try_cast(left(OPEN_DATE,4) AS INT)>=year(current_date)-10)""")
        c.execute(f"CREATE TABLE oh AS SELECT DISTINCT c.id,x.nr,x.d,x.city FROM co c JOIN oi x ON {near}")
        c.execute(f"""CREATE TABLE ov AS SELECT ACTIVITY_NR nr,count(*) n,count(*) FILTER (VIOL_TYPE IN ('S','W','R')) s,count(*) FILTER (VIOL_TYPE IN ('W','R')) w,sum({num%'CURRENT_PENALTY'}) pen FROM {src('viol')} WHERE coalesce(DELETE_FLAG,'')='' AND ACTIVITY_NR IN (SELECT nr FROM oh) GROUP BY 1""")
        c.execute(f"CREATE TABLE oj AS SELECT REL_INSP_NR nr,count(*) FILTER (try_cast(DEGREE_OF_INJ AS DOUBLE)=1) dead FROM {src('inj')} GROUP BY 1")
        J="FROM oh h LEFT JOIN ov v ON v.nr=h.nr LEFT JOIN oj j ON j.nr=h.nr"
        rows={r['id']:r['a'] for r in grouped(f"SELECT h.id,h.nr,h.d,h.city,coalesce(v.n,0),coalesce(v.s,0),coalesce(v.w,0),coalesce(v.pen,0)::BIGINT,coalesce(j.dead,0) {J} ORDER BY h.id,h.d DESC",10)}
        tot=c.execute(f"SELECT h.id,count(*),sum(coalesce(v.n,0))::INT,sum(coalesce(v.s,0))::INT,sum(coalesce(v.w,0))::INT,sum(coalesce(v.pen,0))::BIGINT,sum(coalesce(j.dead,0))::INT {J} GROUP BY 1").fetchall()
        out('osha',[{'id':r[0],'a':[list(r[1:]),rows[r[0]]]} for r in tot])
    except Exception as e:print('SKIPPED OSHA',str(e)[:400]);asof['osha']='';out('osha',[])
    try:
        asof['wage']=get('wage',T)
        c.execute(f"""CREATE TABLE wg AS SELECT DISTINCT ON (nr,k) * FROM (SELECT CASE_ID nr,unnest([key(LEGAL_NAME),key(TRADE_NM)]) k,ST_CD st,lower(CTY_NM) city,ZIP_CD zip,NULL mcity,NULL mzip,{day%'FINDINGS_START_DATE'} a,{day%'FINDINGS_END_DATE'} b,{num%'CASE_VIOLTN_CNT'} n,{num%'BW_ATP_AMT'} bw,{num%'EE_ATP_CNT'} ee,{num%'CMP_ASSD'} fine FROM {CSV%f'{T}/wage/*.csv'}) WHERE n>0""")
        out('wage',grouped(f"SELECT DISTINCT c.id,x.nr,x.a,x.b,x.n::INT,x.bw::BIGINT,x.ee::INT,x.fine::BIGINT FROM co c JOIN wg x ON {near} ORDER BY c.id,x.b DESC",6))
    except Exception as e:print('SKIPPED WAGE',str(e)[:400]);asof['wage']='';out('wage',[])
    json.dump(asof,open(T+'/labor.json','w'))
