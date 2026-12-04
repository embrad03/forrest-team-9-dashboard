"""The dashboard's screens. Run it with:  streamlit run streamlit_app.py

Every query lives in dashboard/metrics.py and every chart is drawn with
dashboard/charts.py. design.md draws each screen.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import pandas as pd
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


# ---------------------------------------------------------------- screen 3

STRETCH = "January 1 to October 30"


@st.cache_data(ttl=600)
def load_stretch_sales():
    return metrics.stretch_sales(db.get_engine())


@st.cache_data(ttl=600)
def load_store_concentration():
    return metrics.store_concentration(db.get_engine())


@st.cache_data(ttl=600)
def load_store_retention():
    return metrics.store_retention(db.get_engine())


def in_words(items: list[str]) -> str:
    """["a", "b", "c"] -> "a, b and c"."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def screen_3():
    """Reliance on big stores: the top stores' share, and the 2023 top group followed forward."""
    stretch = load_stretch_sales().set_index("year")
    shares = load_store_concentration().set_index("year")
    group = load_store_retention().set_index("year")
    first, latest = shares.index.min(), shares.index.max()
    prior = latest - 1
    pct = lambda value: charts.fmt(value, "percent")  # noqa: E731

    now, before = shares.loc[latest], shares.loc[prior]
    base_stores = int(group.loc[first, "active_stores"])
    still = int(group.loc[latest, "active_stores"])
    spend = group.loc[latest, "pct_of_2023"]

    charts.headline(
        f"The top 10% of stores bring in {pct(now['top_decile_share'])} of sales, "
        f"and {still:,} of the {base_stores:,} biggest {first} stores still order.",
        f"Total net sales, {STRETCH}, {latest}: {charts.fmt(stretch.loc[latest, 'sales'], 'money')}.",
    )
    charts.kpi_row([
        {"label": "Top 10 stores' share", "value": now["top10_share"], "kind": "percent",
         "delta": now["top10_share"] - before["top10_share"], "versus": f"vs {prior}"},
        {"label": "Top 10% of stores' share", "value": now["top_decile_share"], "kind": "percent",
         "delta": now["top_decile_share"] - before["top_decile_share"], "versus": f"vs {prior}"},
        {"label": f"{first} top stores still ordering (of {base_stores:,})", "value": still,
         "kind": "count", "delta": still - int(group.loc[prior, "active_stores"]),
         "versus": f"vs {prior}"},
        {"label": f"Their spend as a share of {first}", "value": spend, "kind": "percent",
         "delta": spend - group.loc[prior, "pct_of_2023"], "versus": f"vs {prior}"},
    ])

    # Question 5: has reliance on the biggest stores moved? "Moved" means the
    # latest share is a percentage point or more away from the first year's.
    moved = [
        f"the {name} share is {'up' if change > 0 else 'down'} {abs(change) * 100:.1f} points"
        for name, column in (("top 10", "top10_share"), ("top 10%", "top_decile_share"))
        if abs(change := now[column] - shares.loc[first, column]) >= 0.01
    ]
    verdict = f"both within a point of {first}" if not moved else (
        f"and since {first} {in_words(moved)}"
    )
    charts.headline(
        f"The top 10 stores hold {pct(now['top10_share'])} of sales and the top 10% hold "
        f"{pct(now['top_decile_share'])}, {verdict}",
        f"Share of net sales, {STRETCH} of each year. The top 10% is "
        + in_words([f"{int(n):,} stores ({y})" for y, n in shares["top_decile_stores"].items()])
        + ", ranked by that year's sales.",
    )
    lines = pd.concat([
        pd.DataFrame({"Year": shares.index.astype(str), "Group": "Top 10 stores",
                      "Share": shares["top10_share"].values}),
        pd.DataFrame({"Year": shares.index.astype(str), "Group": "Top 10% of stores",
                      "Share": shares["top_decile_share"].values}),
    ])
    charts.show(charts.trend_line(
        lines, "Year", "Share", kind="percent", series="Group",
        highlight="Top 10% of stores", label_all=True,
    ))

    # Question 6: do the biggest 2023 stores keep ordering?
    charts.headline(
        f"The {first} top stores spend {pct(spend)} of what they spent in {first}",
        f"Net sales of the fixed {first} top-10% group ({base_stores:,} stores, "
        f"{charts.fmt(group.loc[first, 'group_sales'], 'money')} in {first}), "
        f"{STRETCH} of each year, as a share of their {first} dollars. Stores still ordering: "
        + in_words([f"{int(n):,} ({y})" for y, n in group["active_stores"].items()]) + ".",
    )
    retention = pd.DataFrame({"Year": group.index.astype(str), "Share": group["pct_of_2023"].values})
    charts.show(charts.trend_line(retention, "Year", "Share", kind="percent"))


def not_built_yet():
    st.info("This screen is not built yet.")


SCREENS = {
    "1. Where revenue comes from": screen_1,
    "2. Are we growing?": not_built_yet,
    "3. Reliance on big stores": screen_3,
    "4. Gaining and slipping": not_built_yet,
}

SCREENS[st.sidebar.radio("Screen", list(SCREENS))]()
