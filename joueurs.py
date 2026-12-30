"""Paris sur les joueurs, NBA et NHL, sur papier : le bookmaker en retard sur les autres.

Une lecture = tous les matchs d'un sport. Le résultat vient des statistiques officielles du match, jamais d'une estimation.
Un joueur absent des statistiques est compté sans résultat. Le détail reste privé ; seul le bilan est publié."""
import datetime as D, statistics
import moteur as M, propline as P
# marché : statistiques qui peuvent le régler (la première trouvée)
SPORTS = {"basketball_nba": {"player_points": ("points", "pts"), "player_rebounds": ("rebounds", "total_rebounds", "reb"), "player_assists": ("assists", "ast"), "player_threes": ("threes", "threes_made", "three_pointers_made", "fg3m")},
          "hockey_nhl": {"player_shots_on_goal": ("shots_on_goal",), "player_points": ("points_nhl",), "player_goals": ("goals",)}}
NOMS = {"player_points": "points", "player_rebounds": "rebonds", "player_assists": "passes", "player_threes": "paniers à 3 points", "player_shots_on_goal": "tirs cadrés", "player_goals": "buts"}
JEUX = {"prizepicks", "pick6", "sleeper", "parlayplay", "dabble", "dst_propbuilder", "betr", "underdog"}      # pas de vraies cotes face à face
ECART, MAXI = .04, .25
def court(n):
    m = [P_ for P_ in (__import__("pistes").cle(q) for q in (n or "").replace(".", " ").split()) if P_ and P_ not in ("jr", "sr", "ii", "iii", "iv")]
    return m[0][0] + "".join(m[1:]) if len(m) > 1 else "".join(m)

def paires(e, marches, now):
    """{(marché, joueur, ligne): {livre: (cote plus, cote moins)}}"""
    R = {}; nom = {}
    for b in e.get("bookmakers") or []:
        if b["key"] in JEUX or b["key"] in P.SOCIAUX or b["key"] in P.BOURSES: continue
        for m in b["markets"]:
            if m["key"] not in marches or m.get("period") or m.get("team") or m.get("suspended_at"): continue
            for o in m["outcomes"]:
                if o.get("point") is None or not o.get("price") or o["name"] not in ("Over", "Under") or o.get("payout_multiplier") or not o.get("last_seen_at") or now - M.lire(o["last_seen_at"]) > D.timedelta(minutes=20): continue
                i = o.get("player_id") or court(o.get("description")); nom[i] = o.get("description"); R.setdefault((m["key"], i, float(o["point"])), {}).setdefault(b["key"], {})[o["name"]] = P.decimale(o["price"])
    return {k: {b: (o["Over"], o["Under"]) for b, o in v.items() if len(o) == 2 and .99 < 1 / o["Over"] + 1 / o["Under"] < 1.2} for k, v in R.items()}, nom

def juste(L, sauf):
    """Juste prix des autres. Les bookmakers qui affichent exactement la même paire (même fournisseur) ne comptent qu'une fois."""
    U = {o for b, o in L.items() if b != sauf and o != L[sauf]}; pin = L.get("pinnacle") if sauf != "pinnacle" else None
    if len(U) < 4: return None
    F = [M.sans_marge(list(o)) for o in U]; med = [statistics.median(f[r] for f in F) for r in (0, 1)]; return [min(m, q) for m, q in zip(med, M.sans_marge(list(pin)))] if pin else med

def lire(S, api, now, pas=30, garde=170):
    import pistes as Z
    B = Z.base(S); J = B.setdefault("joueurs", {}); n = 0
    for c, MK in SPORTS.items():
        T = [M.lire(t) for t in S.get("comp", {}).get(c, {}).get("prochains", [])]
        if not any(now < t < now + D.timedelta(hours=8) for t in T) or api.reste is not None and api.reste < garde or not Z.du(B, "joueurs " + c, now, pas): continue
        for e in api(f"/sports/{c}/odds?markets=" + ",".join(MK)):
            h = (M.lire(e["commence_time"]) - now).total_seconds() / 3600
            if e.get("live") or not .05 < h < 14: continue
            R, nom = paires(e, MK, now); i = str(e["id"])
            for k, x in J.items():                                  # suivi des paris déjà pris
                if x["id"] != i or x.get("fin"): continue
                L = R.get((x["marche"], x["joueur"], x["ligne"]), {}); m = round((now - M.lire(x["t"])).total_seconds() / 60)
                if x["livre"] in L:
                    f = juste(L, x["livre"])
                    if f: x["p1"], x["tp"] = round(f[x["rang"]], 4), M.iso(now)
                    if "fini" not in x:
                        if L[x["livre"]][x["rang"]] >= x["cote"] * .99: x["vu"] = m
                        else: x["fini"] = m
            best = {}
            for (mk, j, l), L in R.items():
                if len(L) < 5 or f"{i}|{mk}|{j}" in J: continue
                for b, o in L.items():
                    if b == "pinnacle": continue
                    f = juste(L, b)
                    for r in (0, 1):
                        if f and 1.4 <= o[r] <= 3 and ECART < (g := o[r] * f[r] - 1) < MAXI and g > best.get((mk, j), (0,))[0]: best[mk, j] = (g, l, b, r, o[r], f[r], len(L), "pinnacle" in L)
            for (mk, j), (g, l, b, r, o, p, nb, pin) in best.items():
                J[f"{i}|{mk}|{j}"] = {"id": i, "sport": c, "debut": e["commence_time"], "t": M.iso(now), "marche": mk, "joueur": j, "nom": nom[j], "ligne": l, "rang": r, "cote": o, "livre": b, "ecart": round(g, 4), "p0": round(p, 4), "p1": round(p, 4), "nb": nb, "pin": pin, "fr": None}; n += 1
    return n

def regler(S, api, now, maxi=6, garde=90):
    """Statistiques officielles, une lecture par match, environ 4 h après le début."""
    import pistes as Z
    B = Z.base(S); J = B.setdefault("joueurs", {}); att = {}
    for k, x in J.items():
        if not x.get("fin") and now - M.lire(x["debut"]) > D.timedelta(hours=4): att.setdefault((x["sport"], x["id"]), []).append(k)
    for (c, i), K in sorted(att.items(), key=lambda z: J[z[1][0]]["debut"])[:maxi]:
        if api.reste is not None and api.reste < garde: break
        if not Z.du(B, "stats " + i, now, 90): continue
        vieux = now - M.lire(J[K[0]]["debut"]) > D.timedelta(days=2)
        try: s = api(f"/sports/{c}/events/{i}/stats")
        except RuntimeError: s = {}
        V = {}
        for z in s.get("stats") or []:
            if z.get("player_name"): V.setdefault((court(z["player_name"]), z["stat_type"]), []).append(z["stat_value"])
        if (s.get("status") != "final" or len(V) < 40) and not vieux: continue
        types = {t for _, t in V}
        for k in K:
            x = J[k]; t = next((t for t in SPORTS[c][x["marche"]] if t in types), None); v = V.get((court(x["nom"]), t), []) if t else []
            if len(set(v)) == 1: d = (v[0] - x["ligne"]) * (1 if x["rang"] == 0 else -1); y = x["cote"] - 1 if d > 0 else -1.0 if d < 0 else 0.0
            else: y = None        # absent (pas joué, donc remboursé), homonymes ou statistique inconnue : compté sans résultat
            pi = f"joueurs {c.split('_')[1].upper()} {x['marche']}"; x["fin"], x["y"] = M.iso(now), y; noms = [pi] + (["tient joueurs"] if x.get("vu", 0) >= 15 else [])
            for n in noms: Z.ajouter(B["bilan"].setdefault(n, {}), x, y, now)
            Z.ajouter(B.setdefault("livres_j", {}).setdefault(x["livre"], {}), x, y, now)
        B["t"].pop("stats " + i, None)
    vieux = M.iso(now - D.timedelta(days=12)); B["joueurs"] = {k: x for k, x in J.items() if x["debut"] > vieux}

def resume(B):
    J = B.get("joueurs", {}); R = {}
    for k in sorted(set(k for k in B["bilan"] if k.startswith("joueurs ")) | {f"joueurs {x['sport'].split('_')[1].upper()} {x['marche']}" for x in J.values() if not x.get("fin")}):
        R[k] = {**B["bilan"].get(k, {}), "ouverts": sum(not x.get("fin") and k == f"joueurs {x['sport'].split('_')[1].upper()} {x['marche']}" for x in J.values())}
    return R
