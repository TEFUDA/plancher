"""Vérifie : pas de triche avec le futur, rattrapage identique, et aucun gain sur des prix tirés au hasard."""
import time, warnings, numpy as np, moteur as M
warnings.filterwarnings("ignore")
SEMS = 70
T0 = (1_700_000_000_000 // M.H) * M.H
def faux(n, g=0):
    r = np.random.default_rng(g)
    d = r.standard_t(4, (n, M.NS)) * .006 / 2 ** .5
    C = 100 * np.exp(np.cumsum(d, 0)); O = np.vstack([C[:1], C[:-1]])
    k = np.abs(r.normal(0, .003, C.shape))
    return T0 + M.H * np.arange(n), O, np.maximum(O, C) * (1 + k), np.minimum(O, C) * (1 - k), C
def va(a, D, X):
    for _ in a.avancer(*D, X): pass
    return a
n = SEMS * 168
D = faux(n); X = M.banque(D[0], *D[2:]); deb = int(D[0][30 * 168])
# 1. le passé ne change pas quand on change le futur
k = 60 * 168 + 5
D2 = [x.copy() for x in D]
for x in D2[1:]: x[k:] *= np.random.default_rng(9).uniform(.5, 2, x[k:].shape)
X2 = M.banque(D2[0], *D2[2:])
assert np.allclose(X[:k], X2[:k], atol=1e-4, equal_nan=True); print("futur invisible : ok")
# 2. fenêtre courte = fenêtre longue (indispensable pour les passages horaires)
i0 = n - 24 * 250
X3 = M.banque(D[0][i0:], *[x[i0:] for x in D[2:]])
e = np.nanmax(np.abs(X3[-300:] - X[-300:])); print("écart entre passage court et long :", e); assert e < 1e-3
# 3. hasard pur + rattrapage
t = time.time(); a = M.Arene(5); a.t = deb; a.nouvelle_annee(deb, 100.); va(a, D, X); dt = time.time() - t
b = M.Arene(5); b.t = deb; b.nouvelle_annee(deb, 100.); m = n - 777
va(b, [x[:m] for x in D], X[:m]); b.sauver("/tmp/e.npz"); b = M.Arene.charger("/tmp/e.npz"); va(b, D, X)
assert np.allclose(a.S["E"], b.S["E"], rtol=1e-9) and np.allclose(a.chefs(), b.chefs()); print("arrêt puis rattrapage identique : ok")
B = M.bilan(a); print(round(dt / (n - 30 * 168) * 1000, 2), "ms/heure"); print(dict(zip(M.CHEFS, B["valeurs"])), B["fige"], B["btc"], B["nes"])
for f in B["familles"]: print(f)
# sans évolution, sur trois marchés tirés au hasard : chaque famille doit perdre (les frais)
class Fixe(M.Arene):
    def evoluer(s, t, sem): pass
R = []
for g in (1, 2, 3):
    D = faux(50 * 168, g); X = M.banque(D[0], *D[2:]); c = Fixe(g); d = int(D[0][30 * 168]); c.t = d; c.nouvelle_annee(d, 100.)
    va(c, D, X); R.append([c.S["E"][M.fam == f].mean() for f in range(7)])
R = np.array(R); print("sans évolution, hasard pur :", R.round(1).tolist()); assert (R.mean(0) < 100 + 3 * R.std(0) / 2 ** .5 + 1).all(), "gagner sur du hasard = bug"
import os; print("sauvegarde", os.path.getsize("/tmp/e.npz") // 1024, "Ko")
import json; json.dumps(B, allow_nan=False)
