"""Carnet des ouvertures : qui publie sa cote en premier, dans quel sport, et de combien elle est fausse face au juste prix final.

C'est notre donnée à nous : personne ne la donne gratuitement. Le détail reste privé, seul le bilan par bookmaker est publié."""
import datetime as D, statistics
import moteur as M, propline as P

def noter(S, k, e, now):
    """Pour chaque match : la première cote vue chez les 8 premiers bookmakers, puis le dernier juste prix avant le début."""
    t = M.lire(e["commence_time"]); h = (t - now).total_seconds() / 3600
    if not 0 < h < 24 * 45 or e.get("live"): return
    C = S.setdefault("carnet", {}); i = str(e["id"]); L = {}
    for (m, *_), O in P.offres(e, P.groupe(k)).items():
        if m != "h2h": continue
        for b, (o, v) in O.items():
            if b not in P.SOCIAUX and now - M.lire(v) < D.timedelta(minutes=30): L[b] = [o.get(n) for n in (e["home_team"], e["away_team"], "Draw") if n in o]
    if not L: return
    n = statistics.mode(len(o) for o in L.values()); L = {b: o for b, o in L.items() if len(o) == n and .99 < sum(1 / c for c in o) < 1.3}
    if not L: return
    if i not in C:
        if len(L) > 8: return                       # déjà publié partout : l'ouverture est ratée, on ne la devine pas
        C[i] = {"k": k, "d": e["commence_time"], "o": {}}
    x = C[i]
    for b, o in L.items():
        if b not in x["o"] and len(x["o"]) < 8: x["o"][b] = [round(h, 1), o]
    if len(L) >= 5:
        F = [M.sans_marge(o) for o in L.values()]; x["f"] = [round(statistics.median(f[r] for f in F), 4) for r in range(n)]; x["fh"] = round(h, 1)

def clore(S, now):
    """Match commencé : on mesure l'erreur de chaque ouverture (meilleur côté, cote d'ouverture x juste prix final - 1)."""
    C = S.get("carnet", {}); B = S.setdefault("carnet_bilan", {})
    for i, x in list(C.items()):
        if M.lire(x["d"]) > now: continue
        if x.get("f") and x["fh"] < 5:
            for r, (b, (h, o)) in enumerate(x["o"].items()):
                if len(o) != len(x["f"]) or h - x["fh"] < 2: continue
                g = max(c * f - 1 for c, f in zip(o, x["f"])); z = B.setdefault(P.groupe(x["k"]) or "?", {}).setdefault(b, [0, 0.0, 0, 0]); z[0] += 1; z[1] = round(z[1] + abs(M.sans_marge(o)[0] - x["f"][0]), 4); z[2] += g > .02; z[3] += r == 0
        del C[i]

def resume(S):
    """{sport: [matchs suivis, [[bookmaker, n, erreur moyenne en points, part d'ouvertures battues de plus de 2 %, fois premier]...]]}"""
    N = {}; R = {}
    for x in S.get("carnet", {}).values(): g = P.groupe(x["k"]); N[g] = N.get(g, 0) + 1
    for g in set(N) | set(S.get("carnet_bilan", {})):
        B = S.get("carnet_bilan", {}).get(g, {}); R[g] = [N.get(g, 0), sorted(([b, n, round(100 * e / n, 1), round(100 * p / n), f] for b, (n, e, p, f) in B.items() if n >= 20), key=lambda z: -z[3])[:15]]
    return R
