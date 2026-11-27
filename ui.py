"""Design system of the futuristic app: colours, HTML pieces and chart builders.

Presentation only. Every number shown is computed in app.py / lab.py through
core.py and is only formatted and drawn here.
"""

import json
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ASSETS = Path(__file__).parent / "assets"

# ---------------------------------------------------------------------------
# Palette: one colour per portfolio and per ETF, used everywhere
# ---------------------------------------------------------------------------
CYAN, VIOLET, ORANGE, PINK = "#00e5ff", "#b26bff", "#ff8a3d", "#ff4fd8"
POS, NEG, WARN = "#3dff9a", "#ff3d71", "#ffc83d"
TEXT, MUTED, DIM = "#e6f1ff", "#8a9bc4", "#56658c"
SERIES_COLORS = {"Trend strategy": CYAN, "Static 80/20": VIOLET, "SPY": ORANGE}
SHORT = {"Trend strategy": "Strategy", "Static 80/20": "80/20", "SPY": "SPY"}
ETF_COLORS = {"SPY": ORANGE, "EFA": "#5b8cff", "EEM": PINK, "IEF": "#2dd4bf", "GLD": "#ffd84d", "T-bills": "#8a9bc4"}
MONO = "JetBrains Mono, ui-monospace, monospace"
DISPLAY = "Orbitron, Space Grotesk, sans-serif"


def rgba(hex_color, a):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


# ---------------------------------------------------------------------------
# Number formatting
# ---------------------------------------------------------------------------
def pct(x, d=1):
    if x is None or pd.isna(x):
        return "–"
    if abs(x) < 0.5 * 10 ** -(d + 2):
        x = 0.0
    return f"{x:.{d}%}"


def num(x, d=2):
    return "–" if x is None or pd.isna(x) else f"{x:.{d}f}"


def counter(value, unit="", d=1, prefix=""):
    """A number that counts up on screen (CSS only). `value` already in display units."""
    if value is None or pd.isna(value):
        return "–"
    s = f"{abs(value):.{d}f}"
    sign = "−" if value < 0 and float(s) != 0 else ""
    n, dec = (s.split(".") + [""])[:2]
    cls = f"sx-count d{d}" if d else "sx-count"
    style = f"--n:{int(n)};--d:{int(dec) if dec else 0}"
    shown = f"{sign}{prefix}{s}{unit}"
    pre = f'<span class="u" style="margin:0 2px 0 0">{escape(prefix)}</span>' if prefix else ""
    return (f'<span class="sx-sr">{shown}</span><span aria-hidden="true">{sign}{pre}<span class="{cls}" style="{style}"></span>'
            f'<span class="u">{escape(unit)}</span></span>')


# ---------------------------------------------------------------------------
# HTML building blocks
# ---------------------------------------------------------------------------
def css():
    return ASSETS / "style.css"


def status_bar(items):
    """items: list of (dot_class, label, value)."""
    chips = "".join(
        f'<span class="sx-chip"><span class="sx-dot {d}"></span>{escape(k)} <b>{escape(v)}</b></span>'
        for d, k, v in items
    )
    return f'<div class="sx-status">{chips}</div>'


def hero(kicker, title, sub_html, tags):
    t = "".join(f'<span class="sx-tag">{escape(x)}</span>' for x in tags)
    return (f'<div class="sx-hero"><div class="sx-kicker">{escape(kicker)}</div>'
            f'<h1 class="sx-title">{escape(title)}</h1><div class="sx-sub">{sub_html}</div><div>{t}</div></div>')


def page_head(kicker, title, text_html=""):
    p = f"<p>{text_html}</p>" if text_html else ""
    return f'<div class="sx-pagehead"><div class="sx-kicker">{escape(kicker)}</div><h1>{escape(title)}</h1>{p}</div>'


def section(n, title, app_only=False):
    tag = '<span class="app-only">APP ONLY</span>' if app_only else ""
    return f'<div class="sx-section"><span class="n">{n:02d}</span><span>{escape(title)}</span>{tag}</div>'


def note(html):
    return f'<div class="sx-note">{html}</div>'


def alert(tag, html, red=False):
    return f'<div class="sx-alert{" red" if red else ""}"><span class="tag">{escape(tag)}</span><span>{html}</span></div>'


def kpi_cards(cards, six=False):
    """cards: list of dicts with label, value_html, delta, tone (good/bad/flat), color, fill (0-1)."""
    out = []
    for i, c in enumerate(cards):
        delta = f'<span class="delta {c.get("tone", "flat")}">{escape(c["delta"])}</span>' if c.get("delta") else ""
        fill = c.get("fill")
        bar = f'<div class="bar"><i style="--w:{max(0.02, min(1, fill)) * 100:.0f}%"></i></div>' if fill is not None else ""
        out.append(
            f'<div class="sx-kpi" style="--c:{c.get("color", CYAN)};animation-delay:{i * 0.07:.2f}s">'
            f'<span class="corner tl"></span><span class="corner br"></span>'
            f'<div class="lbl">{escape(c["label"])}</div><div class="val">{c["value_html"]}</div>{delta}{bar}</div>'
        )
    return f'<div class="sx-kpis{" six" if six else ""}">{"".join(out)}</div>'


def terminal(lines, title="AUTO-BRIEFING", right="RULE-BASED · NO AI MODEL"):
    body = "".join(
        f'<div class="ln" style="animation-delay:{0.25 + i * 0.35:.2f}s">{ln}</div>' for i, ln in enumerate(lines)
    )
    cursor = f'<div class="ln" style="animation-delay:{0.25 + len(lines) * 0.35:.2f}s"><span class="cursor"></span></div>'
    return (f'<div class="sx-term"><div class="hd"><span><span class="lights"><i></i><i></i><i></i></span>'
            f'&nbsp;&nbsp;{escape(title)}</span><span>{escape(right)}</span></div>{body}{cursor}</div>')


def holo_table(metrics, rows, best_rules, colors):
    """metrics: DataFrame rows = measures, columns = portfolios. rows: {measure: formatter}.
    best_rules: {measure: "max" | "min" | "absmin"} marks the best portfolio in each row."""
    cols = list(metrics.columns)
    head = "".join(f'<th><span class="sw" style="background:{colors.get(c, CYAN)};box-shadow:0 0 8px {colors.get(c, CYAN)}"></span>{escape(c)}</th>' for c in cols)
    body = []
    for r, fmt in rows.items():
        vals = metrics.loc[r]
        best = None
        rule = best_rules.get(r)
        clean = vals.dropna()
        if rule and len(clean) > 1 and clean.nunique() > 1:
            best = {"max": clean.idxmax, "min": clean.idxmin, "absmin": clean.abs().idxmin}[rule]()
        tds = "".join(f'<td class="{"best" if c == best else ""}">{fmt(vals[c])}</td>' for c in cols)
        body.append(f"<tr><td>{escape(r)}</td>{tds}</tr>")
    return f'<table class="sx-table"><thead><tr><th>Measure</th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def mini_card(kicker, title, rows, foot="", scale=None):
    """rows: list of (label, value, color, display). Bars are centred on zero for +/- values."""
    vals = [abs(v) for _, v, _, _ in rows if v is not None and not pd.isna(v)]
    scale = scale or (max(vals) if vals else 1) or 1
    has_neg = any(v is not None and v < 0 for _, v, _, _ in rows)
    out = []
    for k, v, col, disp in rows:
        w = 0 if v is None or pd.isna(v) else min(abs(v) / scale, 1)
        if has_neg:
            left = 50 - w * 50 if v < 0 else 50
            bar = f'<i style="left:{left:.1f}%;width:{w * 50:.1f}%;background:{col};box-shadow:0 0 10px {col};transform-origin:{"right" if v < 0 else "left"}"></i>'
            mid = '<span style="position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:rgba(255,255,255,.18)"></span>'
        else:
            bar = f'<i style="left:0;width:{w * 100:.1f}%;background:{col};box-shadow:0 0 10px {col};transform-origin:left"></i>'
            mid = ""
        out.append(f'<div class="row"><span class="k">{escape(k)}</span><span class="track">{mid}{bar}</span><span class="v">{disp}</span></div>')
    f = f'<div class="foot">{foot}</div>' if foot else ""
    return f'<div class="sx-mini"><div class="t">{escape(kicker)}</div><div class="h">{escape(title)}</div>{"".join(out)}{f}</div>'


def check_row(ok, text):
    tag = '<span class="ok">PASS</span>' if ok else '<span class="bad">FAIL</span>'
    return f'<div class="sx-check">{tag}<span>{escape(text)}</span></div>'


def signal_matrix(trail, weights_row, base):
    """trail: DataFrame ETFs x horizons of trailing returns (decimal). Shows up/down cells and the score."""
    hs = list(trail.columns)
    head = "<tr><th></th>" + "".join(f"<th>{h}M</th>" for h in hs) + "<th>Score</th><th>Held</th></tr>"
    rows = []
    for i, etf in enumerate(trail.index):
        cells = "".join(
            f'<td class="{"up" if v > 0 else "down"}" style="animation-delay:{(i * len(hs) + j) * 0.025:.3f}s">'
            f'{"▲" if v > 0 else "▼"} {v:+.1%}</td>'
            for j, v in enumerate(trail.loc[etf])
        )
        score = weights_row[etf] / base[etf]
        rows.append(f'<tr><td class="etf" style="color:{ETF_COLORS[etf]}">{etf}</td>{cells}'
                    f'<td class="score">{score:.0%}</td><td class="score" style="color:{TEXT}">{weights_row[etf]:.1%}</td></tr>')
    return f'<table class="sx-matrix">{head}{"".join(rows)}</table>'


def footer(left, right):
    return f'<div class="sx-foot"><span>{left}</span><span>{right}</span></div>'


def globe_html(markers, title, height=460):
    tpl = (ASSETS / "globe.html").read_text(encoding="utf-8")
    land = json.loads((ASSETS / "land_points.json").read_text(encoding="utf-8"))
    payload = json.dumps({"markers": markers, "title": title, "height": height, "land": land}, separators=(",", ":"))
    return tpl.replace("__DATA__", payload)


# ---------------------------------------------------------------------------
# ECharts building blocks (rendered with st.echarts_chart, theme=None)
# ---------------------------------------------------------------------------
_AXIS = {
    "axisLine": {"lineStyle": {"color": "rgba(0,229,255,0.25)"}},
    "axisTick": {"show": False},
    "axisLabel": {"color": MUTED, "fontFamily": MONO, "fontSize": 11},
    "splitLine": {"lineStyle": {"color": "rgba(0,229,255,0.07)", "type": "dashed"}},
    "nameTextStyle": {"color": MUTED, "fontFamily": MONO, "fontSize": 11},
}


def _axis(**kw):
    a = json.loads(json.dumps(_AXIS))
    a.update(kw)
    return a


def _tooltip(trigger="axis", fmt=None):
    t = {
        "trigger": trigger,
        "backgroundColor": "rgba(6,10,24,0.94)",
        "borderColor": "rgba(0,229,255,0.45)",
        "borderWidth": 1,
        "padding": [8, 12],
        "textStyle": {"color": TEXT, "fontFamily": MONO, "fontSize": 12},
        "extraCssText": "box-shadow:0 0 28px rgba(0,229,255,.25);border-radius:10px;",
    }
    if trigger == "axis":
        t["axisPointer"] = {"type": "line", "lineStyle": {"color": "rgba(0,229,255,0.55)", "width": 1}}
    if fmt:
        t["valueFormatter"] = fmt
    return t


def _legend(**kw):
    lg = {"top": 0, "left": "center", "icon": "roundRect", "itemWidth": 16, "itemHeight": 4, "itemGap": 22,
          "textStyle": {"color": "#cfdcf5", "fontFamily": MONO, "fontSize": 11}}
    lg.update(kw)
    return lg


def _base(**kw):
    o = {
        "backgroundColor": "transparent",
        "textStyle": {"fontFamily": MONO, "color": MUTED},
        "animationDuration": 1800,
        "animationEasing": "cubicOut",
        "animationDurationUpdate": 700,
        "grid": {"left": 56, "right": 24, "top": 44, "bottom": 40, "containLabel": False},
    }
    o.update(kw)
    return o


def _zoom():
    return [
        {"type": "inside", "throttle": 40},
        {"type": "slider", "height": 18, "bottom": 6, "borderColor": "rgba(0,229,255,0.18)",
         "backgroundColor": "rgba(10,16,34,0.6)", "fillerColor": "rgba(0,229,255,0.10)",
         "handleStyle": {"color": CYAN, "borderColor": CYAN, "shadowBlur": 8, "shadowColor": CYAN},
         "moveHandleStyle": {"color": "rgba(0,229,255,0.35)"},
         "dataBackground": {"lineStyle": {"color": "rgba(0,229,255,0.45)"}, "areaStyle": {"color": "rgba(0,229,255,0.08)"}},
         "selectedDataBackground": {"lineStyle": {"color": CYAN}, "areaStyle": {"color": "rgba(0,229,255,0.18)"}},
         "textStyle": {"color": MUTED, "fontFamily": MONO, "fontSize": 10}, "showDetail": False},
    ]


def _grad(color, top=0.35, bottom=0.0):
    return {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1,
            "colorStops": [{"offset": 0, "color": rgba(color, top)}, {"offset": 1, "color": rgba(color, bottom)}]}


def _crisis_marks(crises, first, last, label=True):
    data = []
    for c in crises:
        s, e = pd.Timestamp(c["start"]), pd.Timestamp(c["end"])
        if e < first or s > last:
            continue
        data.append([{"name": c["short"], "xAxis": max(s, first).strftime("%Y-%m-%d")},
                     {"xAxis": min(e, last).strftime("%Y-%m-%d")}])
    return {
        "silent": True,
        "itemStyle": {"color": "rgba(255,61,113,0.07)", "borderColor": "rgba(255,61,113,0.25)", "borderWidth": 0},
        "label": {"show": label, "position": "insideTop", "color": "rgba(255,120,150,0.85)",
                  "fontFamily": MONO, "fontSize": 10, "distance": 6},
        "data": data,
    }


def line_chart(df, colors, fmt="%.2f", log=False, y_name="", y_suffix="", crises=None, area_first=True,
               zoom=True, glow_first=True, step=False, y_min=None, y_max=None, dashed=(), area_origin="start"):
    """Multi-line time chart with neon glow. df index = dates, columns = series."""
    d = df.rename_axis("Date").reset_index()
    d["Date"] = d["Date"].dt.strftime("%Y-%m-%d")
    cols = [c for c in df.columns]
    series = []
    for i, c in enumerate(cols):
        col = colors.get(c, CYAN)
        lead = i == 0 and glow_first
        s = {
            "type": "line", "name": c, "encode": {"x": "Date", "y": c}, "showSymbol": False,
            "symbol": "circle", "symbolSize": 7,
            "lineStyle": {"width": 2.6 if lead else 1.7, "color": col, "shadowColor": col,
                          "shadowBlur": 16 if lead else 6, "type": "dashed" if c in dashed else "solid"},
            "itemStyle": {"color": col, "borderColor": "#05070f", "borderWidth": 1.5},
            "emphasis": {"focus": "series", "lineStyle": {"width": 3}},
            "z": 5 if lead else 3,
        }
        if step:
            s["step"] = "end"
        if lead and area_first:
            s["areaStyle"] = {"color": _grad(col, 0.28, 0.0) if area_origin == "start" else _grad(col, 0.0, 0.3),
                              "origin": area_origin if not log else "auto"}
        if i == 0 and crises:
            s["markArea"] = crises
        series.append(s)
    y = _axis(type="log" if log else "value", scale=True, name=y_name, nameGap=14,
              axisLabel={"color": MUTED, "fontFamily": MONO, "fontSize": 11, "formatter": "{value}" + y_suffix})
    if y_min is not None:
        y["min"] = y_min
    if y_max is not None:
        y["max"] = y_max
    x = _axis(type="time", splitLine={"show": False},
              axisLabel={"color": MUTED, "fontFamily": MONO, "fontSize": 11, "formatter": "{yyyy}", "hideOverlap": True})
    o = _base(
        dataset={"source": d},
        legend=_legend(),
        tooltip=_tooltip(fmt=fmt),
        xAxis=x, yAxis=y, series=series,
    )
    if zoom:
        o["dataZoom"] = _zoom()
        o["grid"] = {"left": 56, "right": 24, "top": 44, "bottom": 58}
    return o


def stacked_area(df, colors, fmt="%.0f%%"):
    """Stacked weights (in %) over time, step shaped."""
    d = df.rename_axis("Date").reset_index()
    d["Date"] = d["Date"].dt.strftime("%Y-%m-%d")
    series = []
    for c in df.columns:
        col = colors[c]
        series.append({
            "type": "line", "name": c, "stack": "w", "step": "end", "encode": {"x": "Date", "y": c},
            "showSymbol": False, "lineStyle": {"width": 0},
            "areaStyle": {"color": {"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1,
                                    "colorStops": [{"offset": 0, "color": rgba(col, 0.9)}, {"offset": 1, "color": rgba(col, 0.45)}]},
                          "shadowColor": col, "shadowBlur": 6},
            "itemStyle": {"color": col}, "emphasis": {"focus": "series"},
        })
    return _base(
        dataset={"source": d}, legend=_legend(), tooltip=_tooltip(fmt=fmt),
        xAxis=_axis(type="time", splitLine={"show": False},
                    axisLabel={"color": MUTED, "fontFamily": MONO, "fontSize": 11, "formatter": "{yyyy}"}),
        yAxis=_axis(type="value", min=0, max=100, axisLabel={"color": MUTED, "fontFamily": MONO, "fontSize": 11, "formatter": "{value}%"}),
        series=series, dataZoom=_zoom(), grid={"left": 50, "right": 20, "top": 44, "bottom": 58},
    )


def heatmap(x_labels, y_labels, data, vmin, vmax, colors, label=False, fmt=None, piece_text=None, height_hint=None,
            visual=True, cell_gap=1):
    """data: list of [x_index, y_index, value]."""
    o = _base(
        tooltip=_tooltip("item"),
        grid={"left": 70, "right": 16, "top": 16, "bottom": 70 if visual else 30},
        xAxis={"type": "category", "data": x_labels, "splitArea": {"show": False},
               "axisLine": {"lineStyle": {"color": "rgba(0,229,255,0.25)"}}, "axisTick": {"show": False},
               "axisLabel": {"color": MUTED, "fontFamily": MONO, "fontSize": 10, "hideOverlap": True}},
        yAxis={"type": "category", "data": y_labels, "splitArea": {"show": False}, "inverse": True,
               "axisLine": {"show": False}, "axisTick": {"show": False},
               "axisLabel": {"color": "#cfdcf5", "fontFamily": MONO, "fontSize": 11}},
        series=[{
            "type": "heatmap", "data": data,
            "itemStyle": {"borderColor": "#05070f", "borderWidth": cell_gap, "borderRadius": 2},
            "emphasis": {"itemStyle": {"shadowBlur": 14, "shadowColor": CYAN, "borderColor": CYAN, "borderWidth": 1}},
            "label": {"show": label, "color": TEXT, "fontFamily": MONO, "fontSize": 10, "formatter": "{@[2]}"},
            "progressive": 0, "animation": True,
        }],
    )
    if fmt:
        o["tooltip"]["valueFormatter"] = fmt
    if visual:
        o["visualMap"] = {
            "min": vmin, "max": vmax, "calculable": False, "orient": "horizontal", "left": "center", "bottom": 4,
            "itemWidth": 12, "itemHeight": 220, "inRange": {"color": colors},
            "textStyle": {"color": MUTED, "fontFamily": MONO, "fontSize": 10},
            "text": piece_text or ["", ""],
        }
    else:
        o["visualMap"] = {"show": False, "min": vmin, "max": vmax, "inRange": {"color": colors}}
    return o


def gauge(value, name, color=CYAN, color2=VIOLET, suffix="%", maxv=100, d=0):
    return _base(series=[
        {"type": "gauge", "startAngle": 220, "endAngle": -40, "min": 0, "max": maxv, "radius": "92%",
         "center": ["50%", "56%"],
         "progress": {"show": True, "width": 14, "roundCap": True,
                      "itemStyle": {"color": {"type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 0,
                                              "colorStops": [{"offset": 0, "color": color2}, {"offset": 1, "color": color}]},
                                    "shadowBlur": 22, "shadowColor": color}},
         "axisLine": {"roundCap": True, "lineStyle": {"width": 14, "color": [[1, "rgba(255,255,255,0.06)"]]}},
         "pointer": {"show": False}, "anchor": {"show": False},
         "axisTick": {"distance": -26, "splitNumber": 4, "lineStyle": {"color": "rgba(0,229,255,0.35)", "width": 1}, "length": 4},
         "splitLine": {"distance": -30, "length": 9, "lineStyle": {"color": "rgba(0,229,255,0.55)", "width": 1.5}},
         "axisLabel": {"distance": -14, "color": DIM, "fontFamily": MONO, "fontSize": 9},
         "title": {"offsetCenter": [0, "34%"], "color": MUTED, "fontSize": 11, "fontFamily": MONO},
         "detail": {"valueAnimation": True, "offsetCenter": [0, "-4%"], "fontSize": 34, "fontFamily": DISPLAY,
                    "fontWeight": 700, "color": TEXT, "formatter": "{value}" + suffix, "precision": d,
                    "textShadowColor": color, "textShadowBlur": 16},
         "data": [{"value": round(float(value), d), "name": name}]},
        {"type": "gauge", "startAngle": 220, "endAngle": -40, "radius": "70%", "center": ["50%", "56%"],
         "axisLine": {"lineStyle": {"width": 1, "color": [[1, "rgba(0,229,255,0.25)"]]}},
         "pointer": {"show": False}, "axisTick": {"show": False}, "splitLine": {"show": False},
         "axisLabel": {"show": False}, "detail": {"show": False}, "title": {"show": False}, "data": [{"value": 0}]},
    ], animationDuration=1600)


def radar(indicators, series_list):
    """series_list: list of (name, values, color)."""
    return _base(
        legend=_legend(bottom=0, top=None),
        tooltip=_tooltip("item"),
        radar={
            "indicator": [{"name": n, "max": 1} for n in indicators],
            "radius": "58%", "center": ["50%", "44%"], "splitNumber": 4, "shape": "polygon",
            "axisName": {"color": "#cfdcf5", "fontFamily": MONO, "fontSize": 12},
            "splitLine": {"lineStyle": {"color": "rgba(0,229,255,0.18)"}},
            "splitArea": {"areaStyle": {"color": ["rgba(0,229,255,0.02)", "rgba(0,229,255,0.05)"]}},
            "axisLine": {"lineStyle": {"color": "rgba(0,229,255,0.25)"}},
        },
        series=[{
            "type": "radar", "symbol": "circle", "symbolSize": 6,
            "data": [{"name": n, "value": [round(float(v), 3) for v in vals],
                      "lineStyle": {"color": c, "width": 2, "shadowBlur": 14, "shadowColor": c},
                      "itemStyle": {"color": c}, "areaStyle": {"color": rgba(c, 0.18)}}
                     for n, vals, c in series_list],
        }],
    )


def fan_chart(x_years, bands, medians, invested, lead_color=CYAN):
    """Monte Carlo fan. bands = dict p5,p25,p75,p95 for the lead portfolio; medians = {name: (values, color)}."""
    xs = [round(float(v), 4) for v in x_years]
    r = lambda a: [round(float(v), 0) for v in a]
    p5, p25, p75, p95 = (np.asarray(bands[k]) for k in ("p5", "p25", "p75", "p95"))
    series = [
        {"type": "line", "name": "p5", "data": [list(p) for p in zip(xs, r(p5))], "stack": "outer", "showSymbol": False,
         "lineStyle": {"opacity": 0}, "tooltip": {"show": False}, "silent": True},
        {"type": "line", "name": "5 to 95%", "data": [list(p) for p in zip(xs, r(p95 - p5))], "stack": "outer",
         "showSymbol": False, "lineStyle": {"opacity": 0}, "areaStyle": {"color": rgba(lead_color, 0.10)},
         "itemStyle": {"color": rgba(lead_color, 0.35)}, "tooltip": {"show": False}, "silent": True},
        {"type": "line", "name": "p25", "data": [list(p) for p in zip(xs, r(p25))], "stack": "inner", "showSymbol": False,
         "lineStyle": {"opacity": 0}, "tooltip": {"show": False}, "silent": True},
        {"type": "line", "name": "25 to 75%", "data": [list(p) for p in zip(xs, r(p75 - p25))], "stack": "inner",
         "showSymbol": False, "lineStyle": {"opacity": 0}, "areaStyle": {"color": rgba(lead_color, 0.20)},
         "itemStyle": {"color": rgba(lead_color, 0.6)}, "tooltip": {"show": False}, "silent": True},
        {"type": "line", "name": "Invested", "data": [list(p) for p in zip(xs, r(invested))], "showSymbol": False,
         "lineStyle": {"color": DIM, "width": 1.2, "type": "dotted"}, "itemStyle": {"color": DIM}},
    ]
    for i, (name, (vals, col)) in enumerate(medians.items()):
        lead = i == 0
        series.append({"type": "line", "name": f"{name} (median)", "data": [list(p) for p in zip(xs, r(vals))],
                       "showSymbol": False, "lineStyle": {"color": col, "width": 2.6 if lead else 1.6,
                                                          "type": "solid" if lead else "dashed",
                                                          "shadowBlur": 16 if lead else 4, "shadowColor": col},
                       "itemStyle": {"color": col}, "z": 6 if lead else 4})
    return _base(
        legend=_legend(data=["5 to 95%", "25 to 75%"] + [f"{n} (median)" for n in medians] + ["Invested"]),
        tooltip=_tooltip(fmt="€%,.0f"),
        xAxis=_axis(type="value", name="Years ahead", nameLocation="middle", nameGap=28, min=0, max=xs[-1],
                    splitLine={"show": False}),
        yAxis=_axis(type="value", name="Wealth (€)", scale=False,
                    axisLabel={"color": MUTED, "fontFamily": MONO, "fontSize": 11}),
        series=series, grid={"left": 76, "right": 24, "top": 46, "bottom": 50},
    )


def histogram(edges, counts_by_name, colors):
    centers = [(a + b) / 2 for a, b in zip(edges[:-1], edges[1:])]
    labels = [f"€{c / 1000:,.0f}k" for c in centers]
    series = []
    for name, counts in counts_by_name.items():
        col = colors[name]
        series.append({"type": "bar", "name": name, "data": [int(v) for v in counts], "barGap": "-100%",
                       "barCategoryGap": "8%",
                       "itemStyle": {"color": _grad(col, 0.75, 0.15), "borderColor": col, "borderWidth": 1,
                                     "shadowBlur": 8, "shadowColor": rgba(col, 0.6)}})
    return _base(
        legend=_legend(), tooltip=_tooltip(fmt="%,d paths"),
        xAxis={"type": "category", "data": labels, "axisLine": {"lineStyle": {"color": "rgba(0,229,255,0.25)"}},
               "axisTick": {"show": False}, "axisLabel": {"color": MUTED, "fontFamily": MONO, "fontSize": 10, "hideOverlap": True}},
        yAxis=_axis(type="value", name="Paths"),
        series=series, grid={"left": 56, "right": 16, "top": 44, "bottom": 34},
    )


def xy_lines(x, ys, colors, x_name="", y_name="", fmt=None, y_suffix="", mark_x=None, dashed=()):
    series = []
    for i, (name, vals) in enumerate(ys.items()):
        col = colors[name]
        s = {"type": "line", "name": name, "data": [[float(a), round(float(b), 4)] for a, b in zip(x, vals)],
             "showSymbol": False, "smooth": False,
             "lineStyle": {"color": col, "width": 2.4 if i == 0 else 1.8, "shadowBlur": 12 if i == 0 else 5,
                           "shadowColor": col, "type": "dashed" if name in dashed else "solid"},
             "itemStyle": {"color": col}}
        if i == 0 and mark_x is not None:
            s["markLine"] = {"silent": True, "symbol": "none",
                             "lineStyle": {"color": WARN, "type": "dashed", "width": 1.2, "shadowBlur": 8, "shadowColor": WARN},
                             "label": {"color": WARN, "fontFamily": MONO, "fontSize": 10, "formatter": "{b}"},
                             "data": [{"name": mark_x[1], "xAxis": float(mark_x[0])}]}
        series.append(s)
    return _base(
        legend=_legend(), tooltip=_tooltip(fmt=fmt),
        xAxis=_axis(type="value", name=x_name, nameLocation="middle", nameGap=28, splitLine={"show": False},
                    min=float(min(x)), max=float(max(x))),
        yAxis=_axis(type="value", name=y_name, scale=True,
                    axisLabel={"color": MUTED, "fontFamily": MONO, "fontSize": 11, "formatter": "{value}" + y_suffix}),
        series=series, grid={"left": 60, "right": 24, "top": 46, "bottom": 50},
    )


# ---------------------------------------------------------------------------
# Plotly 3D and animation (rendered with st.plotly_chart, theme=None)
# ---------------------------------------------------------------------------
def _scene_axis(title, suffix=""):
    return dict(title=dict(text=title, font=dict(color=MUTED, family=MONO, size=11)),
                backgroundcolor="#081127", showbackground=True,
                gridcolor="#173158", zerolinecolor="#1f5a7a",
                linecolor="#1f5a7a", tickfont=dict(color=MUTED, family=MONO, size=10),
                ticksuffix=suffix, showspikes=False)


def _plotly_layout(height):
    return dict(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family=MONO, color=MUTED), margin=dict(l=0, r=0, t=10, b=0),
                hoverlabel=dict(bgcolor="rgba(6,10,24,0.95)", bordercolor=CYAN, font=dict(family=MONO, color=TEXT, size=12)),
                showlegend=True,
                legend=dict(orientation="h", x=0.5, xanchor="center", y=1.0, font=dict(color="#cfdcf5", size=11)))


NEON_SCALE = [[0, NEG], [0.35, "#7a2cff"], [0.65, "#2f7bff"], [1, CYAN]]


def universe_3d(grid, cur, current_label, height=600):
    """3D map of every horizon combination.

    grid : rows for all combinations x cost levels (strands: how each combination moves as costs rise)
    cur  : rows for all combinations at the user's cost level (spheres)
    """
    fig = go.Figure()
    allsr = pd.concat([grid["Sharpe ratio"], cur["Sharpe ratio"]])
    smin, smax = float(allsr.min()), float(allsr.max())
    for label, g in grid.groupby("horizons", sort=False):
        g = g.sort_values("cost_bps")
        fig.add_trace(go.Scatter3d(
            x=g["Volatility"] * 100, y=g["Max drawdown"] * 100, z=g["Annualized return"] * 100,
            mode="lines+markers", showlegend=False,
            line=dict(color=g["Sharpe ratio"], colorscale=NEON_SCALE, cmin=smin, cmax=smax, width=4),
            marker=dict(size=2.2, color=g["Sharpe ratio"], colorscale=NEON_SCALE, cmin=smin, cmax=smax),
            customdata=np.stack([g["cost_bps"], g["Sharpe ratio"]], axis=-1), text=[label] * len(g),
            hovertemplate="<b>%{text}</b> at %{customdata[0]} bps<br>Return %{z:.2f}%<br>Volatility %{x:.2f}%"
                          "<br>Max drawdown %{y:.1f}%<br>Sharpe %{customdata[1]:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter3d(
        x=cur["Volatility"] * 100, y=cur["Max drawdown"] * 100, z=cur["Annualized return"] * 100,
        mode="markers", name="At your cost level",

        marker=dict(size=5 + 2.2 * cur["n_h"], color=cur["Sharpe ratio"], colorscale=NEON_SCALE, cmin=smin, cmax=smax,
                    line=dict(color="rgba(255,255,255,0.7)", width=1), opacity=1,
                    colorbar=dict(title=dict(text="Sharpe", font=dict(color=MUTED, size=11)), thickness=10, len=0.55,
                                  x=0.98, tickfont=dict(color=MUTED, size=10), outlinewidth=0)),
        customdata=np.stack([cur["Sharpe ratio"], cur["turnover"] * 100], axis=-1), hovertext=cur["horizons"],
        hovertemplate="<b>%{hovertext}</b><br>Return %{z:.2f}%<br>Volatility %{x:.2f}%<br>Max drawdown %{y:.1f}%"
                      "<br>Sharpe %{customdata[0]:.2f}<br>Turnover %{customdata[1]:.0f}%/yr<extra></extra>"))
    sel = cur[cur["horizons"] == current_label]
    if len(sel):
        fig.add_trace(go.Scatter3d(
            x=sel["Volatility"] * 100, y=sel["Max drawdown"] * 100, z=sel["Annualized return"] * 100,
            mode="markers", name="Your selection",
            marker=dict(size=17, color="rgba(0,229,255,0.10)", line=dict(color=CYAN, width=3)), hoverinfo="skip"))
    lay = _plotly_layout(height)
    lay["scene"] = dict(xaxis=_scene_axis("Volatility", "%"), yaxis=_scene_axis("Max drawdown", "%"),
                        zaxis=_scene_axis("Annualized return", "%"), bgcolor="rgba(0,0,0,0)",
                        camera=dict(eye=dict(x=1.3, y=-1.25, z=0.62)), aspectmode="manual",
                        aspectratio=dict(x=1.15, y=1.0, z=0.9))
    fig.update_layout(**lay)
    return fig


def terrain_3d(tdf, cur_year, cur_cost, height=600):
    z = tdf.to_numpy()
    zmax = float(np.nanmax(np.abs(z))) or 1.0
    fig = go.Figure()
    fig.add_trace(go.Surface(
        z=z, x=list(tdf.columns), y=list(tdf.index), cmin=-zmax, cmax=zmax,
        colorscale=[[0, NEG], [0.45, "#3a0f3f"], [0.5, "#101a3a"], [0.55, "#0b3a5a"], [1, CYAN]],
        opacity=0.96, showscale=True, name="Sharpe gain",
        colorbar=dict(title=dict(text="Sharpe gain", font=dict(color=MUTED, size=11)), thickness=10, len=0.55, x=0.98,
                      tickfont=dict(color=MUTED, size=10), outlinewidth=0),
        contours=dict(z=dict(show=True, usecolormap=True, project=dict(z=True), width=2),
                      x=dict(show=True, color="rgba(0,229,255,0.15)", width=1),
                      y=dict(show=True, color="rgba(0,229,255,0.15)", width=1)),
        lighting=dict(ambient=0.55, diffuse=0.8, specular=0.6, roughness=0.35, fresnel=0.4),
        hovertemplate="Start %{x}<br>Cost %{y} bps<br>Sharpe gain %{z:+.2f}<extra></extra>",
    ))
    fig.add_trace(go.Surface(z=np.zeros_like(z), x=list(tdf.columns), y=list(tdf.index), showscale=False,
                             colorscale=[[0, "rgba(255,255,255,0.08)"], [1, "rgba(255,255,255,0.08)"]], opacity=0.25,
                             hoverinfo="skip", name="Break-even plane"))
    if cur_year in tdf.columns and cur_cost in tdf.index:
        zc = float(tdf.loc[cur_cost, cur_year])
        fig.add_trace(go.Scatter3d(x=[cur_year], y=[cur_cost], z=[zc], mode="markers+text", text=["  YOUR SETTINGS"],
                                   textfont=dict(color=WARN, family=MONO, size=11), textposition="middle right",
                                   marker=dict(size=7, color=WARN, line=dict(color="white", width=1)),
                                   hovertemplate="Your settings<br>Sharpe gain %{z:+.2f}<extra></extra>", showlegend=False))
    lay = _plotly_layout(height)
    lay["showlegend"] = False
    lay["scene"] = dict(xaxis=_scene_axis("First year of window"), yaxis=_scene_axis("Cost (bps)"),
                        zaxis=_scene_axis("Sharpe gain vs 80/20"), bgcolor="rgba(0,0,0,0)",
                        camera=dict(eye=dict(x=-1.25, y=-1.35, z=0.78)), aspectmode="manual",
                        aspectratio=dict(x=1.3, y=1.0, z=0.75))
    fig.update_layout(**lay)
    return fig


def replay_fig(growth, weights, scores, events, height=620, step=1):
    """Animated month-by-month replay.

    growth : DataFrame of growth of 1 (index dates incl. the start point), columns = portfolios
    weights: DataFrame of held weights in % incl. 'T-bills' (index = months)
    scores : DataFrame of trend scores 0-1 per ETF (index = months)
    events : dict {Timestamp: text} shown when the replay passes that month
    """
    names = list(growth.columns)
    months = list(weights.index)
    etf_rows = list(weights.columns)
    fig = make_subplots(rows=2, cols=2, column_widths=[0.66, 0.34], row_heights=[0.5, 0.5],
                        specs=[[{"rowspan": 2}, {}], [None, {}]], horizontal_spacing=0.07, vertical_spacing=0.16,
                        subplot_titles=("GROWTH OF 1", "WHAT IT HOLDS", "TREND SCORE"))
    ymax = float(growth.max().max()) * 1.06
    ymin = float(growth.min().min()) * 0.94

    def line_traces(k):
        g = growth.iloc[: k + 2]
        out = []
        for n in names:
            out.append(go.Scatter(x=g.index, y=g[n], mode="lines", name=n,
                                  line=dict(color=SERIES_COLORS[n], width=3 if n == "Trend strategy" else 1.8)))
        for n in names:
            out.append(go.Scatter(x=[g.index[-1]], y=[g[n].iloc[-1]], mode="markers", showlegend=False,
                                  marker=dict(size=14 if n == "Trend strategy" else 9, color=SERIES_COLORS[n],
                                              line=dict(color="rgba(255,255,255,0.85)", width=1.5)),
                                  hovertemplate=f"{n}<br>%{{y:.2f}}<extra></extra>"))
        return out

    def bar_traces(k):
        w = weights.iloc[k]
        s = scores.iloc[k]
        return [
            go.Bar(x=w.values, y=etf_rows, orientation="h", showlegend=False,
                   marker=dict(color=[ETF_COLORS[e] for e in etf_rows], line=dict(color="rgba(255,255,255,0.3)", width=1)),
                   text=[f"{v:.0f}%" for v in w.values], textposition="outside", textfont=dict(color=TEXT, size=11),
                   hovertemplate="%{y}: %{x:.1f}%<extra></extra>"),
            go.Bar(x=list(s.index), y=s.values * 100, showlegend=False,
                   marker=dict(color=[POS if v >= 0.999 else (WARN if v > 0 else NEG) for v in s.values],
                               line=dict(color="rgba(255,255,255,0.3)", width=1)),
                   text=[f"{v:.0%}" for v in s.values], textposition="outside", textfont=dict(color=TEXT, size=11),
                   hovertemplate="%{x}: %{y:.0f}%<extra></extra>"),
        ]

    def title_for(k):
        m = months[k]
        ev = events.get(m, "")
        cash = weights.iloc[k].get("T-bills", 0.0)
        t = (f"<span style='font-size:22px;color:{TEXT}'>{m:%b %Y}</span>"
             f"<span style='color:{MUTED}'>   ·   T-bills {cash:.0f}%</span>")
        if ev:
            t += f"<br><span style='color:{WARN};font-size:13px'>⚠ {ev}</span>"
        return t

    ks = list(range(0, len(months), step))
    if ks[-1] != len(months) - 1:
        ks.append(len(months) - 1)
    k_last = ks[-1]
    # the chart opens on the last month (full picture); PLAY rewinds and replays from the start
    for tr in line_traces(k_last):
        fig.add_trace(tr, row=1, col=1)
    b = bar_traces(k_last)
    fig.add_trace(b[0], row=1, col=2)
    fig.add_trace(b[1], row=2, col=2)

    frames = []
    for k in ks:
        frames.append(go.Frame(name=str(k), data=line_traces(k) + bar_traces(k),
                               traces=list(range(2 * len(names) + 2)),
                               layout=dict(title=dict(text=title_for(k)))))
    fig.frames = frames

    slider_steps = [dict(method="animate", label=f"{months[k]:%Y}" if months[k].month == 1 or k == 0 else "",
                         args=[[str(k)], dict(mode="immediate", frame=dict(duration=0, redraw=False),
                                              transition=dict(duration=0))]) for k in ks]
    play = dict(frame=dict(duration=55, redraw=False), transition=dict(duration=0), mode="immediate")
    lay = _plotly_layout(height)
    lay.update(
        title=dict(text=title_for(k_last), x=0.01, y=0.985, xanchor="left", font=dict(family=MONO, size=14, color=TEXT)),
        margin=dict(l=10, r=10, t=96, b=10),
        legend=dict(orientation="h", x=0.005, y=0.985, xanchor="left", yanchor="top", bgcolor="rgba(5,7,15,0.6)",
                    font=dict(color="#cfdcf5", size=11)),
        updatemenus=[dict(
            type="buttons", direction="left", x=1.0, xanchor="right", y=1.17, yanchor="top", showactive=False,
            bgcolor="rgba(0,229,255,0.08)", bordercolor=CYAN, borderwidth=1, font=dict(color=CYAN, family=MONO, size=12),
            pad=dict(r=6, t=4, b=4, l=6),
            buttons=[
                dict(label="▶  PLAY FROM START", method="animate", args=[[str(k) for k in ks], {**play, "fromcurrent": False}]),
                dict(label="❚❚  PAUSE", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))]),
                dict(label="▶  RESUME", method="animate", args=[None, {**play, "fromcurrent": True}]),
            ])],
        sliders=[dict(active=len(ks) - 1, steps=slider_steps, x=0.0, len=1.0, y=-0.02, yanchor="top", pad=dict(t=34, b=4),
                      currentvalue=dict(visible=False), bgcolor="rgba(0,229,255,0.15)", activebgcolor=CYAN,
                      bordercolor="rgba(0,229,255,0.3)", borderwidth=1, tickcolor="rgba(0,229,255,0.4)",
                      font=dict(color=MUTED, family=MONO, size=10), ticklen=4, minorticklen=0)],
    )
    fig.update_layout(**lay)
    ax = dict(gridcolor="rgba(0,229,255,0.07)", zerolinecolor="rgba(0,229,255,0.2)", linecolor="rgba(0,229,255,0.25)",
              tickfont=dict(color=MUTED, family=MONO, size=10))
    fig.update_xaxes(**ax)
    fig.update_yaxes(**ax)
    fig.update_xaxes(range=[growth.index[0], growth.index[-1]], row=1, col=1)
    fig.update_yaxes(range=[ymin, ymax], row=1, col=1)
    fig.update_xaxes(range=[0, 112], ticksuffix="%", row=1, col=2, dtick=25)
    fig.update_yaxes(autorange="reversed", row=1, col=2)
    fig.update_yaxes(range=[0, 125], ticksuffix="%", row=2, col=2, dtick=25)
    for a in fig.layout.annotations:
        a.font = dict(family=MONO, size=11, color=CYAN)
    return fig
