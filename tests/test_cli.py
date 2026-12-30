import json
import re
from pathlib import Path

import pytest

from welldecline.cli import main

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/made-up-wells.csv"


def test_planted_changes_are_the_only_flags(capsys):
    assert main(["forecast", str(EXAMPLE), "--json"]) == 0
    rows = {r["well"]: r for r in json.loads(capsys.readouterr().out)}
    assert {w: r["answer"] for w, r in rows.items() if r["answer"] != "usual"} == {"Demo 04": "low", "Demo 09": "high", "Demo 11": "low"}
    assert rows["Demo 11"]["next"] is None
    for r in rows.values():
        if r["next"]:
            assert len(r["next"]["years"]) == 5
            assert all(0 <= f["low"] <= f["middle"] <= f["high"] for f in [r["next"]["total"], *r["next"]["years"]])


def test_short_blank_and_token_wells_get_no_forecast(tmp_path, capsys):
    path = tmp_path / "w.csv"
    path.write_text("well,year,gas\nshort,2023,500\nshort,2024,400\nblank,2024,\n" + "".join(f"token,{y},1\n" for y in range(2015, 2025)))
    assert main(["forecast", str(path), "--json"]) == 0
    assert [(r["answer"], r["next"]) for r in json.loads(capsys.readouterr().out)] == [("not enough history", None)] * 3
    assert main(["forecast", str(path)]) == 0


@pytest.mark.parametrize("text, message", [
    ("well,year\n", "missing column gas"), ("well,year,gas\n", "no wells"), ("well,year,gas\nA,soon,1\n", "line 2"),
    ("well,year,gas\nA,2020,-1\n", "negative"), ("well,year,gas\nA,2020,nan\n", "negative or endless"), ("well,year,gas\nA,2020,1\nA,2020,2\n", "twice")])
def test_bad_files_are_errors(text, message, tmp_path, capsys):
    path = tmp_path / "bad.csv"
    path.write_text(text)
    assert main(["forecast", str(path)]) == 2
    assert message in capsys.readouterr().err


def test_study_without_data_says_what_to_do(tmp_path, capsys):
    assert main(["study", "--data", str(tmp_path / "none.csv")]) == 2
    assert "scripts/fetch.sh" in capsys.readouterr().err


def test_demo_page_is_self_contained(tmp_path):
    page = tmp_path / "index.html"
    assert main(["demo", "--out", str(page)]) == 0
    text = page.read_text()
    assert not re.search(r"(src|href)=|https?://", text) and "/*DATA*/null" not in text
    study = json.loads((ROOT / "study/results.json").read_text())
    assert f'"wells": {study["test"]["wells"]}' in text
