import sys,json,re,time;sys.argv=['x','/tmp/q'];sys.path.insert(0,'scripts');import public as P
T=lambda *a:print('T',*a)
J=json.loads(P.get('https://www.sec.gov/files/company_tickers_exchange.json'));C={}
for r in J['data']:C.setdefault(r[2],(r[0],r[1]))
RX=re.compile(r'^(Revenue|SalesRevenue|.*Revenues?$|OperatingIncomeLoss|OperatingExpenses|CostsAndExpenses|IncomeLoss.*BeforeIncomeTax|IncomeTaxExpenseBenefit$|InterestExpense|InterestAndDebt|InterestIncomeExpense|Depre|.*Depreciation|Amortization|.*AmortizationOf|CostOfGoodsAndServicesSoldD|WeightedAverageNumberOfSh|WeightedAverageNumberOfDil|CommonStockSharesOut|NetIncomeLoss$|ProfitLoss$|Goodwill.*Impair|AssetImpair|InterestAndDividendIncomeOp|NoninterestIncome$)')
for t in 'XOM JNJ GE DE TJX KLAC CRWD NKE SHW WELL PSA VICI V BRK-B C NEE PLD FISV GILD CARR APA XEL AMH AGNC SYF PSX DHI'.split():
    try:
        c,n=C[t];F=json.loads(P.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json'))['facts'];G=F.get('us-gaap',{});out=[]
        for k,v in G.items():
            if not RX.match(k):continue
            for u,L in v['units'].items():
                L=[x for x in L if x['end']>='2025-09-01' and x['form'][:4] in('10-K','10-Q') and x.get('start') and (P.D(x['end'])-P.D(x['start'])).days>150]
                if L:
                    y=max(L,key=lambda x:(x['end'],x['filed']));out.append(f"{k}={y['val']/1e6:.0f}@{y['start'][2:]}..{y['end'][2:]}")
        T(t,c,n,{k:len(v) for k,v in F.items()},'; '.join(out)[:3300]);T('  dei',{k:[(x['end'],x['val']) for L in v['units'].values() for x in L][-1:] for k,v in F.get('dei',{}).items()})
    except Exception as e:T(t,C.get(t),'ERR',repr(e)[:200])
    time.sleep(.15)
s=json.loads(P.get('https://data.sec.gov/submissions/CIK%010d.json'%C['XOM'][0]));T('XOM',s['name'],s.get('formerNames'),[(a,b) for a,b in zip(s['filings']['recent']['form'],s['filings']['recent']['filingDate'])][:12])
