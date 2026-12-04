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
# sending the same query to the server.
@st.cache_data(ttl=600)
def load_total():
    return metrics.period_total(db.get_engine())


@st.cache_data(ttl=600)
def load_categories():
    return metrics.category_sales(db.get_engine())


@st.cache_data(ttl=600)
def load_counties():
    return metrics.county_sales(db.get_engine())


@st.cache_data(ttl=600)
def load_dates():
    return metrics.sales_dates(db.get_engine())


def long_date(day):
    return f"{day:%B} {day.day}, {day.year}"


def share_section(takeaway, grouped_by, period, df):
    """One question's section: headline, caption, and the top 10 as bars.

    df has a plain-words "name" column; each bar's label adds its share of sales.
    """
    charts.headline(takeaway, f"Net sales by {grouped_by}, {period}. Share of total sales in brackets.")
    labels = [f"{name} ({charts.fmt(share, 'percent')})" for name, share in zip(df["name"], df["share"])]
    charts.show(charts.ranked_bar(df.assign(label=labels), "label", "sales"))


def screen_1():
    """Where revenue comes from: top categories and top counties, all years."""
    first, last = load_dates()
    period = f"{long_date(first)} to {long_date(last)}, all years"
    total = load_total()
    categories = load_categories()
    categories["name"] = categories["category_name"].str.capitalize()
    counties = load_counties()
    counties["name"] = counties["county_name"].str.title()

    # Both lists arrive biggest first, so the first row is the leader.
    category = categories.iloc[0]
    county = counties.iloc[0]
    category_share = charts.fmt(category["share"], "percent")
    county_share = charts.fmt(county["share"], "percent")
    uncategorized = categories.loc[categories["name"] == "Uncategorized", "sales"].sum()

    charts.headline(
        f"The top category, {category['name']}, brings in {category_share} of sales, "
        f"and the top county, {county['name']}, {county_share}.",
        f"Net sales, {period}.",
    )
    # All years has no earlier period to compare with, so no tile shows a change.
    charts.kpi_row([
        {"label": "Total sales", "value": total, "kind": "money"},
        {"label": f"Top category: {category['name']}", "value": category["share"], "kind": "percent"},
        {"label": f"Top county: {county['name']}", "value": county["share"], "kind": "percent"},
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
