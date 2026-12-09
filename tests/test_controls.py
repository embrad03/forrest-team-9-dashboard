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
    app = open_screen("1. Where revenue comes from")
    assert (bar_count(app, 0), bar_count(app, 1)) == (10, 10)
    app.slider(key="shown-category").set_value(5).run()
    app.slider(key="shown-county").set_value(20).run()
    assert (bar_count(app, 0), bar_count(app, 1)) == (5, 20)


def test_screen4_sliders():
    app = open_screen("4. Gaining and slipping")
    assert bar_count(app, 0) == 10
    app.slider(key="shown-gains").set_value(3).run()
    assert bar_count(app, 0) == 6
    app.slider(key="shown-lines").set_value(4).run()
    lines = json.loads(app.get("plotly_chart")[1].proto.spec)["data"]
    assert len(lines) == 4


def test_map_range_matches_independent_count():
    app = open_screen("1. Where revenue comes from")
    expected = metrics.read_sql(db.get_engine(), BY_COUNTY_SQL)
    low = 10_000_000
    app.slider(key="map-range").set_value((low, 388_000_000)).run()
    note = next(m.value for m in app.markdown if 'class="map"' in m.value)
    shown = int(re.search(r"Showing (\d+) of 99 counties", note).group(1))
    assert shown == int((expected["sales"] >= low).sum())
