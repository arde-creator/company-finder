import sys,json,io,zipfile,re;sys.argv=['x','/tmp/q'];sys.path.insert(0,'scripts');import public as P
T=lambda *a:print('T',*a)
def F(c):return json.loads(P.get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json'))['facts']
f=F(1035983)['us-gaap']
for t in P.REV[:3]:T(t,[(x['start'],x['end'],x['val'],x['filed'],x['form']) for x in f.get(t,{}).get('units',{}).get('USD',[]) if x['end']>='2025-09-01'])
f=F(946673)['us-gaap']
for t in ['NetIncomeLoss','ProfitLoss']:T(t,[(x['start'],x['end'],x['val'],x['filed'],x['form']) for x in f.get(t,{}).get('units',{}).get('USD',[]) if x['end']>='2025-06-01'])
T([(k,max(x['end'] for x in v['units'].get('USD',[{'end':''}]))) for k,v in f.items() if 'evenue' in k or 'InterestAndDividendIncome' in k])
f=F(1533743)['us-gaap'];T([(x['start'],x['end'],x['val'],x['filed']) for x in f['OperatingIncomeLoss']['units']['USD'] if x['end']>='2025-01-01'])
f=F(1541157);T([(x['end'],x['val']) for x in f['dei'].get('EntityPublicFloat',{}).get('units',{}).get('USD',[])][-3:],[(x['end'],x['val']) for x in f['dei']['EntityCommonStockSharesOutstanding']['units']['shares']][-3:])
f=F(313838);T({k:len(v) for k,v in f.items()},{k:max(x['end'] for u in v['units'].values() for x in u) for k,v in f.get('ifrs-full',{}).items() if 'evenue' in k})
f=F(1403161);T({k:[(x['end'],x['val']) for u in v['units'].values() for x in u][-2:] for k,v in f['dei'].items()},[(x['start'],x['end'],x['val']) for x in f['us-gaap'].get('WeightedAverageNumberOfSharesOutstandingBasic',{}).get('units',{}).get('shares',[])][-2:])
z=zipfile.ZipFile(io.BytesIO(P.get('https://www.sec.gov/files/data/fails-deliver-data/cnsfails202611b.zip')));t=z.read(z.namelist()[0]).decode('latin1').split('\n');T([l for l in t if '|AKTX|' in l or '|V|' in l][:4],[l for l in t if re.search('ADR|ADS|DEPOS',l)][:12])
