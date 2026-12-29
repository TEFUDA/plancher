"""Tournoi : 10 000 modèles par sport, 100 € fictifs chacun au départ, puis 100 € versés chaque mois. Aucun pari réel.

Un modèle est une règle fixe. Son pari dépend seulement de ce qui était connu avant le match (juste prix et cotes
de la première lecture) : on peut donc le calculer une fois le résultat tombé sans tricher, sans stocker 10 000 paris ouverts.
Règle : [0 monde / 1 France, issue, écart min, écart max, cote min, cote max, part de la banque misée, ... historique]
"""
import json, math, os, random, statistics
ICI = os.path.dirname(os.path.abspath(__file__)); DM = os.path.join(ICI, "docs", "modeles"); DD = os.path.join(ICI, "docs", "direct")
CM, CX, F = [1, 1.2, 1.4, 1.6, 1.8, 2, 2.5, 3, 4, 5], [1.3, 1.5, 1.7, 2, 2.3, 2.6, 3, 3.5, 4, 5, 7, 10, 30], [.0025, .005, .01, .015, .02]
VIDE = [None, None, None, None, None, None, None, []]

MINI = 10
NOUVEAUX = 10000      # modèles tirés au départ dans un sport sans historique

def alea(g, u=None, infos=False):
    while True:
        u_ = g.randrange(2) if u is None else u; e = (-.2 if u_ else -.08) + g.randrange(30) * .005; a, b = g.choice(CM), g.choice(CX)
        if a < b:
            r = [u_, g.randrange(5), round(e, 3), round(e + .01 + g.randrange(20) * .005, 3), a, b, g.choice(F)] + VIDE
            return r + [[condition(g) for _ in range(g.choice((1, 1, 2)))]] if infos else r

# Conditions des modèles « infos », évaluées sur ce qui était connu à la première lecture du match. Le rang suit propline.convertir.
SEUILS = {0: (-.03, -.02, -.01, 0, .01, .02, .03), 1: (-.03, -.02, -.01, 0, .01, .02, .03), 2: (30, 40, 50, 60, 70, 80), 3: (-30, -15, -5, 5, 15, 30), 4: (-4, -2, -1, 1, 2, 4), 5: (-.3, -.15, -.05, .05, .15, .3), 6: (5, 15, 30, 50, 75, 100), 7: (3, 6, 12, 24, 48), 8: (.005, .01, .015, .02, .03), 9: (-3, -1, 1, 3), 10: (.02, .05, .1, .2, .3)}
def condition(g): k = g.randrange(11); return [k, g.choice((1, -1)), g.choice(SEUILS[k])]
def respecte(C, v): return bool(v) and all(len(v) > k and v[k] is not None and s * (v[k] - x) >= 0 for k, s, x in C)

def note(r, s):
    """Rendement moyen estimé : vérification + direct, ramené vers 0 par 150 paris neutres. L'apprentissage ne compte pas, il a servi à choisir."""
    n, g = (r[10] or 0), (r[10] or 0) * (r[11] or 0) / 100
    if s: n += s[1]; g += s[3]
    return g / (n + 150)

def lire(d, sport, defaut):
    f = os.path.join(d, sport.replace("/", "-") + ".json")
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else defaut()
def ecrire(d, sport, x):
    os.makedirs(d, exist_ok=True); f = os.path.join(d, sport.replace("/", "-") + ".json")
    with open(f + ".tmp", "w", encoding="utf-8") as g: json.dump(x, g, separators=(",", ":"), ensure_ascii=False)
    os.replace(f + ".tmp", f)

def t_de(s):
    n = s[1]
    if n < 2: return 0.0
    a = s[3] / n; return a / math.sqrt(max(s[4] / n - a * a, 1e-9) / n)

def options(x, cfg, u):
    """Pour chaque issue : (rang, meilleure cote du groupe de bookmakers, écart au juste prix, gagné, favori)"""
    # en NFL, les cotes mondiales viennent des données ouvertes : les matchs lus par crédit n'y servent qu'aux cotes françaises
    if not u and x["ligue"] == "americanfootball_nfl" and "ouvert" not in x["prix"]: return []
    # sport couvert par la collecte gratuite : elle seule nourrit les modèles « monde », sinon un même match compterait deux fois
    if not u and x["sport"] in cfg.get("couverts", ()) and "ouvert" not in x["prix"]: return []
    L = cfg["bookmakers"] if u else cfg["bookmakers"] + cfg["temoins"] + ["ouvert"]; eq = x["eq"]; fav = max(x["p0"], key=x["p0"].get); O = []
    for n, p in x["p0"].items():
        c = max((x["prix"][k][n] for k in L if k in x["prix"]), default=0)
        if c > 1: O.append((1 if n == eq[0] else 3 if n == eq[1] else 2, c, p * c - 1, n == x["res"], n == fav, (x.get("f") or {}).get(n)))
    return sorted(O, key=lambda o: -o[2])

def verse(D, mois, cfg):
    """Versement mensuel : 100 € au départ, puis 100 € par mois civil, pour tous les modèles en lice. D["apports"] = [[mois, total versé]]."""
    dep, ap = cfg.get("depart", 100.0), cfg.get("apport_mensuel", 100.0); A = D.setdefault("apports", [])
    if not A:
        if D["etat"]:                               # ancien format, parti de 50 €
            c = lambda b: round(dep + (b - 50) * dep / 50, 3)
            for s in D["etat"].values(): s[0] = c(s[0])
            for _, v in D["jours"]:
                for i in v: v[i] = round(c(v[i]), 2)
            for z in D["semaines"]: z["mediane"] = round(c(z["mediane"]), 2)
        A.append([mois, dep])
    while A[-1][0] < mois:
        a, m = map(int, A[-1][0].split("-")); a, m = (a + 1, 1) if m == 12 else (a, m + 1); A.append([f"{a}-{m:02d}", round(A[-1][1] + ap, 2)])
        for i, s in D["etat"].items():
            if i not in D["sortis"]: s[0] = round(s[0] + ap, 3)
    return A[-1][1]

def jouer(M, E, x, cfg, sortis=(), total=100.0):
    """E : numéro du modèle -> [banque (versements compris), paris, gagnés, somme des gains pour 1 €, somme des carrés]"""
    OP = (options(x, cfg, 0), options(x, cfg, 1))
    for i, r in enumerate(M):
        if i in sortis: continue
        for k, c, e, g, f, v in OP[r[0]]:
            if r[2] < e <= r[3] and r[4] < c <= r[5] and (r[1] == 0 or r[1] == k or r[1] == 4 and f) and (len(r) < 16 or respecte(r[15], v)):
                s = E.setdefault(str(i), [total, 0, 0, 0.0, 0.0]); y = c - 1 if g else -1.0
                s[0] = round(s[0] + max(0, min(r[6] * s[0], .1 * (s[0] - cfg.get("part_plancher", .7) * total), cfg.get("mise_max", 50))) * y, 3); s[1] += 1; s[2] += g; s[3] = round(s[3] + y, 4); s[4] = round(s[4] + y * y, 4)
                break

def graines(infos):
    """Le profil qui a tenu sur l'historique (favori, cote en retard, petite cote), décliné en variantes, seul ou avec une information en plus."""
    C = [None] + ([[[5, 1, .05]], [[8, 1, .01]], [[3, 1, 5]], [[4, 1, 1]], [[5, 1, .05], [8, 1, .01]], [[10, 1, .1]], [[10, 1, .2]]] if infos else [])
    return [[u, 4, e, .15, a, b, f] + VIDE + ([c] if c else []) for u in (0, 1) for e in (0, .01, .02) for a, b in ((1, 1.5), (1.2, 1.5), (1.2, 1.7), (1.2, 2), (1.2, 2.3), (1.2, 2.6), (1.4, 2), (1.4, 2.6)) for f in (.01, .015) for c in C]

NAISSANCES = 200       # nouveaux modèles par semaine et par sport
def perdant(s):
    """Dehors dès que la perte n'est plus une simple malchance (100 paris), et dans tous les cas après 300 paris négatifs."""
    return bool(s) and (s[1] >= 100 and t_de(s) < -1 or s[1] >= 300 and s[3] <= 0)

def enfant(p, g):
    """Variante d'un bon modèle : un ou deux réglages changent un peu. Elle repart de zéro et n'est jugée que sur les matchs suivants."""
    for _ in range(50):
        r = list(p[:7]) + VIDE + ([[list(c) for c in p[15]]] if len(p) > 15 else [])
        for k in g.sample(range(1, 7), g.choice((1, 1, 2))):
            if k == 1: r[1] = g.randrange(5)
            elif k in (2, 3): r[k] = round(r[k] + g.choice((-.01, -.005, .005, .01)), 3)
            elif k == 4: r[4] = CM[min(len(CM) - 1, max(0, CM.index(r[4]) + g.choice((-1, 1))))] if r[4] in CM else g.choice(CM)
            elif k == 5: r[5] = CX[min(len(CX) - 1, max(0, CX.index(r[5]) + g.choice((-1, 1))))] if r[5] in CX else g.choice(CX)
            else: r[6] = g.choice(F)
        if len(r) > 15 and g.random() < .3: r[15][g.randrange(len(r[15]))] = condition(g)
        if r[2] < r[3] and r[4] < r[5] and r[:7] + r[15:] != p[:7] + p[15:]: return r
    return None

def passer(finis, cfg, jour, semaine=None, seul=None):
    """Chaque jour : les modèles en lice jouent les matchs terminés. Chaque semaine : les 20 % les moins bons de chaque sport sortent,
    séparément pour la France et le monde, jusqu'à 50 finalistes de chaque côté. Il faut au moins MINI nouveaux matchs dans la semaine."""
    import datetime
    semaine = semaine or "%d-S%02d" % datetime.date.fromisoformat(jour).isocalendar()[:2]
    resume = {}; par = {}
    for x in finis:
        if x["res"] in x["p0"]: par.setdefault(x["sport"], []).append(x)
    connus = [f[:-5] for f in os.listdir(DD) if f.endswith(".json") and f != "pistes.json"] if os.path.isdir(DD) else []
    for sp in sorted({seul} if seul else set(par) | set(connus)):
        L = par.get(sp, []); g = random.Random(sp)
        D = lire(DD, sp, lambda: {"sport": sp, "matchs": 0, "etat": {}, "jours": [], "sortis": {}, "semaines": [], "semaine": semaine, "neufs": 0})
        if not L and D["semaine"] >= semaine and (D.get("apports") or [[""]])[-1][0] >= jour[:7]: continue
        total = verse(D, jour[:7], cfg)
        B = lire(DM, sp, lambda: {"sport": sp, "debut": None, "coupe": None, "essayes": NOUVEAUX, "m": [alea(g, infos=sp.endswith((" Infos", " Totaux", " Handicap")) and (sp.endswith(" Infos") or i % 2 == 0)) for i in range(NOUVEAUX)]})
        if not D["matchs"] and B["coupe"] is None: ecrire(DM, sp, B)
        M, E, X = B["m"], D["etat"], D["sortis"]
        if not D.get("graines"):
            G = graines(sp.endswith((" Infos", " Totaux", " Handicap"))); D["graines"] = [len(M), len(M) + len(G)]; M.extend(G); B["essayes"] += len(G); ecrire(DM, sp, B)
        if D["semaine"] < semaine:                # nouvelle semaine : on trie sur ce qui a été joué jusque-là
            if D["neufs"] >= MINI:
                n = 0
                for u in (0, 1):
                    V = sorted((i for i, r in enumerate(M) if r[0] == u and str(i) not in X), key=lambda i: note(M[i], E.get(str(i))))
                    for i in V[:max(0, min(len(V) // 5, len(V) - 50))]: X[str(i)] = D["semaine"]; n += 1
                for i, s in E.items():
                    if i not in X and perdant(s): X[i] = D["semaine"]; n += 1
                # la relève : la moitié descend des meilleurs, l'autre moitié est nouvelle
                parents = sorted((i for i in range(len(M)) if str(i) not in X and (E.get(str(i)) or [0, 0])[1] >= 30 and E[str(i)][3] > 0), key=lambda i: -note(M[i], E[str(i)]))[:20]; nes = 0
                h = random.Random(f"{sp} {semaine}"); infos = any(len(r) > 15 for r in M[:50])
                for k in range(NAISSANCES if n else 0):
                    r = enfant(M[h.choice(parents)], h) if parents and k % 2 else alea(h, infos=infos)
                    if r: M.append(r); nes += 1
                if nes: B["essayes"] += nes; ecrire(DM, sp, B)
                vivants = [i for i in range(len(M)) if str(i) not in X]; b = sorted(E[str(i)][0] for i in vivants if str(i) in E) or [total]
                D["semaines"].append({"s": D["semaine"], "matchs": D["neufs"], "sortis": n, "nes": nes, "reste": len(vivants), "mediane": round(b[len(b) // 2], 2), "tete": max(vivants, key=lambda i: note(M[i], E.get(str(i))), default=0)})
                D["neufs"] = 0
            D["semaine"] = semaine
        hors = {int(i) for i in X}
        for x in L: jouer(M, E, x, cfg, hors, total)
        D["matchs"] += len(L); D["neufs"] += len(L)
        # une photo des banques par jour ; au-delà de 60 jours, une par semaine. La photo ne garde que ce qui a bougé.
        P = {j: v for j, v in D["jours"]}; vu = {}
        for j in sorted(P):
            if j < jour: vu.update(P[j])
        P[jour] = {i: round(s[0], 2) for i, s in E.items() if vu.get(i) != round(s[0], 2)}; J = sorted(P)
        vieux = {}
        for j in J:                                # au-delà de 60 jours, une seule photo par semaine
            d = datetime.date.fromisoformat(j)
            if (datetime.date.fromisoformat(J[-1]) - d).days > 60:
                c = d.isocalendar()[:2]
                if c in vieux: P[j] = {**P.pop(vieux[c]), **P[j]}
                vieux[c] = j
        D["jours"] = [[j, P[j]] for j in sorted(P)]
        seuil = statistics.NormalDist().inv_cdf(1 - .05 / B["essayes"]); D["seuil"] = round(seuil, 2)
        D["prouves"] = [int(i) for i, s in E.items() if i not in X and s[1] >= 300 and s[0] > total and t_de(s) > seuil]
        ecrire(DD, sp, D); v = [s for i, s in E.items() if i not in X]
        resume[sp] = {"en_lice": len(M) - len(X), "sortis": len(X), "matchs": D["matchs"], "ont_parie": len(v), "gagnants": sum(s[0] > total for s in v), "prouves": len(D["prouves"]), "essayes": B["essayes"], "jour": jour, "verse": total}
    return resume
