"""The drawings: the Iowa county map and one short animation per screen.

Everything here is an extra element drawn as SVG in the house colors. The
animations play once, sit in their own space (never over a number or chart),
and stay still for anyone whose computer asks for reduced motion.
"""

import base64
import json
import math
from html import escape

import streamlit as st

from dashboard import charts
from dashboard.charts import ACCENT, ASSETS, BG, BRASS, HAIRLINE, MUTED, NEUTRAL, SURFACE, TEXT

# Light to dark amber: on a dark page, the brighter the county, the more it buys.
SHADES = [HAIRLINE, "#6B4F2A", "#9A6E2F", ACCENT, "#F7D08A"]

_CSS = f"""
/* A faint amber glow behind the page, so the glass boxes have something to bend. */
[data-testid="stApp"] {{background: radial-gradient(60rem 38rem at 85% 8%, rgba(212,150,58,0.20), transparent 70%),
    radial-gradient(48rem 34rem at 12% 88%, rgba(176,141,87,0.16), transparent 70%), {BG}}}
[class*="st-key-card-"] {{
    min-height: 21rem;
    background: linear-gradient(135deg, rgba(242,232,213,0.13), rgba(242,232,213,0.03));
    backdrop-filter: blur(14px) saturate(140%); -webkit-backdrop-filter: blur(14px) saturate(140%);
    border: 1px solid rgba(242,232,213,0.12); border-top: 2px solid rgba(242,232,213,0.30);
    box-shadow: 0 18px 18px -12px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.08)}}
.art svg, .map svg {{width: 100%; height: auto; display: block}}
.note {{color: {MUTED}; font-size: 0.875rem}}
.map {{max-width: 860px; margin: 0 auto}}
.map path {{stroke: {BG}; stroke-width: 1}}
.map path:hover {{stroke: {TEXT}; stroke-width: 2.5}}
.legend {{display: flex; flex-wrap: wrap; gap: 1rem; justify-content: center; color: {MUTED};
    font-size: 0.8rem}}
.legend i {{display: inline-block; width: 0.9rem; height: 0.9rem; margin-right: 0.35rem;
    vertical-align: -0.1rem}}
.art * {{transform-box: fill-box}}
.pour-bottle {{transform-origin: center; animation: tip 1.2s ease-out both}}
.splash {{stroke-dasharray: 260; animation: pour 1.4s 0.9s ease-out both}}
.drop {{animation: fade 0.5s 2.1s both}}
.crawl {{animation: crawl 34s ease-in-out infinite alternate}}
.crawl-spin {{transform-origin: center; animation: crawlspin 34s ease-in-out infinite alternate}}
@keyframes crawl {{from {{transform: none}} to {{transform: translateX(820px)}}}}
@keyframes crawlspin {{from {{transform: none}} to {{transform: rotate(1807deg)}}}}
.roll {{animation: rollin 2.4s cubic-bezier(.2,.7,.3,1) both}}
.spin {{transform-origin: center; animation: spin 2.4s cubic-bezier(.2,.7,.3,1) both}}
.truck {{animation: drive 2.6s cubic-bezier(.3,.6,.3,1) both}}
.window {{animation: fade 0.6s 2.5s both}}
.fill {{transform-origin: bottom; animation: fill 2.4s ease-in-out both}}
.tipping {{transform-origin: right center; animation: tip 1.2s ease-out both}}
.stream {{stroke-dasharray: 200; animation: pour200 1s 1s ease-out both}}
.rising {{transform-origin: bottom; animation: fill 2.2s 1.6s ease-in-out both}}
@keyframes pour200 {{from {{stroke-dashoffset: 200}} to {{stroke-dashoffset: 0}}}}
.drain {{transform-origin: bottom; animation: drain 2.4s ease-in-out both}}
@keyframes tip {{from {{transform: rotate(-35deg); opacity: 0}} to {{transform: none; opacity: 1}}}}
@keyframes pour {{from {{stroke-dashoffset: 260}} to {{stroke-dashoffset: 0}}}}
@keyframes fade {{from {{opacity: 0}} to {{opacity: 1}}}}
@keyframes rollin {{from {{transform: translateX(-900px)}} to {{transform: none}}}}
@keyframes spin {{from {{transform: rotate(-1080deg)}} to {{transform: none}}}}
@keyframes drive {{from {{transform: translateX(-760px)}} to {{transform: none}}}}
@keyframes fill {{from {{transform: scaleY(0.08)}} to {{transform: none}}}}
@keyframes drain {{from {{transform: scaleY(4)}} to {{transform: none}}}}
@media (prefers-reduced-motion: reduce) {{.art * {{animation: none !important}}}}
"""


def _show(markup: str) -> None:
    """Put drawings on the page. st.html strips SVG, so this goes through markdown."""
    st.markdown(markup, unsafe_allow_html=True)


def _svg(body: str, height: int, label: str) -> str:
    return (f'<div class="art"><svg viewBox="0 0 900 {height}" role="img" aria-label="{label}">'
            f"{body}</svg></div>")


def _draw(body: str, height: int, label: str) -> None:
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)
    _show(_svg(body, height, label))


_DRAG_CSS = ".art svg {width: 100%; height: auto; display: block; user-select: none}"
_DRAG_JS = """
export default ({ data, parentElement }) => {
  const host = parentElement;
  if (host.__ready) return;
  host.__ready = true;
  const box = document.createElement("div");
  box.innerHTML = data.svg;
  host.appendChild(box);
  const svg = box.querySelector("svg"), mover = box.querySelector(".mover");
  const turner = box.querySelector(".spin");
  let x = 0, start = null;
  mover.style.cursor = "grab";
  mover.style.touchAction = "none";
  const move = (e) => {
    if (!start) return;
    const scale = 900 / svg.getBoundingClientRect().width;
    x = Math.min(data.high, Math.max(data.low, start.x + (e.clientX - start.pointer) * scale));
    mover.style.transform = "translateX(" + x + "px)";
    if (turner) turner.style.transform = "rotate(" + x * data.spin + "deg)";
  };
  const drop = () => {
    start = null;
    mover.style.cursor = "grab";
    window.removeEventListener("pointermove", move);
    window.removeEventListener("pointerup", drop);
    window.removeEventListener("pointercancel", drop);
  };
  mover.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    start = { pointer: e.clientX, x };
    mover.style.animation = "none";
    if (turner) turner.style.animation = "none";
    mover.style.cursor = "grabbing";
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", drop);
    window.addEventListener("pointercancel", drop);
  });
};
"""


def _drag(body: str, height: int, label: str, left: int, right: int, spin: float = 0) -> None:
    """A drawing whose moving part (the group with class "mover") can be dragged
    sideways between left and right. spin turns it as it goes, in degrees per pixel."""
    mount = st.components.v2.component("draggable", html="<span></span>", css=_DRAG_CSS, js=_DRAG_JS)
    markup = f"<style>{_CSS}</style>" + _svg(body, height, label)
    mount(key="drag-" + "".join(c if c.isalnum() else "-" for c in label), data={"svg": markup, "low": left, "high": right, "spin": spin})


def vodka_pour() -> None:
    """Screen 1: a bottle lying on its side, pouring toward the top bar."""
    _draw(
        f'<g class="pour-bottle">'
        f'<rect x="330" y="14" width="210" height="52" rx="18" fill="{SURFACE}" stroke="{TEXT}" stroke-width="2"/>'
        f'<path d="M330 22 L292 31 H262 V49 H292 L330 58" fill="{SURFACE}" stroke="{TEXT}" stroke-width="2"/>'
        f'<rect x="248" y="29" width="14" height="22" rx="2" fill="{BRASS}"/>'
        f'<rect x="386" y="23" width="104" height="34" fill="none" stroke="{BRASS}"/>'
        f'<text x="438" y="46" text-anchor="middle" fill="{TEXT}" font-size="17" letter-spacing="5">VODKA</text></g>'
        f'<path class="splash" d="M246 44 C200 46 186 70 180 104" fill="none" stroke="{ACCENT}" '
        f'stroke-width="5" stroke-linecap="round"/>'
        f'<g class="drop" fill="{ACCENT}"><circle cx="166" cy="104" r="4"/><circle cx="196" cy="100" r="3"/>'
        f'<circle cx="180" cy="116" r="5"/></g>',
        124, "A vodka bottle pouring",
    )


def barrel_roll() -> None:
    """Screen 2: a barrel rolls slowly back and forth along the line below the sales chart."""
    _draw(
        f'<g class="crawl"><g class="crawl-spin">'
        f'<circle cx="40" cy="32" r="26" fill="#6B4F2A" stroke="{BRASS}" stroke-width="4"/>'
        f'<circle cx="40" cy="32" r="17" fill="none" stroke="{HAIRLINE}" stroke-width="2"/>'
        f'<path d="M23 32 H57 M40 15 V49" stroke="{HAIRLINE}" stroke-width="3"/></g></g>'
        f'<path d="M0 60 H900" stroke="{HAIRLINE}" stroke-width="2"/>',
        62, "A barrel rolling slowly along the line",
    )


def delivery() -> None:
    """Screen 3: a delivery truck drives up to a store."""
    _drag(
        f'<g stroke="{TEXT}" stroke-width="2" fill="{SURFACE}">'
        f'<rect x="700" y="40" width="150" height="72"/>'
        f'<path d="M690 40 H860 L846 18 H704 Z" fill="{BRASS}"/>'
        f'<rect x="758" y="68" width="34" height="44"/></g>'
        f'<g class="window" fill="{ACCENT}"><rect x="712" y="56" width="34" height="30"/>'
        f'<rect x="804" y="56" width="34" height="30"/></g>'
        f'<g class="truck mover">'
        f'<rect x="510" y="46" width="110" height="52" rx="4" fill="{ACCENT}"/>'
        f'<path d="M624 62 H652 L670 80 V98 H624 Z" fill="{NEUTRAL}"/>'
        f'<g fill="{BG}" stroke="{TEXT}" stroke-width="3"><circle cx="536" cy="100" r="11"/>'
        f'<circle cx="648" cy="100" r="11"/></g></g>'
        f'<path d="M0 113 H900" stroke="{HAIRLINE}" stroke-width="2"/>',
        118, "A delivery truck arriving at a store", left=-510, right=15,
    )


def gain_and_slip() -> None:
    """Screen 4: one shot glass fills (gaining), one drains (slipping)."""
    def glass(x, liquid, label):
        return (
            f"{liquid}"
            f'<path d="M{x} 8 L{x + 10} 92 H{x + 54} L{x + 64} 8" fill="none" stroke="{TEXT}" stroke-width="3"/>'
            f'<text x="{x + 32}" y="116" text-anchor="middle" fill="{MUTED}" font-size="14" '
            f'letter-spacing="3">{label}</text>'
        )

    _draw(
        glass(340, f'<path class="fill" d="M343 30 H401 L394 90 H352 Z" fill="{ACCENT}"/>', "GAINING")
        + glass(496, f'<path class="drain" d="M505 74 H551 L550 90 H508 Z" fill="{charts.NEGATIVE}"/>', "SLIPPING"),
        122, "One glass filling and one glass draining",
    )


def _key(name: str) -> str:
    return "".join(c for c in name.lower() if c.isalpha())


def county_map(counties, note: str, lo: float = 0, hi: float = float("inf")) -> None:
    """Iowa shaded by net sales per county, in five equal-sized groups of counties.

    counties has county_name and sales. Hovering a county shows its sales.
    Counties whose sales fall outside lo to hi fade out.
    """
    shapes = json.loads((ASSETS / "iowa_counties.json").read_text(encoding="utf-8"))["features"]
    sales = {_key(n): (n.title(), float(v)) for n, v in zip(counties["county_name"], counties["sales"])}
    ranked = sorted(value for _, value in sales.values())
    # The lowest sales in each of the five groups.
    starts = [ranked[len(ranked) * i // 5] for i in range(5)]

    def rings(geometry):
        parts = geometry["coordinates"]
        for polygon in parts if geometry["type"] == "MultiPolygon" else [parts]:
            yield from polygon

    points = [p for f in shapes for ring in rings(f["geometry"]) for p in ring]
    squeeze = math.cos(math.radians(42))  # keeps Iowa its real shape
    west, north = min(p[0] for p in points), max(p[1] for p in points)
    scale = 900 / ((max(p[0] for p in points) - west) * squeeze)
    height = (north - min(p[1] for p in points)) * scale

    paths = []
    for feature in shapes:
        name, value = sales.get(_key(feature["properties"]["name"]), (feature["properties"]["name"], 0.0))
        inside = lo <= value <= hi
        shade = SHADES[max(sum(value >= start for start in starts) - 1, 0)] if inside else "#241D17"
        outline = " ".join(
            "M" + " L".join(f"{(x - west) * squeeze * scale:.1f} {(north - y) * scale:.1f}" for x, y in ring) + "Z"
            for ring in rings(feature["geometry"])
        )
        paths.append(f'<path d="{outline}" fill="{shade}"{"" if inside else " opacity='0.5'"}>'
                     f"<title>{escape(name)} County: {charts.fmt(value, 'money')}</title></path>")

    tops = starts[1:] + [ranked[-1]]
    legend = "".join(
        f'<span><i style="background:{shade}"></i>{charts.fmt(low, "money")} to {charts.fmt(high, "money")}</span>'
        for shade, low, high in zip(SHADES, starts, tops)
    )
    shown = sum(lo <= value <= hi for _, value in sales.values())
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)
    _show(f'<p class="note">{escape(note)} Showing {shown} of {len(shapes)} counties.</p><div class="map"><svg viewBox="-2 -2 904 {height + 4:.0f}" role="img" '
            f'aria-label="Map of Iowa counties shaded by net sales">{"".join(paths)}</svg></div>'
            f'<div class="legend">{legend}</div>')


def cover_pour() -> str:
    """The cover's bottle pouring into a glass, as SVG to place inside the hero."""
    st.markdown(f"<style>{_CSS}</style>", unsafe_allow_html=True)
    return (
        '<div class="art"><svg viewBox="0 -34 320 204" role="img" aria-label="A bottle filling a glass">'
        f'<g class="tipping"><g transform="rotate(24 80 40)">'
        f'<rect x="8" y="18" width="104" height="40" rx="12" fill="#6B4F2A" stroke="{TEXT}" stroke-width="2"/>'
        f'<path d="M112 24 L134 31 H156 V45 H134 L112 52 Z" fill="#6B4F2A" stroke="{TEXT}" stroke-width="2"/>'
        f'<rect x="34" y="26" width="48" height="24" fill="{SURFACE}" stroke="{BRASS}"/></g></g>'
        f'<path class="stream" d="M150 66 C176 76 184 96 184 138" fill="none" stroke="{ACCENT}" '
        'stroke-width="5" stroke-linecap="round"/>'
        f'<path class="rising" d="M157 112 H211 L208 154 H160 Z" fill="{ACCENT}"/>'
        f'<path d="M152 82 L158 158 H210 L216 82" fill="none" stroke="{TEXT}" stroke-width="3"/></svg></div>'
    )


def farmer(show: bool) -> None:
    """A smiling farmer who pops up along the screen's edges and can be poofed away.

    He appears for a few seconds at a random edge spot; a click sends him off in
    sparkles and he returns 5 seconds later.
    """
    mount = st.components.v2.component("farmer", html="<span></span>", js=_FARMER)
    mount(key="farmer", data={"show": show})


_FARMER_SVG = (
    '<svg viewBox="-6 0 96 100" width="96" height="100">'
    '<style>.sip{transform-origin:68px 82px;animation:sip 1.3s ease-in-out 0.8s 2 both}'
    '@keyframes sip{0%,100%{transform:rotate(0)}45%,65%{transform:rotate(-58deg)}}'
    '@media (prefers-reduced-motion:reduce){.sip{animation:none}}</style>'
    '<path d="M14 100 V80 Q40 60 66 80 V100 Z" fill="#4A6178"/>'
    '<path d="M26 74 V100 M54 74 V100" stroke="#B08D57" stroke-width="4"/>'
    '<circle cx="40" cy="48" r="22" fill="#E8B88A"/>'
    '<circle cx="32" cy="45" r="3" fill="#15110E"/><circle cx="48" cy="45" r="3" fill="#15110E"/>'
    '<path d="M29 56 Q40 68 51 56" fill="none" stroke="#15110E" stroke-width="3" stroke-linecap="round"/>'
    '<g class="sip"><path d="M60 78 L72 82" stroke="#4A6178" stroke-width="9" stroke-linecap="round"/>'
    '<circle cx="73" cy="82" r="5" fill="#E8B88A"/>'
    '<rect x="70" y="52" width="10" height="30" rx="3" fill="#6B4F2A" stroke="#F2E8D5" stroke-width="1.5"/>'
    '<rect x="72" y="44" width="6" height="9" fill="#6B4F2A" stroke="#F2E8D5" stroke-width="1.5"/></g>'
    '<ellipse cx="40" cy="29" rx="36" ry="8" fill="#D9B45B"/>'
    '<path d="M22 29 Q24 6 40 8 Q56 6 58 29 Z" fill="#E6C46E"/>'
    '<path d="M23 25 H57" stroke="#8A3B2E" stroke-width="5"/></svg>'
)

_FARMER = """
export default ({ data }) => {
  const old = window.__farmer;
  if (!data.show) { if (old) { clearTimeout(old.timer); old.box.remove(); window.__farmer = null; } return; }
  if (old) return;
  const box = document.createElement("button");
  box.setAttribute("aria-label", "Farmer. Click to send him away for 5 seconds.");
  box.innerHTML = '""" + _FARMER_SVG + """';
  box.style.cssText = "position:fixed;z-index:999;background:none;border:0;padding:0;cursor:pointer;" +
    "opacity:0;pointer-events:none;transition:opacity .5s, transform .5s";
  document.body.appendChild(box);
  const state = window.__farmer = {box, timer: 0};
  const sparkle = () => {
    const r = box.getBoundingClientRect();
    for (let i = 0; i < 12; i++) {
      const s = document.createElement("span");
      s.textContent = "\u2726";
      s.style.cssText = "position:fixed;z-index:999;color:#F7D08A;pointer-events:none;font-size:18px;" +
        "left:" + (r.left + r.width / 2) + "px;top:" + (r.top + r.height / 2) + "px";
      document.body.appendChild(s);
      const a = i * Math.PI / 6;
      s.animate([{transform: "none", opacity: 1},
        {transform: "translate(" + 70 * Math.cos(a) + "px," + 70 * Math.sin(a) + "px)", opacity: 0}],
        {duration: 700}).onfinish = () => s.remove();
    }
  };
  const hide = (wait) => {
    clearTimeout(state.timer);
    sparkle();
    box.style.opacity = 0; box.style.pointerEvents = "none"; box.style.transform = "scale(.4)";
    state.timer = setTimeout(appear, wait);
  };
  const appear = () => {
    const x = Math.random(), w = window.innerWidth, h = window.innerHeight;
    const spots = [[w - 100, 90 + x * (h - 210)], [20 + x * 160, h - 120]];  // right edge, or under the menu
    const [left, top] = spots[Math.floor(Math.random() * spots.length)];
    box.style.left = left + "px"; box.style.top = top + "px";
    box.style.opacity = 1; box.style.pointerEvents = "auto"; box.style.transform = "scale(1)";
    sparkle();
    state.timer = setTimeout(() => hide(9000), 5000);
  };
  box.onclick = () => hide(5000);
  state.timer = setTimeout(appear, 3000);
};
"""


def cover_hero(database: str) -> None:
    """The cover's opening: title and pour on the left, bottles fading in on the right."""
    photo = base64.b64encode((ASSETS / "hero_bottles.jpg").read_bytes()).decode()
    pour = cover_pour()
    st.markdown(f"<style>{_HERO_CSS}</style>", unsafe_allow_html=True)
    _show(
        f'<div class="hero"><div class="photo" role="img" aria-label="Three bottles of amber spirits" '
        f'style="background-image:url(data:image/jpeg;base64,{photo})"></div>'
        '<div class="words"><div class="eyebrow">Prairie State Spirits · Sales review</div>'
        '<div class="big">Prairie State<br><em>Spirits</em></div>'
        f'<div class="db">Database: {escape(database)}</div>{pour}</div></div>'
    )


_HERO_CSS = f"""
.hero {{position: relative; min-height: 31rem; border: 1px solid {BRASS}; outline: 1px solid {BRASS};
    outline-offset: 4px; border-radius: 4px; overflow: hidden; background: {BG}}}
.hero .photo {{position: absolute; top: 0; bottom: 0; right: 0; width: 62%; background-size: cover;
    background-position: center; animation: glow 2.5s ease-out both;
    -webkit-mask-image: linear-gradient(90deg, transparent, #000 45%);
    mask-image: linear-gradient(90deg, transparent, #000 45%)}}
.hero .words {{position: relative; padding: 2.2rem 2.4rem; max-width: 52%}}
.hero .eyebrow {{color: {BRASS}; text-transform: uppercase; letter-spacing: 0.28em;
    font-size: 0.78rem; font-weight: 600}}
.hero .big {{font-family: 'Playfair Display', Georgia, serif; font-weight: 700; color: {TEXT};
    font-size: clamp(2.4rem, 5vw, 4.6rem); line-height: 1.05; margin: 0.8rem 0;
    animation: lift 1.2s ease-out both}}
.hero .big em {{color: {ACCENT}}}
.hero .db {{color: {MUTED}; letter-spacing: 0.12em; border-top: 1px solid {BRASS};
    display: inline-block; padding-top: 0.5rem}}
.hero .art {{max-width: 19rem}}
@keyframes glow {{from {{opacity: 0; filter: brightness(0.2)}} to {{opacity: 1}}}}
@keyframes lift {{from {{opacity: 0; transform: translateY(18px)}} to {{opacity: 1}}}}
@media (prefers-reduced-motion: reduce) {{.hero * {{animation: none !important}}}}
"""

# One shape per menu item, in menu order: (outline, the liquid inside it).
_GLASSES = [
    ("M10 2h4v6l3 4v10H7V12l3-4z", "M8 13h8v8H8z"),                       # bottle
    ("M4 7h16l-2 14H6z", "M5.5 13h13L17 20H7z"),                          # rocks tumbler
    ("M7 2h10l-1 20H8z", "M8 9h8l-.8 12H8.8z"),                           # highball
    ("M8 4h8q5 6 0 11q-4 3-8 0q-5-5 0-11zM12 17v4M8 22h8", "M6 11h12q0 4-6 6q-6-2-6-6z"),  # snifter
    ("M8 3h8q-2 5 1 9q1 6-5 7q-6-1-5-7q3-4 1-9zM9 22h6M12 19v3", "M7 13h10q0 5-5 5t-5-5z"),  # Glencairn
]


def _icon(outline: str, liquid: str, filled: bool) -> str:
    inside = f'<path d="{liquid}" fill="{ACCENT}"/>' if filled else ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 24 24">{inside}'
           f'<path d="{outline}" fill="none" stroke="{ACCENT if filled else MUTED}" stroke-width="1.5"/></svg>')
    return f'url("data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}")'


def menu_style() -> None:
    """The sidebar menu as bottle labels; the chosen item's glass fills with amber."""
    item = 'section[data-testid="stSidebar"] [role="radiogroup"] label'
    css = (
        f'section[data-testid="stSidebar"] {{border-right: 1px solid {HAIRLINE}}}'
        f'section[data-testid="stSidebar"] [role="radiogroup"] {{gap: 0.5rem; width: 100%}}'
        f"{item} {{border: 1px solid {HAIRLINE}; border-radius: 4px; padding: 0.55rem 0.7rem; width: 100%; "
        "margin: 0; display: flex; flex-direction: row; align-items: center}"
        f'section[data-testid="stSidebar"] [role="radiogroup"] > div {{width: 100%}}'
        f'section[data-testid="stSidebar"] [data-testid="stRadio"] {{width: 100%}}'
        f"{item}:has(input:checked) {{border-color: {BRASS}; background: {ACCENT}22}}"
        f"{item} > div > div:first-child:not([data-testid]) {{display: none}}"
        f'{item}::before {{content: ""; width: 30px; height: 30px; flex: none; margin-right: 0.7rem; '
        "display: block; background-repeat: no-repeat; background-position: center; background-size: contain}"
        f"{item} p {{letter-spacing: 0.08em; text-transform: uppercase; font-size: 0.85rem}}"
    )
    for position, (outline, liquid) in enumerate(_GLASSES, start=1):
        nth = f'section[data-testid="stSidebar"] [role="radiogroup"] > :nth-child({position})'
        own = f"{nth}:is(label)", f"{nth} label"
        css += (f"{own[0]}::before, {own[1]}::before {{background-image: {_icon(outline, liquid, False)}}}"
                f"{own[0]}:has(input:checked)::before, {own[1]}:has(input:checked)::before "
                f"{{background-image: {_icon(outline, liquid, True)}}}")
    css += (
        '[data-testid="stSlider"] [data-rac][style*="position: relative"] > div:first-child '
        f"{{height: 6px !important; border-radius: 3px; box-shadow: 0 0 0 1px {HAIRLINE}, 0 0 10px {ACCENT}33}}"
        '[data-testid="stSlider"] div[data-rac][style*="position: absolute"] '
        "{width: 20px !important; height: 20px !important; border-radius: 50% !important; "
        f"background: radial-gradient(circle at 35% 30%, #F7D08A, {BRASS} 55%, #6B4F2A) !important; "
        f"border: 1px solid {TEXT}88 !important; box-shadow: 0 0 0 5px {ACCENT}2E, 0 3px 8px #000A !important}}"
        '[data-testid="stSliderThumbValue"] {'
        f"background: {SURFACE}; border: 1px solid {BRASS}; border-radius: 3px; padding: 0 0.45rem; "
        "letter-spacing: 0.08em; font-weight: 600}"
        '[data-testid="stSlider"] [data-testid="stSliderThumbValue"] p {'
        f"color: {ACCENT} !important; font-size: 0.8rem}}"
        '[data-testid="stSlider"] [data-testid="stWidgetLabel"] p {'
        f"text-transform: uppercase; letter-spacing: 0.14em; font-size: 0.72rem; color: {BRASS}}}"
    )
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
