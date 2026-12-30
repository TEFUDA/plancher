"""Vérifie l'arène memecoins sur de faux jetons sans aucun avantage : tout le monde doit perdre les frais."""
import numpy as np, memes as M, json, datetime as D, time, os
T0 = 1_800_000_000
# sorties : cas simples
b = lambda *v: [[T0 + 60 * (i + 1), *x, 1] for i, x in enumerate(v)]
g = M.GROK
r = M.sorties(b((1, 1, 1, 1), (1, 1, .5, .5), (.4, .4, .4, .4)), T0); assert abs(r[g] - .4) < 1e-9        # stop -6 % traversé : sortie à 0,40, pas 0,94
r = M.sorties(b((1, 1, 1, 1), (1, 1, .9, .93), (.95, .95, .95, .95)), T0); assert abs(r[g] - .94) < 1e-9
r = M.sorties(b((1, 1, 1, 1), (1, 1, .01, .01)), T0); assert r[g] < .01                                   # plus d'acheteur
assert (M.sorties([], T0) == 1).all()
v = b((1, 1, 1, 1), (1, 1, 1, 1), (1, 10000, 1, 10000), (10000, 10000, 10000, 10000))
assert M.sorties(v, T0, 20000).max() < .01                                                                # réserve vidée : prix fictif, zéro
for x in v: x[5] = 5e6
assert M.sorties(v, T0, 20000).max() > 100                                                                # vraie hausse payée par de vrais acheteurs
rng = np.random.default_rng(0); jetons = {}
def lire(u):
    if u.startswith("new"):
        L = []
        for _ in range(20):
            a = f"P{len(jetons)}"; jetons[a] = NOW
            n = rng.integers(0, 60, 4)
            L.append(dict(attributes=dict(address=a, name="X", pool_created_at=D.datetime.fromtimestamp(NOW - int(rng.integers(30, 3000)), D.timezone.utc).strftime("%FT%TZ"),
                reserve_in_usd=str(rng.lognormal(9.5, 1)), fdv_usd=str(rng.lognormal(10, 1)), transactions=dict(m5=dict(buys=int(n[0]), sells=int(n[1]), buyers=int(n[2]))),
                volume_usd=dict(m5=str(rng.lognormal(7, 1)), m30=str(rng.lognormal(8, 1))), price_change_percentage=dict(m5="3", h1=str(rng.normal(30, 60))))))
        return dict(data=L)
    t = jetons[u.split("/")[1]]
    d = rng.normal(-.05 ** 2 / 2, .05, 250); c = np.exp(np.cumsum(d)); o = np.r_[1, c[:-1]]
    return dict(data=dict(attributes=dict(ohlcv_list=[[t + 60 * i, o[i], max(o[i], c[i]), min(o[i], c[i]), c[i], 1] for i in range(250)])))
m = M.Memes(); m.t0 = T0; m.S["ne"][:] = T0; t = time.time()
for k in range(24 * 2 * 24):
    NOW = T0 + 1800 * k; m.passage(lire, NOW)
    if k == 500: m.sauver("/tmp/m.npz"); m = M.Memes.charger("/tmp/m.npz")
b = m.bilan(); json.dumps(b, allow_nan=False); print(round(time.time() - t), "s", b["compte"], b["valeurs"])
for f in b["familles"]: print({k: f[k] for k in ("nom", "med", "tous", "max", "ordres", "reussite")})
print(b["top"][0]); assert all(f["tous"] < 100 for f in b["familles"]); m.sauver("/tmp/m.npz"); print(os.path.getsize("/tmp/m.npz") // 1024, "Ko")
