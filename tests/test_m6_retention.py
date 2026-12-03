"""M6: 2023 top-store retention, same stretch (January 1 to October 30) (issue #11).

Each test compares the app's answer with an independent answer: every store's
total pulled with a plain query, then ranked and followed forward in pandas.
"""

import math

import pandas as pd
import pytest
from sqlalchemy import text

from dashboard import metrics

YEARS = [2023, 2024, 2025, 2026]

# One total per store per year, with plain date ranges (no app code involved).
STORE_TOTALS = """
    SELECT store_no, SUM(sale_dollars)::float8 AS sales
    FROM sales
    WHERE ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
    GROUP BY store_no
"""


def store_totals(engine, year):
    with engine.connect() as conn:
        return pd.read_sql(text(STORE_TOTALS), conn, params={"year": year})


def independent_group(engine):
    """The 2023 top 10% of stores (rounded up): their rows from the 2023 stretch."""
    df = store_totals(engine, 2023)
    n = math.ceil(len(df) / 10)
    return df.sort_values(["sales", "store_no"], ascending=[False, True]).head(n)


def by_year(engine):
    return metrics.store_retention(engine).set_index("year")


def test_ac14_2023_group_reconciles(engine):
    df = by_year(engine)
    group = independent_group(engine)
    assert df.loc[2023, "active_stores"] == len(group)
    assert df.loc[2023, "group_sales"] == pytest.approx(group["sales"].sum(), abs=0.01)
    # The figures the spec states: 208 stores with $213.16M.
    assert df.loc[2023, "active_stores"] == 208
    assert df.loc[2023, "group_sales"] == pytest.approx(213.16e6, abs=5_000)


def test_ac15_retention_reconciles(engine):
    df = by_year(engine)
    assert list(df.index) == YEARS
    group = independent_group(engine)
    base = group["sales"].sum()
    for year in YEARS:
        totals = store_totals(engine, year)
        kept = totals[totals["store_no"].isin(group["store_no"])]
        assert df.loc[year, "active_stores"] == len(kept)
        assert df.loc[year, "group_sales"] == pytest.approx(kept["sales"].sum(), abs=0.01)
        assert df.loc[year, "pct_of_2023"] == pytest.approx(kept["sales"].sum() / base, abs=1e-9)
    # The figures the spec states for 2024, 2025 and 2026.
    later = df.loc[[2024, 2025, 2026]]
    assert list(later["active_stores"]) == [205, 200, 197]
    assert list(later["group_sales"]) == pytest.approx([206.47e6, 195.07e6, 185.19e6], abs=5_000)
    assert list(later["pct_of_2023"]) == pytest.approx([0.969, 0.915, 0.869], abs=0.0005)
