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


def share_chart(df, names):
    """The top 10 as horizontal bars, each label carrying its share of sales."""
    labels = [f"{name} ({charts.fmt(share, 'percent')})" for name, share in zip(names, df["share"])]
    charts.show(charts.ranked_bar(df.assign(label=labels), "label", "sales"))


def screen_1():
    """Where revenue comes from: top categories and top counties, all years."""
    period = "January 2, 2023 to October 30, 2026, all years"
    total = load_total()
    categories = load_categories()
    counties = load_counties()
    top_category = categories.iloc[0]
    top_county = counties.iloc[0]
    uncategorized = categories.loc[categories["category_name"] == "Uncategorized", "sales"].sum()

    category = top_category["category_name"].capitalize()
    county = top_county["county_name"].title()
    category_share = charts.fmt(top_category["share"], "percent")
    county_share = charts.fmt(top_county["share"], "percent")

    charts.headline(f"{category} bring in {category_share} of sales and {county} County {county_share}.")
    # All years has no earlier period to compare with, so no tile shows a change.
    charts.kpi_row([
        {"label": "Total sales", "value": total, "kind": "money"},
        {"label": "Top category share", "value": top_category["share"], "kind": "percent"},
        {"label": "Top county share", "value": top_county["share"], "kind": "percent"},
        {"label": "Uncategorized sales", "value": uncategorized, "kind": "money"},
    ])

    charts.headline(
        f"{category} lead at {charts.fmt(top_category['sales'], 'money')} ({category_share})",
        f"Net sales by category, {period}. Share of total sales in brackets.",
    )
    share_chart(categories, categories["category_name"].str.capitalize())

    charts.headline(
        f"{county} County brings in {charts.fmt(top_county['sales'], 'money')} ({county_share})",
        f"Net sales by county, {period}. Share of total sales in brackets.",
    )
    share_chart(counties, counties["county_name"].str.title())


def not_built_yet():
    st.info("This screen is not built yet.")


SCREENS = {
    "1. Where revenue comes from": screen_1,
    "2. Are we growing?": not_built_yet,
    "3. Reliance on big stores": not_built_yet,
    "4. Gaining and slipping": not_built_yet,
}

SCREENS[st.sidebar.radio("Screen", list(SCREENS))]()
