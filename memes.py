"""Arène memecoins (Solana), en PAPIER. Aucun portefeuille, aucune clé, aucun ordre réel possible.

À chaque passage : on photographie un échantillon de jetons tout neufs, puis on relit, 4 heures après chaque photo,
ce que le prix a vraiment fait minute par minute. Un robot décide sur la photo seule ; l'achat part une minute plus tard.
"""
import json, os, random, sys, time, datetime as D, urllib.request, urllib.error
import numpy as np

ici = os.path.dirname(os.path.abspath(__file__))
ETAT, DATA = os.path.join(ici, "memes.npz"), os.path.join(ici, "memes.json")
API = "https://api.geckoterminal.com/api/v2/networks/solana/"
PAUSE, PAR_PASSAGE = 6.5, 40                              # limite publique : environ 10 appels par minute
DUREE = 240                                               # minutes suivies après l'achat
TAXE, PRIORITE = 0.0125, 0.10                             # 1,25 % par ordre + 0,10 € de frais de réseau
ECHEC = 0.05                                              # ordres qui n'aboutissent pas (frais perdus)
INVENDABLE = 0.7                                          # plus aucun échange après le signal : on brade
CAPITAL, SEM = 100.0, 7 * 86400

TRAITS = ["age", "liquidite", "valeur", "achats", "ventes", "part_achats", "acheteurs", "volume", "acceleration", "hausse5", "hausse60",
          "pertes_memoire", "gains_memoire", "ia"]
BORNES = np.array([(0, 60), (7, 12), (7, 14), (0, 6), (0, 6), (.3, 1), (0, 6), (4, 12), (0, 1), (-.7, 1.5), (-.7, 2.5), (.3, 1), (0, .6), (-.3, .3)])
F, NB = len(TRAITS), 11                                   # 11 traits lus sur la photo, 3 tirés de l'expérience
STOPS, ARME, SUIT, TENUE = [.06, .10, .20, .35, 1.], [.12, .30, .80], [.06, .15, .30], [15, 60, 240]
SORTIES = np.array([(s, a, d, t, h) for s in STOPS for a in ARME for d in SUIT for t in TENUE for h in (0, 1)])
GROK = int(np.flatnonzero((SORTIES == (.06, .12, .06, 240, 1)).all(1))[0])
MISES = np.array([.02, .04, .08, .15, .30])

FAM = ["V1 Grok", "V2 Grok sans mémoire", "V3 Mémoire", "V4 IA", "V6 Volume", "V7 Nouveaux", "V8 Prudence", "V9 Libre", "V10 Hasard"]
DESC = ["règles du post, avec mémoire des pertes", "mêmes règles, mémoire coupée", "mémoire des pertes et des gains", "apprentissage automatique",
        "accélérations de volume", "jetons de moins de 10 min", "réduit sa mise après 3 pertes", "invente ses propres règles", "achète au hasard (témoin)"]
PAR, HASARD = 1500, 8
fam = np.r_[0, 1, np.repeat(np.arange(2, 9), PAR)].astype(np.int8)
N = len(fam)
CHEFS = ["Équipe memecoins", "Équipe témoin"]


def lire(chemin):
    for k in range(4):
        time.sleep(PAUSE)
        try:
            r = urllib.request.Request(API + chemin, headers={"Accept": "application/json", "User-Agent": "arene-papier/1.0"})
            return json.load(urllib.request.urlopen(r, timeout=30))
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            time.sleep(20 * (k + 1))
        except Exception:
            time.sleep(5)
    return None


def photo(x, t):
    """Traits d'un jeton tels qu'on les voit à l'instant t."""
    a = x["attributes"]
    n = lambda v: float(v or 0)
    tr, vo, ch = a.get("transactions") or {}, a.get("volume_usd") or {}, a.get("price_change_percentage") or {}
    m5, m30 = tr.get("m5") or {}, vo.get("m30") or vo.get("h1")
    ne = D.datetime.fromisoformat(a["pool_created_at"].replace("Z", "+00:00")).timestamp()
    ac, ve = n(m5.get("buys")), n(m5.get("sells"))
    f = [(t - ne) / 60, np.log1p(n(a.get("reserve_in_usd"))), np.log1p(n(a.get("fdv_usd"))), np.log1p(ac), np.log1p(ve),
         ac / max(ac + ve, 1), np.log1p(n(m5.get("buyers"))), np.log1p(n(vo.get("m5"))), n(vo.get("m5")) / max(n(m30), 1),
         n(ch.get("m5")) / 100, n(ch.get("h1")) / 100]
    return dict(a=a["address"], nom=(a.get("name") or "?")[:24], t=int(t), liq=n(a.get("reserve_in_usd")), f=[round(float(v), 4) for v in f])


def sorties(bougies, t, liq=None):
    """Prix de sortie / prix d'entrée pour chaque politique de sortie. None sans prix exploitable."""
    b = np.array(sorted([x[:6] for x in bougies if x[0] >= t + 60 and x[0] <= t + 60 * (DUREE + 5)]), float)
    if not len(b) or b[0, 0] > t + 1800:                    # personne d'autre n'échange : on revend au même prix, frais perdus
        return np.ones(len(SORTIES))
    if b[0, 1] <= 0:
        return None
    if liq:
        # Pour multiplier le prix par x, il faut verser (racine de x - 1) fois la réserve. Un bond sans cet argent veut dire
        # que la réserve a été retirée : le prix affiché ne vaut plus rien, et on ne peut plus vendre.
        for i in range(len(b)):
            avant = b[i, 1] if i == 0 else b[i - 1, 4]
            reserve = liq / 2 * np.sqrt(avant / b[0, 1])
            if b[i, 2] > 3 * avant and b[i, 5] < .1 * reserve * (np.sqrt(b[i, 2] / avant) - 1):
                b[i:, 1:5] = b[0, 1] * 1e-9
                break
    p, m = b[0, 1], (b[:, 0] - b[0, 0]) / 60
    O, Hi, B, C = (b[:, i] / p for i in (1, 2, 3, 4))
    st, arme, suit, tenue, demi = SORTIES.T
    K = len(SORTIES)
    R, reste, haut, fini = np.zeros(K), np.ones(K), np.ones(K), np.zeros(K, bool)
    for i in range(len(b)):
        suivant = O[i + 1] if i + 1 < len(b) else None
        niveau = np.maximum(1 - st, np.where(haut >= 1 + arme, haut * (1 - suit), 0))   # le plus bas passe avant le plus haut : prudent
        touche = ~fini & (B[i] <= niveau)
        px = np.minimum(niveau, suivant) if suivant is not None else np.minimum(niveau, C[i]) * INVENDABLE
        R += np.where(touche, reste * px, 0); fini |= touche
        moitie = ~fini & (demi == 1) & (reste == 1) & (Hi[i] >= 1.4)
        R += np.where(moitie, .5 * (min(1.4, suivant) if suivant is not None else 1.4 * INVENDABLE), 0)
        reste = np.where(moitie, .5, reste)
        haut = np.maximum(haut, Hi[i])
        temps = ~fini & (m[i] >= tenue)
        R += np.where(temps, reste * (suivant if suivant is not None else C[i] * INVENDABLE), 0); fini |= temps
    return R + np.where(fini, 0, reste * C[-1] * INVENDABLE)


def naitre(rng, f):
    """Un robot = jusqu'à 4 conditions (bas/haut) sur les traits, une sortie, une mise."""
    n = len(f)
    bas, haut = np.full((n, F), -np.inf), np.full((n, F), np.inf)
    actif = np.argsort(rng.random((n, F)), 1)[:, :3]
    seuil = BORNES[:, 0] + rng.random((n, F)) * (BORNES[:, 1] - BORNES[:, 0])
    i = np.arange(n)
    for c in range(3):
        u = (rng.random(n) < .75) & (f != HASARD)
        j = actif[:, c]
        sens = rng.random(n) < .5
        k = u & sens; bas[i[k], j[k]] = seuil[i[k], j[k]]
        k = u & ~sens; haut[i[k], j[k]] = seuil[i[k], j[k]]
    ex = lambda nom, m, v, T: T.__setitem__((i[m], TRAITS.index(nom)), v[m])
    ex("pertes_memoire", f == 2, rng.uniform(.4, .95, n), haut); ex("gains_memoire", f == 2, rng.uniform(.02, .35, n), bas)
    ex("ia", f == 3, rng.uniform(-.15, .2, n), bas)
    ex("acceleration", f == 4, rng.uniform(.2, .9, n), bas); ex("age", f == 5, rng.uniform(1, 10, n), haut)
    return dict(bas=bas, haut=haut, sortie=rng.integers(0, len(SORTIES), n), mise=rng.choice(MISES, n),
                calme=((f == 6) | (rng.random(n) < .2)).astype(np.int8),
                hasard=np.where(f == HASARD, rng.uniform(.02, .6, n), 1.0))


class Memes:
    LISTE = ("E", "s1", "s2", "ordres", "gagnes", "serie", "ne", "gen")

    def __init__(s):
        s.t0 = s.t = int(time.time()); s.sem = None
        s.G = naitre(np.random.default_rng([4, 0]), fam)
        for i in (0, 1):                                   # règles du post qu'on peut vérifier avec des données gratuites
            s.G["bas"][i], s.G["haut"][i] = -np.inf, np.inf
            s.G["haut"][i, TRAITS.index("hausse60")] = 1.4
            s.G["sortie"][i], s.G["mise"][i], s.G["calme"][i], s.G["hasard"][i] = GROK, .08, 0, 1
        s.G["haut"][0, TRAITS.index("pertes_memoire")] = .8
        s.S = {k: np.zeros(N) for k in s.LISTE}
        s.S["E"][:], s.S["ne"][:] = CAPITAL, s.t0
        s.part, s.caisse = np.zeros((2, N)), np.full(2, CAPITAL)
        s.file, s.memoire, s.vus, s.hist = [], [], [], []
        s.compte = dict(vus=0, juges=0, invendables=0, div2=0, x2=0)
        s.mis, s.sorti = [CAPITAL * int((fam == f).sum()) for f in range(9)], [0.] * 9

    def experience(s, f, t):
        """Mémoire (25 jetons les plus ressemblants) et IA, d'après les seuls résultats déjà connus à l'instant t."""
        k = [m for m in s.memoire if m[0] + (DUREE + 5) * 60 <= t]
        if len(k) < 100:
            return [.5, .2, 0.]
        X, y = np.array([m[1] for m in k]), np.array([m[2] for m in k])
        mu, sd = X.mean(0), X.std(0) + 1e-6
        Z, z = np.clip((X - mu) / sd, -4, 4), np.clip((np.array(f) - mu) / sd, -4, 4)
        v = y[np.argsort(((Z - z) ** 2).sum(1))[:25]]
        w = np.linalg.solve(Z.T @ Z + 50 * np.eye(NB), Z.T @ (y - y.mean()))
        return [float((v < 0).mean()), float((v > .2).mean()), float(np.clip(z @ w + y.mean(), -1, 1))]

    def juger(s, x, R):
        """Fait jouer un jeton à tous les robots, une fois son histoire connue."""
        f = np.array(x["f"] + s.experience(x["f"], x["t"]))
        s.compte["juges"] += 1
        S, G = s.S, s.G
        if R is None:
            s.compte["invendables"] += 1
            return
        rng = np.random.default_rng([x["t"], sum(map(ord, x["a"]))])
        E0 = S["E"].copy()
        joue = (E0 > 5) & (f >= G["bas"]).all(1) & (f <= G["haut"]).all(1) & (rng.random(N) < G["hasard"]) & (S["ne"] <= x["t"])
        rate = joue & (rng.random(N) < ECHEC)
        mise = E0 * G["mise"] * np.where((G["calme"] == 1) & (S["serie"] <= -3), .5, 1)
        r, cote = np.maximum(R[G["sortie"]], 0), max(x["liq"], 1) / 2
        v = mise * (1 - TAXE) / (1 + mise / cote) * r                               # notre achat fait monter le prix
        v = v / (1 + v / np.maximum(cote * np.sqrt(r), 1e-9)) * (1 - TAXE)          # notre vente le fait baisser
        d = np.where(rate, -PRIORITE, np.where(joue, v - mise - 2 * PRIORITE, 0))
        S["E"][:] = np.maximum(E0 + d, 0)
        lr = np.where(joue, np.log(np.maximum(S["E"], .01) / np.maximum(E0, .01)), 0)
        S["s1"] += lr; S["s2"] += lr * lr; S["ordres"] += joue; S["gagnes"] += joue & (d > 0)
        S["serie"][:] = np.where(joue, np.where(d > 0, np.maximum(S["serie"], 0) + 1, np.minimum(S["serie"], 0) - 1), S["serie"])
        s.part *= S["E"] / np.maximum(E0, 1e-9)
        ref = R[GROK] * (1 - TAXE) ** 2 - 1
        fin = R[np.flatnonzero((SORTIES == (1., .8, .3, 240, 0)).all(1))[0]]
        s.compte["div2"] += int(fin < .5); s.compte["x2"] += int(fin > 2)
        s.memoire = (s.memoire + [[x["t"], x["f"], round(float(np.clip(ref, -1, 1)), 4)]])[-6000:]

    def notes(s):
        n = np.maximum(s.S["ordres"], 1); m = s.S["s1"] / n
        return np.where((s.S["ordres"] >= 20) & (s.S["E"] > 5), m / np.sqrt(np.maximum(s.S["s2"] / n - m * m, 1e-9)) * np.sqrt(n), -np.inf)

    def lundi(s, t, sem):
        rng, note = np.random.default_rng([4, sem]), s.notes()
        gardes = np.zeros(N, bool); gardes[:2] = True
        for c, m in enumerate((fam < HASARD, fam == HASARD)):
            ok = np.flatnonzero(m & (s.S["ordres"] >= 50) & (s.S["s1"] > 0) & np.isfinite(note))
            pris = ok[np.argsort(-note[ok], kind="stable")][:20]
            tot = s.part[c].sum() + s.caisse[c]
            s.part[c] = 0; s.part[c, pris] = tot / 20; s.caisse[c] = tot - s.part[c].sum()
            gardes[pris] = True
        for f in range(2, 9):
            m = np.flatnonzero(fam == f)
            mur = m[np.isfinite(note[m]) | (s.S["E"][m] <= 5) | (t - s.S["ne"][m] > 3 * SEM)]     # trop peu actif : dehors aussi
            o = mur[np.argsort(note[mur], kind="stable")]
            out = o[:max(len(o) // 5, int((~np.isfinite(note[mur])).sum()))]; out = out[~gardes[out]]
            ok = m[np.isfinite(note[m])]
            if not len(out) or len(ok) < 50:
                continue
            el = ok[np.argsort(-note[ok], kind="stable")][:max(25, len(m) // 20)]
            a, b, neuf = rng.choice(el, len(out)), rng.choice(el, len(out)), naitre(rng, fam[out])
            sang = rng.random(len(out)) < .15
            for blocs in (("bas", "haut"), ("sortie",), ("mise",), ("calme",), ("hasard",)):
                pere, mute = rng.random(len(out)) < .5, (rng.random(len(out)) < .15) | sang
                for k in blocs:
                    d = (slice(None),) + (None,) * (s.G[k].ndim - 1)
                    s.G[k][out] = np.where(mute[d], neuf[k], np.where(pere[d], s.G[k][a], s.G[k][b]))
            s.mis[f] += CAPITAL * len(out); s.sorti[f] += float(s.S["E"][out].sum())
            gen = np.where(sang, 0, s.S["gen"][a] + 1)
            for k in s.LISTE:
                s.S[k][out] = 0
            s.S["E"][out], s.S["ne"][out], s.S["gen"][out] = CAPITAL, t, gen

    def passage(s, lire=lire, maintenant=None):
        t = int(maintenant or time.time())
        sem = (t // 86400 - 4) // 7
        prets = [x for x in s.file if x["t"] + (DUREE + 6) * 60 <= t][:PAR_PASSAGE + 20]
        for x in prets:
            if t - x["t"] < 5 * 86400:
                j = lire(f"pools/{x['a']}/ohlcv/minute?aggregate=1&limit=300&currency=usd&before_timestamp={x['t'] + (DUREE + 5) * 60}")
                if j:
                    s.juger(x, sorties(j["data"]["attributes"]["ohlcv_list"], x["t"], x["liq"]))
        faits = {x["a"] for x in prets}
        s.file = [x for x in s.file if x["a"] not in faits]
        if s.sem is not None and sem != s.sem:
            s.lundi(t, sem)
        s.sem = sem
        neufs = {}
        for p in (1, 3, 5, 8):
            j = lire(f"new_pools?page={p}")
            quand = int(maintenant or time.time())
            for x in (j or {}).get("data", []):
                try:
                    q = photo(x, quand)
                except (KeyError, ValueError, TypeError):
                    continue
                if q["liq"] >= 1000 and q["a"] not in s.vus:
                    neufs[q["a"]] = q
        neufs = random.Random(t).sample(list(neufs.values()), min(PAR_PASSAGE, len(neufs)))
        s.file += neufs; s.compte["vus"] += len(neufs)
        s.vus = (s.vus + [x["a"] for x in neufs])[-3000:]
        s.t = t
        jour = t // 86400
        ligne = [t, *[round(float(v), 2) for v in s.chefs()], round(float(s.S["E"][0]), 2), round(float(s.S["E"][1]), 2),
                 *[round(float(np.median(s.S["E"][fam == f])), 2) for f in range(2, 9)]]
        if s.hist and s.hist[-1][0] // 86400 == jour:
            s.hist[-1] = ligne
        else:
            s.hist.append(ligne)

    def chefs(s):
        return s.part.sum(1) + s.caisse

    def bilan(s):
        E, note, fs = s.S["E"], s.notes(), []
        for f in range(9):
            m = fam == f
            o = s.S["ordres"][m].sum()
            fs.append(dict(nom=FAM[f], desc=DESC[f], n=int(m.sum()), med=round(float(np.median(E[m])), 2), max=round(float(E[m].max()), 2),
                           tous=round(CAPITAL * (float(E[m].sum()) + s.sorti[f]) / s.mis[f], 2), ordres=int(o),
                           reussite=round(float(s.S["gagnes"][m].sum() / o), 3) if o else None))
        top = np.argsort(-E, kind="stable")[:15]
        return dict(t=s.t, depart=s.t0, n=N, chefs=CHEFS, valeurs=[round(float(v), 2) for v in s.chefs()], compte=s.compte, attente=len(s.file),
                    familles=fs, hist=s.hist, top=[dict(nom=FAM[fam[i]], id=int(i), E=round(float(E[i]), 2), ordres=int(s.S["ordres"][i]),
                                                        reussite=round(float(s.S["gagnes"][i] / max(s.S["ordres"][i], 1)), 3), gen=int(s.S["gen"][i]),
                                                        regles=regles(s.G, i)) for i in top if s.S["ordres"][i] > 0])

    def sauver(s, f=ETAT):
        meta = {k: getattr(s, k) for k in ("t0", "t", "sem", "file", "memoire", "vus", "hist", "compte", "mis", "sorti")}
        np.savez_compressed(f, meta=json.dumps(meta), part=s.part, caisse=s.caisse, **{"G_" + k: v for k, v in s.G.items()}, **{"S_" + k: v for k, v in s.S.items()})

    @classmethod
    def charger(cls, f=ETAT):
        s, z = cls(), np.load(f)
        for k, v in json.loads(str(z["meta"])).items():
            setattr(s, k, v)
        s.part, s.caisse = z["part"].copy(), z["caisse"].copy()
        for k in s.G:
            s.G[k] = z["G_" + k].copy()
        for k in s.S:
            s.S[k] = z["S_" + k].copy()
        return s


def regles(G, i):
    noms = dict(age="âge (min)", liquidite="liquidité", valeur="valorisation", achats="achats 5 min", ventes="ventes 5 min", part_achats="part d'achats",
                acheteurs="acheteurs 5 min", volume="volume 5 min", acceleration="accélération", hausse5="hausse 5 min", hausse60="hausse 1 h",
                pertes_memoire="pertes en mémoire", gains_memoire="gains en mémoire", ia="note IA")
    log = {"liquidite", "valeur", "achats", "ventes", "acheteurs", "volume"}
    pc = {"part_achats", "hausse5", "hausse60", "pertes_memoire", "gains_memoire", "ia", "acceleration"}
    val = lambda k, v: f"{np.expm1(v):,.0f}".replace(",", " ") if k in log else f"{v * 100:.0f} %" if k in pc else f"{v:.0f}"
    r = [f"{noms[k]} {s} {val(k, X[i, j])}" for j, k in enumerate(TRAITS) for s, X in (("≥", G["bas"]), ("≤", G["haut"])) if np.isfinite(X[i, j])]
    st, a, d, t, h = SORTIES[int(G["sortie"][i])]
    return "Achète si " + (", ".join(r) or "tirage au sort") + f". Mise {G['mise'][i] * 100:.0f} %, " + (f"stop −{st * 100:.0f} %" if st < 1 else "sans stop") + \
        f", suiveur dès +{a * 100:.0f} %, {t:.0f} min max" + (", moitié vendue à +40 %" if h else "") + "."


if __name__ == "__main__":
    m = Memes.charger() if os.path.exists(ETAT) else Memes()
    m.passage(); m.sauver()
    json.dump(m.bilan(), open(DATA, "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    print("memecoins", m.compte, "en attente", len(m.file), dict(zip(CHEFS, m.chefs().round(2))))
