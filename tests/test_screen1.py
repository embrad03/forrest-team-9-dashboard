"""Screen 1, "Where revenue comes from", and the screen menu (issue #14).

Each test opens the real app, reads what is on screen, and compares it with an
independent SQL answer and with the figures the spec's acceptance criteria
state. The independent queries add up to the same figures by a different road
from the functions in dashboard/metrics.py.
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

SCREENS = [
    "1. Where revenue comes from",
    "2. Are we growing?",
    "3. Reliance on big stores",
    "4. Gaining and slipping",
]

TOTAL_SQL = "SELECT SUM(sale_dollars) FROM sales"

# The same total reached through every line's store and county, so a line
# that belongs to no county would show up as a gap.
TOTAL_BY_STORE_SQL = """
    WITH by_store AS (
        SELECT store_no, SUM(sale_dollars) AS sales FROM sales GROUP BY store_no
    )
    SELECT SUM(b.sales) FROM by_store b
    JOIN store st USING (store_no)
    JOIN county co ON co.county_fips = st.county_fips
"""

# Add up by category code first, and only then look up the names.
TOP_CATEGORIES_SQL = """
    WITH by_code AS (
        SELECT category_code, SUM(sale_dollars) AS sales
        FROM sales GROUP BY category_code
    )
    SELECT COALESCE(c.category_name, 'Uncategorized') AS name,
           SUM(b.sales)::float8 AS sales
    FROM by_code b
    LEFT JOIN category c USING (category_code)
    GROUP BY 1
    ORDER BY sales DESC
    LIMIT 10
"""

# Add up by store first, and only then place each store in its county.
TOP_COUNTIES_SQL = """
    WITH by_store AS (
        SELECT store_no, SUM(sale_dollars) AS sales FROM sales GROUP BY store_no
    )
    SELECT co.county_name AS name, SUM(b.sales)::float8 AS sales
    FROM by_store b
    JOIN store st USING (store_no)
    JOIN county co ON co.county_fips = st.county_fips
    GROUP BY co.county_name
    ORDER BY sales DESC
    LIMIT 10
"""

UNCATEGORIZED_SQL = "SELECT SUM(sale_dollars) FROM sales WHERE category_code IS NULL"


def open_screen1() -> AppTest:
    """Run the app and pick Screen 1 from the screen menu."""
    app = AppTest.from_file(str(APP), default_timeout=120)
    app.run()
    assert not app.exception, [e.message for e in app.exception]
    menus = [radio for radio in app.sidebar.radio if list(radio.options) == SCREENS]
    assert menus, "The screen menu with the four screens is not in the sidebar"
    menus[0].set_value(SCREENS[0]).run()
    assert not app.exception, [e.message for e in app.exception]
    return app


def tile(app: AppTest, label_start: str) -> str:
    """The value shown on the headline-number tile whose label starts this way."""
    found = [m for m in app.metric if m.label.lower().startswith(label_start)]
    assert len(found) == 1, f"No single tile labeled '{label_start}...' on Screen 1"
    return found[0].value


def headlines(app: AppTest) -> list[str]:
    return [s.value.replace(r"\$", "$") for s in app.subheader]


def _numbers(values) -> list[float]:
    # Plotly may pack a column of numbers as base64 instead of a plain list.
    if isinstance(values, dict):
        values = np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"])
    return [float(v) for v in values]


def bars(app: AppTest, position: int) -> list[tuple[str, float]]:
    """(label, dollars) for each bar of a Screen 1 chart, largest first.

    position 0 is the category chart (question 1), 1 the county chart (question 2).
    """
    drawn = app.get("plotly_chart")
    assert len(drawn) == 2, f"Screen 1 should draw 2 charts, found {len(drawn)}"
    trace = json.loads(drawn[position].proto.spec)["data"][0]
    assert trace.get("orientation") == "h", "Screen 1 charts are horizontal bars"
    pairs = zip(trace["y"], _numbers(trace["x"]))
    return sorted(pairs, key=lambda pair: pair[1], reverse=True)


def check_top10(engine, shown: list[tuple[str, float]], sql: str) -> list:
    """Every bar equals the independent answer, with its share in the label."""
    expected = metrics.read_sql(engine, sql)
    total = float(scalar(engine, TOTAL_SQL))
    assert len(shown) == 10
    for (label, dollars), name, sales in zip(shown, expected["name"], expected["sales"]):
        assert label.upper().startswith(name.upper()), f"{label} is not {name}"
        assert f"{sales / total:.1%}" in label, f"{label} is missing its share"
        assert dollars == pytest.approx(sales, abs=0.01)
    return [(name, sales, sales / total) for name, sales in zip(expected["name"], expected["sales"])]


def test_ac1_screen1_categories(engine):
    shown = bars(open_screen1(), 0)
    top = check_top10(engine, shown, TOP_CATEGORIES_SQL)
    assert [name for name, _, _ in top[:3]] == [
        "AMERICAN VODKAS",
        "CANADIAN WHISKIES",
        "STRAIGHT BOURBON WHISKIES",
    ]
    assert shown[0][1] == pytest.approx(252.9e6, rel=0.001)
    for (label, _), share in zip(shown, ["15.2%", "11.1%", "9.1%"]):
        assert share in label


def test_ac4_screen1_counties(engine):
    shown = bars(open_screen1(), 1)
    top = check_top10(engine, shown, TOP_COUNTIES_SQL)
    assert [name for name, _, _ in top[:3]] == ["POLK", "LINN", "SCOTT"]
    assert shown[0][1] == pytest.approx(387.1e6, rel=0.001)
    for (label, _), share in zip(shown, ["23.3%", "8.5%", "6.3%"]):
        assert share in label


def test_ac19_screen1_total(engine):
    on_screen = tile(open_screen1(), "total sales")
    assert on_screen == charts.fmt(scalar(engine, TOTAL_SQL), "money")
    assert on_screen == charts.fmt(scalar(engine, TOTAL_BY_STORE_SQL), "money")


def test_ac1_screen1_top_category(engine):
    app = open_screen1()
    top = metrics.read_sql(engine, TOP_CATEGORIES_SQL).iloc[0]
    share = f"{top['sales'] / float(scalar(engine, TOTAL_SQL)):.1%}"
    assert share == "15.2%"
    assert tile(app, "top category") == share
    dollars = charts.fmt(top["sales"], "money")
    assert any(dollars in line and share in line for line in headlines(app)), (
        f"No headline states the top category's {dollars} and {share}"
    )


def test_ac4_screen1_top_county(engine):
    app = open_screen1()
    top = metrics.read_sql(engine, TOP_COUNTIES_SQL).iloc[0]
    share = f"{top['sales'] / float(scalar(engine, TOTAL_SQL)):.1%}"
    assert share == "23.3%"
    assert tile(app, "top county") == share
    dollars = charts.fmt(top["sales"], "money")
    assert any(dollars in line and share in line for line in headlines(app)), (
        f"No headline states the top county's {dollars} and {share}"
    )


def test_ac1_ac4_screen1_takeaway(engine):
    lines = headlines(open_screen1())
    assert lines, "Screen 1 has no takeaway sentence"
    # The screen opens with one sentence naming both leaders and their shares.
    takeaway = lines[0]
    for words in ("vodka", "15.2%", "polk", "23.3%"):
        assert words in takeaway.lower(), f"The takeaway is missing {words}: {takeaway}"


def test_ac3_screen1_uncategorized(engine):
    expected = scalar(engine, UNCATEGORIZED_SQL)
    assert tile(open_screen1(), "uncategorized") == charts.fmt(expected, "money")


def test_screen1_period_dates(engine):
    # The dates in the captions, found by sorting rather than MIN and MAX.
    ends = [
        scalar(engine, f"SELECT ordered_on FROM sales ORDER BY ordered_on {way} LIMIT 1")
        for way in ("ASC", "DESC")
    ]
    period = " to ".join(f"{day:%B} {day.day}, {day.year}" for day in ends)
    captions = [c.value for c in open_screen1().caption]
    assert len([c for c in captions if period in c]) == 3, captions
