"""PropLine, offre gratuite : 1 000 requêtes par jour, 110 compétitions, Pinnacle et plusieurs bookmakers français (secret PROPLINE_API_KEY).

Leurs règles : usage interne et modèles autorisés, pas de publication des données en masse. Tout reste donc dans le dossier privé.
Une requête lit toutes les cotes d'une compétition. Les matchs sont rendus au format déjà lu par le moteur (cotes décimales).
"""
import datetime as D, gzip, json, math, os, statistics, time, urllib.error, urllib.parse, urllib.request
import moteur as M, resultats as RS
LIVRES = {"pinnacle": "pinnacle", "betfair_ex": "betfair_ex_eu", "winamax": "winamax_fr", "betclic": "betclic_fr", "pmu": "pmu_fr", "onexbet": "onexbet", "marathon": "marathonbet"}
GROUPES = {"soccer": "Soccer", "tennis": "Tennis", "basketball": "Basketball", "hockey": "Ice Hockey", "football": "American Football", "baseball": "Baseball", "rugby": "Rugby", "volleyball": "Volleyball",
           "cricket": "Cricket", "mma": "MMA", "boxing": "Boxing", "table": "Table Tennis", "darts": "Darts", "snooker": "Snooker", "esports": "Esports", "aussie": "Aussie Rules", "badminton": "Badminton"}
# coupes à élimination directe : le score publié peut inclure la prolongation, alors que le pari 1N2 porte sur 90 minutes
COUPES = ("_cup", "pokal", "_copa_del_rey", "_coppa_", "_coupe_", "uefa_", "copa_")
# score = total des jeux au tennis : il ne donne pas toujours le vainqueur
SANS_SCORE = {"Tennis", "Cricket"}

# résultats finals vus le 29/12/2026 ; les autres compétitions s'ajoutent dès qu'un premier score final y est lu
CONNUS = {"soccer_epl", "soccer_championship", "basketball_nba", "basketball_ncaab", "basketball_ncaaw", "hockey_nhl", "football_nfl", "tennis", "esports"}

class Api:
    def __init__(self, cle): self.cle, self.reste, self.n = cle, None, 0
    def __call__(self, chemin):
        time.sleep(.25); self.n += 1
        r = urllib.request.Request("https://api.prop-line.com/v1" + chemin, headers={"X-API-Key": self.cle, "User-Agent": "plancher/1.0", "Accept": "application/json", "Accept-Encoding": "gzip"})
        try:
            with urllib.request.urlopen(r, timeout=150) as f:
                x = f.headers.get("x-daily-remaining"); self.reste = int(x) if x and x.isdigit() else self.reste; d = f.read(); return json.loads(gzip.decompress(d) if d[:2] == b"\x1f\x8b" else d)
        except urllib.error.HTTPError as e: raise RuntimeError(f"PropLine {chemin.split('?')[0]} : HTTP {e.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as e: raise RuntimeError(f"PropLine : {type(e).__name__}") from None

groupe = lambda k: GROUPES.get(k.split("_")[0])
coupe = lambda k: k.startswith("soccer") and any(c in k for c in COUPES)
decimale = lambda a: round(1 + (a / 100 if a > 0 else 100 / -a), 4)

BOURSES = {"betfair_ex", "smarkets", "matchbook", "kalshi", "polymarket", "polymarket_us", "novig", "prophetx", "sxbet", "betdex", "pred", "hyperliquid", "underdog_predict"}
FR = {"winamax", "betclic", "pmu", "genybet"}
SOCIAUX = {"fliff", "sportzino", "rebet", "thrillzz", "onyx", "courtside", "underdog", "prizepicks"}      # jeux sans vrai argent : suivis, mais hors de la moyenne
LIGNES = {"Soccer", "Basketball", "Ice Hockey", "American Football", "Tennis", "Baseball", "Volleyball"}     # sports où l'on suit aussi totaux et handicaps

def offres(e, gr):
    """{marché: {livre: ({issue: cote}, date)}}. Marché : ("h2h",), ("total", 2.5) ou ("hand", -1.5) du point de vue de l'équipe à domicile."""
    noms = {"home": e["home_team"], "away": e["away_team"], "draw": "Draw"}; R = {}
    if not all(noms.values()) or noms["home"] == noms["away"]: return {}
    for b in e.get("bookmakers") or []:
        for m in b["markets"]:
            if m.get("period") or m.get("team") or m.get("suspended_at"): continue
            X = m["outcomes"]; v = [x["last_seen_at"] for x in X if x.get("last_seen_at")]
            if not v or any(not x.get("price") for x in X): continue
            if m["key"] == "h2h": k = ("h2h",); o = {noms[x["side"]]: decimale(x["price"]) for x in X if x.get("side") in noms}
            elif gr not in LIGNES or len(X) != 2 or "/" in e["home_team"]: continue        # pas de doubles au tennis
            elif m["key"] == "totals":
                p = {x["point"] for x in X}; q = {x["name"]: x for x in X}
                if len(p) != 1 or set(q) != {"Over", "Under"}: continue
                p = p.pop(); k = ("total", p)
                if p is None or p % 1 != .5 or gr == "Tennis" and p < 12: continue          # demi-points seulement : pas de pari remboursé
                o = {f"Plus de {p:g}": decimale(q["Over"]["price"]), f"Moins de {p:g}": decimale(q["Under"]["price"])}
            elif m["key"] == "spreads":
                q = {x.get("side"): x for x in X}
                if set(q) != {"home", "away"} or q["home"]["point"] is None or q["home"]["point"] != -(q["away"]["point"] or 0): continue
                p = q["home"]["point"]; k = ("hand", p)
                if p % 1 != .5 or gr == "Tennis" and abs(p) < 2: continue
                o = {f"{noms['home']} {p:+g}": decimale(q["home"]["price"]), f"{noms['away']} {-p:+g}": decimale(q["away"]["price"])}
            else: continue
            if len(o) == len(X) > 1 and .97 < sum(1 / c for c in o.values()) < 1.35: R.setdefault(k, {}).setdefault(b["key"], (o, min(v)))
    return R

def mediane(L, n):
    P = [M.sans_marge([o[i] for i in n]) for o in L if set(o) == set(n)]
    if not P: return None
    m = [statistics.median(p[k] for p in P) for k in range(len(n))]; t = sum(m); return {i: v / t for i, v in zip(n, m)}

def convertir(e, gr, infos=None, now=None, repos=None):
    """Un match PropLine -> une à trois lignes au format du moteur (vainqueur, total, handicap), chacune avec ses informations."""
    R = offres(e, gr); garde = [("h2h",)] if ("h2h",) in R else []; out = []
    for t in ("total", "hand"):                    # une seule ligne par type : chez le plus de bookmakers français, puis la plus équilibrée
        L = [k for k in R if k[0] == t and "pinnacle" in R[k]]
        if L: garde.append(min(L, key=lambda k: (-sum(b in R[k] for b in ("winamax", "betclic", "pmu")), abs(max(M.sans_marge(list(R[k]["pinnacle"][0].values()))) - .5))))
    for k in garde:
        O = R[k]; bk = [{"key": LIVRES[b], "last_update": v, "markets": [{"key": "h2h", "outcomes": [{"name": n, "price": c} for n, c in o.items()]}]} for b, (o, v) in O.items() if b in LIVRES]
        if not bk: continue
        eq = [e["home_team"], e["away_team"]] if k[0] == "h2h" else list(next(iter(O.values()))[0]); ref = O.get("pinnacle", (None,))[0]; f = {}
        if ref:
            n = list(ref); p = dict(zip(n, M.sans_marge(list(ref.values())))); con = mediane([o for b, (o, _) in O.items() if b not in BOURSES | FR | SOCIAUX | {"pinnacle"}], n); bou = mediane([o for b, (o, _) in O.items() if b in BOURSES], n)
            Q = [M.sans_marge([o[i] for i in n])[0] for b, (o, _) in O.items() if set(o) == set(n) and b not in SOCIAUX]; disp = round(statistics.pstdev(Q), 4) if len(Q) > 3 else None
            h = (M.lire(e["commence_time"]) - now).total_seconds() / 3600 if now else None; T = terrain(e, k, eq, infos or {})
            vt = {}
            if k[0] == "h2h" and gr in ("Soccer", "Tennis"):
                od = eq + ["Draw"] if len(n) == 3 else eq; LL = {b: [o[z] for z in od] for b, (o, _) in O.items() if set(od) == set(o)}; pp = [p[z] for z in od]
                for q, z in enumerate(od):
                    m = max((LL[b][q] for b in LL if b in LIVRES and b != "pinnacle" and b not in FR), default=0); vt[z] = vote(gr, pp, q, m, LL) if m else None
            for i in n: f[i] = [con and round(con[i] - p[i], 4), bou and round(bou[i] - p[i], 4)] + T.get(i, [None] * 4) + [len(O), h and round(h, 1), disp, None if k[0] == "total" or repos is None else repos * (1 - 2 * eq.index(i)) if i in eq else None, vt.get(i)]
        out.append({"id": "pl-" + str(e["id"]) + ("" if k[0] == "h2h" else f"|{k[0]}{k[1]:g}"), "home_team": eq[0], "away_team": eq[1], "affiche": f"{e['home_team']} - {e['away_team']}", "ligne": list(k), "commence_time": e["commence_time"], "bookmakers": bk, "f": f, "livres": {b: [o[n] for n in (eq + ["Draw"] if len(o) == 3 else eq)] for b, (o, v) in O.items() if set(eq) <= set(o) and (now is None or now - M.lire(v) < D.timedelta(minutes=20))}})
    return out

def terrain(e, k, eq, I):
    """{issue: [% des paris, % de l'argent - % des paris, blessés adverses - blessés de l'équipe, avantage de forme]}. Rien n'est inventé : une donnée absente vaut None."""
    a, b = e.get("home_team_id"), e.get("away_team_id"); P = I.get("public", {}).get(str(e["id"]), {}).get(k[0], {}); B, FO = I.get("blesses", {}), I.get("forme", {}); x, y = FO.get(a), FO.get(b); R = {}
    for s, i in enumerate(eq):
        q = P.get(("home", "away")[s] if k[0] != "total" else ("over", "under")[s]); g = 1 - 2 * s; bl = fo = None
        if k[0] == "total":
            if B and x and y: bl = B.get(a, 0) + B.get(b, 0)
            if x and y and None not in (x[1], y[1]): fo = round(g * ((x[1] + x[2] + y[1] + y[2]) / 2 / k[1] - 1), 3)      # moyenne de points des deux équipes, comparée à la ligne
        else:
            if B and x and y: bl = g * (B.get(b, 0) - B.get(a, 0))
            if x and y: fo = round(g * (x[0] - y[0]), 3)
        R[i] = [q and q[0], q and q[1] - q[0], bl, fo]
    return R

REGLES = None
def vote(sport, p, i, c, L):
    """Part des 1 000 meilleures règles de l'historique qui jouent cette issue à cette cote. p : juste prix par rang (domicile, extérieur, nul) ; L : {livre: cotes dans le même ordre}."""
    global REGLES
    if REGLES is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regles.json"), encoding="utf-8") as f: REGLES = json.load(f)
    if sport not in REGLES or "pinnacle" not in L: return None
    X = [o for b, o in L.items() if b not in BOURSES | FR | SOCIAUX | {"pinnacle"} and len(o) == len(p)]
    if len(X) < 4: return None
    N = [[1 / q / sum(1 / z for z in o) for q in o] for o in X]
    v = {"ecart": p[i] * c - 1, "cote": c, "proba": p[i], "rang": sum(q > p[i] for q in p), "moyenne": statistics.median(n[i] for n in N) - p[i], "desaccord": statistics.pstdev([1 / o[i] for o in X]),
         "marge": sum(1 / q for q in L["pinnacle"]) - 1, "nul_proba": p[2] if len(p) == 3 else 0}
    ok = sum(all(v[k] >= x if s > 0 else v[k] <= x if s < 0 else v[k] == x for k, s, x in g) for g in REGLES[sport])
    return round(ok / len(REGLES[sport]), 3)

def ecart(L, b, i):
    """Écart de la cote d'un bookmaker au juste prix de Pinnacle, à la même lecture."""
    p, o = L.get("pinnacle"), L.get(b)
    return None if not p or not o or len(p) != len(o) or o[i] > 5 else M.sans_marge(p)[i] * o[i] - 1

def chronometrer(V, x, L, now):
    """V[livre] = [lignes lues, lignes avec une cote > 2 % au-dessus du juste prix, de celles-là : revues moins de 15 min après, encore bonnes]"""
    vieux = (now - M.lire(x["t1"])).total_seconds() / 60 if x.get("t1") else 99
    for b in L:
        if b == "pinnacle" or b in SOCIAUX or "pinnacle" not in L: continue
        E = [ecart(L, b, i) for i in range(len(L[b]))]; v = V.setdefault(b, [0, 0, 0, 0]); v[0] += 1; v[1] += any(e is not None and .02 < e < .15 for e in E)
        if 0 < vieux <= 15:
            for i in range(len(L[b])):
                a = ecart(x["n1"], b, i) if b in x["n1"] else None
                if a is not None and .02 < a < .15: v[2] += 1; v[3] += E[i] is not None and E[i] > .02

def suivre(C, v, now):
    """Carnet privé : première et dernière cote de chaque bookmaker, et tout le trajet de Pinnacle."""
    x = C.setdefault(v["id"], {"sport": None, "debut": v["commence_time"], "n0": v["livres"], "t0": M.iso(now), "pin": []}); x["n1"], x["t1"] = v["livres"], M.iso(now)
    if "pinnacle" in v["livres"] and (not x["pin"] or x["pin"][-1][1:] != v["livres"]["pinnacle"]): x["pin"].append([M.iso(now)] + v["livres"]["pinnacle"])

def noter(N, x, c):
    """Match terminé ou fermé : que valait la première cote de chaque bookmaker ? N[sport][livre] = [cotes, écart moyen au juste prix de clôture, cotes au-dessus, matchs avec résultat, erreur de prévision]"""
    if not x["p1"] or x["min1"] > 180: return
    n = x["eq"] + ["Draw"] if len(x["p1"]) == 3 else x["eq"]; S = N.setdefault(x["sport"], {})
    for b, o in c["n0"].items():
        if len(o) != len(n): continue
        l = S.setdefault(b, [0, 0.0, 0, 0, 0.0]); e = [x["p1"][i] * q - 1 for i, q in zip(n, o) if q <= 5]
        l[0] += len(e); l[1] = round(l[1] + sum(e), 5); l[2] += sum(v > .01 for v in e)
        if x["res"] in x["p1"]: l[3] += 1; l[4] = round(l[4] - math.log(max(M.sans_marge(o)[n.index(x["res"])], 1e-6)), 5)

def informer(S, api, now, k=None, garde=300):
    """Blessures, classements et répartition des paris du public, pour les compétitions qui jouent sous 48 h."""
    I = S.setdefault("infos", {})
    for k in [k]:
        J = I.setdefault(k, {}); T = J.setdefault("t", {})
        for quoi, pas in (("standings", 24), ("injuries", 8), ("splits", 3)):
            if T.get(quoi) and now < M.lire(T[quoi]): continue
            if api.reste is not None and api.reste < garde: return
            T[quoi] = M.iso(now + D.timedelta(hours=pas))
            try: r = api(f"/sports/{k}/{quoi}")
            except RuntimeError as x:
                if "404" in str(x): T[quoi] = M.iso(now + D.timedelta(days=14))        # pas proposé pour cette compétition
                continue
            if quoi == "standings":
                F, A = {}, {}
                for t in r.get("teams", []):
                    g = t.get("games_played") or 0
                    if not t.get("team_id") or g < 3: continue
                    w = t["points"] / (3 * g if k.startswith("soccer") else 2 * g) if t.get("points") is not None else (t.get("wins") or 0) / g; pf, pa = t.get("points_for"), t.get("points_against")
                    F[t["team_id"]] = [round(w, 3), None if pf is None else round(pf / g, 2), None if pa is None else round(pa / g, 2)]; A[t.get("abbreviation")] = t["team_id"]
                J["forme"], J["sigles"] = F, A
            elif quoi == "injuries":
                B = {}
                for p in r.get("players", []):
                    t = J.get("sigles", {}).get(p.get("team_abbr"))
                    if t and p.get("status_code") in ("out", "injured_list", "doubtful"): B[t] = B.get(t, 0) + 1
                J["blesses"] = B
            else:
                J["public"] = {}
                for g in r.get("games", []):
                    Q = J["public"][str(g["event_id"])] = {}
                    for m, n in (("moneyline", "h2h"), ("spread", "hand"), ("total", "total")):
                        L = [x for x in g["markets"].get(m) or [] if x.get("bets_pct") is not None and 0 < x["bets_pct"] < 100]
                        if len({x["side"] for x in L}) == len(L) >= 2: Q[n] = {x["side"]: [x["bets_pct"], x["handle_pct"]] for x in L}

def double(ev, rel, pl):
    """Le même match est-il déjà suivi grâce à l'autre source ? Il ne doit compter qu'une fois."""
    t = M.lire(ev["commence_time"])
    return any(i.startswith("pl-") != pl and abs((M.lire(x["debut"]) - t).total_seconds()) < 5400 and RS.meme(x["eq"][0], ev["home_team"]) and RS.meme(x["eq"][1], ev["away_team"]) for i, x in rel.items())

def juge(S, k, ligne=False): return bool(k in CONNUS or S["comp"].get(k, {}).get("finaux")) and (ligne and groupe(k) == "Tennis" or groupe(k) not in SANS_SCORE) and not coupe(k)

def gagnant(x, g):
    """Issue gagnante d'une ligne suivie, d'après le score final."""
    if g.get("status") != "final" or g.get("home_score") is None or g.get("away_score") is None: return None
    a, b = g["home_score"], g["away_score"]; k = x.get("ligne") or ["h2h"]
    if k[0] == "total": return x["eq"][0] if a + b > k[1] else x["eq"][1]
    if k[0] == "hand": return x["eq"][0] if a + k[1] > b else x["eq"][1]
    return x["eq"][0] if a > b else x["eq"][1] if b > a else "Draw"

def scores(S, api, rel, now, garde=80):
    """Résultats des matchs suivis. Rend {id: gagnant}."""
    att = {}; R = {}
    for i, x in rel.items():
        if i.startswith("pl-") and x["res"] is None and (x.get("ligne", ["h2h"])[0] != "h2h" or groupe(x["ligue"][3:]) not in SANS_SCORE) and now - M.lire(x["debut"]) > D.timedelta(hours=2): att.setdefault(x["ligue"][3:], []).append(i)
    for k in sorted(att, key=lambda k: -len(att[k])):
        c = S.setdefault("comp", {}).setdefault(k, {})
        if coupe(k) or c.get("score") and now - M.lire(c["score"]) < D.timedelta(hours=24 if not c.get("finaux") else 2): continue
        if api.reste is not None and api.reste < garde: break
        c["score"] = M.iso(now)
        for g in api(f"/sports/{k}/scores"):
            if g.get("status") != "final" or g.get("home_score") is None: continue
            c["finaux"] = c.get("finaux", 0) + 1; n = "pl-" + str(g["id"])
            S.setdefault("finals", {})[n] = [g["home_score"], g["away_score"], M.iso(now)]
            for i in att[k]:
                if i.split("|")[0] == n: R[i] = gagnant(rel[i], g)
    return R

def cotes(S, api, now, horizon, garde=120, maxi=60, rapide=0):
    """Rend [(ligue, groupe, a_des_scores, match)]. Une compétition est relue plus souvent quand ses matchs approchent."""
    C = S.setdefault("comp", {}); out = []; err = []
    if S.get("version") != 4:                       # nouvelles données demandées : on relit tout de suite les compétitions qui ont des matchs
        S["version"] = 4
        for c in C.values():
            if c.get("prochains"): c.pop("lu", None)
    if not S.get("liste_t") or now - M.lire(S["liste_t"]) > D.timedelta(hours=24):
        S["liste"] = [s["key"] for s in api("/sports") if s.get("active") and groupe(s["key"])]; S["liste_t"] = M.iso(now)
    def du(k):
        c = C.get(k, {})
        if not c.get("lu"): return 99.0
        h = (now - M.lire(c["lu"])).total_seconds() / 3600; p = [(M.lire(t) - now).total_seconds() / 3600 for t in c.get("prochains", [])]; p = [t for t in p if t > 0]
        pas = 24 if not p else 1 if any(t < 1.5 for t in p) else 4 if min(p) < 48 else 12       # juste avant le coup d'envoi : cote de clôture
        return h / pas
    ordre = [k for k in sorted(S["liste"], key=du, reverse=True)[:maxi] if du(k) >= 1]
    if rapide:                                      # lecture rapide : les compétitions dont les matchs commencent bientôt, celles suivies en France d'abord
        def pres(k): return sum(now < M.lire(t) < now + D.timedelta(hours=3) for t in C.get(k, {}).get("prochains", [])) * (2 if C.get(k, {}).get("fr") else 1)
        ordre = [k for k in sorted(C, key=pres, reverse=True) if pres(k)][:rapide]
    for k in ordre:
        if api.reste is not None and api.reste < garde: break
        c = C.setdefault(k, {}); c["lu"] = M.iso(now)
        try: E = api(f"/sports/{k}/odds?markets=h2h" + (",spreads,totals" if groupe(k) in LIGNES else ""))
        except RuntimeError as e:
            err.append(str(e))
            if "429" in str(e) or "40" in str(e): break
            continue
        E = [e for e in E if not e.get("is_outright") and not e.get("live") and M.lire(e["commence_time"]) > now]; c["prochains"] = sorted(e["commence_time"] for e in E)[:80]; c["matchs"] = len(E); c["fr"] = any(b["key"] in FR for e in E for b in e["bookmakers"])
        if any(M.lire(t) < now + D.timedelta(hours=48) for t in c["prochains"]) and not coupe(k): informer(S, api, now, k)      # avant de figer les informations du match
        Z = S.setdefault("equipes", {})
        def repos(e):
            t = M.lire(e["commence_time"]); d = []
            for q in (e.get("home_team_id"), e.get("away_team_id")):
                p = [M.lire(u) for u in Z.get(q, []) if M.lire(u) < t - D.timedelta(hours=6)]; d.append(min(7, (t - max(p)).total_seconds() / 86400) if p else None)
            return None if None in d else round(d[0] - d[1], 1)
        for e in E:
            for q in (e.get("home_team_id"), e.get("away_team_id")):
                if q and e["commence_time"] not in Z.get(q, []): Z[q] = sorted(Z.get(q, []) + [e["commence_time"]])[-12:]
        for e in E:
            try: import carnet, ufc; carnet.noter(S, k, e, now); ufc.lire(S, k, e, now)
            except Exception as x: err.append(f"carnet ou ufc : {type(x).__name__} {str(x)[:50]}")
            if M.lire(e["commence_time"]) > now + D.timedelta(hours=horizon): continue
            try: import pistes; pistes.lignes(S, k, e, groupe(k), now)
            except Exception as x: err.append(f"lignes : {type(x).__name__} {str(x)[:50]}")
            for v in convertir(e, groupe(k), S.get("infos", {}).get(k), now, repos(e)):
                t = v["ligne"][0]; out.append(("pl-" + k, groupe(k) + {"h2h": "", "total": " Totaux", "hand": " Handicap"}[t], juge(S, k, t != "h2h"), v))
    S["erreurs"] = err[:5]; return out
