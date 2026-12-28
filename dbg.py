import duckdb,re,urllib.request
rel='release/2026-12-16.0';c=duckdb.connect();c.execute("INSTALL httpfs;LOAD httpfs;SET s3_region='us-west-2'")
c.execute(f"CREATE TABLE p AS SELECT names.primary nm,websites,phones,addresses a,confidence cf,operating_status os,bbox.xmin x FROM read_parquet('s3://overturemaps-us-west-2/{rel}/theme=places/type=place/*') WHERE bbox.xmin BETWEEN -84.9 AND -80.5 AND bbox.ymin BETWEEN 38.4 AND 42")
q=lambda s:[print('T',r) for r in c.execute(s).fetchall()]
q("SELECT a[1].country,a[1].region,count(*) FROM p GROUP BY 1,2 ORDER BY 3 DESC LIMIT 12")
q("SELECT * FROM p WHERE nm ILIKE '%geiger brothers%' OR nm ILIKE 'gardiner%' OR nm ILIKE 'waibel%' OR nm ILIKE 'speer industries%' LIMIT 20")
q("SELECT left(phones[1],3),length(phones[1]),count(*) FROM p GROUP BY 1,2 ORDER BY 3 DESC LIMIT 8")
q("SELECT * FROM p USING SAMPLE 8")
