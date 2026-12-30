import math

import pytest

from welldecline.curve import arps, base, recent, traits


def test_arps_recovers_its_own_curves():
    for b, d in ((0.5, 0.2), (1.0, 0.1), (1.0, 0.45)):
        gas = {2000 + t: 5000 / (1 + b * d * t) ** (1 / b) for t in range(14)}
        run = recent({y: g for y, g in gas.items() if y <= 2008}, 2008)
        assert arps(run) == pytest.approx([gas[y] for y in range(2009, 2014)], rel=1e-6)


def test_a_rising_well_is_not_forecast_to_rise():
    run = [(-4 + i, 100 * 1.2 ** i) for i in range(5)]
    assert max(arps(run)) <= max(g for _, g in run)
    assert len(set(round(x, 6) for x in arps(run))) == 1


def test_run_stops_at_a_gap_or_a_zero():
    years = {2010: 900, 2011: 0, 2012: 800, 2013: 700, 2014: 650, 2015: 600, 2016: 550}
    assert [t for t, _ in recent(years, 2016)] == [-4, -3, -2, -1, 0]
    assert recent(years | {2014: 0}, 2016) is None
    assert recent({y: 1.0 for y in range(2010, 2017)}, 2016) is None  # token reports of 1
    assert recent(years, 2017) is None


def test_traits_and_base():
    run = [(-t, 1000 * math.exp(0.1 * t)) for t in range(6, -1, -1)]
    size, slope, rough, last = traits(run)
    assert slope == pytest.approx(-0.1) and rough == pytest.approx(0, abs=1e-6)
    assert size == pytest.approx(math.log(1000 * math.exp(0.1))) and last == pytest.approx(-0.1)
    level = math.exp(size)
    assert all(a <= b <= level for a, b in zip(arps(run), base(run)))
