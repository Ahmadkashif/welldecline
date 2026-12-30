import argparse
import csv
import json
import sys
from pathlib import Path

from . import demo
from .curve import AHEAD, LONGEST, NEED, SMALLEST, recent
from .similar import forecast, saved


def read_wells(path: Path) -> dict[str, dict[int, float]]:
    """CSV with well, year and gas (Mcf). A blank gas cell means not reported and is left out."""
    wells = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for need in ("well", "year", "gas"):
            if need not in (reader.fieldnames or []):
                raise ValueError(f"{path}: missing column {need}")
        for n, r in enumerate(reader, 2):
            try:
                year, gas = int(r["year"]), float(r["gas"]) if r["gas"].strip() else None
            except (AttributeError, TypeError, ValueError):
                raise ValueError(f"{path} line {n}: year must be whole and gas a number") from None
            if gas is not None and not 0 <= gas < float("inf"):
                raise ValueError(f"{path} line {n}: gas cannot be negative or endless")
            years = wells.setdefault(r["well"], {})
            if year in years:
                raise ValueError(f"{path} line {n}: {r['well']} has {year} twice")
            years[year] = gas
    if not wells:
        raise ValueError(f"{path}: no wells")
    return {w: {y: g for y, g in years.items() if g is not None} for w, years in wells.items()}


def look(name: str, years: dict[int, float]) -> dict:
    """Was the last year in the usual range, and what are the next five years likely to give?"""
    table = saved()
    out = {"well": name, "last_year": max(years, default=None), "answer": "not enough history", "next": None}
    if not years:
        return out
    last = out["last_year"]
    before = recent({y: g for y, g in years.items() if y < last}, last - 1)
    if before:
        f = forecast(before, table, table["asked_95"])["years"][0]
        out |= {"gas": years[last], "expected": f, "answer": "low" if years[last] < f["low"] else "high" if years[last] > f["high"] else "usual"}
    run = recent(years, last)
    if run:
        out["next"] = forecast(run, table, table["asked_80"])
    return out


def show(results: list[dict]) -> None:
    print("well         last year        gas   usual range         answer              next five years, Mcf")
    for r in sorted(results, key=lambda r: ("low", "high", "usual", "not enough history").index(r["answer"])):
        usual = f"{r['expected']['low']:,.0f} to {r['expected']['high']:,.0f}" if "expected" in r else ""
        gas = f"{r['gas']:,.0f}" if "gas" in r else ""
        t = r["next"] and r["next"]["total"]
        ahead = f"{t['middle']:,.0f} ({t['low']:,.0f} to {t['high']:,.0f})" if t else "no forecast"
        print(f"{r['well']:<12} {r['last_year'] or '':<9} {gas:>10}   {usual:<18}  {r['answer']:<18}  {ahead}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="welldecline", description="Five-year gas forecasts with ranges, and wells that broke their pattern.")
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("forecast", help="forecast the wells in a CSV", description=(
        f"Needs {NEED} unbroken producing years (uses up to {LONGEST}) and at least {SMALLEST} Mcf a year. Looks {AHEAD} years ahead."))
    f.add_argument("file", type=Path, help="CSV with well, year, gas")
    f.add_argument("--json", action="store_true")
    s = sub.add_parser("study", help="rerun the comparison on data/ny.csv")
    s.add_argument("--data", type=Path, default=Path("data/ny.csv"))
    d = sub.add_parser("demo", help="offline demo, writes a page")
    d.add_argument("--out", type=Path, default=Path("demo/index.html"))
    args = p.parse_args(argv)
    try:
        if args.command == "forecast":
            results = [look(w, years) for w, years in read_wells(args.file).items()]
            print(json.dumps(results, indent=1)) if args.json else show(results)
        elif args.command == "study":
            if not args.data.exists():
                raise ValueError(f"{args.data} not found; run scripts/fetch.sh first")
            from .study import run_all
            result, table = run_all(args.data)
            Path("study").mkdir(exist_ok=True)
            Path("study/results.json").write_text(json.dumps(result, indent=1) + "\n")
            (Path(__file__).parent / "table.json").write_text(json.dumps(table, separators=(",", ":")) + "\n")
            print(json.dumps(result["test"], indent=1))
        else:
            demo.write(args.out)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0
