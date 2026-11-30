# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | #5 |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | #6, #7, #8, #9, #10, #11, #12, #13 |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | #14, #15, #16, #17 |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | #18 |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | #19, #20 |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | #21 |

## Critical path

Longest chain (a delay on any of these delays the finish):
#5 → #8 → #10 → #11 → #14 → #15, #16, #17 → #18 → #19 → #20 → #21

What blocks what:

- #5 (connection) blocks #6 and #8.
- #6 (category sales) blocks #7 and #13.
- #8 (same-stretch sales) blocks #9, #10, #12, and #13.
- #10 (store concentration) blocks #11.
- #6 to #13 (the whole data layer) block #14.
- #14 (Screen 1 and the screen menu) blocks #15, #16, and #17, which can be
  built at the same time.
- #14 to #17 (all screens) block #18, then #19, then #20.
- #19 and #20 block #21.

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>
