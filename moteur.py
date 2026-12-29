#!/usr/bin/env python3
"""Plancher : moteur de paris sportifs FICTIFS, tous sports. Aucun pari réel n'est jamais placé.

Un passage : lire les cotes -> retirer la marge du bookmaker de référence -> repérer les cotes décalées
-> parier en paper -> relever la cote de clôture -> régler -> apprendre. Bibliothèque standard seulement.
"""
import datetime as D, json, math, os, statistics, sys, time, urllib.error, urllib.parse, urllib.request
ICI = os.path.dirname(os.path.abspath(__file__)); ETAT = os.path.join(ICI, "docs", "data.json"); OBS = os.path.join(ICI, "observations.json"); REL = os.path.join(ICI, "releves.json"); ARCH = os.path.join(ICI, "archive")
# Part de l'écart affiché qui survit à la clôture, avant d'avoir vu un seul pari en direct.
# Football, 13 247 paris 2012-2025 : 0,93 puis 0,81 sur la période de vérification ; ramené à 0,6 car les bookmakers français n'y sont pas.
# Autres sports : 0,3, d'après le tennis 2004-2014 (rendement / écart).
A_PRIORI = {"soccer": 0.6}; DEFAUT = 0.3
POIDS = 50         # l'a priori pèse autant que 50 paris
EV2 = 0.0010       # carré moyen de l'écart affiché avec ces règles

# ------------------------------------------------------------ calculs
def sans_marge(cotes):
    """Probabilités sans marge (méthode puissance)."""
    q = [1 / c for c in cotes]; bas, haut = 0.3, 4.0
    for _ in range(50):
        k = (bas + haut) / 2
        if sum(x ** k for x in q) > 1: bas = k
        else: haut = k
    return [x ** k for x in q]

def a_priori(sport): return next((v for k, v in A_PRIORI.items() if sport.lower().startswith(k)), DEFAUT)

def depart_de(etat, sport):
    """Fiabilité de départ : celle mesurée chez les témoins dès 50 matchs, sinon celle de l'historique."""
    t = etat.get("recherche", {}).get(sport, {})
    return beta(t) if t.get("n", 0) >= 50 else a_priori(sport)

def beta(s):
    """Fiabilité apprise pour un sport : combien vaut vraiment 1 point d'écart affiché."""
    return max(0.0, min(1.0, (s.get("prior", DEFAUT) * POIDS * EV2 + s.get("xy", 0)) / (POIDS * EV2 + s.get("xx", 0))))

def statut(s):
    n = s.get("n", 0)
    if n < 50: return "essai"
    m = s["clv"] / n; e = 1.64 * math.sqrt(max(s["clv2"] / n - m * m, 1e-9) / n)
    return "actif" if m - e > 0 else "coupé" if m + e < 0 else "essai"

def mise(cfg, banque, engage, cote, ev, s):
    """Mise en euros. Elle ne dépasse jamais une part du coussin au-dessus du plancher."""
    st = statut(s)
    if st == "coupé": return 0.0
    avantage = beta(s) * ev
    m = min(cfg["fraction_kelly"] * avantage / (cote - 1) * banque, cfg["plafond_mise"] * banque)
    if st == "essai": m *= 0.5
    m = max(m, cfg["mise_min"]) if avantage > 0 else 0
    m = min(m, cfg["part_coussin"] * (banque - cfg["plancher"] - engage))
    m = math.floor(m * 10 + 1e-9) / 10
    return m if m >= cfg["mise_min"] else 0.0

def feu(s):
    """Un sport n'est déclaré prêt pour du réel que si l'avantage est net ET que le compte paper y gagne."""
    n = s.get("n", 0)
    if n < 300: return f"{n} paris sur 300"
    m = s["clv"] / n; e = 1.96 * math.sqrt(max(s["clv2"] / n - m * m, 1e-9) / n)
    return "avantage non prouvé" if m - e <= 0 else "compte paper négatif" if s.get("gain", 0) <= 0 else "prêt"

def apprendre(s, ev, clv):
    for k, v in (("n", 1), ("clv", clv), ("clv2", clv * clv), ("xy", ev * clv), ("xx", ev * ev)):
        s[k] = s.get(k, 0) + v

# ------------------------------------------------------------ labo : essaie des centaines de stratégies par jour
EV_S, COTE_S, H_S = (0.0, 0.01, 0.02, 0.03, 0.05), (1.8, 2.5, 3.0), (6, 24, 48)   # pas au-delà de 3 : les grosses cotes battent la clôture mais perdent (-8 % sur 2 512 paris)
def valide(r, o):
    """Règle r = {sport, book, ev, cote, h}. Observation o = [match, sport, book, cote, ecart, heures, cloture, t]."""
    return (r["sport"] in (None, o[1]) and r["book"] in (None, o[2]) and o[4] > r["ev"] and o[3] <= r["cote"] and o[5] <= r["h"])

def serie(r, obs):
    """Un seul pari par match, le meilleur écart : sinon on compterait plusieurs fois la même information."""
    b = {}
    for o in obs:
        if valide(r, o) and (o[0] not in b or o[4] > b[o[0]][0]): b[o[0]] = (o[4], o[6])
    return [c for _, c in b.values()]

def t_de(x):
    return statistics.fmean(x) / (statistics.stdev(x) / math.sqrt(len(x)) or 1e-9) if len(x) > 2 else 0.0

def labo(obs, bannies=()):
    """Apprend sur les 70 % les plus anciens, vérifie sur les 30 % récents. Le seuil monte avec le nombre d'essais."""
    obs = sorted((o for o in obs if o[6] is not None), key=lambda o: o[7])
    if len(obs) < 200: return {"testees": 0, "observations": len(obs), "championnes": {}, "podium": []}
    cle = obs[int(len(obs) * .7)][7]; A = [o for o in obs if o[7] < cle]; vus = {o[0] for o in A}
    B = [o for o in obs if o[7] >= cle and o[0] not in vus]; essais = []
    for sp in [None] + sorted({o[1] for o in A}):
        a1 = [o for o in A if sp in (None, o[1])]
        for bk in [None] + sorted({o[2] for o in a1}):
            a2 = [o for o in a1 if bk in (None, o[2])]
            if len(a2) < 40: continue
            for e in EV_S:
                for c in COTE_S:
                    for h in H_S:
                        r = {"sport": sp, "book": bk, "ev": e, "cote": c, "h": h}; x = serie(r, a2)
                        if len(x) >= 40: essais.append((t_de(x), len(x), statistics.fmean(x), r))
    K = max(1, len(essais)); seuil = statistics.NormalDist().inv_cdf(1 - .05 / K); podium = []; champs = {}
    note = lambda e: -e[2] * math.sqrt(e[1]) * min(1, e[0] / seuil)
    def verifier(t, n, m, r):
        y = serie(r, B); ok = t > seuil and len(y) >= 20 and t_de(y) > 1.64
        return {"regle": r, "n": n, "cloture": round(m, 4), "t": round(t, 2), "n_verif": len(y), "cloture_verif": round(statistics.fmean(y), 4) if y else None, "ok": ok}
    bons = sorted((e for e in essais if e[2] > 0 and e[3] not in bannies), key=note)
    # une championne par sport ; "*" sert aux sports qui n'ont pas encore la leur
    for sp in {e[3]["sport"] for e in bons}:
        v = next((v for v in (verifier(*e) for e in [e for e in bons if e[3]["sport"] == sp][:5]) if v["ok"]), None)
        if v: champs[sp or "*"] = v["regle"]
    podium = [verifier(*e) for e in bons[:5]]
    return {"testees": K, "observations": len(obs), "seuil": round(seuil, 2), "podium": podium, "championnes": champs}

# ------------------------------------------------------------ source de cotes
class Api:
    base = "https://api.the-odds-api.com/v4"
    def __init__(self, cle): self.cle = cle; self.reste = None
    def __call__(self, chemin, **p):
        for essai in range(4):          # la source limite la vitesse : on espace, puis on patiente si elle le demande
            time.sleep(0.25 if essai == 0 else 2 * essai)
            try: return self.lire_une_fois(chemin, dict(p))
            except RuntimeError as e:
                if "HTTP 429" not in str(e) or essai == 3: raise
    def lire_une_fois(self, chemin, p):
        p["apiKey"] = self.cle
        try:
            with urllib.request.urlopen(f"{self.base}{chemin}?{urllib.parse.urlencode(p)}", timeout=30) as r:
                x = r.headers.get("x-requests-remaining")
                if x is not None: self.reste = float(x)
                return json.load(r)
        except urllib.error.HTTPError as e:      # ne jamais afficher l'URL : elle contient la clé
            raise RuntimeError(f"{chemin} : réponse HTTP {e.code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            raise RuntimeError(f"{chemin} : {type(e).__name__}") from None

iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
lire = lambda s: D.datetime.fromisoformat(s.replace("Z", "+00:00"))

def neuf(cfg):
    return {"mode": "paper", "depart": cfg["depart"], "plancher": cfg["plancher"], "banque": cfg["depart"], "paris": [],
            "sports": {}, "ligues": {}, "courbe": [], "passages": 0, "labo": {}, "jetons": 3.0, "dernier": None, "reste": None, "journal": []}

def cotes_h2h(bk):
    for m in bk.get("markets", []):
        if m["key"] == "h2h":
            o = {x["name"]: float(x["price"]) for x in m["outcomes"]}
            if len(o) > 1 and all(v > 1 for v in o.values()): return o, m.get("last_update") or bk.get("last_update")
    return None, None

def reference(ev, cfg):
    par = {b["key"]: b for b in ev["bookmakers"]}
    for k in cfg["reference"]:
        if k in par:
            o, maj = cotes_h2h(par[k])
            if o and 1.0 < sum(1 / c for c in o.values()) < 1.10: return dict(zip(o, sans_marge(list(o.values())))), maj, k
    return None, None, None

def relever(rel, cfg, ev, ligue, groupe, now, juste, debut):
    """Garde chaque match lu, pari ou non : prix de tous les bookmakers, juste prix au départ et à la clôture."""
    m = int((debut - now).total_seconds() / 60); p = {k: round(v, 5) for k, v in juste.items()}; R = rel.get(ev["id"])
    if R: R["p1"], R["min1"] = p, m; return
    prix = {}
    for b in ev["bookmakers"]:
        o, maj = cotes_h2h(b)
        if b["key"] in cfg["bookmakers"] + cfg["temoins"] and not (maj and now - lire(maj) > D.timedelta(minutes=20)): prix[b["key"]] = o
    rel[ev["id"]] = {"sport": groupe, "ligue": ligue, "debut": ev["commence_time"], "eq": [ev["home_team"], ev["away_team"]], "vu": iso(now),
                     "min0": m, "p0": p, "prix": {k: v for k, v in prix.items() if v and set(v) == set(p)}, "p1": None, "min1": None, "res": None}

def bilan(lignes):
    """Ce que les matchs terminés apprennent, par sport : retard moyen de chaque bookmaker et progrès du juste prix jusqu'à la clôture."""
    B = {}
    for x in lignes:
        b = B.setdefault(x["sport"], {"matchs": 0, "clotures": 0, "resultats": 0, "ll0": 0.0, "ll1": 0.0, "livres": {}}); b["matchs"] += 1
        clos = x["p1"] and x["min1"] <= 180; q = x["p1"] if clos else x["p0"]; b["clotures"] += bool(clos)
        for k, o in x["prix"].items():
            l = b["livres"].setdefault(k, [0, 0.0, 0]); e = [q[i] * c - 1 for i, c in o.items() if c <= 3]
            l[0] += len(e); l[1] += sum(e); l[2] += sum(v > 0 for v in e)
        if clos and x["res"] in x["p0"]:
            b["resultats"] += 1; b["ll0"] -= math.log(max(x["p0"][x["res"]], 1e-6)); b["ll1"] -= math.log(max(x["p1"][x["res"]], 1e-6))
    return B

def ajouter(A, B):
    for sp, b in B.items():
        a = A.setdefault(sp, {"matchs": 0, "clotures": 0, "resultats": 0, "ll0": 0.0, "ll1": 0.0, "livres": {}})
        for k in ("matchs", "clotures", "resultats", "ll0", "ll1"): a[k] = round(a[k] + b[k], 5)
        for k, l in b["livres"].items(): m = a["livres"].setdefault(k, [0, 0.0, 0]); a["livres"][k] = [m[0] + l[0], round(m[1] + l[1], 5), m[2] + l[2]]

def analyser(etat, cfg, ev, ligue, groupe, now, obs, rel):
    """Met à jour la clôture des paris ouverts, puis cherche un pari."""
    debut = lire(ev["commence_time"])
    if debut <= now: return False
    juste, maj, ref = reference(ev, cfg)
    if not juste: return False
    if ev["id"] in rel: relever(rel, cfg, ev, ligue, groupe, now, juste, debut)
    for o in obs:
        if o[0] == ev["id"] and o[8] in juste and iso(now) > o[7]: o[6] = round(o[3] * juste[o[8]] - 1, 5); o[9] = int((debut - now).total_seconds() / 60)
    deja = [p for p in etat["paris"] if p["match"] == ev["id"]]
    for p in deja:
        if p["etat"] == "ouvert" and p["choix"] in juste and iso(now) > p["pris"]:
            p["cloture"] = round(p["cote"] * juste[p["choix"]] - 1, 5); p["cloture_min"] = int((debut - now).total_seconds() / 60)
    if debut < now + D.timedelta(minutes=3) or (maj and now - lire(maj) > D.timedelta(minutes=20)): return False
    relever(rel, cfg, ev, ligue, groupe, now, juste, debut)
    ch = etat["labo"].get("championnes", {}); cc = groupe if groupe in ch else "*" if "*" in ch else None; champ = ch.get(cc); vu = any(o[0] == ev["id"] for o in obs); h = round((debut - now).total_seconds() / 3600, 1)
    best = None; offres = {}
    for b in ev["bookmakers"]:
        if b["key"] not in cfg["bookmakers"] + cfg["temoins"]: continue     # les témoins étrangers font apprendre, on ne parie jamais chez eux
        o, m2 = cotes_h2h(b)
        if not o or set(o) != set(juste) or (m2 and now - lire(m2) > D.timedelta(minutes=20)): continue
        for nom, c in o.items():
            e = juste[nom] * c - 1; ob = [ev["id"], groupe, b["key"], c, round(e, 5), h, None, iso(now), nom, 9999]
            if 0 < e <= cfg["ev_max"]:
                offres[b["key"], nom] = ob
                if b["key"] in cfg["bookmakers"] and (valide(champ, ob) if champ else e > cfg["ev_min"] and c <= cfg["cote_max"]) and (best is None or e > best[0]): best = (e, nom, c, b["key"])
    if not vu: obs.extend(offres.values())
    if deja: return False
    if not best: return False
    e, nom, c, bk = best; s = etat["sports"].setdefault(groupe, {}); s["prior"] = depart_de(etat, groupe)
    engage = sum(p["mise"] for p in etat["paris"] if p["etat"] == "ouvert")
    etat["paris"].append({"match": ev["id"], "ligue": ligue, "sport": groupe, "affiche": f'{ev["home_team"]} - {ev["away_team"]}',
        "debut": ev["commence_time"], "pris": iso(now), "choix": nom, "cote": c, "book": bk, "ref": ref, "ev": round(e, 5),
        "p": round(juste[nom], 5), "mise": mise(cfg, etat["banque"], engage, c, e, s), "etat": "ouvert", "cloture": None, "championne": cc})
    return True

def regler(etat, p, gagne, now):
    p["etat"] = "annule" if gagne is None else "gagne" if gagne else "perdu"
    p["gain"] = 0 if gagne is None else round(p["mise"] * (p["cote"] - 1) if gagne else -p["mise"], 2)
    etat["banque"] = round(etat["banque"] + p["gain"], 2); p["regle"] = iso(now)
    if p["mise"] and gagne is not None: etat["courbe"].append([iso(now), etat["banque"]])

def passage(etat, cfg, api, now, obs, rel, finis, plus=()):
    j = []; etat.setdefault("labo", {}); rech = etat.setdefault("recherche", {}); savoir = etat.setdefault("savoir", {}); jour = str(now.date())
    # 0. labo : une fois par jour, sur les observations dont la clôture est connue
    if etat["labo"].get("jour") != str(now.date()):
        obs[:] = [o for o in obs if o[9] <= 180 or lire(o[7]) > now - D.timedelta(days=4)][-12000:]
        tous = [o[:8] for o in obs if o[9] <= 180 and lire(o[7]) + D.timedelta(hours=o[5]) < now]
        faits = [o for o in tous if o[2] in cfg["bookmakers"]]; etat["labo_temoins"] = labo([o for o in tous if o[2] in cfg["temoins"]])
        L = etat["labo"]; suivi = L.get("suivi", {}); ban = L.get("bannies", []); tient = {}
        for k, regle in L.get("championnes", {}).items():
            if statut(suivi.get(k, {})) == "coupé": ban = (ban + [regle])[-50:]
            else: tient[k] = regle                                     # garde sa place tant que ses paris la confirment
        r = labo(faits, ban); r["championnes"] = {**r["championnes"], **tient}
        suivi = {k: suivi[k] for k in tient if k in suivi}
        etat["labo"] = dict(r, jour=str(now.date()), suivi=suivi, bannies=ban)
    # 1. apprentissage : dès le coup d'envoi, sans attendre le score (la clôture est un signal bien moins bruité)
    for p in etat["paris"]:
        if not p.get("appris") and lire(p["debut"]) <= now:
            p["appris"] = True
            if p["cloture"] is not None and p.get("cloture_min", 9999) <= 180:
                apprendre(etat["sports"].setdefault(p["sport"], {"prior": a_priori(p["sport"])}), p["ev"], p["cloture"])
                if p.get("championne") in etat["labo"].get("championnes", {}): apprendre(etat["labo"]["suivi"].setdefault(p["championne"], {}), p["ev"], p["cloture"])
    # chaque écart vu chez n'importe quel bookmaker, joué ou non, affine la fiabilité du sport (un seul par match)
    M_ = {}
    for o in obs:
        if len(o) == 10 and lire(o[7]) + D.timedelta(hours=o[5]) <= now:
            o.append(1)
            if o[9] <= 180 and o[6] is not None and o[3] <= cfg["cote_max"] and (o[0] not in M_ or o[4] > M_[o[0]][4]): M_[o[0]] = o
    for o in M_.values(): apprendre(rech.setdefault(o[1], {"prior": a_priori(o[1])}), o[4], o[6])
    actifs = {s["key"]: s for s in api("/sports") if s.get("active") and not s.get("has_outrights")}
    # 2. budget : crédits restants étalés jusqu'à la fin du mois
    fin = (now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) + D.timedelta(days=32)).replace(day=1)
    jours = max((fin - now).total_seconds() / 86400, 0.5)
    reste = api.reste if api.reste is not None else etat["reste"] if etat["reste"] is not None else cfg["credits_mois"]
    ecoule = (now - lire(etat["dernier"])).total_seconds() / 86400 if etat["dernier"] else 0
    par_jour = reste / jours
    jetons = min(etat["jetons"] + ecoule * par_jour, max(4.0, par_jour), reste)
    # 3. résultats
    import resultats
    try: gratuits = resultats.completer(rel, now) if isinstance(api, Api) else 0      # d'abord la source gratuite, puis les crédits
    except Exception as e: gratuits = 0; j.append("résultats gratuits : " + type(e).__name__)
    att = {}
    for x in rel.values():
        if x["res"] is None and D.timedelta(hours=3) < now - lire(x["debut"]) < D.timedelta(days=2.5): att.setdefault(x["ligue"], []).append(now - lire(x["debut"]))
    for lg in sorted({p["ligue"] for p in etat["paris"] if p["etat"] == "ouvert" and now - lire(p["debut"]) > D.timedelta(hours=3)} | {k for k, a in att.items() if len(a) >= 6 or len(a) >= 2 and max(a) > D.timedelta(days=1.8)}):
        L = etat["ligues"].setdefault(lg, {}); ouverts = [p for p in etat["paris"] if p["ligue"] == lg and p["etat"] == "ouvert"]
        if jetons >= 2 and (not L.get("scores") or now - lire(L["scores"]) > D.timedelta(hours=8)):
            L["scores"] = iso(now); jetons -= 2
            try: res = {g["id"]: g for g in api(f"/sports/{lg}/scores", daysFrom=3)}
            except RuntimeError as e: j.append(str(e)); res = {}
            for i, g in res.items():
                if i in rel and g.get("completed") and g.get("scores"):
                    try: sc = {x["name"]: float(x["score"]) for x in g["scores"]}; a, b = sc[g["home_team"]], sc[g["away_team"]]
                    except (KeyError, TypeError, ValueError): continue
                    rel[i]["res"] = g["home_team"] if a > b else g["away_team"] if b > a else "Draw"
            for p in ouverts:
                g = res.get(p["match"])
                if g and g.get("completed") and g.get("scores"):
                    try: sc = {x["name"]: float(x["score"]) for x in g["scores"]}; a, b = sc[g["home_team"]], sc[g["away_team"]]
                    except (KeyError, TypeError, ValueError): continue
                    v = g["home_team"] if a > b else g["away_team"] if b > a else "Draw"
                    nul_ok = p.get("nul", p["sport"].lower().startswith("soccer"))
                    regler(etat, p, None if v == "Draw" and not nul_ok else p["choix"] == v, now)
        for p in ouverts:   # score jamais publié : pari neutralisé, il ne compte ni en gain ni en perte
            if p["etat"] == "ouvert" and now - lire(p["debut"]) > D.timedelta(days=3): regler(etat, p, None, now)
    # matchs terminés : comptés dans le savoir, puis rangés dans l'archive
    for i in [i for i, x in rel.items() if now - lire(x["debut"]) > (D.timedelta(hours=3) if x["res"] else D.timedelta(days=2.5))]: finis.append({"id": i, **rel.pop(i)})
    B = bilan(finis); ajouter(savoir, B)
    import tournoi as T
    if isinstance(api, Api):
        import ouvert
        try: libres = ouvert.jouer(etat, cfg, jour, T)
        except Exception as e: libres = 0; j.append("données ouvertes : " + type(e).__name__)
    else: libres = 0
    etat.setdefault("tournoi", {}).update(T.passer(finis + list(plus), {**cfg, "couverts": etat.get("couverts", [])}, jour))
    jx = etat.setdefault("jours", {}).setdefault(jour, {"lus": 0, "termines": 0, "clotures": 0, "ecarts": 0})
    jx["termines"] += len(finis); jx["clotures"] += sum(b["clotures"] for b in B.values()); jx["ecarts"] += len(M_)
    for k in sorted(etat["jours"])[:-60]: del etat["jours"][k]
    aclore = {}
    for x in rel.values():
        if now + D.timedelta(minutes=3) < lire(x["debut"]) < now + D.timedelta(minutes=180) and (x["min1"] or x["min0"]) > 180: aclore[x["ligue"]] = aclore.get(x["ligue"], 0) + 1
    # 4. choix des compétitions : clôtures imminentes d'abord, puis celles qui apportent le plus de matchs nouveaux
    urgent = {p["ligue"] for p in etat["paris"] if p["etat"] == "ouvert" and now < lire(p["debut"]) < now + D.timedelta(minutes=60)
              and p.get("cloture_min", 9999) > 60}
    cand = []; total = sum(L.get("lus", 0) for L in etat["ligues"].values()) + 1
    if jetons >= 1:
        for k, s in actifs.items():
            L = etat["ligues"].setdefault(k, {})
            if not L.get("evts_maj") or isinstance((L.get("prochains") or [[]])[0], str) or now - lire(L["evts_maj"]) > D.timedelta(hours=6):
                try: L["prochains"] = [[e["commence_time"], e["id"]] for e in api(f"/sports/{k}/events")][:200]; L["evts_maj"] = iso(now)
                except RuntimeError as e: j.append(str(e)); continue
            n = sum(now + D.timedelta(minutes=3) < lire(t) < now + D.timedelta(hours=cfg["horizon_h"]) and i not in rel for t, i in L.get("prochains", []))
            if k in urgent: cand.append((1e9, k))
            else:
                # un crédit rapporte autant que de matchs nouveaux ; un sport déjà bien nourri passe après les autres
                nourri = savoir.get(s.get("group", k), {}).get("matchs", 0) + sum(x["sport"] == s.get("group", k) for x in rel.values())
                sec = (now - lire(L["vu"])).total_seconds() / 3600 if L.get("vu") else 99
                if sec < 1: continue
                val = (n * (0.3 if "utiles" in L and L["lus"] >= 4 and not L["utiles"] else 1) + 0.4 * aclore.get(k, 0)) / math.sqrt(1 + nourri / 50)
                if val >= 1: cand.append((val, k))
    trouves = lus = 0
    for _, k in sorted(cand, reverse=True):
        if jetons < 1: break
        L = etat["ligues"][k]; jetons -= 1; L["lus"] = L.get("lus", 0) + 1; L["vu"] = iso(now); lus += 1
        try: evts = api(f"/sports/{k}/odds", bookmakers=",".join(cfg["reference"] + cfg["bookmakers"] + cfg["temoins"]), markets="h2h", oddsFormat="decimal",
                        commenceTimeFrom=iso(now), commenceTimeTo=iso(now + D.timedelta(hours=cfg["horizon_h"])))
        except RuntimeError as e: j.append(str(e)); continue
        for ev in evts:
            avant = len(etat["paris"]); no = len(obs); nr = len(rel)
            if analyser(etat, cfg, ev, k, actifs[k].get("group", k), now, obs, rel): trouves += 1; L["trouves"] = L.get("trouves", 0) + 1
            L["utiles"] = L.get("utiles", 0) + len(rel) - nr; jx["lus"] += len(rel) - nr
            if len(etat["paris"]) > avant: etat["paris"][-1]["nul"] = any("Draw" in (cotes_h2h(b)[0] or {}) for b in ev["bookmakers"])
    etat.update(jetons=round(jetons, 3), dernier=iso(now), reste=api.reste, passages=etat["passages"] + 1)
    for k, s in etat["sports"].items():
        q = [p for p in etat["paris"] if p["sport"] == k and p["mise"] and p["etat"] in ("gagne", "perdu")]
        s["regles"] = len(q); s["mises"] = round(sum(p["mise"] for p in q), 2); s["gain"] = round(sum(p["gain"] for p in q), 2)
    for s in rech.values(): s["beta"] = round(beta(s), 3)
    for s in etat["sports"].values(): s["beta"] = round(beta(s), 3); s["statut"] = statut(s); s["feu"] = feu(s)
    etat["journal"] = ([{"t": iso(now), "lues": lus, "trouves": trouves, "gratuits": gratuits, "ouverts": libres, "erreurs": j[:5]}] + etat["journal"])[:50]
    return etat

def diagnostic(cfg, api, now, n=15):
    """Mesure sans parier (n crédits au plus) : à quelle distance du juste prix cote chaque bookmaker ?
    Les témoins étrangers servent à distinguer un défaut du moteur d'un vrai manque de bonnes cotes en France."""
    temoins = cfg["temoins"]
    sp = [s for s in api("/sports") if s.get("active") and not s.get("has_outrights")]
    print(len(sp), "compétitions ouvertes, crédits restants :", api.reste); lus = 0; E = {}; M_ = {}; rejets = {}; matchs = refs = 0; tops = []
    for s in sorted(sp, key=lambda s: not s["group"].lower().startswith("soccer")):
        if lus == n: break
        if not any(now < lire(e["commence_time"]) < now + D.timedelta(hours=cfg["horizon_h"]) for e in api(f"/sports/{s['key']}/events")): continue
        lus += 1; livres = cfg["bookmakers"] + list(temoins)
        for e in api(f"/sports/{s['key']}/odds", bookmakers=",".join(cfg["reference"] + livres), markets="h2h", oddsFormat="decimal"):
            if lire(e["commence_time"]) <= now: continue
            matchs += 1; juste, maj, _ = reference(e, cfg)
            if not juste: continue
            refs += 1
            for b in e["bookmakers"]:
                if b["key"] not in livres: continue
                o, m2 = cotes_h2h(b)
                r = "pas de cotes" if not o else "issues différentes" if set(o) != set(juste) else "cotes anciennes" if m2 and now - lire(m2) > D.timedelta(minutes=20) else None
                if r: rejets[b["key"], r] = rejets.get((b["key"], r), 0) + 1; continue
                M_.setdefault(b["key"], []).append(sum(1 / c for c in o.values()) - 1)
                for k, c in o.items():
                    x = juste[k] * c - 1
                    if c <= cfg["cote_max"]: E.setdefault(b["key"], []).append(x)
                    tops.append((round(x, 4), b["key"], s["key"], k, c, round(1 / juste[k], 3)))
    print(lus, "compétitions lues,", matchs, "matchs,", refs, "avec référence")
    for k in cfg["bookmakers"] + list(temoins):
        x = sorted(E.get(k, []))
        if x: print(f"{k:14} {len(x):4} cotes <= {cfg['cote_max']:g} | marge médiane {100*statistics.median(M_[k]):.1f} % | écart médian {100*statistics.median(x):+.1f} % | meilleur {100*x[-1]:+.1f} % | au-dessus de 0 : {sum(v > 0 for v in x)} | au-dessus de {100*cfg['ev_min']:g} % : {sum(v > cfg['ev_min'] for v in x)}")
    print("rejets", rejets)
    for t in sorted(tops, reverse=True)[:12]: print("  ", t)
    print("crédits restants :", api.reste, "- diagnostic terminé, aucun pari pris")

def main():
    cfg = json.load(open(os.path.join(ICI, "config.json"), encoding="utf-8")); cle = os.environ.get("ODDS_API_KEY", "").strip()
    if not cle: sys.exit("Clé absente : ajoute le secret ODDS_API_KEY.")
    if "--diagnostic" in sys.argv: return diagnostic(cfg, Api(cle), D.datetime.now(D.timezone.utc))
    etat = json.load(open(ETAT, encoding="utf-8")) if os.path.exists(ETAT) else neuf(cfg)
    obs = json.load(open(OBS, encoding="utf-8")) if os.path.exists(OBS) else []
    rel = json.load(open(REL, encoding="utf-8")) if os.path.exists(REL) else {}; finis = []
    now = D.datetime.now(D.timezone.utc).replace(microsecond=0); plus = []; c2 = os.environ.get("API_SPORTS_KEY", "").strip()
    if c2:
        import apisports
        f2 = os.path.join(ICI, "prive", "apisports.json"); e2 = json.load(open(f2, encoding="utf-8")) if os.path.exists(f2) else {}
        plus = apisports.collecter(e2, c2, now)
        etat["apisports"] = {k: {**v.get("dernier", {}), "finis": v.get("finis", 0)} for k, v in e2.items()}
        etat["couverts"] = [] if apisports.suspendu(e2) else sorted(k for k, v in e2.items() if v.get("suivis") or v.get("finis"))
        os.makedirs(os.path.dirname(f2), exist_ok=True)
        with open(f2, "w", encoding="utf-8") as g: json.dump(e2, g, ensure_ascii=False)
        for k, v in etat["apisports"].items(): print(k, v)
        etat["controle"] = apisports.controle(e2, rel)
        for k, v in etat["controle"].items(): print("controle", k, v)
    etat = passage(etat, cfg, Api(cle), now, obs, rel, finis, plus)
    if finis:
        os.makedirs(ARCH, exist_ok=True)
        for x in finis:
            with open(os.path.join(ARCH, x["debut"][:7] + ".jsonl"), "a", encoding="utf-8") as g: g.write(json.dumps(x, ensure_ascii=False) + "\n")
    lignes = lambda x: "[" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in x) + "]"
    for f, t in ((OBS, lignes(obs)), (REL, json.dumps(rel, ensure_ascii=False, indent=0)), (ETAT, json.dumps(etat, ensure_ascii=False, indent=0))):
        with open(f + ".tmp", "w", encoding="utf-8") as g: g.write(t)
        os.replace(f + ".tmp", f)
    print(json.dumps(etat["journal"][0], ensure_ascii=False), "banque", etat["banque"], "crédits", etat["reste"])
if __name__ == "__main__": main()
