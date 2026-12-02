"""M3: same-stretch (January 1 to October 30) sales by year (issue #8).

Each test compares the app's answer with an independent SQL answer, and with
the figures the spec's acceptance criteria state.
"""

import pandas as pd
import pytest

from dashboard import metrics
from tests.conftest import scalar

YEARS = [2023, 2024, 2025, 2026]

# The app may pick the days by month and day; this check uses plain date ranges.
INDEPENDENT_STRETCH = """
    SELECT SUM(sale_dollars) FROM sales
    WHERE ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""

OCTOBER_31 = """
    SELECT COALESCE(SUM(sale_dollars), 0) FROM sales
    WHERE ordered_on = make_date(:year, 10, 31)
"""

# A second road: the whole calendar year, less everything after October 30.
FULL_YEAR_LESS_LATE_DAYS = """
    SELECT SUM(sale_dollars)
           - COALESCE(SUM(sale_dollars) FILTER (WHERE ordered_on > make_date(:year, 10, 30)), 0)
    FROM sales
    WHERE ordered_on >= make_date(:year, 1, 1)
      AND ordered_on < make_date(:year + 1, 1, 1)
"""


def by_year(engine):
    return metrics.stretch_sales(engine).set_index("year")


def independent_sales(engine):
    return {y: float(scalar(engine, INDEPENDENT_STRETCH, {"year": y})) for y in YEARS}


def test_ac7_stretch_sales_reconcile(engine):
    df = by_year(engine)
    assert list(df.index) == YEARS
    expected = independent_sales(engine)
    for year in YEARS:
        assert df.loc[year, "sales"] == pytest.approx(expected[year], abs=0.01)
    assert list(df["sales"]) == pytest.approx(
        [364.29e6, 364.40e6, 346.95e6, 340.42e6], abs=5_000
    )


def test_ac8_yoy_change(engine):
    df = by_year(engine)
    assert pd.isna(df.loc[2023, "change"])
    assert pd.isna(df.loc[2023, "change_pct"])
    # Every change figure equals the one worked out from the independent sums.
    expected = independent_sales(engine)
    for year in YEARS[1:]:
        change = expected[year] - expected[year - 1]
        assert df.loc[year, "change"] == pytest.approx(change, abs=0.01)
        assert df.loc[year, "change_pct"] == pytest.approx(change / expected[year - 1], abs=1e-9)
    # The figures the spec states.
    assert df.loc[2024, "change_pct"] == pytest.approx(0.0003, abs=0.00005)
    assert df.loc[2025, "change_pct"] == pytest.approx(-0.048, abs=0.0005)
    assert df.loc[2026, "change_pct"] == pytest.approx(-0.019, abs=0.0005)
    assert df.loc[2025, "change"] == pytest.approx(-17.45e6, abs=5_000)
    assert df.loc[2026, "change"] == pytest.approx(-6.54e6, abs=5_000)


def test_ac9_oct31_excluded(engine):
    df = by_year(engine)
    for year in [2023, 2024, 2025]:
        # There are October 31 sales to leave out, so this check means something.
        assert float(scalar(engine, OCTOBER_31, {"year": year})) != 0
        expected = float(scalar(engine, FULL_YEAR_LESS_LATE_DAYS, {"year": year}))
        assert df.loc[year, "sales"] == pytest.approx(expected, abs=0.01)
