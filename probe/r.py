import zlib,base64,os
un=lambda f:zlib.decompress(base64.b64decode(open(f).read()[15:-1]),-15).decode()
L=[l.split('|') for l in un('/tmp/pub/list.js').split('\n')]
for r in L:
    if r[1] in('HAFC','BANR','RPAY','CPT','JPM','OCAC','SHOP','BAC'):print('T','|'.join(r))
for f in ['list','index',str(105634%60),str(1606163%60),str(946673%60)]:
    t=open(f'/tmp/pub/{f}.js').read()
    for i in range(0,len(t),6000):print('F',f,base64.b64encode(t[i:i+6000].encode()).decode())
