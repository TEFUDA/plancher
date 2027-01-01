"""Essai de bout en bout avec une fausse source de cotes (rien n'est réel ici)."""
import datetime as D, datetime as D_, json, random, math, moteur as M, tournoi as M_T
cfg = {**json.load(open("config.json")), "favori_seul": False, "cote_max": 3.0, "cote_min": 1, "reglages": {}, "vote_min": {}}
class Faux:
    """'Bon' : la référence est juste, les bookmakers se trompent. 'Piege' : c'est la référence qui se trompe."""
    def __init__(s, seed, credits=20000): s.r = random.Random(seed); s.reste = credits; s.ev = {}; s.now = None; s.c = 0
    def maj(s, now):
        s.now = now
        if now.hour % 6 == 0 and now.minute == 0:
            for k in ("bon", "piege"):
                for i in range(12):
                    s.c += 1; q = s.r.uniform(.2, .8); s.ev[f"{k}{s.c}"] = dict(k=k, p=q, t=now + D.timedelta(hours=s.r.uniform(4, 30)), win=s.r.random() < q)
    def cot(s, p, m, b): q = min(.97, max(.03, p + s.r.gauss(0, b))); return [round(1 / (q * m), 2), round(1 / ((1 - q) * m), 2)]
    def __call__(s, path, **a):
        x = path.split("/")
        if path == "/sports": return [dict(key=k, group=k, active=True, has_outrights=False) for k in ("bon", "piege")]
        L = {i: e for i, e in s.ev.items() if e["k"] == x[2]}
        if x[3] == "events": return [dict(id=i, commence_time=M.iso(e["t"])) for i, e in L.items() if e["t"] > s.now]
        if x[3] == "scores":
            s.reste -= 2; return [dict(id=i, completed=True, home_team="A" + i, away_team="B" + i, scores=[dict(name="A" + i, score=str(int(e["win"]))), dict(name="B" + i, score=str(int(not e["win"])))])
                for i, e in L.items() if s.now - D.timedelta(days=3) < e["t"] < s.now - D.timedelta(hours=3)]
        s.reste -= 1; out = []
        for i, e in L.items():
            if not s.now < e["t"] < s.now + D.timedelta(hours=48): continue
            proche = (e["t"] - s.now).total_seconds() < 3 * 3600
            br = .003 if x[2] == "bon" or proche else .03; bb = .03 if x[2] == "bon" else .003
            mk = lambda k, c: dict(key=k, markets=[dict(key="h2h", last_update=M.iso(s.now), outcomes=[dict(name="A" + i, price=c[0]), dict(name="B" + i, price=c[1])])])
            out.append(dict(id=i, commence_time=M.iso(e["t"]), home_team="A" + i, away_team="B" + i, bookmakers=[mk("pinnacle", s.cot(e["p"], 1.025, br)), mk("winamax_fr", s.cot(e["p"], 1.05, bb)), mk("betclic_fr", s.cot(e["p"], 1.05, bb)), mk("onexbet", s.cot(e["p"], 1.04, bb))]))
        return out
import tempfile, os, time
M_T.NOUVEAUX = 1000; M_T.DM = tempfile.mkdtemp(); M_T.DD = tempfile.mkdtemp()
fins = []
for g in range(2):
    api = Faux(g); e = M.neuf(cfg); O = []; RL = {}; FI = []; TF = 0; now = D.datetime(2027, 1, 1, tzinfo=D.timezone.utc)
    for _ in range(30 * 24):
        api.maj(now); M.passage(e, cfg, api, now, O, RL, FI); TF += len(FI); FI.clear(); now += D.timedelta(hours=1)
        eng = sum(p["mise"] for p in e["paris"] if p["etat"] == "ouvert")
        assert e["banque"] - eng >= e["plancher"] - 1e-6, (e["banque"], eng)
        json.dumps(e)
    assert not any(p["book"] in cfg["temoins"] for p in e["paris"])
    print("matchs archivés", TF, "savoir", {k: (v["matchs"], v["clotures"], v["resultats"], round(v["ll0"] / max(1, v["resultats"]), 3), round(v["ll1"] / max(1, v["resultats"]), 3)) for k, v in e["savoir"].items()}, "recherche", {k: (v["n"], v["beta"]) for k, v in e["recherche"].items()}); assert TF == sum(v["matchs"] for v in e["savoir"].values()) > 500
    print("  tournoi", e["tournoi"])
    ids = [p["match"] for p in e["paris"]]; assert len(ids) == len(set(ids))
    assert abs(e["verse"] + sum(p.get("gain", 0) for p in e["paris"]) - e["banque"]) < .02 and api.reste > 0
    fins.append((e["banque"], len(ids), {k: (s.get("n"), s["beta"], s["statut"]) for k, s in e["sports"].items()}, {k: e["labo"].get(k) for k in ("testees", "observations", "seuil", "championnes")}))
for f in fins: print(f)
api.maj(now); M.diagnostic(cfg, api, now)
# régime gratuit : le budget doit tenir le mois
api = Faux(99, 500); e = M.neuf(cfg); O = []; RL = {}; FI = []; TF = 0; now = D.datetime(2027, 1, 1, tzinfo=D.timezone.utc)
while now.month == 1: api.maj(now); M.passage(e, cfg, api, now, O, RL, FI); TF += len(FI); FI.clear(); now += D.timedelta(hours=1)
print("gratuit : crédits restants", api.reste, "paris", len(e["paris"])); assert api.reste >= 0
# du bruit pur ne doit presque jamais produire une championne
r = random.Random(5); faux = sum(M.labo([[i, r.choice("abc"), r.choice("xyz"), r.uniform(1.3, 6), r.uniform(0, .1), r.uniform(1, 48), r.gauss(0, .04), f"{i:06d}"] for i in range(1500)])["championnes"] != {} for _ in range(20))
print("fausses championnes sur 20 essais de bruit :", faux); assert faux <= 1
assert M.mise({**cfg, "plancher": 70}, 70.5, 0, 2, .05, {}) == 0
# deux sports, chacun avec sa bonne règle : le labo doit trouver les deux séparément
o = [[i, sp, "x", r.uniform(1.3, 3), e := r.uniform(0, .1), 12, r.gauss(e if sp == "a" else .02, .03), f"{i:06d}"] for i in range(1600) for sp in [r.choice("ab")]]
c = M.labo(o)["championnes"]; print("par sport :", c); assert {"a", "b"} <= set(c)
assert M.feu({"n": 400, "clv": 8, "clv2": 1, "gain": 3}) == "prêt" and M.feu({"n": 400, "clv": 8, "clv2": 1, "gain": -3}) != "prêt" and M.feu({"n": 20}) == "20 paris sur 300"
D = M_T.lire(M_T.DD, "bon", dict); assert all(s[0] >= 70 - 1e-6 for s in D["etat"].values()) and D["matchs"] > 300; print("semaines", D["semaines"]); assert D["semaines"] and D["semaines"][-1]["reste"] == 1000 + D["graines"][1] - D["graines"][0] + sum(z["nes"] for z in D["semaines"]) - len(D["sortis"]) and sum(z["nes"] for z in D["semaines"]) > 0
import resultats as RS
N0 = D_.datetime(2026, 12, 28, 12, tzinfo=D_.timezone.utc); X = lambda a, b, l="soccer_epl": {"sport": "Soccer", "ligue": l, "debut": "2026-12-27T15:00:00Z", "eq": [a, b], "p0": {a: .4, "Draw": .3, b: .3}, "res": None}
Q = {"1": X("Manchester United", "Nottingham Forest"), "2": X("Manchester City", "Leeds United"), "3": X("Brighton and Hove Albion", "Arsenal")}
ev = lambda a, b, x, y, s="FT": {"strHomeTeam": a, "strAwayTeam": b, "intHomeScore": x, "intAwayScore": y, "strStatus": s}
assert RS.completer(Q, N0, lambda c: {"events": [ev("Manchester United", "Nottingham Forest", "2", "0"), ev("Brighton", "Arsenal", "1", "1"), ev("Manchester City", "Leeds United", "1", "0", "HT")]}, pause=0) == 2
assert (Q["1"]["res"], Q["2"]["res"], Q["3"]["res"]) == ("Manchester United", None, "Draw")
import apisports as AS
class FauxAS:
    jour = 0
    def __init__(s, h, k): s.h, s.n, s.reste, s.err = h, 0, 100, None
    def __call__(s, c, **p):
        s.n += 1; foot = "football" in s.h; fin = FauxAS.jour
        g = lambda i, d: ({"fixture": {"id": i, "date": d, "status": {"short": "AET" if fin else "NS"}}, "score": {"fulltime": {"home": 1 if fin else None, "away": 1 if fin else None}}} if foot else {"id": i, "date": d, "status": {"short": "AOT" if fin else "NS"}, "scores": {"home": {"total": 90 if fin else None}, "away": {"total": 88 if fin else None}}}) | {"teams": {"home": {"name": "H%d" % i}, "away": {"name": "A%d" % i}}, "league": {"id": 7}}
        if c != "odds": return {"response": [g(1, "2026-12-29T20:00:00+00:00")] if p["date"] == "2026-12-29" else []}
        v = [{"value": "Home", "odd": "2.40"}, {"value": "Draw", "odd": "3.30"}, {"value": "Away", "odd": "3.10"}] if foot else [{"value": "Home", "odd": "1.90"}, {"value": "Away", "odd": "1.92"}]
        b = [{"name": n, "bets": [{"name": "Match Winner" if foot else "Home/Away", "values": v}]} for n in ("Pinnacle", "B1", "B2", "B3")]
        if "handball" in s.h or "rugby" in s.h: s.err = "Free plans do not have access"; raise RuntimeError(s.err)
        return {"response": [{"fixture": {"id": 1}, "game": {"id": 1}, "bookmakers": b}] if p.get("date", "2026-12-29") == "2026-12-29" else [], "paging": {"total": 1}}
ea = {}; na = D_.datetime(2026, 12, 29, 12, tzinfo=D_.timezone.utc); assert AS.collecter(ea, "k", na, client=FauxAS) == []
assert set(ea["Soccer"]["suivis"]) == {"1"} and set(ea["Basketball"]["suivis"]) == {"1"} and not ea["Rugby"]["suivis"] and "Free" in ea["Rugby"]["dernier"]["erreur"]
FauxAS.jour = 1; fa = {f["sport"]: f for f in AS.collecter(ea, "k", na + D_.timedelta(hours=12), client=FauxAS)}
assert fa["Soccer"]["res"] == "Draw" and fa["Basketball"]["res"] == "H1" and fa["Soccer"]["prix"]["ouvert"]["Draw"] == 3.3 and not ea["Soccer"]["suivis"]
class Coupe(FauxAS):
    appels = 0
    def __call__(s, c, **p): Coupe.appels += 1; s.err = "{'access': 'Your account is suspended'}"; raise RuntimeError(s.err)
eb = {}; AS.collecter(eb, "k", na, client=Coupe); n1 = Coupe.appels; assert AS.suspendu(eb, na)
AS.collecter(eb, "k", na + D_.timedelta(hours=5), client=Coupe); assert Coupe.appels == n1
AS.collecter(eb, "k", na + D_.timedelta(hours=21), client=Coupe); assert Coupe.appels == n1 + 1
AS.collecter(eb, "k", na + D_.timedelta(hours=30), client=Coupe); assert Coupe.appels == n1 + 1
r = [0, 0, .01, .1, 1, 3, .02]; x = {"id": "1", "sport": "z", "eq": ["A", "B"], "ligue": "z", "p0": {"A": .5, "B": .5}, "prix": {"onexbet": {"A": 2.1, "B": 1.9}, "winamax_fr": {"A": 1.9, "B": 1.9}}, "res": "A"}
E_ = {}; M_T.jouer([r, [1] + r[1:]], E_, x, cfg); assert E_ == {"0": [102.2, 1, 1, 1.1, 1.21]}, E_
d_ = {"etat": {"0": [55.0, 3, 2, 1, 1], "1": [45.0, 1, 0, 0, 0]}, "sortis": {"1": "x"}, "jours": [["2026-12-28", {"0": 55.0}]], "semaines": [{"mediane": 52.0}]}
assert M_T.verse(d_, "2026-12", cfg) == 100 and d_["etat"]["0"][0] == 110 and d_["jours"][0][1]["0"] == 110 and d_["semaines"][0]["mediane"] == 104
assert M_T.verse(d_, "2027-02", cfg) == 300 and d_["etat"]["0"][0] == 310 and d_["etat"]["1"][0] == 90 and M_T.verse(d_, "2027-02", cfg) == 300 and [a[0] for a in d_["apports"]] == ["2026-12", "2027-01", "2027-02"]
m_ = M.neuf(cfg); c_ = M.apport(m_, cfg, D_.datetime(2026, 12, 29, tzinfo=D_.timezone.utc)); assert (m_["banque"], c_["plancher"]) == (100, 70)
c_ = M.apport(m_, cfg, D_.datetime(2027, 2, 1, tzinfo=D_.timezone.utc)); assert (m_["banque"], m_["verse"], c_["plancher"], len(m_["courbe"])) == (300, 300, 210, 2)
v_ = {**M.neuf({**cfg, "depart": 50.0}), "banque": 48.0}; M.apport(v_, cfg, np_ if "np_" in globals() else D_.datetime(2026, 12, 29, tzinfo=D_.timezone.utc)); assert (v_["banque"], v_["verse"]) == (98, 100)
print("OK")
# PropLine : conversion, pari, clôture, résultat, tennis sans vainqueur, doublon entre sources
import propline as PL
np_ = D_.datetime(2026, 12, 29, 12, tzinfo=D_.timezone.utc)
class FauxPL:
    t = np_; fini = False
    def __init__(s): s.reste, s.n = 900, 0
    def __call__(s, c):
        s.n += 1; vu = M.iso(FauxPL.t)
        liv = lambda k, P: {"key": k, "markets": [{"key": "h2h", "period": None, "suspended_at": None, "outcomes": [{"name": k + c_, "side": c_, "price": p, "last_seen_at": vu} for c_, p in P]}]}
        if c == "/sports": return [{"key": k, "active": True} for k in ("soccer_epl", "tennis", "horse_racing", "soccer_fa_cup")]
        if "/scores" in c: assert "tennis" not in c and "fa_cup" not in c; return [{"id": 7, "status": "final", "home_score": 2, "away_score": 0}] if FauxPL.fini else [{"id": 99, "status": "final", "home_score": 1, "away_score": 1}]
        if "tennis" in c and "/odds" not in c or c.endswith(("fa_cup/standings", "fa_cup/injuries", "fa_cup/splits")): raise RuntimeError("PropLine : HTTP 404")
        if c.endswith("standings"): return {"teams": [{"team_id": "a", "abbreviation": "HUL", "games_played": 10, "points": 24, "points_for": 20, "points_against": 10}, {"team_id": "b", "abbreviation": "LEE", "games_played": 10, "points": 9, "points_for": 10, "points_against": 16}]}
        if c.endswith("injuries"): return {"players": [{"team_abbr": "LEE", "status_code": "out"}] * 3 + [{"team_abbr": "HUL", "status_code": "questionable"}]}
        if c.endswith("splits"): return {"games": [{"event_id": "7", "markets": {"moneyline": [{"side": "home", "bets_pct": 40, "handle_pct": 65}, {"side": "away", "bets_pct": 60, "handle_pct": 35}], "total": []}}]}
        if FauxPL.fini or "horse" in c: return []
        L_ = lambda k, m, p, o, u: {"key": k, "markets": [{"key": m, "outcomes": [{"name": "Over" if m == "totals" else "zz", "side": None if m == "totals" else "home", "point": p, "price": o, "last_seen_at": vu}, {"name": "Under" if m == "totals" else "yy", "side": None if m == "totals" else "away", "point": p if m == "totals" else -p, "price": u, "last_seen_at": vu}]}]}
        d = "2026-12-29T20:00:00Z"
        if "tennis" in c: return [{"id": 8, "home_team": "X Un", "away_team": "Y Deux", "commence_time": d, "bookmakers": [liv("pinnacle", [("home", -105), ("away", -105)]), liv("betclic", [("home", 110), ("away", -140)])]}]
        i = 7 if "epl" in c else 9
        return [{"id": i, "home_team": "Hull%d" % i, "away_team": "Leeds%d" % i, "home_team_id": "a", "away_team_id": "b", "commence_time": d, "bookmakers": [L_("pinnacle", "totals", 2.5, -105, -105), L_("winamax", "totals", 2.5, -110, -110), L_("pinnacle", "totals", 2.25, -130, 110), L_("pinnacle", "spreads", -.5, 102, -115), L_("onexbet", "spreads", -.5, 100, -115), liv("kalshi", [("home", 110), ("draw", 250), ("away", 250)]), liv("unibet", [("home", 100), ("draw", 240), ("away", 280)]), liv("pinnacle", [("home", 100), ("draw", 250), ("away", 290)]), liv("winamax", [("home", 112), ("draw", 240), ("away", 250)]), liv("fliff", [("home", 900), ("draw", 240), ("away", 250)])]}]
class FauxOA:
    reste = 0
    def __call__(s, c, **p): return []
assert PL.decimale(360) == 4.6 and PL.decimale(-150) == 1.6667
cp_ = {}; sp_ = {"comp": {"soccer_epl": {"finaux": 3}, "tennis": {"finaux": 3}}}; ep = M.neuf(cfg); op, rp, fp_ = [], {}, []
M.passage(ep, cfg, FauxOA(), np_, op, rp, fp_, pl=(sp_, FauxPL(), cp_))
V7 = rp["pl-7"]["f"]["Hull7"]; assert V7[2:8] == [40, 25, 3, .5, 4, 8.0] and len(V7) == 11 and V7[0] is not None and V7[1] < 0, V7
assert rp["pl-7|total2.5"]["eq"] == ["Plus de 2.5", "Moins de 2.5"] and rp["pl-7|total2.5"]["sport"] == "Soccer Totaux" and rp["pl-7|hand-0.5"]["eq"] == ["Hull7 -0.5", "Leeds7 +0.5"]
assert set(rp) == {"pl-7", "pl-8", "pl-9", "pl-7|total2.5", "pl-7|hand-0.5", "pl-9|total2.5", "pl-9|hand-0.5"} and set(rp["pl-7"]["prix"]) == {"winamax_fr"}, rp
assert [p["match"] for p in ep["paris"]] == ["pl-7"] and ep["paris"][0]["choix"] == "Hull7" and ep["paris"][0]["nul"], ep["paris"]     # ni tennis, ni coupe
FauxPL.t = np_ + D_.timedelta(hours=7); M.passage(ep, cfg, FauxOA(), FauxPL.t, op, rp, fp_, pl=(sp_, FauxPL(), cp_)); assert rp["pl-7"]["min1"] == 60 and ep["paris"][0]["cloture"] is not None
FauxPL.t = np_ + D_.timedelta(hours=12); FauxPL.fini = True; sp_["comp"]["soccer_epl"].pop("score", None)
M.passage(ep, cfg, FauxOA(), FauxPL.t, op, rp, fp_, pl=(sp_, FauxPL(), cp_)); assert ep["paris"][0]["etat"] == "gagne" and {x["id"]: x["res"] for x in fp_} == {"pl-7": "Hull7", "pl-7|total2.5": "Moins de 2.5", "pl-7|hand-0.5": "Hull7 -0.5"} and "pl-7" not in rp
assert PL.double({"commence_time": "2026-12-29T20:30:00Z", "home_team": "Hull9", "away_team": "Leeds9"}, rp, False) and not PL.double({"commence_time": "2026-12-29T20:30:00Z", "home_team": "Hull9", "away_team": "Leeds9"}, rp, True)
print("PropLine OK")
assert "pl-7" not in cp_ and len(cp_["pl-9"]["n0"]) == 4 and ep["livres"]["Soccer"]["winamax"][3] == 1 and fp_[0]["livres"]["pin"], (cp_, ep["livres"])
assert M_T.lire(M_T.DD, "Soccer Infos", dict)["matchs"] == 1 and M_T.lire(M_T.DD, "Soccer Totaux", dict)["matchs"] == 1
x_ = {"sport": "z Infos", "ligue": "z", "eq": ["A", "B"], "p0": {"A": .5, "B": .5}, "prix": {"onexbet": {"A": 2.1, "B": 1.9}}, "res": "A", "f": {"A": [.01, None, 40, 25, 3, .5, 6, 8.0, .01, 1], "B": [-.01, None, 60, -25, -3, -.5, 6, 8.0, .01, -1]}}
base_ = [0, 0, .01, .1, 1, 3, .02] + [None] * 8; E_ = {}; M_T.jouer([base_ + [[[4, 1, 2]]], base_ + [[[4, 1, 4]]], base_ + [[[1, 1, 0]]], base_ + [[[3, 1, 15], [2, -1, 50]]]], E_, x_, cfg); assert set(E_) == {"0", "3"}, E_
print("Infos OK")
V_ = {}; X_ = {"t1": "2026-12-29T12:00:00Z", "n1": {"pinnacle": [1.95, 1.95], "aa": [2.1, 1.7], "bb": [2.1, 1.7]}}
PL.chronometrer(V_, X_, {"pinnacle": [1.95, 1.95], "aa": [2.1, 1.7], "bb": [1.95, 1.9]}, np_ + D_.timedelta(minutes=5)); assert V_ == {"aa": [1, 1, 1, 1], "bb": [1, 0, 1, 0]}, V_
FauxPL.fini = False; FauxPL.t = np_ + D_.timedelta(hours=6); sr_ = {"comp": {"soccer_epl": {"prochains": ["2026-12-29T20:00:00Z"], "fr": True}, "tennis": {"prochains": ["2026-12-30T20:00:00Z"]}}, "liste": ["soccer_epl", "tennis"], "liste_t": M.iso(np_), "version": 3}
fr_ = FauxPL(); assert {x[0] for x in PL.cotes(sr_, fr_, FauxPL.t, 96, rapide=3)} == {"pl-soccer_epl"}
print("Vitesse OK")
assert M_T.perdant([90, 100, 40, -15.0, 100.0]) and not M_T.perdant([90, 100, 48, -3.0, 100.0]) and M_T.perdant([90, 300, 48, -3.0, 300.0]) and not M_T.perdant(None)
print("Relève OK")
cr_ = json.load(open("config.json")); assert {**cr_, **cr_["reglages"]["Tennis"]}["cote_max"] == 1.5 and cr_["cote_max"] == 2.5 and len(M_T.graines(False)) == 96
L_ = {"pinnacle": [1.80, 5.0, 3.9], **{"m%d" % i: [1.72 + i * .01, 4.8 + i * .1, 3.6] for i in range(8)}}; pv_ = M.sans_marge(L_["pinnacle"])
hi_, lo_ = PL.vote("Soccer", pv_, 0, 1.95, L_), PL.vote("Soccer", pv_, 0, 1.70, L_); print("vote", hi_, lo_); assert hi_ > .1 > lo_ and PL.vote("Rugby", pv_, 0, 2, L_) is None and PL.vote("Soccer", pv_, 0, 2, {"pinnacle": L_["pinnacle"]}) is None
# équipe renommée avant la clôture (panne du 1er janvier 2027) : le match compte, sans clôture, et rien ne plante
xr_ = lambda n: {"sport": "z", "eq": ["A (W)", "B"], "p0": {"A (W)": .5, "B": .5}, "p1": {n: .6, "B": .4}, "min1": 5, "res": "A (W)", "prix": {"l": {"A (W)": 2.1, "B": 1.9}}}
for n_, clos_ in (("A W", 0), ("A (W)", 1)):
    x_ = xr_(n_); M.cloture_sure(x_); S_ = {}; PL.noter(S_, x_, {"n0": {"l": [2.1, 1.9]}}); b_ = M.bilan([x_])["z"]; assert (b_["matchs"], b_["clotures"], len(S_)) == (1, clos_, clos_)
x_ = xr_("A W")
try: PL.noter({}, x_, {"n0": {"l": [2.1, 1.9]}}); raise SystemExit("la panne n'est pas reproduite")
except KeyError: print("Équipe renommée OK")
