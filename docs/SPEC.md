# welldecline: spec

**User.** An engineer or owner with many old gas wells who needs a yearly forecast for each and a short list of wells to look at.

**Core idea.** Compare each well with past wells of the same size, trend and steadiness. What those wells did over the next five years gives the forecast and its range.

## Acceptance criteria

1. The decline curve fit recovers known hyperbolic curves and never forecasts growth.
2. A forecast made at the end of a year uses nothing reported after that year, in the well's history or in the wells it learns from.
3. Each forecast has a middle, a low and a high for every one of five years and for the total. Wells that stop are part of the range.
4. On held-out years, the five-year miss is compared with the usual decline curve and with last year's volume, and the share of wells inside the range is reported.
5. A year far outside the range of similar wells is flagged. Planted drops are used to measure how many are caught.
6. Blank volumes are treated as unknown, and wells that report a token volume get no forecast.
7. Bad input files give a clear error, and the demo runs offline.

## Out of scope

- Reserves in the accounting or legal sense, prices and well economics.
- Oil and water. See the README for why.
- Monthly forecasts. The public data is yearly.
