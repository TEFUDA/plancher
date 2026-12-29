"""Essai à blanc des paris joueurs : comptes seulement."""
import os, collections as C, datetime as D, propline as P, joueurs as J, moteur as M
a = P.Api(os.environ["PROPLINE_API_KEY"].strip()); now = D.datetime.now(D.timezone.utc)
for c, MK in J.SPORTS.items():
    f = [g for g in a(f"/sports/{c}/scores") if g.get("status") == "final"]; x = a(f"/sports/{c}/events/{f[-1]['id']}/stats")["stats"]; T = {z["stat_type"] for z in x if z.get("player_name")}
    print("==", c, {k: [t for t in v if t in T] for k, v in MK.items()}, "| candidats", sorted(t for t in T if any(w in t for w in ("point", "reb", "assist", "three", "fg3", "pts", "ast")) and ":" not in t)[:40])
    E = a(f"/sports/{c}/odds?markets=" + ",".join(MK)); n = C.Counter(); noms = set(); val = C.Counter(); V = {J.court(z["player_name"]) for z in x if z.get("player_name")}
    for e in E:
        R, nom = J.paires(e, MK, now); noms |= {J.court(v) for v in nom.values()}
        for k, L in R.items():
            n["lignes"] += 1; n["5 livres"] += len(L) >= 5
            if len(L) >= 5:
                g = max((o[r] * f[r] - 1 for b, o in L.items() if b != "pinnacle" and (f := J.juste(L, b)) for r in (0, 1) if 1.4 <= o[r] <= 3), default=-1); val["jugées"] += g > -1
                for s in (.02, .04, .06, .1): val[f"> {s:.0%}"] += g > s
    print("   ", dict(n), dict(val), "| matchs", len(E), "| noms communs", len(noms & V), "sur", len(V))
import pistes as Z
S = {"comp": {c: {"prochains": [M.iso(now + D.timedelta(hours=1))]} for c in J.SPORTS}}; print("== pris à blanc", J.lire(S, a, now)); Q = Z.base(S)["joueurs"].values()
print("   ", C.Counter((x["sport"], x["marche"]) for x in Q), "| livres", len({x["livre"] for x in Q}), "| avec Pinnacle", sum(x["pin"] for x in Q), "| plus", sum(x["rang"] == 0 for x in Q), "sur", len(Q))
print("reste", a.reste)
