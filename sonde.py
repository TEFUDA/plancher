"""Forme des paris joueurs de PropLine (noms des champs et comptes), jamais les cotes."""
import os, collections as C, datetime as D, propline as P
a = P.Api(os.environ["PROPLINE_API_KEY"].strip())
def forme(x, n=0):
    if isinstance(x, dict): return {k: forme(v, n + 1) for k, v in list(x.items())[:40]} if n < 6 else "{}"
    if isinstance(x, list): return [forme(x[0], n + 1)] if x else []
    return type(x).__name__
def essai(c):
    try: return a(c)
    except RuntimeError as e: print(c, "->", e); return None
for s, m in (("basketball_nba", "player_points,player_rebounds,player_assists,player_threes"), ("soccer_epl", "player_shots_on_goal,player_shots,anytime_goal_scorer,player_goals,player_cards"), ("hockey_nhl", "player_shots_on_goal,player_points,player_goals")):
    r = essai(f"/sports/{s}/odds?markets={m}")
    if not r: continue
    B, K, N, H = C.Counter(), C.Counter(), C.Counter(), []
    for e in r:
        L = C.defaultdict(set)
        for b in e.get("bookmakers") or []:
            for k in b["markets"]:
                K[k["key"]] += 1; B[b["key"]] += 1
                for o in k["outcomes"]: N[o.get("name")] += 1; L[k["key"], o.get("player_id") or o.get("description"), o.get("point")].add(b["key"])
        H += [len(v) for v in L.values()]
    print("==", s, len(r), "matchs avec", sum(bool(e.get("bookmakers")) for e in r), "| marchés", K, "| livres", len(B), B.most_common(45), "| issues", [k if k in ("Over", "Under", "Yes", "No") else "autre" for k, _ in N.most_common(4)], "| livres par ligne", sorted(C.Counter(H).items())[:25])
    e = next((e for e in r if e.get("bookmakers")), None)
    if e: print("  forme", forme(e["bookmakers"][0]))
r = essai("/sports/basketball_nba/scores") or []
f = [g for g in r if g.get("status") == "final"][:1]
for g in f:
    x = essai(f"/sports/basketball_nba/events/{g['id']}/stats"); print("STATS", forme(x))
print("reste", a.reste)
