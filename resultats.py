"""Résultats gratuits : TheSportsDB (clé publique « 123 », 30 requêtes par minute). Aucune page web n'est aspirée."""
import json, re, sys, time, unicodedata, urllib.request
BASE = "https://www.thesportsdb.com/api/v1/json/123/"
LIGUES = {"soccer_epl": 4328, "soccer_efl_champ": 4329, "soccer_spl": 4330, "soccer_germany_bundesliga": 4331, "soccer_italy_serie_a": 4332, "soccer_france_ligue_one": 4334,
    "soccer_spain_la_liga": 4335, "soccer_netherlands_eredivisie": 4337, "soccer_belgium_first_div": 4338, "soccer_turkey_super_league": 4339, "soccer_portugal_primeira_liga": 4344,
    "soccer_usa_mls": 4346, "soccer_australia_aleague": 4356, "soccer_italy_serie_b": 4394, "soccer_england_league1": 4396, "soccer_england_league2": 4397, "soccer_germany_bundesliga2": 4399,
    "soccer_spain_segunda_division": 4400, "soccer_france_ligue_two": 4401, "icehockey_nhl": 4380, "basketball_nba": 4387, "americanfootball_nfl": 4391, "baseball_mlb": 4424, "mma_mixed_martial_arts": 4443,
    "tennis_atp": 4464, "americanfootball_ncaaf": 4479, "tennis_wta": 4517, "basketball_euroleague": 4546, "basketball_ncaab": 4607, "basketball_nbl": 4634, "cricket_big_bash": 4461}
FINI = {"FT", "AOT", "AP", "AET", "PEN", "Match Finished", "After Over Time", "After Penalties"}
def lire(chemin):
    with urllib.request.urlopen(urllib.request.Request(BASE + chemin, headers={"User-Agent": "plancher-paper/1.0"}), timeout=30) as r: return json.load(r)

VAGUES = {"fc", "afc", "cf", "sc", "ac", "as", "the", "de", "club", "city", "united", "town", "real", "sporting", "athletic", "and"}
def mots(n):
    m = set(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower())); return m - VAGUES or m
def meme(a, b):
    x, y = mots(a), mots(b); return bool(x & y) and (x <= y or y <= x or len(x & y) / len(x | y) >= .5)

def completer(rel, now, lecteur=lire, budget=8, pause=6.0):
    """Cherche gratuitement le score des matchs suivis. S'arrête dès que la source demande de ralentir. Rend le nombre de scores trouvés."""
    import datetime as D
    att = {}
    for i, x in rel.items():
        d = D.datetime.fromisoformat(x["debut"].replace("Z", "+00:00"))
        if x["res"] is None and x["ligue"] in LIGUES and D.timedelta(hours=3) < now - d < D.timedelta(days=2.5): att.setdefault((x["ligue"], d.date().isoformat()), []).append(i)
    n = 0
    for k, ((lg, jour), ids) in enumerate(sorted(att.items(), key=lambda z: -len(z[1]))[:budget]):
        if k: time.sleep(pause)
        try: E = lecteur(f"eventsday.php?d={jour}&l={LIGUES[lg]}").get("events") or []
        except Exception as e:
            if getattr(e, "code", 0) == 429: break
            continue
        for e in E:
            try: a, b = float(e["intHomeScore"]), float(e["intAwayScore"])
            except (KeyError, TypeError, ValueError): continue
            if e.get("strStatus") not in FINI: continue
            ok = [i for i in ids if meme(rel[i]["eq"][0], e["strHomeTeam"]) and meme(rel[i]["eq"][1], e["strAwayTeam"])]
            if len(ok) != 1: continue                    # au moindre doute sur les équipes, on ne règle pas
            x = rel[ok[0]]; r = x["eq"][0] if a > b else x["eq"][1] if b > a else "Draw"
            if r in x["p0"]: x["res"] = r; n += 1
    return n
