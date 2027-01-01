"""De 100 € à 1 million par étapes, en PAPIER : plus ou moins de levier selon le capital atteint.

1. Le plafond théorique : la meilleure probabilité qu'AUCUNE stratégie ne peut dépasser, selon sa qualité (ratio de Sharpe) et le temps.
2. L'histoire : toutes les stratégies à 4 étapes, lancées chaque mois depuis 1961 sur l'indice américain, choisies sur les départs anciens puis vérifiées sur les récents.
"""
import itertools, json, os, sys
from statistics import NormalDist
import numpy as np, pandas as pd
import vent as Z

F = lambda n: os.path.join(os.path.dirname(os.path.abspath(__file__)), n)
BUT, PALIERS = 1e6, (1e3, 1e4, 1e5)                       # étapes : moins de 1 000, 10 000, 100 000, puis au-delà
MODES = [("garder", 1), ("garder", 2), ("garder", 3), ("tendance", 1), ("tendance", 2), ("tendance", 3)]
VERSES, DUREES = (0, 100, 300, 500), (10, 20, 30)
N = NormalDist()


def plafond(sharpe, ans, depart=100., verse=0., r=.03):
    """Probabilité maximale d'atteindre BUT (Browne, 1999) : mises ajustées en continu selon le capital et le temps restant, sans frais ni limite de levier."""
    dispo = depart + verse * 12 * (1 - np.exp(-r * ans)) / r
    p = dispo * np.exp(r * ans) / BUT
    return 1. if p >= 1 else N.cdf(N.inv_cdf(p) + sharpe * ans ** .5)


def mensuels(cours, taux):
    """Gains mensuels de chaque mode, frais, coût du levier et dividendes estimés compris. Décision la veille."""
    t = (cours / cours.rolling(200).mean() - 1 > 0)[cours.index >= "1961-01-01"]; c = cours.reindex(t.index)
    g = (c.pct_change() + .025 / 252).shift(-2).dropna(); p = t.reindex(g.index).astype(float); f = (Z.sur(taux, g.index, 2) / 100 / 252).fillna(0)
    o = {}
    for m, L in MODES:
        q = p if m == "tendance" else p * 0 + 1
        x = q * (L * g - (L - 1) * (f + .01 / 252) - (.009 / 252 if L > 1 else 0)) + (1 - q) * f - q.diff().abs().fillna(0) * L * .0005
        o[(m, L)] = (1 + x.clip(lower=-1)).groupby(x.index.to_period("M")).prod()
    return pd.DataFrame(o)


def simuler(G, politiques, verse, mois, departs):
    """G : mois x modes. Renvoie la réussite et le capital final pour chaque politique (lignes) et chaque départ (colonnes)."""
    P = np.array(politiques); k, s = len(P), len(departs); V = np.full((k, s), 100.); ok = np.zeros((k, s), bool); lig = np.arange(k)[:, None]
    for m in range(mois):
        e = np.digitize(V, PALIERS); V = V * G[(departs + m)[None, :], P[lig, e]] + (verse if m else 0)
        ok |= V >= BUT
    return ok, V


def nom(p):
    return " → ".join(("indice" if MODES[i][0] == "garder" else "tendance") + f" ×{MODES[i][1]}" for i in p)


def etude(cours, taux):
    R = mensuels(cours, taux); G = R.to_numpy(); n = len(G); pol = list(itertools.product(range(len(MODES)), repeat=4)); L = []
    for ans in DUREES:
        mois = ans * 12; D = np.arange(0, n - mois + 1); mi = len(D) // 2
        for v in VERSES:
            ok, V = simuler(G, pol, v, mois, D)
            a = ok[:, :mi].mean(1) + 1e-6 * np.log(np.maximum(np.median(V[:, :mi], 1), 1)); i = int(a.argmax())   # choix sur les départs anciens seulement
            s = pol.index((0,) * 4)
            L.append(dict(ans=ans, verse=v, politique=nom(pol[i]), avant=round(float(ok[i, :mi].mean()), 4), apres=round(float(ok[i, mi:].mean()), 4), median=round(float(np.median(V[i, mi:])), 0), bas=round(float(np.quantile(V[i, mi:], .1)), 0),
                          simple=round(float(ok[s, mi:].mean()), 4), simple_median=round(float(np.median(V[s, mi:])), 0), depose=100 + v * (mois - 1), departs=len(D), record=round(float(V[:, mi:].max()), 0) if v == 0 else None))
    T = [dict(sharpe=s, **{f"{v}_{a}": round(plafond(s, a, verse=v), 6) for v in (0, 300) for a in (5, 10, 20, 30)}) for s in (0., .5, 1., 1.5, 2.)]
    return dict(histoire=L, plafond=T, politiques=len(pol), essais=int(len(pol) * sum(n - a * 12 + 1 for a in DUREES) * len(VERSES)), debut=str(R.index[0]), fin=str(R.index[-1]))


if __name__ == "__main__":
    import yfinance as yf
    x = yf.download("^GSPC", start="1955-01-01", progress=False, auto_adjust=True)["Close"]; x = x.iloc[:, 0] if getattr(x, "ndim", 1) > 1 else x
    x.index = pd.DatetimeIndex(x.index).tz_localize(None); t = Z.taux3mois()
    if t is None or len(x) < 15000:
        sys.exit("données absentes")
    o = etude(x.dropna(), t); json.dump(o, open(F("etapes.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("étapes", o["politiques"], o["essais"], o["debut"], o["fin"])
    for y in o["histoire"] + o["plafond"]:
        print("étapes", y)
