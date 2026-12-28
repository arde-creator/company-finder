# Company finder

A website that rebuilds its own data. Every day at about 5 a.m. Eastern, GitHub checks for new government files. If one changed, it downloads the files, rebuilds the company list and republishes the site.

| Data | Source | How often the source changes |
|---|---|---|
| Companies, headcount, phone | Labor Department, Form 5500 filings | About monthly |
| Loans for buying a business | SBA 7(a) loan file | Quarterly |
| Federal contracts and parent company | USAspending.gov | Looked up live by the visitor's browser |
| Revenue per employee | Census Bureau, 2022 Economic Census | Fixed until the next census |
| 2020 payroll loan size | SBA PPP release | Fixed, used only as a backup size clue |

If a download fails, a column is renamed, or far fewer companies come out than last time, the build stops and the live site keeps its old data. GitHub emails the owner when a run fails.

- `site/` is the website. `scripts/build.mjs` makes `site/data/`.
- To run an update by hand: Actions, "Update company data and publish", "Run workflow".
- Pages must be set to deploy from GitHub Actions (Settings, Pages, Source).
