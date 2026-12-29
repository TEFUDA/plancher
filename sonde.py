"""Noms des statistiques et des compétitions, rien d'autre."""
import os, collections as C, propline as P, pistes as Z
a = P.Api(os.environ["PROPLINE_API_KEY"].strip())
for s, m in (("basketball_nba", "player_points"), ("hockey_nhl", "player_shots_on_goal"), ("soccer_epl", None)):
    f = [g for g in a(f"/sports/{s}/scores") if g.get("status") == "final"]
    if not f: print("==", s, "aucun match terminé"); continue
    x = a(f"/sports/{s}/events/{f[-1]['id']}/stats"); print("==", s, x["status"], len(x["stats"]), C.Counter(z["stat_type"] for z in x["stats"]).most_common(40))
    print("   valeurs", {t: [z["stat_value"] for z in x["stats"] if z["stat_type"] == t][:4] for t in list(dict.fromkeys(z["stat_type"] for z in x["stats"]))[:14]})
    if m:
        J = {Z.cle(o["description"]) for e in a(f"/sports/{s}/odds?markets={m}") for b in e["bookmakers"] for k in b["markets"] for o in k["outcomes"]}; S = {Z.cle(z["player_name"]) for z in x["stats"]}; print("   noms cotes", len(J), "exemple", sorted(J)[:3], "| noms stats", len(S), sorted(S)[:3], "| communs", len(J & S))
r = a("/sports/soccer_epl/odds?markets=player_shots,player_cards"); print("foot issues", C.Counter((k["key"], "Over" if o["name"].startswith("Over") else "Under" if o["name"].startswith("Under") else "Yes" if o["name"] == "Yes" else "No" if o["name"] == "No" else "nom de joueur" if o["name"] == o["description"] else "autre", o["point"] is None) for e in r for b in e["bookmakers"] for k in b["markets"] for o in k["outcomes"]).most_common(12))
print("reste", a.reste)
