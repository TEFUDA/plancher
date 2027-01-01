"""Radar de configurations, en PAPIER : « dans cette situation, que se passe-t-il ensuite ? », tous marchés confondus.

Une configuration = 1 à 3 conditions vraies en même temps. On mesure les HORIZON jours suivants, entrée à l'ouverture du lendemain.
Recherche avant le 30/06/2023, puis un seul examen sur les années suivantes. Les alertes du jour sont notées puis vérifiées, ratées comprises.
"""
import os
if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
import json, sys, time, datetime as D
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import monde as W

F = lambda n: os.path.join(os.path.dirname(os.path.abspath(__file__)), n)
ETAT, DATA = "radar_etat.json", "radar.json"
FIN, HORIZON, FORT = np.datetime64("2023-06-30"), 10, 1.5   # « grosse montée » : plus de 1,5 fois le mouvement habituel sur 10 jours
GARDES, T_RECU, N_MIN = 30, 3.14, 4000                      # 30 à l'achat, 30 à la vente ; 3,14 : seuil anti-chance pour 60 examens


FILTRES = ("marché", "volume", "mouvement", "près", "loin", "au-dessus", "sous", "décidé", "tournant", "novembre", "mai à")
def liste(noms):
    return [(i, c) for i, x in enumerate(noms) if x != "toujours" for c in ((0,) if x.startswith(FILTRES) else (0, 1))]


def suite(O, C):
    """Ce qui se passe après chaque clôture t : gain de l'ouverture t+1 à l'ouverture t+1+H, et ce gain rapporté à l'agitation du moment."""
    n = len(O); g = np.full(n, np.nan); g[:n - HORIZON - 1] = O[HORIZON + 1:] / O[1:n - HORIZON] - 1
    v = pd.Series(C).pct_change().rolling(60).std().to_numpy() * HORIZON ** .5
    with np.errstate(all="ignore"):
        z = g / v
    bon = np.isfinite(z) & (v > 1e-3); bon[:252] = False
    return np.clip(np.where(bon, g, 0), -.6, .6), np.clip(np.where(bon, z, 0), -4, 4), bon


def cols(noms, A, K):
    return np.stack([(A if c == 0 else K)[:, i] for i, c in liste(noms)], 1).astype(np.float32)


def compter(a):
    s, (dt, O, Hi, B, C, V) = a
    noms, A, K = W.signaux(O, Hi, B, C, V, dt); X = cols(noms, A, K); g, z, bon = suite(O, C)
    f = int(np.searchsorted(dt, FIN, "right")) - HORIZON - 2
    u = np.flatnonzero(bon[:max(f, 0)])
    if len(u) < 500:
        return None
    X, z = X[u], (z[u] - z[u].mean()).astype(np.float32)     # on retire la dérive propre au marché
    I, J = np.triu_indices(X.shape[1]); P = X[:, I] * X[:, J]
    return P.T @ X, (P * z[:, None]).T @ X


def voir(a):
    """Tous les moments où les configurations choisies sont apparues pendant l'examen, et celles actives aujourd'hui."""
    s, (dt, O, Hi, B, C, V), confs = a
    noms, A, K = W.signaux(O, Hi, B, C, V, dt); X = cols(noms, A, K); g, z, bon = suite(O, C); cout = 2 * W.frais(s)[0]
    d = int(np.searchsorted(dt, FIN, "right")); bon[:d] = False; base = np.flatnonzero(bon); out = []
    for c in confs:
        p = X[:, c].prod(1) > 0; u = np.flatnonzero(p & bon)
        debut = np.flatnonzero(p & ~np.r_[False, p[:-1]])   # le jour où la configuration s'allume
        out.append((dt[u], g[u], z[u], bool(p[-1]), dt[debut[debut >= d]]))
    return s, out, (dt[base], g[base], z[base]), cout, str(dt[-1]), float(C[-1])


def t_dates(dates, x):
    """Note anti-chance : des dizaines de marchés bougent ensemble et les fenêtres se chevauchent, donc on compte les périodes, pas les cas."""
    jours = np.asarray(dates, "datetime64[D]").astype(int); b = pd.Series(x).groupby(jours // 28).mean()
    return float(b.mean() / (b.std() + 1e-12) * len(b) ** .5) if len(b) > 8 else 0.


def chercher(prix):
    N = Z = None; t0 = time.time()
    noms = W.signaux(*next(iter(prix.values()))[1:], next(iter(prix.values()))[0])[0]; L = liste(noms)
    L_ = list(prix.items())
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for k in range(0, len(L_), 40):                     # par paquets, pour ne pas saturer la mémoire
            for r in ex.map(compter, L_[k:k + 40]):
                if r:
                    N, Z = (r[0].astype(np.float64), r[1].astype(np.float64)) if N is None else (N + r[0], Z + r[1])
    I, J = np.triu_indices(len(L)); m = np.where(N >= N_MIN, Z / np.maximum(N, 1), 0); note = m * np.sqrt(N)
    confs = []
    for sens in (1, -1):
        pris = []
        for u in np.argsort(-sens * note, axis=None)[:200000]:
            a, b = divmod(int(u), len(L)); c = frozenset((int(I[a]), int(J[a]), b))
            if sens * note.flat[u] <= 0 or len(pris) == GARDES:
                break
            if all(len(c & q) <= 1 for q in pris):
                pris.append(c)
        confs += [dict(sens=sens, c=sorted(c)) for c in pris]
    print("radar : configurations", int((N >= N_MIN).sum()), "retenues", len(confs), round(time.time() - t0), "s", flush=True)
    return confs, [f"{noms[i]}" + ("" if noms[i].startswith(FILTRES) else (" ↑" if c == 0 else " ↓")) for i, c in L], int((N >= N_MIN).sum())


STYLES = {"Vague": "sortie seulement quand la vague se retourne", "Vague à l'achat": "pareil, sans jamais vendre à découvert", "10 jours": "sortie au bout de 10 jours", "Petit gain": "encaisse vite, ne coupe jamais une perte"}


def surfer(prix, confs, R, debut, style, places=10, sens=0):
    """Un seul capital de 100 €, réinvesti, 10 trades au plus à la fois. Choix des configurations fait avant le 30/06/2023, donc rien n'est flatté."""
    if style == "Vague à l'achat":
        style, sens = "Vague", 1
        nomstyle = "Vague à l'achat"
    else:
        nomstyle = style
    entrees = {}
    for s, out, *_ in R:
        for k, c in enumerate(confs):
            if sens and c["sens"] != sens:
                continue
            for d in out[k][4]:
                if d >= debut:
                    entrees.setdefault(d, []).append((k % GARDES, c["sens"], s))
    ix, vol = {}, {}
    for s, (dt, O, _, _, C, _) in prix.items():
        ix[s] = {d: i for i, d in enumerate(dt)}; vol[s] = pd.Series(C).pct_change().rolling(60).std().to_numpy()
    jours = sorted({d for s in prix for d in prix[s][0][np.searchsorted(prix[s][0], debut):]})
    caisse, pos, trades, h, attente = 100., {}, [], [], []
    def vaut(p, prix_):
        return max(p["mise"] * (1 + p["sens"] * (prix_ / p["p0"] - 1)), 0.)
    for d in jours:
        for s in list(pos):                                 # ordres décidés la veille, exécutés à l'ouverture
            p, i = pos[s], ix[s].get(d)
            if i is None:
                continue
            p["j"] += 1
            if p["sortir"]:
                cout, fa, fv = W.frais(s); v = vaut(p, prix[s][1][i]) * (1 - cout) - p["mise"] * p["j"] / 252 * (fa if p["sens"] > 0 else fv)
                v = max(v, 0.); caisse += v; trades.append(v / p["mise0"] - 1); del pos[s]
        total = caisse + sum(p["val"] for p in pos.values())
        reste = []
        for a in attente:
            k, cote, s, age = a; i = ix[s].get(d)
            if i is None:
                if age < 3: reste.append((k, cote, s, age + 1))
                continue
            if s in pos or len(pos) >= places or not np.isfinite(vol[s][i - 1]) or vol[s][i - 1] < 1e-3:
                continue
            m = min(total / places, caisse)
            if m < .5:
                continue
            caisse -= m; m1 = m * (1 - W.frais(s)[0]); p0 = prix[s][1][i]
            pos[s] = dict(sens=cote, mise=m1, mise0=m, p0=p0, haut=p0, v=vol[s][i - 1], j=0, sortir=False, val=m1)
        for s, p in pos.items():
            i = ix[s].get(d)
            if i is None:
                continue
            c = prix[s][4][i]; p["val"] = vaut(p, c); p["haut"] = max(p["haut"], c) if p["sens"] > 0 else min(p["haut"], c)
            if style == "Vague":
                p["sortir"] = p["sens"] * (c / p["haut"] - 1) < -5 * p["v"]
            elif style == "10 jours":
                p["sortir"] = p["j"] >= HORIZON - 1
            else:
                p["sortir"] = p["sens"] * (c / p["p0"] - 1) > 1.5 * p["v"] + 2 * W.frais(s)[0] or p["j"] >= 250
            p["sortir"] |= p["val"] <= 0
        attente = reste + [(k, cote, s, 0) for k, cote, s in sorted(entrees.get(d, []))]
        h.append((d, caisse + sum(p["val"] for p in pos.values())))
    v = np.array([x for _, x in h]); t = np.array(trades + [p["val"] / p["mise0"] - 1 for p in pos.values()])
    pas = max(1, len(h) // 150)
    return dict(desc=STYLES[nomstyle], fin=round(float(v[-1]), 2) if len(v) else 100., trades=len(t), reussite=round(float((t > 0).mean()), 4) if len(t) else None,
                gain=round(float(t[t > 0].mean()), 4) if (t > 0).any() else None, perte=round(float(t[t <= 0].mean()), 4) if (t <= 0).any() else None, pire=round(float(t.min()), 4) if len(t) else None,
                chute=round(float((1 - v / np.maximum.accumulate(np.r_[100., v])[1:]).max()), 4) if len(v) else 0., ouverts=len(pos),
                hist=[[int(d.astype("datetime64[s]").astype(int)), round(float(x), 2)] for d, x in h[::pas] + h[-1:]])


def passer(prix, examen=False):
    e = json.load(open(F(ETAT))); confs = e["confs"]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        R = list(ex.map(voir, [(s, p, [c["c"] for c in confs]) for s, p in prix.items()], chunksize=8))
    if examen:
        bd, bg, bz = (np.concatenate([r[2][k] for r in R]) for k in range(3))
        e["base"] = dict(n=len(bg), monte=round(float((bg > 0).mean()), 4), fort=round(float((bz > FORT).mean()), 4), chute=round(float((bz < -FORT).mean()), 4), gain=round(float(bg.mean()), 5))
        jour = pd.Series(bg).groupby(bd).mean()              # ce qu'ont fait tous les marchés aux mêmes dates
        for k, c in enumerate(confs):
            d = np.concatenate([r[1][k][0] for r in R]); g = np.concatenate([r[1][k][1] for r in R]); z = np.concatenate([r[1][k][2] for r in R])
            co = np.concatenate([np.full(len(r[1][k][0]), r[3]) for r in R]); s = c["sens"]
            if len(g) < 200:
                c.update(n=len(g), recu=False, raison="trop rare"); continue
            net = s * g - co; exces = s * (g - jour.reindex(d).to_numpy()) - co
            c.update(n=len(g), marches=sum(len(r[1][k][0]) > 0 for r in R), juste=round(float((s * g > 0).mean()), 4), fort=round(float((s * z > FORT).mean()), 4), contre=round(float((s * z < -FORT).mean()), 4),
                     net=round(float(net.mean()), 5), t=round(t_dates(d, net), 2), t_exces=round(t_dates(d, exces), 2))
            c["raison"] = "perd après frais" if net.mean() <= 0 else "pas mieux que le marché aux mêmes dates" if exces.mean() <= 0 or c["t_exces"] < 1.65 else "pourrait être de la chance" if min(c["t"], c["t_exces"]) < T_RECU else ""
            c["recu"] = not c["raison"]; c["essai"] = c["raison"] == "pourrait être de la chance"
        e["surf"] = {n: surfer(prix, confs, R, FIN, n) for n in STYLES}
        dt, O = prix["SPY"][:2]; i = int(np.searchsorted(dt, FIN, "right")); e["surf_sp"] = round(float(100 * O[-1] / O[i]), 2)
        print("surf", {n: {k: x[k] for k in x if k != "hist"} for n, x in e["surf"].items()}, "S&P", e["surf_sp"], flush=True)
        e["depart"] = str(D.datetime.now(D.timezone.utc).date()); e["alertes"] = []
    # alertes du jour, puis vérification dix jours de bourse plus tard
    fait = {(a["s"], a["k"], a["d"]) for a in e["alertes"]}; dernier = {(a["s"], a["k"]): a["d"] for a in e["alertes"] if "gain" not in a}
    for s, out, _, cout, jour, _ in R:
        for k, c in enumerate(confs):
            if (c.get("recu") or c.get("essai")) and out[k][3] and (s, k) not in dernier and (s, k, jour) not in fait:
                e["alertes"].append(dict(s=s, k=k, d=jour))
    for a in e["alertes"]:
        if "gain" not in a and a["s"] in prix:
            dt, O = prix[a["s"]][:2]; i = int(np.searchsorted(dt, np.datetime64(a["d"])))
            if i + 1 + HORIZON < len(O):
                a["gain"] = round(float(confs[a["k"]]["sens"] * np.clip(O[i + 1 + HORIZON] / O[i + 1] - 1, -.6, .6) - 2 * W.frais(a["s"])[0]), 5)
    json.dump(e, open(F(ETAT), "w"), ensure_ascii=False, separators=(",", ":"))
    fini = [a for a in e["alertes"] if "gain" in a]; nomc = lambda c: " + ".join(e["noms"][i] for i in c["c"])
    act = sorted([a for a in e["alertes"] if "gain" not in a], key=lambda a: (a["d"], confs[a["k"]].get("t_exces", 0)), reverse=True)
    vif = {n: surfer(prix, confs, R, np.datetime64(e["depart"]), n) for n in STYLES}
    o = dict(surf=e["surf"], surf_sp=e["surf_sp"], surf_direct=vif, t=int(time.time()), depart=e["depart"], testees=e["testees"], base=e["base"], horizon=HORIZON, recues=sum(bool(c.get("recu")) for c in confs), essai=sum(bool(c.get("essai")) for c in confs),
             confs=[dict(c, nom=nomc(c)) for c in sorted(confs, key=lambda c: (-bool(c.get("recu")), -c.get("t_exces", -9)))],
             actives=[dict(marche=a["s"], zone=W.MARCHES[a["s"]], jour=a["d"], sens=confs[a["k"]]["sens"], nom=nomc(confs[a["k"]]), juste=confs[a["k"]]["juste"], recu=bool(confs[a["k"]].get("recu"))) for a in act[:60]],
             n_actives=len(act), finies=len(fini), justes=sum(a["gain"] > 0 for a in fini), gain=round(float(np.mean([a["gain"] for a in fini])), 5) if fini else None)
    json.dump(o, open(F(DATA), "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    print("radar : reçues", o["recues"], "à l'essai", o["essai"], "base", o["base"], "actives", o["n_actives"], "vérifiées", o["finies"], o["justes"])


if __name__ == "__main__":
    P = W.telecharger()
    if len(P) < 300:
        sys.exit("source mondiale incomplète")
    c, n, t = chercher(P); json.dump(dict(confs=c, noms=n, testees=t), open(F(ETAT), "w"), ensure_ascii=False); passer(P, True)
