"""Pre-registered tests: are utilities still defensive? Writes reports/metrics.json and figures."""
import json, numpy as np, pandas as pd, statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from scipy import stats
from uat.panel import daily, weekly, basket, factors, tech_basket, REG, IPP

ERAS = {"A": ("2003-01-01", "2014-12-31"), "B": ("2015-01-01", "2022-11-30"), "C": ("2022-12-01", "2026-11-30")}
X = ["SPY", "TECH", "BOND"]


def era_of(idx):
    s = pd.Series(index=idx, dtype=object)
    ts = idx.to_timestamp(how="end")
    for k, (a, b) in ERAS.items():
        s[(ts >= a) & (ts <= pd.Timestamp(b) + pd.Timedelta(days=1))] = k
    return s


def interact(y, f, era, base="B", lags=4):
    """One regression with era dummies and factor interactions; returns per-era betas and C-minus-B differences."""
    d = f[X].copy(); d["y"] = y; d["era"] = era; d = d.dropna()
    Z = pd.DataFrame(index=d.index)
    for k in ERAS:
        Z["c_" + k] = (d.era == k).astype(float)
        for x in X:
            Z[f"{x}_{k}"] = d[x] * Z["c_" + k]
    m = sm.OLS(d.y, Z).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    out = {k: {x: float(m.params[f"{x}_{k}"]) for x in X} | {"n": int((d.era == k).sum()),
           "t": {x: float(m.tvalues[f"{x}_{k}"]) for x in X}, "r2": None} for k in ERAS}
    for x in X:
        c = pd.Series(0.0, index=Z.columns); c[f"{x}_C"] = 1; c[f"{x}_{base}"] = -1
        tt = m.t_test(c.values)
        out[f"diff_C_{base}_{x}"] = {"b": float(np.squeeze(tt.effect)), "t": float(np.squeeze(tt.tvalue))}
    return out


def main():
    d, dv, t = daily(); w, bond = weekly(d, dv, t)
    f = factors(w, bond)
    U = basket(w, None, 50).rename(columns={"mean": "UTIL", "size": "n_util"})
    P = basket(w, IPP, 15).rename(columns={"mean": "IPP", "size": "n_ipp"})
    R = basket(w, REG, 15).rename(columns={"mean": "REG", "size": "n_reg"})
    f = f.join(tech_basket(w).rename("TECHEW"), how="left")
    f["TECH2"] = f.TECHEW - f.SPY
    df = f.join(U, how="inner").join(P).join(R)
    df = df[(df.index.to_timestamp(how="end") >= "2003-01-01") & (df.index.to_timestamp(how="end") <= "2026-12-01")]
    df["era"] = era_of(df.index)
    df.to_csv("reports/weekly.csv")
    res = {"weeks": int(len(df)), "first_week": str(df.index[0]), "last_week": str(df.index[-1]),
           "avg_names": {"util": float(df.n_util.mean()), "ipp_C": float(df[df.era == "C"].n_ipp.mean()), "reg_C": float(df[df.era == "C"].n_reg.mean())}}
    res["util"] = interact(df.UTIL, df, df.era)
    # full-sample betas
    full = sm.OLS(df.UTIL, sm.add_constant(df[X]), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    res["util_full"] = {x: float(full.params[x]) for x in X}
    for k in ERAS:
        s = df[df.era == k].dropna(subset=["UTIL"] + X)
        mm = sm.OLS(s.UTIL, sm.add_constant(s[X])).fit()
        res["util"][k]["r2"] = float(mm.rsquared)
        res["util"][k]["corr_qqq"] = float(s.UTIL.corr(s.QQQ)); res["util"][k]["corr_bond"] = float(s.UTIL.corr(s.BOND))
        res["util"][k]["corr_spy"] = float(s.UTIL.corr(s.SPY))
        for c in ["UTIL", "SPY", "QQQ"]:
            r = s[c].dropna(); g = (1 + r).cumprod()
            res.setdefault("perf", {}).setdefault(k, {})[c] = {"ann": float(g.iloc[-1] ** (52 / len(r)) - 1), "vol": float(r.std() * 52 ** 0.5),
                                                              "maxdd": float((g / g.cummax() - 1).min())}
    # H3: cushion in each era's worst 10% SPY weeks
    cush = {}
    for k in ERAS:
        s = df[df.era == k].dropna(subset=["UTIL", "SPY"])
        bad = s[s.SPY <= s.SPY.quantile(0.10)]
        cush[k] = bad.UTIL - bad.SPY
        res.setdefault("cushion", {})[k] = {"mean": float(cush[k].mean()), "n": int(len(bad)), "spy_mean": float(bad.SPY.mean()),
                                            "util_mean": float(bad.UTIL.mean()), "share_util_fell": float((bad.UTIL < 0).mean())}
    tt = stats.ttest_ind(cush["C"], cush["B"], equal_var=False)
    res["cushion"]["diff_C_B"] = {"b": float(cush["C"].mean() - cush["B"].mean()), "t": float(tt.statistic)}
    # H4: IPP minus regulated, era C
    sC = df[df.era == "C"].dropna(subset=["IPP", "REG"] + X)
    for name, y in [("ipp", sC.IPP), ("reg", sC.REG), ("ipp_minus_reg", sC.IPP - sC.REG)]:
        mm = sm.OLS(y, sm.add_constant(sC[X])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        res.setdefault("C_baskets", {})[name] = {x: float(mm.params[x]) for x in X} | {"t": {x: float(mm.tvalues[x]) for x in X}}
        g = (1 + y).cumprod(); res["C_baskets"][name]["ann"] = float(g.iloc[-1] ** (52 / len(y)) - 1)
        res["C_baskets"][name]["maxdd"] = float((g / g.cummax() - 1).min())
    sB = df[df.era == "B"].dropna(subset=["IPP", "REG"] + X)
    for name, y in [("ipp", sB.IPP), ("reg", sB.REG)]:
        mm = sm.OLS(y, sm.add_constant(sB[X])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
        res.setdefault("B_baskets", {})[name] = {x: float(mm.params[x]) for x in X} | {"t": {x: float(mm.tvalues[x]) for x in X}}
    # robustness: 4-week non-overlapping returns
    d4 = df[["UTIL"] + X].dropna().copy(); d4["blk"] = np.arange(len(d4)) // 4
    agg = d4.groupby("blk").apply(lambda z: (1 + z[["UTIL"] + X]).prod() - 1)
    agg.index = d4.index[::4][:len(agg)]
    res["util_4w"] = interact(agg.UTIL, agg, era_of(agg.index), lags=2)
    # robustness (deviation): QQQ ends 11 Sep 2026 in the mirror; tech factor rebuilt from the 50 most traded US technology stocks (equal weight) minus SPY, to Nov 2026
    g2 = df.copy(); g2["TECH"] = g2.TECH2
    res["util_techbasket"] = interact(g2.UTIL, g2, g2.era)
    res["qqq_last_week"] = str(df.QQQ.dropna().index[-1])
    res["corr_tech2_qqq"] = float(df.TECH2.corr(df.TECH))
    nov = df[df.index.to_timestamp(how="end") >= "2026-10-31"][["SPY", "UTIL", "IPP", "REG", "TECH2"]]
    res["nov_2026"] = {c: float((1 + nov[c]).prod() - 1) for c in nov.columns}
    res["nov_2026_weeks"] = [str(i) for i in nov.index]
    U_, C_ = res["util"], res["cushion"]
    res["hypotheses"] = {"H1": U_["diff_C_B_BOND"]["t"] < -2, "H2": U_["diff_C_B_TECH"]["t"] > 2,
                         "H3": C_["diff_C_B"]["t"] < -2, "H4": res["C_baskets"]["ipp_minus_reg"]["t"]["TECH"] > 2}
    json.dump(res, open("reports/metrics.json", "w"), indent=1)

    # figures
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    roll = pd.DataFrame({"QQQ": df.UTIL.rolling(52).corr(df.QQQ), "10-year Treasury": df.UTIL.rolling(52).corr(df.BOND)})
    roll.index = roll.index.to_timestamp(how="end")
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.plot(roll.index, roll["QQQ"], color="#0b2545", label="Correlation with the Nasdaq-100 (QQQ)")
    ax.plot(roll.index, roll["10-year Treasury"], color="#c9a227", label="Correlation with the 10-year Treasury")
    ax.axvline(pd.Timestamp("2022-12-01"), color="grey", ls="--", lw=0.8); ax.axhline(0, color="black", lw=0.6)
    ax.set_ylabel("52-week correlation of weekly returns"); ax.legend(frameon=False, loc="lower left")
    ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(4)); ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
    ax.set_title("US utilities: rolling correlation with tech stocks and with Treasuries", loc="left", fontsize=10.5)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("reports/figures/rolling_corr.png", dpi=180); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    lab = ["2003–2014", "2015–Nov 2022", "Dec 2022–2026"]; xx = np.arange(3); wd = 0.26
    for i, (x, col, nm) in enumerate([("SPY", "#0b2545", "Stock market (SPY)"), ("TECH", "#c9a227", "Tech tilt (QQQ − SPY)"), ("BOND", "#7a8b99", "10-year Treasury")]):
        v = [U_[k][x] for k in ERAS]
        ax.bar(xx + (i - 1) * wd, v, wd, color=col, label=nm)
        for j, vv in enumerate(v): ax.text(xx[j] + (i - 1) * wd, vv + (0.02 if vv >= 0 else -0.06), f"{vv:.2f}", ha="center", fontsize=8.5)
    ax.set_xticks(xx); ax.set_xticklabels(lab); ax.axhline(0, color="black", lw=0.6)
    ax.set_ylabel("Beta of weekly utility returns"); ax.legend(frameon=False, fontsize=9)
    ax.set_title("What moves US utilities: betas by era", loc="left", fontsize=10.5)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("reports/figures/betas_by_era.png", dpi=180); plt.close(fig)
    sC2 = df[df.era == "C"][["IPP", "REG", "SPY"]].fillna(0)
    g = (1 + sC2).cumprod(); g.index = g.index.to_timestamp(how="end")
    res["growth_C_to_nov2026"] = {c: {"total": float(g[c].iloc[-1] - 1), "ann": float(g[c].iloc[-1] ** (52 / len(g)) - 1),
                                      "maxdd": float((g[c] / g[c].cummax() - 1).min())} for c in g.columns}
    json.dump(res, open("reports/metrics.json", "w"), indent=1)
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for c, col, nm in [("IPP", "#c9a227", "Independent power producers"), ("SPY", "#0b2545", "S&P 500 (SPY)"), ("REG", "#7a8b99", "Regulated utilities")]:
        ax.plot(g.index, g[c], color=col, label=nm, lw=2)
    ax.axhline(1, color="black", lw=0.6); ax.set_ylabel("Growth of $1 since December 2022")
    ax.xaxis.set_major_locator(matplotlib.dates.YearLocator()); ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
    ax.legend(frameon=False); ax.set_title("Since December 2022: power producers vs regulated utilities", loc="left", fontsize=10.5)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout(); fig.savefig("reports/figures/ipp_vs_regulated.png", dpi=180); plt.close(fig)
    print(json.dumps(res["hypotheses"]))


if __name__ == "__main__":
    main()
