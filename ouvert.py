"""Données ouvertes, sans clé : NFL (dépôt public nflverse/nfldata sur GitHub), cotes et résultats, saisons 2022 et suivantes.
Les modèles NFL ont été choisis sur 2011-2017 et vérifiés jusqu'à 2021 : tout ce qui suit est nouveau pour eux."""
import csv, io, urllib.request
import moteur as M
URL = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"

def lire():
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "plancher-paper/1.0"}), timeout=60) as r: return r.read().decode("utf-8")

def nfl(texte, depuis=2022):
    dec = lambda a: 1 + a / 100 if a > 0 else 1 + 100 / -a; L = []
    for g in csv.DictReader(io.StringIO(texte)):
        if int(g["season"]) < depuis or not g["result"] or float(g["result"]) == 0: continue
        try: h, a = dec(float(g["home_moneyline"])), dec(float(g["away_moneyline"]))
        except (ValueError, ZeroDivisionError): continue
        if not 1 < 1 / h + 1 / a < 1.1: continue
        n = [g["home_team"], g["away_team"]]; p = M.sans_marge([h, a])
        L.append({"id": "nfl-" + g["game_id"], "sport": "American Football", "ligue": "americanfootball_nfl", "eq": n, "jour": g["gameday"],
                  "p0": dict(zip(n, p)), "prix": {"ouvert": {n[0]: h, n[1]: a}}, "res": n[0] if float(g["result"]) > 0 else n[1]})
    return sorted(L, key=lambda x: (x["jour"], x["id"]))

def jouer(etat, cfg, jour, T, lecteur=lire):
    """Une fois par jour. Au premier passage, rejoue semaine par semaine ; ensuite, seulement les nouveaux matchs."""
    O = etat.setdefault("ouvert", {})
    if O.get("jour") == jour: return 0
    vus = O.get("vus", ""); L = [x for x in nfl(lecteur()) if x["jour"] + x["id"] > vus]; premier = not vus; par = {}
    for x in L: par.setdefault(x["jour"] if premier else jour, []).append(x)
    for j in sorted(par): etat.setdefault("tournoi", {}).update(T.passer(par[j], cfg, j, seul="American Football"))
    if L: O["vus"] = L[-1]["jour"] + L[-1]["id"]
    O["jour"] = jour; O["matchs"] = O.get("matchs", 0) + len(L); return len(L)
