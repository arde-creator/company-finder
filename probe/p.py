import urllib.request as u,zipfile,io,time,csv
UA={'User-Agent':'Mozilla/5.0 (company list data refresh)'}
for n in ['OSHA/inspection/OSHA_inspection','OSHA/violation/OSHA_violation','OSHA/accident_injury/OSHA_accident_injury','WHD/enforcement/WHD_enforcement']:
    x='https://data.dol.gov/data-catalog/'+n+'.zip'
    try:
        t=time.time();r=u.urlopen(u.Request(x,headers=UA),timeout=300);print('T',x,r.status,r.headers.get('content-length'),r.headers.get('last-modified'),r.headers.get('etag'))
        with open('f.zip','wb') as f:
            while b:=r.read(1<<20):f.write(b)
        z=zipfile.ZipFile('f.zip');L=z.infolist();print('T  sec',round(time.time()-t),'files',len(L),sum(i.file_size for i in L)//10**6,'MB',[i.filename for i in L][:3])
        with z.open(L[-1]) as f:
            R=csv.reader(io.TextIOWrapper(f,'utf8',errors='replace'));h=next(R);rows=[next(R) for _ in range(3)]
        for i,c in enumerate(h):print('T   ',c,'|',' ~ '.join(r[i][:40] for r in rows if i<len(r)))
    except Exception as e:print('T ERR',x,e)
