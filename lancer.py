"""python3 lancer.py repetition  -> rejoue les années passées puis prépare le départ
   python3 lancer.py             -> rattrape toutes les heures écoulées depuis le dernier passage"""
import json, os, sys, time, datetime as D
import numpy as np
import moteur as M

ici = os.path.dirname(os.path.abspath(__file__))
ETAT, DATA, REP = (os.path.join(ici, f) for f in ("etat.npz", "data.json", "repetition.json"))
ms = lambda *a: int(D.datetime(*a, tzinfo=D.timezone.utc).timestamp() * 1000)


def ecrire(f, o):
    json.dump(o, open(f, "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def repetition(graine=1):
    fin = int(time.time() * 1000) // M.H * M.H
    t0 = time.time()
    T, O, Hi, B, C, trous = M.prix(ms(2021, 6, 1), fin)
    print("prix", O.shape, round(time.time() - t0), "s ; heures manquantes par monnaie",
          dict(zip(M.SYMS, trous.sum(0).tolist())), flush=True)
    X = M.banque(T, Hi, B, C)
    print("indicateurs", round(time.time() - t0), "s", flush=True)
    a = M.Arene(graine)
    a.t = ms(2022, 1, 1)
    annees = [ms(y, 12, 29) for y in (2022, 2023, 2024, 2025)]
    res, k = [], 0
    for _ in a.avancer(T, O, Hi, B, C, X, set(annees)):
        if k:
            res.append(M.bilan(a))
        k += 1
        print("année", k, round(time.time() - t0), "s", flush=True)
    res.append(M.bilan(a))
    for r in res:
        r.pop("equipes")
        d = lambda t: D.datetime.fromtimestamp(t, D.timezone.utc).date()
        print("\n==", d(r["depart"]), "->", d(r["t"]), dict(zip(r["chefs"], r["valeurs"])), "figés", r["fige"], "BTC", r["btc"])
        print("  ", r["mesures"])
        for f in r["familles"]:
            print("  ", f)
        print("   top", [(x["id"], x["sym"], x["lev"], x["E"]) for x in r["top"][:5]])
    return a, res, fin, float(C[-1, 0])


if __name__ == "__main__":
    if sys.argv[1:2] == ["repetition"]:
        autres = []
        for g in (2, 3):                                   # la même histoire avec d'autres robots au départ : stable ou pas ?
            _, r, _, _ = repetition(g)
            autres.append([dict(valeurs=x["valeurs"], fige=x["fige"], btc=x["btc"]) for x in r])
        a, res, fin, btc = repetition(1)
        ecrire(REP, dict(annees=res, autres=autres))
        if not os.path.exists(ETAT):                       # le vrai départ n'a lieu qu'une fois
            a.nouvelle_annee(fin, btc)
            a.sauver(ETAT)
            ecrire(DATA, M.bilan(a))
        sys.exit()
    a = M.Arene.charger(ETAT)
    fin = int(time.time() * 1000) // M.H * M.H
    if fin - M.H <= a.t:
        print("rien de neuf"); sys.exit()
    T, O, Hi, B, C, _ = M.prix((a.t // M.H - 24 * 250) * M.H, fin)
    if not np.isfinite(C[-1]).any():
        sys.exit("prix absents")
    X = M.banque(T, Hi, B, C)
    for _ in a.avancer(T, O, Hi, B, C, X):
        pass
    a.sauver(ETAT)
    b = M.bilan(a)
    ecrire(DATA, b)
    print("à jour", D.datetime.fromtimestamp(b["t"], D.timezone.utc), dict(zip(b["chefs"], b["valeurs"])), "BTC", b["btc"])
