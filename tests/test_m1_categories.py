"""M1: net sales and share by category, plus the period total (issue #6).

Each test compares the app's answer with an independent SQL answer, or with
the figures the spec's acceptance criteria state.
"""

import pytest

from dashboard import metrics
from tests.conftest import scalar

YEARS = [None, 2023, 2024, 2025, 2026]  # None = All years

INDEPENDENT_TOTAL = """
    SELECT COALESCE(SUM(sale_dollars), 0) FROM sales
    WHERE (CAST(:year AS int) IS NULL OR EXTRACT(year FROM ordered_on) = :year)
"""


def test_ac1_top10_categories(engine):
    top = metrics.category_sales(engine, None).head(10)
    assert len(top) == 10
    assert list(top["category_name"][:3]) == [
        "AMERICAN VODKAS",
        "CANADIAN WHISKIES",
        "STRAIGHT BOURBON WHISKIES",
    ]
    assert top.loc[0, "sales"] == pytest.approx(252.9e6, rel=0.001)
    assert top.loc[0, "share"] == pytest.approx(0.152, abs=0.0005)
    assert top.loc[1, "share"] == pytest.approx(0.111, abs=0.0005)
    assert top.loc[2, "share"] == pytest.approx(0.091, abs=0.0005)


def test_ac2_top_categories_2025(engine):
    top = metrics.category_sales(engine, 2025).head(3)
    assert list(top["category_name"]) == [
        "AMERICAN VODKAS",
        "CANADIAN WHISKIES",
        "STRAIGHT BOURBON WHISKIES",
    ]
    assert list(top["sales"]) == pytest.approx([64.9e6, 45.8e6, 40.0e6], rel=0.002)


@pytest.mark.parametrize("year", YEARS)
def test_ac3_categories_reconcile(engine, year):
    df = metrics.category_sales(engine, year)
    # Every category figure equals an independent SUM for the same period.
    for name, sales in zip(df["category_name"], df["sales"]):
        if name == "Uncategorized":
            sql = """SELECT COALESCE(SUM(sale_dollars), 0) FROM sales
                     WHERE category_code IS NULL
                       AND (CAST(:year AS int) IS NULL OR EXTRACT(year FROM ordered_on) = :year)"""
            expected = scalar(engine, sql, {"year": year})
        else:
            sql = """SELECT COALESCE(SUM(s.sale_dollars), 0) FROM sales s
                     JOIN category c USING (category_code)
                     WHERE c.category_name = :name
                       AND (CAST(:year AS int) IS NULL OR EXTRACT(year FROM s.ordered_on) = :year)"""
            expected = scalar(engine, sql, {"year": year, "name": name})
        assert sales == pytest.approx(float(expected), abs=0.01)
    # The categories add up to the period total, and shares add up to 100%.
    total = float(scalar(engine, INDEPENDENT_TOTAL, {"year": year}))
    assert df["sales"].sum() == pytest.approx(total, abs=0.01)
    assert df["share"].sum() == pytest.approx(1.0, abs=1e-6)
    assert "Uncategorized" in set(df["category_name"]) or year is not None


@pytest.mark.parametrize("year", YEARS)
def test_ac19_period_total_reconciles(engine, year):
    expected = float(scalar(engine, INDEPENDENT_TOTAL, {"year": year}))
    assert metrics.period_total(engine, year) == pytest.approx(expected, abs=0.01)
