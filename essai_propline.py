"""Essai PropLine : une dizaine de requêtes, uniquement des comptages."""
import collections, json, os, urllib.request, urllib.parse
K = os.environ["PROPLINE_API_KEY"].strip(); H = {}
def api(c, **p):
    r = urllib.request.Request("https://api.prop-line.com/v1" + c + ("?" + urllib.parse.urlencode(p) if p else ""), headers={"X-API-Key": K, "User-Agent": "plancher/1.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=40) as f: H.update({k.lower(): v for k, v in f.headers.items() if "limit" in k.lower() or "remain" in k.lower()}); return json.load(f)
    except urllib.error.HTTPError as e: print("ERREUR", c, e.code, e.read(300)); return []
S = api("/sports"); print("sports", len(S), "actifs", sum(bool(s.get("active")) for s in S)); print(" ".join(s["key"] + ("" if s.get("active") else "(-)") for s in S)); print("champs", sorted(S[0]) if S else None)
voulu = [k for k in ("soccer_epl", "tennis", "basketball_nba", "hockey_nhl", "football_nfl", "rugby", "handball", "volleyball") for k in [next((s["key"] for s in S if s["key"].startswith(k)), None)] if k]
for k in voulu:
    O = api(f"/sports/{k}/odds", markets="h2h"); L = O if isinstance(O, list) else O.get("data", [])
    B = collections.Counter(b["key"] for e in L for b in e.get("bookmakers", []) if any(m["key"] == "h2h" for m in b["markets"]))
    print(k, "matchs", len(L), "avec h2h", sum(any(m["key"] == "h2h" for b in e.get("bookmakers", []) for m in b["markets"]) for e in L), dict(B.most_common(12)))
    if L and k == voulu[0]:
        e = next((e for e in L if e.get("bookmakers")), L[0]); print(" champs", sorted(e)); b = (e.get("bookmakers") or [{}])[0]; m = (b.get("markets") or [{}])[0]; print(" livre", sorted(b), "marché", sorted(m), "issue", (m.get("outcomes") or [None])[0])
for k in voulu[:4]:
    R = api(f"/sports/{k}/scores"); R = R if isinstance(R, list) else []
    print("scores", k, len(R), dict(collections.Counter(x.get("status") for x in R)), sorted(R[0]) if R and k == voulu[0] else "", sorted(x["commence_time"] for x in R)[:1], sorted(x["commence_time"] for x in R)[-1:])
print("quotas", H)
