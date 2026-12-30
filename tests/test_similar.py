import random

import pytest

from welldecline.curve import base, recent, traits
from welldecline.similar import FEWEST, STEPS, at, forecast, learn, saved
from welldecline.study import flags, lead, score, starts, table_for, widen


def world(wells=1500, seed=1, stop=0.0, keep=0.9):
    """Wells that lose 10% a year with noise. Some stop for good."""
    rng, out = random.Random(seed), {}
    for i in range(wells):
        gas, years = rng.uniform(500, 5000), {}
        for y in range(2001, 2025):
            gas *= keep * rng.uniform(0.9, 1.1)
            if y > 2008 and rng.random() < stop:
                gas = 0
            years[y] = gas
        out[str(i)] = {"field": str(i % 30), "years": years}
    return out


def test_range_holds_the_promised_share_on_new_wells():
    table = learn([(r["traits"], r["base"], r["made"]) for r in starts((world(seed=1), 2010))[0]])
    rows = starts((world(seed=2), 2010))[0]
    inside = sum(f["low"] <= sum(r["made"]) <= f["high"] for r in rows for f in [forecast(r["run"], table)["total"]]) / len(rows)
    assert 0.75 < inside < 0.85
    guess = score(rows, table)
    assert guess["welldecline"]["miss_share_of_gas"] <= guess["same as last year"]["miss_share_of_gas"]


def test_wells_that_stop_pull_the_low_end_down():
    steady = learn([(r["traits"], r["base"], r["made"]) for r in starts((world(), 2010))[0]])
    risky = learn([(r["traits"], r["base"], r["made"]) for r in starts((world(stop=0.08), 2010))[0]])
    run = recent({y: 1000 * 0.9 ** (y - 2001) for y in range(2001, 2011)}, 2010)
    assert forecast(run, risky)["years"][4]["low"] == 0 < forecast(run, steady)["years"][4]["low"]


def test_nothing_after_the_starting_year_is_used():
    data = world(wells=400)
    ready = {y: starts((data, y)) for y in range(2005, 2015)}
    for w in data.values():  # change everything after 2014
        w["years"] = {y: g if y <= 2014 else g * 50 for y, g in w["years"].items()}
    changed = {y: starts((data, y)) for y in range(2005, 2015)}
    assert table_for(ready, 2014) == table_for(changed, 2014)
    assert table_for(ready, 2019) != table_for(changed, 2019)
    # At 2019 the newest starting year learned from is 2014, whose five years have just ended.
    assert table_for(ready, 2019) == table_for({y: ready[y] for y in (2012, 2013, 2014)}, 2019)
    assert 0.8 <= widen(ready | {2019: starts((world(wells=400), 2019))}, 2019, 0.8) <= 0.98


def test_unknown_volumes_are_left_out_not_counted_as_zero():
    data = {"a": {"field": "f", "years": {y: 1000.0 for y in range(2001, 2016)}}, "b": {"field": "f", "years": {y: 1000.0 for y in range(2001, 2015) if y != 2012}}}
    rows, unknown = starts((data, 2010))
    assert [r["well"] for r in rows] == ["a"] and unknown == 1


def test_steps_are_read_in_order():
    steps = [q * 10 for q in STEPS]
    assert at(steps, 0.1) == pytest.approx(1) and at(steps, 0.6) == pytest.approx(6)
    assert at(steps, 0) == steps[0] and at(steps, 1) == steps[-1]


def test_saved_table_is_sound():
    table = saved()
    assert 0.8 <= table["asked_80"] < table["asked_95"] <= 0.98 and table["learned_from"] == [2017, 2019]
    for cell in table["cells"].values():
        assert cell["n"] >= FEWEST and len(cell["steps"]) == 6
        assert all(s == sorted(s) and s[0] >= 0 for s in cell["steps"])


def test_planted_drops_and_field_intervals():
    rows = starts((world(seed=3), 2010))[0]
    table = learn([(r["traits"], r["base"], r["made"]) for r in rows])
    got = flags(rows, table, 0.95)
    assert got["low"] / got["wells"] < 0.05
    assert got["planted"][0]["caught"] > 0.95 * got["planted_in"]
    low, high = lead(score(rows, table), other="same as last year", draws=200)["miss_share_of_gas"]
    assert 0 < low < high
    assert traits(rows[0]["run"]) == rows[0]["traits"] and base(rows[0]["run"]) == rows[0]["base"]
