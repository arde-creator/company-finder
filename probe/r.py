import zlib,base64,json,re,glob,random
un=lambda f:zlib.decompress(base64.b64decode(open(f).read()[15:-1]),-15).decode()
L=[l.split('|') for l in un('/tmp/pub/list.js').split('\n')];T=lambda *a:print('T',*a)
import os;T('bytes',sum(os.path.getsize(f) for f in glob.glob('/tmp/pub/*')),os.path.getsize('/tmp/pub/list.js'))
W='AAPL GOOGL BRK-B JPM EME FIX LMB IESC WM TSLA TSM SONY SHOP META V COST NVDA GEV KKR O BANR MNSB STLN SHBI HAFC OPK PCSA AKTX AZN PLD WMT UPS CTAS ROL SCI'.split()
for r in L:
    if r[1] in W:T('|'.join(r))
for r in L[:12]:T('TOP','|'.join(r))
random.seed(21)
for r in random.sample([r for r in L if r[13] and float(r[13])<3000],16):T('RND','|'.join(r))
M=[r for r in L if r[15]];M.sort(key=lambda r:float(r[15]));
for r in M[:4]:T('X','|'.join(r))
d={l.split('\t')[0]:l for f in glob.glob('/tmp/pub/[0-9]*.js') for l in un(f).split('\n') if l}
for r in L:
    if r[1] in('FIX','BANR','SONY','TSM'):T(d[r[0]][:1500])
import collections;T('split',sum('"split"' in v for v in d.values()),'odd',sum('"odd"' in v for v in d.values()),'nodebt',sum('"nodebt":1' in v for v in d.values()),sum('"nodebt":2' in v for v in d.values()),collections.Counter(r[7] for r in L).most_common(8))

ex=[r for r in L if r[9] and r[12] and abs(float(r[12]))>3*float(r[9]) and float(r[9])>20];T('niX',len(ex),[(r[1],r[9],r[12]) for r in ex[:25]])
ex=[r for r in L if r[13] and r[9] and float(r[13])>100*float(r[9]) and float(r[13])>5000];T('mcX',len(ex),[(r[1],r[9],r[13]) for r in ex[:25]])
ex=[r for r in L if r[16] and abs(float(r[16]))>250];T('grX',len(ex),[(r[1],r[9],r[16]) for r in ex[:12]])
open('/tmp/x','w')
import subprocess
for f in ['list.js','index.js']:pass
