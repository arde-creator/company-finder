import zlib,base64,json,glob,collections as K
un=lambda f:zlib.decompress(base64.b64decode(open(f).read()[15:-1]),-15).decode()
L=[l.split('|') for l in un('/tmp/pub/list.js').split('\n')]
d={l.split('\t')[0]:json.loads(l.split('\t')[1]) for f in glob.glob('/tmp/pub/[0-9]*.js') for l in un(f).split('\n') if l}
T=lambda *a:print('T',*a)
R,E,V,X=[K.Counter() for _ in range(4)];ex=K.defaultdict(list)
def add(C,n,k,r):
    C[k]+=1
    if len(ex[n+k])<7:ex[n+k].append(r[1])
for r in L:
    o=d[r[0]];h=o.get('h') or [];bank=o['fin'];f=o['for'];spac=r[4]=='6770'
    grp='foreign' if f else 'blank-check shell' if spac else 'bank/insurer/fund' if bank else None
    if not r[9]:
        add(R,'R ',grp or ('no figures in SEC data at all' if not r[7] or (not h and not r[12]) else 'drug/biotech, no sales tagged' if r[4] in('2834','2835','2836','8731') else 'other, results but no revenue tag'),r)
    if not r[10]:
        add(E,'E ',grp or ('no figures at all' if not r[7] or (not h and not r[12]) else 'drug/biotech' if r[4] in('2834','2835','2836','8731') else 'real estate trust' if r[4]=='6798' else 'other: operating profit or depreciation not tagged/mismatched'),r)
    if not r[13]:
        add(V,'V ','foreign' if f else 'recent split/price jump' if o.get('split') else 'failed sanity check' if o.get('odd') else 'OTC, no price or shares' if r[3]=='OTC' else 'listed, no price or share count',r)
    if not r[15]:
        add(X,'X ','loss (EBITDA zero or below)' if r[10] and float(r[10])<=0 else 'bank etc' if bank else 'no EBITDA' if not r[10] else 'no market value' if not r[13] else 'no EV' if not r[14] else 'EV below zero' if float(r[14])<=0 else 'over 150x',r)
T('total',len(L),'rev blank',sum(R.values()),'ebitda blank',sum(E.values()),'mv blank',sum(V.values()),'x blank',sum(X.values()))
for n,C in(('R ',R),('E ',E),('V ',V),('X ',X)):
    for k,v in C.most_common():T(n,k,v,ex[n+k])
q=[r for r in L if r[13] and float(r[13])>1e4 and not d[r[0]]['for']]
T('large >$10B US-filers',len(q),'no rev',[r[1] for r in q if not r[9]][:40],'no ebitda nonbank',len([r for r in q if not r[10] and not d[r[0]]['fin']]),[r[1] for r in q if not r[10] and not d[r[0]]['fin']][:50])
