# welldecline

Old gas wells give a little less each year, and someone has to say how much each will still give and which ones have gone wrong. welldecline forecasts the next five years of every well with a range, and flags the wells whose last year does not fit.

![Demo page: a made-up well with its forecast range, twelve small wells with three flagged, and the study table](demo/screenshot.png)

## Quick start

```sh
uv run welldecline demo                                  # offline, writes demo/index.html
uv run welldecline forecast examples/made-up-wells.csv   # your own wells
```

The file needs `well`, `year` and `gas` (Mcf). Leave gas empty if it was not reported. A well needs five unbroken producing years and at least 100 Mcf a year.

## How it works

1. **Base curve.** The usual hyperbolic decline curve (Arps) is fitted to up to nine years. The base is halfway between that curve and the well's recent level.
2. **Wells like this one.** Past wells are grouped by size, trend, steadiness and last-year change. For each group we know what the wells really made in the five years after, as a share of their own base curve.
3. **Forecast and range.** The middle of the group gives the forecast and its spread gives the range. Wells that stopped are in there too, so the low end can be zero.
4. **Range check.** The range is widened until it would have held the promised share of wells the last time that could be checked.
5. **Flags.** The last year is compared with the forecast made the year before. Outside the 95% range is `low` or `high`.

This is counting and curve fitting. No language model is used.

## Measured results

New York gas wells with enough history, forecast from the end of 2019 and compared with what they reported for 2020 to 2024. We chose the method on forecasts from 2010 to 2014 and ran the 2019 test once.

| Five-year total, 5,249 wells | Miss, share of all gas | Typical miss per well | All wells added up |
|---|---|---|---|
| **welldecline** | 27.8% | 37.2% | 8.3% too low |
| decline curve (Arps) | 30.7% | 40.3% | 8.3% too low |
| same as last year | 39.4% | 41.8% | 24.9% too high |
| halfway curve, no similar wells | 30.1% | 37.8% | 5.8% too high |

*Miss, share of all gas* is led by a few big wells. *Typical miss per well* counts every well the same.

- **Better than the decline curve by both measures.** The lead is 2.9 points of all gas (95% interval 1.7 to 4.3) and 3.0 points per well (2.5 to 4.5). The intervals resample whole fields, because neighbouring wells move together.
- **Most of the gain per well comes from the base curve.** The halfway curve alone is close behind on this test. In the practice years it was clearly worse on total gas.
- **In the practice years** the method beat the decline curve on both measures in all five, but the lead was not always clear of chance.
- **Range.** The range meant for 80% of wells held 84.1%. Without the widening step it would have held 79.3%.
- **All wells together** came out 8.3% too low, the same as the decline curve.

**Flags.** Of 5,249 wells, 188 were flagged low and 94 high in 2020. We then cut the 2020 volume of the 4,967 remaining wells and counted how many were caught. The plain rule flags a fixed drop from last year, set to flag as many real wells.

| Planted change | welldecline | Plain rule |
|---|---|---|
| Down to 50% | 11% | 1% |
| Down to 25% | 31% | 5% |

So flags catch only the clearest cases. Many of these wells swing a lot from year to year, and a halved year is not unusual among them.

To repeat it:

```sh
sh scripts/fetch.sh           # 30 MB
uv run welldecline study      # about 20 seconds
```

## Limits

- **Oil is left out.** In 2019, 90% of the wells that reported oil had exactly the same volume as at least two others in their county. That looks like lease totals split evenly, so a single well's curve means little.
- **Gas volumes have a similar problem on a smaller scale.** 588 of the 6,848 gas wells that reported gas in 2019 reported exactly 1 Mcf. The 100 Mcf minimum removes them.
- **Wells with unknown later volumes were left out of the test:** 110 of them. If those did worse than others, the results are a little kind.
- While checking the data for reporting slips we saw some summary figures for 2020 to 2024 before the test. No setting was chosen from them.
- The ranges are wide for small, unsteady wells, and yearly lines can look jagged because groups can be as small as 40.
- Learned from New York gas wells. Do not expect the ranges to hold elsewhere.
- Not a reserves estimate, and not engineering or investment advice.

## Data

New York State Department of Environmental Conservation, through data.ny.gov. No well records are in this repo. The example wells are synthetic. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Licence

MIT, for the code.
