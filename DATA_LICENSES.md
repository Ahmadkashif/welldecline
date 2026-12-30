# Data sources and licences

## New York oil and gas production

- **Source:** New York State Department of Environmental Conservation, "Oil and Gas Annual Production: Beginning 2001", https://data.ny.gov/d/mxea-iw3u.
- **Fetched:** 2026-12-31, one request to the dataset's public API (`scripts/fetch.sh`), 329,781 rows.
- **Terms:** OPEN-NY Terms of Use, https://data.ny.gov/download/77gx-ii52/application/pdf, read 2026-12-31. "So long as you are not doing anything malicious with NYS data, you may use it as you wish, subject to no other requirements." The terms also say they "do not contain restrictions requiring members of the public to use attribution".
- **In the repo:** no well records. `src/welldecline/table.json` holds ranges over groups of at least 40 past forecasts, and `study/results.json` holds totals.

## Made-up wells

`examples/made-up-wells.csv` is synthetic, from the seeded generator in `src/welldecline/demo.py`. MIT licence, like the code.

The MIT licence covers our code only, not the state's data.
