"""Screen 4, "Gaining and slipping" (issue #17).

Each test opens the real app, picks Screen 4, reads what is on screen, and
compares it with an independent SQL answer and with the figures the spec's
acceptance criteria state. The independent queries add up by category code
first, with plain date ranges, and only then look up the names: a different
road from the SQL in dashboard/metrics.py.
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
SCREEN = "4. Gaining and slipping"
YEARS = [2023, 2024, 2025, 2026]

STRETCH_TOTAL = """
    SELECT SUM(sale_dollars) FROM sales
    WHERE ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""

# Each category's same-stretch dollars in 2025 and 2026, by code first.
CATEGORY_CHANGE_SQL = """
    WITH by_code AS (
        SELECT category_code,
               SUM(sale_dollars) FILTER (WHERE ordered_on BETWEEN '2025-01-01' AND '2025-10-30') AS y2025,
               SUM(sale_dollars) FILTER (WHERE ordered_on BETWEEN '2026-01-01' AND '2026-10-30') AS y2026
        FROM sales
        WHERE ordered_on BETWEEN '2025-01-01' AND '2025-10-30'
           OR ordered_on BETWEEN '2026-01-01' AND '2026-10-30'
        GROUP BY category_code
    )
    SELECT COALESCE(c.category_name, 'Uncategorized') AS name,
           (COALESCE(SUM(b.y2026), 0) - COALESCE(SUM(b.y2025), 0))::float8 AS change
    FROM by_code b
    LEFT JOIN category c USING (category_code)
    GROUP BY 1
"""

# The 10 biggest categories over all years (AC-1), by code first.
TOP10_SQL = """
    WITH by_code AS (
        SELECT category_code, SUM(sale_dollars) AS sales
        FROM sales WHERE category_code IS NOT NULL GROUP BY category_code
    )
    SELECT c.category_name AS name
    FROM by_code b JOIN category c USING (category_code)
    GROUP BY c.category_name
    ORDER BY SUM(b.sales) DESC
    LIMIT 10
"""

CATEGORY_YEAR_SQL = """
    SELECT SUM(s.sale_dollars)::float8
    FROM sales s JOIN category c USING (category_code)
    WHERE c.category_name = :name
      AND s.ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""


# ------------------------------------------------------------ reading the screen

@pytest.fixture(scope="module")
def app() -> AppTest:
    """Run the app once and pick Screen 4 from the screen menu."""
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    assert not at.exception, [e.message for e in at.exception]
    at.sidebar.radio[0].set_value(SCREEN).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def tile(app: AppTest, label_start: str):
    found = [m for m in app.metric if m.label.lower().startswith(label_start)]
    assert len(found) == 1, f"No single tile labeled '{label_start}...' on Screen 4"
    return found[0]


def headlines(app: AppTest) -> list[str]:
    return [s.value.replace(r"\$", "$") for s in app.subheader]


def captions(app: AppTest) -> list[str]:
    return [c.value.replace(r"\$", "$") for c in app.caption]


def _numbers(values) -> list[float]:
    # Plotly may pack a column of numbers as base64 instead of a plain list.
    if isinstance(values, dict):
        values = np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"])
    return [float(v) for v in values]


def charts_on(app: AppTest) -> list[dict]:
    drawn = app.get("plotly_chart")
    assert len(drawn) == 2, f"Screen 4 should draw 2 charts, found {len(drawn)}"
    return [json.loads(chart.proto.spec) for chart in drawn]


def bars(app: AppTest) -> list[tuple[str, float, str]]:
    """(label, change, color) for each bar of the gains-and-losses chart, biggest gain first."""
    trace = charts_on(app)[0]["data"][0]
    assert trace.get("orientation") == "h", "The gains-and-losses chart is horizontal bars"
    rows = zip(trace["y"], _numbers(trace["x"]), trace["marker"]["color"])
    return sorted(rows, key=lambda row: row[1], reverse=True)


def trend_lines(app: AppTest) -> list[dict]:
    return charts_on(app)[1]["data"]


def changes(engine):
    return metrics.read_sql(engine, CATEGORY_CHANGE_SQL).sort_values("change", ascending=False)


# ------------------------------------------------------------ the tests

def test_ac16_screen4_gains(app, engine):
    expected = changes(engine).head(5)
    shown = bars(app)
    assert len(shown) == 10, "The chart shows the 5 biggest gains and the 5 biggest losses"
    gains = shown[:5]
    for (label, dollars, color), name, change in zip(gains, expected["name"], expected["change"]):
        assert label.upper() == name.upper()
        assert dollars == pytest.approx(change, abs=0.01)
        assert color == charts.ACCENT, f"{label} is a gain, so it takes the accent color"
    # The figures the spec states.
    assert list(expected["name"]) == [
        "AMERICAN SCHNAPPS", "STRAIGHT BOURBON WHISKIES", "SCOTCH WHISKIES",
        "AMERICAN CORDIALS & LIQUEUR", "CANADIAN WHISKIES",
    ]
    assert [round(d) for _, d, _ in gains] == [715_940, 353_290, 327_336, 324_675, 218_799]
    # The biggest gainer has its own tile and leads the section headline.
    top = gains[0]
    assert tile(app, "biggest gain").value == charts.fmt(top[1], "money")
    assert top[0].lower() in tile(app, "biggest gain").label.lower()
    assert any(top[0].lower() in h.lower() and charts.fmt(top[1], "money") in h for h in headlines(app))


def test_ac17_screen4_losses(app, engine):
    expected = changes(engine).tail(5).iloc[::-1]  # biggest loss first
    losses = bars(app)[5:][::-1]
    for (label, dollars, color), name, change in zip(losses, expected["name"], expected["change"]):
        assert label.upper() == name.upper()
        assert dollars == pytest.approx(change, abs=0.01)
        assert color == charts.NEGATIVE, f"{label} is a loss, so it is red"
    # The figures the spec states.
    assert list(expected["name"]) == [
        "TEMPORARY & SPECIALTY PACKAGES", "100% AGAVE TEQUILA", "AMERICAN VODKAS",
        "COCKTAILS/RTD", "TENNESSEE WHISKIES",
    ]
    assert [round(d) for _, d, _ in losses] == [-1_308_536, -1_108_445, -683_723, -489_186, -478_634]
    worst = losses[0]
    assert tile(app, "biggest loss").value == charts.fmt(worst[1], "money")
    assert worst[0].lower() in tile(app, "biggest loss").label.lower()
    assert any(worst[0].lower() in h.lower() and charts.fmt(abs(worst[1]), "money") in h
               for h in headlines(app))


def test_ac18_screen4_trends(app, engine):
    top10 = list(metrics.read_sql(engine, TOP10_SQL)["name"])
    lines = trend_lines(app)
    assert sorted(t["name"].upper() for t in lines) == sorted(top10)
    yearly = {}
    for trace in lines:
        name = trace["name"].upper()
        years = [int(x) for x in _numbers(trace["x"])]
        assert years == YEARS, f"{name} should have one figure per year, 2023 to 2026"
        for year, dollars in zip(years, _numbers(trace["y"])):
            expected = scalar(engine, CATEGORY_YEAR_SQL, {"name": name, "year": year})
            assert dollars == pytest.approx(expected, abs=0.01), f"{name} {year}"
        yearly[name] = _numbers(trace["y"])

    # The headline names the one category whose trend is the story: of those
    # that moved the same way every year, the one that moved most since 2023.
    steady = {
        name: values[-1] - values[0]
        for name, values in yearly.items()
        if all(b > a for a, b in zip(values, values[1:])) or all(b < a for a, b in zip(values, values[1:]))
    }
    story = max(steady, key=lambda name: abs(steady[name]))
    accent = [t["name"] for t in lines if t["line"]["color"] == charts.ACCENT]
    assert [a.upper() for a in accent] == [story], "The headline category is the one accent line"
    assert any(accent[0].lower() in h.lower() and charts.fmt(abs(steady[story]), "money") in h
               for h in headlines(app)[1:])


def test_ac19_screen4_total(app, engine):
    now = scalar(engine, STRETCH_TOTAL, {"year": 2026})
    before = scalar(engine, STRETCH_TOTAL, {"year": 2025})
    words = " ".join(captions(app))
    assert charts.fmt(now, "money") in words, "Screen 4 does not show the 2026 same-stretch total"
    assert charts.fmt(before, "money") in words, "Screen 4 does not show the 2025 same-stretch total"
    # The net change tile is the difference of the two totals, and the
    # category changes add up to it (no two screens can disagree).
    assert tile(app, "net change").value == charts.fmt(now - before, "money")
    assert changes(engine)["change"].sum() == pytest.approx(float(now - before), abs=0.01)


def test_screen4_tiles_compare_with_2025(app, engine):
    # design.md: every headline number is shown against a comparison.
    sql = """
        SELECT SUM(s.sale_dollars)::float8
        FROM sales s LEFT JOIN category c USING (category_code)
        WHERE COALESCE(c.category_name, 'Uncategorized') = :name
          AND s.ordered_on BETWEEN '2025-01-01' AND '2025-10-30'
    """
    ranked = changes(engine)
    for label, row in (("biggest gain", ranked.iloc[0]), ("biggest loss", ranked.iloc[-1])):
        before = scalar(engine, sql, {"name": row["name"]})
        assert tile(app, label).delta == charts.fmt_change(row["change"] / before) + " vs 2025"
    now, before = (scalar(engine, STRETCH_TOTAL, {"year": year}) for year in (2026, 2025))
    assert tile(app, "net change").delta == charts.fmt_change((now - before) / before) + " vs 2025"
