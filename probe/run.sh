UA="Mozilla/5.0 (company list data refresh)"
cd /tmp; pip install -q duckdb 2>&1 | tail -1
curl -sL -A "$UA" -o s.zip "https://www.askebsa.dol.gov/FOIA%20Files/2025/Latest/F_5500_SF_2025_Latest.zip"; unzip -p s.zip f_5500_sf_2025_latest.csv | head -3 | sed 's/^/P sf /'
curl -sL -A "$UA" -o h.zip "https://www.askebsa.dol.gov/FOIA%20Files/2024/Latest/F_SCH_H_2024_Latest.zip"; unzip -p h.zip f_sch_h_2024_latest.csv | head -1 | sed 's/^/P h /'
curl -sL -m 90 "https://data.transportation.gov/resource/az4n-8mr2.csv?\$limit=2" | sed 's/^/P fm /' | cut -c1-3000
curl -s -m 90 "https://data.transportation.gov/resource/az4n-8mr2.json?\$select=count(*)" | sed 's/^/P fm /'
curl -s -I -m 60 "https://data.transportation.gov/api/views/az4n-8mr2/rows.csv?accessType=DOWNLOAD" | head -5 | sed 's/^/P fm /'
curl -s -m 60 "https://data.sba.gov/sites/default/files/uploaded_resources/FOIA_504_FY2010_Present_asof_260930.csv" | head -2 | sed 's/^/P 504 /'
curl -s -m 60 "https://data.sba.gov/sites/default/files/uploaded_resources/FOIA_7a_FY2020_Present_asof_260930.csv" | head -2 | sed 's/^/P 7a /'
curl -s -m 60 "https://data.sba.gov/sites/default/files/distribution/SBA-OCA-2022-07-001/public_150k_plus_240930.csv" | head -2 | sed 's/^/P ppp /'
curl -sL -m 60 -A "$UA" "https://www.osha.gov/ords/imis/establishment.search?p_logger=1&establishment=Gardiner&State=OH&officetype=all&Office=all&sitezip=&p_case=all&p_violations_exist=all&startmonth=12&startday=28&startyear=2016&endmonth=12&endday=28&endyear=2026" | sed 's/<[^>]*>/ /g' | tr -s ' \n' ' ' | cut -c1-1500 | sed 's/^/P osha /'
curl -sL -o e.zip https://echo.epa.gov/files/echodownloads/echo_exporter.zip; unzip -l e.zip | sed 's/^/P epa /'; unzip -p e.zip | head -2 | cut -c1-7000 | sed 's/^/P epa /'
cat > o.py <<'P'
import duckdb,time,re,urllib.request
x=urllib.request.urlopen('https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/').read().decode();rel=sorted(set(re.findall(r'<Prefix>release/([0-9][^/<]+)',x)))[-1];print('P rel',rel)
c=duckdb.connect();c.execute("INSTALL httpfs;LOAD httpfs;SET s3_region='us-west-2'")
S=f"read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme=places/type=place/*')"
for r in c.execute(f"DESCRIBE SELECT * FROM {S}").fetchall():print('P',r[:2])
t=time.time();c.execute(f"COPY (SELECT names.primary AS name,websites,phones,addresses[1].locality AS city,addresses[1].region AS st,addresses[1].postcode AS zip,confidence FROM {S} WHERE bbox.xmin BETWEEN -170 AND -64 AND bbox.ymin BETWEEN 17 AND 72 AND addresses[1].country IN ('US','PR') AND len(websites)>0) TO 'us.parquet'")
print('P secs',time.time()-t);print('P',c.execute("SELECT count(*),count(phones) FROM 'us.parquet'").fetchall())
for r in c.execute("SELECT * FROM 'us.parquet' WHERE st='OH' LIMIT 6").fetchall():print('P',r)
P
python3 o.py; ls -la us.parquet | sed 's/^/P /'
