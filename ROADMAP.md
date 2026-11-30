# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | |

## Critical path

<Which Issues block which; filled in from the spec.>

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>

## Task draft

Decision: Screen 1 opens on All years (AC-1 and its drawing). T14 adds a note
to the filter-default style rule in `design.md` naming Screen 1 as the
exception; tell a Design Lead.

Filter note (T14): with 2026 picked, the prior-year tile compares with
January 1 to October 30, 2025. No tile comparison for 2023 or All years.

| Task | Phase | Title | AC | Tests | Depends on | Assignee | Issue |
|---|---|---|---|---|---|---|---|
| T1 | 1 | Connect and deploy hello-world | none | Tests: none new; the full suite stays green | none | npotisit | #5 |
| T2 | 2 | M1 category sales and share, plus period total | AC-1, 2, 3, 19 | test_ac1_top10_categories, test_ac2_top_categories_2025, test_ac3_categories_reconcile, test_ac19_period_total_reconciles | T1 | npotisit | #6 |
| T3 | 2 | M2 county sales and share | AC-4, 5 | test_ac4_top10_counties, test_ac5_counties_reconcile | T2 | hjcelinaseo-collab | #7 |
| T4 | 2 | M3 same-stretch sales by year | AC-7, 8, 9 | test_ac7_stretch_sales_reconcile, test_ac8_yoy_change, test_ac9_oct31_excluded | T1 | AndrewWolf26 | #8 |
| T5 | 2 | M4 county change, 2026 vs 2025 | AC-10, 11 | test_ac10_county_changes_reconcile, test_ac11_dallas_over_half | T4 | npotisit | #9 |
| T6 | 2 | M5 store concentration | AC-12, 13 | test_ac12_top10_share_reconciles, test_ac13_top_decile_share_reconciles | T4 | hjcelinaseo-collab | #10 |
| T7 | 2 | M6 2023 top-store retention | AC-14, 15 | test_ac14_2023_group_reconciles, test_ac15_retention_reconciles | T6 | AndrewWolf26 | #11 |
| T8 | 2 | M7 category gains and losses | AC-16, 17 | test_ac16_top_gains, test_ac17_top_losses, test_m7_changes_reconcile | T4 | npotisit | #12 |
| T9 | 2 | M8 category trend by year | AC-18 | test_ac18_category_trend_reconciles | T2, T4 | hjcelinaseo-collab | #13 |
| T10 | 3 | Screen 1 view and screen menu | AC-1, 4, 19 | test_ac1_screen1_categories, test_ac4_screen1_counties, test_ac19_screen1_total | T2, T3, T4, T5, T6, T7, T8, T9 | embrad03 | #14 |
| T11 | 3 | Screen 2 view: Are we growing? | AC-7, 8, 10, 11, 19 | test_ac7_screen2_sales, test_ac8_screen2_change, test_ac10_screen2_county_counts, test_ac11_screen2_dallas, test_ac19_screen2_total | T10 | AndrewWolf26 | #15 |
| T12 | 3 | Screen 3 view: Reliance on big stores | AC-12, 13, 14, 15, 19 | test_ac12_screen3_top10, test_ac13_screen3_top_decile, test_ac14_screen3_group, test_ac15_screen3_retention, test_ac19_screen3_total | T10 | shahis22-oss | #16 |
| T13 | 3 | Screen 4 view: Gaining and slipping | AC-16, 17, 18, 19 | test_ac16_screen4_gains, test_ac17_screen4_losses, test_ac18_screen4_trends, test_ac19_screen4_total | T10 | shahis22-oss | #17 |
| T14 | 4 | Year dropdown on Screen 1 | AC-3, 5, 6, 19 | test_ac6_year_sets_both_lists, test_ac3_ac5_screen1_reconciles_each_year, test_ac19_screen1_total_each_year, test_prior_year_tile_same_stretch_reconciles | T10, T11, T12, T13 | shahis22-oss | #18 |
| T15 | 5 | Check every style rule on all screens | none | Tests: none new; the full suite stays green | T14 | embrad03 | #19 |
| T16 | 5 | Remove mockup.py, add live link, final deploy | none | Tests: none new; the full suite stays green | T15 | embrad03 | #20 |
| T17 | 6 | Make it yours | none | Any new number on screen gets a reconciliation test; the full suite stays green | T15, T16 | npotisit | #21 |

Task criteria for tasks without AC IDs:

- T1: the connection tests pass; the live test page shows it is connected to
  `prairie_spirits`; no password is committed.
- T15: every style rule in `design.md` is checked on all four screens
  (including the All years exception) and every failure is fixed.
- T16: `mockup.py` is deleted; the README's live link opens the app; the live
  app shows all four screens.
- T17: `## Make it yours` in `design.md` on `main` says what the team made its
  own; the app opens on a cover page with the database's name and the
  stakeholder brief, word for word; the full suite passes.
