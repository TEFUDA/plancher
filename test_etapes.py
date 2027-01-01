import numpy as np, pandas as pd, etapes as E
# le plafond : pari équitable sans intérêt = départ / but ; simulation d'un cas connu
assert abs(E.plafond(0, 10, r=1e-9) - 1e-4) < 1e-6
G = np.full((400, 6), 1.01); ok, V = E.simuler(G, [(0,) * 4], 100, 120, np.arange(3)); v = 100.
for m in range(120): v = v * 1.01 + (100 if m else 0)
assert np.allclose(V, v)
# les étapes changent bien de mode au bon capital
G = np.ones((50, 6)); G[:, 5] = 2; G[:, 0] = 1; ok, V = E.simuler(G, [(5, 0, 0, 0)], 0, 20, np.arange(1)); assert V[0, 0] == 1600
j = pd.bdate_range("1959-01-01", "2026-12-31"); r = np.random.default_rng(0); x = pd.Series(50 * np.exp(np.cumsum(r.normal(.0003, .01, len(j)))), j); o = E.etude(x, pd.Series(4., j)); print(o["politiques"], o["essais"]); print("étapes ok")
for s in (0, .5, .6, 1, 1.5, 2): print("Sharpe", s, [f"{a} ans : {100 * E.plafond(s, a):.3f} %" for a in (5, 10, 20, 30)], "| avec 300 €/mois", [f"{100 * E.plafond(s, a, verse=300):.1f} %" for a in (5, 10, 20, 30)])
