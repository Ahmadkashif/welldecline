"""Forecast five years that the method has not seen, and compare with the usual curves.

To forecast from the end of year T we learn only from forecasts that could have
been checked by T, that is from starting years up to T - 5.
"""

import csv
import multiprocessing as mp
import random
from pathlib import Path

from .curve import AHEAD, arps, base, recent, traits
from .similar import forecast, learn

TEST, PRACTICE, FIRST = 2019, (2010, 2011, 2012, 2013, 2014), 2005
LEARN_FROM = 3   # starting years used at a time
DROP = (0.5, 0.25)


def load(path: Path) -> dict[str, dict]:
    """Gas wells only. A blank volume is unknown, not zero."""
    wells = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["well_typ"][:1] == "G" and r["gas"]:
                w = wells.setdefault(r["api_wellno"], {"field": r["cnty"] + "/" + r["field"], "years": {}})
                w["years"][int(r["year"])] = float(r["gas"])
    return wells


def starts(job) -> tuple[list[dict], int]:
    """Every well that can be forecast from one starting year, with what it then made."""
    wells, origin = job
    out, unknown = [], 0
    for name, w in wells.items():
        run = recent({y: g for y, g in w["years"].items() if y <= origin}, origin)
        if run is None:
            continue
        made = [w["years"].get(origin + k) for k in range(1, AHEAD + 1)]
        if None in made:
            unknown += 1
            continue
        out.append({"well": name, "field": w["field"], "run": run, "made": made, "traits": traits(run), "base": base(run), "arps": arps(run)})
    return out, unknown


def table_for(ready: dict, origin: int) -> dict:
    last = origin - AHEAD
    return learn([(r["traits"], r["base"], r["made"]) for y in range(last - LEARN_FROM + 1, last + 1) if y in ready for r in ready[y][0]])


def covered(rows, table, share) -> float:
    n = 0
    for r in rows:
        f = forecast(r["run"], table, share)["total"]
        n += f["low"] <= sum(r["made"]) <= f["high"]
    return n / len(rows)


def widen(ready: dict, origin: int, aim: float) -> float:
    """The share to ask for so that the range held `aim` of wells last time it could be checked."""
    before = origin - AHEAD
    if before - AHEAD < FIRST:
        return aim  # no earlier check is possible
    table = table_for(ready, before)
    shares = [round(aim + i * 0.01, 2) for i in range(int((0.98 - aim) * 100) + 1)]
    return next((s for s in shares if covered(ready[before][0], table, s) >= aim), 0.98)


def flat(run):
    return [run[-1][1]] * AHEAD


def score(rows, table) -> dict:
    """Miss on the five-year total for each method. Two views, since a few big wells dominate the first."""
    out, guesses = {}, {"welldecline": lambda r: forecast(r["run"], table)["total"]["middle"],
                        "decline curve (Arps)": lambda r: sum(r["arps"]), "same as last year": lambda r: sum(flat(r["run"])),
                        "halfway curve, no similar wells": lambda r: sum(r["base"])}
    for name, fn in guesses.items():
        per = [(abs(fn(r) - sum(r["made"])), sum(r["made"]), 5 * r["run"][-1][1], r["field"], fn(r)) for r in rows]
        fields = {}
        for miss, made, size, field, _ in per:
            f = fields.setdefault(field, [0, 0, 0, 0])
            f[0] += miss
            f[1] += made
            f[2] += min(miss / size, 3)
            f[3] += 1
        out[name] = {"miss_share_of_gas": sum(p[0] for p in per) / sum(p[1] for p in per),
                     "miss_per_well": sum(min(p[0] / p[2], 3) for p in per) / len(per),
                     "all_wells_together": sum(p[4] for p in per) / sum(p[1] for p in per) - 1, "fields": fields}
    return out


def lead(scores, ours="welldecline", other="decline curve (Arps)", draws=2000) -> dict:
    """95% interval of the lead, resampling whole fields because neighbours move together."""
    a, b = scores[ours]["fields"], scores[other]["fields"]
    names, rng, got = sorted(a), random.Random(41), [[], []]
    for _ in range(draws):
        pick = rng.choices(names, k=len(names))
        for i, (top, bottom) in enumerate(((0, 1), (2, 3))):
            got[i].append(sum(b[n][top] - a[n][top] for n in pick) / sum(a[n][bottom] for n in pick))
    return {name: [round(sorted(g)[int(draws * q)], 4) for q in (0.025, 0.975)] for name, g in zip(("miss_share_of_gas", "miss_per_well"), got)}


def flags(rows, table, share) -> dict:
    """Is next year outside the usual range? Real years, and years with a planted drop."""
    def low(r, factor=1.0):
        f = forecast(r["run"], table, share)["years"][0]
        return r["made"][0] * factor < f["low"], r["made"][0] * factor > f["high"]
    n = len(rows)
    real = [low(r) for r in rows]
    change = sorted(r["made"][0] / r["run"][-1][1] for r in rows)
    cut = change[sum(x[0] for x in real)]  # plain rule with the same number of real low flags
    usual = [r for r, x in zip(rows, real) if not x[0] and r["made"][0] >= cut * r["run"][-1][1]]
    return {"wells": n, "low": sum(x[0] for x in real), "high": sum(x[1] for x in real), "plain_rule_drop_to": round(cut, 3),
            "planted_in": len(usual), "planted": [{"drop_to": d, "caught": sum(low(r, d)[0] for r in usual),
                                                   "caught_plain": sum(r["made"][0] * d / r["run"][-1][1] < cut for r in usual)} for d in DROP]}


def report(ready: dict, origin: int) -> dict:
    rows, unknown = ready[origin]
    table = table_for(ready, origin)
    s80, s95 = widen(ready, origin, 0.80), widen(ready, origin, 0.95)
    scores = score(rows, table)
    return {"from_end_of": origin, "wells": len(rows), "left_out_unknown": unknown, "fields": len({r["field"] for r in rows}),
            "none_in_last_year": sum(r["made"][-1] == 0 for r in rows),
            "methods": {k: {a: round(b, 5) for a, b in v.items() if a != "fields"} for k, v in scores.items()},
            "lead_over_arps": lead(scores), "asked_80": s80, "asked_95": s95,
            "inside_80": round(covered(rows, table, s80), 4), "inside_80_if_not_widened": round(covered(rows, table, 0.8), 4),
            "flags": flags(rows, table, s95)}


def run_all(path: Path, workers: int = 6, test: bool = True) -> tuple[dict, dict | None]:
    """The study, and the table to ship, which learns from the latest years that can be checked."""
    wells = load(path)
    latest = max(max(w["years"]) for w in wells.values())
    years = list(range(FIRST, latest - AHEAD + 1)) if test else list(range(FIRST, max(PRACTICE) + 1))
    with mp.get_context("fork").Pool(workers) as pool:
        ready = dict(zip(years, pool.map(starts, [(wells, y) for y in years], chunksize=1)))
        jobs = [(ready, y) for y in (*PRACTICE, TEST) if y in ready]
        done = pool.starmap(report, jobs, chunksize=1)
    if not test:
        return {"practice": done}, None
    table = table_for(ready, latest)
    table |= {"asked_80": widen(ready, latest, 0.80), "asked_95": widen(ready, latest, 0.95), "learned_from": [latest - AHEAD - LEARN_FROM + 1, latest - AHEAD]}
    return {"practice": done[:-1], "test": done[-1]}, table
