"""Pistes trouvées dans l'historique, suivies en direct sur papier : rien n'est joué. Chaque pari note la cote vraiment affichée.

retard    tous les sports : la mine du football (voir retard())
absences  NBA : un titulaire vient d'être déclaré absent -> l'adversaire, à la meilleure cote encore affichée
mitemps   NBA : le total en direct à la pause est au moins 14 points sous celui d'avant-match -> moins de points
fatigue   NHL : l'équipe à domicile a joué une prolongation la veille -> le visiteur
favoris   basket universitaire (cote < 1,50) et MMA (cote < 1,25) -> le favori, à la meilleure cote
Le détail reste dans le dossier privé ; seul le bilan est publié."""
import datetime as D, json, math, os, re, statistics, unicodedata
import alerte, moteur as M, propline as P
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
    for n in ("retard", "france", "allemagne", "meneurs"):
        x = B["ouverts"].get(f"{n} {gr}#{i}")
        if x and "fini" not in x and len(L.get(x["livre"], [])) == len(noms):       # combien de minutes la bonne cote est-elle restée affichée ?
            m = round((now - M.lire(x["t"])).total_seconds() / 60)
            if L[x["livre"]][x["rang"]] * (ALLEMAGNE[x["livre"]] if n == "allemagne" else 1) >= x["cote"] * .995: x["vu"] = m
            else: x["fini"] = m
        if x and pin and len(pin) == len(noms): x["p1"], x["tp"] = round(M.sans_marge(pin)[x["rang"]], 4), M.iso(now)
    if h > .05: retard(S, B, lg, gr, ev, noms, L, now); meneurs(B, lg, gr, ev, noms, L, now)
    if ev["ligne"][0] == "total" and c == "basketball_nba": B["total"][i.split("|")[0]] = [ev["ligne"][1], ev["commence_time"]]
    if ev["ligne"][0] != "h2h": return
    for k in [f"{p}#{i}" for p in NOMS]:
        x = B["ouverts"].get(k)
        if not x: continue
        pin = L.get("pinnacle")
        if pin and len(pin) == len(noms): x["p1"], x["tp"] = round(M.sans_marge(pin)[x["rang"]], 4), M.iso(now)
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

# Allemagne : bookmakers de la liste officielle (GGL) que l'on suit, et part gardée après la taxe de 5,3 % quand le client la paie (relevé du 29/12/2026)
# Winamax : on lit le site français, la cote allemande peut différer. MMA et esport n'y sont presque pas proposés.
ALLEMAGNE = {"tipico": 1, "winamax": 1, "merkurbets": .947, "admiralbet_de": .947, "interwetten": .947, "sport888": .95, "betway": .947}
ALLEMAGNE_SPORTS = {f"{s}{t}" for s in ("Soccer", "Tennis", "Basketball", "Ice Hockey", "American Football", "Volleyball", "Baseball") for t in ("", " Totaux", " Handicap")}
def nets(L, F, r, pin):
    """Même règle de retard, sur la cote nette de taxe."""
    R = []
    for b in F:
        if b not in ALLEMAGNE: continue
        c = L[b][r] * ALLEMAGNE[b]; med = statistics.median(f[r] for d, f in F.items() if d != b); e = min(c * med, c * pin[r]) - 1
        if 1.2 <= c <= 2.5 and .02 < e and c * med - 1 < .3: R.append((round(c, 4), b, e))
    return R

def retard(S, B, lg, gr, ev, noms, L, now):
    """La règle vérifiée sur 57 000 paris de football (2005-2015), 14 000 (2015-2016) et 1 900 (2012-2026) : favori entre 1,20 et 2,50,
    cote d'un bookmaker à plus de 2 % au-dessus du juste prix des autres ET de celui de Pinnacle. Mêmes seuils dans tous les sports, sans réglage."""
    F = {b: M.sans_marge(o) for b, o in L.items() if len(o) == len(noms) and b not in P.SOCIAUX and .97 < sum(1 / c for c in o) < 1.35}; pin = F.get("pinnacle"); t = ev["ligne"]
    if not pin or len(F) < 8: return
    r = max(range(len(noms)), key=lambda k: pin[k]); vus = []
    for b in F:
        if not reel(b): continue
        c = L[b][r]; med = statistics.median(f[r] for d, f in F.items() if d != b); e = min(c * med, c * pin[r]) - 1
        if 1.2 <= c <= 2.5 and .02 < e and c * med - 1 < .3: vus.append((c, b, e))
    for nom, V in (("retard", vus), ("france", [v for v in vus if v[1] in alerte.FRANCE]), ("allemagne", [] if gr not in ALLEMAGNE_SPORTS else nets(L, F, r, pin))):
        k = f"{nom} {gr}#{ev['id']}"
        if not V or k in B["ouverts"] or k in B["vus"]: continue
        c, b, e = max(V); fr = [L[d][r] for d in P.FR if d in L and len(L[d]) == len(noms)]
        B["ouverts"][k] = {"piste": f"{nom} {gr}", "id": ev["id"], "ligue": lg[3:], "debut": ev["commence_time"], "t": M.iso(now), "rang": r, "choix": noms[r], "cote": c, "livre": b, "ecart": round(e, 4), "nb": len(F), "nb_retard": len(V), "nul": len(noms) == 3,
            "type": t[0], "ligne": t[1] if len(t) > 1 else None, "fr": max(fr) if fr else None, "p0": round(pin[r], 4), "p1": round(pin[r], 4), "suite": []}
        B["vus"][k] = M.iso(now)
        if nom == "france" and gr in ("Soccer", "Tennis", "Tennis Totaux", "Tennis Handicap"): alerter(S, B["ouverts"][k], ev.get("affiche") or f"{noms[0]} - {noms[1]}", "Football" if gr == "Soccer" else "Tennis", pin[r], now)

def gain(x, a, b):
    """Gain pour 1 € misé, quarts de but et remboursements compris."""
    d = (a + b - x["ligne"]) * (1 if x["rang"] == 0 else -1) if x["type"] == "total" else (a + x["ligne"] - b) * (1 if x["rang"] == 0 else -1); c = x["cote"] - 1
    u = lambda v: c if v > .01 else -1.0 if v < -.01 else 0.0
    return (u(d - .25) + u(d + .25)) / 2 if x["ligne"] % .5 else u(d)

def lignes(S, k, e, gr, now):
    """Football : handicaps et totaux sur toutes les lignes, quarts compris (historique Bet365 2018-2026 : +3,1 % ± 1,8 sur 9 871 handicaps)."""
    h = (M.lire(e["commence_time"]) - now).total_seconds() / 3600
    if gr not in P.LIGNES or P.coupe(k) or "/" in e["home_team"] or not .05 < h < 72: return
    sp = "" if gr == "Soccer" else gr + " "
    B = base(S); R = {}; H, A = e["home_team"], e["away_team"]
    for b in e.get("bookmakers") or []:
        if b["key"] in P.SOCIAUX or b["key"] in P.BOURSES: continue
        for m in b["markets"]:
            X = m["outcomes"]; v = [x["last_seen_at"] for x in X if x.get("last_seen_at")]
            if m.get("period") or m.get("team") or m.get("suspended_at") or m["key"] not in ("totals", "spreads") or len(X) != 2 or not v or now - M.lire(min(v)) > D.timedelta(minutes=20) or any(not x.get("price") or x.get("point") is None for x in X): continue
            if m["key"] == "totals":
                q = {x["name"]: x for x in X}
                if set(q) != {"Over", "Under"} or q["Over"]["point"] != q["Under"]["point"]: continue
                c, o = ("total", q["Over"]["point"]), [P.decimale(q["Over"]["price"]), P.decimale(q["Under"]["price"])]
            else:
                q = {x.get("side"): x for x in X}
                if set(q) != {"home", "away"} or q["home"]["point"] != -q["away"]["point"]: continue
                c, o = ("hand", q["home"]["point"]), [P.decimale(q["home"]["price"]), P.decimale(q["away"]["price"])]
            if .97 < sum(1 / z for z in o) < 1.2: R.setdefault(c, {}).setdefault(b["key"], o)
    i = "pl-" + str(e["id"])
    for t in ("total", "hand"):
        for zone in ("lignes", "lignesfr"):
            cle_ = f"{zone} {sp}{t}#{i}"; x = B["ouverts"].get(cle_)
            if x: suivre(x, R.get((t, x["ligne"]), {}), now); continue
            if cle_ in B["vus"]: continue
            best = None
            for (u, l), L in R.items():
                if u != t or "pinnacle" not in L or len(L) < 5: continue
                F = {b: M.sans_marge(o) for b, o in L.items()}
                for b, o in L.items():
                    if not reel(b) or zone == "lignesfr" and b not in alerte.FRANCE: continue
                    for r in (0, 1):
                        ecart = o[r] * min(F["pinnacle"][r], statistics.median(f[r] for d, f in F.items() if d != b)) - 1
                        if .02 < ecart < .15 and 1.3 <= o[r] <= 3.5 and (best is None or ecart > best[0]): best = (ecart, l, b, r, o[r], F["pinnacle"][r], len(L))
            if not best: continue
            ec, l, b, r, c, p, n = best; g = f"{l:g}".replace(".", ","); s_ = f"{(l if r == 0 else -l):+g}".replace(".", ",").replace("+0", "0")
            nom = (("Plus de " if r == 0 else "Moins de ") + g + (" buts" if gr in ("Soccer", "Ice Hockey") else "")) if t == "total" else f"{(H, A)[r]} handicap {s_}"
            B["ouverts"][cle_] = x = {"piste": f"{zone} {sp}{t}", "id": i, "ligue": k, "debut": e["commence_time"], "t": M.iso(now), "rang": r, "choix": nom, "cote": c, "livre": b, "ecart": round(ec, 4), "nb": n, "type": t, "ligne": l, "quart": True, "fr": c if b in P.FR else None, "p0": round(p, 4), "p1": round(p, 4), "suite": []}
            B["vus"][cle_] = M.iso(now)
            if zone == "lignesfr": gr in ("Soccer", "Tennis") and alerter(S, x, f"{H} - {A}", "Football" if gr == "Soccer" else "Tennis", p, now)

def suivre(x, L, now):
    """Dernier juste prix de Pinnacle, et durée pendant laquelle la bonne cote est restée affichée."""
    pin = L.get("pinnacle")
    if pin: x["p1"], x["tp"] = round(M.sans_marge(pin)[x["rang"]], 4), M.iso(now)
    if "fini" not in x and x["livre"] in L:
        m = round((now - M.lire(x["t"])).total_seconds() / 60)
        if L[x["livre"]][x["rang"]] >= x["cote"] * .99: x["vu"] = m
        else: x["fini"] = m

def alerter(S, x, affiche, sport, p, now):
    try: alerte.envoyer(base(S).setdefault("alertes", {}), x, affiche, sport, p, now)
    except Exception as e: S.setdefault("erreurs_alerte", []).append(type(e).__name__); S["erreurs_alerte"] = S["erreurs_alerte"][-5:]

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

def mesure(x):
    """Le juste prix a-t-il été relu après la prise du pari, et près du début ? Sinon l'avance ne serait que l'écart du départ, pas une avance sur la cote finale."""
    if not x["p1"]: return False
    if "tp" in x: return M.lire(x["tp"]) - M.lire(x["t"]) >= D.timedelta(minutes=5) and M.lire(x["debut"]) - M.lire(x["tp"]) <= D.timedelta(hours=3)
    return bool(x.get("ancien")) and max(x.get("vu", 0), x.get("fini", 0)) >= 5

def recompter(B):
    """Une seule fois, le 31/12/2026 : l'avance comptait aussi des paris jamais relus. On la refait à partir des paris terminés."""
    if B.get("avance_v2"): return
    T = [("bilan", B.setdefault("bilan", {})), ("livres", B.setdefault("livres", {})), ("livres_j", B.setdefault("livres_j", {}))]
    for _, t in T:
        for z in t.values(): z.update(clv_n=0, clv=0, clv2=0, clv_plus=0)
    J = [x for x in B.get("joueurs", {}).values() if x.get("fin")]
    for x in B.get("clos", []) + J:
        x["ancien"] = True
        if not mesure(x): continue
        v = x["cote"] * x["p1"] - 1; N = []
        if "piste" in x: N = [("bilan", x["piste"])] + ([("bilan", "tient " + x["piste"])] if x.get("vu", 0) >= 4 else []) + ([("bilan", "tranche gros écart")] if x["piste"].startswith("retard ") and x["ecart"] >= .05 else []) + ([("livres", x["livre"])] if x["piste"].split()[0] in ("retard", "lignes", "meneurs") else [])
        else: N = [("bilan", f"joueurs {x['sport'].split('_')[1].upper()} {x['marche']}"), ("livres_j", x["livre"])] + ([("bilan", "tient joueurs")] if x.get("vu", 0) >= 15 else [])
        for t, n in N:
            z = dict(T)[t].get(n)
            if z is not None: z["clv_n"] += 1; z["clv"] = round(z["clv"] + v, 5); z["clv2"] = round(z["clv2"] + v * v, 6); z["clv_plus"] += v > 0
    B["avance_v2"] = True

def ajouter(z, x, y, now):
    """y : gain pour 1 € misé, ou None si le résultat est inconnu (on garde alors seulement l'avance sur la clôture)."""
    for k in ("n", "ok", "gain", "carre", "clv_n", "clv", "clv_plus", "fr", "gain_fr", "sans_res", "clv2", "d_n", "d15", "d60"): z.setdefault(k, 0)
    if "fini" in x or x.get("vu"): z["d_n"] += 1; z["d15"] += x.get("vu", 0) >= 15; z["d60"] += x.get("vu", 0) >= 60
    if y is None: z["sans_res"] += 1
    else:
        z["n"] += 1; z["ok"] += y > 0; z["gain"] = round(z["gain"] + y, 4); z["carre"] = round(z["carre"] + y * y, 4)
        if x["fr"]: z["fr"] += 1; z["gain_fr"] = round(z["gain_fr"] + (x["fr"] - 1 if y > 0 else -1), 4)
    if mesure(x): v = x["cote"] * x["p1"] - 1; z["clv_n"] += 1; z["clv"] = round(z["clv"] + v, 5); z["clv2"] = round(z["clv2"] + v * v, 6); z["clv_plus"] += v > 0

def noter(B, x, y, now):
    """Classement mondial : ce que vaut le retard de chaque bookmaker, tous sports confondus. Les pistes « france » sont exclues pour ne pas compter deux fois."""
    if x["piste"].split()[0] in ("retard", "lignes", "meneurs"): ajouter(B.setdefault("livres", {}).setdefault(x["livre"], {}), x, y, now)

def regler(S, G, now):
    """G : {ligue: matchs terminés} lus ici ; S["finals"] : ceux que le moteur a déjà lus."""
    B = base(S); fin = {k: (float(v[0]), float(v[1])) for k, v in S.get("finals", {}).items()}
    fin.update({"pl-" + str(g["id"]): (float(g["home_score"]), float(g["away_score"])) for L in G.values() for g in L if g.get("status") == "final" and g.get("home_score") is not None and g.get("away_score") is not None})
    for k, x in list(B["ouverts"].items()):
        z = lambda: B["bilan"].setdefault(x["piste"], {}); age = now - M.lire(x["debut"]); f = fin.get(x["id"].split("|")[0]); sans = P.groupe(x["ligue"]) == "Soccer" and P.coupe(x["ligue"]) or P.groupe(x["ligue"]) in P.SANS_SCORE and x.get("type", "h2h") == "h2h"
        if f is None or sans:
            if age > D.timedelta(hours=6 if sans else 96): ajouter(z(), x, None, now); noter(B, x, None, now); del B["ouverts"][k]
            continue
        a, b = f
        if x["piste"] == "mitemps": ok = a + b < x["ligne"]
        elif x.get("quart"): ok = None
        elif x.get("type") == "total": ok = (a + b > x["ligne"]) == (x["rang"] == 0)
        elif x.get("type") == "hand": ok = (a + x["ligne"] > b) == (x["rang"] == 0)
        elif a == b and x.get("nul"): ok = x["rang"] == 2
        elif a == b: del B["ouverts"][k]; continue
        else: ok = x["rang"] == (0 if a > b else 1)
        y = gain(x, a, b) if ok is None else x["cote"] - 1 if ok else -1.0; ajouter(z(), x, y, now); noter(B, x, y, now); x["ok"] = y > 0; x["y"] = round(y, 3)
        if x.get("vu", 0) >= 4: ajouter(B["bilan"].setdefault("tient " + x["piste"], {}), x, y, now)          # la cote était encore là quelques minutes plus tard
        if x["piste"].startswith("retard "):                              # tranches choisies d'avance le 29/12/2026 : gros écart, coupes
            if x["ecart"] >= .05: ajouter(B["bilan"].setdefault("tranche gros écart", {}), x, y, now)
            if any(c in x["ligue"] for c in ("cup", "copa", "coppa", "coupe", "pokal")): ajouter(B["bilan"].setdefault("tranche coupes", {}), x, y, now)
        if x.get("rep") == "oui": ajouter(B["bilan"].setdefault("trouvée " + x["piste"], {}), x, y, now)
        B.setdefault("clos", []).append({c: v for c, v in x.items() if c != "suite" or x["piste"] == "absences"}); del B["ouverts"][k]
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
    try: recompter(B)
    except Exception as e: S["erreur_recompter"] = type(e).__name__
    for c in ("basketball_nba", "hockey_nhl"):
        T[c] = sorted({t for t in T.get(c, []) + S.get("comp", {}).get(c, {}).get("prochains", []) if M.lire(t) > now - D.timedelta(hours=8)})
    import joueurs
    for f in (absences, direct, scores, joueurs.lire, joueurs.regler):
        if api.reste is not None and api.reste < (90 if f is joueurs.regler else garde): continue
        try: f(S, api, now)
        except Exception as e: err.append(f"piste {f.__name__} : {type(e).__name__} {str(e)[:60]}")
    try: import carnet; carnet.clore(S, now)
    except Exception as e: err.append(f"carnet : {type(e).__name__} {str(e)[:50]}")
    try: A = B.setdefault("alertes", {}); alerte.bienvenue(A); alerte.reponses(A, B["ouverts"], now)
    except Exception as e: err.append(f"alerte : {type(e).__name__}")
    vieux = M.iso(now - D.timedelta(days=5)); B["vus"] = {k: t for k, t in B["vus"].items() if t > vieux}; B["total"] = {k: v for k, v in B["total"].items() if v[1] > vieux}; B["prolong"] = {k: v for k, v in B["prolong"].items() if k > vieux[:10]}
    return err

def resume(S):
    B = base(S); R = {}
    for n in NOMS: z = dict(B["bilan"].get(n, {"n": 0})); z["ouverts"] = sum(x["piste"] == n for x in B["ouverts"].values()); R[n] = z
    for n in ("meneurs", "lignes", "lignesfr", "retard", "france", "allemagne", "tient", "trouvée", "tranche"): R[n] = {k: {**B["bilan"].get(k, {}), "ouverts": sum(x["piste"] == k for x in B["ouverts"].values())} for k in sorted({x["piste"] for x in B["ouverts"].values()} | set(B["bilan"])) if k.startswith(n + " ")}
    L = [v for v in B.get("livres", {}).values() if v.get("clv_n", 0) >= 20]; R["monde"] = {"livres": len(B.get("livres", {})), "juges": len(L), "battent": sum(v["clv"] > 0 for v in L)}
    import carnet, ufc; R["carnet"] = carnet.resume(S); R["ufc"] = {**B["bilan"].get("ufc modèle", {}), "ouverts": sum(x["piste"] == "ufc modèle" for x in B["ouverts"].values()), **ufc.resume(B, D.datetime.now(D.timezone.utc))}
    import joueurs; R["joueurs"] = joueurs.resume(B)
    R["alertes"] = alerte.resume(B.get("alertes", {}))
    R["reperes"] = {"blesses": len(B["bless"] or {}), "prolongations": sum(map(len, B["prolong"].values())) // 2, "mots": B["mots"]}; return R
