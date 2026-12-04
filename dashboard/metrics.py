"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

import datetime

import pandas as pd
import sqlalchemy
from sqlalchemy import text


def read_sql(engine: sqlalchemy.Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run one read-only query and hand back the rows.

    Values from filters go in `params` (written `:name` in the SQL), never
    pasted into the SQL text.
    """
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def about(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What this database is, in one row. Every course database has it."""
    return read_sql(engine, "SELECT display_name, description, granularity FROM meta.about")



# The "same stretch" rule (spec.md): January 1 to October 30 of each year,
# because the data ends 2026-10-30. Every year-over-year figure filters with it.
IN_STRETCH = "(EXTRACT(month FROM ordered_on), EXTRACT(day FROM ordered_on)) <= (10, 30)"

# The period a Screen 1 figure covers: one year (or All years when :year is
# null), cut to January 1 to October 30 when :stretch is true. The stretch lets
# a year be compared fairly with 2026, which ends October 30.
IN_PERIOD = f"""(CAST(:year AS int) IS NULL OR EXTRACT(year FROM ordered_on) = :year)
          AND (NOT CAST(:stretch AS boolean) OR {IN_STRETCH})"""


def category_sales(
    engine: sqlalchemy.Engine, year: int | None = None, stretch: bool = False
) -> pd.DataFrame:
    """M1: net sales and share of total for every category, biggest first.

    `year` is 2023 to 2026, or None for All years; stretch=True keeps only
    January 1 to October 30. Lines with no category appear as an
    "Uncategorized" row, so the rows add up to the period total.
    Columns: category_name, sales (dollars), share (0 to 1).
    """
    return read_sql(
        engine,
        f"""
        SELECT COALESCE(c.category_name, 'Uncategorized') AS category_name,
               SUM(s.sale_dollars)::float8 AS sales,
               (SUM(s.sale_dollars) / SUM(SUM(s.sale_dollars)) OVER ())::float8 AS share
        FROM sales s
        LEFT JOIN category c USING (category_code)
        WHERE {IN_PERIOD.replace('ordered_on', 's.ordered_on')}
        GROUP BY 1
        ORDER BY sales DESC
        """,
        {"year": year, "stretch": stretch},
    )


def county_sales(
    engine: sqlalchemy.Engine, year: int | None = None, stretch: bool = False
) -> pd.DataFrame:
    """M2: net sales and share of total for every county, biggest first.

    `year` is 2023 to 2026, or None for All years; stretch=True keeps only
    January 1 to October 30. Every sales line belongs to a store in a county,
    so the rows add up to the period total.
    Columns: county_name, sales (dollars), share (0 to 1).
    """
    return read_sql(
        engine,
        f"""
        SELECT co.county_name,
               SUM(s.sale_dollars)::float8 AS sales,
               (SUM(s.sale_dollars) / SUM(SUM(s.sale_dollars)) OVER ())::float8 AS share
        FROM sales s
        JOIN store st USING (store_no)
        JOIN county co ON co.county_fips = st.county_fips
        WHERE {IN_PERIOD.replace('ordered_on', 's.ordered_on')}
        GROUP BY co.county_name
        ORDER BY sales DESC
        """,
        {"year": year, "stretch": stretch},
    )


def sales_dates(
    engine: sqlalchemy.Engine, year: int | None = None
) -> tuple[datetime.date, datetime.date]:
    """The first and last order dates on record in a year, or over All years (None)."""
    df = read_sql(
        engine,
        """
        SELECT MIN(ordered_on) AS first, MAX(ordered_on) AS last FROM sales
        WHERE (CAST(:year AS int) IS NULL OR EXTRACT(year FROM ordered_on) = :year)
        """,
        {"year": year},
    )
    return df.loc[0, "first"], df.loc[0, "last"]


def period_total(engine: sqlalchemy.Engine, year: int | None = None, stretch: bool = False) -> float:
    """Total net sales for the period: the one number every screen shows (AC-19).

    `year` and `stretch` as in category_sales.
    """
    df = read_sql(
        engine,
        f"""
        SELECT COALESCE(SUM(sale_dollars), 0)::float8 AS total
        FROM sales
        WHERE {IN_PERIOD}
        """,
        {"year": year, "stretch": stretch},
    )
    return float(df.loc[0, "total"])


def stretch_sales(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M3: same-stretch (January 1 to October 30) net sales and change, by year.

    One row per year, 2023 to 2026, oldest first. October 31 of earlier years
    is left out, so every year covers the same days. 2024 includes February 29
    ($1.33M); without it, 2024 would be about 0.3% below 2023.
    Columns: year (int), sales (dollars), change (dollars against the prior
    year), change_pct (change / prior year, 0 to 1 scale). The first year has
    no prior year, so its change and change_pct are empty.
    """
    return read_sql(
        engine,
        f"""
        WITH yearly AS (
            SELECT EXTRACT(year FROM ordered_on)::int AS year,
                   SUM(sale_dollars) AS sales
            FROM sales
            WHERE {IN_STRETCH}
            GROUP BY 1
        )
        SELECT year,
               sales::float8 AS sales,
               (sales - LAG(sales) OVER (ORDER BY year))::float8 AS change,
               (sales / LAG(sales) OVER (ORDER BY year) - 1)::float8 AS change_pct
        FROM yearly
        ORDER BY year
        """,
    )


def category_trend(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M8: same-stretch net sales for each year, for the 10 biggest categories.

    The 10 categories are the All years top 10 from M1 (category_sales).
    Each has one row per year, 2023 to 2026, so 40 rows in all, biggest
    category first and oldest year first.
    Columns: category_name, year (int), sales (dollars).
    """
    return read_sql(
        engine,
        f"""
        WITH top10 AS (
            SELECT c.category_name,
                   ROW_NUMBER() OVER (ORDER BY SUM(s.sale_dollars) DESC) AS rnk
            FROM sales s
            JOIN category c USING (category_code)
            GROUP BY c.category_name
            ORDER BY SUM(s.sale_dollars) DESC
            LIMIT 10
        )
        SELECT t.category_name,
               EXTRACT(year FROM s.ordered_on)::int AS year,
               SUM(s.sale_dollars)::float8 AS sales
        FROM sales s
        JOIN category c USING (category_code)
        JOIN top10 t ON t.category_name = c.category_name
        WHERE {IN_STRETCH.replace('ordered_on', 's.ordered_on')}
        GROUP BY t.rnk, t.category_name, 2
        ORDER BY t.rnk, year
        """,
    )


def county_change(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M4: each county's same-stretch net sales in 2025 and 2026, and the change.

    One row per county, biggest decline first. A county that grew has a
    positive change; one that shrank has a negative change. The changes add
    up to the net change between the two years.
    Columns: county_name, sales_2025, sales_2026, change (dollars).
    """
    return read_sql(
        engine,
        f"""
        SELECT c.county_name,
               COALESCE(SUM(s.sale_dollars) FILTER (WHERE EXTRACT(year FROM s.ordered_on) = 2025), 0)::float8 AS sales_2025,
               COALESCE(SUM(s.sale_dollars) FILTER (WHERE EXTRACT(year FROM s.ordered_on) = 2026), 0)::float8 AS sales_2026,
               COALESCE(SUM(s.sale_dollars) FILTER (WHERE EXTRACT(year FROM s.ordered_on) = 2026), 0)::float8
               - COALESCE(SUM(s.sale_dollars) FILTER (WHERE EXTRACT(year FROM s.ordered_on) = 2025), 0)::float8 AS change
        FROM sales s
        JOIN store st USING (store_no)
        JOIN county c USING (county_fips)
        WHERE EXTRACT(year FROM s.ordered_on) IN (2025, 2026)
          AND {IN_STRETCH.replace('ordered_on', 's.ordered_on')}
        GROUP BY c.county_name
        ORDER BY change, c.county_name
        """,
    )


def county_concentration(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M4: the fewest counties whose changes add up to at least half of the net change.

    Counties are ranked by change in the direction of the net change (the
    biggest decliners first when sales fell overall), and taken one at a
    time until they reach half. Columns as in county_change.
    """
    return concentration(county_change(engine))


def concentration(df: pd.DataFrame) -> pd.DataFrame:
    """county_concentration worked out from an already loaded county_change table."""
    net = df["change"].sum()
    # Biggest moves in the direction of the net change come first.
    ranked = df.sort_values("change", ascending=net < 0).reset_index(drop=True)
    cumulative = ranked["change"].cumsum()
    stop = int((cumulative.abs() >= abs(net) / 2).idxmax())
    return ranked.iloc[: stop + 1].reset_index(drop=True)


def category_change(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M7: each category's same-stretch net sales in 2025 and 2026, and the change.

    One row per category, biggest gain first, with an "Uncategorized" row so
    the changes add up to the net change between the two years.
    Columns: category_name, sales_2025, sales_2026, change (dollars).
    """
    return read_sql(
        engine,
        f"""
        WITH by_year AS (
            SELECT COALESCE(c.category_name, 'Uncategorized') AS category_name,
                   COALESCE(SUM(s.sale_dollars) FILTER (WHERE EXTRACT(year FROM s.ordered_on) = 2025), 0)::float8 AS sales_2025,
                   COALESCE(SUM(s.sale_dollars) FILTER (WHERE EXTRACT(year FROM s.ordered_on) = 2026), 0)::float8 AS sales_2026
            FROM sales s
            LEFT JOIN category c USING (category_code)
            WHERE EXTRACT(year FROM s.ordered_on) IN (2025, 2026)
              AND {IN_STRETCH.replace('ordered_on', 's.ordered_on')}
            GROUP BY 1
        )
        SELECT category_name, sales_2025, sales_2026, sales_2026 - sales_2025 AS change
        FROM by_year
        ORDER BY change DESC, category_name
        """,
    )


# Each store's same-stretch sales, ranked within its year, biggest first.
# `stores` counts the stores with a sale that year, so "top 10%" (spec.md) is
# rnk <= CEIL(stores / 10.0). M5 and M6 share it so the rule lives in one place.
RANKED_STORES = f"""
        store_year AS (
            SELECT EXTRACT(year FROM ordered_on)::int AS year,
                   store_no,
                   SUM(sale_dollars) AS sales
            FROM sales
            WHERE {IN_STRETCH}
            GROUP BY 1, 2
        ),
        ranked AS (
            SELECT year, store_no, sales,
                   ROW_NUMBER() OVER (PARTITION BY year ORDER BY sales DESC, store_no) AS rnk,
                   COUNT(*) OVER (PARTITION BY year) AS stores
            FROM store_year
        )
"""


def store_concentration(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M5: how much of each year's same-stretch sales the biggest stores hold.

    One row per year, 2023 to 2026. Stores are ranked by their stretch
    sales; the top 10% is rounded up (2,080 stores gives 208, 2,135 gives 214).
    Columns: year (int), stores (stores with sales that year), top10_share
    (top 10 stores / all sales, 0 to 1), top_decile_stores (how many stores
    make up the top 10%), top_decile_share (their share of sales, 0 to 1).
    """
    return read_sql(
        engine,
        f"""
        WITH {RANKED_STORES}
        SELECT year,
               MAX(stores)::int AS stores,
               (SUM(sales) FILTER (WHERE rnk <= 10) / SUM(sales))::float8 AS top10_share,
               CEIL(MAX(stores) / 10.0)::int AS top_decile_stores,
               (SUM(sales) FILTER (WHERE rnk <= CEIL(stores / 10.0)) / SUM(sales))::float8 AS top_decile_share
        FROM ranked
        GROUP BY year
        ORDER BY year
        """,
    )


def store_retention(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """M6: the 2023 top group of stores, followed forward, same stretch.

    The group is the top 10% (rounded up) of stores by 2023 stretch sales,
    fixed from then on. A store is still ordering in a year if it has at least
    one sales line in that year's stretch.
    One row per year, 2023 to 2026, oldest first.
    Columns: year (int), active_stores (group stores still ordering),
    group_sales (their dollars), pct_of_2023 (group_sales / the group's 2023
    dollars, 0 to 1 scale).
    """
    return read_sql(
        engine,
        f"""
        WITH {RANKED_STORES},
        top_group AS (  -- chosen on 2023, then held fixed
            SELECT store_no
            FROM ranked
            WHERE year = 2023 AND rnk <= CEIL(stores / 10.0)
        ),
        followed AS (
            SELECT r.year,
                   COUNT(*) AS active_stores,
                   SUM(r.sales) AS group_sales
            FROM ranked r
            JOIN top_group USING (store_no)
            GROUP BY r.year
        )
        SELECT year,
               active_stores::int AS active_stores,
               group_sales::float8 AS group_sales,
               (group_sales / MAX(group_sales) FILTER (WHERE year = 2023) OVER ())::float8 AS pct_of_2023
        FROM followed
        ORDER BY year
        """,
    )
