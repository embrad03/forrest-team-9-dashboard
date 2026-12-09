"""The dashboard's screens. Run it with:  streamlit run streamlit_app.py

Every query lives in dashboard/metrics.py and every chart is drawn with
dashboard/charts.py. design.md draws each screen.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import pandas as pd
import streamlit as st

from dashboard import art, charts, db, metrics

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


STRETCH = "January 1 to October 30"  # the days every year-over-year comparison covers


def long_date(day):
    return f"{day:%B} {day.day}, {day.year}"


PLURAL = {"category": "categories", "county": "counties"}


def share_section(takeaway, grouped_by, period, df):
    """One question's section: headline, caption, and the top 10 as bars.

    df has a plain-words "name" column; each bar's label adds its share of sales.
    """
    charts.headline(takeaway, f"Net sales by {grouped_by}, {period}. Share of total sales in brackets.")
    labels = [f"{name} ({charts.fmt(share, 'percent')})" for name, share in zip(df["name"], df["share"])]
    shown = st.slider({"category": "Categories shown", "county": "Counties shown"}[grouped_by],
                      5, 25, 10, key=f"shown-{grouped_by}")
    charts.show(charts.ranked_bar(df.assign(label=labels), "label", "sales", top=shown))
    covered = df.sort_values("sales", ascending=False).head(shown)["share"].sum()
    st.markdown(f"These {shown} {PLURAL[grouped_by]} make up {charts.fmt(covered, 'percent')} of net sales.")


# The Year dropdown: label -> year (None for All years). Screen 1 opens on All
# years, the exception to the filter-default rule in design.md.
YEARS = {"All years": None, "2023": 2023, "2024": 2024, "2025": 2025, "2026 (to Oct 30)": 2026}
PARTIAL_YEAR = 2026  # the data ends October 30, 2026


# Words in category names that keep their capitals wherever they appear.
PROPER_WORDS = {"american": "American", "canadian": "Canadian", "irish": "Irish",
                "scotch": "Scotch", "tennessee": "Tennessee", "cocktails/rtd": "cocktails/RTD"}


def mid_sentence(category_name):
    """A category name in sentence case, as written inside a sentence."""
    return " ".join(PROPER_WORDS.get(word, word) for word in category_name.lower().split())


def category_label(category_name):
    """The same name where it starts a label."""
    name = mid_sentence(category_name)
    return name[:1].upper() + name[1:]


def share_of(df, column, name):
    """A category's or county's share of its period, 0 when it sold nothing then."""
    found = df.loc[df[column] == name, "share"]
    return float(found.iloc[0]) if len(found) else 0.0


def screen_1():
    """Where revenue comes from: top categories and top counties, for the year chosen."""
    charts.screen_header("01 · Where revenue comes from", "Revenue", "strip_revenue_wheat.jpg",
                         "Five bottles of vodka")
    choice = st.sidebar.selectbox("Year", list(YEARS))
    year = YEARS[choice]
    first, last = load_dates(year)
    period = f"{long_date(first)} to {long_date(last)}" + (", all years" if year is None else "")
    total = load_total(year)
    categories = load_categories(year)
    categories["name"] = categories["category_name"].map(category_label)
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
        deltas = {"total": None, "category": None, "county": None, "uncategorized": None}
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
            "uncategorized": uncategorized - before_categories.loc[
                before_categories["category_name"] == "Uncategorized", "sales"].sum(),
        }
        versus = f"vs {prior}"
        if stretch:
            note += (
                f" {year} runs only to October 30, so it is compared with January 1 to "
                f"October 30, {prior} ({charts.fmt(before_total, 'money')})."
            )
        else:
            note += f" Compared with {prior} ({charts.fmt(before_total, 'money')})."

    charts.takeaway(
        f"The top category, {category['name']}, brings in {category_share} of sales, "
        f"and the top county, {county['name']}, {county_share}.",
        note,
    )
    charts.seal(total)
    charts.kpi_row([
        {"label": "Total sales", "value": total, "kind": "money",
         "delta": deltas["total"], "versus": versus},
        {"label": f"Top category: {category['name']}", "value": category["share"], "kind": "percent",
         "delta": deltas["category"], "versus": versus, "fill": category["share"]},
        {"label": f"Top county: {county['name']}", "value": county["share"], "kind": "percent",
         "delta": deltas["county"], "versus": versus, "fill": county["share"]},
        {"label": "Uncategorized sales", "value": uncategorized, "kind": "money",
         "delta": deltas["uncategorized"], "versus": versus},
    ])

    art.vodka_pour()
    share_section(
        f"The top category, {category['name']}, leads at "
        f"{charts.fmt(category['sales'], 'money')} ({category_share})",
        "category", period, categories,
    )
    share_section(
        f"{county['name']} County brings in {charts.fmt(county['sales'], 'money')} ({county_share})",
        "county", period, counties,
    )
    top_share = int(counties["share"].max() * 1000) / 10 + 0.1  # percent, rounded up to 0.1
    least = st.slider("Show only counties with at least this share of net sales", 0.0, top_share, 0.0,
                      step=0.1, format="%.1f%%", key="map-min-share")
    kept = counties.loc[counties["share"] * 100 >= least, "sales"]
    lo = kept.min() if len(kept) else float("inf")
    hi = float("inf")
    art.county_map(counties, f"All {len(counties)} Iowa counties by net sales, {period}. Brighter counties "
                             "buy more; each shade holds about a fifth of the counties. "
                             "Point at a county to see its sales.", lo, hi)


# ---------------------------------------------------------------- screen 2

@st.cache_data(ttl=600)
def load_county_change():
    return metrics.county_change(db.get_engine())


def year_note(sales, change, change_pct):
    """What is written on a year's point: its sales, then the change from the year before."""
    written = charts.fmt(sales, "money")
    if pd.isna(change):  # the first year
        return written
    plus = "+" if change >= 0 else ""  # fmt() already writes the - of a fall
    return f"{written}<br>{plus}{charts.fmt(change, 'money')} ({charts.fmt_change(change_pct)})"


def rose_or_fell(change):
    return "fell" if change < 0 else "rose"


def screen_2():
    """Are we growing: same-stretch sales by year, and how widespread the latest change is."""
    charts.screen_header("02 · Are we growing?", "Growth", "strip_growth_sunset.jpg",
                         "Stacks of barrels in a warehouse")
    money = lambda value: charts.fmt(value, "money")  # noqa: E731
    size = lambda value: charts.fmt(abs(value), "percent")  # noqa: E731
    years = load_stretch_sales().set_index("year")
    latest = int(years.index.max())
    prior = latest - 1
    now, before = years.loc[latest], years.loc[prior]

    counties = load_county_change()  # biggest decline first
    counties["name"] = counties["county_name"].str.title()
    grew = int((counties["change"] > 0).sum())
    shrank = int((counties["change"] < 0).sum())
    # The fewest counties that make up half of the net change, biggest first.
    half = metrics.concentration(counties)
    top_county = half["county_name"].iloc[0].title()
    top_change = half["change"].iloc[0]

    fell = now["change"] < 0
    move = "decline" if fell else "gain"
    if len(half) == 1:
        who = f"one county, {top_county}, accounts"
    else:
        who = f"{len(half)} counties, led by {top_county}, account"
    charts.takeaway(
        f"Sales are {'down' if fell else 'up'} {size(now['change_pct'])} this year, "
        f"and {who} for more than half of the {move}.",
        f"Total net sales, {STRETCH}: {money(now['sales'])} in {latest} "
        f"against {money(before['sales'])} in {prior}.",
    )
    charts.seal(now["sales"])
    charts.kpi_row([
        {"label": f"{latest} sales, Jan 1 to Oct 30", "value": now["sales"], "kind": "money",
         "delta": now["change"], "versus": f"vs {prior}"},
        {"label": f"Change vs {prior}", "value": now["change_pct"], "kind": "percent",
         "delta": now["change"], "delta_kind": "money", "versus": f"vs {prior}"},
        {"label": "Counties that shrank" if fell else "Counties that shrank, though sales rose",
         "value": f"{shrank} of {len(counties)}", "kind": "text", "fill": shrank / len(counties)},
        {"label": f"Counties making half the {move}", "value": len(half), "kind": "count"},
    ])

    # Question 3: sales by year over the same days.
    earlier = years.loc[prior, "change_pct"]
    verb, latest_verb = rose_or_fell(earlier), rose_or_fell(now["change_pct"])
    second = size(now["change_pct"])
    if latest_verb != verb:  # "fell 4.8% in 2025 and rose 1.0% in 2026"
        second = f"{latest_verb} {second}"
    charts.headline(
        f"Same-stretch sales {verb} {size(earlier)} in {prior} and {second} in {latest}",
        f"Net sales, {STRETCH} of each year. Each point shows its sales and the change from the year before. "
        "2024 includes February 29.",
    )
    yearly = pd.DataFrame({
        "Year": years.index.astype(str),
        "Sales": years["sales"].values,
        "Note": [year_note(row.sales, row.change, row.change_pct) for row in years.itertuples()],
    })
    charts.show(charts.trend_line(yearly, "Year", "Sales", notes="Note"))
    art.barrel_roll()

    # Question 4: which counties moved.
    side = st.session_state.get("shown-change", 10)  # how many on each side
    charts.headline(
        f"{grew} counties grew and {shrank} shrank; {top_county} ({money(top_change)}) "
        + (f"is over half of the net {move}" if len(half) == 1 else f"leads the net {move}"),
        f"Change in net sales, {latest} vs {prior}, {STRETCH}. "
        f"The {side} biggest decliners and the {side} biggest gainers; "
        f"all {len(counties)} counties add up to {money(counties['change'].sum())}.",
    )
    st.slider("Counties shown on each side", 5, 20, 10, key="shown-change")
    smallest = st.slider("Hide counties that moved less than", 0, 1_000_000, 0, step=50_000,
                         format="$%d", key="min-change")
    big = counties[counties["change"].abs() >= smallest]
    gainers = big[big["change"] > 0].tail(side)
    decliners = big[big["change"] < 0].head(side)
    charts.show(charts.ranked_bar(pd.concat([gainers, decliners]), "name", "change", signed=True))


# ---------------------------------------------------------------- screen 3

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
    charts.screen_header("03 · Reliance on big stores", "Big stores", "strip_stores_amber.jpg",
                         "A liquor store aisle with shelves of bottles")
    art.delivery()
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

    charts.takeaway(
        f"The top 10% of stores bring in {pct(now['top_decile_share'])} of sales, "
        f"and {still:,} of the {base_stores:,} biggest {first} stores still order.",
        f"Total net sales, {STRETCH}, {latest}: {charts.fmt(stretch.loc[latest, 'sales'], 'money')}.",
    )
    charts.seal(stretch.loc[latest, "sales"])
    charts.kpi_row([
        {"label": "Top 10 stores' share", "value": now["top10_share"], "kind": "percent",
         "delta": now["top10_share"] - before["top10_share"], "versus": f"vs {prior}", "neutral": True, "fill": now["top10_share"]},
        {"label": "Top 10% of stores' share", "value": now["top_decile_share"], "kind": "percent",
         "delta": now["top_decile_share"] - before["top_decile_share"], "versus": f"vs {prior}", "neutral": True, "fill": now["top_decile_share"]},
        {"label": f"{first} top stores still ordering (of {base_stores:,})", "value": still,
         "kind": "count", "delta": still - int(group.loc[prior, "active_stores"]),
         "versus": f"vs {prior}", "fill": still / base_stores},
        {"label": f"Their spend as a share of {first}", "value": spend, "kind": "percent",
         "delta": spend - group.loc[prior, "pct_of_2023"], "versus": f"vs {prior}", "fill": spend},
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
        f"Share of net sales, {STRETCH} of each year. Both groups come from ranking every store "
        "by its sales that year. Top 10 stores (gray line): the 10 biggest. "
        "Top 10% of stores (amber line): the biggest tenth of all stores, including those 10, which is "
        + in_words([f"{int(n):,} stores ({y})" for y, n in shares["top_decile_stores"].items()])
        + ".",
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
    retention = pd.DataFrame({
        "Year": group.index.astype(str),
        "Share": group["pct_of_2023"].values,
        "Note": [f"{pct(row.pct_of_2023)}<br>{int(row.active_stores):,} stores" for row in group.itertuples()],
    })
    charts.show(charts.trend_line(retention, "Year", "Share", kind="percent", notes="Note"))


# ---------------------------------------------------------------- screen 4

@st.cache_data(ttl=600)
def load_category_change():
    return metrics.category_change(db.get_engine())


@st.cache_data(ttl=600)
def load_category_trend():
    return metrics.category_trend(db.get_engine())


def screen_4():
    """Gaining and slipping: category changes 2026 vs 2025, and the top 10's yearly trend."""
    charts.screen_header("04 · Gaining and slipping", "Categories", "strip_categories_necks.jpg",
                         "Five bottles of schnapps")
    art.gain_and_slip()
    money = lambda value: charts.fmt(value, "money")  # noqa: E731
    years = load_stretch_sales().set_index("year")
    latest = int(years.index.max())
    prior = latest - 1

    change = load_category_change()  # biggest gain first
    change["name"] = change["category_name"].map(category_label)
    gains, losses = change.head(5), change.tail(5)
    gainer, loser = gains.iloc[0], losses.iloc[-1]
    net = years.loc[latest, "sales"] - years.loc[prior, "sales"]

    slipping = [mid_sentence(name) for name in losses["category_name"].iloc[::-1].head(3)]
    charts.takeaway(
        f"{gainer['name']} is gaining most, while {in_words(slipping)} are slipping most.",
        f"Total net sales, {STRETCH}: {money(years.loc[latest, 'sales'])} in {latest} "
        f"against {money(years.loc[prior, 'sales'])} in {prior}, a net change of {money(net)}.",
    )
    charts.seal(years.loc[latest, "sales"])
    # Each tile is a change in dollars, with that change as a percent of the year before.
    def against_prior(label, change, before):
        return {"label": label, "value": change, "kind": "money",
                "delta": change / before if before else None, "delta_kind": "percent",
                "versus": f"vs {prior}"}

    charts.kpi_row([
        against_prior(f"Biggest gain: {gainer['name']}", gainer["change"], gainer[f"sales_{prior}"]),
        against_prior(f"Biggest loss: {loser['name']}", loser["change"], loser[f"sales_{prior}"]),
        against_prior(f"Net change, {latest} vs {prior}", net, years.loc[prior, "sales"]),
    ])

    # Question 7: the biggest gains and the biggest losses.
    side = st.session_state.get("shown-gains", 5)
    charts.headline(
        f"{gainer['name']} gained {money(gainer['change'])}; "
        f"{mid_sentence(loser['category_name'])} lost {money(abs(loser['change']))}",
        f"Change in net sales, {latest} vs {prior}, {STRETCH}. "
        f"The {side} biggest gains and the {side} biggest losses.",
    )
    st.slider("Gains and losses shown on each side", 3, 10, 5, key="shown-gains")
    charts.show(charts.ranked_bar(pd.concat([change.head(side), change.tail(side)]), "name", "change", signed=True))

    # Question 8: a steady trend, not a one-year blip. A category is steady when
    # it moved the same way every year; the story is the steady one that moved most.
    trend = load_category_trend()
    trend["name"] = trend["category_name"].map(category_label)
    by_year = trend.pivot(index="name", columns="year", values="sales")
    steps = by_year.diff(axis=1).iloc[:, 1:]
    rose = list(by_year.index[(steps > 0).all(axis=1)])
    fell = list(by_year.index[(steps < 0).all(axis=1)])
    moved = by_year.iloc[:, -1] - by_year.iloc[:, 0]
    first = int(by_year.columns[0])
    story = moved[rose + fell].abs().idxmax() if rose + fell else moved.abs().idxmax()
    amount, pct = moved[story], moved[story] / by_year.loc[story].iloc[0]
    direction = "up" if amount > 0 else "down"
    if story in rose + fell:
        verb = "risen" if story in rose else "fallen"
        story_line = f"{story} has {verb} every year since {first}"
    else:
        story_line = f"{story} moved the most of the top 10 since {first}"
    steady_note = " ".join(
        f"{label} every year: {in_words([mid_sentence(n) for n in names])}." for label, names in (("Rose", rose), ("Fell", fell)) if names
    ) or "No category moved the same way every year."
    # The ten biggest categories overall, always keeping the one the headline names.
    biggest = list(trend.groupby("name")["sales"].sum().sort_values(ascending=False).index[:10])
    if story not in biggest:
        biggest[-1] = story
    picked = st.session_state.get("pick-lines", biggest)
    chosen_lines = list(dict.fromkeys([*picked, story]))  # the headline's category stays
    which = ("the 10 largest categories" if len(chosen_lines) == 10 and set(chosen_lines) == set(biggest)
             else f"the {len(chosen_lines)} categories chosen from the 10 largest")
    charts.headline(
        f"{story_line}, {direction} {money(abs(amount))} ({abs(pct):.1%})",
        f"Net sales by category, {STRETCH} of each year, {which} "
        f"over all years. {steady_note}",
    )
    st.multiselect("Categories shown", biggest, default=biggest, key="pick-lines")
    trend = trend[trend["name"].isin(chosen_lines)].copy()
    trend["Year"] = trend["year"].astype(str)
    charts.show(charts.trend_line(trend, "Year", "sales", series="name", highlight=story, label_all=True))


# The question each screen answers, shown in the banner at its top.
QUESTIONS = {
    "Revenue": "Where does our revenue come from?",
    "Growth": "Are we growing, and is it coming from everywhere or a few places?",
    "Big stores": "How much do we depend on our biggest buyers, and do they keep ordering?",
    "Categories": "What is gaining ground and what is slipping?",
}

# ---------------------------------------------------------------- cover and menu

SCREENS = {
    "Cover": None,
    "Revenue": screen_1,
    "Growth": screen_2,
    "Big stores": screen_3,
    "Categories": screen_4,
}
MENU = dict(zip(SCREENS, ["Cover", "01 Revenue", "02 Growth", "03 Big stores", "04 Categories"]))
def open_screen(name):
    st.session_state["screen"] = name

def answers():
    """Sally's four questions in plain words, each with our answer from the data.

    Built from the same loaders as the screens, so a figure here is the figure there.
    """
    money = lambda value: charts.fmt(value, "money")  # noqa: E731
    pct = lambda value: charts.fmt(value, "percent")  # noqa: E731
    size = lambda value: charts.fmt(abs(value), "percent")  # noqa: E731

    categories, counties = load_categories(), load_counties()
    category, county = categories.iloc[0], counties.iloc[0]
    category_name, county_name = category_label(category["category_name"]), county["county_name"].title()
    one = [
        f"**{category_name} lead on product:** {money(category['sales'])}, or {pct(category['share'])} of all sales.",
        f"**{county_name} County leads on place:** {money(county['sales'])}, or {pct(county['share'])} of all sales.",
    ]

    years = load_stretch_sales().set_index("year")
    latest = int(years.index.max())
    now, earlier = years.loc[latest], years.loc[latest - 1]
    changes = load_county_change()
    shrank = int((changes["change"] < 0).sum())
    half = metrics.concentration(changes)
    top_county = half["county_name"].iloc[0].title()
    who = (f"{top_county} County alone accounts for" if len(half) == 1
           else f"{len(half)} counties, led by {top_county} County, account for")
    fell = now["change"] < 0
    two = [
        f"**{'Not right now.' if fell else 'Yes.'}** Comparing the same stretch of the year (January 1 to October 30), "
        f"sales {rose_or_fell(now['change_pct'])} {size(now['change_pct'])} in {latest}, after they "
        f"{rose_or_fell(earlier['change_pct'])} {size(earlier['change_pct'])} in {latest - 1}.",
        f"**It is concentrated, not everywhere:** {shrank} of {len(changes)} counties shrank, and {who} "
        f"more than half of the {'decline' if fell else 'gain'}.",
    ]

    shares, group = load_store_concentration().set_index("year"), load_store_retention().set_index("year")
    first, last = shares.index.min(), shares.index.max()
    base, still = int(group.loc[first, "active_stores"]), int(group.loc[last, "active_stores"])
    kept = group.loc[last, "pct_of_2023"]
    three = [
        f"**A small group carries us:** the top 10% of stores bring in {pct(shares.loc[last, 'top_decile_share'])} of sales.",
        f"**{'Most keep ordering' if still / base >= 0.5 else 'Many have stopped ordering'}:** {still:,} of the "
        f"{base:,} biggest {first} stores still buy from us.",
        f"**Their spending has {'slipped' if kept < 1 else 'grown'}:** together they spend {pct(kept)} of what they "
        f"spent in {first}.",
    ]

    change = load_category_change()
    change["name"] = change["category_name"].map(category_label)
    gainer, loser = change.iloc[0], change.iloc[-1]
    slipping = [mid_sentence(name) for name in change["category_name"].iloc[::-1].head(3)]
    four = [
        f"**Gaining most:** {gainer['name']}, up {money(gainer['change'])}.",
        f"**Slipping most:** {in_words(slipping)}.",
        f"**Biggest single loss:** {mid_sentence(loser['category_name'])}, down {money(abs(loser['change']))}.",
    ]

    january = [
        f"**Defend** {county_name} County and our biggest stores. They carry the business.",
        f"**Find out why** {top_county} County is shrinking. That is where most of the decline sits.",
        f"**Push** {mid_sentence(gainer['category_name'])}. **Look hard at** {in_words(slipping)}, which are slipping most.",
    ]
    return [
        ("01 Revenue", "Which products and which parts of Iowa bring in most of our sales?", one),
        ("02 Growth", "Are we really growing, and is it coming from everywhere or just a few places?", two),
        ("03 Big stores", "How much do we depend on our biggest buyers, and do they keep ordering?", three),
        ("04 Categories", "Which categories are rising and which are fading?", four),
    ], january


def cover():
    """Where the app opens: the database, Sally's four questions with our answers, and what to do next."""
    art.cover_hero(db.get_engine().url.database)
    first_day, last_day = load_dates(None)
    cards, january = answers()
    st.subheader("Overview: what we found")
    for row in (cards[:2], cards[2:]):
        for column, (name, question, answer) in zip(st.columns(2), row):
            with column.container(border=True, key=f"card-{name[:2]}"):
                st.caption(name.upper())
                st.markdown(f"**{question}**")
                st.markdown(chr(10).join(f"- {line}" for line in answer).replace("$", chr(92) + "$"))
                screen = next(key for key, label in MENU.items() if label == name)
                st.button("See the detail", key=f"open {screen}", on_click=open_screen, args=(screen,))
    st.subheader("What this points to for January")
    for line in january:
        st.markdown(f"- {line}")
    st.caption("These are suggestions from the figures. Where to push and pull back is your call.")
    st.subheader("Why you can trust these numbers")
    st.write(f"Every screen shows its total with a \"ties to the sales records\" badge, and the same total is "
             f"added up two ways in our tests. The data runs from {long_date(first_day)} to {long_date(last_day)}. "
             "Year-over-year comparisons always use January 1 to October 30, so each year covers the same days.")


art.menu_style()
chosen = st.sidebar.radio("Screen", list(SCREENS), format_func=MENU.get, key="screen")
art.farmer(st.sidebar.toggle("Show the farmer", value=True))
if chosen == "Cover":
    cover()
else:
    charts.question_banner(QUESTIONS[chosen])
    SCREENS[chosen]()
