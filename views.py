"""The seven pages of the futuristic app.

Each function gets the shared results (ctx, built in app.py through core.py)
and only draws them. Extra analyses come from lab.py and are marked APP ONLY.
"""

import numpy as np
import pandas as pd
import streamlit as st

import core
import lab
import ui

PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["toImage", "resetCameraLastSave3d"]}

# Famous months shown during the replay and on the Time Machine cards (APP ONLY labels).
EVENTS = {
    "2008-09-01": "Lehman Brothers collapses",
    "2008-10-01": "Global markets crash",
    "2009-03-01": "Markets hit bottom",
    "2010-05-01": "Flash crash and first Greek bailout",
    "2011-08-01": "US downgrade and euro crisis",
    "2013-06-01": "Taper tantrum",
    "2015-08-01": "China devaluation shock",
    "2016-06-01": "Brexit vote",
    "2018-12-01": "Fed tightening sell-off",
    "2020-03-01": "COVID crash",
    "2022-06-01": "Inflation peaks, rates surge",
    "2023-03-01": "US regional bank failures",
    "2025-04-01": "US tariff shock",
}


def _foot(ctx):
    st.html(ui.footer(f"{ctx.app['name']} · TREND-FILTERED 80/20 · 2270 FINANCIAL MODELING · NOVA SBE",
                      "FOR EDUCATION ONLY · PAST PERFORMANCE DOES NOT PREDICT FUTURE RETURNS · NOT INVESTMENT ADVICE"))


def _alerts(ctx):
    if ctx.app["stand_ins"]:
        st.html(ui.alert("PREVIEW MODE",
                         "The trend signal and the performance measures use stand-in code until the group's final "
                         "functions are added, so the strategy's numbers can still change. The data, the backtest "
                         "engine and the benchmarks are final."))
    if ctx.source != "live":
        st.html(ui.alert("BACKUP DATA",
                         "The live download from Yahoo Finance or FRED failed, so the app is using the notebook's saved "
                         f"data (same dates, Dec 2004 to Dec 2025). Reason: {ctx.source}.", red=True))


def _growth(ctx):
    return pd.DataFrame({n: core.growth_of_one(r) for n, r in ctx.series.items()})


def _held(ctx, month):
    w = ctx.w_strat.loc[month]
    return pd.concat([w, pd.Series({"T-bills": 1 - w.sum()})])


# ===========================================================================
# 1. COMMAND
# ===========================================================================
def command(ctx):
    m, lead = ctx.metrics, ctx.lead
    left, right = st.columns([1.25, 1], gap="large", vertical_alignment="center")
    with left:
        st.html(ui.hero(
            "Trend-following defence system · Nova SBE 2270",
            ctx.app["name"],
            "A global portfolio of five ETFs (<b>SPY 50%</b>, <b>EFA 20%</b>, <b>EEM 10%</b>, <b>IEF 10%</b>, "
            "<b>GLD 10%</b>) that pulls an ETF's weight into <b>US T-bills</b> when its price trend turns negative. "
            "Same data, same rules and same numbers as our prospectus, rebuilt as a mission console. "
            f"Monthly data, {ctx.period}.",
            ["5 ETFs", "Monthly rebalancing", "Signals use t−1 data only", f"{ctx.cost_bps} bps costs"],
        ))
        _alerts(ctx)
    with right:
        last_m = ctx.window_end
        held = _held(ctx, last_m)
        markers = []
        for t in list(core.TICKERS) + ["T-bills"]:
            info = lab.ETF_INFO[t]
            base = float(core.BASE_WEIGHTS.get(t, 0.0))
            markers.append({"ticker": t, "lat": info["lat"], "lon": info["lon"], "side": info["side"], "color": ui.ETF_COLORS[t],
                            "weight": float(held[t]), "moved": max(0.0, base - float(held[t])) if t != "T-bills" else 0.0})
        st.iframe(ui.globe_html(markers, f"GLOBAL EXPOSURE · <b>{last_m:%b %Y}</b>", 440), height=440)

    # ---- KPI holo cards
    ref = m["Static 80/20"]
    s = m[lead]
    show = ctx.layer != "static"

    def best_fill(row, higher=True):
        v = m.loc[row]
        if higher:
            return float(s[row] / v.max()) if v.max() > 0 else 0.5
        return float(v.abs().min() / abs(s[row])) if s[row] != 0 else 1.0

    def delta(row, unit="pp", inverse=False, d=1):
        if not show:
            return None, "flat"
        diff = s[row] - ref[row]
        good = (diff < 0) if inverse else (diff > 0)
        txt = f"{diff * 100:+.{d}f} pp vs 80/20" if unit == "pp" else f"{diff:+.2f} vs 80/20"
        return ("▲ " if diff > 0 else "▼ ") + txt, ("good" if good else "bad") if abs(diff) > 1e-9 else "flat"

    d1, t1 = delta("Annualized return")
    d2, t2 = delta("Volatility", inverse=True)
    d3, t3 = delta("Sharpe ratio", unit="x")
    d4, t4 = delta("Max drawdown")
    st.html(ui.kpi_cards([
        dict(label="Annualized return", value_html=ui.counter(s["Annualized return"] * 100, "%", 1), delta=d1, tone=t1,
             color=ui.CYAN, fill=best_fill("Annualized return")),
        dict(label="Volatility", value_html=ui.counter(s["Volatility"] * 100, "%", 1), delta=d2, tone=t2,
             color=ui.VIOLET, fill=best_fill("Volatility", higher=False)),
        dict(label="Sharpe ratio", value_html=ui.counter(s["Sharpe ratio"], "", 2), delta=d3, tone=t3,
             color=ui.POS, fill=best_fill("Sharpe ratio")),
        dict(label="Max drawdown", value_html=ui.counter(s["Max drawdown"] * 100, "%", 1), delta=d4, tone=t4,
             color=ui.NEG, fill=best_fill("Max drawdown", higher=False)),
    ]))
    g_end = (1 + ctx.series[lead]).prod()
    st.html(ui.kpi_cards([
        dict(label="1 became", value_html=ui.counter(g_end, "×", 2), color=ui.CYAN),
        dict(label=f"Alpha vs {ctx.bench_label}", value_html=ui.counter(s["Alpha (annualized)"] * 100, "%", 2), color=ui.PINK),
        dict(label=f"Beta vs {ctx.bench_label}", value_html=ui.counter(s["Beta"], "", 2), color=ui.ORANGE),
        dict(label="Information ratio", value_html=ui.counter(s["Information ratio"], "", 2) if not pd.isna(s["Information ratio"]) else "–", color="#5b8cff"),
        dict(label="Annual turnover", value_html=ui.counter(s["Annual turnover"] * 100, "%", 0), color="#2dd4bf"),
        dict(label="Avg. in T-bills", value_html=ui.counter(s["Average share in T-bills"] * 100, "%", 0), color="#8a9bc4"),
    ], six=True))

    # ---- growth of 1
    st.html(ui.section(1, f"Growth of 1 invested · {ctx.period}"))
    c1, c2 = st.columns([1, 0.18])
    with c2:
        log = st.toggle("Log scale", value=False, key="log_growth")
    growth = _growth(ctx)
    marks = ui._crisis_marks(lab.CRISES, growth.index[0], growth.index[-1])
    with st.container(key="panel_growth"):
        st.echarts_chart(ui.line_chart(growth.round(4), ui.SERIES_COLORS, fmt="%.2f", log=log, y_name="Value of 1",
                                       crises=marks), height=440, theme=None, key="growth_chart")
    st.html(ui.note("Shaded bands mark market crises (our own date choices, see Risk Radar). Drag the bar below the "
                    "chart or scroll inside it to zoom."))

    # ---- briefing + full table
    st.html(ui.section(2, "Mission briefing and performance measures"))
    b1, b2 = st.columns([1, 1.25], gap="large")
    with b1:
        lines = lab.briefing(ctx)
        st.html(ui.terminal(lines))
    with b2:
        rows = {
            "Annualized return": lambda x: ui.pct(x),
            "Volatility": lambda x: ui.pct(x),
            "Sharpe ratio": lambda x: ui.num(x),
            "Alpha (annualized)": lambda x: ui.pct(x, 2),
            "Beta": lambda x: ui.num(x),
            "Information ratio": lambda x: ui.num(x),
            "Max drawdown": lambda x: ui.pct(x),
            "Annual turnover": lambda x: ui.pct(x, 0),
            "Average share in T-bills": lambda x: ui.pct(x, 0),
        }
        best = {"Annualized return": "max", "Volatility": "min", "Sharpe ratio": "max", "Alpha (annualized)": "max",
                "Max drawdown": "max", "Information ratio": "max"}
        st.html(ui.holo_table(ctx.metrics, rows, best, ui.SERIES_COLORS))
    st.html(ui.note(
        f"Strategy and static 80/20 are net of {ctx.cost_bps} bps per 100% turnover; SPY is buy-and-hold with no costs. "
        f"Alpha, beta and information ratio are measured against <b>{ctx.bench_label}</b>. Annualized return = monthly "
        "mean × 12; volatility = monthly standard deviation × √12; Sharpe ratio uses the 3-month T-bill rate; beta is "
        "not annualized. ◆ marks the best value in each row."))
    _foot(ctx)


# ===========================================================================
# 2. TIME MACHINE
# ===========================================================================
@st.cache_data(show_spinner="Compiling 240 months of history...")
def _replay(growth, weights, scores, events):
    return ui.replay_fig(growth, weights, scores, events)


def replay(ctx):
    st.html(ui.page_head("Time machine · month by month", "Replay the last 20 years",
                         "Press <b>PLAY</b> to watch the strategy live through every month of the window: the value "
                         "of 1 invested, what the portfolio holds and each ETF's trend score. Yellow flags mark famous "
                         "market events. Drag the slider to jump to any month."))
    growth = _growth(ctx)
    months = ctx.w_strat.loc[ctx.window].index
    w = ctx.w_strat.loc[ctx.window]
    weights = pd.concat([w, (1 - w.sum(axis=1)).rename("T-bills")], axis=1) * 100
    scores = (w / core.BASE_WEIGHTS).clip(0, 1)
    events = {}
    for d, txt in EVENTS.items():
        t = pd.Timestamp(d)
        for k in range(4):              # keep the flag on screen for four months
            tk = t + pd.DateOffset(months=k)
            if tk in months:
                events.setdefault(tk, txt)
    with st.container(key="panel_replay"):
        fig = _replay(growth.round(4), weights.round(2), scores.round(3), events)
        st.plotly_chart(fig, theme=None, config={**PLOTLY_CONFIG, "displayModeBar": False}, key="replay_chart")

    st.html(ui.section(1, "Key moments: what the strategy did", app_only=True))
    cards = []
    for d, txt in EVENTS.items():
        t = pd.Timestamp(d)
        if t not in months:
            continue
        held = _held(ctx, t)
        rows = []
        for n, r in ctx.series.items():
            v = float(r.loc[t])
            rows.append((ui.SHORT[n], v, ui.SERIES_COLORS[n], ui.pct(v)))
        foot = f"T-BILLS {held['T-bills']:.0%} · " + " ".join(
            f"{e} {held[e] / core.BASE_WEIGHTS[e]:.0%}" for e in core.TICKERS)
        cards.append(ui.mini_card(f"{t:%b %Y} · return that month", txt, rows, foot=foot))
    if cards:
        st.html(f'<div class="sx-grid">{"".join(cards)}</div>')
    st.html(ui.note("The foot of each card shows the share in T-bills and each ETF's trend score that month "
                    "(100% = full base weight)."))
    _foot(ctx)


# ===========================================================================
# 3. TREND SCANNER
# ===========================================================================
def scanner(ctx):
    st.html(ui.page_head("Trend scanner · signal intelligence", "Read the signals",
                         "Every month each ETF gets a trend score: the share of the look-back horizons over which its "
                         "price went up, measured at the end of the <b>previous</b> month (no look-ahead). It keeps that "
                         "share of its base weight; the rest is parked in T-bills."))
    months = list(ctx.w_strat.loc[ctx.window].index)
    t = st.select_slider("Scan month (weights held during this month)", options=months, value=months[-1],
                         format_func=lambda d: d.strftime("%b %Y"), key="scan_month")
    hs = list(ctx.horizons) if ctx.layer != "static" else list(lab.HORIZONS)
    trail = pd.DataFrame({h: ctx.prices.pct_change(h).shift(1).loc[t] for h in hs})   # data up to the end of t-1
    held = _held(ctx, t)

    c1, c2, c3 = st.columns([1.5, 0.9, 1], gap="medium")
    with c1:
        with st.container(key="panel_matrix"):
            st.html(f'<div class="sx-section" style="margin-top:0"><span class="n">◉</span>'
                    f'<span>Signal matrix · {t:%b %Y}</span></div>')
            st.html(ui.signal_matrix(trail, ctx.w_strat.loc[t], core.BASE_WEIGHTS))
            st.html(ui.note("Cells: trailing return over each horizon up to the end of the previous month. "
                            "Score = share of the horizons that are up. Held = base weight × score."
                            + (" Trend filter is off, so the score is not used." if ctx.layer == "static" else "")))
    with c2:
        with st.container(key="panel_gauge"):
            st.echarts_chart(ui.gauge((1 - held["T-bills"]) * 100, "INVESTED IN ETFs"), height=250, theme=None,
                             key="gauge_inv")
            st.html(f'<div class="sx-note" style="text-align:center;margin-top:-10px">'
                    f'<b>{held["T-bills"]:.0%}</b> parked in T-bills</div>')
    with c3:
        with st.container(key="panel_radar"):
            score_now = (ctx.w_strat.loc[t] / core.BASE_WEIGHTS).clip(0, 1)
            score_avg = (ctx.w_strat.loc[ctx.window] / core.BASE_WEIGHTS).clip(0, 1).mean()
            st.echarts_chart(ui.radar(list(core.TICKERS), [("Score this month", score_now.values, ui.CYAN),
                                                            ("Average over the window", score_avg.values, ui.VIOLET)]),
                             height=280, theme=None, key="radar")

    st.html(ui.section(1, "Trend score of every ETF, every month"))
    w = ctx.w_strat.loc[ctx.window]
    sc = (w / core.BASE_WEIGHTS).clip(0, 1)
    xl = [d.strftime("%Y-%m") for d in sc.index]
    data = [[i, j, round(float(sc.iloc[i, j]), 2)] for i in range(len(sc)) for j in range(sc.shape[1])]
    with st.container(key="panel_heat"):
        st.echarts_chart(ui.heatmap(xl, list(core.TICKERS), data, 0, 1, [ui.NEG, "#5a1a6e", ui.WARN, "#1fb3c9", ui.CYAN],
                                    piece_text=["100% held", "0% · all in T-bills"], cell_gap=0.5),
                         height=290, theme=None, key="score_heat")

    st.html(ui.section(2, "Allocation stream: where the money sat"))
    stream = (pd.concat([w, (1 - w.sum(axis=1)).rename("T-bills")], axis=1) * 100).round(2)
    with st.container(key="panel_stream"):
        st.echarts_chart(ui.stacked_area(stream, ui.ETF_COLORS), height=380, theme=None, key="stream")
    st.html(ui.note("Grey band at the top = money moved into T-bills by the trend rule. In 2008 and 2022 it swells; "
                    "in calm bull markets it almost disappears."))
    _foot(ctx)


# ===========================================================================
# 4. STRATEGY LAB
# ===========================================================================
@st.cache_data(show_spinner="Running 75 backtests through the notebook's engine...")
def _sweep(prices, returns, rf, start, end, bench):
    return lab.sweep(prices, returns, rf, start, end, bench)


@st.cache_data(show_spinner="Running the backtests at your cost level...")
def _sweep_one(prices, returns, rf, start, end, bench, bps):
    return lab.sweep(prices, returns, rf, start, end, bench, costs=(bps,))


@st.cache_data(show_spinner="Mapping the robustness terrain...")
def _terrain(w_strat, w_static, returns, rf, end):
    return lab.terrain(w_strat, w_static, returns, rf, end)


@st.cache_data
def _cost_curve(w_strat, w_static, returns, rf, start, end):
    return lab.cost_curve(w_strat, w_static, returns, rf, slice(start, end))


def lab_page(ctx):
    st.html(ui.page_head("Strategy lab · parameter space", "Explore every version of the rule",
                         "We re-ran the backtest for <b>all 15 combinations</b> of the four look-back horizons and for "
                         "several cost levels, through the same engine as the notebook. Find where your choice sits, "
                         "and how robust it is."))
    end = ctx.window_end
    one = _sweep_one(ctx.prices, ctx.returns, ctx.rf, ctx.start, end, ctx.bench_label, ctx.cost_bps)
    combos = one[one["portfolio"] == "Trend strategy"].reset_index(drop=True)
    benches = one[one["portfolio"] != "Trend strategy"].to_dict("records")
    cur = lab.combo_label(ctx.horizons) if ctx.layer != "static" else ""

    grid = _sweep(ctx.prices, ctx.returns, ctx.rf, ctx.start, end, ctx.bench_label)
    g = grid[grid["portfolio"] == "Trend strategy"]
    st.html(ui.section(1, f"Strategy universe · {ctx.period}", app_only=True))
    with st.container(key="panel_universe"):
        st.plotly_chart(ui.universe_3d(g, combos, cur), theme=None, config=PLOTLY_CONFIG, key="universe")
    best = combos.loc[combos["Sharpe ratio"].idxmax()]
    bt = {b["portfolio"]: b for b in benches}
    st.html(ui.note(
        "Each <b>strand</b> is one combination of horizons, traced from 0 to 100 bps of costs: as trading gets more "
        f"expensive it sinks. The <b>spheres</b> sit at your cost level ({ctx.cost_bps} bps); bigger = more horizons, "
        "colour = Sharpe ratio. Drag to rotate, scroll to zoom. "
        f"Highest Sharpe at your cost: <b>{best['horizons']}</b> ({best['Sharpe ratio']:.2f}). Picking the best one "
        "after looking is hindsight, so the prospectus keeps the rule chosen in advance (all four horizons). "
        f"For scale: the static 80/20 sits at {ui.pct(bt['Static 80/20']['Volatility'])} volatility and "
        f"{ui.pct(bt['Static 80/20']['Max drawdown'])} max drawdown, SPY at {ui.pct(bt['SPY']['Volatility'])} and "
        f"{ui.pct(bt['SPY']['Max drawdown'])}, far outside this box."))

    st.html(ui.section(2, "Sharpe ratio by horizons and cost", app_only=True))
    combos_order = [lab.combo_label(h) for h in lab.all_combos()]
    piv = g.pivot(index="horizons", columns="cost_bps", values="Sharpe ratio").loc[combos_order]
    st80 = grid[grid["portfolio"] == "Static 80/20"].set_index("cost_bps")["Sharpe ratio"]
    rows = combos_order + ["Static 80/20"]
    piv.loc["Static 80/20"] = st80
    xl = [f"{c} bps" for c in piv.columns]
    data = [[j, i, round(float(piv.iloc[i, j]), 2)] for i in range(len(rows)) for j in range(len(piv.columns))]
    vmin, vmax = float(piv.min().min()), float(piv.max().max())
    with st.container(key="panel_sweep"):
        st.echarts_chart(ui.heatmap(xl, rows, data, vmin, vmax, [ui.NEG, "#5a1a6e", "#2f7bff", ui.CYAN], label=True,
                                    piece_text=["higher Sharpe", "lower"], cell_gap=2),
                         height=560, theme=None, key="sweep_heat")

    st.html(ui.section(3, "Robustness terrain: does the edge survive?", app_only=True))
    w_s = ctx.w_strat if ctx.layer != "static" else core.make_weights(ctx.prices)
    if ctx.layer == "static":
        st.html(ui.note("Trend filter is off, so the terrain shows the full strategy (all four horizons)."))
    tdf = _terrain(w_s, ctx.w_static, ctx.returns, ctx.rf, end)
    with st.container(key="panel_terrain"):
        st.plotly_chart(ui.terrain_3d(tdf, ctx.start.year, ctx.cost_bps), theme=None, config=PLOTLY_CONFIG, key="terrain")
    share = float((tdf.to_numpy() > 0).mean())
    st.html(ui.note(
        "Height = Sharpe ratio of the strategy minus Sharpe of the static 80/20, for every start year of the window "
        "(it always ends in Dec 2025) and every cost from 0 to 100 bps. Above the glass plane the strategy wins. "
        f"It wins in <b>{share:.0%}</b> of the {tdf.size} combinations."))

    st.html(ui.section(4, "Cost stress: how expensive can trading get?", app_only=True))
    cc = _cost_curve(w_s, ctx.w_static, ctx.returns, ctx.rf, ctx.start, end)
    diff = cc["sr_strat"] - cc["sr_static"]
    be = None
    if (diff > 0).iloc[0] and (diff < 0).any():
        i = int(np.argmax((diff < 0).to_numpy()))
        x0, x1, y0, y1 = cc["cost_bps"].iloc[i - 1], cc["cost_bps"].iloc[i], diff.iloc[i - 1], diff.iloc[i]
        be = x0 + (0 - y0) * (x1 - x0) / (y1 - y0)
    k1, k2 = st.columns(2, gap="large")
    with k1, st.container(key="panel_cost1"):
        st.echarts_chart(ui.xy_lines(cc["cost_bps"], {"Trend strategy": cc["sr_strat"], "Static 80/20": cc["sr_static"]},
                                     ui.SERIES_COLORS, x_name="Cost (bps per 100% turnover)", y_name="Sharpe ratio",
                                     fmt="%.2f", mark_x=(be, f"break-even {be:.0f} bps") if be else None),
                         height=330, theme=None, key="cost_sr")
    with k2, st.container(key="panel_cost2"):
        st.echarts_chart(ui.xy_lines(cc["cost_bps"], {"Trend strategy": cc["ret_strat"] * 100,
                                                      "Static 80/20": cc["ret_static"] * 100},
                                     ui.SERIES_COLORS, x_name="Cost (bps per 100% turnover)",
                                     y_name="Annualized net return", fmt="%.2f%%", y_suffix="%"),
                         height=330, theme=None, key="cost_ret")
    st.html(ui.note(
        ("Break-even: the strategy keeps a higher Sharpe ratio than the static 80/20 up to about "
         f"<b>{be:.0f} bps</b> per 100% turnover." if be else
         "Over 0 to 200 bps the Sharpe ranking of the two portfolios does not flip.")
        + " The notebook's own cost table (person 6) is the reference for the prospectus."))
    _foot(ctx)


# ===========================================================================
# 5. FUTURE SIM
# ===========================================================================
@st.cache_data(show_spinner="Simulating thousands of possible futures...")
def _mc(hist, years, n_sims, initial, monthly, method):
    paths, invested = lab.monte_carlo(hist, years, n_sims, initial, monthly, method)
    out = {}
    for k, w in paths.items():
        out[k] = {
            "pct": {p: np.percentile(w, q, axis=0) for p, q in (("p5", 5), ("p25", 25), ("p50", 50), ("p75", 75), ("p95", 95))},
            "final": w[:, -1],
            "mdd": lab.path_max_drawdown(w),
        }
    return out, invested


def future(ctx):
    st.html(ui.page_head("Future simulator · Monte Carlo", "Simulate thousands of futures",
                         "Like Lecture 5: instead of one forecast, draw many possible futures and look at the spread. "
                         "Each path is built from the portfolios' <b>own historical months</b> in the window "
                         "(or from a normal distribution with the same mean and volatility)."))
    with st.container(key="panel_mc_controls"):
        a, b, c = st.columns([1.3, 1, 1], gap="large")
        years = a.slider("Years ahead", 1, 30, 10, key="mc_years")
        initial = b.number_input("Start with (€)", 0, 10_000_000, 10_000, step=1_000, key="mc_init")
        monthly = c.number_input("Add every month (€)", 0, 100_000, 0, step=100, key="mc_monthly")
        d, e = st.columns([1, 1.35], gap="large")
        n_sims = d.segmented_control("Simulated paths", [1_000, 5_000, 10_000], default=5_000, required=True,
                                     key="mc_n", format_func=lambda n: f"{n:,}", width="stretch")
        method_lbl = e.segmented_control("Model", ["Block bootstrap", "Normal (Lecture 5)"], default="Block bootstrap",
                                         required=True, key="mc_method", width="stretch")
    method = "normal" if method_lbl.startswith("Normal") else "bootstrap"
    if initial == 0 and monthly == 0:
        st.html(ui.alert("NO CAPITAL", "Add a starting amount or a monthly contribution to simulate.", red=True))
        return
    hist = pd.DataFrame(ctx.series)
    res, invested = _mc(hist, years, n_sims, float(initial), float(monthly), method)
    lead = ctx.lead
    names = list(hist.columns)
    fin = res[lead]["final"]
    total_in = float(invested[-1])
    p_loss = float((fin < total_in).mean())
    beat = float((res[lead]["final"] > res["Static 80/20"]["final"]).mean()) if lead != "Static 80/20" else None

    st.html(ui.kpi_cards([
        dict(label=f"Median outcome · {ui.SHORT[lead]}", value_html=ui.counter(float(np.median(fin)) / 1000, "k", 1, prefix="€"),
             delta=f"invested €{total_in / 1000:,.1f}k", tone="flat", color=ui.CYAN),
        dict(label="Bad case · 5th percentile", value_html=ui.counter(float(np.percentile(fin, 5)) / 1000, "k", 1, prefix="€"),
             delta="1 in 20 paths end below", tone="flat", color=ui.NEG),
        dict(label="Chance to end below invested", value_html=ui.counter(p_loss * 100, "%", 1),
             delta=f"{years} years, {n_sims:,} paths", tone="flat", color=ui.WARN, fill=p_loss),
        dict(label="Chance to beat the 80/20" if beat is not None else "Median worst fall",
             value_html=ui.counter(beat * 100, "%", 1) if beat is not None
             else ui.counter(float(np.median(res[lead]["mdd"])) * 100, "%", 1),
             delta="same simulated months for both" if beat is not None else "along the path", tone="flat",
             color=ui.POS, fill=beat if beat is not None else None),
    ]))

    st.html(ui.section(1, f"Fan of outcomes · {lead}", app_only=True))
    T = int(years * 12)
    x = np.arange(T + 1) / 12
    step = max(1, T // 240)
    sel = np.r_[np.arange(0, T + 1, step), T] if T % step else np.arange(0, T + 1, step)
    bands = {k: res[lead]["pct"][k][sel] for k in ("p5", "p25", "p75", "p95")}
    meds = {n: (res[n]["pct"]["p50"][sel], ui.SERIES_COLORS[n]) for n in [lead] + [n for n in names if n != lead]}
    with st.container(key="panel_fan"):
        st.echarts_chart(ui.fan_chart(x[sel], bands, meds, invested[sel]), height=430, theme=None, key="fan")

    st.html(ui.section(2, "Where the paths end", app_only=True))
    allf = np.concatenate([res[n]["final"] for n in names])
    hi = float(np.percentile(allf, 99))
    lo = float(np.percentile(allf, 0.5))
    edges = np.linspace(lo, hi, 41)
    counts = {n: np.histogram(res[n]["final"], bins=edges)[0] for n in names}   # the top 1% of paths is left out
    h1, h2 = st.columns([1.25, 1], gap="large")
    with h1, st.container(key="panel_hist"):
        st.echarts_chart(ui.histogram(edges, counts, ui.SERIES_COLORS), height=360, theme=None, key="hist")
    with h2:
        tab = pd.DataFrame({n: {
            "Median final wealth": float(np.median(res[n]["final"])),
            "5th percentile": float(np.percentile(res[n]["final"], 5)),
            "95th percentile": float(np.percentile(res[n]["final"], 95)),
            "Chance to end below invested": float((res[n]["final"] < total_in).mean()),
            "Median worst fall": float(np.median(res[n]["mdd"])),
        } for n in names})
        eur = lambda v: f"€{v:,.0f}"
        st.html(ui.holo_table(tab, {"Median final wealth": eur, "5th percentile": eur, "95th percentile": eur,
                                    "Chance to end below invested": lambda v: ui.pct(v, 1),
                                    "Median worst fall": lambda v: ui.pct(v, 1)},
                              {"Median final wealth": "max", "5th percentile": "max",
                               "Chance to end below invested": "min", "Median worst fall": "max"}, ui.SERIES_COLORS))
    st.html(ui.note(
        ("<b>Block bootstrap</b>: each path strings together random 12-month blocks of the window's real months, "
         "the same months for all three portfolios, so crashes, calm years and the link between the portfolios are kept. "
         if method == "bootstrap" else
         "<b>Normal (Lecture 5)</b>: monthly returns drawn from a multivariate normal with the window's mean and "
         "covariance, so the link between the portfolios is kept but fat tails are not. ")
        + f"The histogram leaves out the top 1% of paths so the rest stays readable. Seed 2270, so the same inputs always give the same picture. As Lecture 5 says, error shrinks like 1/√M with "
          "more paths, but no number of paths fixes a wrong model: this assumes the future looks like "
          f"{ctx.period}. Illustration only, not a forecast and not part of the prospectus."))
    _foot(ctx)


# ===========================================================================
# 6. RISK RADAR
# ===========================================================================
def risk(ctx):
    st.html(ui.page_head("Risk radar · stress and telemetry", "How the portfolios fall and recover",
                         "Drawdowns, crisis stress tests, rolling risk telemetry and every monthly return, for the "
                         "strategy and both benchmarks."))
    st.html(ui.section(1, "Underwater chart: fall from the previous peak"))
    dd = pd.DataFrame({n: core.drawdown_path(r) for n, r in ctx.series.items()}) * 100
    marks = ui._crisis_marks(lab.CRISES, dd.index[0], dd.index[-1])
    with st.container(key="panel_dd"):
        st.echarts_chart(ui.line_chart(dd.round(2), ui.SERIES_COLORS, fmt="%.1f%%", y_suffix="%", crises=marks,
                                       area_first=True, y_name="Drawdown", area_origin="auto", y_max=0),
                         height=380, theme=None, key="dd")
    worst = {n: ctx.metrics.loc["Max drawdown", n] for n in ctx.series}
    st.html(ui.note("Worst fall: " + " · ".join(f"<b>{n}</b> {ui.pct(v)}" for n, v in worst.items())))

    st.html(ui.section(2, "Crisis stress test", app_only=True))
    cash = ctx.bt_strat["cash_w"] if ctx.layer != "static" else None
    rows = lab.crisis_table(ctx.series, cash, ctx.series[ctx.lead].index)
    if rows:
        scale = max(abs(r[n]) for r in rows for n in ctx.series)
        cards = []
        for r in rows:
            items = [(ui.SHORT[n], r[n], ui.SERIES_COLORS[n], ui.pct(r[n])) for n in ctx.series]
            foot = f"{r['start']:%b %Y} → {r['end']:%b %Y} · {r['months']} months"
            if r["cash"] is not None:
                foot += f"<br>AVG IN T-BILLS {r['cash']:.0%}"
            cards.append(ui.mini_card(r["short"], r["name"], items, foot=foot, scale=scale))
        st.html(f'<div class="sx-grid">{"".join(cards)}</div>')
        st.html(ui.note("Total return over each crisis window (our own choice of months). The trend rule needs a "
                        "month or two to react, so sudden crashes like COVID hurt more than slow bear markets "
                        "like 2008 or 2022."))
    else:
        st.html(ui.note("No crisis window falls fully inside the chosen evaluation window."))

    st.html(ui.section(3, "Rolling 36-month telemetry", app_only=True))
    stat = st.segmented_control("Measure", ["Sharpe ratio", "Volatility", "Beta to SPY"], default="Sharpe ratio",
                                required=True, key="roll_stat")
    roll = lab.rolling_stats(ctx.series, ctx.rf, ctx.returns["SPY"])
    col = {"Sharpe ratio": "sharpe", "Volatility": "vol", "Beta to SPY": "beta"}[stat]
    rd = pd.DataFrame({n: roll[n][col] for n in ctx.series}).dropna()
    if stat == "Volatility":
        rd = rd * 100
    if len(rd):
        with st.container(key="panel_roll"):
            st.echarts_chart(ui.line_chart(rd.round(3), ui.SERIES_COLORS, fmt="%.2f" + ("%%" if stat == "Volatility" else ""),
                                           y_suffix="%" if stat == "Volatility" else "", area_first=False,
                                           y_name=stat), height=340, theme=None, key="roll")
        st.html(ui.note("Each point uses the 36 months up to that date, so the line starts three years into the window."))
    else:
        st.html(ui.note("The window is too short for a 36-month rolling measure."))

    st.html(ui.section(4, "Every monthly return"))
    who = st.segmented_control("Portfolio", list(ctx.series), default=ctx.lead, required=True, key="cal_who")
    cal = lab.calendar(ctx.series[who]) * 100
    xl = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "YEAR"]
    yl = [str(y) for y in cal.index]
    data = []
    for i, y in enumerate(cal.index):
        for j, c in enumerate(list(range(1, 13)) + ["Year"]):
            v = cal.loc[y, c] if c in cal.columns else np.nan
            if not pd.isna(v):
                data.append([j, i, round(float(v), 1)])
    with st.container(key="panel_cal"):
        st.echarts_chart(ui.heatmap(xl, yl, data, -8, 8, [ui.NEG, "#3a1030", "#0d1430", "#0b4a5a", ui.CYAN], label=True,
                                    fmt="%.1f%%", piece_text=["+8% or more", "−8% or less"], cell_gap=2),
                         height=max(320, 26 * len(yl) + 90), theme=None, key="calendar")
    st.html(ui.note("Monthly net returns in %, and the full-year return in the last column (colours capped at ±8%)."))
    _foot(ctx)


# ===========================================================================
# 7. SYSTEM
# ===========================================================================
def system(ctx):
    st.html(ui.page_head("System · method, data and diagnostics", "Under the hood",
                         "Where the data comes from, the exact rule, the checks that run on every change, and links."))
    a, b = st.columns([1, 1], gap="large")
    with a:
        st.html(ui.section(1, "Diagnostics · run on every change"))
        w, bt = ctx.w_strat, ctx.bt_strat
        checks = [
            (ctx.app["engine_ok"], "Backtest engine passes the notebook's hand-calculated examples"),
            (bool(np.allclose(w.sum(axis=1) + bt["cash_w"], 1)), "Weights plus T-bills add up to 100% every month"),
            (bool((w <= core.BASE_WEIGHTS + 1e-12).all().all()), "No ETF ever holds more than its base weight"),
            (len(ctx.bt_index) == 240, "Backtest covers exactly 240 months (Jan 2006 to Dec 2025)"),
            (True, "Data checks of the notebook passed (shape, dates, no missing values)"),
        ]
        st.html("".join(ui.check_row(ok, txt) for ok, txt in checks))
        st.html(ui.note(f"Data source for this session: <b>{ctx.source}</b>."))

        st.html(ui.section(2, "Instruments"))
        inst = "".join(
            f'<tr><td style="color:{ui.ETF_COLORS[t]};font-family:Orbitron,sans-serif;white-space:nowrap">{t}</td>'
            f'<td style="text-align:left;font-family:var(--sans);color:#cfdcf5">{lab.ETF_INFO[t]["name"]}</td>'
            f'<td style="text-align:left;font-family:var(--sans);color:#a9b8da">{lab.ETF_INFO[t]["what"]}</td>'
            f'<td>{core.BASE_WEIGHTS.get(t, 0):.0%}</td></tr>'
            for t in list(core.TICKERS) + ["T-bills"])
        st.html(f'<table class="sx-table"><thead><tr><th>Ticker</th><th style="text-align:left">Tracks</th>'
                f'<th style="text-align:left">Exposure</th><th>Base</th></tr></thead><tbody>{inst}</tbody></table>')

    with b:
        st.html(ui.section(3, "Method"))
        st.markdown(
            """
**Data.** Monthly prices of SPY, EFA, EEM, IEF and GLD from Yahoo Finance (via `yfinance`), adjusted for
dividends and splits, and the 3-month US T-bill rate (TB3MS) from FRED. Sample Dec 2004 to Dec 2025;
2005 is used only to start the 12-month signal, so results run from Jan 2006.

**Rule.** Each month every ETF gets a trend score: the share of the chosen look-back horizons over which its
return was positive. It keeps that share of its base weight; the rest is held in T-bills. The score uses
prices up to the end of the previous month only (no look-ahead).

**Costs.** Trading costs are charged on turnover (the sum of absolute weight changes after prices drift), at
the rate set in the control deck, for both the strategy and the static 80/20. Moving into or out of T-bills is free.

**Same numbers as the notebook.** Every calculation comes from `core.py`, an exact copy of the original app's
`core.py`, which copies the functions of the group's notebook. With the default settings this app shows the same
numbers as the original app and the notebook's main table. Screens marked **APP ONLY** (Strategy Lab, Future Sim,
crisis tests, rolling telemetry) are extra explorations built on the same engine; they are not part of the prospectus.
"""
        )
        st.html(ui.section(4, "Links"))
        links = []
        if ctx.app["url"]:
            links.append(f'<a href="{ctx.app["url"]}" target="_blank">this app</a>')
        if ctx.app["repo"]:
            links.append(f'<a href="{ctx.app["repo"]}" target="_blank">source code of this app</a>')
        links.append(f'<a href="{ctx.app["original_url"]}" target="_blank">original app</a>')
        links.append(f'<a href="{ctx.app["original_repo"]}" target="_blank">source code of the original app</a>')
        grp = f" · Group: <b>{ctx.app['group']}</b>" if ctx.app["group"] else ""
        st.html(f'<div class="sx-note sx-links">{" · ".join(links)}{grp}</div>')

        st.html(ui.section(5, "Export"))
        out = pd.DataFrame({
            "strategy_gross": ctx.bt_strat["gross"], "strategy_net": ctx.bt_strat["net"],
            "strategy_tbills_share": ctx.bt_strat["cash_w"], "strategy_turnover": ctx.bt_strat["turnover"],
            "static_8020_net": ctx.bt_static["net"], "spy": ctx.returns["SPY"].loc[ctx.bt_index], "rf": ctx.rf.loc[ctx.bt_index],
        }).loc[ctx.window]
        out = pd.concat([out, ctx.w_strat.loc[ctx.window].add_prefix("w_")], axis=1)
        st.download_button("⇣  Download the monthly results (CSV)", out.to_csv().encode(), "sentinel_monthly_results.csv",
                           "text/csv", width="stretch")
        st.html(ui.note("Monthly returns, T-bill share, turnover and weights for your current settings."))

        st.html(ui.section(6, "Use of AI"))
        st.html(ui.note("Built with AI coding assistance (Claude). We checked the output by comparing the default "
                        "results with the notebook and the original app, and by running the notebook's own engine "
                        "tests inside the app (see Diagnostics)."))
    _foot(ctx)
