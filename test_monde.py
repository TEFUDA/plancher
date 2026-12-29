"""Vérifie les calculs en bloc contre un calcul robot par robot, et l'absence de gain sur du hasard."""
import numpy as np, pandas as pd, monde as M, time, json, os
def faux(g, n=3000):
    r = np.random.default_rng(g); d = r.standard_t(4, n) * .012; d -= .0002; C = 50 * np.exp(np.cumsum(d)); O = np.r_[C[0], C[:-1]] * np.exp(r.normal(0, .002, n))
    return pd.bdate_range(end=pd.Timestamp.now().normalize(), periods=n).to_numpy("datetime64[D]"), O, np.maximum(O, C) * 1.004, np.minimum(O, C) * .996, C, r.lognormal(10, .5, n)
p = faux(1); noms, A, K = M.signaux(*p[1:], p[0]); r = M.rendements(p[1], p[4]); ct = (.001, .01, .03); print(len(noms), "signaux")
g, q, t = M.matrices(A[500:1200], K[500:1200], r[500:1200], *ct); rng = np.random.default_rng(0)
for _ in range(300):
    m, i, j = int(rng.integers(3)), *map(int, rng.integers(0, len(noms), 2))
    a, k = A[500:1200, i] * A[500:1200, j], K[500:1200, i] * K[500:1200, j]
    tour = (np.r_[0, a, 0], np.r_[0, k, 0]); f = lambda x: np.abs(np.diff(x)).sum()
    v = 0
    if m < 2: v += (a * r[500:1200]).sum() - .001 * (f(tour[0]) ) - a.sum() * .01 / 252
    if m != 1: v += -(k * r[500:1200]).sum() - .001 * (f(tour[1])) - k.sum() * .03 / 252
    assert abs(v - g[m, i, j]) < 2e-3, (v, g[m, i, j], m, i, j)
print("calcul en bloc = calcul robot par robot : ok")
x = [np.array(v) for v in p]; x[1][2000:] *= 1.7; x[4][2000:] *= .6; x[2][2000:] *= 2
_, A2, K2 = M.signaux(*x[1:], x[0]); assert (A2[:2000] == A[:2000]).all() and (K2[:2000] == K[:2000]).all(); print("futur invisible : ok")
L = list(M.MARCHES)[::4]; P = {s: faux(i + 10) for i, s in enumerate(L)}
os.chdir("/tmp"); M.F = lambda n: "/tmp/" + n
for f in ("monde_equipes.json",):
    if os.path.exists("/tmp/" + f): os.remove("/tmp/" + f)
t = time.time(); M.repetition(P); print(round(time.time() - t), "s"); M.direct(P)
e = json.load(open("/tmp/monde_equipes.json")); e["depart"] = e["choix"][0]["jour"] = str(P[L[0]][0][-90]); e["choix"][0]["mois"] = "2000-01"; json.dump(e, open("/tmp/monde_equipes.json", "w")); M.direct(P); M.direct(P)
