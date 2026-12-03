"""M4: county change in the same stretch, 2026 vs 2025 (issue #9).

Each test compares the app's answer with an independent SQL answer, and with
the figures the spec's acceptance criteria state.
"""

import pytest

from dashboard import metrics
from tests.conftest import scalar

STRETCH_TOTAL = """
    SELECT SUM(sale_dollars) FROM sales
    WHERE ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""

COUNTY_STRETCH = """
    SELECT SUM(s.sale_dollars) FROM sales s
    JOIN store st USING (store_no)
    JOIN county c USING (county_fips)
    WHERE c.county_name = :name
      AND s.ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""


def test_ac10_county_changes_reconcile(engine):
    df = metrics.county_change(engine)
    # 27 counties grew and 72 shrank (AC-10).
    assert (df["change"] > 0).sum() == 27
    assert (df["change"] < 0).sum() == 72
    # The changes add up to the net change from AC-8, to the penny.
    net = float(scalar(engine, STRETCH_TOTAL, {"year": 2026})) - float(
        scalar(engine, STRETCH_TOTAL, {"year": 2025})
    )
    assert net == pytest.approx(-6537102.55, abs=0.01)
    assert df["change"].sum() == pytest.approx(net, abs=0.01)
    # Every county's two years equal an independent SUM for the same stretch.
    for _, row in df.iterrows():
        for year, col in ((2025, "sales_2025"), (2026, "sales_2026")):
            expected = scalar(engine, COUNTY_STRETCH, {"year": year, "name": row["county_name"]})
            assert row[col] == pytest.approx(float(expected or 0), abs=0.01)
        assert row["change"] == pytest.approx(row["sales_2026"] - row["sales_2025"], abs=0.01)


def test_ac11_dallas_over_half(engine):
    top = metrics.county_concentration(engine)
    # One county, DALLAS (about -$3.39M), accounts for more than half of the net decline.
    assert list(top["county_name"]) == ["DALLAS"]
    assert top.loc[0, "change"] == pytest.approx(-3.39e6, rel=0.005)
    net = metrics.county_change(engine)["change"].sum()
    assert top["change"].sum() / net > 0.5
