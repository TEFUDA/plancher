"""Calcul en bloc = calcul direct ; sur du hasard presque rien ne passe ; une vraie faille plantée est trouvée."""
import numpy as np, pandas as pd, time, os, json, monde as W, sceptique as Q
def faux(g, faille=0., n=3050):
    r = np.random.default_rng(g); d = np.zeros(n); z = r.standard_t(5, n) * .01
    for i in range(n): d[i] = z[i] - .00005 - faille * (np.sign(d[i - 2]) if i > 1 else 0)      # la faille : rebond à deux jours
    C = 50 * np.exp(np.cumsum(d)); O = np.r_[C[0], C[:-1]] * np.exp(r.normal(0, .0005, n))
    return pd.bdate_range(end="2027-01-01", periods=n).to_numpy("datetime64[D]"), O, np.maximum(O, C) * 1.003, np.minimum(O, C) * .997, C, r.lognormal(10, .5, n)
p = faux(1); noms, A, K = W.signaux(*p[1:], p[0]); r = W.rendements(p[1], p[4]); ct = (.0005, .01, .03); f = int(np.searchsorted(p[0], Q.FIN_RECHERCHE)) - 2
t = time.time(); note, bon, sort = Q.chercher(A, K, r, 253, f, ct, np.random.default_rng(0)); print("un marché :", round(time.time() - t, 1), "s", note, Q.nom(noms, bon))
for tech, att in ((bon, note),):
    y, _ = Q.jouer(Q.positions(A, K, tech), r, 253, f, ct, 2); v = y.mean() / y.std() * len(y) ** .5; print("direct", v); assert abs(v - att) < .1
os.chdir("/tmp"); Q.F = lambda n: "/tmp/" + n
for x in (Q.ETAT, Q.DATA):
    if os.path.exists("/tmp/" + x): os.remove("/tmp/" + x)
L = ["SPY"] + [s for s in W.MARCHES if W.MARCHES[s].startswith("Grandes")][:26]
P = {s: faux(100 + i, .007 if i in (3, 4) else 0) for i, s in enumerate(L)}
Q.recherche(P, 60); Q.direct(P); e = json.load(open("/tmp/" + Q.ETAT))
for i, s in enumerate(L):
    o = e["faits"][s]["choisi"]
    if i in (3, 4) or o["verdict"] != "éliminé": print(i, s, e["faits"][s]["note"], o["nom"], o["t"], o["verdict"])
assert sum(e["faits"][s]["choisi"]["verdict"] == "admis" for i, s in enumerate(L) if i not in (3, 4)) == 0
assert all(e["faits"][L[i]]["choisi"]["verdict"] != "éliminé" for i in (3, 4))
e["depart"] = "2026-10-15"; json.dump(e, open("/tmp/" + Q.ETAT, "w")); Q.direct(P); b = json.load(open("/tmp/" + Q.DATA)); g = b["groupes"]["S&P 500"]; assert g["verse"] == 400, g["verse"]; print("épargne mensuelle ok", b["robots"][:1])
