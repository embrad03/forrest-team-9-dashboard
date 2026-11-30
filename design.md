# Design

How the dashboard looks: each screen as drawn, and the style rules every
chart follows. `/dashkit:design` draws the screens from `spec.md` and builds
`mockup.py`; `/dashkit:review-dashboard` checks the finished app against this
file. The rules live in code in `dashboard/charts.py` and
`.streamlit/config.toml`; change a rule here and there together. Once the
dashboard is finished, the team makes the look its own in Make it yours
(`/dashkit:make-it-yours`).

---

## Screens

### Chart choices

| Q | Question | Chart | Why | Tiles on the screen |
|---|---|---|---|---|
| 1 | Top 10 categories and their share of sales | Horizontal bars, largest on top (`ranked_bar`), share in each label | Items ranked by size; 10 parts is too many for a percent chart | **Screen 1:** Total sales for the chosen year; Top category and its share; Top county and its share; Uncategorized dollars. Compared to the year before when one year is picked (none for 2023); no comparison for All years |
| 2 | Top 10 counties and their share of sales | Horizontal bars (`ranked_bar`) | Items ranked by size | (Screen 1 tiles) |
| 3 | Sales by year, same stretch, 2023 to 2026 | Line (`trend_line`); dollar and percent change in the tiles | Change over time | **Screen 2:** 2026 stretch sales vs 2025; Change %; Counties that shrank (of 99); Counties making up half the decline |
| 4 | Counties that grew or shrank, 2026 vs 2025, and how concentrated | Horizontal bars of the 10 biggest decliners and gainers; losses red | Items ranked by size; red only for a loss | (Screen 2 tiles) |
| 5 | Share of sales from the top 10 stores and the top 10% | Line (`trend_line`), two lines, by year | Change over time; a flat line is the answer, exact numbers in the tiles | **Screen 3:** Top 10 stores' share vs 2025; Top 10% share vs 2025; 2023 group still ordering (of 208); Their spend as % of 2023 |
| 6 | The 2023 top group: stores still ordering and dollars vs 2023 | Line (`trend_line`) of % of 2023 dollars, active stores in the headline | Change over time | (Screen 3 tiles) |
| 7 | 5 biggest category gains and 5 biggest losses, 2026 vs 2025 | Horizontal bars (`ranked_bar`); gains in the accent color, losses red | Items ranked by size | **Screen 4:** Biggest gainer; Biggest loser; Net change 2026 vs 2025 |
| 8 | Yearly trend of the top 10 categories | Line (`trend_line`), one line per category; the category named in the headline in the accent color, the other nine gray | Change over time; one accent, everything else gray | (Screen 4 tiles) |


---

## Make it yours

<What your team made its own, and why, in a few sentences, in your own words. Written at the end of /dashkit:make-it-yours.>

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with one sentence stating the main takeaway, then a row
  of three or four headline numbers (`charts.kpi_row`), each shown against a
  comparison: last year, a target, or the average.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  show the most recent complete period.
- The cover page, where the app opens, is the exception to the rules above:
  it shows the database's name and the stakeholder brief, word for word, and
  needs no takeaway, headline numbers, or filters. How it looks is the
  team's, from Make it yours.

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |

Anything else (a distribution, two measures against each other): agree on
the chart with the team before building it, and add a row here.

### Words

- Every section's headline states its takeaway with the number, computed
  from the data: "The South earns 35% of sales", not "Sales by region"
  (`charts.headline`).
- Under the headline, one caption: the metric, its period, and its filters,
  as `spec.md` defines them.
- Labels in plain words, never column names: "Revenue", not
  `total_revenue`. Sentence case.

### Numbers

- Money in whole dollars ($1,234), with cents under $10 ($5.65); counts
  with separators (1,234); percentages to one decimal (12.3%).
- Bars start at zero.

### Color

- One accent color for what the headline is about; neutral gray for
  everything else; red only for a loss or a miss.
- A category keeps the same color on every chart.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
