"""SENTINEL: the futuristic version of our Streamlit app (2270 Financial Modeling).

Same data, same rules and same calculations as the original app and the group's
notebook: everything goes through core.py, which is an exact copy of the
original app's core.py. This file reads the user's choices and computes the
shared results; views.py draws the pages; ui.py holds the design; lab.py holds
the extra "app only" analyses (they never change the prospectus numbers).

Run locally with:  streamlit run app.py
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import core
import ui
import views

# ---------------------------------------------------------------------------
# Settings to fill in before submission
# ---------------------------------------------------------------------------
APP_NAME = "SENTINEL"
REPO_URL = ""       # the new GitHub repo of this version, e.g. "https://github.com/80097-nova/fm-trend-sentinel"
APP_URL = ""        # the new Streamlit link of this version, once deployed
ORIGINAL_APP_URL = "https://fm-trend-strategy.streamlit.app/"
ORIGINAL_REPO_URL = "https://github.com/80097-nova/fm-trend-strategy"
GROUP_NAME = ""     # the group's Moodle name; shown on the System page once filled in
STAND_INS = True    # set to False once persons 4 and 5's functions replace the stand-ins in core.py

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(page_title=f"{APP_NAME} · Trend-filtered 80/20", page_icon="🛰️", layout="wide",
                   initial_sidebar_state="auto")
st.markdown(f"<style>{ui.css().read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Data: live download, cached for a day, with the notebook's export as backup
# (identical to the original app)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=24 * 3600, show_spinner="Linking to Yahoo Finance and FRED...")
def get_data():
    try:
        prices, rf_all = core.download_data()
        returns, rf = core.prepare(prices, rf_all)
        source = "live"
    except Exception as err:  # Yahoo or FRED unavailable, or the download failed a data check
        prices, rf_all = core.load_snapshot(DATA_DIR)
        returns, rf = core.prepare(prices, rf_all)
        source = f"backup ({type(err).__name__})"
    return prices, returns, rf, source


@st.cache_data
def engine_ok():
    return core.engine_self_test()


prices, returns, rf, source = get_data()
bt_index = returns.loc[core.BT_START:core.BT_END].index
assert len(bt_index) == 240


# ---------------------------------------------------------------------------
# Control deck (sidebar): the same assumptions as the original app
# ---------------------------------------------------------------------------
LAYERS = {"Trend score": "multi", "12M filter": "filter12", "Off": "static"}
DEFAULTS = {"layer": "Trend score", "horizons": [1, 3, 6, 12], "cost": int(round(core.COST_BASE * 10_000)),
            "start": bt_index[0], "bench": "SPY"}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def reset_controls():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


with st.sidebar:
    st.html(f"""<div style="padding:4px 0 6px 0">
      <div style="font-family:Orbitron,sans-serif;font-weight:900;font-size:22px;letter-spacing:.14em;
        background:linear-gradient(90deg,#e6f1ff,#00e5ff 50%,#b26bff);-webkit-background-clip:text;background-clip:text;color:transparent;
        filter:drop-shadow(0 0 10px rgba(0,229,255,.35))">{APP_NAME}</div>
      <div style="font-family:'JetBrains Mono',monospace;font-size:10.5px;letter-spacing:.22em;color:#8a9bc4;margin-top:4px">
        CONTROL DECK · MISSION PARAMETERS</div></div>""")

    layer_label = st.segmented_control(
        "Trend filter", list(LAYERS), key="layer", required=True, width="stretch",
        help="Trend score = the strategy (several horizons). 12M filter = only the 12-month trend. "
             "Off = the static 80/20 portfolio, no filter.",
    )
    layer = LAYERS[layer_label or "Trend score"]

    horizons = st.pills(
        "Horizons in the trend score", [1, 3, 6, 12], selection_mode="multi", key="horizons",
        format_func=lambda h: f"{h}M", disabled=layer != "multi", width="stretch",
        help="Each ETF keeps the share of its base weight equal to the share of these horizons "
             "with a positive past return. The rest goes to T-bills.",
    )
    if layer == "multi" and not horizons:
        st.warning("Pick at least one horizon. Using all four.")
        horizons = [1, 3, 6, 12]

    cost_bps = st.slider(
        "Transaction cost · bps per 100% turnover", 0, 100, step=5, key="cost",
        help="Charged on every trade of the strategy and of the static 80/20. SPY is buy-and-hold and pays none.",
    )

    starts = list(bt_index[: len(bt_index) - 35])     # keep at least 3 years in the window
    start = st.select_slider(
        "Evaluation window starts", options=starts, key="start", format_func=lambda d: d.strftime("%b %Y"),
        help="The backtest always runs on the full sample; this only changes the window shown and measured. "
             "Growth is set to 1 in the month before the start.",
    )

    bench_label = st.segmented_control(
        "Benchmark for alpha, beta, IR", ["SPY", "Static 80/20"], key="bench", required=True, width="stretch",
    ) or "SPY"

    st.button("↺  Reset to defaults", on_click=reset_controls, width="stretch")
    st.html("""<div style="font-family:'JetBrains Mono',monospace;font-size:10.5px;color:#56658c;line-height:1.6;margin-top:6px">
      Defaults reproduce the notebook's main table:<br>all four horizons · 10 bps · Jan 2006 to Dec 2025 · SPY.</div>""")


# ---------------------------------------------------------------------------
# Calculations: all through core.py, on the full 240 months, then cut to the window
# (identical to the original app)
# ---------------------------------------------------------------------------
cost = cost_bps / 10_000
w_static = core.static_weights(bt_index)
bt_static = core.backtest(w_static, returns, rf, cost=cost)

if layer == "static":
    w_strat = w_static
elif layer == "filter12":
    w_strat = core.make_weights(prices, (12,))
else:
    w_strat = core.make_weights(prices, tuple(sorted(horizons)))
bt_strat = core.backtest(w_strat, returns, rf, cost=cost)

window = slice(start, bt_index[-1])
series = {}
if layer != "static":
    series["Trend strategy"] = bt_strat["net"].loc[window]
series["Static 80/20"] = bt_static["net"].loc[window]
series["SPY"] = returns["SPY"].loc[window]
rf_w = rf.loc[window]
bench = series[bench_label]

metrics = pd.DataFrame({name: core.perf_metrics(r, rf_w, bench) for name, r in series.items()})
turnover = {"Trend strategy": bt_strat["turnover"].loc[window].mean() * 12,
            "Static 80/20": bt_static["turnover"].loc[window].mean() * 12,
            "SPY": 0.0}
metrics.loc["Annual turnover"] = [turnover[c] for c in metrics.columns]
metrics.loc["Average share in T-bills"] = [
    bt_strat["cash_w"].loc[window].mean() if c == "Trend strategy" else 0.0 for c in metrics.columns
]


@dataclass
class Ctx:
    """Everything the pages need, computed once per rerun."""
    prices: pd.DataFrame
    returns: pd.DataFrame
    rf: pd.Series
    source: str
    bt_index: pd.DatetimeIndex
    layer: str
    layer_label: str
    horizons: tuple
    cost_bps: int
    cost: float
    start: pd.Timestamp
    window: slice
    window_end: pd.Timestamp
    bench_label: str
    w_static: pd.DataFrame
    bt_static: pd.DataFrame
    w_strat: pd.DataFrame
    bt_strat: pd.DataFrame
    series: dict
    metrics: pd.DataFrame
    period: str
    lead: str
    app: dict


ctx = Ctx(
    prices=prices, returns=returns, rf=rf, source=source, bt_index=bt_index, layer=layer, layer_label=layer_label,
    horizons=tuple(sorted(horizons)) if layer == "multi" else ((12,) if layer == "filter12" else ()),
    cost_bps=cost_bps, cost=cost, start=start, window=window, window_end=bt_index[-1], bench_label=bench_label,
    w_static=w_static, bt_static=bt_static, w_strat=w_strat, bt_strat=bt_strat, series=series, metrics=metrics,
    period=f"{start:%b %Y} to {bt_index[-1]:%b %Y}", lead="Trend strategy" if layer != "static" else "Static 80/20",
    app=dict(name=APP_NAME, repo=REPO_URL, url=APP_URL, original_url=ORIGINAL_APP_URL, original_repo=ORIGINAL_REPO_URL,
             group=GROUP_NAME, stand_ins=STAND_INS, engine_ok=engine_ok()),
)


# ---------------------------------------------------------------------------
# Status strip (every page) and navigation
# ---------------------------------------------------------------------------
live = source == "live"
layer_txt = {"multi": "TREND " + "/".join(f"{h}M" for h in ctx.horizons), "filter12": "12M FILTER", "static": "FILTER OFF"}[layer]
status = [
    ("" if live else "warn", "Data", "LIVE · YAHOO + FRED" if live else "BACKUP SNAPSHOT"),
    ("" if ctx.app["engine_ok"] else "off", "Engine", "SELF-TEST PASSED" if ctx.app["engine_ok"] else "SELF-TEST FAILED"),
    ("cyan", "Mode", layer_txt),
    ("cyan", "Window", f"{start:%b %Y} → {bt_index[-1]:%b %Y}"),
    ("cyan", "Cost", f"{cost_bps} BPS"),
    ("cyan", "Bench", bench_label.upper()),
]
if STAND_INS:
    status.append(("warn", "Signals", "STAND-IN CODE"))

pages = [
    st.Page(lambda: views.command(ctx), title="Command", icon=":material/radar:", url_path="command", default=True),
    st.Page(lambda: views.replay(ctx), title="Time Machine", icon=":material/history:", url_path="time-machine"),
    st.Page(lambda: views.scanner(ctx), title="Trend Scanner", icon=":material/sensors:", url_path="trend-scanner"),
    st.Page(lambda: views.lab_page(ctx), title="Strategy Lab", icon=":material/science:", url_path="strategy-lab"),
    st.Page(lambda: views.future(ctx), title="Future Sim", icon=":material/rocket_launch:", url_path="future-sim"),
    st.Page(lambda: views.risk(ctx), title="Risk Radar", icon=":material/shield:", url_path="risk-radar"),
    st.Page(lambda: views.system(ctx), title="System", icon=":material/memory:", url_path="system"),
]
pg = st.navigation(pages, position="top")
if not st.session_state.get("booted"):
    st.session_state["booted"] = True
    steps = [("Linking market data", "LIVE" if live else "BACKUP"), ("Engine self-test", "PASS" if ctx.app["engine_ok"] else "FAIL"),
             ("240 months loaded", "OK"), ("Trend signals armed", "OK")]
    st.html('<div class="sx-boot"><div class="logo">' + APP_NAME + '</div><div class="lines">'
            + "".join(f'<div style="animation-delay:{0.35 + i * 0.38:.2f}s">› {a} <b>{b}</b></div>' for i, (a, b) in enumerate(steps))
            + '</div><div class="bar"><i></i></div></div>')
st.html(ui.status_bar(status))
pg.run()
