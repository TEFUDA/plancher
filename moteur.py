#!/usr/bin/env python3
"""Plancher : moteur de paris sportifs FICTIFS, tous sports. Aucun pari réel n'est jamais placé.

Un passage : lire les cotes -> retirer la marge du bookmaker de référence -> repérer les cotes décalées
-> parier en paper -> relever la cote de clôture -> régler -> apprendre. Bibliothèque standard seulement.
"""
import gzip, datetime as D, json, math, os, statistics, sys, time, urllib.error, urllib.parse, urllib.request
ICI = os.path.dirname(os.path.abspath(__file__)); ETAT = os.path.join(ICI, "docs", "data.json"); OBS = os.path.join(ICI, "prive", "observations.json"); REL = os.path.join(ICI, "prive", "releves.json"); ARCH = os.path.join(ICI, "prive", "archive")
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

def a_priori(sport): return DEFAUT if sport.endswith((" Totaux", " Handicap")) else next((v for k, v in A_PRIORI.items() if sport.lower().startswith(k)), DEFAUT)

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
    m = math.floor(min(m, cfg["mise_max"]) * 10 + 1e-9) / 10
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
    return {"mode": "paper", "depart": cfg["depart"], "plancher": round(cfg["depart"] * cfg["part_plancher"], 2), "banque": cfg["depart"], "paris": [],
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

def cloture_sure(x):
    """Une équipe renommée entre deux lectures : la clôture ne porte plus les mêmes noms que le départ, on l'ignore (le match compte sans clôture)."""
    if x["p1"] and set(x["p1"]) != set(x["p0"]): x["p1"] = x["min1"] = None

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
    best = None; offres = {}; R_ = {"vote_min": {}, **cfg, **cfg.get("reglages", {}).get(groupe, {})}        # chaque sport a ses propres réglages de départ
    for b in ev["bookmakers"]:
        if b["key"] not in cfg["bookmakers"] + cfg["temoins"]: continue     # les témoins étrangers font apprendre, on ne parie jamais chez eux
        o, m2 = cotes_h2h(b)
        if not o or set(o) != set(juste) or (m2 and now - lire(m2) > D.timedelta(minutes=20)): continue
        for nom, c in o.items():
            vt = None
            if ev.get("livres") and groupe in R_["vote_min"] and ev.get("ligne", ["h2h"])[0] == "h2h":
                import propline
                od = [ev["home_team"], ev["away_team"]] + (["Draw"] if len(juste) == 3 else []); vt = propline.vote(groupe, [juste[z] for z in od], od.index(nom), c, ev["livres"])
            e = juste[nom] * c - 1; ob = [ev["id"], groupe, b["key"], c, round(e, 5), h, None, iso(now), nom, 9999]
            if 0 < e <= cfg["ev_max"]:
                offres[b["key"], nom] = ob
                if b["key"] in cfg["bookmakers"] and (valide(champ, ob) if champ else vt >= R_["vote_min"][groupe] and e > 0 if vt is not None else e > R_["ev_min"] and R_.get("cote_min", 1) <= c <= R_["cote_max"] and (not cfg.get("favori_seul") or juste[nom] == max(juste.values()))) and (best is None or e > best[0]): best = (e, nom, c, b["key"], vt)
    if not vu: obs.extend(offres.values())
    if deja: return False
    if not best or any(p["etat"] == "ouvert" and p["match"].split("|")[0] == ev["id"].split("|")[0] for p in etat["paris"]): return False      # un seul pari par match, tous types confondus
    e, nom, c, bk, vt = best; s = etat["sports"].setdefault(groupe, {}); s["prior"] = depart_de(etat, groupe)
    engage = sum(p["mise"] for p in etat["paris"] if p["etat"] == "ouvert")
    etat["paris"].append({"match": ev["id"], "ligue": ligue, "sport": groupe, "affiche": ev.get("affiche") or f'{ev["home_team"]} - {ev["away_team"]}',
        "debut": ev["commence_time"], "pris": iso(now), "choix": nom, "cote": c, "book": bk, "ref": ref, "ev": round(e, 5),
        "p": round(juste[nom], 5), "mise": mise(cfg, etat["banque"], engage, c, e, s), "etat": "ouvert", "vote": vt, "cloture": None, "championne": cc})
    return True

def apport(etat, cfg, now):
    """Versement mensuel de la banque principale. Le plancher suit le total versé. Un versement n'est jamais compté comme un gain."""
    mois = now.strftime("%Y-%m")
    if "verse" not in etat:
        etat["banque"] = round(cfg["depart"] + etat["banque"] - etat["depart"], 2); etat["depart"] = etat["verse"] = cfg["depart"]; etat["mois"] = mois
    while etat["mois"] < mois:
        a, m = map(int, etat["mois"].split("-")); etat["mois"] = f"{a + 1}-01" if m == 12 else f"{a}-{m + 1:02d}"
        etat["banque"] = round(etat["banque"] + cfg["apport_mensuel"], 2); etat["verse"] = round(etat["verse"] + cfg["apport_mensuel"], 2); etat["courbe"].append([iso(now), etat["banque"], cfg["apport_mensuel"]])
    etat["plancher"] = round(cfg["part_plancher"] * etat["verse"], 2)
    return {**cfg, "plancher": etat["plancher"]}

def regler(etat, p, gagne, now):
    p["etat"] = "annule" if gagne is None else "gagne" if gagne else "perdu"
    p["gain"] = 0 if gagne is None else round(p["mise"] * (p["cote"] - 1) if gagne else -p["mise"], 2)
    etat["banque"] = round(etat["banque"] + p["gain"], 2); p["regle"] = iso(now)
    if p["mise"] and gagne is not None: etat["courbe"].append([iso(now), etat["banque"]])

def lire_propline(etat, cfg, pl, now, obs, rel, j, jx, rapide=0):
    """Lit PropLine et cherche des paris. Sans résultat fiable dans un sport, on apprend par la clôture mais on ne parie pas."""
    import propline, pistes
    muet = {**cfg, "bookmakers": [], "temoins": cfg["bookmakers"] + cfg["temoins"]}; trouves = 0
    try: E = propline.cotes(pl[0], pl[1], now, cfg["horizon_h"], rapide=rapide)
    except RuntimeError as e: E = []; j.append(str(e))
    for lg, gr, juge, ev in E:
        if ev["ligne"][0] == "h2h" and ev["id"] not in rel and propline.double(ev, rel, True): continue
        nr = len(rel); avant = len(etat["paris"])
        if analyser(etat, cfg if juge else muet, ev, lg, gr, now, obs, rel): trouves += 1
        try: pistes.lire_match(pl[0], lg, gr, ev, now)
        except Exception as e: j.append("pistes : " + type(e).__name__)
        if ev["id"] in rel:
            if ev["id"] in pl[2]: propline.chronometrer(etat.setdefault("vitesse", {}), pl[2][ev["id"]], ev["livres"], now)
            propline.suivre(pl[2], ev, now)
        if len(rel) > nr: rel[ev["id"]].update(ligne=ev["ligne"], affiche=ev["affiche"], **({"f": ev["f"]} if ev["f"] else {}))
        jx["propline"] += len(rel) - nr; jx["lus"] += len(rel) - nr
        if len(etat["paris"]) > avant: etat["paris"][-1]["nul"] = any("Draw" in (cotes_h2h(b)[0] or {}) for b in ev["bookmakers"])
    j += pistes.tic(pl[0], pl[1], now); etat["pistes"] = pistes.resume(pl[0])
    P = {}
    for i, x in rel.items():
        if i.startswith("pl-"):
            q = P.setdefault(x["sport"], [0, 0, 0]); q[0] += 1; q[1] += any(k.endswith("_fr") for k in x["prix"]); q[2] += propline.juge(pl[0], x["ligue"][3:], x.get("ligne", ["h2h"])[0] != "h2h")
    etat["propline"] = {"t": iso(now), "reste": pl[1].reste, "requetes": pl[1].n, "bookmakers": len({b for c in pl[2].values() for b in c["n1"]}), "cotes": sum(len(o) for c in pl[2].values() for o in c["n1"].values()),
        "infos": sum(any(None not in v[2:6] for v in x["f"].values()) for x in rel.values() if x.get("f")), "sports": {k: {"suivis": v[0], "cotes_fr": v[1], "resultats": v[2]} for k, v in sorted(P.items())}, "erreurs": pl[0].get("erreurs", [])}
    return trouves

def passage(etat, cfg, api, now, obs, rel, finis, plus=(), pl=None):
    """pl : (état privé, client, carnet des cotes) de PropLine, ou rien."""
    cfg = apport(etat, cfg, now); j = []; etat.setdefault("labo", {}); rech = etat.setdefault("recherche", {}); savoir = etat.setdefault("savoir", {}); jour = str(now.date())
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
    if pl:
        import propline
        try: gagnants = propline.scores(pl[0], pl[1], rel, now)
        except RuntimeError as e: gagnants = {}; j.append(str(e))
        for i, g in gagnants.items():
            rel[i]["res"] = g; gratuits += 1
        for p in etat["paris"]:
            if p["etat"] == "ouvert" and p["match"] in gagnants: regler(etat, p, None if gagnants[p["match"]] == "Draw" and not p.get("nul") else p["choix"] == gagnants[p["match"]], now)
    for p in etat["paris"]:
        if p["etat"] == "ouvert" and p["ligue"].startswith("pl-") and now - lire(p["debut"]) > D.timedelta(days=3): regler(etat, p, None, now)
    att = {}
    for x in rel.values():
        if x["ligue"].startswith("pl-"): continue
        if x["res"] is None and D.timedelta(hours=3) < now - lire(x["debut"]) < D.timedelta(days=2.5): att.setdefault(x["ligue"], []).append(now - lire(x["debut"]))
    for lg in sorted({p["ligue"] for p in etat["paris"] if p["etat"] == "ouvert" and not p["ligue"].startswith("pl-") and now - lire(p["debut"]) > D.timedelta(hours=3)} | {k for k, a in att.items() if len(a) >= 6 or len(a) >= 2 and max(a) > D.timedelta(days=1.8)}):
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
    for x in finis: cloture_sure(x)
    if pl:
        import propline
        for x in finis:
            c = pl[2].pop(x["id"], None)
            if c: propline.noter(etat.setdefault("livres", {}), x, c); x["livres"] = c
    B = bilan(finis); ajouter(savoir, B)
    import tournoi as T
    if isinstance(api, Api):
        import ouvert
        if not etat.get("nfl_apports"):              # la NFL est rejouée depuis 2022 avec les versements mensuels
            etat["nfl_apports"] = True; etat["ouvert"] = {}; f = os.path.join(T.DD, "American Football.json")
            if os.path.exists(f): os.remove(f)
        try: libres = ouvert.jouer(etat, cfg, jour, T)
        except Exception as e: libres = 0; j.append("données ouvertes : " + type(e).__name__)
    else: libres = 0
    etat.setdefault("tournoi", {}).update(T.passer(finis + [{**x, "sport": x["sport"] + " Infos"} for x in finis if x.get("f") and x["ligne"][0] == "h2h"] + list(plus), {**cfg, "couverts": etat.get("couverts", [])}, jour))
    jx = etat.setdefault("jours", {}).setdefault(jour, {"lus": 0, "termines": 0, "clotures": 0, "ecarts": 0})
    jx["termines"] += len(finis); jx["clotures"] += sum(b["clotures"] for b in B.values()); jx["ecarts"] += len(M_)
    for k in sorted(etat["jours"])[:-60]: del etat["jours"][k]
    aclore = {}
    for x in rel.values():
        if now + D.timedelta(minutes=3) < lire(x["debut"]) < now + D.timedelta(minutes=180) and (x["min1"] or x["min0"]) > 180: aclore[x["ligue"]] = aclore.get(x["ligue"], 0) + 1
    # 3 bis. PropLine : source principale, gratuite
    jx.setdefault("propline", 0); trouves = lire_propline(etat, cfg, pl, now, obs, rel, j, jx) if pl else 0; lus = 0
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
    for _, k in sorted(cand, reverse=True):
        if jetons < 1: break
        L = etat["ligues"][k]; jetons -= 1; L["lus"] = L.get("lus", 0) + 1; L["vu"] = iso(now); lus += 1
        try: evts = api(f"/sports/{k}/odds", bookmakers=",".join(cfg["reference"] + cfg["bookmakers"] + cfg["temoins"]), markets="h2h", oddsFormat="decimal",
                        commenceTimeFrom=iso(now), commenceTimeTo=iso(now + D.timedelta(hours=cfg["horizon_h"])))
        except RuntimeError as e: j.append(str(e)); continue
        for ev in evts:
            if pl and ev["id"] not in rel and propline.double(ev, rel, False): continue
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
    PR = os.path.join(ICI, "prive"); os.makedirs(PR, exist_ok=True); fp = os.path.join(PR, "propline.json"); finis = []
    ouvre = lambda f, x: json.load(open(f, encoding="utf-8")) if os.path.exists(f) else x
    obs, rel, sp = ouvre(OBS, None), ouvre(REL, None), ouvre(fp, {})
    if obs is None: obs = ouvre(os.path.join(ICI, "observations.json"), [])       # première fois : reprise des anciens fichiers publics
    if rel is None: rel = ouvre(os.path.join(ICI, "releves.json"), {})
    if not os.path.exists(ARCH) and os.path.isdir(os.path.join(ICI, "archive")): import shutil; shutil.copytree(os.path.join(ICI, "archive"), ARCH)
    c3 = os.environ.get("PROPLINE_API_KEY", "").strip()
    import propline; fc = os.path.join(PR, "livres.json"); carnet = ouvre(fc, {}); pl = (sp, propline.Api(c3), carnet) if c3 else None
    # mesures abîmées par un ancien mélange de fichiers : on les écarte plutôt que de compter faux
    bon = lambda v, n: isinstance(v, list) and len(v) == n and all(isinstance(z, (int, float)) for z in v)
    if not etat.get("mesures_v2"): etat["mesures_v2"] = True; etat["vitesse"] = {}; etat["livres"] = {}
    etat["vitesse"] = {k: v for k, v in etat.get("vitesse", {}).items() if bon(v, 4)}
    now = D.datetime.now(D.timezone.utc).replace(microsecond=0)
    # collecte API-Sports : elle tourne sur l'ordinateur de Loïc (collecteur.py) ; ici, on lit seulement son résumé
    f2 = os.path.join(ICI, "docs", "collecte.json"); c = json.load(open(f2, encoding="utf-8")) if os.path.exists(f2) else {}
    frais = bool(c) and now - lire(c["t"]) < D.timedelta(hours=36)
    etat["couverts"] = c["couverts"] if frais else []; etat["apisports"] = c.get("apisports", {}); etat["controle"] = c.get("controle", {}); etat["collecte"] = {"t": c.get("t"), "probleme": c.get("probleme"), "frais": frais}
    etat.setdefault("tournoi", {}).update(c.get("tournoi", {}))
    etat = passage(etat, cfg, Api(cle), now, obs, rel, finis, pl=pl)
    if finis:
        os.makedirs(ARCH, exist_ok=True)
        for x in finis:
            with gzip.open(os.path.join(ARCH, x["debut"][:7] + ".jsonl.gz"), "at", encoding="utf-8") as g: g.write(json.dumps(x, ensure_ascii=False) + "\n")
    lignes = lambda x: "[" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in x) + "]"
    def garder():
        if etat.get("pistes"):
            os.makedirs(os.path.join(ICI, "docs", "direct"), exist_ok=True)
            with open(os.path.join(ICI, "docs", "direct", "pistes.json"), "w", encoding="utf-8") as g: json.dump({"t": etat["dernier"], **etat["pistes"]}, g, ensure_ascii=False)
        for f, t in ((OBS, lignes(obs)), (REL, json.dumps(rel, ensure_ascii=False, indent=0)), (ETAT, json.dumps(etat, ensure_ascii=False, indent=0)), (fp, json.dumps(sp)), (fc, json.dumps(carnet, separators=(",", ":")))):
            with open(f + ".tmp", "w", encoding="utf-8") as g: g.write(t)
            os.replace(f + ".tmp", f)
    garder(); bilan_ = lambda: print("PropLine", json.dumps(etat.get("propline"), ensure_ascii=False), "| ouvertes", sum(p["etat"] == "ouvert" for p in etat["paris"]), "| suivis", len(rel), "| observations", len(obs), flush=True)
    print(json.dumps(etat["journal"][0], ensure_ascii=False), "banque", etat["banque"], "crédits", etat["reste"]); bilan_()
    # lecture rapide : toutes les 4 minutes jusqu'à la fin du créneau, le quota restant étant étalé jusqu'à minuit UTC
    fin = time.time() + 60 * float(os.environ.get("RAPIDE") or 0); tours = 0
    while pl and time.time() + 260 < fin:
        time.sleep(240); now = D.datetime.now(D.timezone.utc).replace(microsecond=0)
        jx = etat["jours"].setdefault(str(now.date()), {"lus": 0, "termines": 0, "clotures": 0, "ecarts": 0}); jx.setdefault("propline", 0)
        reste = pl[1].reste if pl[1].reste is not None else 300; tranches = max(1, (24 - now.hour - now.minute / 60) * 12)
        n = min(6, int((reste - 200) / tranches + .5)); j = []
        if n < 1: continue
        lire_propline(etat, apport(etat, cfg, now), pl, now, obs, rel, j, jx, rapide=n); tours += 1; garder()
        if j: print(j[:3], flush=True)
    if tours: print("lectures rapides :", tours); bilan_()
    print("PISTES", json.dumps(etat.get("pistes"), ensure_ascii=False)); V = etat.get("vitesse", {})
    if V: print("vitesse", json.dumps({k: v for k, v in sorted(V.items(), key=lambda z: -z[1][1])[:25]}), "| total", [sum(v[i] for v in V.values()) for i in range(4)])
if __name__ == "__main__": main()
