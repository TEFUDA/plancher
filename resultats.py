"""Résultats gratuits : TheSportsDB (clé publique « 123 », 30 requêtes par minute). Aucune page web n'est aspirée."""
import json, re, sys, time, unicodedata, urllib.request
BASE = "https://www.thesportsdb.com/api/v1/json/123/"
LIGUES = {"soccer_epl": 4328, "soccer_efl_champ": 4329, "soccer_spl": 4330, "soccer_germany_bundesliga": 4331, "soccer_italy_serie_a": 4332, "soccer_france_ligue_one": 4334,
    "soccer_spain_la_liga": 4335, "soccer_netherlands_eredivisie": 4337, "soccer_belgium_first_div": 4338, "soccer_turkey_super_league": 4339, "soccer_portugal_primeira_liga": 4344,
    "soccer_usa_mls": 4346, "soccer_australia_aleague": 4356, "soccer_italy_serie_b": 4394, "soccer_england_league1": 4396, "soccer_england_league2": 4397, "soccer_germany_bundesliga2": 4399,
    "soccer_spain_segunda_division": 4400, "soccer_france_ligue_two": 4401, "icehockey_nhl": 4380, "basketball_nba": 4387, "americanfootball_nfl": 4391, "baseball_mlb": 4424, "mma_mixed_martial_arts": 4443,
    "tennis_atp": 4464, "americanfootball_ncaaf": 4479, "tennis_wta": 4517, "basketball_euroleague": 4546, "basketball_ncaab": 4607, "basketball_nbl": 4634, "cricket_big_bash": 4461}
def lire(chemin):
    time.sleep(2.2)
    with urllib.request.urlopen(urllib.request.Request(BASE + chemin, headers={"User-Agent": "plancher-paper/1.0"}), timeout=30) as r: return json.load(r)
if __name__ == "__main__":
    for k, i in LIGUES.items():
        try: n = (lire(f"lookupleague.php?id={i}").get("leagues") or [{}])[0].get("strLeague")
        except Exception as e: n = type(e).__name__ + str(getattr(e, "code", ""))
        t = []
        for d in ("2026-12-26", "2026-12-27"):
            try: E = lire(f"eventsday.php?d={d}&l={i}").get("events") or []
            except Exception as e: t.append(type(e).__name__ + str(getattr(e, "code", ""))); continue
            t.append((len(E), sum(e.get("intHomeScore") is not None for e in E), (E[0]["strHomeTeam"], E[0]["strAwayTeam"], E[0]["intHomeScore"], E[0]["intAwayScore"], E[0]["strStatus"]) if E else None))
        print(k, i, n, t, flush=True)
