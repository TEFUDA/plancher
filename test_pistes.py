import datetime as D, copy, moteur as M, pistes as Z, propline as P
t0 = D.datetime(2027, 1, 5, 23, 0, tzinfo=D.timezone.utc); iso = M.iso; S = {"comp": {"basketball_nba": {"prochains": [iso(t0 + D.timedelta(hours=1))]}, "hockey_nhl": {"prochains": [iso(t0 - D.timedelta(hours=23)), iso(t0 + D.timedelta(hours=1))]}}, "infos": {"basketball_nba": {"sigles": {"MIL": "mil"}}}}
def cot(h, a, n=None): return h, a
def ev(id, sp, h, a, L, dt, ligne=("h2h",)): return {"id": "pl-" + id, "home_team": h, "away_team": a, "commence_time": iso(dt), "ligne": list(ligne), "livres": L, "bookmakers": []}
bl = [{"player_id": "1", "player_name": "Giannis Antetokounmpo", "team_abbr": "MIL", "status_code": "day_to_day", "source_updated_at": "x"}]
now = [t0]; jeu = {"id": "77", "home_team": "Milwaukee Bucks", "away_team": "Miami Heat", "home_team_id": "mil", "away_team_id": "mia", "commence_time": iso(t0 + D.timedelta(hours=1)), "live": False}
def livre(b, m): return {"key": b, "markets": m}
def mk(k, X): return {"key": k, "outcomes": [dict(x, last_seen_at=iso(now[0])) for x in X]}
class Api:
    reste = 900; etat = {"nba": dict(status="upcoming"), "nhl": []}
    def __call__(s, c):
        if "injuries" in c: return {"players": copy.deepcopy(bl)}
        if "nba/odds" in c and "totals" in c:
            return [dict(jeu, live=True, bookmakers=[livre(b, [mk("totals", [{"name": "Over", "point": 210.5, "price": -110}, {"name": "Under", "point": 210.5, "price": p}])]) for b, p in (("draftkings", -110), ("fanduel", -105), ("pinnacle", -108))])]
        if "nba/odds" in c: return [dict(jeu, bookmakers=[livre(b, [mk("h2h", [{"side": "home", "price": -150}, {"side": "away", "price": p}])]) for b, p in (("pinnacle", 135), ("draftkings", 130), ("onexbet", 140))])]
        if "nba/scores" in c: return [dict(jeu, **s.etat["nba"])]
        if "nhl/scores" in c: return s.etat["nhl"]
        return []
A = Api()
assert Z.tic(S, A, t0) == []; assert not Z.base(S)["ouverts"], "première lecture : on ne fait que mémoriser"
bl[0]["status_code"] = "out"; now[0] = t0 + D.timedelta(minutes=8); assert Z.tic(S, A, now[0]) == []
x = Z.base(S)["ouverts"]["absences#pl-77"]; assert x["choix"] == "Miami Heat" and x["cote"] == 2.4 and x["livre"] == "onexbet" and x["p0"], x
Z.lire_match(S, "pl-basketball_nba", "Basketball", ev("77", "", "Milwaukee Bucks", "Miami Heat", {"pinnacle": [2.0, 1.85], "onexbet": [1.6, 2.35]}, t0 + D.timedelta(hours=1)), t0 + D.timedelta(minutes=30)); assert x["p1"] > .5 and x["suite"][0][0] == 22
Z.lire_match(S, "pl-basketball_nba", "Basketball Totaux", ev("77", "", "Plus de 226.5", "Moins de 226.5", {"pinnacle": [1.9, 1.9]}, t0 + D.timedelta(hours=1), ("total", 226.5)), t0 + D.timedelta(minutes=30))
now[0] = t0 + D.timedelta(hours=2, minutes=10); A.etat["nba"] = dict(status="live", period="Halftime", clock="0:00", home_score=50, away_score=48); assert Z.tic(S, A, now[0]) == []
m = Z.base(S)["ouverts"]["mitemps#pl-77"]; assert m["ligne"] == 210.5 and m["avant_match"] == 226.5 and m["livre"] == "fanduel", m
S2 = Z.base(S); S["departs"]["hockey_nhl"] = [iso(t0 - D.timedelta(hours=23))]; h = t0 - D.timedelta(hours=20, minutes=30)
A.etat["nhl"] = [{"id": "5", "home_team": "Boston Bruins", "away_team": "Montreal Canadiens", "commence_time": iso(t0 - D.timedelta(hours=23)), "status": "live", "period": "OT"}]; S2["t"] = {}; assert Z.tic(S, A, h) == []; assert S2["prolong"], S2
Z.lire_match(S, "pl-hockey_nhl", "Ice Hockey", ev("9", "", "Boston Bruins", "Ottawa Senators", {"pinnacle": [1.9, 2.0], "draftkings": [1.85, 2.0]}, t0 + D.timedelta(hours=1)), t0); assert S2["ouverts"]["fatigue#pl-9"]["choix"] == "Ottawa Senators"
Z.lire_match(S, "pl-hockey_nhl", "Ice Hockey", ev("10", "", "Ottawa Senators", "Boston Bruins", {"pinnacle": [1.9, 2.0], "draftkings": [1.85, 2.0]}, t0 + D.timedelta(hours=1)), t0); assert "fatigue#pl-10" not in S2["ouverts"]
Z.lire_match(S, "pl-basketball_ncaab", "Basketball", ev("11", "", "Duke", "Elon", {"pinnacle": [1.1, 7.5], "draftkings": [1.12, 6.5], "fanduel": [1.13, 6.0], "x": [1.9, 1.9]}, t0 + D.timedelta(hours=1)), t0); f = S2["ouverts"]["favoris#pl-11"]; assert f["choix"] == "Duke" and f["cote"] == 1.13 and f["livre"] == "fanduel", f
Z.lire_match(S, "pl-basketball_ncaab", "Basketball", ev("12", "", "A", "B", {"pinnacle": [1.8, 2.1], "draftkings": [1.8, 2.0]}, t0 + D.timedelta(hours=1)), t0); assert "favoris#pl-12" not in S2["ouverts"]
Z.regler(S, {"basketball_nba": [{"id": "77", "status": "final", "home_score": 100, "away_score": 105}], "hockey_nhl": [{"id": "9", "status": "final", "home_score": 3, "away_score": 2}]}, t0 + D.timedelta(hours=6))
b = S2["bilan"]; assert b["absences"]["gain"] == 1.4 and b["mitemps"]["ok"] == 1 and b["fatigue"]["gain"] == -1, b
assert "absences#pl-77" not in S2["ouverts"]; S3 = {}; dt = t0 + D.timedelta(hours=5); L = {f"b{k}": [1.80, 4.4, 3.5] for k in range(9)}; L.update(pinnacle=[1.86, 4.5, 3.6], lent=[2.05, 3.9, 3.4], winamax=[1.98, 3.9, 3.3], fliff=[2.4, 3, 3], smarkets=[2.3, 3, 3])
Z.lire_match(S3, "pl-soccer_epl", "Soccer", ev("50", "", "Lyon", "Nice", L, dt), t0); O = Z.base(S3)["ouverts"]; x = O["retard Soccer#pl-50"]; assert x["livre"] == "lent" and x["cote"] == 2.05 and x["choix"] == "Lyon" and x["ecart"] > .02, x
assert O["france Soccer#pl-50"]["cote"] == 1.98; Z.lire_match(S3, "pl-soccer_epl", "Soccer", ev("50", "", "Lyon", "Nice", {**L, "pinnacle": [1.75, 4.9, 3.8]}, dt), t0 + D.timedelta(hours=1)); assert O["retard Soccer#pl-50"]["p1"] > O["retard Soccer#pl-50"]["p0"]
Z.lire_match(S3, "pl-soccer_epl", "Soccer", ev("51", "", "Lens", "Metz", {**L, "lent": [1.84, 4.2, 3.5], "winamax": [1.7, 4, 3.3]}, dt), t0); assert "retard Soccer#pl-51" not in O, "pas de retard"
Lt = {f"b{k}": [1.9, 1.9] for k in range(8)}; Lt.update(pinnacle=[1.88, 2.0], lent=[2.12, 1.75]); Z.lire_match(S3, "pl-tennis_atp", "Tennis", ev("60", "", "A", "B", {**Lt, "lent": [1.7, 2.12]}, dt), t0)
Lt2 = {b: [o[0], o[1]] for b, o in Lt.items()}; Lt2["pinnacle"] = [1.85, 2.03]; Z.lire_match(S3, "pl-basketball_nba", "Basketball Totaux", ev("61|total220.5", "", "Plus de 220.5", "Moins de 220.5", Lt2, dt, ("total", 220.5)), t0); assert "retard Basketball Totaux#pl-61|total220.5" in O, list(O)
L5 = {f"b{k}": [2.5, 2.9, 3.3] for k in range(8)}; L5.update(pinnacle=[2.42, 3.05, 3.5], betvictor=[2.4, 3.05, 3.5], lent=[2.75, 2.7, 3.2]); Z.lire_match(S3, "pl-soccer_epl", "Soccer", ev("70", "", "Brest", "Nantes", L5, dt), t0); w = O["meneurs Soccer#pl-70"]; assert w["livre"] == "lent" and w["rang"] == 0 and w["meneurs"] == 2, w
Z.lire_match(S3, "pl-soccer_epl", "Soccer", ev("70", "", "Brest", "Nantes", L5, dt), t0 + D.timedelta(minutes=20)); Z.lire_match(S3, "pl-soccer_epl", "Soccer", ev("70", "", "Brest", "Nantes", {**L5, "lent": [2.5, 2.9, 3.2]}, dt), t0 + D.timedelta(minutes=40)); assert w["vu"] == 20 and w["fini"] == 40
S3["finals"] = {"pl-50": [2, 2, iso(t0)], "pl-61": [120, 110, iso(t0)]}; O["retard Soccer#pl-50"]["tp"] = iso(dt - D.timedelta(minutes=30)); Z.regler(S3, {}, dt + D.timedelta(hours=7)); b3 = Z.base(S3)["bilan"]
assert b3["retard Soccer"]["gain"] == -1 and b3["retard Soccer"]["clv"] > .05 and b3["retard Basketball Totaux"]["gain"] == 1.12, b3; assert Z.resume(S3)["retard"]["retard Soccer"]["n"] == 1
print("pistes : tout est bon", {k: v["n"] for k, v in b.items()})

# lignes en quart de but, alertes
import alerte
envois = []; alerte.CANAL = "canal-test"; alerte.poster = lambda c: envois.append(c) or {}
g = lambda **k: {"cote": 2.0, "rang": 0, **k}
assert Z.gain(g(type="hand", ligne=-.25), 1, 1) == -.5 and Z.gain(g(type="hand", ligne=-.25), 2, 1) == 1 and Z.gain(g(type="hand", ligne=-1), 2, 1) == 0 and Z.gain(g(type="hand", ligne=-.75), 1, 0) == .5
assert Z.gain(g(type="total", ligne=2.25), 1, 1) == -.5 and Z.gain(g(type="total", ligne=2.75), 2, 1) == .5 and Z.gain(g(type="total", ligne=2.75, rang=1), 2, 1) == -.5 and Z.gain(g(type="hand", ligne=.25, rang=1), 0, 0) == -.5
S6 = {}; now[0] = t0 - D.timedelta(hours=5); am = lambda c: round((c - 1) * 100) if c >= 2 else round(-100 / (c - 1))
sp = lambda a, b, l=-.75: mk("spreads", [{"side": "home", "point": l, "price": am(a), "name": "H"}, {"side": "away", "point": -l, "price": am(b), "name": "A"}])
E6 = {"id": "80", "home_team": "Lille", "away_team": "Rennes", "commence_time": iso(t0 + D.timedelta(hours=1)), "bookmakers": [livre(f"b{k}", [sp(1.9, 1.95)]) for k in range(5)] + [livre("pinnacle", [sp(1.9, 2.02)]), livre("winamax", [sp(2.08, 1.75)]), livre("loin", [sp(2.12, 1.72)])]}
Z.lignes(S6, "soccer_france_ligue_one", E6, "Soccer", now[0]); O6 = Z.base(S6)["ouverts"]; assert O6["lignes hand#pl-80"]["livre"] == "loin" and O6["lignesfr hand#pl-80"]["livre"] == "winamax", O6
assert len(envois) == 1 and "Winamax" in envois[0]["title"] and "Lille handicap -0,75" in envois[0]["title"] and len(envois[0]["actions"]) == 3, envois
Z.lignes(S6, "soccer_france_ligue_one", E6, "Soccer", now[0] + D.timedelta(minutes=6)); assert O6["lignesfr hand#pl-80"]["vu"] == 6 and len(envois) == 1
O6["lignesfr hand#pl-80"]["rep"] = "oui"; S6["finals"] = {"pl-80": [1, 0, iso(t0)]}; Z.regler(S6, {}, t0 + D.timedelta(hours=5)); b6 = Z.base(S6)["bilan"]; assert abs(b6["lignesfr hand"]["gain"] - .54) < .01 and b6["trouvée lignesfr hand"]["n"] == 1 and b6["tient lignes hand"]["n"] == 1, b6
Z.resume(S6); A6 = Z.base(S6)["alertes"]; assert alerte.resume(A6)["envoyees"] == 1
x6 = {"livre": "winamax", "choix": "X", "cote": 2.0, "debut": iso(t0 + D.timedelta(hours=9))}; assert not alerte.envoyer(A6, x6, "a", "Football", .52, t0.replace(hour=2)), "pas la nuit"; assert not alerte.envoyer(A6, {**x6, "livre": "bovada"}, "a", "Football", .52, now[0]), "France seulement"
print("alertes et quarts : tout est bon"); print(envois[0]["title"], "|", envois[0]["message"].replace("\n", " / "))

E7 = {"id": "90", "home_team": "Lakers", "away_team": "Bulls", "commence_time": iso(t0 + D.timedelta(hours=1)), "bookmakers": [livre(f"b{k}", [sp(1.9, 1.95, -5)]) for k in range(5)] + [livre("pinnacle", [sp(1.9, 2.02, -5)]), livre("loin", [sp(2.12, 1.72, -5)])]}
S7 = {}; Z.lignes(S7, "basketball_nba", E7, "Basketball", now[0]); O7 = Z.base(S7)["ouverts"]; assert O7["lignes Basketball hand#pl-90"]["livre"] == "loin", O7; S7["finals"] = {"pl-90": [105, 100, iso(t0)]}
Z.regler(S7, {}, t0 + D.timedelta(hours=5)); B7 = Z.base(S7); assert B7["bilan"]["lignes Basketball hand"]["gain"] == 0 and B7["livres"]["loin"]["n"] == 1 and Z.resume(S7)["monde"]["livres"] == 1; print("monde : tout est bon")

import joueurs as Jo
assert Jo.court("Aleksander Barkov") == Jo.court("A. Barkov") == "abarkov" and Jo.court("Jaren Jackson Jr.") == Jo.court("Jaren Jackson")
vuj = [t0]
o = lambda n, a, b, l=20.5: [{"name": "Over", "description": n, "player_id": n[:3], "point": l, "last_seen_at": iso(vuj[0]), "price": am(a)}, {"name": "Under", "description": n, "player_id": n[:3], "point": l, "last_seen_at": iso(vuj[0]), "price": am(b)}]
def jeuj(c, moi): return [{"id": "9", "commence_time": iso(t0 + D.timedelta(hours=2)), "live": False, "bookmakers": [{"key": b, "markets": [{"key": "player_points", "outcomes": o("Luka Doncic", *z)}]} for b, z in (("a", (1.9, 1.9)), ("b", (1.88, 1.92)), ("c", (1.87, 1.93)), ("d", (1.91, 1.89)), ("d2", (1.91, 1.89)), ("pinnacle", (1.93, 1.95)), ("loin", moi), ("prizepicks", (2.5, 2.5)))]}]
class AJ:
    reste = 900; fin = False; moi = (2.12, 1.7)
    def __call__(s, c):
        if "stats" in c: return {"status": "final", "stats": [{"player_name": f"X Y{k}", "stat_type": "points", "stat_value": 1.0} for k in "abcdefghijklmnopqrstuvwxyz"] + [{"player_name": f"Q{k}z W{k}", "stat_type": f"t{k}", "stat_value": 1.0} for k in "abcdefghijklmnopqrstuvwxyz"] + [{"player_name": "L. Doncic", "stat_type": "points", "stat_value": 31.0}]}
        return jeuj(c, s.moi) if "nba" in c else []
S8 = {"comp": {"basketball_nba": {"prochains": [iso(t0 + D.timedelta(hours=2))]}}}; aj = AJ(); assert Jo.lire(S8, aj, t0) == 1; x8 = list(Z.base(S8)["joueurs"].values())[0]; assert x8["livre"] == "loin" and x8["rang"] == 0 and x8["cote"] == 2.12 and x8["pin"], x8
assert Jo.lire(S8, aj, t0 + D.timedelta(minutes=5)) == 0; vuj[0] = t0 + D.timedelta(minutes=31); Jo.lire(S8, aj, vuj[0]); assert x8["vu"] == 31; aj.moi = (1.9, 1.9); vuj[0] = t0 + D.timedelta(minutes=62); Jo.lire(S8, aj, vuj[0]); assert x8["fini"] == 62
Jo.regler(S8, aj, t0 + D.timedelta(hours=3)); assert not x8.get("fin"); Jo.regler(S8, aj, t0 + D.timedelta(hours=7)); B8 = Z.base(S8); assert abs(B8["bilan"]["joueurs NBA player_points"]["gain"] - 1.12) < .001 and B8["bilan"]["tient joueurs"]["n"] == 1, B8["bilan"]
assert Z.resume(S8)["joueurs"]["joueurs NBA player_points"]["n"] == 1; Jo.regler(S8, aj, t0 + D.timedelta(hours=9)); assert B8["bilan"]["joueurs NBA player_points"]["n"] == 1; vuj[0] = t0 - D.timedelta(hours=1); assert not any(Jo.paires(jeuj("", (2.12, 1.7))[0], {"player_points"}, t0)[0].values()); print("joueurs : tout est bon")

import ufc as U, carnet as Ca
def comb(moi, n=6, h=60): return {"id": "77", "home_team": moi[0], "away_team": moi[1], "commence_time": iso(t0 + D.timedelta(hours=h)), "live": False, "bookmakers": [{"key": f"l{j}", "markets": [{"key": "h2h", "outcomes": [{"side": s_, "name": x_, "price": am(c_), "last_seen_at": iso(vuj[0])} for s_, x_, c_ in (("home", moi[0], 1.9 + j * .01), ("away", moi[1], 1.92))]}]} for j in range(n)]}
FU = U.fiches()["combattants"]; ks = sorted(FU, key=lambda k: FU[k]["elo"]); faible, fort = FU[ks[0]]["nom"], FU[ks[-1]]["nom"]; vuj[0] = t0
q1, q2 = U.proba(FU[ks[-1]], FU[ks[0]], .5, t0), U.proba(FU[ks[0]], FU[ks[-1]], .5, t0); assert q1 > .5 and abs(q1 + q2 - 1) < 1e-9
S9 = {}; U.lire(S9, "mma_ufc", comb((fort, faible)), t0); x9 = Z.base(S9)["ouverts"]["ufc modèle#pl-77|h2h"]; assert x9["rang"] == 0 and abs(x9["cote"] - 1.95) < .01 and x9["choix"] == fort, x9
U.lire(S9, "mma_ufc", comb((fort, faible)), t0 + D.timedelta(minutes=20)); assert x9["vu"] == 20 and len(Z.base(S9)["ouverts"]) == 1
S10 = {}; U.lire(S10, "mma_ufc", comb(("Inconnu Total", faible)), t0); assert not Z.base(S10)["ouverts"]; U.lire(S10, "mma_ufc", comb((fort, faible), 2), t0); assert not Z.base(S10)["ouverts"]
S9["finals"] = {"pl-77": [1, 0, iso(t0)]}; Z.regler(S9, {}, t0 + D.timedelta(hours=70)); assert Z.base(S9)["bilan"]["ufc modèle"]["n"] == 1 and Z.resume(S9)["ufc"]["n"] == 1
SC = {}; Ca.noter(SC, "mma_ufc", comb((fort, faible), 3), t0); assert len(SC["carnet"]["77"]["o"]) == 3 and "f" not in SC["carnet"]["77"]; vuj[0] = t0 + D.timedelta(hours=58); Ca.noter(SC, "mma_ufc", comb((fort, faible)), vuj[0]); Ca.clore(SC, t0 + D.timedelta(hours=61)); assert not SC["carnet"] and SC["carnet_bilan"]["MMA"]["l0"][0] == 1
vuj[0] = t0; SD = {}; Ca.noter(SD, "mma_ufc", comb((fort, faible), 12), t0); assert not SD["carnet"]; print("ufc et carnet : tout est bon")

def cas(b, c): return {**{f"l{j}": [1.9, 1.9] for j in range(8)}, "pinnacle": [1.93, 1.95], b: [c, 1.7]}
def alle(b, c):
    S_ = {}; Z.retard(S_, Z.base(S_), "pl-tennis_atp", "Tennis", {"id": "pl-5|h2h", "commence_time": iso(t0 + D.timedelta(hours=5)), "ligne": ("h2h",)}, ["A", "B"], cas(b, c), t0); return Z.base(S_)["ouverts"].get("allemagne Tennis#pl-5|h2h")
x11 = [alle("tipico", 1.8) , alle("tipico", 2.12), alle("interwetten", 2.12), alle("interwetten", 2.3), alle("draftkings", 2.3)]
assert x11[0] is None and x11[2] is None and x11[4] is None and x11[1]["cote"] == 2.12 and abs(x11[3]["cote"] - 2.1781) < .001, x11; print("allemagne : tout est bon")

xm = {"p1": .5, "t": iso(t0), "debut": iso(t0 + D.timedelta(hours=5)), "cote": 2.1, "piste": "retard Tennis", "livre": "a", "ecart": .05}
assert not Z.mesure(xm) and not Z.mesure({**xm, "tp": iso(t0 + D.timedelta(hours=1))}) and Z.mesure({**xm, "tp": iso(t0 + D.timedelta(hours=4))})
zz = lambda: {"n": 2, "clv_n": 2, "clv": .2, "clv2": .02, "clv_plus": 2}
BR = {"bilan": {"retard Tennis": zz()}, "clos": [dict(xm), {**xm, "vu": 30}]}; Z.recompter(BR); assert BR["bilan"]["retard Tennis"]["clv_n"] == 1 and abs(BR["bilan"]["retard Tennis"]["clv"] - .05) < 1e-9 and BR["bilan"]["retard Tennis"]["n"] == 2; BR["clos"] = []; Z.recompter(BR); assert BR["bilan"]["retard Tennis"]["clv_n"] == 1; print("avance : tout est bon")
