"""M5: store concentration, same stretch (January 1 to October 30) (issue #10).

Each test compares the app's answer with an independent answer: every store's
total pulled with a plain query, then ranked and added up in pandas.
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


def independent(engine, year):
    """Ranked store totals for one year: (sorted dollars, total dollars)."""
    with engine.connect() as conn:
        df = pd.read_sql(text(STORE_TOTALS), conn, params={"year": year})
    ranked = df["sales"].sort_values(ascending=False).reset_index(drop=True)
    return ranked, ranked.sum()


def by_year(engine):
    return metrics.store_concentration(engine).set_index("year")


def test_ac12_top10_share_reconciles(engine):
    df = by_year(engine)
    assert list(df.index) == YEARS
    for year in YEARS:
        ranked, total = independent(engine, year)
        assert df.loc[year, "top10_share"] == pytest.approx(ranked.head(10).sum() / total, abs=1e-9)
    # The figures the spec states: 15.10%, 14.51%, 14.99%, 14.96%.
    assert list(df["top10_share"]) == pytest.approx([0.1510, 0.1451, 0.1499, 0.1496], abs=0.00005)


def test_ac13_top_decile_share_reconciles(engine):
    df = by_year(engine)
    for year in YEARS:
        ranked, total = independent(engine, year)
        n = math.ceil(len(ranked) / 10)  # the top 10% of stores, rounded up
        assert df.loc[year, "top_decile_stores"] == n
        assert df.loc[year, "top_decile_share"] == pytest.approx(ranked.head(n).sum() / total, abs=1e-9)
    # The figures the spec states: 208, 214, 221, 224 stores holding 58.51%, 58.11%, 58.93%, 59.20%.
    assert list(df["top_decile_stores"]) == [208, 214, 221, 224]
    assert list(df["top_decile_share"]) == pytest.approx([0.5851, 0.5811, 0.5893, 0.5920], abs=0.00005)
