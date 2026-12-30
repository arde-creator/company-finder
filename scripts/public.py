"""Every company listed on a U.S. market, from the SEC's free bulk files. Usage: public.py OUT_DIR
Revenue, earnings, debt and cash come from the companies' own filings. Share prices come from the SEC's
fails-to-deliver files, so they run a few weeks behind. Nothing is guessed: a figure that can't be checked is left out."""
import sys,os,re,io,json,time,zipfile,zlib,base64,datetime as dt,statistics as ST,urllib.request,multiprocessing as MP
try:from orjson import loads
except ImportError:from json import loads
OUT=sys.argv[1];ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));TMP=os.environ.get('PUB_TMP',OUT+'.src');os.makedirs(TMP,exist_ok=True);os.makedirs(OUT,exist_ok=True)
SEC=os.environ.get('SEC','https://www.sec.gov');TODAY=dt.date.fromisoformat(os.environ.get('NOW','')[:10] or dt.date.today().isoformat())
# the SEC asks automated tools to say who they are, so this uses the contact address shown on the site
UA={'User-Agent':'BuyWorthy company finder '+re.search(r'mailto:([^"?]+)',open(ROOT+'/site/index.html').read()).group(1)}
def get(u,f=None,tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=300) as r:
                if not f:return r.read()
                with open(f,'wb') as o:
                    while b:=r.read(1<<22):o.write(b)
                return f
        except Exception as e:err=e;time.sleep(float(os.environ.get('WAIT_S',15))*(i+1))
    if tries<5:raise OSError(str(err))
    raise SystemExit(f'SEC file failed: {u} {err}')
D=lambda s:dt.date.fromisoformat(s)
R=lambda x:None if x is None else float('%.4g'%x)
def series(F,tags,cur,big=()):
    """{(start,end):value}, the first tag in the list winning each period"""
    S={}
    for t in tags:
        L={}
        for x in ((F.get(t) or {}).get('units') or {}).get(cur,[]):
            # proxy statements and quarterly reports sometimes mislabel full-year figures, so a year comes from an annual report
            if x.get('start') and x['form'][:4] in('10-K','10-Q','20-F','40-F','6-K','6-K/','S-1','S-1/','10-1','F-1','F-1/','8-K'):
                k=(x['start'],x['end']);r=(x['form'][:4] in('10-K','20-F','40-F') and (D(x['end'])-D(x['start'])).days>330,x['filed'])
                if k not in L or r>=L[k][0]:L[k]=(r,x['val'])
        for k,v in L.items():
            # a total can't be smaller than one of its parts, so the larger revenue tag wins
            if big and t in big and k in S:S[k]=max(S[k],v[1])
            else:S.setdefault(k,v[1])
    return S
def near(S,s,e,tol=9):
    b=None
    for (a,z),v in S.items():
        q=abs((D(a)-s).days)+abs((D(z)-e).days)
        if abs((D(a)-s).days)<=tol and abs((D(z)-e).days)<=tol and (b is None or q<b[0]):b=(q,v)
    return b and b[1]
def years(S):
    Y={}
    for (a,z),v in S.items():
        if 340<=(D(z)-D(a)).days<=385:Y[z]=(a,v)
    if FYE:
        def off(z):
            d=D(z);return min(abs((d-dt.date(d.year+k,FYE[0],min(FYE[1],28))).days) for k in(-1,0,1))
        K={z:q for z,q in Y.items() if off(z)<=16};Y=K or Y
    return Y
def ttm(S):
    """last twelve months: last full year, plus this year so far, less the same months a year ago"""
    Y=years(S)
    if not Y:return None
    e=max(Y);s,v=Y[e];E=max((z for a,z in S if abs((D(a)-D(e)).days-1)<=9),default=None)
    fy=(v,e,s)
    if E and E>e:
        a=next(a for a,z in S if z==E and abs((D(a)-D(e)).days-1)<=9);p=near(S,D(a)-dt.timedelta(365),D(E)-dt.timedelta(365))
        if p is not None:return {'v':v+S[(a,E)]-p,'e':E,'fy':fy}
    return {'v':v,'e':e,'fy':fy}
def inst(F,tags,cur,at=None,back=6):
    """latest balance for the first tag that has one near the wanted date"""
    for t in tags:
        L=[x for x in ((F.get(t) or {}).get('units') or {}).get(cur,[]) if not x.get('start')]
        if at:L=[x for x in L if -6<=(D(at)-D(x['end'])).days<=back]
        if L:
            x=max(L,key=lambda x:(x['end'],x['filed']));return x['val'],x['end']
    return None
REV=['Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','RevenueFromContractWithCustomerIncludingAssessedTax','RegulatedAndUnregulatedOperatingRevenue','RevenuesNetOfInterestExpense','SalesRevenueNet','RealEstateRevenueNet','HealthCareOrganizationRevenue','OilAndGasRevenue','ElectricUtilityRevenue','GrossInvestmentIncomeOperating','InterestAndDividendIncomeOperating','InterestIncomeOperating','OperatingLeasesIncomeStatementLeaseRevenue']
INT=['InterestExpense','InterestExpenseNonoperating','InterestExpenseDebt','InterestAndDebtExpense','InterestExpenseBorrowings','InterestExpenseOperating']
PRE=['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest','IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments']
# a company that moved under a new parent files under a new number; its older years sit under the old one
PRIOR={2115436:34088}
DA=['DepreciationDepletionAndAmortization','DepreciationAmortizationAndAccretionNet','DepreciationAndAmortization','UtilitiesOperatingExpenseDepreciationAndAmortization','OtherDepreciationAndAmortization','CostDepreciationAmortizationAndDepletion']
FYE=None
def facts(a):
    global FYE
    cik,fin,foreign,price,fy=a;FYE=(int(fy[:2]),int(fy[2:])) if re.fullmatch('(0[1-9]|1[0-2])[0-3][0-9]',fy or '') else None
    try:
        with ZF.open(f'CIK{cik:010d}.json') as f:J=loads(f.read())
    except KeyError:return cik,None
    if cik in PRIOR:
        try:
            with ZF.open(f'CIK{PRIOR[cik]:010d}.json') as f:old=loads(f.read())['facts']
            for g,V in old.items():
                for t,v in V.items():
                    q=J['facts'].setdefault(g,{}).setdefault(t,{'units':{}})['units']
                    for u,L in v['units'].items():q[u]=L+q.get(u,[])
        except KeyError:pass
    try:return cik,work(J.get('facts') or {},fin,foreign,price)
    except Exception as e:return cik,{'err':repr(e)[:200]}
def work(X,fin,foreign,price):
    G=X.get('us-gaap') or {};I=X.get('ifrs-full') or {};DEI=X.get('dei') or {};o={};last=lambda F,T:max((x['end'] for t in T for L in ((F.get(t) or {}).get('units') or {}).values() for x in L),default='');ifrs=last(I,['Revenue','ProfitLoss','Assets'])>last(G,REV+['NetIncomeLoss','ProfitLoss','Assets']);F=I if ifrs else G
    rt=['Revenue','RevenueFromContractsWithCustomers'] if ifrs else REV;units={}
    for t in rt+(['ProfitLoss'] if ifrs else ['NetIncomeLoss','ProfitLoss','Assets']):
        for u,L in ((F.get(t) or {}).get('units') or {}).items():
            if re.fullmatch('[A-Z]{3}',u):units[u]=max(units.get(u,''),max(x['end'] for x in L))
    if not units:return o
    cur=max(units,key=lambda u:(units[u],u=='USD'));o['cur']=cur
    # the tag used most recently leads, so an abandoned one can't freeze the figures
    def lead(tags):
        w={t:max((x['end'] for x in ((F.get(t) or {}).get('units') or {}).get(cur,[]) if x.get('start')),default='') for t in tags};m=max(w.values(),default='')
        return [t for t in tags if w[t] and w[t]==m]+[t for t in tags if w[t] and w[t]!=m]
    s_rev=series(F,lead(rt),cur,() if ifrs else REV[:2])
    if fin and not ifrs:
        a=series(F,['InterestIncomeExpenseNet'],cur);b=series(F,['NoninterestIncome'],cur);both={k:v+b[k] for k,v in a.items() if k in b}
        if any((TODAY-D(k[1])).days<500 for k in both) and years(both):s_rev=both
    s_ni=series(F,lead(['ProfitLossAttributableToOwnersOfParent','ProfitLoss'] if ifrs else ['NetIncomeLoss','ProfitLoss','NetIncomeLossAvailableToCommonStockholdersBasic']),cur)
    s_cf=series(F,['CashFlowsFromUsedInOperatingActivities'] if ifrs else ['NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],cur)
    ops=[(series(F,lead(['ProfitLossFromOperatingActivities'] if ifrs else ['OperatingIncomeLoss']),cur),'op')]
    if not ifrs:
        # no operating profit reported: pre-tax profit with interest added back
        p=series(F,lead(PRE),cur);i=series(F,INT,cur);net=series(F,['InterestIncomeExpenseNonoperatingNet','InterestIncomeExpenseNet'],cur);paid=series(F,['InterestPaidNet','InterestPaid'],cur)
        rec=max((k[1] for k in p),default='');any_i=any(k[1]>=rec[:4] for S in(i,net,paid) for k in S) if rec else False;Q={}
        for k,v in p.items():
            if k in i:Q[k]=v+i[k]
            elif k in net:Q[k]=v-net[k]
            elif k in paid:Q[k]=v+paid[k]
            elif not any_i:Q[k]=v
        ops.append((Q,'pre' if any_i else 'prex'))
    s_da=series(F,['DepreciationAndAmortisationExpense','AdjustmentsForDepreciationAndAmortisationExpense'] if ifrs else lead(DA),cur)
    if not ifrs:
        dep=series(F,['Depreciation'],cur);am=series(F,['AmortizationOfIntangibleAssets'],cur)
        for k,v in dep.items():s_da.setdefault(k,v+am.get(k,0))
    lim=760 if foreign else 500;old=lambda e:(TODAY-D(e)).days>lim
    rev,ni,da=[q if q and not old(q['e']) else None for q in map(ttm,(s_rev,s_ni,s_da))];s_op={}
    if rev and rev['v']>=0:o['rev'],o['end']=R(rev['v']),rev['e']
    if ni:o['ni']=R(ni['v']);o.setdefault('end',ni['e'])
    eb=None
    for S,src in ops:
        op=ttm(S)
        if not op or old(op['e']) or not da or fin:continue
        q=None
        if op['e']==da['e']:q=(op['v']+da['v'],op['e'],rev and rev['e']==op['e'] and rev['v'])
        elif op['fy'][1]==da['fy'][1] and not old(op['fy'][1]):q=(op['fy'][0]+da['fy'][0],op['fy'][1],rev and rev['fy'][1]==op['fy'][1] and rev['fy'][0])
        if q and rev and rev['v'] and abs(q[0])>30*rev['v']:q=None
        # more EBITDA than revenue means investment gains or a tagging slip, not operations
        if q and q[2] and q[0]>=q[2]:o['gain']=1;q=None
        if q and (not eb or q[1]>eb[1]):eb=(*q,src);s_op=S
    if eb:
        o['ebitda'],o['ebe'],o['src']=R(eb[0]),eb[1],eb[3]
        if eb[2] and eb[2]>0 and eb[0]<eb[2]:o['mg']=round(100*eb[0]/eb[2],1)
        if not ifrs:
            # one-time write-downs big enough to distort the year
            w=0
            for t in(['GoodwillImpairmentLoss','GoodwillAndIntangibleAssetImpairment','AssetImpairmentCharges','ImpairmentOfIntangibleAssetsExcludingGoodwill','ImpairmentOfLongLivedAssetsHeldForUse'],['ResearchAndDevelopmentAssetAcquiredOtherThanThroughBusinessCombinationWrittenOff','ResearchAndDevelopmentInProcess']):
                b=0
                for x in t:
                    S=series(F,[x],cur);q=ttm(S)
                    v=q['v'] if q and q['e']==eb[1] else max((v for (a,z),v in S.items() if z==eb[1]),default=0);b=max(b,v)
                w+=b
            if w>1e6 and w>.25*abs(eb[0]):o['imp']=R(w)
    Yr,Yo,Yd,Yn,Yc=map(years,(s_rev,s_op,s_da,s_ni,s_cf));H=[]
    if fin:Yo={}
    for e in sorted(set(Yr)|set(Yn),reverse=True)[:5]:
        H.append([e,R(Yr[e][1]) if e in Yr else None,R(Yo[e][1]+Yd[e][1]) if e in Yo and e in Yd and not fin else None,R(Yn[e][1]) if e in Yn else None,R(Yc[e][1]) if e in Yc else None])
    o['h']=H
    if len(H)>1 and H[0][1] and H[1][1] and H[1][1]>0 and not old(H[0][0]) and 330<(D(H[0][0])-D(H[1][0])).days<400 and H[0][1]/H[1][1]<6:o['gr']=round(100*(H[0][1]/H[1][1]-1),1)
    n=inst(DEI,['EntityNumberOfEmployees'],'pure') or inst(DEI,['EntityNumberOfEmployees'],'employees') or inst(DEI,['EntityNumberOfEmployees'],'Employee')
    if n and not old(n[1]):o['emp']=int(n[0])
    B=inst(F,['Assets'],cur)
    # some filings are tagged in the wrong scale; a result many times everything the company owns is one of those
    top=10*max(B[0] if B else 0,o.get('rev') or 0)
    if top:
        for k in('ni','ebitda'):
            if abs(o.get(k) or 0)>top:o.pop(k);o.pop('mg',None)
        for r in H:
            for i in(2,3,4):
                if r[i] is not None and abs(r[i])>10*top:r[i]=None
    if B and not fin and 0<(o.get('rev') or 0)<.02*B[0] and B[0]>1e9 and (o.get('ni') or 0)>o['rev']:o.pop('rev');o.pop('mg',None);o.pop('gr',None)
    if not B or old(B[1]):return o
    B=B[1];bal=lambda *t,back=6:(inst(F,t,cur,B,back) or [None])[0]
    if ifrs:cash,debt=bal('CashAndCashEquivalents'),bal('Borrowings')
    else:
        cash=bal('CashAndCashEquivalentsAtCarryingValue','CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents','Cash')
        if cash is not None:cash+=bal('ShortTermInvestments','MarketableSecuritiesCurrent','AvailableForSaleSecuritiesDebtSecuritiesCurrent') or 0
        def owed(back):
            a=bal('LongTermDebt','LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities','DebtAndCapitalLeaseObligations','DebtLongtermAndShorttermCombinedAmount',back=back);st=bal('ShortTermBorrowings','CommercialPaper',back=back) or 0
            nc=bal('LongTermDebtNoncurrent','LongTermDebtAndCapitalLeaseObligations','SeniorLongTermNotes','ConvertibleLongTermNotesPayable','ConvertibleDebtNoncurrent','LongTermNotesPayable','LongTermLineOfCredit','LongTermNotesAndLoans',back=back);c=bal('DebtCurrent',back=back);cu=bal('LongTermDebtCurrent','LongTermDebtAndCapitalLeaseObligationsCurrent','NotesPayableCurrent','ConvertibleNotesPayableCurrent',back=back)
            if a is None and nc is None and c is None and cu is None and not st:return None
            parts=(nc or 0)+(c if c is not None else (cu or 0)+st);return max(a+st if a is not None else 0,parts)
        debt=owed(6)
        if debt is None:debt=owed(380)
    fl=inst(DEI,['EntityPublicFloat'],'USD')
    if fl and fl[0]>0 and not old(fl[1]):o['flt'],o['fld']=R(fl[0]),fl[1]
    o['bal']=B;o['cash']=R(cash);o['debt']=R(debt)
    canada=foreign=='40-F'
    if foreign and not canada:return o
    o['_v']=[bal('MinorityInterest') or 0,bal('PreferredStockValue') or 0,(lambda i:i['v'] if i and not old(i['e']) else 0)(ttm(series(F,INT+['InterestPaidNet'],cur)))] if not ifrs else [0,0,0]
    if not price:return o
    L=[];w=[(x['end'],x['filed'],x['val']) for x in ((G.get('WeightedAverageNumberOfSharesOutstandingBasic') or {}).get('units') or {}).get('shares',[])]
    for q in(inst(DEI,['EntityCommonStockSharesOutstanding'],'shares'),inst(G,['CommonStockSharesOutstanding'],'shares'),(max(w)[2],max(w)[0]) if w else None):
        if q and q[0]>0 and (TODAY-D(q[1])).days<=(500 if canada else 215):L.append(q)
    fl=inst(DEI,['EntityPublicFloat'],'USD');o['_f']=[fl[0],fl[1]] if fl and fl[0]>0 else None
    if not L:o['_ns']=1;return o
    # if the count and the year's average agree, the count is sound
    ok=bool(w) and .5<=L[0][0]/max(1,max(w)[2])<=2
    return value(o,L[0][0]*price[0],price,L[0],fin,cur,ok)
def value(o,mc,price,sh,fin,cur,ok=False):
    pr,pd,hop=price;fl=o.get('_f');rev=o.get('rev') or 0
    if hop and hop>=sh[1]:o['split']=1;return o
    if rev>1e8 and cur=='USD' and mc>150*rev:o['odd']=1;o['dbg']=[mc,fl,rev,sh,pr,'150'];return o
    if fl:
        r=mc/fl[0];age=(TODAY-D(fl[1])).days
        good=age>1100 or (.05<=r<=40 if age>500 else .3<=r<=15)
        # founders can hold nearly everything, and some floats are typed in thousands or millions
        if not good and ok and (15<r<=40 or (rev>0 and mc<40*rev and any(.3<=r/k<=15 for k in(1e3,1e6,1e-3)))):good=True
        if not good:o['odd']=1;o['dbg']=[mc,fl,rev,sh,pr,ok];return o
    o.update(mc=R(mc),pr=pr,pd=pd,sh=sh[0],sd=sh[1])
    if fin or cur!='USD' or 'bal' not in o or o.get('cash') is None:return o
    mi,pref,i=o['_v'];debt=o.get('debt')
    if debt is None:
        if i>.01*mc:o['nodebt']=2;return o
        o['nodebt']=1
    ev=mc+(debt or 0)-o['cash']+mi+pref;o['ev']=R(ev)
    if ev>0 and (o.get('ebitda') or 0)>0:
        if ev/o['ebitda']<150:o['x']=round(ev/o['ebitda'],1)
        else:o['hi']=1
    return o
def cover(url,own=0):
    """share counts by class from a report's cover page: [(ticker or '', shares)]"""
    h=get(url,tries=2).decode('utf8','replace');rows=[[re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',x)).replace('&#160;',' ').strip() for x in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>',r,re.S)] for r in re.findall(r'<tr[^>]*>(.*?)</tr>',h,re.S)]
    # a cover is split into sections; each has its own ticker, count and (in joint reports) company number
    S=[{'n':[],'t':'','c':0}]
    for r in rows:
        if not r:continue
        k=r[0].lower();v=[x for x in r[1:] if x]
        if '[member]' in k or (not v and 'line items' not in k and 'definition' not in k):S.append({'n':[],'t':'','c':0})
        elif k.startswith('trading symbol') and v:S[-1]['t']=S[-1]['t'] or v[0].upper()
        elif k.startswith('entity central index key') and v and v[0].isdigit():S[-1]['c']=int(v[0])
        elif re.match(r'entity common (stock,? )?shares,? outstanding',k):S[-1]['n']+=[int(x.replace(',','')) for x in v if re.fullmatch(r'[\d,]+',x)]
    joint=len({x['c'] for x in S if x['c']})>1
    N=[[x['t'],n] for x in S for n in x['n'] if n and x['c'] in((own,) if joint else (0,own))]
    return N
def init(p):
    global ZF;ZF=zipfile.ZipFile(p)
def pack(t):
    z=zlib.compressobj(9,zlib.DEFLATED,-15);return 'export default"'+base64.b64encode(z.compress(t.encode())+z.flush()).decode()+'"'
# small-company industry code to SEC industry code
PEER={'11':'0[1-9]','211':'13[12]','212':'1[024]','213':'138','2211':'49[139]','2212':'492','2213':'49[45]','221':'49[1-6]','236':'15','237':'16','238':'17','23':'1[567]','311':'20[0-79]','312':'208|21','313':'22','314':'22','315':'23','316':'31','31':'2[0-3]|31','321':'24','322':'26','323':'27[5-9]','324':'29','325':'28','326':'30','327':'32','331':'33','332':'34','333':'35[0-689]','334':'357|36[67]|38[0-37]','335':'36[0-59]','336':'37','337':'25','3391':'384','339':'39|384','33':'3[3-9]','32':'2[4-9]|3[02]','423':'50','424':'51','42':'5[01]','441':'55','444':'52','445':'54','446':'591','456':'591','448':'56','458':'56','44':'5[2-9]','45':'5[2-9]','484':'42','481':'45','483':'44','488':'47','48':'4[0-7]','49':'4[0-7]','5132':'7372','5112':'7372','512':'78','517':'48[1-29]','515':'48[34]','516':'48[34]','518':'737','51':'27[1-4]|48|737|78','531':'65|6798','532':'735|751','53':'65|735|751','5413':'871','5415':'737','5416':'874','5417':'873','5418':'731','541':'87|73[17]','5613':'736','5617':'734','5616':'738','561':'73[2468]','562':'495','56':'73[2468]|495','61':'82','621':'80[01789]','622':'806','623':'805','62':'80|83','71':'79','721':'70','722':'58','72':'70|58','8111':'75','811':'75|76','812':'72','81':'7[256]'}
NOTE={'1.01':'Signed a major agreement','1.02':'Ended a major agreement','1.03':'Bankruptcy or receivership','2.01':'Completed a purchase or sale','2.05':'Costs of closing or cutting operations','2.06':'Wrote down assets','3.01':'Warned about its stock listing','4.01':'Changed auditors','4.02':'Said past financials can’t be relied on','5.01':'Change of control','2.02':'Results','5.02':'Change in directors or top managers','5.07':'Shareholder vote'}
US=set('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR GU VI'.split())
def nice(s):
    s=re.sub(r'\s*/[A-Z]{2,4}/?$','',s)
    return re.sub(r'\b(Llc|Lp|Plc|Usa|Us|Nv|Sa|Ag|Ii|Iii|Iv)\b',lambda m:m[0].upper(),s.title().replace("'S","'s")) if s==s.upper() else s
def main():
    J=json.loads(get(SEC+'/files/company_tickers_exchange.json'));fi={k:i for i,k in enumerate(J['fields'])};C={}
    for r in J['data']:C.setdefault(r[fi['cik']],{'n':r[fi['name']],'t':[],'x':r[fi['exchange']] or ''})['t'].append(r[fi['ticker']])
    h=get(SEC+'/data-research/sec-markets-data/fails-deliver-data').decode('utf8','replace');P={};AD=set()
    for u in list(dict.fromkeys(re.findall(r'href="([^"]*cnsfails[^"]*\.zip)"',h)))[:14]:
        z=zipfile.ZipFile(io.BytesIO(get(u if u.startswith('http') else SEC+u)))
        for l in z.read(z.namelist()[0]).decode('latin1').split('\n'):
            p=l.split('|')
            if len(p)>5 and p[0].isdigit():
                try:v=float(p[5])
                except ValueError:continue
                k=re.sub('[^A-Z]','',p[2])
                if v>0:P.setdefault(k,{})[p[0]]=v
                # depositary shares stand for several ordinary shares, so price times shares would be wrong
                if re.search(r'\b(ADR|ADS|ADRS|AMER DEP|AMERICAN DEP|SPONS|SPON|DEPOSITARY)\b|\(ADS|\bSHS ADS',p[4].upper()):AD.add(k)
    def price(t):
        q=sorted(P.get(re.sub('[^A-Z]','',t),{}).items())
        if not q or re.sub('[^A-Z]','',t) in AD:return None
        d=lambda s:f'{s[:4]}-{s[4:6]}-{s[6:8]}';hop=None
        for (a,x),(b,y) in zip(q,q[1:]):
            if y/x>2.2 or y/x<.45:hop=d(b)
        return (q[-1][1],d(q[-1][0]),hop) if (TODAY-D(d(q[-1][0]))).days<=80 else None
    print('LISTED',len(C),'priced symbols',len(P))
    z=zipfile.ZipFile(get(SEC+'/Archives/edgar/daily-index/bulkdata/submissions.zip',TMP+'/s.zip'));jobs=[]
    for cik in list(C):
        try:s=loads(z.read(f'CIK{cik:010d}.json'))
        except KeyError:del C[cik];continue
        c=C[cik];f=s['filings']['recent'];n=len(f['form']);K={}
        c['sic']=s.get('sic') or '';c['sd']=s.get('sicDescription') or '';b=(s.get('addresses') or {}).get('business') or {};c['city']=(b.get('city') or '').strip(' ,').title();c['st']=b.get('stateOrCountry') or '';c['pl']=b.get('stateOrCountryDescription') or '';c['ph']=s.get('phone') or '';c['web']=s.get('website') or '';c['inc']=s.get('stateOfIncorporationDescription') or '';c['f']=[];c['fl']=[]
        seen={'10-Q':0,'8-K':0,'6-K':0,'DEF 14A':0}
        for i in range(n):
            t,d=f['form'][i],f['filingDate'][i];K[t]=max(K.get(t,''),d);link=[t,d,f['accessionNumber'][i].replace('-',''),f['primaryDocument'][i]]
            it=[x for x in (f['items'][i] or '').split(',') if x in NOTE] if t=='8-K' else []
            if t=='8-K' and (TODAY-D(d)).days<=365:
                for x in it:
                    if x in('1.03','3.01','4.02','5.01','2.01'):c['fl'].append([x,d,link[2],link[3]])
            if t in('10-K','20-F','40-F','10-KT') and sum(q[0]==t for q in c['f'])<3:c['f'].append(link+[''])
            elif t in seen and seen[t]<{'10-Q':1,'8-K':4,'6-K':2,'DEF 14A':1}[t]:seen[t]+=1;c['f'].append(link+['. '.join(NOTE[x] for x in it[:2])])
        c['fl']=c['fl'][:8]
        # funds and trusts that file no company reports are left out
        rep=max((K.get(t,'') for t in('10-K','10-Q','20-F','40-F','10-KT','10-Q/A','10-K/A','6-K')),default='')
        if not rep or (TODAY-D(rep)).days>550 or re.search(r'\b(ETF|ETN|ETP)\b',c['n']) or (c['sic']=='6221' and re.search(r'\b(Trust|Fund)\b',c['n'],re.I)):del C[cik];continue
        c['for']=('40-F' if K.get('40-F','')>K.get('20-F','') else '20-F') if max(K.get('20-F',''),K.get('40-F',''))>max(K.get('10-K',''),K.get('10-Q','')) else ''
        sic=int(c['sic'] or 0);c['fin']=6000<=sic<=6499 or sic in(6770,6189,6221);c['p']=price(c['t'][0]);jobs.append((cik,c['fin'],c['for'],c['p'],s.get('fiscalYearEnd')))
    z.close();os.remove(TMP+'/s.zip');print('REPORTING',len(C))
    p=get(SEC+'/Archives/edgar/daily-index/xbrl/companyfacts.zip',TMP+'/f.zip');bad=0
    with MP.Pool(os.cpu_count() or 2,init,(p,)) as pool:
        for cik,o in pool.imap_unordered(facts,jobs,chunksize=8):
            if o and o.get('err'):bad+=1;print('ERR',cik,o['err']) if bad<6 else None;o=None
            C[cik]['o']=o or {}
    os.remove(p)
    # several share classes: the counts are only on the report's cover page
    need=[(k,c,q) for k,c in C.items() if c['o'].get('_ns') and c['p'] for q in [next((x for x in sorted(c['f'],key=lambda x:x[1],reverse=True) if x[0] in('10-Q','10-K')),None)] if q]
    def look(a):
        k,c,q=a;time.sleep(.35)
        try:return k,c,q,cover(f'{SEC}/Archives/edgar/data/{k}/{q[2]}/R1.htm',k)
        except Exception as e:return k,c,q,None
    import concurrent.futures as CF;got=0
    with CF.ThreadPoolExecutor(4) as ex:
        for k,c,q,r in ex.map(look,need):
            if not r:continue
            mc=0;top=0
            for t,n in r:
                x=price(t.replace('.','-').replace(' ','-')) if t else c['p']
                # one Berkshire A share converts into 1,500 B shares
                if k==1067983 and n<5e6:x=(1500*c['p'][0],)
                if not x:mc=0;break
                mc+=n*x[0];top+=n
            if not mc:continue
            c['o']['cls']=len(r);value(c['o'],mc,c['p'],(top,q[1]),c['fin'],c['o'].get('cur','USD'),True);got+=c['o'].get('mc') is not None
    for k,c,q in need:
        if c['o'].get('mc') is None and (c['o'].get('rev') or 0)>1e9:
            try:
                h=get(f'{SEC}/Archives/edgar/data/{k}/{q[2]}/R1.htm',tries=2).decode('utf8','replace');print('RAW',c['t'][0],cover(f'{SEC}/Archives/edgar/data/{k}/{q[2]}/R1.htm',k),[re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',x))[:170] for x in re.findall(r'<tr[^>]*>(.*?)</tr>',h,re.S) if re.search('Shares Outstanding|Trading|Member|Central Index',x)][:9])
            except Exception as e:print('RAW',c['t'][0],e)
    print('COVERS',len(need),'filled',got)
    # a shell exists to buy another company and has no business of its own yet
    for c in C.values():
        o=c['o'];small=(o.get('rev') or 0)<1e6;c['shell']=small and (c['sic']=='6770' or bool(re.search(r'\bAcquisitions? (Corp|Co|Company|Inc|Ltd|Limited|Holdings|[IVX]+)\b',c['n'],re.I)) and not c['for'])
        why=lambda *a:next((k for q,k in a if q),'N');none=not o.get('cur') or not (o.get('h') or o.get('ni') is not None)
        bio=c['sic'] in('2833','2834','2835','2836','8731')
        w=['']*4
        if o.get('rev') is None:w[0]=why((c['shell'],'S'),(none and c['for'],'F'),(none,'N'),(bio,'D'),(c['for'],'F'),(True,'T'))
        if o.get('ebitda') is None:w[1]=why((c['shell'],'S'),(c['fin'],'B'),(none and not c['for'],'N'),(o.get('gain'),'G'),(c['for'],'F'),(True,'T'))
        if o.get('mc') is None:w[2]=why((c['for']=='20-F','A'),(o.get('split'),'J'),(o.get('odd'),'O'),(not c['p'],'P'),(True,'C'))
        if o.get('x') is None:w[3]=why((c['shell'],'S'),(c['fin'],'B'),(o.get('ebitda') is not None and o['ebitda']<=0,'L'),(o.get('hi'),'H'),(o.get('ebitda') is None,w[1]),(o.get('mc') is None,w[2]),((o.get('ev') or 1)<=0,'K'),(True,'E'))
        c['w']=''.join(x or '-' for x in w)
        for k in('_v','_f','_ns','gain','hi'):o.pop(k,None)
    cl=lambda x:'' if x is None else re.sub(r'[|\n\r\t]+',' ',str(x)).strip()
    num=lambda x:'' if x is None else '%g'%(float('%.4g'%(x/1e6)))
    N=os.environ.get('PUB_SHARDS');SH=int(N or 60);B=[[] for _ in range(SH)];rows=[];S={}
    for cik,c in sorted(C.items(),key=lambda q:-(q[1]['o'].get('mc') or 0)):
        o=c['o'];S[c['sic']]=c['sd']
        rows.append('|'.join(map(cl,[cik,c['t'][0],c['n'],c['x'],c['sic'],c['st'] if c['st'] in US else '',c['city'],o.get('cur',''),o.get('end',''),num(o.get('rev')),num(o.get('ebitda')),o.get('mg',''),num(o.get('ni')),num(o.get('mc')),num(o.get('ev')),o.get('x',''),o.get('gr',''),o.get('emp',''),'' if c['st'] in US else c['pl'],c['w'],'S' if c['shell'] else ''])))
        B[cik%SH].append(str(cik)+'\t'+json.dumps({'t':c['t'][:6],'pl':c['pl'],'ph':c['ph'],'web':c['web'],'inc':c['inc'],'fin':int(c['fin']),'for':c['for'],'f':c['f'],'fl':c['fl'],**{k:v for k,v in o.items() if k not in('cur','rev','ebitda','mg','ni','mc','ev','x','gr','emp') and v is not None}},separators=(',',':'),ensure_ascii=False))
    n=lambda k:sum(1 for c in C.values() if c['o'].get(k) is not None);stat={'n':len(C),'shell':sum(c['shell'] for c in C.values()),'rev':n('rev'),'ebitda':n('ebitda'),'mc':n('mc'),'ev':n('ev'),'x':n('x')}
    print('PUBLIC',stat,'errors',bad)
    if os.environ.get('SEC') is None and (len(C)<4000 or stat['rev']<2500 or stat['mc']<2000 or bad>200):raise SystemExit('Too few public companies came through. The old data stays.')
    # what public companies in each small-company industry look like
    Q={}
    for k,rx in PEER.items():
        L=[(cik,c['o']) for cik,c in C.items() if re.match(rx,c['sic']) and not c['fin'] and not c['o'].get('imp') and c['o'].get('x') and c['o'].get('rev',0)>5e6]
        if len(L)<5:continue
        xs=sorted(o['x'] for _,o in L);m=[o['mg'] for _,o in L if o.get('mg') is not None];g=[o['gr'] for _,o in L if o.get('gr') is not None];L.sort(key=lambda q:q[1]['rev'])
        Q[k]=[len(L),round(ST.median(xs),1),round(xs[len(xs)//4],1),round(xs[len(xs)*3//4],1),round(ST.median(m),1) if m else None,round(ST.median(g),1) if g else None,[[C[i]['t'][0],nice(cl(C[i]['n'])),num(o['rev']),o['x']] for i,o in L[:5]]]
    pd=max((c['o'].get('pd','') for c in C.values()),default='');meta={**stat,'built':TODAY.isoformat(),'price':pd,'filed':max((q[1] for c in C.values() for q in c['f']),default='')}
    open(OUT+'/list.js','w').write(pack('\n'.join(rows)))
    for i,b in enumerate(B):open(f'{OUT}/{i}.js','w').write(pack('\n'.join(b)))
    open(OUT+'/index.js','w').write(f'export const PUB={json.dumps(meta)};\nexport const SHARDS={SH};\nexport const SIC={json.dumps(S,ensure_ascii=False)};\nexport const PEERS={json.dumps(Q,ensure_ascii=False)};\nexport const NOTE={json.dumps(NOTE,ensure_ascii=False)};\n')
    print('PEERS',{k:v[:6] for k,v in Q.items()})
if __name__=='__main__':main()
