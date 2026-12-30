"""One well: the usual decline curve and the traits used to find similar wells."""

import math
from statistics import median

NEED = 5      # unbroken years of production needed
LONGEST = 9   # years looked at
SMALLEST = 100  # Mcf a year; smaller wells are often reported as a token 1
AHEAD = 5
BENDS = (0.01, 0.5, 1.0)  # 0.01 is close to exponential decline, 1 is harmonic
RATES = (0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.45, 0.7, 1.0, 2.0)


def recent(years: dict[int, float], origin: int) -> list[tuple[int, float]] | None:
    """The unbroken run of producing years that ends at origin, as (years before origin, gas)."""
    run = []
    for back in range(LONGEST):
        gas = years.get(origin - back)
        if not gas or gas <= 0:
            break
        run.append((-back, gas))
    if len(run) < NEED or median(g for _, g in run[:3]) < SMALLEST:
        return None
    return run[::-1]


def arps(run: list[tuple[int, float]], ahead: int = AHEAD) -> list[float]:
    """Hyperbolic decline curve (Arps), fitted by least squares on log gas over a grid."""
    start, best = run[0][0], None
    logs = [(t - start, math.log(g)) for t, g in run]
    for b in BENDS:
        for d in RATES:
            drop = [-math.log(1 + b * d * t) / b for t, _ in logs]
            top = sum(y - x for (_, y), x in zip(logs, drop)) / len(logs)
            miss = sum((y - x - top) ** 2 for (_, y), x in zip(logs, drop))
            if best is None or miss < best[0]:
                best = miss, b, d, top
    _, b, d, top = best
    return [math.exp(top - math.log(1 + b * d * (k - start)) / b) for k in range(1, ahead + 1)]


def traits(run: list[tuple[int, float]]) -> tuple[float, float, float, float]:
    """Size, yearly trend, unsteadiness, and how the last year compares with the last three."""
    logs = [(t, math.log(g)) for t, g in run]
    mt, my = sum(t for t, _ in logs) / len(logs), sum(y for _, y in logs) / len(logs)
    slope = sum((t - mt) * (y - my) for t, y in logs) / sum((t - mt) ** 2 for t, _ in logs)
    level = median(g for _, g in run[-3:])
    rough = math.sqrt(sum((y - my - slope * (t - mt)) ** 2 for t, y in logs) / len(logs))
    return math.log(level), slope, rough, math.log(run[-1][1] / level)


def base(run: list[tuple[int, float]]) -> list[float]:
    """Halfway, on a log scale, between the decline curve and staying at the recent level."""
    level = median(g for _, g in run[-3:])
    return [math.sqrt(a * level) for a in arps(run)]
