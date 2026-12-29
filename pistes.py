"""Pistes trouvées dans l'historique, suivies en direct sur papier : rien n'est joué. Chaque pari note la cote vraiment affichée.

retard    tous les sports : la mine du football (voir retard())
absences  NBA : un titulaire vient d'être déclaré absent -> l'adversaire, à la meilleure cote encore affichée
mitemps   NBA : le total en direct à la pause est au moins 14 points sous celui d'avant-match -> moins de points
fatigue   NHL : l'équipe à domicile a joué une prolongation la veille -> le visiteur
favoris   basket universitaire (cote < 1,50) et MMA (cote < 1,25) -> le favori, à la meilleure cote
Le détail reste dans le dossier privé ; seul le bilan est publié."""
import datetime as D, json, math, os, re, statistics, unicodedata
import moteur as M, propline as P
ICI = os.path.dirname(os.path.abspath(__file__)); NOMS = ("absences", "mitemps", "fatigue", "favoris")
FAV = {"basketball_ncaab": 1.5, "mma": 1.25}
def base(S): return S.setdefault("pistes", {"ouverts": {}, "bilan": {}, "bless": None, "prolong": {}, "total": {}, "vus": {}, "mots": {}})
def reel(b): return b != "pinnacle" and b not in P.BOURSES and b not in P.SOCIAUX
def cle(n): return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower())
_min = None
def minutes(n):
    global _min
    if _min is None:
        f = os.path.join(ICI, "minutes_nba.json"); _min = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    return _min.get(cle(n), 0)

def prendre(B, piste, i, ligue, debut, rang, noms, livres, now, **plus):
    """Un pari de papier par piste et par match, à la meilleure cote affichée à cet instant (un vrai bookmaker, pas Pinnacle ni une bourse)."""
    k = f"{piste}#{i}"; O = {b: o[rang] for b, o in livres.items() if reel(b) and len(o) == len(noms)}
    if k in B["ouverts"] or k in B["vus"] or not O: return False
    m = max(O.values()); med = statistics.median(O.values())
    if len(O) >= 3 and m > 1.15 * med: O = {b: c for b, c in O.items() if c <= 1.15 * med}; m = max(O.values())       # une cote très au-dessus des autres est une erreur d'affichage
    pin = livres.get("pinnacle"); fr = [c for b, c in O.items() if b in P.FR]
    B["ouverts"][k] = {"piste": piste, "id": i, "ligue": ligue, "debut": debut, "t": M.iso(now), "rang": rang, "choix": noms[rang], "cote": m, "livre": max(O, key=O.get), "mediane": round(med, 3), "nb": len(O),
        "fr": max(fr) if fr else None, "p0": round(M.sans_marge(pin)[rang], 4) if pin and len(pin) == len(noms) else None, "p1": None, "suite": [], **plus}
    B["vus"][k] = M.iso(now); return True

def lire_match(S, lg, gr, ev, now):
    """Appelé à chaque lecture d'un match : prend les paris de clôture et suit les prix de ceux qui sont ouverts."""
    B = base(S); h = (M.lire(ev["commence_time"]) - now).total_seconds() / 3600; c = lg[3:]; i = ev["id"]; L = ev["livres"]
    if h <= 0 or not L: return
    noms = [ev["home_team"], ev["away_team"]] + (["Draw"] if any(len(o) == 3 for o in L.values()) else []); pin = L.get("pinnacle")
    for n in ("retard", "france", "meneurs"):
        x = B["ouverts"].get(f"{n} {gr}#{i}")
        if x and "fini" not in x and len(L.get(x["livre"], [])) == len(noms):       # combien de minutes la bonne cote est-elle restée affichée ?
            m = round((now - M.lire(x["t"])).total_seconds() / 60)
            if L[x["livre"]][x["rang"]] >= x["cote"] * .995: x["vu"] = m
            else: x["fini"] = m
        if x and pin and len(pin) == len(noms): x["p1"] = round(M.sans_marge(pin)[x["rang"]], 4)
    if h > .05: retard(B, lg, gr, ev, noms, L, now); meneurs(B, lg, gr, ev, noms, L, now)
    if ev["ligne"][0] == "total" and c == "basketball_nba": B["total"][i.split("|")[0]] = [ev["ligne"][1], ev["commence_time"]]
    if ev["ligne"][0] != "h2h": return
    for k in [f"{p}#{i}" for p in NOMS]:
        x = B["ouverts"].get(k)
        if not x: continue
        pin = L.get("pinnacle")
        if pin and len(pin) == len(noms): x["p1"] = round(M.sans_marge(pin)[x["rang"]], 4)
        if x["piste"] == "absences" and len(x["suite"]) < 15: x["suite"].append([round((now - M.lire(x["t"])).total_seconds() / 60), {b: o[x["rang"]] for b, o in L.items() if len(o) == len(noms)}])
    if h > 1.7 or len(noms) != 2: return
    if c == "hockey_nhl":
        hier = B["prolong"].get(M.lire(ev["commence_time"]).strftime("%Y-%m-%d"), []) + B["prolong"].get((M.lire(ev["commence_time"]) - D.timedelta(days=1)).strftime("%Y-%m-%d"), [])
        if any(n == ev["home_team"] and 0 < (M.lire(ev["commence_time"]) - M.lire(t)).total_seconds() < 32 * 3600 for n, t in hier): prendre(B, "fatigue", i, c, ev["commence_time"], 1, noms, L, now)
    for q, lim in FAV.items():
        if c.startswith(q):
            r = min((0, 1), key=lambda r: statistics.median(o[r] for o in L.values() if len(o) == 2))
            O = [o[r] for b, o in L.items() if reel(b) and len(o) == 2]
            if O and statistics.median(O) < lim: prendre(B, "favoris", i, c, ev["commence_time"], r, noms, L, now)

def retard(B, lg, gr, ev, noms, L, now):
    """La règle vérifiée sur 57 000 paris de football (2005-2015), 14 000 (2015-2016) et 1 900 (2012-2026) : favori entre 1,20 et 2,50,
    cote d'un bookmaker à plus de 2 % au-dessus du juste prix des autres ET de celui de Pinnacle. Mêmes seuils dans tous les sports, sans réglage."""
    F = {b: M.sans_marge(o) for b, o in L.items() if len(o) == len(noms) and b not in P.SOCIAUX and .97 < sum(1 / c for c in o) < 1.35}; pin = F.get("pinnacle"); t = ev["ligne"]
    if not pin or len(F) < 8: return
    r = max(range(len(noms)), key=lambda k: pin[k]); vus = []
    for b in F:
        if not reel(b): continue
        c = L[b][r]; med = statistics.median(f[r] for d, f in F.items() if d != b); e = min(c * med, c * pin[r]) - 1
        if 1.2 <= c <= 2.5 and .02 < e and c * med - 1 < .3: vus.append((c, b, e))
    for nom, V in (("retard", vus), ("france", [v for v in vus if v[1] in P.FR])):
        k = f"{nom} {gr}#{ev['id']}"
        if not V or k in B["ouverts"] or k in B["vus"]: continue
        c, b, e = max(V); fr = [L[d][r] for d in P.FR if d in L and len(L[d]) == len(noms)]
        B["ouverts"][k] = {"piste": f"{nom} {gr}", "id": ev["id"], "ligue": lg[3:], "debut": ev["commence_time"], "t": M.iso(now), "rang": r, "choix": noms[r], "cote": c, "livre": b, "ecart": round(e, 4), "nb": len(F), "nb_retard": len(V), "nul": len(noms) == 3,
            "type": t[0], "ligne": t[1] if len(t) > 1 else None, "fr": max(fr) if fr else None, "p0": round(pin[r], 4), "p1": round(pin[r], 4), "suite": []}
        B["vus"][k] = M.iso(now)

MENEURS = ("pinnacle", "betvictor", "sbobet", "ladbrokes", "betclic", "bet365", "bet188", "betathome")      # ceux qui bougent les premiers (2015-2016)
def meneurs(B, lg, gr, ev, noms, L, now):
    """Football, version plus riche (coffre-fort : +7,4 % ± 4,0 sur 3 574 paris) : le juste prix est corrigé vers les bookmakers qui bougent les premiers. Domicile, nul ou extérieur, cote 1,20 à 4."""
    k = f"meneurs {gr}#{ev['id']}"
    if gr != "Soccer" or len(noms) != 3 or P.coupe(lg[3:]) or k in B["ouverts"] or k in B["vus"]: return
    F = {b: M.sans_marge(o) for b, o in L.items() if len(o) == 3 and b not in P.SOCIAUX and b not in P.BOURSES and .97 < sum(1 / c for c in o) < 1.35}
    if len(F) < 8: return
    lo = lambda p: math.log(max(p, .005) / (1 - min(p, .995))); tout = [statistics.median(f[r] for f in F.values()) for r in range(3)]; best = None
    for b, f in F.items():
        g = [d for d in MENEURS if d in F and d != b]
        if not reel(b) or b == "sbobet" or len(g) < 2 or (f[0] > f[1]) != (tout[0] > tout[1]) and abs(f[0] - tout[0]) > .1: continue        # équipes sans doute inversées
        for r in range(3):
            c = L[b][r]; med = statistics.median(x[r] for d, x in F.items() if d != b); z = lo(med) + sum(lo(F[d][r]) - lo(tout[r]) for d in g) / len(g); e = c / (1 + math.exp(-z)) - 1
            if 1.2 <= c <= 4 and .04 <= e <= .15 and .01 < c * med - 1 < .3 and (best is None or e > best[0]): best = (e, b, r, c, len(g))
    if not best: return
    e, b, r, c, n = best; pin = F.get("pinnacle"); fr = [L[d][r] for d in P.FR if d in F]
    B["ouverts"][k] = {"piste": f"meneurs {gr}", "id": ev["id"], "ligue": lg[3:], "debut": ev["commence_time"], "t": M.iso(now), "rang": r, "choix": noms[r], "cote": c, "livre": b, "ecart": round(e, 4), "nb": len(F), "meneurs": n, "nul": True, "type": "h2h", "ligne": None,
        "fr": max(fr) if fr else None, "p0": pin and round(pin[r], 4), "p1": pin and round(pin[r], 4), "suite": []}
    B["vus"][k] = M.iso(now)

def du(B, quoi, now, pas):
    if B.setdefault("t", {}).get(quoi) and now - M.lire(B["t"][quoi]) < D.timedelta(minutes=pas): return False
    B["t"][quoi] = M.iso(now); return True

def absences(S, api, now):
    B = base(S); prochains = [M.lire(t) for t in S.get("comp", {}).get("basketball_nba", {}).get("prochains", [])]
    if not any(now < t < now + D.timedelta(hours=12) for t in prochains) or not du(B, "bless", now, 7): return
    r = api("/sports/basketball_nba/injuries"); J = {p["player_id"]: p for p in r.get("players", []) if p.get("player_id")}
    avant = B["bless"]; B["bless"] = {k: p.get("status_code") for k, p in J.items()}
    if avant is None or not J: return
    neufs = [p for k, p in J.items() if p.get("status_code") == "out" and avant.get(k) != "out" and minutes(p.get("player_name")) >= 24]
    if not neufs: return
    sig = S.get("infos", {}).get("basketball_nba", {}).get("sigles", {}); E = api("/sports/basketball_nba/odds?markets=h2h")
    for p in neufs:
        t = sig.get(p.get("team_abbr"))
        e = min((e for e in E if t and t in (e.get("home_team_id"), e.get("away_team_id")) and now < M.lire(e["commence_time"]) < now + D.timedelta(hours=30) and not e.get("live")), key=lambda e: e["commence_time"], default=None)
        v = next((v for v in P.convertir(e, "Basketball", None, now) if v["ligne"][0] == "h2h"), None) if e else None
        if not v: continue
        prendre(B, "absences", v["id"], "basketball_nba", v["commence_time"], 1 if e["home_team_id"] == t else 0, [v["home_team"], v["away_team"]], v["livres"], now,
            joueur=p.get("player_name"), minutes=minutes(p.get("player_name")), annonce=p.get("official_report_at") or p.get("source_updated_at") or p.get("status_since"), avant=avant.get(p["player_id"]))

def pause(g):
    q, c = str(g.get("period") or "").lower(), str(g.get("clock") or "").strip()
    return "half" in q and not re.search(r"1st|2nd|first|second", q) or q in ("2", "q2", "2q", "2nd", "2nd quarter") and c in ("0:00", "00:00", "0.0", "0")

def direct(S, api, now):
    """Pendant les matchs : mi-temps en NBA, prolongations en NHL."""
    B = base(S)
    for c, a, b in (("basketball_nba", .7, 1.9), ("hockey_nhl", 2.1, 3.2)):
        T = S.get("departs", {}).get(c, []); enjeu = [t for t in T if a < (now - M.lire(t)).total_seconds() / 3600 < b]
        if not enjeu or not du(B, c, now, 6 if c == "basketball_nba" else 9): continue
        G = api(f"/sports/{c}/scores"); V = B["mots"].setdefault(c, {})
        for g in G:
            if g.get("period"): q = str(g["period"]); V[q] = V.get(q, 0) + 1
            if c == "hockey_nhl" and re.fullmatch(r"(ot|so|\d*ot|overtime|shootout|4|5)", str(g.get("period") or "").strip().lower()):
                L = B["prolong"].setdefault(M.lire(g["commence_time"]).strftime("%Y-%m-%d"), [])
                for n in (g["home_team"], g["away_team"]):
                    if [n, g["commence_time"]] not in L: L.append([n, g["commence_time"]])
        P_ = {"pl-" + str(g["id"]): g for g in G if c == "basketball_nba" and g.get("status") not in ("final", "upcoming") and pause(g)}
        P_ = {i: g for i, g in P_.items() if i in B["total"] and f"mitemps#{i}" not in B["vus"]}
        if not P_: continue
        for e in api("/sports/basketball_nba/odds?markets=totals"):
            g = P_.get("pl-" + str(e["id"]))
            if not g or not e.get("live"): continue
            i = "pl-" + str(e["id"]); av = B["total"][i][0]; R = {k[1]: v for k, v in P.offres(e, "Basketball").items() if k[0] == "total"}; H = (g.get("home_score") or 0) + (g.get("away_score") or 0)
            if not R or H < 60: continue
            l = min(R, key=lambda k: statistics.median(abs(list(o.values())[0] - list(o.values())[1]) for o, _ in R[k].values())); B["mots"]["pauses"] = B["mots"].get("pauses", 0) + 1; B["vus"][f"mitemps#{i}"] = M.iso(now)
            if l - av <= -14 and H - av / 2 >= -17.75:
                del B["vus"][f"mitemps#{i}"]; n = [f"Plus de {l:g}", f"Moins de {l:g}"]
                prendre(B, "mitemps", i, c, e["commence_time"], 1, n, {b: [o[z] for z in n] for b, (o, _) in R[l].items() if set(o) == set(n)}, now, ligne=l, avant_match=av, pause=H)

def ajouter(z, x, y, now):
    """y : gain pour 1 € misé, ou None si le résultat est inconnu (on garde alors seulement l'avance sur la clôture)."""
    for k in ("n", "ok", "gain", "carre", "clv_n", "clv", "clv_plus", "fr", "gain_fr", "sans_res", "clv2", "d_n", "d15", "d60"): z.setdefault(k, 0)
    if "fini" in x or x.get("vu"): z["d_n"] += 1; z["d15"] += x.get("vu", 0) >= 15; z["d60"] += x.get("vu", 0) >= 60
    if y is None: z["sans_res"] += 1
    else:
        z["n"] += 1; z["ok"] += y > 0; z["gain"] = round(z["gain"] + y, 4); z["carre"] = round(z["carre"] + y * y, 4)
        if x["fr"]: z["fr"] += 1; z["gain_fr"] = round(z["gain_fr"] + (x["fr"] - 1 if y > 0 else -1), 4)
    if x["p1"]: v = x["cote"] * x["p1"] - 1; z["clv_n"] += 1; z["clv"] = round(z["clv"] + v, 5); z["clv2"] = round(z["clv2"] + v * v, 6); z["clv_plus"] += v > 0

def regler(S, G, now):
    """G : {ligue: matchs terminés} lus ici ; S["finals"] : ceux que le moteur a déjà lus."""
    B = base(S); fin = {k: (float(v[0]), float(v[1])) for k, v in S.get("finals", {}).items()}
    fin.update({"pl-" + str(g["id"]): (float(g["home_score"]), float(g["away_score"])) for L in G.values() for g in L if g.get("status") == "final" and g.get("home_score") is not None and g.get("away_score") is not None})
    for k, x in list(B["ouverts"].items()):
        z = lambda: B["bilan"].setdefault(x["piste"], {}); age = now - M.lire(x["debut"]); f = fin.get(x["id"].split("|")[0]); sans = P.groupe(x["ligue"]) == "Soccer" and P.coupe(x["ligue"]) or P.groupe(x["ligue"]) in P.SANS_SCORE and x.get("type", "h2h") == "h2h"
        if f is None or sans:
            if age > D.timedelta(hours=6 if sans else 96): ajouter(z(), x, None, now); del B["ouverts"][k]
            continue
        a, b = f
        if x["piste"] == "mitemps": ok = a + b < x["ligne"]
        elif x.get("type") == "total": ok = (a + b > x["ligne"]) == (x["rang"] == 0)
        elif x.get("type") == "hand": ok = (a + x["ligne"] > b) == (x["rang"] == 0)
        elif a == b and x.get("nul"): ok = x["rang"] == 2
        elif a == b: del B["ouverts"][k]; continue
        else: ok = x["rang"] == (0 if a > b else 1)
        ajouter(z(), x, x["cote"] - 1 if ok else -1.0, now); x["ok"] = ok; B.setdefault("clos", []).append({c: v for c, v in x.items() if c != "suite" or x["piste"] == "absences"}); del B["ouverts"][k]
    B["clos"] = B.get("clos", [])[-8000:]; vieux = M.iso(now - D.timedelta(days=5)); S["finals"] = {k: v for k, v in S.get("finals", {}).items() if v[2] > vieux}

def scores(S, api, now):
    """Le moteur lit déjà les résultats ; ici, seulement ceux qui lui ont échappé."""
    B = base(S); G = {}; regler(S, {}, now)
    for c in sorted({x["ligue"] for x in B["ouverts"].values() if now - M.lire(x["debut"]) > D.timedelta(hours=9) and not P.coupe(x["ligue"])})[:4]:
        if du(B, "score " + c, now, 600): G[c] = api(f"/sports/{c}/scores")
    if G: regler(S, G, now)

def tic(S, api, now, garde=150):
    """À chaque tour du moteur. Une panne ici n'arrête jamais le reste. Rend les erreurs."""
    B = base(S); err = []; T = S.setdefault("departs", {})
    for c in ("basketball_nba", "hockey_nhl"):
        T[c] = sorted({t for t in T.get(c, []) + S.get("comp", {}).get(c, {}).get("prochains", []) if M.lire(t) > now - D.timedelta(hours=8)})
    for f in (absences, direct, scores):
        if api.reste is not None and api.reste < garde: break
        try: f(S, api, now)
        except Exception as e: err.append(f"piste {f.__name__} : {type(e).__name__} {str(e)[:60]}")
    vieux = M.iso(now - D.timedelta(days=5)); B["vus"] = {k: t for k, t in B["vus"].items() if t > vieux}; B["total"] = {k: v for k, v in B["total"].items() if v[1] > vieux}; B["prolong"] = {k: v for k, v in B["prolong"].items() if k > vieux[:10]}
    return err

def resume(S):
    B = base(S); R = {}
    for n in NOMS: z = dict(B["bilan"].get(n, {"n": 0})); z["ouverts"] = sum(x["piste"] == n for x in B["ouverts"].values()); R[n] = z
    for n in ("meneurs", "retard", "france"): R[n] = {k: {**B["bilan"].get(k, {}), "ouverts": sum(x["piste"] == k for x in B["ouverts"].values())} for k in sorted({x["piste"] for x in B["ouverts"].values()} | set(B["bilan"])) if k.startswith(n + " ")}
    R["reperes"] = {"blesses": len(B["bless"] or {}), "prolongations": sum(map(len, B["prolong"].values())) // 2, "mots": B["mots"]}; return R
