import numpy as np, pandas as pd, these as T, monde as W
j = pd.date_range("2017-08-01", "2026-12-31"); n = len(j)
def C_(g, k=40, tend=0.):
    r = np.random.default_rng(g); d = r.standard_t(4, (n, k)) * .03 - .0009
    if tend:
        for t in range(40, n): d[t] += tend * np.sign(d[t - 40:t].mean(0))
    c = np.exp(np.cumsum(d, 0)); c[2000:, :5] = np.nan; C = pd.DataFrame(c, j, [f"X{i}" for i in range(k)]); O = C.shift(1).where(C.notna()); return O, C, pd.DataFrame(r.lognormal(15, 1, (n, k)), j, C.columns).where(C.notna())
O, C, V = C_(1); a = T.tendance_crypto(O, C, V); C2, O2 = C.copy(), O.copy(); C2.iloc[2500:] *= 3; O2.iloc[2500:] *= 3; b = T.tendance_crypto(O2, C2, V); assert np.allclose(a.iloc[:2495], b.iloc[:2495]); print("futur invisible ok ; hasard :", T.sharpe(a))
H = [T.sharpe(T.tendance_crypto(*C_(g))) for g in range(2, 7)]; print("hasard x5", np.round(H, 2)); assert np.mean(H) < .5
Y = T.sharpe(T.tendance_crypto(*C_(1, tend=.006))); print("vraies tendances :", Y); assert Y > 1
bd = pd.bdate_range("2014-12-31", "2026-12-31"); r = np.random.default_rng(0); P = {}
for s in W.MARCHES:
    c = 50 * np.exp(np.cumsum(r.normal(0, .01, len(bd)))); o = np.r_[c[0], c[:-1]]; P[s] = (bd.to_numpy("datetime64[D]"), o, c, c, c, c)
d = T.classiques(P); print({k: round(T.sharpe(v), 2) for k, v in d.items()}); d["Tendance crypto"] = a; z = T.combiner(d); print("ensemble hasard", T.mesure(z)["tout"], z.std() * 365 ** .5); print(T.chances(z * 0 + r.normal(.15 / 365, .1 / 365 ** .5, len(z)), 1, .3, 20)); print("thèse ok")
