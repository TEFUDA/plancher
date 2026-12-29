"""API-Sports, offre gratuite officielle : 100 requêtes par jour et par sport, cotes et résultats. Une seule clé (secret API_SPORTS_KEY).

Chaque passage : 1) scores d'hier et d'aujourd'hui, 2) cotes des matchs à venir. Un match est relevé une seule fois, avant son coup d'envoi.
Leurs règles : un seul compte, pas de revente des données. Elles restent hors du dépôt public : seul un résumé y est écrit.
"""
import datetime as D, json, os, statistics, sys, threading, time, urllib.parse, urllib.request
import moteur as M
#  sport du moteur : (adresse, chemin des matchs, trois issues ?, référence Pinnacle obligatoire ?)
SPORTS = {"Soccer": ("v3.football", "fixtures", True, True), "Basketball": ("v1.basketball", "games", False, False), "Ice Hockey": ("v1.hockey", "games", False, False),
    "Baseball": ("v1.baseball", "games", False, False), "Handball": ("v1.handball", "games", True, False), "Rugby": ("v1.rugby", "games", True, False),
    "Volleyball": ("v1.volleyball", "games", False, False), "Aussie Rules": ("v1.afl", "games", False, False)}
PARIS = {True: ("Match Winner", "3Way Result", "1x2", "Fulltime Result"), False: ("Home/Away", "Match Winner", "Moneyline")}
FINI = {"FT", "AOT", "AP", "AET", "PEN", "AW"}; A_VENIR = {"NS", "TBD"}

class Client:
    def __init__(self, hote, cle, pause=6.5): self.h, self.cle, self.pause, self.reste, self.err, self.n = hote, cle, pause, None, None, 0
    def __call__(self, chemin, **p):
        if self.n: time.sleep(self.pause)                       # l'offre gratuite accepte environ 10 requêtes par minute
        self.n += 1
        r = urllib.request.Request(f"https://{self.h}.api-sports.io/{chemin}?{urllib.parse.urlencode(p)}", headers={"x-apisports-key": self.cle})
        with urllib.request.urlopen(r, timeout=40) as f:
            q = f.headers.get("x-ratelimit-requests-remaining"); self.reste = int(q) if q and q.isdigit() else self.reste; d = json.load(f)
        if d.get("errors"): self.err = str(d["errors"])[:160]; raise RuntimeError(self.err)
        return d

def match(g, foot):
    f = g["fixture"] if foot else g; s = f["status"]["short"]; t = g["teams"]
    if foot: b = (g.get("score") or {}).get("fulltime") or {}; a, z = b.get("home"), b.get("away")     # 1N2 : score à 90 minutes
    else:
        b = g.get("scores") or {}; a, z = b.get("home"), b.get("away")
        a, z = (v.get("total", v.get("score")) if isinstance(v, dict) else v for v in (a, z))
    return {"id": f["id"], "debut": f["date"], "etat": s, "eq": [t["home"]["name"], t["away"]["name"]], "ligue": g["league"]["id"], "score": None if a is None or z is None else (float(a), float(z))}

def cotes(o, eq, trois):
    """{bookmaker: {issue: cote}} pour le marché du vainqueur."""
    noms = {"Home": eq[0], "Away": eq[1], "Draw": "Draw"}; R = {}
    for b in o.get("bookmakers") or []:
        for p in b.get("bets") or []:
            if p.get("name") not in PARIS[trois]: continue
            c = {noms[v["value"]]: float(v["odd"]) for v in p["values"] if v.get("value") in noms}
            if len(c) == (3 if trois else 2) and all(v > 1 for v in c.values()) and .98 < sum(1 / v for v in c.values()) < 1.25: R[b["name"]] = c; break
    return R

def juste(R, eq, trois, pinnacle):
    n = [eq[0], "Draw", eq[1]] if trois else eq
    if "Pinnacle" in R and 1 < sum(1 / v for v in R["Pinnacle"].values()) < 1.1: return dict(zip(n, M.sans_marge([R["Pinnacle"][i] for i in n])))
    if pinnacle or len(R) < 4: return None
    P = [M.sans_marge([c[i] for i in n]) for c in R.values()]; m = [statistics.median(p[k] for p in P) for k in range(len(n))]; t = sum(m); return {i: v / t for i, v in zip(n, m)}

def un_sport(sp, S, api, now, budget):
    """S : état du sport {suivis, ligues}. Rend les matchs terminés, prêts pour le tournoi."""
    hote, chemin, trois, pin = SPORTS[sp]; foot = sp == "Soccer"; suivis, lig = S.setdefault("suivis", {}), S.setdefault("ligues", {}); finis = []; prog = {}
    for d in (now - D.timedelta(days=1), now, now + D.timedelta(days=1)):
        try:
            for g in api(chemin, date=d.strftime("%Y-%m-%d"))["response"]:
                try: m = match(g, foot); prog[str(m["id"])] = m
                except (KeyError, TypeError, ValueError): continue
        except RuntimeError as e:
            if "suspend" in str(e).lower(): break
    if "suspend" in str(api.err).lower():
        S["dernier"] = {"t": M.iso(now), "requetes": api.n, "suivis": len(suivis), "erreur": api.err}; return finis
    for i in list(suivis):
        x, m = suivis[i], prog.get(i)
        if m and m["etat"] in FINI and m["score"]:
            a, b = m["score"]; r = x["eq"][0] if a > b else x["eq"][1] if b > a else "Draw"
            suivis.pop(i)
            if r in x["p0"]: finis.append({**x, "id": f"as-{sp}-{i}", "res": r, "p1": None, "min1": None}); S["finis"] = S.get("finis", 0) + 1
        elif now - M.lire(x["debut"]) > D.timedelta(days=3): suivis.pop(i)
    libre = {i: m for i, m in prog.items() if m["etat"] in A_VENIR and i not in suivis and M.lire(m["debut"]) > now + D.timedelta(minutes=5)}
    def garder(i, o):
        m = libre.pop(i, None)
        if not m: return
        R = cotes(o, m["eq"], trois); nb, ref = len(R), "Pinnacle" if "Pinnacle" in R else "consensus"; p = juste(R, m["eq"], trois, pin) if R else None
        if p and len(set(m["eq"])) == 2 and max(p[n] * c[n] - 1 for c in R.values() for n in p) <= .15:      # au-delà, la cote est presque sûrement fausse
            R.pop("Pinnacle", None) if len(R) > 1 else None
            meil = {n: max(c[n] for c in R.values()) for n in p}
            suivis[i] = {"sport": sp, "ligue": f"as-{m['ligue']}", "debut": m["debut"], "eq": m["eq"], "p0": {k: round(v, 5) for k, v in p.items()}, "prix": {"ouvert": meil}, "nb": nb, "ref": ref}; return True
    ok = lambda: api.n < budget and (api.reste is None or api.reste > 4)
    try:
        if foot:                                                # l'offre gratuite donne trois pages de cotes par date
            for d in (now, now + D.timedelta(days=1)):
                for page in (1, 2, 3):
                    if not ok(): break
                    rep = api("odds", date=d.strftime("%Y-%m-%d"), bet=1, page=page)
                    for o in rep["response"]: garder(str(o["fixture"]["id"]), o)
                    if page >= (rep.get("paging") or {}).get("total", 1): break
        if True:                                                # puis match par match
            # les compétitions qui ont déjà donné des cotes passent d'abord, les autres sont essayées peu à peu
            val = lambda m: (lambda a: (a[1] + 1) / (a[0] + 2))(lig.get(str(m["ligue"]), [0, 0]))
            for i, m in sorted(libre.items(), key=lambda z: (-val(z[1]), z[1]["debut"])):
                if not ok(): break
                if val(m) < .1: continue
                a = lig.setdefault(str(m["ligue"]), [0, 0]); a[0] += 1
                for o in api("odds", **({"fixture": i, "bet": 1} if foot else {"game": i}))["response"][:1]: a[1] += bool(garder(i, o))
    except RuntimeError: pass
    S["dernier"] = {"t": M.iso(now), "requetes": api.n, "reste": api.reste, "programme": len(prog), "suivis": len(suivis), "erreur": api.err}
    return finis

def suspendu(etat, now=None):
    t = [S["dernier"]["t"] for S in etat.values() if "suspend" in str(S.get("dernier", {}).get("erreur")).lower()]
    return bool(t) and (now is None or now - M.lire(max(t)) < D.timedelta(hours=20))

def collecter(etat, cle, now, budget=45, client=Client):
    """Tous les sports en parallèle : chacun a son propre quota."""
    F = []; T = []
    if suspendu(etat, now): return F          # compte suspendu : aucun appel pendant 20 heures, puis un seul essai
    def f(sp):
        S = etat.setdefault(sp, {})
        if S.get("version") == 2 and S.get("dernier", {}).get("t") and now - M.lire(S["dernier"]["t"]) < D.timedelta(hours=3): return
        S["version"] = 2
        try: F.extend(un_sport(sp, S, client(SPORTS[sp][0], cle), now, budget))
        except Exception as e: S["dernier"] = {"t": M.iso(now), "erreur": type(e).__name__ + " " + str(getattr(e, "code", ""))}
    if suspendu(etat):
        S = etat.setdefault("Rugby", {})
        try: client(SPORTS["Rugby"][0], cle)("games", date=now.strftime("%Y-%m-%d"))
        except Exception as e:
            for v in etat.values(): v.setdefault("dernier", {}).update(t=M.iso(now), erreur=str(e)[:160] if "suspend" in str(e).lower() else "suspendu, essai en échec")
            return F
    for sp in SPORTS: t = threading.Thread(target=f, args=(sp,)); t.start(); T.append(t)
    for t in T: t.join()
    return F

def controle(etat, rel):
    """Contrôle de fiabilité, sans publier les données : cohérence interne, puis comparaison avec The Odds API sur les mêmes matchs."""
    import resultats as RS
    R = {}
    for sp, S in etat.items():
        V = list(S.get("suivis", {}).values())
        if not V: continue
        marge = [sum(1 / c for c in x["prix"]["ouvert"].values()) - 1 for x in V]; ec = [max(x["p0"][n] * c - 1 for n, c in x["prix"]["ouvert"].items()) for x in V]; d = []; inv = 0
        for x in V:
            for y in rel.values():
                if y["sport"] == sp and abs((M.lire(x["debut"]) - M.lire(y["debut"])).total_seconds()) < 5400 and RS.meme(x["eq"][0], y["eq"][0]) and RS.meme(x["eq"][1], y["eq"][1]) and len(x["p0"]) == len(y["p0"]):
                    e = abs(x["p0"][x["eq"][0]] - y["p0"][y["eq"][0]]); d.append(e); inv += e > .1
        R[sp] = {"matchs": len(V), "pinnacle": sum(x.get("ref") == "Pinnacle" for x in V), "bookmakers": statistics.median(x.get("nb", 0) for x in V), "marge": round(100 * statistics.median(marge), 1),
                 "ecart_max": round(100 * max(ec), 1), "suspects": sum(e > .15 for e in ec), "compares": len(d), "desaccord": round(100 * statistics.median(d), 1) if d else None, "gros_desaccords": inv}
    return R
