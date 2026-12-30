"""Modèle UFC, sur papier : corrige la cote avec l'écart entre les deux combattants (âge, coups donnés et reçus, niveau Elo, KO subis...).

Réglages FIGÉS le 29/12/2026, appris sur 2013-2024 : ne pas les retoucher selon les résultats.
Historique, marche en avant 2015-2020, 24 h après l'ouverture, au moins 3 bookmakers : 777 paris, +6,9 % ± 5,7 ; à cote égale, sans modèle : -1,3 %.
Fiches : nlbair/ufc-data (CC BY 4.0), combats jusqu'au 10/10/2026. Un combattant absent des fiches : pas de pari."""
import datetime as D, json, math, os, statistics
import moteur as M
ICI = os.path.dirname(os.path.abspath(__file__)); _f = None
def fiches():
    global _f
    if _f is None: _f = json.load(open(os.path.join(ICI, "ufc.json"), encoding="utf-8"))
    return _f

def proba(a, b, p0, jour):
    """Chance de victoire de a, à partir du juste prix p0 et des deux fiches."""
    c = fiches()["coefs"]; an = jour.year + (jour.timetuple().tm_yday - 1) / 365.25; p0 = min(.97, max(.03, p0)); d = lambda k: a[k] - b[k] if a[k] is not None and b[k] is not None else 0
    abs_ = lambda f: math.log(min(1500, max(20, (jour.date() - D.date.fromisoformat(f["der"])).days))); age = lambda f: an - f["ne"] if f["ne"] is not None else None; A, B = age(a), age(b); da = A - B if A is not None and B is not None else 0
    X = {"age": da, "age_vieux": max(0, (A or 0) - 33) - max(0, (B or 0) - 33), "age_fav": da * abs(2 * p0 - 1), "allonge": d("allonge"), "taille": d("taille"), "n": math.log1p(a["n"]) - math.log1p(b["n"]), "abs": abs_(a) - abs_(b),
        "streak": d("serie"), "ko_l": d("ko"), "over": d("sur"), "elo": d("elo") / 400, "classe": a["classe"] - b["classe"], "frappe": d("frappe"), "td": d("td"), "ctrl": d("ctrl"),
        "gaucher": (a["garde"] == "Southpaw") - (b["garde"] == "Southpaw"), "sorti_ko": a["ko_der"] - b["ko_der"]}      # catégorie de poids et débutant : inconnus en direct
    l = math.log(p0 / (1 - p0)); return 1 / (1 + math.exp(-(l * (1 + c["logit_ouverture"]) + sum(c[k] * v for k, v in X.items()))))

def lire(S, k, e, now):
    """Un pari par combat, dès que le modèle voit plus de 2 % de gain à la meilleure cote. Suit aussi le dernier juste prix."""
    import pistes as Z, propline as P
    B = Z.base(S); t = M.lire(e["commence_time"]); h = (t - now).total_seconds() / 3600
    if P.groupe(k) != "MMA" or not .05 < h < 24 * 60: return
    F = fiches()["combattants"]; a, b = F.get(Z.cle(e["home_team"])), F.get(Z.cle(e["away_team"])); N = B.setdefault("ufc", {}); i = "pl-" + str(e["id"]) + "|h2h"
    L = {}
    for l, (o, v) in P.offres(e, "MMA").get(("h2h",), {}).items():
        if now - M.lire(v) < D.timedelta(minutes=30) and len(o) == 2: L[l] = [o[e["home_team"]], o[e["away_team"]]]
    V = {l: o for l, o in L.items() if l not in P.SOCIAUX and .99 < 1 / o[0] + 1 / o[1] < 1.15}
    if len(V) < 3: return
    p0 = statistics.median(M.sans_marge(o)[0] for o in V.values()); x = B["ouverts"].get("ufc modèle#" + i)
    if x:
        x["p1"], x["tp"] = round(p0 if x["rang"] == 0 else 1 - p0, 4), M.iso(now)
        if "fini" not in x and x["livre"] in V: 
            m = round((now - M.lire(x["t"])).total_seconds() / 60)
            if V[x["livre"]][x["rang"]] >= x["cote"] * .98: x["vu"] = m
            else: x["fini"] = m
        return
    N[i] = e["commence_time"]; connus = B.setdefault("ufc_connus", {}); connus[i] = bool(a and b)
    if not a or not b: return
    p = proba(a, b, p0, t); R = [{l: o[r] for l, o in V.items() if Z.reel(l)} for r in (0, 1)]; C = []
    for r, q in ((0, p), (1, 1 - p)):
        O = R[r]
        if not O: continue
        med = statistics.median(O.values()); c = max(v for v in O.values() if v <= 1.15 * med); C.append((c * q - 1, r, q, c))
    if C and max(C)[0] > .02:
        g, r, q, c = max(C)
        if Z.prendre(B, "ufc modèle", i, k, e["commence_time"], r, [e["home_team"], e["away_team"]], V, now, ecart=round(g, 4)): B["ouverts"]["ufc modèle#" + i].update(p0=round(p0 if r == 0 else 1 - p0, 4), p1=round(p0 if r == 0 else 1 - p0, 4), pm=round(q, 4))

def resume(B, now):
    C = B.get("ufc_connus", {}); N = B.get("ufc", {})
    for i in [i for i, t in N.items() if M.lire(t) < now]: N.pop(i); C.pop(i, None)
    return {"combats": len(C), "connus": sum(C.values())}
