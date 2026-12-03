"""M2: net sales and share by county (issue #7).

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

# A different road to a county's sales: first find the county's stores, then
# add up those stores' sales lines.
INDEPENDENT_COUNTY = """
    SELECT COALESCE(SUM(sale_dollars), 0) FROM sales
    WHERE store_no IN (
        SELECT st.store_no FROM store st
        JOIN county co ON co.county_fips = st.county_fips
        WHERE co.county_name = :name
    )
    AND (CAST(:year AS int) IS NULL OR EXTRACT(year FROM ordered_on) = :year)
"""


def test_ac4_top10_counties(engine):
    top = metrics.county_sales(engine, None).head(10)
    assert len(top) == 10
    assert list(top["county_name"][:3]) == ["POLK", "LINN", "SCOTT"]
    assert top.loc[0, "sales"] == pytest.approx(387.1e6, rel=0.001)
    assert top.loc[0, "share"] == pytest.approx(0.233, abs=0.0005)
    assert top.loc[1, "share"] == pytest.approx(0.085, abs=0.0005)
    assert top.loc[2, "share"] == pytest.approx(0.063, abs=0.0005)


@pytest.mark.parametrize("year", YEARS)
def test_ac5_counties_reconcile(engine, year):
    df = metrics.county_sales(engine, year)
    # Every county figure equals an independent SUM for the same period.
    for name, sales in zip(df["county_name"], df["sales"]):
        expected = scalar(engine, INDEPENDENT_COUNTY, {"year": year, "name": name})
        assert sales == pytest.approx(float(expected), abs=0.01)
    # The counties add up to the period total, and shares add up to 100%.
    total = float(scalar(engine, INDEPENDENT_TOTAL, {"year": year}))
    assert df["sales"].sum() == pytest.approx(total, abs=0.01)
    assert df["share"].sum() == pytest.approx(1.0, abs=1e-6)
