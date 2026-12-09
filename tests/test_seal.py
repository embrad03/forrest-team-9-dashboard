"""The stamped total on each screen equals metrics.period_total for its period."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import charts, db, metrics

APP = Path(__file__).resolve().parent.parent / "streamlit_app.py"


def seal_text(app: AppTest) -> str:
    found = [h.proto.body for h in app.get("html") if 'class="seal"' in h.proto.body]
    assert len(found) == 1, f"Expected one seal, found {len(found)}"
    return found[0]


@pytest.mark.parametrize("screen, year, stretch", [
    ("1. Where revenue comes from", None, False),
    ("2. Are we growing?", 2026, True),
    ("3. Reliance on big stores", 2026, True),
    ("4. Gaining and slipping", 2026, True),
])
def test_seal_ties_to_period_total(screen, year, stretch):
    app = AppTest.from_file(str(APP), default_timeout=120)
    app.run()
    app.sidebar.radio[0].set_value(screen).run()
    assert not app.exception, [e.message for e in app.exception]
    total = metrics.period_total(db.get_engine(), year, stretch)
    assert f"<b>{charts.fmt(total, 'money')}</b>" in seal_text(app)
