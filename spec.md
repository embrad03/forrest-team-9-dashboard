# Dashboard spec

## Stakeholder and decision

- **Reader:** Sally Carrera, VP of Sales, Prairie State Spirits.
- **Decision:** At the early-January sales planning meeting, she decides where her sales team spends its time next year: which products to push or pull back, and which parts of Iowa to focus on.
- **Trust requirement:** Every number must tie out to the sales records. Last spring two reports gave two different totals for the same quarter, so a figure that cannot be reconciled is not shown.

## Framed questions

Data window: 2023-01-02 to 2026-10-30. 2026 is a partial year, so every year-over-year comparison uses the same stretch, January 1 to October 30, in each year.

**Brief question 1: Where does our revenue come from?**

1. Which 10 product categories bring in the most sales dollars, and what share of total sales is each?
2. Which 10 Iowa counties bring in the most sales dollars, and what share of total sales is each?

**Brief question 2: Are we growing, and is it coming from everywhere or a few places?**

3. Comparing January 1 to October 30 of each year (2023 to 2026), how have total sales dollars changed year over year, in dollars and percent?
4. In the same stretch, 2026 against 2025, which counties grew, which shrank, and how many counties account for most of the net change?

**Brief question 3: How much do we depend on our biggest buyers, and do they keep ordering?**

5. What share of total sales dollars comes from the top 10 stores, and from the top 10% of stores?
6. Of the top 10% of stores in 2023, how many still ordered in each later year, and how many dollars are they still spending compared with 2023?

**Brief question 4: What is gaining ground and what is slipping?**

7. Comparing January 1 to October 30, 2026 against the same stretch of 2025, which 5 categories gained the most sales dollars and which 5 lost the most?
8. For the top categories, did sales rise or fall in each year from 2023 to 2026 over the same stretch, so a steady trend is separate from a one-year blip?

## Metric definitions

**Agreed ground rules**

- **Sales** means net sales dollars: the sum of `sales.sale_dollars` over every line, with the 10,680 negative lines (returns and credits) included. This ties to the sales records to the penny. Total across all data: about $1.659 billion.
- **Uncategorized:** 26 sales lines ($66,135) have no category. Category views show them as an "Uncategorized" row so the total still ties out.
- **Same stretch:** year-over-year comparisons use January 1 to October 30 in every year, because 2026 ends October 30.

**Stretch rule:** "same stretch" means `ordered_on` from January 1 through October 30 of each year (month-day on or before 10-30). October 31 of earlier years is excluded because the data ends 2026-10-30.

**Store groups:** "top 10%" means the top `ceil(0.10 x N)` stores, ranked by net sales in the stretch, where N is the number of stores with at least one sales line in that stretch. Ranked separately for each year. The **2023 group** is the top 10% of stores for the 2023 stretch, then followed forward. A store is **still ordering** in a later year if it has at least one sales line in that year's stretch.

| ID | Metric | Formula | Granularity (one row per) | Filters | Source |
|---|---|---|---|---|---|
| M1 | Net sales by category, and share of total | `SUM(sale_dollars)` per category; share = category sales / total sales of the same period | category (plus an "Uncategorized" row for lines with no category) | date range chosen by the viewer | `sales.sale_dollars`, `sales.category_code`, `sales.ordered_on`; `category.category_name` (left join) |
| M2 | Net sales by county, and share of total | `SUM(sale_dollars)` per county; share = county sales / total sales of the same period | county | date range chosen by the viewer | `sales.sale_dollars`, `sales.store_no`, `sales.ordered_on`; `store.county_fips`; `county.county_name` |
| M3 | Same-stretch net sales and year-over-year change | `SUM(sale_dollars)` in the stretch; change $ = this year - prior year; change % = change $ / prior year | year (2023 to 2026) | stretch Jan 1 to Oct 30 | `sales.sale_dollars`, `sales.ordered_on` |
| M4 | County change, 2026 vs 2025 | county stretch sales 2026 - county stretch sales 2025; grew if > 0, shrank if < 0; concentration = fewest counties, ranked by change in the direction of the net change, whose changes add up to at least half of the net change | county | stretch Jan 1 to Oct 30; years 2025 and 2026 | `sales.sale_dollars`, `sales.ordered_on`, `sales.store_no`; `store.county_fips`; `county.county_name` |
| M5 | Store concentration | share = `SUM(sale_dollars)` of the top 10 stores (and of the top 10%) / total sales of the stretch | year (2023 to 2026) | stretch Jan 1 to Oct 30 | `sales.sale_dollars`, `sales.store_no`, `sales.ordered_on` |
| M6 | 2023 top-store group: retention | active stores = count of 2023-group stores with at least one sale in the year's stretch; group sales = their `SUM(sale_dollars)`; percent of 2023 = group sales / 2023 group sales | year (2023 to 2026) | stretch Jan 1 to Oct 30; the fixed 2023 group | `sales.sale_dollars`, `sales.store_no`, `sales.ordered_on` |
| M7 | Category change, 2026 vs 2025 | category stretch sales 2026 - category stretch sales 2025 (also as percent of 2025); 5 largest gains and 5 largest losses by dollars | category (incl. "Uncategorized") | stretch Jan 1 to Oct 30; years 2025 and 2026 | `sales.sale_dollars`, `sales.category_code`, `sales.ordered_on`; `category.category_name` |
| M8 | Category trend by year | category stretch sales for each year 2023 to 2026, for the 10 categories with the most sales in M1 | category x year | stretch Jan 1 to Oct 30 | `sales.sale_dollars`, `sales.category_code`, `sales.ordered_on`; `category.category_name` |

**Reconciliation rule:** the category rows of M1, M7 and M8 and the county rows of M2 and M4 each add up to the total of the same period from `SUM(sales.sale_dollars)`.

## Data sources

All confirmed by read-only queries on `prairie_spirits`. Every sales line matches a store and a county; 26 lines (about $66K) have no category.

| Table | Columns used | Used for |
|---|---|---|
| `sales` | `sale_dollars`, `ordered_on`, `store_no`, `category_code` | every metric; one row per sales line (9,750,916 rows, 2023-01-02 to 2026-10-30) |
| `store` | `store_no`, `county_fips` | linking sales to a county |
| `county` | `county_fips`, `county_name` | county names |
| `category` | `category_code`, `category_name` | category names |

## Screens and interactions

One screen for each of Sally's four questions, in the order of her email. Every screen shows its total, so the figures can be checked against the sales records.

| Screen | Answers framed questions | Shows | Filters |
|---|---|---|---|
| **1. Where revenue comes from** | 1, 2 | M1 top 10 categories and their share of sales; M2 top 10 counties and their share of sales | **Year**: dropdown with 2023, 2024, 2025, 2026 (to Oct 30) and All years; sets the period for both lists |
| **2. Are we growing?** | 3, 4 | M3 same-stretch sales by year with change in dollars and percent; M4 counties that grew and shrank, 2026 vs 2025, and how concentrated the change is | None. The January 1 to October 30 stretch is fixed so the comparison stays fair |
| **3. Reliance on big stores** | 5, 6 | M5 share of sales from the top 10 stores and the top 10%, for each year; M6 the 2023 top group's active stores and dollars by year | None |
| **4. Gaining and slipping** | 7, 8 | M7 the 5 largest category gains and 5 largest losses, 2026 vs 2025; M8 yearly trend for the top 10 categories | None |

## Acceptance criteria

## Out of scope
