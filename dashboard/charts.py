"""Every headline, number tile, and chart on the dashboard, in one house style.

design.md states the style rules in words; this module is where they live in
code. Views call these helpers instead of drawing charts directly, so a view
built by any teammate, in any session, looks like the rest of the dashboard.
To change the look, change the rule in design.md and the matching line here
(and the theme in .streamlit/config.toml), never one view at a time.
In Make it yours the look is the team's to change: change it here and in
design.md in the same commit.

Number kinds: "money" ($1,234, or $5.65 under $10), "count" (1,234),
"percent" (12.3%, from a fraction such as 0.123).
"""

import base64
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# The accent marks what the headline is about; everything else is neutral.
# Red is kept for a loss or a miss. The accent matches primaryColor in
# .streamlit/config.toml.
# These tokens are the single source of color; config.toml mirrors them.
BG = "#15110E"        # page background, warm charcoal
SURFACE = "#1F1914"   # sidebar, tiles, cards
HAIRLINE = "#3A3027"  # thin dividers, borders, gridlines
TEXT = "#F2E8D5"      # main text, cream
MUTED = "#A89C86"     # captions, axis labels
ACCENT = "#D4963A"    # amber: what the headline is about
BRASS = "#B08D57"     # rules, seal border, kicker labels
NEUTRAL = "#7A6F62"   # bars and lines that are not highlighted
NEGATIVE = "#D2685B"  # losses only

# d3 formats for chart labels, Python formats for headline numbers. Money
# under $10 keeps its cents: a $5.65 average order must not read as $6.
_D3 = {"money": "$,.0f", "count": ",.0f", "percent": ".1%", "cents": "$,.2f"}
_PY = {"money": "${:,.0f}", "count": "{:,.0f}", "percent": "{:.1%}", "cents": "${:,.2f}"}


def _kind(kind: str, largest: float) -> str:
    return "cents" if kind == "money" and abs(largest) < 10 else kind


def fmt(value, kind: str) -> str:
    """One number written the house way, for headlines and captions."""
    number = float(value)
    sign = "-" if number < 0 else ""
    return sign + _PY[_kind(kind, number)].format(abs(number))


def fmt_change(fraction) -> str:
    """A change as a signed percent. Under 0.1% it takes two decimals, since
    one would read as no change (+0.03%)."""
    number = float(fraction)
    text = f"{number:.2%}" if abs(number) < 0.001 else fmt(number, "percent")
    return ("+" if number >= 0 else "") + text


def fmt_points(fraction) -> str:
    """The gap between two percentages, in signed percentage points, so it is
    not read as a percent change. Under 0.1 points it takes two decimals."""
    number = float(fraction)
    places = 2 if abs(number) < 0.001 else 1
    return ("+" if number >= 0 else "-") + f"{abs(number) * 100:.{places}f} points"


ASSETS = Path(__file__).resolve().parent.parent / "assets"
SERIF = "'Playfair Display', Georgia, serif"

_PAGE_CSS = f"""
.strip img {{width: 100%; height: auto; display: block; border-radius: 4px;
    border: 1px solid {HAIRLINE}}}
.kicker {{color: {BRASS}; text-transform: uppercase; letter-spacing: 0.22em; font-size: 0.75rem;
    font-weight: 600; margin-top: 0.8rem}}
.st-key-takeaway {{border-top: 1px solid {BRASS}; padding-top: 0.6rem}}
.st-key-takeaway h3 {{font-family: {SERIF}; font-size: 1.9rem; font-weight: 500; line-height: 1.35;
    color: {TEXT}}}
.seal {{display: inline-block; border: 1px solid {BRASS}; outline: 1px solid {BRASS};
    outline-offset: 3px; border-radius: 3px; padding: 0.45rem 0.9rem; margin: 4px;
    color: {BRASS}; text-transform: uppercase; letter-spacing: 0.16em; font-size: 0.72rem;
    font-weight: 600}}
.seal b {{color: {TEXT}; letter-spacing: 0.06em; font-size: 0.85rem}}
[data-testid="stAlert"] {{background: linear-gradient(135deg, rgba(212,150,58,0.16), rgba(212,150,58,0.04));
    border: 1px solid {BRASS}66; border-left: 3px solid {BRASS}; border-radius: 4px;
    backdrop-filter: blur(14px); color: {TEXT}}}
[data-testid="stAlertContainer"] {{background: transparent !important; padding: 0.5rem 1.4rem; align-items: center}}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {{margin: 0 !important}}
[data-testid="stAlert"] {{container-type: inline-size}}
[data-testid="stAlert"] h2 {{font-family: {SERIF}; font-weight: 500; font-size: min(2.25rem, 2.55cqw); white-space: nowrap; line-height: 1.25;
    color: {TEXT}; margin: 0; padding: 0}}
"""


def screen_header(kicker: str, title: str, photo: str, alt: str) -> None:
    """The top of a screen: a full-width photo banner, a small label, and the title."""
    data = base64.b64encode((ASSETS / photo).read_bytes()).decode()
    st.markdown(f"<style>{_PAGE_CSS}</style>", unsafe_allow_html=True)
    st.html(f'<div class="strip"><img src="data:image/jpeg;base64,{data}" alt="{escape(alt)}"></div>'
            f'<div class="kicker">{escape(kicker)}</div>')
    st.title(title)


def seal(total) -> None:
    """The screen's total, stamped, so it can be checked against the sales records."""
    st.html(f'<div class="seal">Ties to the sales records · <b>{fmt(total, "money")}</b></div>')


def takeaway(sentence: str, note: str = "") -> None:
    """A screen's main sentence, set apart from the section headlines."""
    with st.container(key="takeaway"):
        headline(sentence, note)


def question_banner(question):
    """The question a screen answers, in a banner at its top."""
    st.markdown(f"<style>{_PAGE_CSS}</style>", unsafe_allow_html=True)
    st.info(f"## {question}")


def headline(takeaway: str, note: str = "") -> None:
    """A section's headline: the takeaway as a sentence, then what it measures.

    takeaway: the answer, with its number ("The South earns 35% of sales").
    note: the metric, its period, and its filters, from the spec.
    """
    # Streamlit reads $...$ as a formula, so dollar signs are escaped.
    st.subheader(takeaway.replace("$", r"\$"))
    if note:
        st.caption(note.replace("$", r"\$"))


# Tiles: labels and changes wrap instead of being cut off, and four tiles
# drop to a 2 x 2 grid when the window is too narrow for one row.
_TILE_CSS = f"""
[data-testid="stMetric"] {{background: linear-gradient(135deg, rgba(242,232,213,0.13), rgba(242,232,213,0.03));
    backdrop-filter: blur(14px) saturate(140%); -webkit-backdrop-filter: blur(14px) saturate(140%);
    border: 1px solid rgba(242,232,213,0.12); border-top: 2px solid rgba(242,232,213,0.30);
    border-left: 1px solid rgba(242,232,213,0.18);
    box-shadow: 0 18px 18px -12px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08);
    border-radius: 4px; padding: 0.9rem 1rem; min-height: 10.5rem; position: relative;
    overflow: hidden; isolation: isolate}}
[data-testid="stMetricLabel"] * {{white-space: normal !important; overflow: visible !important;
    text-overflow: clip !important}}
[data-testid="stMetricLabel"] p {{text-transform: uppercase; letter-spacing: 0.1em;
    font-size: 0.72rem; color: {MUTED}}}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{font-size: 1.6rem;
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important}}
[data-testid="stMetricDelta"], [data-testid="stMetricDelta"] * {{white-space: normal !important}}
@keyframes rise {{from {{height: 0}}}}
@media (prefers-reduced-motion: reduce) {{[data-testid="stMetric"]::before {{animation: none !important}}}}
"""


def _liquid(key: str, share: float) -> str:
    """Amber filling a tile from the bottom to its share of a whole."""
    return (f'.st-key-{key} [data-testid="stMetric"]::before {{content: ""; position: absolute; '
            f"left: 0; right: 0; bottom: 0; height: {min(max(share, 0), 1):.2%}; z-index: -1; "
            f"background: {ACCENT}38; border-top: 2px solid {ACCENT}; "
            f"border-radius: 50% 50% 0 0 / 7px 7px 0 0; animation: rise 2s ease-out both}}")


def kpi_row(tiles: list[dict]) -> None:
    """A row of headline numbers, each against a comparison.

    Each tile is {"label", "value", "kind"} plus, optionally, "delta" (the
    change against the comparison, same kind, written to the same precision
    as the value) and "versus" (what it is compared with, such as "vs last
    year"). "delta_kind" names the change's kind when it differs from the
    value's. A change under a percent value is written in points. "neutral"
    keeps a change gray where a fall is not a loss.
    "fill" (0 to 1) pours liquid into the tile, for a share of a whole. A tile of kind "text" shows its value as written ("72 of 99").
    """
    # Whole-dollar totals are long: a slightly smaller number keeps them whole.
    liquid = "".join(_liquid(f"tile{i}", float(tile["fill"]))
                     for i, tile in enumerate(tiles) if tile.get("fill") is not None)
    st.markdown(f"<style>{_TILE_CSS}{liquid}</style>", unsafe_allow_html=True)
    # Four tiles sit 2 x 2; three sit in one row.
    if len(tiles) == 4:
        columns = [*st.columns(2), *st.columns(2)]
    else:
        columns = st.columns(len(tiles))
    for i, (column, tile) in enumerate(zip(columns, tiles)):
        column = column.container(key=f"tile{i}")
        delta, color, arrow = None, "off", "auto"
        if tile.get("delta") is not None:
            change = float(tile["delta"])
            sign = "+" if change >= 0 else "-"
            # Red only for a loss; a gain stays neutral gray, never green.
            color = "normal" if change < 0 and not tile.get("neutral") else "off"
            if change == 0:  # nothing moved, so no arrow
                arrow = "off"
            if "delta_kind" in tile:
                precision = _kind(tile["delta_kind"], float(tile["delta"]))
            else:
                precision = _kind(tile["kind"], float(tile["value"]))
            if precision == "percent":
                # A percent change, or the gap between two percentages.
                delta = fmt_change(change) if "delta_kind" in tile else fmt_points(change)
            else:
                delta = sign + _PY[precision].format(abs(change))
            if tile.get("versus"):
                delta += f" {tile['versus']}"
        value = tile["value"] if tile["kind"] == "text" else fmt(tile["value"], tile["kind"])
        column.metric(tile["label"], value, delta, delta_color=color, delta_arrow=arrow)


def ranked_bar(
    df: pd.DataFrame,
    label: str,
    value: str,
    kind: str = "money",
    highlight: str | None = None,
    top: int = 10,
    signed: bool = False,
) -> go.Figure:
    """Items ranked by size: horizontal bars, largest at the top.

    The highlighted item (the largest, unless named) gets the accent color;
    the rest stay neutral. Each bar carries its value, so the chart needs no
    axis numbers or gridlines.

    signed=True is for changes (gains and losses): every row passed in is
    drawn, gains first, in the accent color; losses (below zero) are red, the
    one use of red the style rules allow. Values carry a + or - sign.
    """
    if signed:
        data = df.sort_values(value, ascending=False)
        colors = [ACCENT if amount >= 0 else NEGATIVE for amount in data[value]]
        d3 = "+" + _D3[_kind(kind, data[value].abs().max())]
    else:
        data = df.nlargest(top, value)
        focus = highlight if highlight is not None else data.iloc[0][label]
        colors = [ACCENT if item == focus else NEUTRAL for item in data[label]]
        d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.bar(data, x=value, y=label, orientation="h")
    fig.update_traces(
        marker_color=colors,
        texttemplate=f"%{{x:{d3}}}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=f"%{{y}}: %{{x:{d3}}}<extra></extra>",
    )
    fig.update_yaxes(categoryorder="total ascending", title=None)
    fig.update_xaxes(visible=False, rangemode="tozero")
    if signed:
        # Room beyond the longest bars, so a value never runs into a label.
        low, high = min(data[value].min(), 0), max(data[value].max(), 0)
        span = high - low
        fig.update_xaxes(range=[low - 0.3 * span if low < 0 else 0, high + 0.2 * span])
    else:
        # Room past the longest bar for its whole-dollar label.
        fig.update_xaxes(range=[0, 1.25 * data[value].max()])
    fig.update_layout(bargap=0.35)
    return _house(fig, height=max(240, 34 * len(data) + 60))


def trend_line(
    df: pd.DataFrame,
    date: str,
    value: str,
    kind: str = "money",
    series: str | None = None,
    highlight: str | None = None,
    label_all: bool = False,
    notes: str | None = None,
) -> go.Figure:
    """Change over time: one line in the accent color, the latest value labeled.

    With series (a column naming each line), one line is drawn per series: the
    highlighted one (the first, unless named) in the accent color, the rest
    neutral gray. Only the highlighted line is labeled with its name and latest
    value, unless label_all is set (for two or three lines), which also adds
    a legend. With more than three lines, label_all names every line and only
    the highlighted one shows its value.

    notes names a column of short text written beside each point of a single
    line (its value and change, say; "<br>" starts a new line), placed where
    the line does not run through it. The notes replace the latest-value label.
    """
    if series is not None:
        return _multi_line(df, date, value, kind, series, highlight, label_all)
    data, is_year = _as_years(df.sort_values(date), date)
    d3 = _D3[_kind(kind, data[value].abs().max())]
    fig = px.line(data, x=date, y=value)
    fig.update_traces(
        line={"color": ACCENT, "width": 3},
        hovertemplate=f"%{{x}}: %{{y:{d3}}}<extra></extra>",
    )
    if notes is None:
        last = data.iloc[-1]
        fig.add_annotation(
            x=last[date], y=last[value], text=fmt(last[value], kind),
            showarrow=False, xanchor="left", xshift=8, font={"color": ACCENT, "size": 14},
        )
    else:
        values = list(data[value])
        for i, (x, y, note) in enumerate(zip(data[date], values, data[notes])):
            if note:
                fig.add_annotation(
                    x=x, y=y, text=note, showarrow=False,
                    font={"color": TEXT, "size": 13}, **_clear_of_line(values, i),
                )
    fig.update_xaxes(title=None, showgrid=False)
    fig.update_yaxes(title=None, tickformat=d3, gridcolor=HAIRLINE)
    _whole_years(fig, is_year)
    fig = _house(fig, height=320)
    if notes is not None:
        # Room around the line, so no label is cut off.
        if is_year:
            fig.update_xaxes(range=[is_year[0] - 0.4, is_year[-1] + 0.8])
        low, high = data[value].min(), data[value].max()
        pad = 0.25 * (high - low or abs(high))
        fig.update_yaxes(range=[low - pad, high + pad])
    return fig


def _clear_of_line(values: list, i: int) -> dict:
    """Where to put point i's label so the line does not cross it."""
    higher_before = i > 0 and values[i - 1] > values[i]
    higher_after = i < len(values) - 1 and values[i + 1] > values[i]
    if higher_before and higher_after:  # a low point: underneath
        return {"yanchor": "top", "yshift": -8}
    above = {"yanchor": "bottom", "yshift": 8}
    if higher_before:  # the line arrives from above: up and to the right
        return {**above, "xanchor": "left", "xshift": 2}
    if higher_after and i > 0:  # the line leaves upward: up and to the left
        return {**above, "xanchor": "right", "xshift": -2}
    return above


def _as_years(df: pd.DataFrame, date: str) -> tuple[pd.DataFrame, list[int]]:
    """Years such as "2023" become whole numbers, so the axis can tick each year.

    Returns the data and the list of years (empty when x is not made of years).
    """
    if df[date].astype(str).str.fullmatch(r"\d{4}").all():
        data = df.assign(**{date: df[date].astype(int)})
        return data, sorted(set(data[date]))
    return df, []


def _whole_years(fig: go.Figure, years: list[int]) -> None:
    """One tick per year, only for years in the data: no 2,023.5 or 2027."""
    if years:
        fig.update_xaxes(tickmode="array", tickvals=years, ticktext=[str(y) for y in years])


def _multi_line(df, date, value, kind, series, highlight, label_all) -> go.Figure:
    df, is_year = _as_years(df, date)
    names = list(dict.fromkeys(df[series]))
    focus = highlight if highlight is not None else names[0]
    d3 = _D3[_kind(kind, df[value].abs().max())]
    fig = go.Figure()
    many = len(names) > 3
    spots = _label_spots(df, date, value, series) if many else {}
    # Gray lines first, so the accent line is drawn on top.
    for name in sorted(names, key=lambda item: item == focus):
        data = df[df[series] == name].sort_values(date)
        is_focus = name == focus
        fig.add_trace(go.Scatter(
            x=data[date], y=data[value], mode="lines", name=str(name),
            line={"color": ACCENT if is_focus else NEUTRAL, "width": 3 if is_focus else 2},
            hovertemplate=f"{name}<br>%{{x}}: %{{y:{d3}}}<extra></extra>",
        ))
        if is_focus or label_all:
            last = data.iloc[-1]
            # Among many lines, only the highlighted one carries its value.
            text = f"{name} {fmt(last[value], kind)}" if is_focus or not many else str(name)
            fig.add_annotation(
                x=last[date], y=spots.get(name, last[value]), text=text,
                showarrow=False, xanchor="left", xshift=8,
                font={"color": ACCENT if is_focus else TEXT, "size": 14},
            )
    fig.update_xaxes(title=None, showgrid=False)
    fig.update_yaxes(title=None, tickformat=d3, gridcolor=HAIRLINE)
    _whole_years(fig, is_year)
    fig = _house(fig, height=520 if many else 320)
    fig.update_layout(margin={"l": 0, "r": 270 if many else 190, "t": 10, "b": 0})
    if label_all and not many:  # two or three lines: a color key above the chart as well
        fig.update_layout(
            showlegend=True,
            legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom", "traceorder": "reversed",
                    "title": {"text": "Share of all sales held by", "side": "left"}},
            margin={"t": 40},
        )
    return fig


def _label_spots(df, date, value, series) -> dict:
    """Heights for the end labels of many lines: each at its line's last value,
    nudged upward where that would print one name over another."""
    ends = df.sort_values(date).groupby(series)[value].last().sort_values()
    gap = 0.045 * (df[value].max() - df[value].min())
    spots, below = {}, None
    for name, end in ends.items():
        below = end if below is None else max(end, below + gap)
        spots[name] = below
    return spots


def show(fig: go.Figure) -> None:
    """Put a chart on the page, full width, without the toolbar."""
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def nothing_to_show(what: str = "these filters") -> None:
    """The note shown when a filter leaves no rows."""
    st.info(f"No data for {what}. Widen the filters to see results.")


def _house(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 0, "r": 60, "t": 10, "b": 0},
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": TEXT, "size": 14},
        showlegend=False,
    )
    fig.update_xaxes(tickfont={"color": MUTED})
    fig.update_yaxes(tickfont={"color": MUTED})
    return fig
