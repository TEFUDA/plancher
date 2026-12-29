"""Montre seulement la forme des réponses de PropLine (noms des champs et valeurs possibles), jamais les données."""
import os, propline as P, collections
a = P.Api(os.environ["PROPLINE_API_KEY"].strip())
def forme(x, n=0):
    if isinstance(x, dict): return {k: forme(v, n + 1) for k, v in list(x.items())[:45]} if n < 4 else "{}"
    if isinstance(x, list): return [forme(x[0], n + 1)] if x else []
    return type(x).__name__
def essai(c):
    try: return a(c)
    except RuntimeError as e: print(c, "->", e); return None
r = essai("/sports/basketball_nba/injuries")
if r:
    print("BLESSURES", forme(r)); L = r.get("players", []); print(len(L), collections.Counter(p.get("status_code") for p in L))
for s in ("hockey_nhl", "basketball_nba", "basketball_ncaab"):
    r = essai(f"/sports/{s}/scores")
    if r:
        print("SCORES", s, len(r), forme(r)); f = [g for g in r if g.get("status") == "final"]
        for k in ("status", "status_detail", "period", "periods", "went_to_overtime", "overtime", "display_clock", "clock"): print("   ", k, collections.Counter(str(g.get(k))[:40] for g in r).most_common(6))
for s in ("basketball_nba", "basketball_ncaab", "soccer_epl", "basketball_ncaaw"):
    r = essai(f"/sports/{s}/odds?markets=h2h,totals")
    if r is None: continue
    M = collections.Counter((m["key"], str(m.get("period")), bool(e.get("live"))) for e in r for b in e.get("bookmakers") or [] for m in b["markets"]); print("COTES", s, len(r), "en direct", sum(bool(e.get("live")) for e in r), M.most_common(15)); print("   champs", list(r[0]) if r else "")
    if s == "basketball_ncaab": print("   livres français", collections.Counter(b["key"] for e in r for b in e["bookmakers"] if b["key"] in P.FR))
print("reste", a.reste)
