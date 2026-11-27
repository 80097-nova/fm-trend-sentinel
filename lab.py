"""APP ONLY analytics for the futuristic version of the app.

Nothing in this file changes the numbers of the notebook or the prospectus.
Every backtest and every performance measure still goes through core.py
(core.backtest, core.make_weights, core.perf_metrics, core.sharpe,
core.max_drawdown), so whenever persons 4 and 5 replace the stand-ins in
core.py, all of these extra screens follow automatically.

What is here:
  - horizon / cost sweep          (Strategy Lab)
  - robustness terrain            (Strategy Lab, 3D surface)
  - Monte Carlo future simulator  (Future Sim, same idea as Lecture 5)
  - crisis windows                (Risk Radar, our own date choices)
  - rolling statistics, calendar  (Risk Radar)
  - the auto-briefing text        (Command)
"""

from itertools import combinations

import numpy as np
import pandas as pd

import core

HORIZONS = (1, 3, 6, 12)
COST_GRID_BPS = (0, 10, 25, 50, 100)      # same grid as the notebook's cost section

# Crisis windows used on the charts and in the stress test (APP ONLY choice of dates).
CRISES = [
    {"name": "Global financial crisis", "short": "GFC", "start": "2007-11-01", "end": "2009-02-01"},
    {"name": "Euro debt crisis",        "short": "EURO", "start": "2011-05-01", "end": "2011-09-01"},
    {"name": "China and oil slump",     "short": "CHINA", "start": "2015-08-01", "end": "2016-02-01"},
    {"name": "COVID crash",             "short": "COVID", "start": "2020-02-01", "end": "2020-03-01"},
    {"name": "Inflation shock",         "short": "2022", "start": "2022-01-01", "end": "2022-09-01"},
]

# Where each ETF's money sits, for the globe (representative locations, not exact country weights).
ETF_INFO = {
    "SPY": {"name": "S&P 500", "what": "US large companies", "lat": 40.0, "lon": -101.0, "side": "l"},
    "EFA": {"name": "MSCI EAFE", "what": "Developed markets outside North America (Europe, Japan, Australia)",
            "lat": 48.5, "lon": 12.0, "side": "r"},
    "EEM": {"name": "MSCI Emerging Markets", "what": "Emerging markets (China, India, Taiwan, Korea, Brazil...)",
            "lat": 24.0, "lon": 92.0, "side": "r"},
    "IEF": {"name": "US Treasuries 7-10y", "what": "Medium-term US government bonds", "lat": 32.5, "lon": -86.0, "side": "b"},
    "GLD": {"name": "Gold", "what": "Physical gold held in London vaults", "lat": 51.5, "lon": -0.1, "side": "l"},
    "T-bills": {"name": "3-month T-bills", "what": "Cash: US Treasury bills", "lat": 40.7, "lon": -74.0, "side": "r"},
}


def combo_label(h):
    return " + ".join(f"{x}M" for x in h)


def all_combos():
    """The 15 non-empty combinations of the four horizons."""
    out = []
    for k in range(1, len(HORIZONS) + 1):
        out += list(combinations(HORIZONS, k))
    return out


# ---------------------------------------------------------------------------
# Strategy Lab
# ---------------------------------------------------------------------------
def sweep(prices, returns, rf, start, end, bench_name, costs=COST_GRID_BPS):
    """Backtest every horizon combination at every cost level of the grid.

    All through core.make_weights, core.backtest and core.perf_metrics.
    Measured on the evaluation window [start, end].
    """
    bt_index = returns.loc[core.BT_START:core.BT_END].index
    window = slice(start, end)
    rf_w = rf.loc[window]
    static_w = core.static_weights(bt_index)
    rows = []
    bench_cache = {}
    for bps in costs:
        cost = bps / 10_000
        bt_s = core.backtest(static_w, returns, rf, cost=cost)
        static_r = bt_s["net"].loc[window]
        spy_r = returns["SPY"].loc[window]
        bench = spy_r if bench_name == "SPY" else static_r
        bench_cache[bps] = (static_r, spy_r, bench, bt_s)
        for name, r, to in (("Static 80/20", static_r, bt_s["turnover"].loc[window]),
                            ("SPY", spy_r, None)):
            m = core.perf_metrics(r, rf_w, bench)
            rows.append({"portfolio": name, "horizons": "-", "n_h": 0, "cost_bps": bps,
                         "turnover": 0.0 if to is None else to.mean() * 12,
                         "growth": (1 + r).prod(), **m.to_dict()})
    for h in all_combos():
        w = core.make_weights(prices, h)
        for bps in costs:
            bt = core.backtest(w, returns, rf, cost=bps / 10_000)
            r = bt["net"].loc[window]
            m = core.perf_metrics(r, rf_w, bench_cache[bps][2])
            rows.append({"portfolio": "Trend strategy", "horizons": combo_label(h), "n_h": len(h),
                         "cost_bps": bps, "turnover": bt["turnover"].loc[window].mean() * 12,
                         "growth": (1 + r).prod(), "cash": bt["cash_w"].loc[window].mean(), **m.to_dict()})
    return pd.DataFrame(rows)


def terrain(w_strat, w_static, returns, rf, end, costs_bps=tuple(range(0, 105, 5))):
    """Sharpe ratio of the strategy minus Sharpe of the static 80/20.

    Rows = transaction cost (bps), columns = first year of the evaluation window
    (window always ends at `end`, at least 3 years long).
    """
    years = list(range(2006, pd.Timestamp(end).year - 2))
    z = np.zeros((len(costs_bps), len(years)))
    for i, bps in enumerate(costs_bps):
        a = core.backtest(w_strat, returns, rf, cost=bps / 10_000)["net"]
        b = core.backtest(w_static, returns, rf, cost=bps / 10_000)["net"]
        for j, y in enumerate(years):
            win = slice(f"{y}-01-01", end)
            z[i, j] = core.sharpe(a.loc[win], rf) - core.sharpe(b.loc[win], rf)
    return pd.DataFrame(z, index=list(costs_bps), columns=years)


def cost_curve(w_strat, w_static, returns, rf, window, max_bps=200, step=10):
    """Annualized net return and Sharpe ratio as the cost rises (strategy and static 80/20)."""
    rows = []
    for bps in range(0, max_bps + 1, step):
        a = core.backtest(w_strat, returns, rf, cost=bps / 10_000)["net"].loc[window]
        b = core.backtest(w_static, returns, rf, cost=bps / 10_000)["net"].loc[window]
        rows.append({"cost_bps": bps, "ret_strat": 12 * a.mean(), "ret_static": 12 * b.mean(),
                     "sr_strat": core.sharpe(a, rf), "sr_static": core.sharpe(b, rf)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Future simulator (Monte Carlo, as in Lecture 5)
# ---------------------------------------------------------------------------
def monte_carlo(hist, years=10, n_sims=5000, initial=10_000.0, monthly=0.0,
                method="bootstrap", block=12, seed=2270):
    """Simulate future wealth paths for several portfolios at once.

    hist   : DataFrame of monthly net returns (one column per portfolio), same months.
    method : "bootstrap" resamples blocks of `block` consecutive historical months
             (the same months for every portfolio, so their link is kept);
             "normal" draws from a multivariate normal with the historical
             mean and covariance (the Lecture 5 model).
    Wealth: start with `initial`, add `monthly` at the start of every month.
    Returns dict: wealth paths (n_sims x months+1) per portfolio and invested capital path.
    """
    rng = np.random.default_rng(seed)
    T = int(years * 12)
    X = hist.to_numpy()
    n, k = X.shape
    if method == "normal":
        mu, cov = X.mean(axis=0), np.cov(X, rowvar=False)
        sims = rng.multivariate_normal(mu, cov, size=(n_sims, T))           # (n_sims, T, k)
    else:
        n_blocks = int(np.ceil(T / block))
        starts = rng.integers(0, n, size=(n_sims, n_blocks))
        idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n     # circular blocks
        idx = idx.reshape(n_sims, -1)[:, :T].astype(np.int32)
        sims = None
    out = {}
    for j, name in enumerate(hist.columns):
        r = sims[:, :, j] if sims is not None else X[idx, j]                # (n_sims, T)
        w = np.empty((n_sims, T + 1))
        w[:, 0] = initial
        for t in range(T):
            w[:, t + 1] = (w[:, t] + monthly) * (1 + r[:, t])
        out[name] = w
    invested = initial + monthly * np.arange(T + 1)
    return out, invested


def path_max_drawdown(w):
    """Max drawdown of each simulated wealth path (rows). Contributions included, as an investor sees it."""
    peak = np.maximum.accumulate(w, axis=1)
    return (w / peak - 1).min(axis=1)


# ---------------------------------------------------------------------------
# Risk Radar
# ---------------------------------------------------------------------------
def crisis_table(series, cash, window_index):
    """Return over each crisis window (only those fully inside the evaluation window)."""
    rows = []
    for c in CRISES:
        s, e = pd.Timestamp(c["start"]), pd.Timestamp(c["end"])
        if s < window_index[0] or e > window_index[-1]:
            continue
        row = {"name": c["name"], "short": c["short"], "start": s, "end": e,
               "months": len(series[next(iter(series))].loc[s:e])}
        for k, r in series.items():
            rr = r.loc[s:e]
            row[k] = (1 + rr).prod() - 1
            row[k + " dd"] = core.max_drawdown(rr)
        row["cash"] = None if cash is None else cash.loc[s:e].mean()
        rows.append(row)
    return rows


def rolling_stats(series, rf, spy, months=36):
    """Rolling Sharpe ratio, volatility and beta to SPY over `months` months."""
    out = {}
    for k, r in series.items():
        ex = r - rf.loc[r.index]
        sr = ex.rolling(months).mean() / ex.rolling(months).std() * np.sqrt(12)
        vol = r.rolling(months).std() * np.sqrt(12)
        sx = spy.loc[r.index] - rf.loc[r.index]
        beta = ex.rolling(months).cov(sx) / sx.rolling(months).var()
        out[k] = pd.DataFrame({"sharpe": sr, "vol": vol, "beta": beta})
    return out


def calendar(r):
    """Monthly returns as a year x month table, plus the full-year return."""
    df = pd.DataFrame({"y": r.index.year, "m": r.index.month, "r": r.values})
    tab = df.pivot(index="y", columns="m", values="r")
    tab["Year"] = (1 + df.set_index("y")["r"]).groupby(level=0).prod() - 1
    return tab


# ---------------------------------------------------------------------------
# Command: auto-briefing (plain rules on the numbers, no AI model)
# ---------------------------------------------------------------------------
def briefing(ctx):
    m = ctx.metrics
    lead = ctx.lead
    g = {k: (1 + r).prod() for k, r in ctx.series.items()}
    L = []
    if ctx.layer == "static":
        L.append(f"Trend filter OFF. The static 80/20 turned 1 into {g['Static 80/20']:.2f} over {ctx.period}, "
                 f"a {m.loc['Annualized return', 'Static 80/20']:.1%} annualized return with "
                 f"{m.loc['Volatility', 'Static 80/20']:.1%} volatility.")
        L.append(f"SPY alone reached {g['SPY']:.2f}, but fell as much as {abs(m.loc['Max drawdown', 'SPY']):.0%} "
                 f"from its peak, against {abs(m.loc['Max drawdown', 'Static 80/20']):.0%} for the 80/20.")
        L.append("Switch the trend filter back on to see how much of that fall the strategy avoids.")
        return L

    s, b = m["Trend strategy"], m["Static 80/20"]
    L.append(f"Over {ctx.period}, the trend strategy turned 1 into {g['Trend strategy']:.2f} "
             f"({s['Annualized return']:.1%} a year) with {s['Volatility']:.1%} volatility. "
             f"The static 80/20 reached {g['Static 80/20']:.2f} and SPY {g['SPY']:.2f}.")
    dd_gap = s["Max drawdown"] - b["Max drawdown"]
    L.append(f"Its worst fall from a peak was {abs(s['Max drawdown']):.1%}, "
             f"{abs(dd_gap) * 100:.1f} points {'less' if dd_gap > 0 else 'more'} than the 80/20 "
             f"and against {abs(m.loc['Max drawdown', 'SPY']):.1%} for SPY.")
    verdict = "higher" if s["Sharpe ratio"] > b["Sharpe ratio"] else "lower"
    L.append(f"Sharpe ratio {s['Sharpe ratio']:.2f} against {b['Sharpe ratio']:.2f} for the 80/20: "
             f"a {verdict} return per unit of risk.")
    cash = ctx.bt_strat["cash_w"].loc[ctx.window]
    top = cash.idxmax()
    L.append(f"On average {cash.mean():.0%} of the portfolio sat in T-bills. The most defensive month was "
             f"{top:%b %Y}, with {cash.max():.0%} in T-bills.")
    drag = (ctx.cost * ctx.bt_strat["turnover"].loc[ctx.window]).mean() * 12
    L.append(f"At {ctx.cost_bps} bps per trade, costs took about {drag:.2%} a year "
             f"(turnover {ctx.bt_strat['turnover'].loc[ctx.window].mean() * 12:.0%} a year).")
    last = ctx.w_strat.loc[ctx.window].iloc[-1]
    up = int((last > 1e-12).sum())
    L.append(f"Latest signal, for {ctx.window_end:%b %Y}: {up} of 5 ETFs held, "
             f"{1 - last.sum():.0%} in T-bills.")
    return L
