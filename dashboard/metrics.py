"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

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



def category_sales(engine: sqlalchemy.Engine, year: int | None = None) -> pd.DataFrame:
    """M1: net sales and share of total for every category, biggest first.

    `year` is 2023 to 2026, or None for All years. Lines with no category
    appear as an "Uncategorized" row, so the rows add up to the period total.
    Columns: category_name, sales (dollars), share (0 to 1).
    """
    return read_sql(
        engine,
        """
        SELECT COALESCE(c.category_name, 'Uncategorized') AS category_name,
               SUM(s.sale_dollars)::float8 AS sales,
               (SUM(s.sale_dollars) / SUM(SUM(s.sale_dollars)) OVER ())::float8 AS share
        FROM sales s
        LEFT JOIN category c USING (category_code)
        WHERE (CAST(:year AS int) IS NULL OR EXTRACT(year FROM s.ordered_on) = :year)
        GROUP BY 1
        ORDER BY sales DESC
        """,
        {"year": year},
    )


def county_sales(engine: sqlalchemy.Engine, year: int | None = None) -> pd.DataFrame:
    """M2: net sales and share of total for every county, biggest first.

    `year` is 2023 to 2026, or None for All years. Every sales line belongs
    to a store in a county, so the rows add up to the period total.
    Columns: county_name, sales (dollars), share (0 to 1).
    """
    return read_sql(
        engine,
        """
        SELECT co.county_name,
               SUM(s.sale_dollars)::float8 AS sales,
               (SUM(s.sale_dollars) / SUM(SUM(s.sale_dollars)) OVER ())::float8 AS share
        FROM sales s
        JOIN store st USING (store_no)
        JOIN county co ON co.county_fips = st.county_fips
        WHERE (CAST(:year AS int) IS NULL OR EXTRACT(year FROM s.ordered_on) = :year)
        GROUP BY co.county_name
        ORDER BY sales DESC
        """,
        {"year": year},
    )


def period_total(engine: sqlalchemy.Engine, year: int | None = None) -> float:
    """Total net sales for the period: the one number every screen shows (AC-19)."""
    df = read_sql(
        engine,
        """
        SELECT COALESCE(SUM(sale_dollars), 0)::float8 AS total
        FROM sales
        WHERE (CAST(:year AS int) IS NULL OR EXTRACT(year FROM ordered_on) = :year)
        """,
        {"year": year},
    )
    return float(df.loc[0, "total"])
