UA="Mozilla/5.0 (company list data refresh)"
h(){ echo "P == $1"; curl -sIL -m 40 -A "$UA" "$1" | grep -iE "^HTTP|content-length|last-modified" | tail -4 | sed 's/^/P   /'; }
echo "P disk"; df -h / | tail -1 | sed 's/^/P /'; nproc | sed 's/^/P cpu /'; free -g | sed -n 2p | sed 's/^/P /'
# enforcement
for u in https://enforcedata.dol.gov/views/data_catalogs.php https://enforcedata.dol.gov/views/data_summary.php https://www.osha.gov/data https://dataportal.dol.gov/; do echo "P == $u"; curl -sL -m 40 -A "$UA" $u | grep -oiE 'https?://[^"'"'"' ]+\.(zip|csv)[^"'"'"' ]*' | sort -u | head -12 | sed 's/^/P   /'; done
h https://echo.epa.gov/files/echodownloads/echo_exporter.zip
h https://www.askebsa.dol.gov/FOIA%20Files/2024/Latest/F_SCH_H_2024_Latest.zip
h https://data.sba.gov/sites/default/files/distribution/SBA-OCA-2022-07-001/public_150k_plus_240930.csv
curl -sL -m 40 https://data.sba.gov/dataset/7a-504-foia | grep -oE 'https?://[^"]+\.csv' | sort -u | sed 's/^/P sba /'
curl -sL -m 60 "https://data.transportation.gov/resource/az4n-8mr2.csv?\$limit=2" | sed 's/^/P fm /' | cut -c1-2500
curl -s -m 60 "https://data.transportation.gov/resource/az4n-8mr2.json?\$select=count(*)" | sed 's/^/P fm /'
# 5500 columns
cd /tmp; curl -sL -A "$UA" -o l.txt "https://www.askebsa.dol.gov/FOIA%20Files/2025/Latest/F_5500_SF_2025_Latest_layout.txt"; tr '\n' ' ' < l.txt | cut -c1-6000 | sed 's/^/P sf /'
curl -sL -A "$UA" -o m.zip "https://www.askebsa.dol.gov/FOIA%20Files/2025/Latest/F_5500_2025_Latest.zip"; unzip -qo m.zip; F=$(ls f_5500_2025*.csv); head -2 $F | cut -c1-6000 | sed 's/^/P main /'
A=$(sed -n 5p $F | cut -d, -f1 | tr -d '"'); echo "P ack $A"
for b in https://efast2-filings-public.s3.amazonaws.com/prd/${A:0:4}/${A:4:2}/${A:6:2}/$A.pdf; do h $b; done
# places with websites
curl -sL https://github.com/duckdb/duckdb/releases/latest/download/duckdb_cli-linux-amd64.zip -o d.zip && unzip -qo d.zip
curl -s "https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/" | grep -oE 'release/[0-9][^<]+' | sort -u | tail -3 | sed 's/^/P ov /'
REL=$(curl -s "https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/" | grep -oE 'release/[0-9][^</]+' | sort -u | tail -1)
time ./duckdb -c "INSTALL httpfs;LOAD httpfs;SET s3_region='us-west-2'; DESCRIBE SELECT * FROM read_parquet('s3://overturemaps-us-west-2/$REL/theme=places/type=place/*');" | sed 's/^/P /'
time ./duckdb -c "INSTALL httpfs;LOAD httpfs;SET s3_region='us-west-2'; COPY (SELECT names.primary AS name, websites, phones, addresses[1].locality AS city, addresses[1].region AS st, addresses[1].postcode AS zip, confidence FROM read_parquet('s3://overturemaps-us-west-2/$REL/theme=places/type=place/*') WHERE bbox.xmin BETWEEN -170 AND -64 AND bbox.ymin BETWEEN 17 AND 72 AND addresses[1].country IN ('US','PR') AND (len(websites)>0)) TO 'us.parquet'; SELECT count(*), count(phones) FROM 'us.parquet'; SELECT * FROM 'us.parquet' WHERE st='OH' LIMIT 5;" | sed 's/^/P /'
ls -la us.parquet | sed 's/^/P /'
