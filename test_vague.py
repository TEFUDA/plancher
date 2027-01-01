"""Méthode de Loïc : pas de futur, comptes exacts, rien sur du hasard, gain sur des marchés qui ont de vraies vagues."""
import numpy as np, pandas as pd, monde as W, vague as G, time
def faux(g, vagues, n=3050):
    r = np.random.default_rng(g); d = r.standard_t(5, n) * .01 - .00008; k = 300
    while vagues and k < n - 200:
        d[k:k + 90] *= .35; L = int(r.integers(40, 120)); d[k + 90:k + 90 + L] += .006 * r.choice([-1, 1]); k += 90 + L + int(r.integers(20, 120))
    C = 50 * np.exp(np.cumsum(d)); O = np.r_[C[0], C[:-1]]
    return pd.bdate_range(end="2027-01-01", periods=n).to_numpy("datetime64[D]"), O, np.maximum(O, C) * 1.002, np.minimum(O, C) * .998, C, r.lognormal(10, .5, n)
L = ["SPY"] + list(W.MARCHES)[::9]; p = faux(1, 1); q = [x.copy() for x in p]
for x in q[1:]: x[2000:] *= np.random.default_rng(3).uniform(.5, 2, len(x) - 2000)
a, b = (G.preparer({"SPY": z})[0]["SPY"]["sig"][:2000] for z in (p, q)); assert (a == b).all() and np.abs(a).sum() > 0; print("futur invisible : ok")
import vent as Z
j = pd.bdate_range("1955-01-01", "2026-12-31"); rr = np.random.default_rng(5); x = pd.Series(50 * np.exp(np.cumsum(rr.normal(.0003, .01, len(j)))), j)
tx = pd.Series(4 + 2 * np.sin(np.arange(len(j)) / 900), j); mm = pd.Series(np.exp(np.cumsum(rr.normal(.005, .003, 870))), pd.date_range("1954-07-01", periods=870, freq="MS"))
v1 = Z.votes(x, tx, mm.pct_change().dropna(), 60); y = x.copy(); y.iloc[9000:] *= 3; ty = tx.copy(); ty.iloc[9000:] += 5
v2 = Z.votes(y, ty, mm.pct_change().dropna(), 60); assert (v1.iloc[:9000] == v2.iloc[:9000]).all().all(); o = Z.siecle(x, tx, mm); print("vent ok", o["Garder l'indice"]["tout"], o["Suivre le vent"]["tout"], o["Suivre le vent"]["investi"])
VT = Z.votes(pd.Series(p[4], pd.DatetimeIndex(p[0])), tx, mm.pct_change().dropna(), 60)
assert G.lignes(100) == 4 and G.lignes(151) == 5 and G.lignes(1e9) == 30
for v in (0, 1):
    P = {s: faux(300 + k, v) for k, s in enumerate(L)}; t = time.time(); M = G.preparer(P, VT); R = G.resume(M, G.DEBUT)
    print("vagues" if v else "hasard", round(time.time() - t), "s")
    for x in R: print("  ", x["nom"], x["cote"], x["fin"], (x["pire"], x["mieux"]), x["trades"], x["reussite"], x["gain"], x["perte"])
    m = max(x["fin"] for x in R); assert m > 300 if v else m < 200
