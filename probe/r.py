import zlib,base64,json,glob,collections as K,os
un=lambda f:zlib.decompress(base64.b64decode(open(f).read()[15:-1]),-15).decode()
L=[l.split('|') for l in un('/tmp/pub/list.js').split('\n')];T=lambda *a:print('T',*a)
d={l.split('\t')[0]:json.loads(l.split('\t')[1]) for f in glob.glob('/tmp/pub/[0-9]*.js') for l in un(f).split('\n') if l}
W='AAPL XOM JNJ GE DE TJX KLAC CRWD NKE SHW WELL PSA VICI V BRK-B C NEE PLD FISV GILD CARR APA XEL AMH AGNC SYF PSX DHI ARCC BANR JPM HAFC FIX EME ONTO UI TTMI RY SHOP ENB CNQ AKTX F TT TSLA PANW GOOGL META UPS'.split()
B={r[1]:r for r in L}
for t in W:
    if t in B:T('|'.join(B[t]),{k:d[B[t][0]].get(k) for k in('src','imp','ebe','cls','debt','nodebt') if d[B[t][0]].get(k) is not None})
T('KNOWN',[(r[1],r[13],r[15]) for r in L if r[1] in ('DUK','AEP','EXC','FE','SRE','SO','EME','FIX','LMB','TTMI','ONTO','GOOGL','UI','DTE','CNP')])
for i,n in enumerate(['rev','ebitda','mc','x']):T(n,K.Counter(r[19][i] for r in L).most_common())
big=[r for r in L if r[13] and float(r[13])>1e4]
for i,n in enumerate(['rev','ebitda']):T('BIG',n,[(r[1],r[19][i]) for r in big if r[19][i] in 'NT'][:60])
T('noMC big rev',[(r[1],r[19][2]) for r in sorted([r for r in L if not r[13] and r[9] and r[7]=='USD' and r[19][2]!='A'],key=lambda r:-float(r[9]))][:50])
T('YTD only',[ (r[1],r[0]) for r in L if r[13] and float(r[13])>3e3 and r[19][1]=='N'][:40])
T('shell',[r[2] for r in L if r[20]][::25],[r[2] for r in L if r[20] and r[4]!='6770'][:30]);T('6770 not shell',[(r[2],r[9]) for r in L if r[4]=='6770' and not r[20]][:12])
T('neg margins odd',[(r[1],r[9],r[10]) for r in L if r[10] and r[9] and float(r[10])>.95*float(r[9]) and float(r[9])>50][:25])
T('imp',sum('imp' in v for v in d.values()),'src',K.Counter(v.get('src') for v in d.values()))
for f in ['list','index',str(798354%60),str(1403161%60),str(1067983%60)]:
    t=open(f'/tmp/pub/{f}.js').read()
    for i in range(0,len(t),6000):print('F',f,base64.b64encode(t[i:i+6000].encode()).decode())
for r in sorted([r for r in L if r[19][2]=='O'],key=lambda r:-float(r[9] or 0))[:40]:T('ODD',r[1],d[r[0]].get('dbg'))
for r in L:
    if d[r[0]].get('cls',0)>1 and r[13] and float(r[13])>2e4:T('CLS',r[1],r[13],d[r[0]]['cls'],d[r[0]]['sh'],d[r[0]]['pr'])
