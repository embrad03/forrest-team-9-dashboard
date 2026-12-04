"""Screen 2, "Are we growing?" (issue #15).

Each test opens the real app, picks Screen 2, reads what is on screen, and
compares it with an independent SQL answer and with the figures the spec's
acceptance criteria state. The independent queries use plain date ranges and
add up by store before looking up counties: a different road from the SQL in
dashboard/metrics.py.
"""

import base64
import json
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from dashboard import charts, metrics
from tests.conftest import scalar

APP = Path(__file__).resolve().parent.parent / "streamlit_app.py"
SCREEN = "2. Are we growing?"
YEARS = [2023, 2024, 2025, 2026]

STRETCH_TOTAL = """
    SELECT SUM(sale_dollars) FROM sales
    WHERE ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""

# Each county's same-stretch dollars in 2026 minus 2025, by store first.
COUNTY_CHANGE_SQL = """
    WITH by_store AS (
        SELECT store_no,
               COALESCE(SUM(sale_dollars) FILTER (WHERE ordered_on >= '2026-01-01'), 0)
             - COALESCE(SUM(sale_dollars) FILTER (WHERE ordered_on <= '2025-10-30'), 0) AS change
        FROM sales
        WHERE ordered_on BETWEEN '2025-01-01' AND '2025-10-30'
           OR ordered_on BETWEEN '2026-01-01' AND '2026-10-30'
        GROUP BY store_no
    )
    SELECT c.county_name AS name, SUM(b.change)::float8 AS change
    FROM by_store b
    LEFT JOIN store st USING (store_no)
    LEFT JOIN county c USING (county_fips)
    GROUP BY c.county_name
    ORDER BY change
"""


# ------------------------------------------------------------ reading the screen

@pytest.fixture(scope="module")
def app() -> AppTest:
    """Run the app once and pick Screen 2 from the screen menu."""
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    at.sidebar.radio[0].set_value(SCREEN).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def tile(app: AppTest, label_start: str):
    found = [m for m in app.metric if m.label.lower().startswith(label_start)]
    assert len(found) == 1, f"No single tile labeled '{label_start}...' on Screen 2"
    return found[0]


def unescaped(text: str) -> str:
    return text.replace(r"\$", "$")


def headlines(app: AppTest) -> list[str]:
    return [unescaped(s.value) for s in app.subheader]


def captions(app: AppTest) -> list[str]:
    return [unescaped(c.value) for c in app.caption]


def _numbers(values) -> list[float]:
    # Plotly may pack a column of numbers as base64 instead of a plain list.
    if isinstance(values, dict):
        values = np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"])
    return [float(v) for v in values]


def charts_on(app: AppTest) -> list[dict]:
    drawn = app.get("plotly_chart")
    assert len(drawn) == 2, f"Screen 2 should draw 2 charts, found {len(drawn)}"
    return [json.loads(chart.proto.spec) for chart in drawn]


def yearly_line(app: AppTest) -> dict[int, float]:
    """Year -> dollars, as plotted on the first chart."""
    trace = charts_on(app)[0]["data"][0]
    return {int(x): y for x, y in zip(_numbers(trace["x"]), _numbers(trace["y"]))}


def point_labels(app: AppTest) -> list[str]:
    """Every piece of text written on the yearly line chart."""
    spec = charts_on(app)[0]
    words = [a.get("text", "") for a in spec["layout"].get("annotations", [])]
    for trace in spec["data"]:
        text = trace.get("text", [])
        words += [text] if isinstance(text, str) else [str(t) for t in text]
    return [unescaped(w) for w in words]


def county_bars(app: AppTest) -> list[tuple[str, float, str]]:
    """(county, change, color) for each bar of the second chart, biggest gain first."""
    trace = charts_on(app)[1]["data"][0]
    assert trace.get("orientation") == "h", "The county chart is horizontal bars"
    rows = zip(trace["y"], _numbers(trace["x"]), trace["marker"]["color"])
    return sorted(rows, key=lambda row: row[1], reverse=True)


def stretch_totals(engine) -> dict[int, float]:
    return {year: float(scalar(engine, STRETCH_TOTAL, {"year": year})) for year in YEARS}


def county_changes(engine):
    return metrics.read_sql(engine, COUNTY_CHANGE_SQL)  # biggest decline first


def signed_money(value: float) -> str:
    return ("+" if value >= 0 else "-") + charts.fmt(abs(value), "money")


# ------------------------------------------------------------ the tests

def test_ac7_screen2_sales(app, engine):
    expected = stretch_totals(engine)
    shown = yearly_line(app)
    assert list(shown) == YEARS, "One point per year, 2023 to 2026"
    for year in YEARS:
        assert shown[year] == pytest.approx(expected[year], abs=0.01), str(year)
    # The figures the spec states.
    assert [round(shown[y] / 1e6, 2) for y in YEARS] == [364.29, 364.40, 346.95, 340.42]
    assert tile(app, "2026").value == charts.fmt(expected[2026], "money")


def test_ac8_screen2_change(app, engine):
    totals = stretch_totals(engine)
    change = {y: totals[y] - totals[y - 1] for y in YEARS[1:]}
    pct = {y: totals[y] / totals[y - 1] - 1 for y in YEARS[1:]}
    # The figures the spec states.
    assert round(pct[2024] * 100, 2) == 0.03
    assert [round(pct[y] * 100, 1) for y in (2025, 2026)] == [-4.8, -1.9]
    assert [round(change[y] / 1e6, 2) for y in (2025, 2026)] == [-17.45, -6.54]

    # Each point from 2024 on is labeled with its change in dollars and percent.
    # 2024 takes two decimals: at one, its +0.03% would read as no change.
    percents = {2024: f"+{pct[2024]:.2%}", 2025: f"{pct[2025]:.1%}", 2026: f"{pct[2026]:.1%}"}
    labels = point_labels(app)
    for year, percent in percents.items():
        dollars = signed_money(change[year])
        assert any(dollars in w and percent in w for w in labels), f"{year}: {dollars}, {percent}"

    change_tile = tile(app, "change")
    assert change_tile.value == charts.fmt(pct[2026], "percent")
    assert charts.fmt(abs(change[2026]), "money") in unescaped(change_tile.delta)
    assert unescaped(change_tile.delta).startswith("-")
    assert charts.fmt(abs(change[2026]), "money") in unescaped(tile(app, "2026").delta)

    heads = headlines(app)
    falls = [charts.fmt(abs(pct[y]), "percent") for y in (2025, 2026)]
    assert any(all(f in h for f in falls) for h in heads), "A headline states both falls"
    assert heads and falls[1] in heads[0], "The screen's takeaway states this year's fall"


def test_ac10_screen2_county_counts(app, engine):
    expected = county_changes(engine)
    grew = int((expected["change"] > 0).sum())
    shrank = int((expected["change"] < 0).sum())
    totals = stretch_totals(engine)
    assert expected["name"].notna().all(), "Every sale belongs to a county"
    assert expected["change"].sum() == pytest.approx(totals[2026] - totals[2025], abs=0.01)
    # The figures the spec states.
    assert (grew, shrank) == (27, 72)
    assert round(float(expected["change"].sum()), 2) == -6_537_102.55

    value = tile(app, "counties that shrank").value
    assert value == f"{shrank} of {len(expected)}"
    assert any(f"{grew} counties grew" in h and f"{shrank} shrank" in h for h in headlines(app))

    # The chart: the 10 biggest decliners (red) and 10 biggest gainers (accent).
    shown = county_bars(app)
    assert len(shown) == 20
    wanted = list(expected.tail(10).iloc[::-1].itertuples())    # gainers, biggest first
    wanted += list(expected.head(10).iloc[::-1].itertuples())   # decliners, biggest last
    for (label, dollars, color), row in zip(shown, wanted):
        assert label.upper() == row.name.upper()
        assert dollars == pytest.approx(row.change, abs=0.01)
        assert color == (charts.ACCENT if row.change > 0 else charts.NEGATIVE), label


def test_ac11_screen2_dallas(app, engine):
    expected = county_changes(engine)
    net = expected["change"].sum()
    declines = expected[expected["change"] < 0]["change"]  # biggest first
    needed = int((declines.cumsum() > net / 2).sum()) + 1
    worst = expected.iloc[0]
    # The figures the spec states.
    assert needed == 1
    assert worst["name"].upper() == "DALLAS"
    assert round(worst["change"] / 1e6, 2) == -3.39
    assert worst["change"] / net > 0.5

    assert tile(app, "counties making").value == str(needed)
    heads = headlines(app)
    assert heads and "Dallas" in heads[0] and "more than half" in heads[0]
    dollars = charts.fmt(worst["change"], "money")
    assert any("Dallas" in h and dollars in h and "half" in h for h in heads)
    label, change, _ = county_bars(app)[-1]
    assert label.upper() == "DALLAS" and change == pytest.approx(worst["change"], abs=0.01)


def test_ac19_screen2_total(app, engine):
    totals = stretch_totals(engine)
    words = " ".join(captions(app))
    for year in YEARS:
        assert yearly_line(app)[year] == pytest.approx(totals[year], abs=0.01)
    for year in (2025, 2026):
        assert charts.fmt(totals[year], "money") in words, f"Screen 2 does not show the {year} total"
    assert tile(app, "2026").value == charts.fmt(totals[2026], "money")
    bars_total = county_changes(engine)["change"].sum()
    assert bars_total == pytest.approx(totals[2026] - totals[2025], abs=0.01)


# ------------------------------------------------------------ added after review (PR #36)

def test_screen2_yearly_sales_written(app, engine):
    """Each year's sales are written on its point, not only plotted."""
    totals = stretch_totals(engine)
    labels = point_labels(app)
    for year in YEARS:
        assert any(charts.fmt(totals[year], "money") in w for w in labels), str(year)


def test_screen2_county_caption_total(app, engine):
    """The county chart's caption states what all the county changes add up to."""
    expected = county_changes(engine)
    total = charts.fmt(expected["change"].sum(), "money")
    sentence = f"all {len(expected)} counties add up to {total}."
    assert any(sentence in c for c in captions(app))
