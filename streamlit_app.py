"""The dashboard's screens. Run it with:  streamlit run streamlit_app.py

Every query lives in dashboard/metrics.py and every chart is drawn with
dashboard/charts.py. design.md draws each screen.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import streamlit as st

from dashboard import charts, db, metrics

st.set_page_config(page_title="Prairie State Spirits", layout="wide")


# Cached for ten minutes: every viewer shares one answer instead of each
# sending the same query to the server. `year` is None for All years;
# stretch=True cuts each year at October 30, to compare fairly with 2026.
@st.cache_data(ttl=600)
def load_total(year=None, stretch=False):
    return metrics.period_total(db.get_engine(), year, stretch)


@st.cache_data(ttl=600)
def load_categories(year=None, stretch=False):
    return metrics.category_sales(db.get_engine(), year, stretch)


@st.cache_data(ttl=600)
def load_counties(year=None, stretch=False):
    return metrics.county_sales(db.get_engine(), year, stretch)


@st.cache_data(ttl=600)
def load_dates(year=None):
    return metrics.sales_dates(db.get_engine(), year)


def long_date(day):
    return f"{day:%B} {day.day}, {day.year}"


def share_section(takeaway, grouped_by, period, df):
    """One question's section: headline, caption, and the top 10 as bars.

    df has a plain-words "name" column; each bar's label adds its share of sales.
    """
    charts.headline(takeaway, f"Net sales by {grouped_by}, {period}. Share of total sales in brackets.")
    labels = [f"{name} ({charts.fmt(share, 'percent')})" for name, share in zip(df["name"], df["share"])]
    charts.show(charts.ranked_bar(df.assign(label=labels), "label", "sales"))


# The Year dropdown: label -> year (None for All years). Screen 1 opens on All
# years, the exception to the filter-default rule in design.md.
YEARS = {"All years": None, "2023": 2023, "2024": 2024, "2025": 2025, "2026 (to Oct 30)": 2026}
PARTIAL_YEAR = 2026  # the data ends October 30, 2026


def share_of(df, column, name):
    """A category's or county's share of its period, 0 when it sold nothing then."""
    found = df.loc[df[column] == name, "share"]
    return float(found.iloc[0]) if len(found) else 0.0


def screen_1():
    """Where revenue comes from: top categories and top counties, for the year chosen."""
    choice = st.sidebar.selectbox("Year", list(YEARS))
    year = YEARS[choice]
    first, last = load_dates(year)
    period = f"{long_date(first)} to {long_date(last)}" + (", all years" if year is None else "")
    total = load_total(year)
    categories = load_categories(year)
    categories["name"] = categories["category_name"].str.capitalize()
    counties = load_counties(year)
    counties["name"] = counties["county_name"].str.title()

    # Both lists arrive biggest first, so the first row is the leader.
    category = categories.iloc[0]
    county = counties.iloc[0]
    category_share = charts.fmt(category["share"], "percent")
    county_share = charts.fmt(county["share"], "percent")
    uncategorized = categories.loc[categories["name"] == "Uncategorized", "sales"].sum()

    # One year is compared with the year before; 2026, which ends October 30,
    # with January 1 to October 30 of 2025. All years and 2023 have nothing before them.
    prior = None if year is None or year - 1 not in YEARS.values() else year - 1
    note = f"Net sales, {period}."
    if prior is None:
        deltas = {"total": None, "category": None, "county": None}
        versus = None
    else:
        stretch = year == PARTIAL_YEAR
        before_total = load_total(prior, stretch)
        before_categories = load_categories(prior, stretch)
        before_counties = load_counties(prior, stretch)
        deltas = {
            "total": total - before_total,
            "category": category["share"] - share_of(before_categories, "category_name", category["category_name"]),
            "county": county["share"] - share_of(before_counties, "county_name", county["county_name"]),
        }
        versus = f"vs {prior}"
        if stretch:
            note += (
                f" {year} runs only to October 30, so it is compared with January 1 to "
                f"October 30, {prior} ({charts.fmt(before_total, 'money')})."
            )
        else:
            note += f" Compared with {prior} ({charts.fmt(before_total, 'money')})."

    charts.headline(
        f"The top category, {category['name']}, brings in {category_share} of sales, "
        f"and the top county, {county['name']}, {county_share}.",
        note,
    )
    charts.kpi_row([
        {"label": "Total sales", "value": total, "kind": "money",
         "delta": deltas["total"], "versus": versus},
        {"label": f"Top category: {category['name']}", "value": category["share"], "kind": "percent",
         "delta": deltas["category"], "versus": versus},
        {"label": f"Top county: {county['name']}", "value": county["share"], "kind": "percent",
         "delta": deltas["county"], "versus": versus},
        {"label": "Uncategorized sales", "value": uncategorized, "kind": "money"},
    ])

    share_section(
        f"The top category, {category['name']}, leads at "
        f"{charts.fmt(category['sales'], 'money')} ({category_share})",
        "category", period, categories,
    )
    share_section(
        f"{county['name']} County brings in {charts.fmt(county['sales'], 'money')} ({county_share})",
        "county", period, counties,
    )


def not_built_yet():
    st.info("This screen is not built yet.")


SCREENS = {
    "1. Where revenue comes from": screen_1,
    "2. Are we growing?": not_built_yet,
    "3. Reliance on big stores": not_built_yet,
    "4. Gaining and slipping": not_built_yet,
}

SCREENS[st.sidebar.radio("Screen", list(SCREENS))]()
