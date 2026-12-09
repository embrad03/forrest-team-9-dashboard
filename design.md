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


### Screen drawings

Headline numbers in the drawings are the spec's values (as of 2026-10-30); the
app computes them from the data. Every screen also shows its total so it can
be checked against the sales records.

**Screen 1. Revenue** (questions 1, 2)

```
SIDEBAR            MAIN
+--------------+   Takeaway: "American vodkas bring in 15.2% of sales and
| Year         |   Polk County 23.3%."
| [All years v]|   +----------+----------+----------+----------+
| 2023 .. 2026 |   | Total    | Top      | Top      | Uncate-  |
| (to Oct 30)  |   | sales    | category | county   | gorized  |
+--------------+   | $1.659B  | 15.2%    | 23.3%    | $66,135  |
                   | (vs prior year when one year is picked)    |
                   +----------+----------+----------+----------+
                   Q1  Headline: "American vodkas lead at $252.9M (15.2%)"
                   Caption: net sales by category, <period>, <year filter>
                   [ranked_bar] 10 horizontal bars, largest on top,
                                share in each label
                   Q2  Headline: "Polk County brings in $387.1M (23.3%)"
                   Caption: net sales by county, <period>, <year filter>
                   [ranked_bar] 10 horizontal bars, largest on top,
                                share in each label
```

**Screen 2. Growth** (questions 3, 4)

```
SIDEBAR            MAIN
(no filters)       Takeaway: "Sales are down 1.9% this year, and one county,
                   Dallas, accounts for more than half of the decline."
                   +----------+----------+----------+----------+
                   | 2026     | Change   | Counties | Counties |
                   | Jan-Oct  | vs 2025  | that     | making   |
                   | $340.42M | -1.9%    | shrank   | half the |
                   | vs 2025  | -$6.54M  | 72 of 99 | decline: |
                   |          |          |          | 1        |
                   +----------+----------+----------+----------+
                   Q3  Headline: "Same-stretch sales fell 4.8% in 2025
                       and 1.9% in 2026"
                   Caption: net sales, Jan 1 to Oct 30 of each year
                   [trend_line] one line, 4 points (2023..2026),
                                $ and % change labeled on each point
                   Q4  Headline: "27 counties grew and 72 shrank; Dallas
                       (-$3.39M) is over half of the net decline"
                   Caption: change in net sales 2026 vs 2025, same stretch
                   [ranked_bar] 10 biggest decliners (red) and 10 biggest
                                gainers (accent)
```

**Screen 3. Big stores** (questions 5, 6)

```
SIDEBAR            MAIN
(no filters)       Takeaway: "The top 10% of stores bring in 59% of sales,
                   and 197 of the 208 biggest 2023 stores still order."
                   +----------+----------+----------+----------+
                   | Top 10   | Top 10%  | 2023     | Their    |
                   | stores   | of stores| group    | spend    |
                   | 14.96%   | 59.20%   | still    | 86.9% of |
                   | vs 2025  | vs 2025  | ordering | 2023     |
                   |          |          | 197/208  |          |
                   +----------+----------+----------+----------+
                   Q5  Headline: "The top 10 stores hold 15.0% of sales,
                       the top 10% hold 59.2%, and neither has moved"
                   Caption: share of net sales, Jan 1 to Oct 30 each year
                   [trend_line] two lines (top 10, top 10%), 2023..2026
                   Q6  Headline: "The 2023 top stores spend 86.9% of what
                       they spent in 2023"
                   Caption: net sales of the fixed 2023 top-10% group
                       (208 stores), % of their 2023 dollars
                   [trend_line] one line, 2023..2026; active stores
                                (208, 205, 200, 197) in the labels
```

**Screen 4. Categories** (questions 7, 8)

```
SIDEBAR            MAIN
(no filters)       Takeaway: "American schnapps is gaining while specialty
                   packages, agave tequila and vodka are slipping."
                   +----------+----------+----------+
                   | Biggest  | Biggest  | Net      |
                   | gainer   | loser    | change   |
                   | Schnapps | Specialty| 2026 vs  |
                   | +$716K   | -$1.31M  | 2025     |
                   +----------+----------+----------+
                   Q7  Headline: "American schnapps gained $716K; specialty
                       packages lost $1.31M"
                   Caption: change in net sales 2026 vs 2025, same stretch
                   [ranked_bar] 5 biggest gains (accent) on top,
                                5 biggest losses (red) below
                   Q8  Headline: computed from the data: names the one
                       category whose trend is the story
                   Caption: net sales by category, Jan 1 to Oct 30 each year
                   [trend_line] 10 lines, 2023..2026; headline category in
                                the accent color, the other nine gray;
                                every line named at its end
```

---

## Make it yours

We gave the dashboard a dark, warm bar-room look that suits a spirits
distributor: warm charcoal pages, cream text, one amber accent, brass details,
serif headlines (Playfair Display) and clean numbers (Inter). Tiles and cards
are frosted glass. The app opens on a cover that answers Sally's four
questions in plain words, with figures taken live from the same data as the
screens, instead of repeating her email. Each screen has a photo banner, a
glass-menu icon, one short animation and sliders that change how much of a
chart is shown (never the totals). Screen 1 adds an Iowa county map. The
numbers and wording of the screens are unchanged.

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with a banner showing the stakeholder's question it
  answers (`charts.question_banner`).
- Below the banner, one sentence states the main takeaway, followed by a row
  of three or four headline numbers (`charts.kpi_row`), each shown against a
  comparison: last year, a target, or the average. Exception: Screen 2's two
  county tiles (counties that shrank, counties making half the decline) stand
  alone, as drawn. Exception: with All years or 2023 picked, Screen 1's
  tiles show no comparison, since there is no earlier period.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  show the most recent complete period. Exception: Screen 1's Year dropdown
  opens on All years, the period the spec's AC-1 and AC-4 describe.
- The cover page, where the app opens, is the exception to the rules above:
  it shows the database's name and, in place of the stakeholder brief (the
  team chose not to repeat the email), the stakeholder's four questions in
  plain words with our answers, taken live from the data. It needs no
  takeaway, headline numbers, or filters. How it looks is the team's, from
  Make it yours.
- Sliders beside a chart change how much of it is shown (how many bars or
  lines, or which counties fade on the map). They open on the setting the
  screen was designed with, and the totals never change.

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |
| Where in Iowa sales come from (Screen 1) | A county map, shaded in five steps of amber, sales on hover | `art.county_map` |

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
  with separators (1,234); percentages to one decimal (12.3%). Exception: a
  change under 0.1% takes two decimals (+0.03%), since one would read as no
  change (`charts.fmt_change`). The gap between two percentages reads in
  points (-4.6 points), with the same two-decimal exception
  (`charts.fmt_points`).
- Bars start at zero.

### Color

- One accent color (amber, #D4963A) for what the headline is about; a warm
  neutral gray (#7A6F62) for everything else; brick red (#D2685B) only for a
  loss or a miss. Background #15110E, surfaces #1F1914, hairlines #3A3027,
  text #F2E8D5, muted text #A89C86, brass details #B08D57.
- A category keeps the same color on every chart. Exception, as the screens
  are drawn: color shows a chart's point, so on gains-and-losses charts a
  category is accent for a gain and red for a loss, and elsewhere it is
  accent only when the headline is about it.
- Color never carries a meaning alone: the headline or a label says it too.
- Decoration stays off the data: photos only in the cover hero and the strip
  atop each screen, shown whole and never behind a number or chart. No 3-D;
  gridlines only where reading a value needs them. Each screen has one short
  drawn animation (`dashboard/art.py`) that plays once, sits apart from the
  numbers and charts, and stays still when reduced motion is set. Tiles and
  cards are frosted glass over a faint amber glow. Tiles that
  show a share of a whole fill with amber to that share. A smiling farmer pops
  up along the screen's edges; a sidebar switch hides the farmer.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
