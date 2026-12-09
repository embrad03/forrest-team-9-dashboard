"""The Year dropdown on Screen 1 (issue #18).

Each test picks a year in the sidebar, reads what Screen 1 shows, and compares
it with independent SQL that uses plain date ranges, adding up by category
code (or by store) first and only then looking up the names: a different road
from the SQL in dashboard/metrics.py.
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
SCREEN = "1. Where revenue comes from"

# Dropdown choice -> (first day, last day) of the period it covers. 2026 ends
# with the data, on October 30.
CHOICES = {
    "2023": ("2023-01-01", "2023-12-31"),
    "2024": ("2024-01-01", "2024-12-31"),
    "2025": ("2025-01-01", "2025-12-31"),
    "2026 (to Oct 30)": ("2026-01-01", "2026-10-30"),
    "All years": ("2023-01-01", "2026-10-30"),
}
YEAR = {"2023": 2023, "2024": 2024, "2025": 2025, "2026 (to Oct 30)": 2026, "All years": None}

TOTAL_SQL = "SELECT SUM(sale_dollars)::float8 FROM sales WHERE ordered_on BETWEEN :start AND :end"

CATEGORIES_SQL = """
    WITH by_code AS (
        SELECT category_code, SUM(sale_dollars) AS sales
        FROM sales WHERE ordered_on BETWEEN :start AND :end
        GROUP BY category_code
    )
    SELECT COALESCE(c.category_name, 'Uncategorized') AS name, SUM(b.sales)::float8 AS sales
    FROM by_code b LEFT JOIN category c USING (category_code)
    GROUP BY 1 ORDER BY sales DESC
"""

COUNTIES_SQL = """
    WITH by_store AS (
        SELECT store_no, SUM(sale_dollars) AS sales
        FROM sales WHERE ordered_on BETWEEN :start AND :end
        GROUP BY store_no
    )
    SELECT co.county_name AS name, SUM(b.sales)::float8 AS sales
    FROM by_store b
    JOIN store st USING (store_no)
    JOIN county co ON co.county_fips = st.county_fips
    GROUP BY 1 ORDER BY sales DESC
"""

UNCATEGORIZED_SQL = """
    SELECT COALESCE(SUM(sale_dollars), 0)::float8 FROM sales
    WHERE category_code IS NULL AND ordered_on BETWEEN :start AND :end
"""

ENDS_SQL = """
    SELECT ordered_on FROM sales WHERE ordered_on BETWEEN :start AND :end
    ORDER BY ordered_on {way} LIMIT 1
"""


def period(choice):
    start, end = CHOICES[choice]
    return {"start": start, "end": end}


# ------------------------------------------------------------ reading the screen

def open_year(choice: str) -> AppTest:
    """Run the app, open Screen 1, and pick a year in the sidebar."""
    app = AppTest.from_file(str(APP), default_timeout=120)
    app.run()
    assert not app.exception, [e.message for e in app.exception]
    app.sidebar.radio[0].set_value(SCREEN).run()
    years = [box for box in app.sidebar.selectbox if box.label == "Year"]
    assert years, "Screen 1 has no Year dropdown in the sidebar"
    assert sorted(years[0].options) == sorted(CHOICES), years[0].options
    if choice != years[0].value:
        years[0].set_value(choice).run()
    assert not app.exception, [e.message for e in app.exception]
    return app


@pytest.fixture(scope="module")
def screens() -> dict[str, AppTest]:
    """Screen 1 as it looks for each dropdown choice, run once each."""
    return {choice: open_year(choice) for choice in CHOICES}


def tile(app: AppTest, label_start: str):
    found = [m for m in app.metric if m.label.lower().startswith(label_start)]
    assert len(found) == 1, f"No single tile labeled '{label_start}...' on Screen 1"
    return found[0]


def _numbers(values) -> list[float]:
    if isinstance(values, dict):
        values = np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"])
    return [float(v) for v in values]


def bars(app: AppTest, position: int) -> list[tuple[str, float]]:
    trace = json.loads(app.get("plotly_chart")[position].proto.spec)["data"][0]
    return sorted(zip(trace["y"], _numbers(trace["x"])), key=lambda pair: pair[1], reverse=True)


# ------------------------------------------------------------ the tests

def test_ac6_year_sets_both_lists(screens, engine):
    assert screens["All years"] is not None
    # The dropdown opens on All years.
    fresh = AppTest.from_file(str(APP), default_timeout=120)
    fresh.run()
    fresh.sidebar.radio[0].set_value(SCREEN).run()
    assert [b.value for b in fresh.sidebar.selectbox if b.label == "Year"] == ["All years"]

    for choice, app in screens.items():
        params = period(choice)
        total = scalar(engine, TOTAL_SQL, params)
        for position, sql in ((0, CATEGORIES_SQL), (1, COUNTIES_SQL)):
            expected = metrics.read_sql(engine, sql, params).head(10)
            shown = bars(app, position)
            assert len(shown) == 10, choice
            for (label, dollars), name, sales in zip(shown, expected["name"], expected["sales"]):
                assert label.upper().startswith(name.upper()), f"{choice}: {label} is not {name}"
                assert f"{sales / total:.1%}" in label, f"{choice}: {label} is missing its share"
                assert dollars == pytest.approx(sales, abs=0.01), f"{choice}: {label}"
        # Every caption names the period the lists cover, from the data's own dates.
        first, last = (
            scalar(engine, ENDS_SQL.format(way=way), params) for way in ("ASC", "DESC")
        )
        dates = f"{first:%B} {first.day}, {first.year} to {last:%B} {last.day}, {last.year}"
        assert len([c for c in app.caption if dates in c.value]) >= 3, (choice, dates)
    # 2026 stops on October 30, and All years covers 2023-01-02 to 2026-10-30.
    assert any("October 30, 2026" in c.value for c in screens["2026 (to Oct 30)"].caption)
    assert any("January 2, 2023 to October 30, 2026" in c.value for c in screens["All years"].caption)


def test_ac3_ac5_screen1_reconciles_each_year(screens, engine):
    for choice, app in screens.items():
        params = period(choice)
        total = scalar(engine, TOTAL_SQL, params)
        # Every category, Uncategorized included, and every county.
        for function, sql in ((metrics.category_sales, CATEGORIES_SQL), (metrics.county_sales, COUNTIES_SQL)):
            got = function(engine, YEAR[choice]).set_index(function(engine, YEAR[choice]).columns[0])
            expected = metrics.read_sql(engine, sql, params).set_index("name")
            assert sorted(got.index) == sorted(expected.index), choice
            for name, sales in expected["sales"].items():
                assert got.loc[name, "sales"] == pytest.approx(sales, abs=0.01), f"{choice}: {name}"
            assert got["sales"].sum() == pytest.approx(total, abs=0.01), choice
        assert tile(app, "uncategorized").value == charts.fmt(scalar(engine, UNCATEGORIZED_SQL, params), "money")


def test_ac19_screen1_total_each_year(screens, engine):
    for choice, app in screens.items():
        assert tile(app, "total sales").value == charts.fmt(scalar(engine, TOTAL_SQL, period(choice)), "money"), choice


def signed(value, kind):
    return ("+" if value >= 0 else "-") + charts.fmt(abs(value), kind)


def test_prior_year_tile_same_stretch_reconciles(screens, engine):
    # What each choice is compared with: the year before, and for 2026 (which
    # ends October 30) the same stretch of 2025. 2023 and All years have none.
    compared = {
        "2024": ("2023-01-01", "2023-12-31", "vs 2023"),
        "2025": ("2024-01-01", "2024-12-31", "vs 2024"),
        "2026 (to Oct 30)": ("2025-01-01", "2025-10-30", "vs 2025"),
    }
    for choice in ("2023", "All years"):
        for label in ("total sales", "top category", "top county"):
            assert not tile(screens[choice], label).delta, f"{choice} should show no comparison"

    for choice, (start, end, versus) in compared.items():
        app = screens[choice]
        now_p, before_p = period(choice), {"start": start, "end": end}
        now, before = scalar(engine, TOTAL_SQL, now_p), scalar(engine, TOTAL_SQL, before_p)
        delta = tile(app, "total sales").delta
        assert delta.startswith(signed(now - before, "money") + " " + versus), (choice, delta)

        for label, sql in (("top category", CATEGORIES_SQL), ("top county", COUNTIES_SQL)):
            this = metrics.read_sql(engine, sql, now_p).set_index("name")["sales"]
            that = metrics.read_sql(engine, sql, before_p).set_index("name")["sales"]
            leader = this.index[0]
            change = this[leader] / now - that[leader] / before
            shown = tile(app, label)
            assert shown.value == f"{this[leader] / now:.1%}", choice
            assert shown.delta.startswith(("+" if change >= 0 else "-") + f"{abs(change) * 100:.{2 if abs(change) < 0.001 else 1}f} points " + versus), (choice, label, shown.delta)


def test_uncategorized_tile_compares_with_prior_year(screens, engine):
    for choice in ("2023", "All years"):
        assert not tile(screens[choice], "uncategorized").delta, f"{choice} should show no comparison"
    compared = {
        "2024": ("2023-01-01", "2023-12-31", "vs 2023"),
        "2025": ("2024-01-01", "2024-12-31", "vs 2024"),
        "2026 (to Oct 30)": ("2025-01-01", "2025-10-30", "vs 2025"),
    }
    for choice, (start, end, versus) in compared.items():
        now = scalar(engine, UNCATEGORIZED_SQL, period(choice))
        change = now - scalar(engine, UNCATEGORIZED_SQL, {"start": start, "end": end})
        sign = "+" if change >= 0 else "-"
        # Written to the same precision as the tile's value (cents under $10).
        written = f"{abs(change):,.2f}" if abs(now) < 10 else f"{abs(change):,.0f}"
        assert tile(screens[choice], "uncategorized").delta == f"{sign}${written} {versus}", choice
