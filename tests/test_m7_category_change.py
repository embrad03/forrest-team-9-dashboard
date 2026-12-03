"""M7: category change in the same stretch, 2026 vs 2025 (issue #12).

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

CATEGORY_STRETCH = """
    SELECT COALESCE(SUM(s.sale_dollars), 0) FROM sales s
    LEFT JOIN category c USING (category_code)
    WHERE COALESCE(c.category_name, 'Uncategorized') = :name
      AND s.ordered_on BETWEEN make_date(:year, 1, 1) AND make_date(:year, 10, 30)
"""


def test_ac16_top_gains(engine):
    gains = metrics.category_change(engine).sort_values("change", ascending=False).head(5)
    assert list(gains["category_name"]) == [
        "AMERICAN SCHNAPPS",
        "STRAIGHT BOURBON WHISKIES",
        "SCOTCH WHISKIES",
        "AMERICAN CORDIALS & LIQUEUR",
        "CANADIAN WHISKIES",
    ]
    assert list(gains["change"]) == pytest.approx([715940, 353290, 327336, 324675, 218799], abs=1)


def test_ac17_top_losses(engine):
    losses = metrics.category_change(engine).sort_values("change").head(5)
    assert list(losses["category_name"]) == [
        "TEMPORARY & SPECIALTY PACKAGES",
        "100% AGAVE TEQUILA",
        "AMERICAN VODKAS",
        "COCKTAILS/RTD",
        "TENNESSEE WHISKIES",
    ]
    assert list(losses["change"]) == pytest.approx(
        [-1308536, -1108445, -683723, -489186, -478634], abs=1
    )


def test_m7_changes_reconcile(engine):
    df = metrics.category_change(engine)
    # The category changes add up to the net change between the two stretches.
    net = float(scalar(engine, STRETCH_TOTAL, {"year": 2026})) - float(
        scalar(engine, STRETCH_TOTAL, {"year": 2025})
    )
    assert df["change"].sum() == pytest.approx(net, abs=0.01)
    # Every category's two years equal an independent SUM for the same stretch.
    for _, row in df.iterrows():
        for year, col in ((2025, "sales_2025"), (2026, "sales_2026")):
            expected = scalar(engine, CATEGORY_STRETCH, {"year": year, "name": row["category_name"]})
            assert row[col] == pytest.approx(float(expected), abs=0.01)
        assert row["change"] == pytest.approx(row["sales_2026"] - row["sales_2025"], abs=0.01)
