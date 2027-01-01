"""Radar : rien ne passe sur du hasard, une vraie configuration plantée est trouvée, et le futur reste invisible."""
import numpy as np, pandas as pd, os, json, monde as W, radar as R
def faux(g, faille, n=3050):
    r = np.random.default_rng(g); d = r.standard_t(5, n) * .01
    for i in range(61, n - 1):
        if faille and d[i - 1] + d[i - 2] + d[i - 3] < -.045: d[i + 1] += .012
    C = 50 * np.exp(np.cumsum(d)); O = np.r_[C[0], C[:-1]]
    return pd.bdate_range(end="2027-01-01", periods=n).to_numpy("datetime64[D]"), O, np.maximum(O, C) * 1.003, np.minimum(O, C) * .997, C, r.lognormal(10, .5, n)
p = faux(1, 0); g, z, b = R.suite(p[1], p[4]); i = 1000; assert abs(g[i] - (p[1][i + 11] / p[1][i + 1] - 1)) < 1e-12 and not b[-11:].any()
n, A, K = W.signaux(*p[1:], p[0]); X = R.cols(n, A, K); assert len(R.liste(n)) == X.shape[1]
for k, (i, c) in enumerate(R.liste(n)):
    if n[i].startswith(R.FILTRES): assert (A[:, i] == K[:, i]).all(), n[i]
    else: assert not (A[:, i] * K[:, i]).any(), n[i]
os.chdir("/tmp"); R.F = lambda n: "/tmp/" + n; R.N_MIN = 1500; L = ["SPY"] + list(W.MARCHES)[::14]
for faille in (0, 1):
    P = {s: faux(50 + k, faille) for k, s in enumerate(L)}
    c, nn, t = R.chercher(P); json.dump(dict(confs=c, noms=nn, testees=t), open("/tmp/" + R.ETAT, "w")); R.passer(P, True); o = json.load(open("/tmp/" + R.DATA))
    print([(x["sens"], x["nom"], x.get("juste"), x.get("t"), x.get("t_exces"), x["raison"]) for x in o["confs"][:3]])
    print({k: {a: v[a] for a in v if a != "hist"} for k, v in o["surf"].items()}); assert faille or o["surf"]["Vague"]["fin"] < 160
    if faille:                                              # la faille plantée est à l'achat : sur ce seul côté, le capital doit monter
        RR = [R.voir((s, p, [x["c"] for x in c])) for s, p in P.items()]; y = R.surfer(P, c, RR, R.FIN, "10 jours", sens=1); print("achat seul", y["fin"], y["reussite"]); assert y["fin"] > 120
    assert (o["recues"] == 0) if not faille else (o["recues"] > 0)
R.passer(P); print("radar ok")
