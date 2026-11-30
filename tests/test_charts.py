"""The house style holds: the chart helpers draw what design.md promises.

These run without the database. They guard the rules every view relies on,
so a change to dashboard/charts.py that breaks one shows up here first.
"""

import pandas as pd
from streamlit.testing.v1 import AppTest

from dashboard import charts

REGIONS = pd.DataFrame(
    {"region": ["North", "South", "East", "West"], "sales": [80.0, 830.0, 380.0, 260.0]}
)


def test_numbers_are_written_the_house_way():
    assert charts.fmt(1234.4, "money") == "$1,234"
    assert charts.fmt(5.65, "money") == "$5.65"  # small amounts keep their cents
    assert charts.fmt(1234, "count") == "1,234"
    assert charts.fmt(0.1234, "percent") == "12.3%"


def test_ranked_bar_puts_the_largest_on_top_in_the_accent():
    fig = charts.ranked_bar(REGIONS, "region", "sales")
    bar = fig.data[0]
    assert fig.layout.yaxis.categoryorder == "total ascending"  # largest drawn on top
    assert list(bar.y) == ["South", "East", "West", "North"]
    assert list(bar.marker.color) == [charts.ACCENT] + [charts.NEUTRAL] * 3


def test_ranked_bar_can_highlight_another_item():
    fig = charts.ranked_bar(REGIONS, "region", "sales", highlight="North")
    colors = dict(zip(fig.data[0].y, fig.data[0].marker.color))
    assert colors["North"] == charts.ACCENT
    assert colors["South"] == charts.NEUTRAL


def test_ranked_bar_keeps_only_the_top_items():
    fig = charts.ranked_bar(REGIONS, "region", "sales", top=2)
    assert list(fig.data[0].y) == ["South", "East"]


def test_trend_line_labels_the_latest_value():
    months = pd.DataFrame(
        {"month": pd.to_datetime(["2026-02-01", "2026-01-01"]), "orders": [120, 100]}
    )
    fig = charts.trend_line(months, "month", "orders", kind="count")
    assert fig.layout.annotations[0].text == "120"


def test_kpi_row_shows_each_tile_with_its_comparison():
    def page():
        from dashboard import charts

        charts.kpi_row(
            [
                {"label": "Revenue", "value": 2328.6, "kind": "money", "delta": 12.9, "versus": "vs last year"},
                {"label": "Customers", "value": 59, "kind": "count"},
            ]
        )

    app = AppTest.from_function(page).run()
    assert [m.value for m in app.metric] == ["$2,329", "59"]
    assert app.metric[0].delta == "+$13 vs last year"


CHANGES = pd.DataFrame({"item": ["Down", "Up", "Flat-ish"], "change": [-500.0, 300.0, 20.0]})
LINES = pd.DataFrame({
    "year": ["2023", "2024"] * 3,
    "name": ["A", "A", "B", "B", "C", "C"],
    "value": [1.0, 2.0, 3.0, 2.5, 2.0, 2.2],
})


def test_negative_money_keeps_the_minus_before_the_dollar_sign():
    assert charts.fmt(-1308536, "money") == "-$1,308,536"
    assert charts.fmt(-0.019, "percent") == "-1.9%"


def test_signed_bars_show_gains_in_the_accent_and_losses_in_red():
    fig = charts.ranked_bar(CHANGES, "item", "change", signed=True)
    colors = dict(zip(fig.data[0].y, fig.data[0].marker.color))
    assert colors["Up"] == charts.ACCENT
    assert colors["Down"] == charts.NEGATIVE


def test_several_lines_use_one_accent_and_gray_for_the_rest():
    fig = charts.trend_line(LINES, "year", "value", series="name", highlight="B")
    colors = {trace.name: trace.line.color for trace in fig.data}
    assert colors["B"] == charts.ACCENT
    assert colors["A"] == colors["C"] == charts.NEUTRAL
    assert len(fig.layout.annotations) == 1  # only the highlighted line is labeled
