"""Weekly total returns for US utilities, SPY, QQQ, and the 10-year bond factor."""
import os, duckdb, numpy as np, pandas as pd

RAW = os.environ.get("UAT_RAW", "data/raw/")
REG = ["Utilities-Regulated Electric", "Utilities-Regulated Gas", "Utilities-Regulated Water"]
IPP = ["Utilities-Independent Power Producers"]


def daily(raw=RAW):
    con = duckdb.connect()
    q = f"""
    with u as (select symbol, industry from '{raw}stock_profile.parquet'
               where sector in ('Utilities','Technology') and country='United States'
               union all select 'SPY','ETF' union all select 'QQQ','ETF')
    select p.symbol, u.industry, cast(p.report_date as date) dt, cast(p.close as double) close,
           cast(p.close as double)*cast(p.volume as double) dv
    from '{raw}stock_prices.parquet' p join u using(symbol)
    where p.report_date >= '2001-06-01' and p.close > 0"""
    d = con.execute(q).df()
    dv = con.execute(f"""select symbol, cast(report_date as date) dt, sum(cast(amount as double)) div
                         from '{raw}stock_dividend_events.parquet' group by 1,2""").df()
    t = con.execute(f"""select cast(report_date as date) dt, cast(bc_10year as double) y10
                        from '{raw}daily_treasury_yield.parquet' where bc_10year is not null""").df()
    return d, dv, t


def weekly(d, dv, t):
    d["wk"] = pd.to_datetime(d.dt).dt.to_period("W-FRI")
    dv["wk"] = pd.to_datetime(dv.dt).dt.to_period("W-FRI")
    last = d.sort_values("dt").groupby(["symbol", "wk"]).agg(px=("close", "last"), dv=("dv", "median"),
                                                                 industry=("industry", "first")).reset_index()
    div = dv.groupby(["symbol", "wk"])["div"].sum().reset_index()
    w = last.merge(div, on=["symbol", "wk"], how="left").fillna({"div": 0}).sort_values(["symbol", "wk"])
    g = w.groupby("symbol")
    w["ret"] = (w.px + w["div"]) / g.px.shift(1) - 1
    wn = w.wk.apply(lambda q: q.ordinal).astype(float)
    gap = wn - wn.groupby(w.symbol).shift(1)
    w.loc[gap != 1, "ret"] = np.nan
    # data guard: drop weekly moves beyond ±60% and prices below $1 (bad prints in the mirror)
    w.loc[(w.ret.abs() > 0.6) | (w.px < 1) | (g.px.shift(1) < 1), "ret"] = np.nan
    w["liq"] = g.dv.transform(lambda s: s.shift(1).rolling(13, min_periods=13).median())
    t["wk"] = pd.to_datetime(t.dt).dt.to_period("W-FRI")
    y = t.sort_values("dt").groupby("wk").y10.last()  # par yields are stored as decimals (0.0425 = 4.25%)
    bond = (y.shift(1) / 52 - 8 * y.diff()).rename("BOND")
    return w, bond


UTIL_IND = REG + IPP + ["Utilities-Renewable", "Utilities-Diversified"]


def basket(w, industries=None, n=50):
    x = w[w.industry.isin(UTIL_IND) & w.ret.notna() & w.liq.notna()]
    if industries:
        x = x[x.industry.isin(industries)]
    x = x.assign(r=x.groupby("wk").liq.rank(ascending=False))
    x = x[x.r <= n]
    return x.groupby("wk").ret.agg(["mean", "size"])


def tech_basket(w, n=50):
    x = w[~w.industry.isin(UTIL_IND + ["ETF"]) & w.ret.notna() & w.liq.notna()]
    x = x.assign(r=x.groupby("wk").liq.rank(ascending=False))
    return x[x.r <= n].groupby("wk").ret.mean()


def factors(w, bond):
    e = w[w.industry == "ETF"].pivot(index="wk", columns="symbol", values="ret")
    f = pd.DataFrame({"SPY": e.SPY, "QQQ": e.QQQ}).join(bond, how="inner")
    f["TECH"] = f.QQQ - f.SPY
    return f
