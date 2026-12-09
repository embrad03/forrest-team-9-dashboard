"""Each county's figure on the Screen 1 map equals an independent SQL answer."""

import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from dashboard import charts, db, metrics

APP = Path(__file__).resolve().parent.parent / "streamlit_app.py"

BY_COUNTY_SQL = """
    WITH by_store AS (SELECT store_no, SUM(sale_dollars) AS sales FROM sales GROUP BY store_no)
    SELECT co.county_name AS name, SUM(b.sales)::float8 AS sales
    FROM by_store b
    JOIN store st USING (store_no)
    JOIN county co USING (county_fips)
    GROUP BY co.county_name
"""


def test_map_ties_to_sales_records():
    app = AppTest.from_file(str(APP), default_timeout=120)
    app.run()
    app.sidebar.radio[0].set_value("1. Where revenue comes from").run()
    assert not app.exception, [e.message for e in app.exception]
    body = next(m.value for m in app.markdown if 'class="map"' in m.value)
    shown = dict(re.findall(r"<title>(.*?) County: (.*?)</title>", body))
    expected = metrics.read_sql(db.get_engine(), BY_COUNTY_SQL)
    assert len(shown) == 99
    assert sorted(shown.values()) == sorted(charts.fmt(v, "money") for v in expected["sales"])
