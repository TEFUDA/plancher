"""PropLine, offre gratuite : 1 000 requêtes par jour, 110 compétitions, Pinnacle et plusieurs bookmakers français (secret PROPLINE_API_KEY).

Leurs règles : usage interne et modèles autorisés, pas de publication des données en masse. Tout reste donc dans le dossier privé.
Une requête lit toutes les cotes d'une compétition. Les matchs sont rendus au format déjà lu par le moteur (cotes décimales).
"""
import datetime as D, json, time, urllib.error, urllib.parse, urllib.request
import moteur as M, resultats as RS
LIVRES = {"pinnacle": "pinnacle", "betfair_ex": "betfair_ex_eu", "winamax": "winamax_fr", "betclic": "betclic_fr", "pmu": "pmu_fr", "onexbet": "onexbet", "marathon": "marathonbet"}
GROUPES = {"soccer": "Soccer", "tennis": "Tennis", "basketball": "Basketball", "hockey": "Ice Hockey", "football": "American Football", "baseball": "Baseball", "rugby": "Rugby", "volleyball": "Volleyball",
           "cricket": "Cricket", "mma": "MMA", "boxing": "Boxing", "table": "Table Tennis", "darts": "Darts", "snooker": "Snooker", "esports": "Esports", "aussie": "Aussie Rules", "badminton": "Badminton"}
# coupes à élimination directe : le score publié peut inclure la prolongation, alors que le pari 1N2 porte sur 90 minutes
COUPES = ("_cup", "pokal", "_copa_del_rey", "_coppa_", "_coupe_", "uefa_", "copa_")
# score = total des jeux au tennis : il ne donne pas toujours le vainqueur
SANS_SCORE = {"Tennis", "Cricket"}

# résultats finals vus le 29/12/2026 ; les autres compétitions s'ajoutent dès qu'un premier score final y est lu
CONNUS = {"soccer_epl", "soccer_championship", "basketball_nba", "basketball_ncaab", "basketball_ncaaw", "hockey_nhl", "esports"}

class Api:
    def __init__(self, cle): self.cle, self.reste, self.n = cle, None, 0
    def __call__(self, chemin):
        time.sleep(.25); self.n += 1
        r = urllib.request.Request("https://api.prop-line.com/v1" + chemin, headers={"X-API-Key": self.cle, "User-Agent": "plancher/1.0", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=60) as f:
                x = f.headers.get("x-daily-remaining"); self.reste = int(x) if x and x.isdigit() else self.reste; return json.load(f)
        except urllib.error.HTTPError as e: raise RuntimeError(f"PropLine {chemin.split('?')[0]} : HTTP {e.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as e: raise RuntimeError(f"PropLine : {type(e).__name__}") from None

groupe = lambda k: GROUPES.get(k.split("_")[0])
coupe = lambda k: k.startswith("soccer") and any(c in k for c in COUPES)
decimale = lambda a: round(1 + (a / 100 if a > 0 else 100 / -a), 4)

def convertir(e):
    """Un match PropLine -> le format du moteur. Les noms varient selon le bookmaker : on se fie au côté (domicile, nul, extérieur)."""
    noms = {"home": e["home_team"], "away": e["away_team"], "draw": "Draw"}; L = []
    if not all(noms.values()) or noms["home"] == noms["away"]: return None
    for b in e.get("bookmakers") or []:
        if b["key"] not in LIVRES: continue
        for m in b["markets"]:
            if m["key"] != "h2h" or m.get("period") or m.get("suspended_at"): continue
            o = {noms[x["side"]]: decimale(x["price"]) for x in m["outcomes"] if x.get("side") in noms and x.get("price")}
            v = [x["last_seen_at"] for x in m["outcomes"] if x.get("last_seen_at")]
            if len(o) < 2 or len(o) != len(m["outcomes"]) or not v or not .97 < sum(1 / c for c in o.values()) < 1.35: continue
            L.append({"key": LIVRES[b["key"]], "last_update": min(v), "markets": [{"key": "h2h", "outcomes": [{"name": k, "price": c} for k, c in o.items()]}]}); break
    return {"id": "pl-" + str(e["id"]), "home_team": noms["home"], "away_team": noms["away"], "commence_time": e["commence_time"], "bookmakers": L} if L else None

def double(ev, rel, pl):
    """Le même match est-il déjà suivi grâce à l'autre source ? Il ne doit compter qu'une fois."""
    t = M.lire(ev["commence_time"])
    return any(i.startswith("pl-") != pl and abs((M.lire(x["debut"]) - t).total_seconds()) < 5400 and RS.meme(x["eq"][0], ev["home_team"]) and RS.meme(x["eq"][1], ev["away_team"]) for i, x in rel.items())

def juge(S, k): return bool(k in CONNUS or S["comp"].get(k, {}).get("finaux")) and groupe(k) not in SANS_SCORE and not coupe(k)

def resultat(x, g):
    if x.get("status") != "final" or x.get("home_score") is None or x.get("away_score") is None: return None
    a, b = x["home_score"], x["away_score"]; return "home" if a > b else "away" if b > a else "draw"

def scores(S, api, rel, now, garde=80):
    """Résultats des matchs suivis. Rend {id: gagnant}."""
    att = {}; R = {}
    for i, x in rel.items():
        if i.startswith("pl-") and x["res"] is None and now - M.lire(x["debut"]) > D.timedelta(hours=2): att.setdefault(x["ligue"][3:], []).append(i)
    for k in sorted(att, key=lambda k: -len(att[k])):
        c = S.setdefault("comp", {}).setdefault(k, {})
        if groupe(k) in SANS_SCORE or coupe(k) or c.get("score") and now - M.lire(c["score"]) < D.timedelta(hours=24 if not c.get("finaux") else 2): continue
        if api.reste is not None and api.reste < garde: break
        c["score"] = M.iso(now)
        for g in api(f"/sports/{k}/scores"):
            r = resultat(g, groupe(k))
            if not r: continue
            c["finaux"] = c.get("finaux", 0) + 1
            i = "pl-" + str(g["id"])
            if i in rel and rel[i]["res"] is None: R[i] = {"home": rel[i]["eq"][0], "away": rel[i]["eq"][1], "draw": "Draw"}[r]
    return R

def cotes(S, api, now, horizon, garde=120, maxi=60):
    """Rend [(ligue, groupe, a_des_scores, match)]. Une compétition est relue plus souvent quand ses matchs approchent."""
    C = S.setdefault("comp", {}); out = []; err = []
    if not S.get("liste_t") or now - M.lire(S["liste_t"]) > D.timedelta(hours=24):
        S["liste"] = [s["key"] for s in api("/sports") if s.get("active") and groupe(s["key"])]; S["liste_t"] = M.iso(now)
    def du(k):
        c = C.get(k, {})
        if not c.get("lu"): return 99.0
        h = (now - M.lire(c["lu"])).total_seconds() / 3600; p = [(M.lire(t) - now).total_seconds() / 3600 for t in c.get("prochains", [])]; p = [t for t in p if t > 0]
        pas = 24 if not p else 1 if any(t < 1.5 for t in p) else 4 if min(p) < 48 else 12       # juste avant le coup d'envoi : cote de clôture
        return h / pas
    for k in sorted(S["liste"], key=du, reverse=True)[:maxi]:
        if du(k) < 1: break
        if api.reste is not None and api.reste < garde: break
        c = C.setdefault(k, {}); c["lu"] = M.iso(now)
        try: E = api(f"/sports/{k}/odds?markets=h2h")
        except RuntimeError as e:
            err.append(str(e))
            if "429" in str(e) or "40" in str(e): break
            continue
        E = [e for e in E if not e.get("is_outright") and not e.get("live") and M.lire(e["commence_time"]) > now]; c["prochains"] = sorted(e["commence_time"] for e in E)[:80]; c["matchs"] = len(E)
        for e in E:
            if M.lire(e["commence_time"]) > now + D.timedelta(hours=horizon): continue
            v = convertir(e)
            if v: out.append(("pl-" + k, groupe(k), juge(S, k), v))
    S["erreurs"] = err[:5]; return out
