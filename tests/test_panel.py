import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from uat.panel import weekly, basket


def _inputs(px, ind="Utilities-Regulated Electric", sym="X"):
    dt = pd.bdate_range("2020-01-06", periods=len(px))
    d = pd.DataFrame({"symbol": sym, "industry": ind, "dt": dt, "close": px, "dv": 1e6})
    dv = pd.DataFrame({"symbol": [sym], "dt": [dt[7]], "div": [1.0]})
    t = pd.DataFrame({"dt": dt, "y10": 0.04})
    return d, dv, t


def test_weekly_total_return_includes_dividend():
    px = [100.0] * 100
    w, bond = weekly(*_inputs(px))
    r = w.set_index("wk").ret
    assert abs(r.iloc[1] - 0.01) < 1e-12 and abs(r.iloc[2]) < 1e-12


def test_bond_factor_is_carry_when_yield_is_flat():
    w, bond = weekly(*_inputs([100.0] * 30))
    assert abs(bond.dropna().iloc[0] - 0.04 / 52) < 1e-12


def test_bad_print_dropped_and_liquidity_uses_past_only():
    px = [100.0] * 50 + [300.0] + [100.0] * 49
    w, _ = weekly(*_inputs(px))
    assert w.ret.abs().max() < 0.6
    assert w.liq.iloc[:13].isna().all()


def test_basket_takes_most_liquid():
    a = _inputs([100.0 * 1.001 ** i for i in range(100)], sym="A")[0]
    b = _inputs([100.0] * 100, sym="B")[0]; b["dv"] = 1.0
    w, _ = weekly(pd.concat([a, b]), pd.DataFrame(columns=["symbol", "dt", "div"]), _inputs([1.0] * 100)[2])
    out = basket(w, None, n=1).dropna()
    assert (out["size"] == 1).all() and (out["mean"] > 0).all()
