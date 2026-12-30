"""Offline demo: twelve made-up wells, then the saved study."""

import json
import math
import random
from pathlib import Path

from . import cli
from .similar import saved

ROOT = Path(__file__).resolve().parents[2]
LAST = 2024


def made_up(seed: int = 41) -> dict[str, dict[int, float]]:
    """Hyperbolic decline with noise. Three wells get a planted change in the last year or two."""
    rng, wells = random.Random(seed), {}
    for i in range(12):
        start, rate, bend, noise = rng.uniform(900, 9000), rng.uniform(0.05, 0.3), rng.uniform(0.3, 1.2), rng.uniform(0.03, 0.12)
        first = LAST - rng.randint(9, 14)
        wells[f"Demo {i + 1:02d}"] = {y: round(start / (1 + bend * rate * (y - first)) ** (1 / bend) * math.exp(rng.gauss(0, noise)))
                                      for y in range(first, LAST + 1)}
    wells["Demo 04"][LAST] = round(wells["Demo 04"][LAST] * 0.2)   # sudden loss
    wells["Demo 09"][LAST] = round(wells["Demo 09"][LAST] * 4)     # reworked, or a reporting slip
    wells["Demo 11"][LAST] = 0                                     # stopped
    return wells


def write(out: Path) -> None:
    wells = made_up()
    results = [cli.look(name, years) for name, years in wells.items()]
    study = json.loads((ROOT / "study/results.json").read_text())
    data = {"wells": [r | {"history": sorted(wells[r["well"]].items())} for r in results], "study": study, "learned_from": saved()["learned_from"]}
    page = (Path(__file__).parent / "page.html").read_text()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/")))
    print("Twelve made-up wells. Demo 04, 09 and 11 have a planted change in", LAST)
    cli.show(results)
    test = study["test"]
    print(f"\nSaved study: {test['wells']:,} New York gas wells, five years forecast from the end of {test['from_end_of']}")
    for name, m in test["methods"].items():
        print(f"  {name}: missed by {m['miss_share_of_gas']:.1%} of the gas")
    print("\nwrote", out)
