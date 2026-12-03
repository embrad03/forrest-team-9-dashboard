"""M8: category trend by year, same stretch (January 1 to October 30) (issue #13).

The 10 categories are the All years top 10 from M1. Each yearly figure is
compared with an independent SUM written with plain date ranges.
"""

import pandas as pd
import pytest
from sqlalchemy import text

from dashboard import metrics

YEARS = [2023, 2024, 2025, 2026]

# The 10 largest categories over all years, ranked by a separate query.
TOP10_ALL_YEARS = """
    SELECT c.category_name
    FROM sales s JOIN category c USING (category_code)
    GROUP BY c.category_name
    ORDER BY SUM(s.sale_dollars) DESC
    LIMIT 10
"""

# Stretch sales per category for one year, with plain date ranges.
STRETCH_BY_CATEGORY = """
    SELECT c.category_name, SUM(s.sale_dollars)::float8 AS sales
    FROM sales s JOIN category c USING (category_code)
    WHERE s.ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
    GROUP BY c.category_name
"""


def query(engine, sql, params=None):
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def test_ac18_category_trend_reconciles(engine):
    df = metrics.category_trend(engine)
    top10 = list(query(engine, TOP10_ALL_YEARS)["category_name"])

    # The 10 largest categories from AC-1, each with one figure per year.
    assert len(df) == 40
    assert list(df["category_name"].drop_duplicates()) == top10
    for name in top10:
        assert list(df.loc[df["category_name"] == name, "year"]) == YEARS

    # Each figure equals an independent SUM(sale_dollars) for that category and year.
    for year in YEARS:
        expected = query(engine, STRETCH_BY_CATEGORY, {"year": year}).set_index("category_name")["sales"]
        shown = df[df["year"] == year].set_index("category_name")["sales"]
        for name in top10:
            assert shown[name] == pytest.approx(expected[name], abs=0.01)
