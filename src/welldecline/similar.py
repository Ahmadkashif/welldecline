"""What happened next to wells like this one.

Past wells are sorted into cells by size, trend, steadiness and last-year change. For each
cell we keep the spread of (what the well then made / its base curve). A new
well gets the median and range of its cell. The spread includes wells that
stopped, so shut-ins are part of the range.
"""

import json
from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from .curve import AHEAD, base, traits

SHAPE = (8, 5, 3, 2)  # cells by size, trend, unsteadiness, last-year change
FEWEST = 40        # smaller cells use a coarser one
STEPS = [0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2, 0.25, 0.5, 0.75, 0.8, 0.85, 0.9, 0.925, 0.95, 0.975, 0.99]


def at(steps: list[float], share: float) -> float:
    """Value at a share between 0 and 1, read off the kept steps."""
    share = min(max(share, STEPS[0]), STEPS[-1])
    i = min(bisect_right(STEPS, share), len(STEPS) - 1)
    a, b = STEPS[i - 1], STEPS[i]
    return steps[i - 1] + (steps[i] - steps[i - 1]) * (share - a) / (b - a)


def _steps(values: list[float]) -> list[float]:
    values = sorted(values)
    out = []
    for q in STEPS:
        x = q * (len(values) - 1)
        i = int(x)
        out.append(round(values[i] + (values[min(i + 1, len(values) - 1)] - values[i]) * (x - i), 4))
    return out


def learn(rows: list[tuple]) -> dict:
    """rows: (traits, base curve, gas made in each of the next years)."""
    cuts = []
    for i, n in enumerate(SHAPE):
        values = sorted(t[i] for t, _, _ in rows)
        cuts.append([round(values[len(values) * j // n], 4) for j in range(1, n)])
    cells = defaultdict(list)
    for t, curve, made in rows:
        ratios = [sum(made) / sum(curve)] + [m / c for m, c in zip(made, curve)]
        for key in _keys(t, cuts):
            cells[key].append(ratios)
    return {"cuts": cuts, "wells": len(rows),
            "cells": {k: {"n": len(v), "steps": [_steps(column) for column in zip(*v)]} for k, v in sorted(cells.items())
                      if len(v) >= FEWEST or k == "all"}}


def _keys(t, cuts) -> list[str]:
    """From the finest cell to the whole set."""
    parts = [str(bisect_right(c, x)) for c, x in zip(cuts, t)]
    return ["-".join(parts[:n]) for n in range(len(parts), 0, -1)] + ["all"]


def forecast(run, table: dict, share: float = 0.8) -> dict:
    """Total for the next five years and each year: middle, low and high."""
    t, curve = traits(run), base(run)
    key = next(k for k in _keys(t, table["cuts"]) if k in table["cells"])
    cell, scale = table["cells"][key], [sum(curve)] + curve
    tail = (1 - share) / 2
    rows = [{"middle": at(s, 0.5) * c, "low": at(s, tail) * c, "high": at(s, 1 - tail) * c} for s, c in zip(cell["steps"], scale)]
    return {"total": rows[0], "years": rows[1:AHEAD + 1], "like": cell["n"], "cell": key}


@lru_cache
def saved() -> dict:
    return json.loads((Path(__file__).parent / "table.json").read_text())
