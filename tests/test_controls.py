"""The chart sliders and the map filter: they open on today's view, and moving
one changes only how much is shown."""

import json
import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from dashboard import db, metrics

APP = Path(__file__).resolve().parent.parent / "streamlit_app.py"
BY_COUNTY_SQL = """
    WITH by_store AS (SELECT store_no, SUM(sale_dollars) AS sales FROM sales GROUP BY store_no)
    SELECT co.county_name AS name, SUM(b.sales)::float8 AS sales
    FROM by_store b JOIN store st USING (store_no) JOIN county co USING (county_fips)
    GROUP BY co.county_name
"""


def open_screen(name: str) -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=240)
    app.run()
    app.sidebar.radio[0].set_value(name).run()
    assert not app.exception, [e.message for e in app.exception]
    return app


def bar_count(app: AppTest, position: int) -> int:
    return len(json.loads(app.get("plotly_chart")[position].proto.spec)["data"][0]["y"])


def test_screen1_sliders_change_the_number_of_bars():
    app = open_screen("Revenue")
    assert (bar_count(app, 0), bar_count(app, 1)) == (10, 10)
    app.slider(key="shown-category").set_value(5).run()
    app.slider(key="shown-county").set_value(20).run()
    assert (bar_count(app, 0), bar_count(app, 1)) == (5, 20)


def test_screen4_sliders():
    app = open_screen("Categories")
    assert bar_count(app, 0) == 10
    app.slider(key="shown-gains").set_value(3).run()
    assert bar_count(app, 0) == 6
    pick = app.multiselect(key="pick-lines")
    assert len(json.loads(app.get("plotly_chart")[1].proto.spec)["data"]) == 10
    pick.set_value(pick.value[:3]).run()
    lines = json.loads(app.get("plotly_chart")[1].proto.spec)["data"]
    assert 3 <= len(lines) <= 4  # the headline's category is always kept


def test_map_min_share_matches_independent_count():
    app = open_screen("Revenue")
    expected = metrics.read_sql(db.get_engine(), BY_COUNTY_SQL)
    share = expected["sales"] / expected["sales"].sum()
    app.slider(key="map-min-share").set_value(1.0).run()
    note = next(m.value for m in app.markdown if 'class="map"' in m.value)
    shown = int(re.search(r"Showing (\d+) of 99 counties", note).group(1))
    assert shown == int((share * 100 >= 1.0).sum())


def test_top_n_line_matches_independent_sum():
    app = open_screen("Revenue")
    expected = metrics.read_sql(db.get_engine(), BY_COUNTY_SQL)
    top10 = expected.sort_values("sales", ascending=False).head(10)["sales"].sum()
    line = next(m.value for m in app.markdown if m.value.startswith("These 10 counties"))
    pct = float(re.search(r"([\d.]+)% of net sales", line).group(1))
    assert abs(pct - 100 * top10 / expected["sales"].sum()) < 0.06


def test_growth_min_change_hides_small_movers():
    app = open_screen("Growth")
    index = next(i for i, c in enumerate(app.get("plotly_chart")) if "change" in c.proto.spec.lower() and json.loads(c.proto.spec)["data"][0].get("type") == "bar")
    before = bar_count(app, index)
    app.slider(key="min-change").set_value(1_000_000).run()
    assert not app.exception
    assert bar_count(app, index) <= before
