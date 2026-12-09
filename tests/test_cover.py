"""The cover answers Sally's four questions, and every dollar and percent on it
is the same figure the screens show (so the cover can never drift from the data)."""

import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "streamlit_app.py"
SCREENS = ["1. Where revenue comes from", "2. Are we growing?", "3. Reliance on big stores",
           "4. Gaining and slipping"]
FIGURE = re.compile(r"\$\d(?:[\d,]*\d)?|\d+(?:\.\d+)?%")


def figures(app: AppTest) -> set[str]:
    texts = [s.value for s in app.subheader] + [c.value for c in app.caption]
    texts += [m.value + " " + (m.delta or "") for m in app.metric]
    texts += [m.value for m in app.markdown if "<" not in m.value]  # text, not page styling
    return {f for text in texts for f in FIGURE.findall(text.replace("\\$", "$"))}


def test_cover_answers_tie_to_the_screens():
    app = AppTest.from_file(str(APP), default_timeout=240)
    app.run()
    assert not app.exception, [e.message for e in app.exception]
    # The cover opens first and the brief itself is not on it.
    assert app.sidebar.radio[0].value == "Cover"
    page = " ".join(m.value for m in app.markdown)
    assert "Subject: Sales picture" not in page
    for question in ("Which products and which parts of Iowa", "Are we really growing",
                     "How much do we depend on our biggest buyers", "Which categories are rising"):
        assert question in page, question
    on_cover = figures(app)
    assert len(on_cover) >= 12, on_cover
    on_screens = set()
    for screen in SCREENS:
        app.sidebar.radio[0].set_value(screen).run()
        on_screens |= figures(app)
    missing = on_cover - on_screens
    assert not missing, f"Figures on the cover that no screen shows: {sorted(missing)}"
