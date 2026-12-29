"""Contrôle PropLine : balayage de toutes les compétitions, uniquement des statistiques."""
import collections, datetime as D, json, os, statistics as st, time, urllib.error, urllib.request
import resultats as RS, moteur as M
K = os.environ["PROPLINE_API_KEY"].strip(); H = {}
def api(c):
    r = urllib.request.Request("https://api.prop-line.com/v1" + c, headers={"X-API-Key": K, "User-Agent": "plancher/1.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=60) as f: H["reste"] = f.headers.get("x-daily-remaining"); return json.load(f)
    except Exception as e: print("ERREUR", c, type(e).__name__, getattr(e, "code", "")); return []
dec = lambda a: 1 + (a / 100 if a > 0 else 100 / -a)
now = D.datetime.now(D.timezone.utc); rel = json.load(open("releves.json")); B = {}; T = collections.Counter(); PT = {}; cmp_ = collections.defaultdict(list); lignes = []; nul = collections.Counter(); ex = {}
for s in api("/sports"):
    k = s["key"]; L = [e for e in api(f"/sports/{k}/odds?markets=h2h") if M.lire(e["commence_time"]) > now and not e.get("is_outright")]; time.sleep(.3)
    p = sum(any(b["key"] == "pinnacle" for b in e["bookmakers"]) for e in L); h48 = sum(M.lire(e["commence_time"]) < now + D.timedelta(hours=48) for e in L); lignes.append(f"{k}:{len(L)}/{h48}/{p}")
    for e in L:
        P = {}
        for b in e["bookmakers"]:
            for m in b["markets"]:
                if m["key"] != "h2h" or m.get("period") not in (None, "", "full", "game"): nul[str(m.get("period"))] += 1; continue
                o = {x["name"]: dec(x["price"]) for x in m["outcomes"] if x.get("price")}; ex.setdefault(len(o), (k, b["key"], [(x["name"], x.get("side")) for x in m["outcomes"]], e["home_team"], e["away_team"]))
                v = [x.get("last_seen_at") for x in m["outcomes"] if x.get("last_seen_at")]; age = (now - M.lire(max(v))).total_seconds() / 60 if v else None
                q = B.setdefault(b["key"], [b.get("title"), 0, [], [], b.get("link") or b.get("app_link")]); q[1] += 1; q[2].append(sum(1 / c for c in o.values()) - 1); q[3].append(age) if age is not None else None
                if m.get("suspended_at"): nul["suspendu"] += 1
                P[b["key"]] = o
        for y in rel.values():
            if abs((M.lire(e["commence_time"]) - M.lire(y["debut"])).total_seconds()) < 5400 and RS.meme(e["home_team"], y["eq"][0]) and RS.meme(e["away_team"], y["eq"][1]):
                n = lambda o: next((c for q, c in o.items() if RS.meme(q, y["eq"][0])), None)
                for a, z in (("betclic", "betclic_fr"), ("unibet", "unibet_fr"), ("onexbet", "onexbet"), ("marathon", "marathonbet")):
                    if a in P and z in y["prix"] and n(P[a]): cmp_[a].append(n(P[a]) / y["prix"][z][y["eq"][0]] - 1)
                if "pinnacle" in P and len(P["pinnacle"]) == len(y["p0"]) and n(P["pinnacle"]):
                    q = P["pinnacle"]; j = dict(zip(q, M.sans_marge(list(q.values())))); cmp_["juste prix (points)"].append(n(j) - y["p0"][y["eq"][0]])
print("compétition:matchs/48h/pinnacle", " ".join(lignes)); print("périodes écartées", dict(nul)); print("formes", ex)
for k, q in sorted(B.items(), key=lambda z: -z[1][1]): print("LIVRE", k, "|", q[0], "|", q[1], "| marge", round(100 * st.median(q[2]), 1), "| âge min", round(st.median(q[3])) if q[3] else None, "|", str(q[4])[:40])
for k, v in cmp_.items(): print("COMPARAISON", k, len(v), "médiane", round(100 * st.median(v), 2), "écart abs médian", round(100 * st.median(map(abs, v)), 2), "max", round(100 * max(map(abs, v)), 1))
print("reste", H)
