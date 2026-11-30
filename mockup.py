"""Mockup of the four screens, drawn in design.md. Made-up numbers only.

Run with: streamlit run mockup.py
This file never connects to the database. Figures that appear in spec.md are
the spec's values; the rest are invented but plausible.
"""

import pandas as pd
import streamlit as st

from dashboard import charts

st.set_page_config(page_title="Prairie State Spirits (mockup)", layout="wide")
st.warning("Mockup: made-up numbers")

SCREENS = [
    "1. Where revenue comes from",
    "2. Are we growing?",
    "3. Reliance on big stores",
    "4. Gaining and slipping",
]
# A link such as ...?screen=2 opens that screen directly.
_start = st.query_params.get("screen", "1")
screen = st.sidebar.radio(
    "Screen", SCREENS, index=int(_start) - 1 if _start in {"1", "2", "3", "4"} else 0
)

# ---------------------------------------------------------------- screen 1
# (name, share of all-years sales)
CATEGORIES = [
    ("AMERICAN VODKAS", 0.15244), ("CANADIAN WHISKIES", 0.111),
    ("STRAIGHT BOURBON WHISKIES", 0.091), ("IMPORTED VODKAS", 0.074),
    ("100% AGAVE TEQUILA", 0.060), ("SPICED RUM", 0.052),
    ("AMERICAN SCHNAPPS", 0.039), ("AMERICAN CORDIALS & LIQUEUR", 0.036),
    ("TENNESSEE WHISKIES", 0.034), ("TEMPORARY & SPECIALTY PACKAGES", 0.031),
]
COUNTIES = [
    ("POLK", 0.23334), ("LINN", 0.085), ("SCOTT", 0.063), ("BLACK HAWK", 0.050),
    ("JOHNSON", 0.046), ("POTTAWATTAMIE", 0.034), ("WOODBURY", 0.032),
    ("DUBUQUE", 0.030), ("STORY", 0.029), ("CERRO GORDO", 0.022),
]
# Net sales in millions; 2026 runs only to October 30.
PERIOD_TOTAL = {"All years": 1659.0, "2023": 458.0, "2024": 462.0, "2025": 448.0, "2026": 291.0}
PRIOR_YEAR = {"2024": "2023", "2025": "2024"}  # 2026 is partial: no comparison
UNCATEGORIZED_ALL = 66_135
SHARE_DELTA = {"2024": (0.001, 0.002), "2025": (-0.003, 0.001)}  # category, county


def ranked_with_share(rows, total, label):
    data = pd.DataFrame(rows, columns=[label, "share"])
    data["Sales"] = data["share"] * total * 1_000_000
    data[label] = [f"{name} ({share:.1%})" for name, share in zip(data[label], data["share"])]
    return data


def screen_1():
    choice = st.sidebar.selectbox("Year", ["All years", "2023", "2024", "2025", "2026 (to Oct 30)"])
    period = "2026" if choice.startswith("2026") else choice
    total = PERIOD_TOTAL[period]
    where = "2023-01-02 to 2026-10-30" if period == "All years" else (
        "January 1 to October 30, 2026" if period == "2026" else f"calendar {period}")

    charts.headline(
        "American vodkas bring in 15.2% of sales and Polk County 23.3%.",
        f"Total net sales for this view: {charts.fmt(total * 1_000_000, 'money')} ({where}).",
    )
    delta_total = delta_cat = delta_county = None
    if period in PRIOR_YEAR:
        delta_total = (total - PERIOD_TOTAL[PRIOR_YEAR[period]]) * 1_000_000
        delta_cat, delta_county = SHARE_DELTA[period]
    versus = f"vs {PRIOR_YEAR[period]}" if period in PRIOR_YEAR else None
    charts.kpi_row([
        {"label": "Total sales", "value": total * 1_000_000, "kind": "money",
         "delta": delta_total, "versus": versus},
        {"label": "Top category share", "value": 0.152, "kind": "percent",
         "delta": delta_cat, "versus": versus},
        {"label": "Top county share", "value": 0.233, "kind": "percent",
         "delta": delta_county, "versus": versus},
        {"label": "Uncategorized sales", "value": UNCATEGORIZED_ALL * total / 1659.0,
         "kind": "money"},
    ])
    if period == "2026":
        st.caption("2026 runs only to October 30, so it is not compared with a full year.")

    cats = ranked_with_share(CATEGORIES, total, "Category")
    charts.headline(
        f"American vodkas lead at {charts.fmt(cats.iloc[0]['Sales'], 'money')} (15.2%)",
        f"Net sales by category, {where}. Share of the period's total sales in brackets.",
    )
    charts.show(charts.ranked_bar(cats, "Category", "Sales"))

    counties = ranked_with_share(COUNTIES, total, "County")
    charts.headline(
        f"Polk County brings in {charts.fmt(counties.iloc[0]['Sales'], 'money')} (23.3%)",
        f"Net sales by county, {where}. Share of the period's total sales in brackets.",
    )
    charts.show(charts.ranked_bar(counties, "County", "Sales"))


# ---------------------------------------------------------------- screen 2
STRETCH = pd.DataFrame({
    "Year": ["2023", "2024", "2025", "2026"],
    "Sales": [364.29e6, 364.40e6, 346.95e6, 340.42e6],
})
COUNTY_CHANGE = pd.DataFrame([
    ("DALLAS", -3_390_000), ("WARREN", -620_000), ("MARSHALL", -480_000),
    ("CLINTON", -410_000), ("DES MOINES", -370_000), ("WAPELLO", -330_000),
    ("BOONE", -300_000), ("MUSCATINE", -280_000), ("WEBSTER", -260_000),
    ("JASPER", -240_000),
    ("JOHNSON", 920_000), ("STORY", 710_000), ("LINN", 550_000),
    ("DICKINSON", 440_000), ("CLAY", 310_000), ("OSCEOLA", 270_000),
    ("WINNEBAGO", 220_000), ("FAYETTE", 190_000), ("HARDIN", 170_000),
    ("MONONA", 150_000),
], columns=["County", "Change"])


def screen_2():
    charts.headline(
        "Sales are down 1.9% this year, and one county, Dallas, accounts for "
        "more than half of the decline.",
        "Total net sales, January 1 to October 30, 2026: $340,420,000.",
    )
    charts.kpi_row([
        {"label": "2026 sales, Jan 1 to Oct 30", "value": 340.42e6, "kind": "money",
         "delta": -6_537_103, "versus": "vs 2025"},
        {"label": "Change vs 2025", "value": -0.019, "kind": "percent"},
        {"label": "Counties that shrank (of 99)", "value": 72, "kind": "count"},
        {"label": "Counties making up half the decline", "value": 1, "kind": "count"},
    ])
    charts.headline(
        "Same-stretch sales were flat in 2024, then fell 4.8% in 2025 and 1.9% in 2026",
        "Net sales, January 1 to October 30 of each year.",
    )
    charts.show(charts.trend_line(STRETCH, "Year", "Sales"))
    charts.headline(
        "27 counties grew and 72 shrank; Dallas (-$3,390,000) is over half of the net decline",
        "Change in net sales, 2026 vs 2025, January 1 to October 30. "
        "The 10 biggest decliners and the 10 biggest gainers.",
    )
    charts.show(charts.ranked_bar(COUNTY_CHANGE, "County", "Change", signed=True))


# ---------------------------------------------------------------- screen 3
SHARES = pd.DataFrame({
    "Year": ["2023", "2024", "2025", "2026"] * 2,
    "Group": ["Top 10% of stores"] * 4 + ["Top 10 stores"] * 4,
    "Share": [0.5851, 0.5811, 0.5893, 0.5920, 0.1510, 0.1451, 0.1499, 0.1496],
})
RETENTION = pd.DataFrame({
    "Year": ["2023", "2024", "2025", "2026"],
    "Share": [1.0, 0.969, 0.915, 0.869],
})


def screen_3():
    charts.headline(
        "The top 10% of stores bring in 59% of sales, and 197 of the 208 "
        "biggest 2023 stores still order.",
        "Total net sales, January 1 to October 30, 2026: $340,420,000.",
    )
    charts.kpi_row([
        {"label": "Top 10 stores' share", "value": 0.1496, "kind": "percent",
         "delta": -0.0014, "versus": "vs 2023"},
        {"label": "Top 10% of stores' share", "value": 0.5920, "kind": "percent",
         "delta": 0.0069, "versus": "vs 2023"},
        {"label": "2023 top stores still ordering (of 208)", "value": 197, "kind": "count"},
        {"label": "Their spend vs 2023", "value": 0.869, "kind": "percent"},
    ])
    charts.headline(
        "The top 10 stores hold 15.0% of sales and the top 10% hold 59.2%, "
        "and neither has moved",
        "Share of net sales, January 1 to October 30 of each year.",
    )
    charts.show(charts.trend_line(
        SHARES, "Year", "Share", kind="percent", series="Group",
        highlight="Top 10% of stores", label_all=True))
    charts.headline(
        "The 2023 top stores spend 86.9% of what they spent in 2023",
        "Net sales of the 2023 top-10% group (208 stores), as a share of their "
        "2023 dollars. Stores still ordering: 208 (2023), 205, 200, 197 (2026).",
    )
    charts.show(charts.trend_line(RETENTION, "Year", "Share", kind="percent"))


# ---------------------------------------------------------------- screen 4
CATEGORY_CHANGE = pd.DataFrame([
    ("AMERICAN SCHNAPPS", 715_940), ("STRAIGHT BOURBON WHISKIES", 353_290),
    ("SCOTCH WHISKIES", 327_336), ("AMERICAN CORDIALS & LIQUEUR", 324_675),
    ("CANADIAN WHISKIES", 218_799),
    ("TEMPORARY & SPECIALTY PACKAGES", -1_308_536), ("100% AGAVE TEQUILA", -1_108_445),
    ("AMERICAN VODKAS", -683_723), ("COCKTAILS/RTD", -489_186),
    ("TENNESSEE WHISKIES", -478_634),
], columns=["Category", "Change"])

# Same-stretch sales by year, in dollars (made up), top 10 categories of Screen 1.
TREND = {
    "AMERICAN VODKAS": [57.9, 56.0, 54.1, 53.4],
    "CANADIAN WHISKIES": [41.0, 40.2, 37.8, 38.0],
    "STRAIGHT BOURBON WHISKIES": [30.5, 33.1, 33.9, 34.3],
    "IMPORTED VODKAS": [25.2, 25.0, 24.1, 23.8],
    "100% AGAVE TEQUILA": [19.8, 22.4, 23.0, 21.9],
    "SPICED RUM": [18.1, 18.4, 17.6, 17.5],
    "AMERICAN SCHNAPPS": [11.6, 12.5, 13.0, 13.7],
    "AMERICAN CORDIALS & LIQUEUR": [12.8, 12.5, 11.9, 12.2],
    "TENNESSEE WHISKIES": [12.4, 12.1, 11.6, 11.1],
    "TEMPORARY & SPECIALTY PACKAGES": [10.9, 11.3, 11.0, 9.7],
}


def screen_4():
    charts.headline(
        "American schnapps is gaining while specialty packages, agave tequila "
        "and vodka are slipping.",
        "Net change in sales, 2026 vs 2025, January 1 to October 30: -$6,537,103.",
    )
    charts.kpi_row([
        {"label": "Biggest gain: American schnapps", "value": 715_940, "kind": "money"},
        {"label": "Biggest loss: specialty packages", "value": -1_308_536, "kind": "money"},
        {"label": "Net change, 2026 vs 2025", "value": -6_537_103, "kind": "money"},
    ])
    charts.headline(
        "American schnapps gained $715,940; specialty packages lost $1,308,536",
        "Change in net sales, 2026 vs 2025, January 1 to October 30. "
        "The 5 biggest gains and the 5 biggest losses.",
    )
    charts.show(charts.ranked_bar(CATEGORY_CHANGE, "Category", "Change", signed=True))
    rows = [
        {"Year": str(2023 + i), "Category": name, "Sales": value * 1e6}
        for name, values in TREND.items() for i, value in enumerate(values)
    ]
    charts.headline(
        "100% agave tequila is slipping fastest of the top 10: down $1.1M vs 2025",
        "Net sales by category, January 1 to October 30 of each year, "
        "the 10 largest categories.",
    )
    charts.show(charts.trend_line(
        pd.DataFrame(rows), "Year", "Sales", series="Category",
        highlight="100% AGAVE TEQUILA"))


{SCREENS[0]: screen_1, SCREENS[1]: screen_2, SCREENS[2]: screen_3, SCREENS[3]: screen_4}[screen]()

