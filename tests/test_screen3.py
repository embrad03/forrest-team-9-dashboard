"""Screen 3, "Reliance on big stores" (issue #16).

Each test opens the real app, picks Screen 3, reads what is on screen, and
compares it with an independent answer and with the figures the spec's
acceptance criteria state. The independent answer pulls every store's total
with plain date ranges, then ranks and follows the stores in pandas, a
different road from the SQL in dashboard/metrics.py.
"""

import base64
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import text
from streamlit.testing.v1 import AppTest

from dashboard import charts
from tests.conftest import scalar

APP = Path(__file__).resolve().parent.parent / "streamlit_app.py"
SCREEN = "3. Reliance on big stores"
YEARS = [2023, 2024, 2025, 2026]

# One total per store per year, with plain date ranges (no app code involved).
STORE_TOTALS = """
    SELECT store_no, SUM(sale_dollars)::float8 AS sales
    FROM sales
    WHERE ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
    GROUP BY store_no
"""

STRETCH_TOTAL = """
    SELECT SUM(sale_dollars) FROM sales
    WHERE ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""


# ------------------------------------------------------------ independent answers

def store_totals(engine, year) -> pd.DataFrame:
    with engine.connect() as conn:
        df = pd.read_sql(text(STORE_TOTALS), conn, params={"year": year})
    return df.sort_values(["sales", "store_no"], ascending=[False, True]).reset_index(drop=True)


def concentration(engine) -> dict:
    """{year: (top 10 share, top 10% store count, top 10% share)}."""
    out = {}
    for year in YEARS:
        df = store_totals(engine, year)
        total = df["sales"].sum()
        n = math.ceil(len(df) / 10)
        out[year] = (df["sales"].head(10).sum() / total, n, df["sales"].head(n).sum() / total)
    return out


def retention(engine) -> dict:
    """{year: (stores of the 2023 group still ordering, their dollars, % of 2023)}."""
    first = store_totals(engine, 2023)
    group = first.head(math.ceil(len(first) / 10))
    base = group["sales"].sum()
    out = {}
    for year in YEARS:
        df = store_totals(engine, year)
        kept = df[df["store_no"].isin(group["store_no"])]
        out[year] = (len(kept), kept["sales"].sum(), kept["sales"].sum() / base)
    return out


# ------------------------------------------------------------ reading the screen

@pytest.fixture(scope="module")
def app() -> AppTest:
    """Run the app once and pick Screen 3 from the screen menu."""
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    at.sidebar.radio[0].set_value(SCREEN).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def tile(app: AppTest, label_start: str):
    found = [m for m in app.metric if m.label.lower().startswith(label_start)]
    assert len(found) == 1, f"No single tile labeled '{label_start}...' on Screen 3"
    return found[0]


def change(fraction: float) -> str:
    """A change in share, written with its sign, as a tile shows it."""
    places = 2 if abs(fraction) < 0.001 else 1  # design.md: under 0.1% takes two decimals
    return ("+" if fraction >= 0 else "-") + f"{abs(fraction) * 100:.{places}f} points"


def headlines(app: AppTest) -> list[str]:
    return [s.value.replace(r"\$", "$") for s in app.subheader]


def captions(app: AppTest) -> list[str]:
    return [c.value.replace(r"\$", "$") for c in app.caption]


def _numbers(values) -> list[float]:
    # Plotly may pack a column of numbers as base64 instead of a plain list.
    if isinstance(values, dict):
        values = np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"])
    return [float(v) for v in values]


def lines(app: AppTest, position: int) -> dict[str, dict[int, float]]:
    """{line name: {year: value}} for a Screen 3 chart.

    position 0 is the share chart (question 5), 1 the 2023-group chart (question 6).
    """
    drawn = app.get("plotly_chart")
    assert len(drawn) == 2, f"Screen 3 should draw 2 charts, found {len(drawn)}"
    traces = json.loads(drawn[position].proto.spec)["data"]
    return {
        trace.get("name") or "": dict(zip((int(x) for x in _numbers(trace["x"])), _numbers(trace["y"])))
        for trace in traces
    }


def line_named(chart: dict, words: str) -> dict[int, float]:
    found = [values for name, values in chart.items() if name.lower() == words]
    assert len(found) == 1, f"No line named '{words}' in {list(chart)}"
    return found[0]


# ------------------------------------------------------------ the tests

def test_ac12_screen3_top10(app, engine):
    expected = concentration(engine)
    shown = line_named(lines(app, 0), "top 10 stores")
    assert sorted(shown) == YEARS
    for year in YEARS:
        assert shown[year] == pytest.approx(expected[year][0], abs=1e-9)
    # The figures the spec states: 15.10%, 14.51%, 14.99%, 14.96%.
    assert [shown[y] for y in YEARS] == pytest.approx([0.1510, 0.1451, 0.1499, 0.1496], abs=0.00005)
    # The tile shows the latest year against the year before.
    top10 = tile(app, "top 10 stores")
    assert top10.value == charts.fmt(expected[2026][0], "percent")
    assert top10.delta == change(expected[2026][0] - expected[2025][0]) + " vs 2025"


def test_ac13_screen3_top_decile(app, engine):
    expected = concentration(engine)
    shown = line_named(lines(app, 0), "top 10% of stores")
    for year in YEARS:
        assert shown[year] == pytest.approx(expected[year][2], abs=1e-9)
    # The figures the spec states: 58.51%, 58.11%, 58.93%, 59.20%.
    assert [shown[y] for y in YEARS] == pytest.approx([0.5851, 0.5811, 0.5893, 0.5920], abs=0.00005)
    decile = tile(app, "top 10% of stores")
    assert decile.value == charts.fmt(expected[2026][2], "percent")
    assert decile.delta == change(expected[2026][2] - expected[2025][2]) + " vs 2025"
    # How many stores make up the top 10% each year: 208, 214, 221, 224.
    counts = [expected[y][1] for y in YEARS]
    assert counts == [208, 214, 221, 224]
    words = " ".join(captions(app))
    assert all(f"{n:,}" in words for n in counts), "The store counts of the top 10% are not shown"
    # The takeaway opens the screen with the latest top-10% share.
    assert charts.fmt(expected[2026][2], "percent") in headlines(app)[0]


def test_ac14_screen3_group(app, engine):
    expected = retention(engine)
    stores, dollars, _ = expected[2023]
    assert stores == 208
    assert dollars == pytest.approx(213.16e6, abs=5_000)
    assert f"of {stores:,}" in tile(app, "2023 top stores still ordering").label
    words = " ".join(captions(app))
    assert charts.fmt(dollars, "money") in words, "The 2023 group's 2023 dollars are not shown"
    assert f"{stores:,} stores" in words


def test_ac15_screen3_retention(app, engine):
    expected = retention(engine)
    shown = lines(app, 1)
    assert len(shown) == 1, "The 2023-group chart is one line"
    shown = next(iter(shown.values()))
    assert sorted(shown) == YEARS
    for year in YEARS:
        assert shown[year] == pytest.approx(expected[year][2], abs=1e-9)
    # The figures the spec states for 2024, 2025 and 2026.
    later = [expected[y] for y in (2024, 2025, 2026)]
    assert [s for s, _, _ in later] == [205, 200, 197]
    assert [d for _, d, _ in later] == pytest.approx([206.47e6, 195.07e6, 185.19e6], abs=5_000)
    assert [p for _, _, p in later] == pytest.approx([0.969, 0.915, 0.869], abs=0.0005)
    # Tiles: stores still ordering in 2026, and their spend as a share of 2023.
    assert tile(app, "2023 top stores still ordering").value == "197"
    assert tile(app, "their spend").value == charts.fmt(expected[2026][2], "percent")
    # Each year's count of active stores is on screen, next to the chart.
    words = " ".join(captions(app))
    for year in YEARS:
        assert f"{expected[year][0]:,} ({year})" in words
    # The section headline states the 2026 share of 2023 dollars.
    assert any(charts.fmt(expected[2026][2], "percent") in line for line in headlines(app)[1:])


def test_ac19_screen3_total(app, engine):
    total = scalar(engine, STRETCH_TOTAL, {"year": 2026})
    assert any(charts.fmt(total, "money") in c for c in captions(app)), (
        "Screen 3 does not show the 2026 same-stretch total"
    )
