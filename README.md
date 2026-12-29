# Company finder

A website that rebuilds its own data. Every day at about 5 a.m. Eastern, GitHub checks for new government files. If one changed, it downloads the files, rebuilds the company list and republishes the site.

| Data | Source | How often the source changes |
|---|---|---|
| Companies, headcount, phone | Labor Department, Form 5500 filings | About monthly |
| Websites, addresses | Overture Maps places | Monthly |
| SBA loans | SBA 7(a) and 504 loan files | Quarterly |
| State registrations | CO, CT, DC, NY, OR, PA and TX open registries | Daily |
| Licenses | CO, CT, DE, IL, NY, OR, TX and WA open license files | Daily |
| OSHA inspections, wage cases | Labor Department open data files | Daily |
| Public companies | SEC company facts, submissions and fails-to-deliver files | Daily, prices twice a month |
| Permits, inspections, penalties | EPA ECHO | Weekly |
| Federal contracts and parent company | USAspending.gov | Looked up live by the visitor's browser |
| Revenue per employee | Census Bureau, 2022 Economic Census | Fixed until the next census |
| Pandemic payroll loans | SBA PPP release | Rarely; also a backup size clue |

If a download fails, a column is renamed, or far fewer companies come out than last time, the build stops and the live site keeps its old data. GitHub emails the owner when a run fails.

- `site/` is the website. `scripts/build.mjs` makes `site/data/`, and `scripts/match.py` matches companies to outside records.
- `site/company.html` is the More details page. It reads one small file from `site/data/d/`.
- To run an update by hand: Actions, "Update company data and publish", "Run workflow".
- Pages must be set to deploy from GitHub Actions (Settings, Pages, Source).
