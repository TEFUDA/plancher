"""Le Sceptique : des milliards de techniques cherchées, un seul examen, puis un an de papier avec 100 € par mois. AUCUN ordre réel.

1. Recherche : sur chaque marché, toutes les combinaisons de 1 à 4 signaux, dans 3 modes, avant FIN_RECHERCHE, frais doublés.
2. Examen : la meilleure de chaque marché est jouée UNE fois sur les années suivantes, jamais utilisées pour la choisir.
3. Direct : les reçues sont figées et reçoivent 100 € fictifs par mois, à côté de témoins tirés au sort et du S&P 500.
Les règles sont écrites avant de voir les résultats et ne bougent plus.
"""
import os
if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = str(os.cpu_count())
import json, math, sys, time, datetime as D
import numpy as np, pandas as pd
import monde as W

F = lambda n: os.path.join(os.path.dirname(os.path.abspath(__file__)), n)
ETAT, DATA = "sceptique_etat.json", "sceptique.json"
FIN_RECHERCHE, FIN_EXAMEN = np.datetime64("2023-06-30"), np.datetime64("2026-12-31")
T_ADMIS, T_ESSAI, ECHANGES, VERSEMENT = 3.84, 1.65, 30, 100.   # 3,84 : moins de 5 % de chances qu'UN SEUL des ~816 candidats passe par hasard
MIN_RECHERCHE = 50                                        # allers-retours au minimum pendant la recherche


def combinaisons(S):
    return 3 * sum(math.comb(S, k) for k in range(1, 5))


def chercher(A, K, r, d, f, ct, rng):
    """Toutes les paires de paires d'un coup. Renvoie la meilleure technique (mode, 4 signaux), sa note, et une technique au hasard."""
    S = A.shape[1]; I, J = np.triu_indices(S); cout, fa, fv = 2 * ct[0], ct[1], ct[2]
    x, n = r[d:f], f - d
    G, Q, N = [], [], []
    for M, s, fin in ((A, 1, fa), (K, -1, fv)):
        P = M[d:f][:, I] * M[d:f][:, J]
        jours = P.T @ P
        V = P[1:] * P[:-1]; tour = 2 * (jours - V.T @ V); del V
        y = P * np.abs(x)[:, None]; q = y.T @ y
        y = P * x[:, None]; g = s * (y.T @ P); del y, P
        g -= cout * tour + fin / 252 * jours
        G.append(g); Q.append(q); N.append(tour); del jours
    best, bon, valides = -np.inf, None, []
    for m in range(3):
        g, q, t = (G[0] + G[1], Q[0] + Q[1], N[0] + N[1]) if m == 0 else (G[m - 1], Q[m - 1], N[m - 1])
        mu = g / n
        note = mu / np.sqrt(np.maximum(q / n - mu * mu, 1e-10)) * n ** .5
        note[t < 2 * MIN_RECHERCHE] = -np.inf
        u = int(note.argmax())
        if note.flat[u] > best:
            best = float(note.flat[u]); a, b = divmod(u, len(I)); bon = (m, int(I[a]), int(J[a]), int(I[b]), int(J[b]))
        for u in rng.integers(0, note.size, 400):
            if np.isfinite(note.flat[u]):
                a, b = divmod(int(u), len(I)); valides.append((m, int(I[a]), int(J[a]), int(I[b]), int(J[b]))); break
    return best, bon, valides[int(rng.integers(len(valides)))] if valides else None


def positions(A, K, tech):
    m, *s = tech
    a, k = A[:, s].prod(1), K[:, s].prod(1)
    return (a if m < 2 else 0 * a) - (k if m != 1 else 0 * k)


def jouer(p, r, d, f, ct, fois=1):
    """Gains nets quotidiens entre d et f. Entrée et sortie finales payées."""
    p = p[d:f]; t = np.abs(np.diff(np.r_[0, p])).astype(float)
    if len(p):
        t[-1] += abs(p[-1])
    return p * r[d:f] - fois * ct[0] * t - np.maximum(p, 0) * ct[1] / 252 - np.maximum(-p, 0) * ct[2] / 252, t.sum() / 2


def examiner(p, r, d, f, ct):
    x, n = jouer(p, r, d, f, ct, 2)
    s = lambda v: float(v.mean() / (v.std() + 1e-12) * 252 ** .5)
    c = np.cumprod(1 + x); moitie = len(x) // 2
    o = dict(t=round(float(x.mean() / (x.std() + 1e-12) * len(x) ** .5), 2), sharpe=round(s(x), 2), garder=round(s(r[d:f]), 2), echanges=int(n),
             gain=round(float(c[-1] - 1), 4), chute=round(float((1 - c / np.maximum.accumulate(np.r_[1, c])[1:]).max()), 3))
    for raison, echec in ((f"moins de {ECHANGES} échanges", n < ECHANGES), ("perd de l'argent", x.sum() <= 0), ("perd sur une des deux moitiés", x[:moitie].sum() <= 0 or x[moitie:].sum() <= 0),
                          ("fait moins bien qu'acheter et garder", o["sharpe"] <= o["garder"]), ("pourrait être de la chance", o["t"] < T_ESSAI)):
        if echec:
            return dict(o, verdict="éliminé", raison=raison)
    return dict(o, verdict="admis" if o["t"] >= T_ADMIS else "à l'essai", raison="")


def nom(noms, tech):
    m, *s = tech
    s = list(dict.fromkeys(s)); vrais = [noms[i] for i in s if noms[i] != "toujours"]
    if len(vrais) < len(s):
        m = 1
    return (" + ".join(vrais) or "acheter et garder") + ("" if m == 0 else f" ({W.MODES[m]})")


def recherche(prix, minutes):
    e = json.load(open(F(ETAT))) if os.path.exists(F(ETAT)) else dict(faits={}, depart=None)
    t0 = time.time()
    for s, (dt, O, Hi, B, C, V) in prix.items():
        if s in e["faits"] or e["depart"]:
            continue
        if time.time() - t0 > minutes * 60:
            break
        noms, A, K = W.signaux(O, Hi, B, C, V, dt); r, ct = W.rendements(O, C), W.frais(s)
        d, f = 253, int(np.searchsorted(dt, FIN_RECHERCHE, "right")) - 2     # les 2 derniers jours débordent sur l'examen
        g = min(int(np.searchsorted(dt, FIN_EXAMEN, "right")), len(dt)) - 2
        if f - d < 750 or g - f - 2 < 500:
            e["faits"][s] = None; continue
        note, bon, sort = chercher(A, K, r, d, f, ct, np.random.default_rng(sum(map(ord, s))))
        o = dict(signaux=len(noms))
        for n, t in (("choisi", bon), ("sort", sort)):
            if t:
                o[n] = dict(tech=t, nom=nom(noms, t), **examiner(positions(A, K, t), r, f + 2, g, ct))
        if bon:
            o["note"] = round(note, 2)
        e["faits"][s] = o
        if len(e["faits"]) % 40 == 0:
            print(len(e["faits"]), "marchés", round(time.time() - t0), "s", flush=True)
            json.dump(e, open(F(ETAT), "w"), ensure_ascii=False, separators=(",", ":"))
    if not e["depart"] and all(s in e["faits"] for s in prix):
        e["depart"] = str(D.datetime.now(D.timezone.utc).date())
        v = [(s, o) for s, o in e["faits"].items() if o]
        e["groupes"] = {"Admis": [(s, o["choisi"]["tech"]) for s, o in v if o.get("choisi", {}).get("verdict") == "admis"],
                        "À l'essai": [(s, o["choisi"]["tech"]) for s, o in v if o.get("choisi", {}).get("verdict") == "à l'essai"],
                        "Témoins": [(s, o["sort"]["tech"]) for s, o in v if o.get("sort")]}
    json.dump(e, open(F(ETAT), "w"), ensure_ascii=False, separators=(",", ":"))
    print("sceptique", len([s for s in prix if s in e["faits"]]), "/", len(prix), "départ", e["depart"], {n: len(g) for n, g in e.get("groupes", {}).items()}, round(time.time() - t0), "s")


def epargne(j, depart):
    """100 € le jour du départ, puis le premier jour coté de chaque mois. Renvoie versé, valeur, historique."""
    verse = val = VERSEMENT; mois = pd.Timestamp(depart).to_period("M"); h = []
    for d, x in j.items():
        if d.to_period("M") > mois:
            n = (d.to_period("M") - mois).n; mois = d.to_period("M"); val += n * VERSEMENT; verse += n * VERSEMENT
        val *= max(1 + x, 0); h.append([int(d.timestamp()), round(val, 2), verse])
    return verse, round(val, 2), h


def direct(prix):
    if not os.path.exists(F(ETAT)):
        return
    e = json.load(open(F(ETAT))); v = {s: o for s, o in e["faits"].items() if o}
    ch, so = [o["choisi"] for o in v.values() if "choisi" in o], [o["sort"] for o in v.values() if "sort" in o]
    compte = lambda L: {k: sum(x["verdict"] == k for x in L) for k in ("admis", "à l'essai", "éliminé")}
    raisons = pd.Series([x["raison"] for x in ch if x["raison"]]).value_counts().to_dict()
    S = max([o["signaux"] for o in v.values()], default=0)
    b = dict(t=int(time.time()), depart=e["depart"], marches=len(v), par_marche=combinaisons(S), total=len(v) * combinaisons(S), choisis=compte(ch), hasard=compte(so), raisons={k: int(n) for k, n in raisons.items()}, groupes={}, robots=[])
    if e["depart"]:
        cache, dep = {}, np.datetime64(e["depart"])
        def serie(s, t):
            if s not in prix:
                return None
            dt, O, Hi, B, C, V = prix[s]
            if s not in cache:
                cache[s] = (*W.signaux(O, Hi, B, C, V, dt)[1:], W.rendements(O, C))
            A, K, r = cache[s]; x = int(np.searchsorted(dt, dep, "right")) - 1
            if len(dt) - 1 <= x:
                return None
            p = positions(A, K, t); y = jouer(np.r_[p[x:-1]], r[x:-1], 0, len(dt) - 1 - x, W.frais(s))[0]
            return pd.Series(y, index=pd.DatetimeIndex(dt[x + 1:]))
        for n, L in [*e["groupes"].items(), ("S&P 500", None)]:
            if L is None:
                dt, O, _, _, C, _ = prix["SPY"]; x = int(np.searchsorted(dt, dep, "right")) - 1
                j = [pd.Series(W.rendements(O, C)[x:-1], index=pd.DatetimeIndex(dt[x + 1:]))]; taille = 1
            else:
                taille = len(L); j = []
                for s, t in L:
                    y = serie(s, t)
                    if y is not None:
                        j.append(y)
                    if n != "Témoins":
                        o = v[s]["choisi"]; vs, va, _ = epargne(y, e["depart"]) if y is not None else (VERSEMENT, VERSEMENT, [])
                        b["robots"].append(dict(marche=s, zone=W.MARCHES[s], tech=o["nom"], groupe=n, t=o["t"], sharpe=o["sharpe"], garder=o["garder"], chute=o["chute"], echanges=o["echanges"], verse=vs, vaut=va))
            if not taille:
                b["groupes"][n] = dict(robots=0, verse=0, vaut=0, hist=[]); continue
            m = pd.concat(j).groupby(level=0).sum() / taille if j else pd.Series(dtype=float)
            vs, va, h = epargne(m, e["depart"]); b["groupes"][n] = dict(robots=taille, verse=vs, vaut=va, hist=h)
        b["robots"].sort(key=lambda x: -x["t"]); b["robots"] = b["robots"][:60]
    json.dump(b, open(F(DATA), "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    print("sceptique :", b["total"], "combinaisons, choisis", b["choisis"], "hasard", b["hasard"], b["raisons"], {n: (g["robots"], g["vaut"]) for n, g in b["groupes"].items()})


if __name__ == "__main__":
    P = W.telecharger()
    if len(P) < 300:
        sys.exit("source mondiale incomplète, on réessaiera")
    recherche(P, float(sys.argv[1]) if len(sys.argv) > 1 else 60)
    direct(P)
