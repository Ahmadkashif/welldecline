# Status

**State:** done.

**Tests:** `uv run pytest`: `21 passed`

**Demo:** `uv run welldecline demo` (offline, about a second, writes `demo/index.html`)

| Criterion | Evidence |
|---|---|
| 1. Curve fit | `tests/test_curve.py` |
| 2. Nothing from later years | `test_nothing_after_the_starting_year_is_used` |
| 3. Middle, low, high; stopped wells count | `test_planted_changes_are_the_only_flags`, `test_wells_that_stop_pull_the_low_end_down` |
| 4. Held-out comparison and range | `study/results.json`, README table, `test_range_holds_the_promised_share_on_new_wells` |
| 5. Flags | `test_planted_changes_are_the_only_flags`, `test_planted_drops_and_field_intervals`, README table |
| 6. Blank and token volumes | `test_unknown_volumes_are_left_out_not_counted_as_zero`, `test_short_blank_and_token_wells_get_no_forecast` |
| 7. Errors and offline demo | `test_bad_files_are_errors`, `test_demo_page_is_self_contained` |

## Known gaps

- Only the clearest drops are flagged. A halved year is caught about one time in nine.
- Gas only. Oil volumes in the data look like lease totals split evenly.
- Yearly data, one state.
