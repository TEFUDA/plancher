"""La méthode de Loïc, en PAPIER : un actif plat casse, on suit la vague, on coupe au retournement, on prend la suivante.
Plus le capital grossit, plus on ouvre de lignes. 100 € au départ, tout est réinvesti, aucun ordre réel.

Règles fixées avant de voir le moindre résultat :
- plat : l'écart entre plus haut et plus bas des 60 derniers jours est parmi les 25 % les plus étroits de l'année écoulée (vu la veille) ;
- départ : clôture au-dessus du plus haut (achat) ou sous le plus bas (vente) de ces 60 jours ; on entre à l'ouverture du lendemain ;
- sortie : la clôture recule de N fois le mouvement quotidien habituel depuis le meilleur point ; on sort à l'ouverture du lendemain ;
- lignes : 4 au départ, une de plus à chaque +50 % de capital, 30 au maximum.
Quand il y a plus de signaux que de lignes libres, on tire au sort : 20 tirages, pour voir si le résultat tient ou dépend de la chance.
"""
import os
import json, sys, time, datetime as D
import numpy as np, pandas as pd
import monde as W, vent as Z

F = lambda n: os.path.join(os.path.dirname(os.path.abspath(__file__)), n)
SORTIES = {"Coupe vite": 2.5, "Coupe au retournement net": 5., "Laisse courir": 10.}
COTES = {"achat et vente": 0, "achat seul": 1, "dans le sens du vent": 2}
TIRAGES, PLAT = 20, 60
DEBUT = np.datetime64("2016-06-01")


def preparer(prix, vent=None):
    P = {}
    for s, (dt, O, Hi, B, C, V) in prix.items():
        h, b = pd.Series(Hi).rolling(PLAT).max(), pd.Series(B).rolling(PLAT).min()
        large = np.log(h / b); etroit = (large <= large.rolling(252).quantile(.25)).shift(1, fill_value=False).to_numpy()
        haut, bas = h.shift(1).to_numpy(), b.shift(1).to_numpy()
        v = pd.Series(C).pct_change().rolling(PLAT).std().to_numpy()
        with np.errstate(invalid="ignore"):
            sig = np.where(etroit & (C > haut), 1, np.where(etroit & (C < bas), -1, 0))
        sig[~(v > 1e-3)] = 0
        P[s] = dict(ix={d: i for i, d in enumerate(dt.tolist())}, dt=dt, O=O.tolist(), C=C.tolist(), v=v.tolist(), sig=sig, ct=W.frais(s))
    jours = sorted({d for p in P.values() for d in p["ix"]})
    S = {}
    for s, p in P.items():
        for i in np.flatnonzero(p["sig"]):
            S.setdefault(p["dt"][i].tolist(), []).append((s, int(p["sig"][i])))
    if vent is None:
        vj = {}
    else:
        x = vent.vent.reindex(vent.index.union(pd.DatetimeIndex(pd.to_datetime(jours)))).ffill().fillna(0); vj = {d.date(): int(v) for d, v in x.items()}
    return P, jours, {d: sorted(x) for d, x in S.items()}, vj


def lignes(capital):
    return int(min(30, 4 + max(0, np.log(max(capital, 1) / 100) / np.log(1.5))))


def jouer(M, debut, recul, cote, graine, detail=False):
    P, jours, S, vj = M; rng = np.random.default_rng(graine); debut = debut.tolist()
    caisse, pos, T, h, attente, maxl = 100., {}, [], [], [], 4
    for d in jours:
        if d < debut:
            continue
        for s in [s for s, p in pos.items() if p[5]]:       # sorties décidées la veille
            i = P[s]["ix"].get(d)
            if i is None:
                continue
            sens, m, m0, p0, _, _, j, _ = pos.pop(s); c, fa, fv = P[s]["ct"]
            v = max(m * (1 + sens * (P[s]["O"][i] / p0 - 1)) * (1 - c) - m * j / 252 * (fa if sens > 0 else fv), 0.)
            caisse += v; T.append((v / m0 - 1, j, s, sens, str(d)))
        total = caisse + sum(p[7] for p in pos.values()); n = lignes(total); maxl = max(maxl, n)
        if len(pos) < n and attente:
            for k in rng.permutation(len(attente)):
                s, sens = attente[k]; i = P[s]["ix"].get(d)
                if i is None or s in pos or len(pos) >= n:
                    continue
                m0 = min(total / n, caisse)
                if m0 < 1:
                    break
                caisse -= m0; m = m0 * (1 - P[s]["ct"][0]); p0 = P[s]["O"][i]
                pos[s] = [sens, m, m0, p0, p0, False, 0, m]
        for s, p in pos.items():
            i = P[s]["ix"].get(d)
            if i is None:
                continue
            c = P[s]["C"][i]; p[6] += 1; p[7] = max(p[1] * (1 + p[0] * (c / p[3] - 1)), 0.)
            p[4] = max(p[4], c) if p[0] > 0 else min(p[4], c)
            p[5] = p[0] * (c / p[4] - 1) < -recul * P[s]["v"][i] or p[7] <= 0 or (cote == 2 and vj.get(d, 0) == -p[0])
        attente = [x for x in S.get(d, []) if not cote or x[1] == (vj.get(d, 0) if cote == 2 else 1)]
        h.append((d, caisse + sum(p[7] for p in pos.values())))
    v = np.array([x for _, x in h] or [100.]); t = np.array([x[0] for x in T] or [0.])
    o = dict(fin=float(v[-1]), trades=len(T), reussite=float((t > 0).mean()), gain=float(t[t > 0].mean()) if (t > 0).any() else 0., perte=float(t[t <= 0].mean()) if (t <= 0).any() else 0.,
             chute=float((1 - v / np.maximum.accumulate(np.r_[100., v])[1:]).max()), duree=float(np.mean([x[1] for x in T])) if T else 0., lignes=maxl)
    if detail:
        o["hist"] = h; o["tops"] = sorted(T, reverse=True)[:5]; o["ouvertes"] = [(s, p[0], round(p[7] / p[2] - 1, 4), p[6]) for s, p in pos.items()]
    return o


def resume(M, debut):
    R = []
    for n, r in SORTIES.items():
        for c, k in COTES.items():
            if k == 2 and not M[3]:
                continue
            L = [jouer(M, debut, r, k, g) for g in range(TIRAGES)]; f = sorted(x["fin"] for x in L); m = lambda a: round(float(np.median([x[a] for x in L])), 4)
            R.append(dict(nom=n, cote=c, fin=round(float(np.median(f)), 2), pire=round(f[0], 2), mieux=round(f[-1], 2), **{a: m(a) for a in ("trades", "reussite", "gain", "perte", "chute", "duree", "lignes")}))
    return R


def sp(prix, debut):
    dt, O, _, _, C, _ = prix["SPY"]; i = int(np.searchsorted(dt, debut, "right"))
    return round(float(100 * C[-1] / O[i]), 2) if i < len(O) else 100.


def passer(prix, examen=False):
    dt, C = prix["SPY"][0], prix["SPY"][4]; vent = Z.actuel(pd.Series(C, index=pd.DatetimeIndex(dt)))
    if vent is None and not examen:
        print("vague : données de la Fed indisponibles, suivi reporté"); return
    M = preparer(prix, vent)
    if examen or not os.path.exists(F("vague_etat.json")):
        e = dict(depart=str(D.datetime.now(D.timezone.utc).date()), passe=resume(M, DEBUT), sp=sp(prix, DEBUT), debut=str(DEBUT), fin=str(prix["SPY"][0][-1]), marches=len(prix), signaux=sum(len(x) for x in M[2].values()))
        # les mêmes règles sur chaque moitié : une méthode solide ne dépend pas d'une seule bonne période
        mi = np.datetime64("2021-09-01"); e["recent"] = resume(M, mi); e["sp_recent"] = sp(prix, mi); e["mi"] = str(mi)
        try:
            import yfinance as yf
            x = yf.download("^GSPC", start="1955-01-01", progress=False, auto_adjust=True)["Close"]; x = x.iloc[:, 0] if getattr(x, "ndim", 1) > 1 else x
            x.index = pd.DatetimeIndex(x.index).tz_localize(None); e["siecle"] = Z.siecle(x.dropna(), Z.taux3mois(), Z.dbnomics("H6_H6_M2/M2.M"))
            for n, v in e["siecle"].items():
                print("   siècle", n, v)
        except Exception:
            import traceback; traceback.print_exc()
        json.dump(e, open(F("vague_etat.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    e = json.load(open(F("vague_etat.json"))); dep = np.datetime64(e["depart"])
    s = jouer(M, dep + 1, SORTIES["Coupe au retournement net"], 0, 0, True)
    o = dict(e, t=int(time.time()), direct=resume(M, dep + 1), sp_direct=sp(prix, dep), ouvertes=s["ouvertes"][:30], vent=None if vent is None else {k: int(v) for k, v in vent.iloc[-1].items()})
    json.dump(o, open(F("vague.json"), "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    for k in ("passe", "recent"):
        print("vague", k, "S&P", e["sp" if k == "passe" else "sp_recent"])
        for x in e[k]:
            print("   vague", x)


if __name__ == "__main__":
    P = W.telecharger()
    if len(P) < 300:
        sys.exit("source mondiale incomplète")
    passer(P, True)
