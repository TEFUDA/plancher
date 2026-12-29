"""Arène : des dizaines de milliers de robots de trading en PAPIER, qui évoluent seuls.

Règle d'or : une décision prise à la clôture de l'heure t n'utilise que des données <= t
et s'exécute à l'ouverture de l'heure t+1. Un passage manqué est rattrapé à l'identique.
Ce programme ne sait parler à aucun compte de trading : il lit des prix publics, c'est tout.
"""
import json, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np

H = 3600_000
SYMS = ("BTC ETH BNB XRP ADA DOGE SOL LTC DOT LINK AVAX TRX ATOM UNI ETC XLM BCH FIL NEAR "
        "ALGO AAVE SHIB PAXG EUR").split()
NS = len(SYMS)
LB = [6, 12, 24, 48, 72, 120, 168, 240, 360, 720]          # fenêtres en heures
ML = [(6, 1e3), (6, 1e5), (24, 1e3), (24, 1e5), (72, 1e3), (72, 1e5)]   # horizon, régularisation
NL, NM = len(LB), len(ML)
# banque d'indicateurs : tendance, écart à la moyenne, écart au BTC, cassure, bruit, apprentissage
MOM, ZSC, SPR, BRK, NOI, MLI = 0, NL, 2 * NL, 3 * NL, 4 * NL, 5 * NL
NI = 5 * NL + NM

FAM = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Hasard", "Figés"]
DESC = ["suit la tendance", "parie sur le retour à la moyenne", "exploite l'écart avec le Bitcoin",
        "apprentissage automatique", "suit les cassures", "mélange de signaux", "joue au hasard (témoin)",
        "copies figées, jamais modifiées"]
PAR_FAM, REELLES, HASARD, FIGES, NFIG = 5000, 6, 6, 7, 60
N = PAR_FAM * 7 + NFIG
LEVIERS = np.array([1, 2, 3, 5, 10, 20], np.float32)
CAPITAL = 100.0
FRAIS = 0.0005                                             # 0,05 % par ordre
GLISSE = np.array([.0002 if s in ("BTC", "ETH", "EUR") else .0005 for s in SYMS], np.float32)
PORTAGE = 0.0001 / 8                                       # coût de détention horaire, payé dans les deux sens
MAINT = 0.01                                               # marge minimale avant liquidation
CHEFS = ["Prudent", "Équilibré", "Kamikaze", "Chef témoin"]
SEM = 168


# ---------------------------------------------------------------- données
def lire(url):
    for k in range(6):
        try:
            return json.load(urllib.request.urlopen(url, timeout=30))
        except urllib.error.HTTPError as e:
            if e.code == 400:
                return []
            time.sleep(3 * (k + 1))
        except Exception:
            time.sleep(2 * (k + 1))
    raise RuntimeError("source de prix injoignable")


def prix(debut, fin):
    """Bougies horaires closes de [debut, fin[ (ms). Renvoie temps, O, H, B, C (T x monnaies)."""
    T = (fin - debut) // H
    A = np.full((4, T, NS), np.nan)
    base = "https://data-api.binance.vision/api/v3/klines?interval=1h&limit=1000&symbol="

    def tache(a):
        j, d = a
        return j, lire(f"{base}{SYMS[j]}USDT&startTime={d}&endTime={min(d + 1000 * H, fin) - 1}")
    blocs = [(j, d) for j in range(NS) for d in range(debut, fin, 1000 * H)]
    with ThreadPoolExecutor(8) as ex:
        for j, L in ex.map(tache, blocs):
            for k in L:
                i = (k[0] - debut) // H
                if 0 <= i < T:
                    A[:, i, j] = [float(x) for x in k[1:5]]
    O, Hi, B, C = A
    trous = np.isnan(C)
    for i in range(1, T):                                  # maintenance de la bourse : prix inchangé
        m = trous[i]
        if m.any():
            C[i, m] = C[i - 1, m]
    for X in (O, Hi, B):
        X[trous] = C[trous]
    return debut + H * np.arange(T), O, Hi, B, C, trous


# ---------------------------------------------------------------- indicateurs
def moy(X, L):
    c = np.cumsum(np.vstack([np.zeros((1, X.shape[1])), np.nan_to_num(X)]), 0)
    n = np.cumsum(np.vstack([np.zeros((1, X.shape[1])), ~np.isnan(X)]), 0)
    R = np.full(X.shape, np.nan)
    R[L - 1:] = np.where(n[L:] - n[:-L] == L, (c[L:] - c[:-L]) / L, np.nan)
    return R


def extreme(X, L, f):
    """Maximum ou minimum glissant sur L heures, par doublement."""
    Y, k = X.copy(), 1
    while k < L:
        d = min(k, L - k)
        Z = np.full_like(Y, np.nan)
        Z[d:] = f(Y[d:], Y[:-d])
        Y, k = Z, k + d
    return Y


def bruit(temps):
    """Fausse série de prix, reproductible : le même hasard à la même heure, quel que soit le passage."""
    return np.stack([np.random.default_rng([77, int(t // H)]).standard_normal(NS) for t in temps])


def banque(temps, Hi, B, C):
    T = len(temps)
    X = np.full((T, NI, NS), np.nan, np.float32)
    lc = np.log(C)
    r = np.vstack([np.full((1, NS), np.nan), np.diff(lc, axis=0)])
    vol = np.sqrt(moy(r * r, 168)) + 1e-6
    sp = lc - lc[:, :1]
    W = bruit(temps)
    for k, L in enumerate(LB):
        X[L:, MOM + k] = ((lc[L:] - lc[:-L]) / (vol[L:] * np.sqrt(L)))
        for dep, S in ((ZSC, lc), (SPR, sp)):
            S0 = S - np.nanmean(S, 0)
            m = moy(S0, L)
            X[:, dep + k] = (S0 - m) / np.sqrt(np.maximum(moy(S0 * S0, L) - m * m, 1e-8))
        h, b = extreme(Hi, L, np.maximum), extreme(B, L, np.minimum)
        X[1:, BRK + k] = 2 * (lc[1:] - np.log(b[:-1])) / np.maximum(np.log(h[:-1] / b[:-1]), 1e-5) - 1
        X[:, NOI + k] = moy(W, L) * np.sqrt(L)
    X[:, SPR:SPR + NL, 0] = 0
    np.clip(X, -6, 6, out=X)
    apprentissage(temps, X, lc, vol)
    return X


def semaine(t):
    return (np.asarray(t) // H - 96) // SEM                # change chaque lundi à 0 h UTC


def apprentissage(temps, X, lc, vol, memoire=26):
    """Régression régularisée, réentraînée chaque lundi sur les 26 semaines précédentes seulement."""
    T, F = len(temps), 4 * NL
    sem = semaine(temps)
    sems = np.arange(sem[0], sem[-1] + 1)
    P = np.nan_to_num(X[:, :F]).transpose(0, 2, 1)          # T, monnaies, indicateurs
    ok = np.isfinite(X[:, :F]).all(1)
    for h in sorted({h for h, _ in ML}):
        Y = np.full((T, NS), np.nan)
        Y[:-h] = (lc[h:] - lc[:-h]) / (vol[:-h] * np.sqrt(h))
        Y = np.clip(Y, -4, 4)
        bon = ok & np.isfinite(Y)
        connu = semaine(temps + h * H + H)                  # semaine où la réponse est connue
        G, V, n = np.zeros((len(sems), F, F)), np.zeros((len(sems), F)), np.zeros(len(sems))
        for i, s in enumerate(sems):
            u = np.flatnonzero(connu == s)
            if len(u):
                b = bon[u]
                Q, y = P[u][b].astype(np.float64), Y[u][b]
                G[i], V[i], n[i] = Q.T @ Q, Q.T @ y, len(y)
        for i, s in enumerate(sems):
            if i < memoire:
                continue
            g, v, m = G[i - memoire:i].sum(0), V[i - memoire:i].sum(0), n[i - memoire:i].sum()
            if m < 5000:
                continue
            u = np.flatnonzero(sem == s)
            for k, (hh, reg) in enumerate(ML):
                if hh == h:
                    w = np.linalg.solve(g + reg * np.eye(F), v)
                    e = np.sqrt(w @ g @ w / m) + 1e-9
                    X[u, MLI + k] = np.where(ok[u], np.clip(P[u] @ w / e, -6, 6), np.nan)


# ---------------------------------------------------------------- robots
GENES = dict(idx=(np.int16, 3), poids=(np.float32, 3), sym=(np.int8, 0), lev=(np.float32, 0),
             ent=(np.float32, 0), sor=(np.float32, 0), sens=(np.int8, 0))
ETAT = dict(E=np.float64, q=np.float64, qb=np.float64, cote=np.int8, veut=np.int8, s1=np.float64, s2=np.float64,
            age=np.int32, ordres=np.int32, pic=np.float64, chute=np.float32, ne=np.int64, gen=np.int16)
fam = np.r_[np.repeat(np.arange(7), PAR_FAM), np.full(NFIG, FIGES)].astype(np.int8)


def naitre(rng, f):
    """Gènes tirés au sort pour les familles f (vecteur)."""
    n = len(f)
    L = lambda: rng.integers(0, NL, n)
    idx, w = np.zeros((n, 3), np.int16), np.zeros((n, 3), np.float32)
    for k, (dep, signe) in enumerate([(MOM, 1), (ZSC, -1), (SPR, -1), (MLI, 1), (BRK, 1)]):
        m = f == k
        idx[m, 0] = (dep + (rng.integers(0, NM, n) if k == 3 else L()))[m]
        w[m, 0] = signe
    m = f == 5
    dep, sg = np.array([MOM, ZSC, SPR, BRK, MLI]), np.array([1, -1, -1, 1, 1])
    for c in range(3):
        d = rng.integers(0, 5, n)
        idx[m, c] = np.where(d == 4, MLI + rng.integers(0, NM, n), dep[d] + L())[m]
        w[m, c] = (sg[d] * rng.uniform(.2, 1, n) * rng.choice([1, 1, 1, -1], n))[m]
    w[m] /= np.sqrt((w[m] ** 2).sum(1, keepdims=True))
    m = f == HASARD
    idx[m, 0], w[m, 0] = (NOI + L())[m], 1
    ent = rng.uniform(.5, 3, n)
    ent = np.where(f == 4, rng.uniform(.6, 1.3, n), ent)
    return dict(idx=idx, poids=w, sym=np.where(f == 2, rng.integers(1, NS, n), rng.integers(0, NS, n)).astype(np.int8),
                lev=rng.choice(LEVIERS, n), ent=ent.astype(np.float32),
                sor=(ent * rng.uniform(-.3, .8, n)).astype(np.float32), sens=rng.choice([0, 0, 1, -1], n).astype(np.int8))


def enfants(rng, G, a, b, f):
    """Croisement de deux bons parents, puis mutations."""
    n, neuf = len(a), naitre(rng, f)
    g = {}
    for bloc in (("idx", "poids"), ("sym",), ("lev",), ("ent", "sor"), ("sens",)):
        pere, mute = rng.random(n) < .5, rng.random(n) < .12
        for k in bloc:
            d = (slice(None),) + (None,) * (G[k].ndim - 1)
            g[k] = np.where(mute[d], neuf[k], np.where(pere[d], G[k][a], G[k][b])).astype(G[k].dtype)
    z = np.exp(rng.normal(0, .1, n))
    g["ent"], g["sor"] = (g["ent"] * z).astype(np.float32), (g["sor"] * z).astype(np.float32)
    return g


class Arene:
    def __init__(s, graine=1):
        s.graine, s.sem, s.t, s.depart = graine, -1, 0, 0
        s.G = naitre(np.random.default_rng([graine, 0]), fam)
        s.S = {k: np.zeros(N, d) for k, d in ETAT.items()}
        s.S["E"][:] = s.S["pic"][:] = CAPITAL
        s.S["E"][fam == FIGES] = 0
        s.part = np.zeros((len(CHEFS), N))                 # argent confié à chaque robot par chaque chef
        s.caisse = np.full(len(CHEFS), CAPITAL)
        s.ring = np.full((7, N), CAPITAL, np.float32)
        s.btc0, s.btc = 0., 0.
        s.hist, s.journal, s.nes, s.elim = [], [], 0, 0
        s.mis, s.sorti = [0.] * 8, [0.] * 8                # argent confié aux robots, et repris aux éliminés, par famille

    # --- notes : force du gain rapportée à sa régularité (statistique t), depuis la naissance
    def notes(s):
        a = np.maximum(s.S["age"], 1)
        m = s.S["s1"] / a
        v = np.maximum(s.S["s2"] / a - m * m, 1e-12)
        t = m / np.sqrt(v) * np.sqrt(a)
        return np.where((s.S["ordres"] >= 10) & (s.S["E"] > 5), t, -np.inf)

    def zero(s, i, t, gen=0):
        for k in ETAT:
            s.S[k][i] = 0
        s.S["E"][i] = s.S["pic"][i] = CAPITAL
        s.S["ne"][i], s.S["gen"][i] = t, gen
        s.ring[:, i] = CAPITAL

    def cout(s, i):
        return (FRAIS + GLISSE[s.G["sym"][i]]) * s.G["lev"][i] * np.abs(s.S["cote"][i])

    def choisir(s, note):
        """Chaque chef répartit SON argent sur les robots déjà prouvés (8 semaines d'âge). Le futur décide."""
        vieux = (s.S["age"] >= 8 * SEM) & np.isfinite(note)
        gain = np.where(vieux, s.S["s1"] / np.maximum(s.S["age"], 1), -np.inf)
        reel, tem = vieux & (fam < REELLES), vieux & (fam == HASARD)
        gardes = []
        for c in range(len(CHEFS)):
            cle = gain if c == 2 else note
            ok = (tem if c == 3 else reel) & (s.S["s1"] > 0)
            if c == 0:
                ok &= s.G["lev"] <= 3
            ordre = np.flatnonzero(ok)
            ordre = ordre[np.argsort(-cle[ordre], kind="stable")]
            nb, maxf = [(40, 10), (20, 6), (5, 5), (20, 20)][c]
            pris, cf, vus = [], np.zeros(8, int), set()
            for i in ordre[:3000]:
                sig = (fam[i], s.G["sym"][i], s.G["idx"][i, 0])      # pas deux fois le même pari
                if cf[fam[i]] < maxf and sig not in vus:
                    pris.append(i); cf[fam[i]] += 1; vus.add(sig)
                    if len(pris) == nb:
                        break
            neuf = np.zeros(N)
            tot = s.part[c].sum() + s.caisse[c]
            pris = np.array(pris, int)
            if len(pris):
                neuf[pris] = tot / nb                       # le reste attend en liquide
            i = np.flatnonzero(neuf != s.part[c])
            frais = (np.abs(neuf[i] - s.part[c, i]) * s.cout(i)).sum()
            s.part[c], s.caisse[c] = neuf, tot - neuf.sum() - frais
            gardes.append(pris)
        return np.concatenate(gardes)

    def evoluer(s, t, sem):
        rng = np.random.default_rng([s.graine, int(sem)])
        note = s.notes()
        gardes = np.zeros(N, bool)
        gardes[s.choisir(note)] = True
        mort = s.S["E"] <= 5
        for f in range(7):
            m = np.flatnonzero(fam == f)
            mur = m[(s.S["age"][m] >= 4 * SEM) | mort[m]]
            o = mur[np.argsort(note[mur], kind="stable")]
            sortants = o[:max(int(.2 * len(o)), int(mort[m].sum()))]
            sortants = sortants[~gardes[sortants]]
            ok = mur[np.isfinite(note[mur])]
            if not len(sortants) or len(ok) < 50:
                continue
            elite = ok[np.argsort(-note[ok], kind="stable")][:max(25, len(m) // 20)]
            a, b = rng.choice(elite, len(sortants)), rng.choice(elite, len(sortants))
            g, gen = enfants(rng, s.G, a, b, fam[sortants]), s.S["gen"][a] + 1
            hasard = rng.random(len(sortants)) < .15        # du sang neuf
            n0 = naitre(rng, fam[sortants])
            for k in g:
                g[k][hasard] = n0[k][hasard]
                s.G[k][sortants] = g[k]
            s.mis[f] += CAPITAL * len(sortants)
            s.sorti[f] += float(s.S["E"][sortants].sum())
            s.zero(sortants, t, np.where(hasard, 0, gen))
            s.nes += len(sortants)
            s.elim += len(sortants)

    def nouvelle_annee(s, t, btc):
        """Tout le monde repart avec 100 €. Les 60 meilleurs sont copiés et figés pour l'année."""
        note = s.notes()
        fig = np.flatnonzero(fam == FIGES)
        ch = np.concatenate([(lambda m: m[np.argsort(-note[m], kind="stable")][:NFIG // REELLES])(np.flatnonzero(fam == f))
                             for f in range(REELLES)])
        for k in s.G:
            s.G[k][fig] = s.G[k][ch]
        gardes = {k: s.S[k].copy() for k in ("s1", "s2", "age", "ordres", "gen", "ne")}
        s.zero(np.arange(N), t)
        for k, v in gardes.items():                         # la réputation est gardée, pas l'argent
            s.S[k][:] = v
        s.S["ordres"][fig] = s.S["s1"][fig] = s.S["s2"][fig] = s.S["age"][fig] = 0
        s.S["ne"][fig] = t
        s.part[:], s.caisse[:] = 0, CAPITAL
        s.choisir(s.notes())
        s.btc0 = s.btc = btc
        s.depart, s.hist, s.nes, s.elim = t, [], 0, 0
        s.mis, s.sorti = [CAPITAL * int((fam == f).sum()) for f in range(8)], [0.] * 8

    # --- une heure de marché
    def heure(s, t, O, Hi, B, C, Cp, X):
        S, G = s.S, s.G
        y = G["sym"].astype(np.intp)
        vif = (S["E"] > 5)
        cote = np.where(vif & np.isfinite(C[y]), S["veut"], 0).astype(np.int8)
        E0, E, q, qb = S["E"].copy(), S["E"], S["q"], S["qb"]
        p, o, cp = C[y], O[y], Cp[y]
        z = lambda v: np.where(np.isfinite(v), v, 0)
        E += q * z(o - cp) + qb * (O[0] - Cp[0])
        ch = np.flatnonzero(cote != S["cote"])
        if len(ch):
            pair = fam[ch] == 2
            pair |= (fam[ch] == FIGES) & (G["idx"][ch, 0] >= SPR) & (G["idx"][ch, 0] < BRK) & (G["poids"][ch, 1] == 0)
            tx = FRAIS + GLISSE[y[ch]]
            E[ch] -= np.abs(q[ch]) * z(o[ch]) * tx + np.abs(qb[ch]) * O[0] * (FRAIS + GLISSE[0])
            nom = np.maximum(E[ch], 0) * G["lev"][ch] * cote[ch] * np.where(pair, .5, 1)
            q[ch] = np.where(cote[ch] != 0, nom / o[ch], 0)
            qb[ch] = np.where(pair, -nom / O[0], 0)
            E[ch] -= np.abs(nom) * tx + np.abs(qb[ch]) * O[0] * (FRAIS + GLISSE[0])
            S["ordres"][ch] += 1
            S["cote"][ch] = cote[ch]
        # pire moment de l'heure : liquidation si la marge ne suffit plus
        pire = q * z(np.where(q > 0, B[y], Hi[y]) - o) + np.where(qb > 0, qb * (B[0] - O[0]), qb * (Hi[0] - O[0]))
        nominal = np.abs(q) * z(p) + np.abs(qb) * C[0]
        mort = (nominal > 0) & (E + pire <= MAINT * nominal)
        E += q * z(p - o) + qb * (C[0] - O[0]) - nominal * PORTAGE
        mort |= (E <= 5) & vif
        E[mort] = 0; q[mort] = 0; qb[mort] = 0; S["cote"][mort] = 0
        r = np.log(np.maximum(E, 1e-2) / np.maximum(E0, 1e-2))
        act = vif | mort
        S["s1"] += np.where(act, r, 0); S["s2"] += np.where(act, r * r, 0); S["age"] += act
        np.maximum(S["pic"], E, out=S["pic"])
        S["chute"][:] = np.maximum(S["chute"], 1 - E / np.maximum(S["pic"], 1e-9))
        c, i = np.nonzero(s.part)
        s.part[c, i] *= E[i] / np.maximum(E0[i], 1e-9)
        s.btc = C[0]
        # décision pour l'heure suivante
        f = X.ravel()
        x = sum(G["poids"][:, k] * np.where(G["poids"][:, k] != 0, f[G["idx"][:, k].astype(np.intp) * NS + y], 0) for k in range(3))
        x = np.where(np.isfinite(x), x, 0)
        v = np.where(x > G["ent"], 1, np.where(x < -G["ent"], -1, np.where(S["cote"] * x > G["sor"], S["cote"], 0)))
        S["veut"][:] = np.where((G["sens"] == 0) | (v == G["sens"]), v, 0)
        s.t = t

    def chefs(s):
        return s.part.sum(1) + s.caisse

    def point(s, t):
        E = s.S["E"]
        s.hist.append([int(t // 1000), *[round(float(v), 2) for v in s.chefs()],
                       round(float(E[fam == FIGES].mean()), 2), round(float(CAPITAL * s.btc / s.btc0), 2) if s.btc0 else 100,
                       *[round(float(np.median(E[fam == f])), 2) for f in range(7)],
                       *[round(float(E[fam == f].max()), 2) for f in range(7)]])
        s.ring = np.roll(s.ring, 1, 0)
        s.ring[0] = E

    def avancer(s, temps, O, Hi, B, C, X, annees=()):
        for i in range(1, len(temps)):
            t = int(temps[i])
            if t <= s.t:
                continue
            sem = int(semaine(t))
            if s.sem < 0:
                s.sem = sem
            if sem != s.sem:
                s.evoluer(t, sem)
                s.sem = sem
                s.journal = (s.journal + [[t // 1000, s.nes]])[-60:]
            if t in annees:
                yield s
                s.nouvelle_annee(t, float(O[i, 0]))
            s.heure(t, O[i], Hi[i], B[i], C[i], C[i - 1], X[i])
            if (t // H) % 24 == 23:
                s.point(t + H)

    # --- sauvegarde
    def sauver(s, f):
        meta = {k: getattr(s, k) for k in ("graine", "sem", "t", "depart", "btc0", "btc", "hist", "journal", "nes", "elim", "mis", "sorti")}
        i = np.flatnonzero(s.part.any(0))
        np.savez_compressed(f, meta=json.dumps(meta), pi=i, part=s.part[:, i], caisse=s.caisse, ring=s.ring,
                            **{"G_" + k: v for k, v in s.G.items()}, **{"S_" + k: v for k, v in s.S.items()})

    @classmethod
    def charger(cls, f):
        s, z = cls(), np.load(f)
        for k, v in json.loads(str(z["meta"])).items():
            setattr(s, k, v)
        for k in s.G:
            s.G[k] = z["G_" + k].copy()
        for k in s.S:
            s.S[k] = z["S_" + k].copy()
        s.part[:, z["pi"]], s.caisse, s.ring = z["part"], z["caisse"].copy(), z["ring"].copy()
        return s


# ---------------------------------------------------------------- bilan lisible
def nom_signal(i):
    for dep, n in ((MLI, "IA"), (NOI, "hasard"), (BRK, "cassure"), (SPR, "écart au BTC"), (ZSC, "retour à la moyenne"), (MOM, "tendance")):
        if i >= dep:
            return f"{n} {ML[i - dep][0] if dep == MLI else LB[i - dep]} h"


def fiche(s, i, note):
    G, S = s.G, s.S
    e = float(S["E"][i])
    return dict(id=f"{FAM[fam[i]][0] if fam[i] < 7 else 'F'}{i:05d}", fam=int(fam[i]), sym=SYMS[G["sym"][i]], lev=int(G["lev"][i]),
                sig=" + ".join(nom_signal(int(G["idx"][i, k])) for k in range(3) if G["poids"][i, k] != 0),
                sens=int(G["sens"][i]), E=round(e, 2), j1=round(e / max(float(s.ring[0, i]), .01) - 1, 4),
                j7=round(e / max(float(s.ring[6, i]), .01) - 1, 4), ordres=int(S["ordres"][i]), chute=round(float(S["chute"][i]), 3),
                gen=int(S["gen"][i]), age=int(S["age"][i] // 24), pos=int(S["cote"][i]), note=round(float(note[i]), 2) if np.isfinite(note[i]) else None)


def mesures(h, col):
    v = np.array([CAPITAL] + [x[col] for x in h])
    r = np.diff(v) / np.maximum(v[:-1], .01)
    if len(r) < 2:
        return dict(fin=round(float(v[-1]), 2), chute=0)
    bas = np.sqrt((np.minimum(r, 0) ** 2).mean())
    mois = v[::30]
    return dict(fin=round(float(v[-1]), 2), chute=round(float((1 - v / np.maximum.accumulate(v)).max()), 3),
                sharpe=round(float(r.mean() / (r.std() + 1e-9) * 365 ** .5), 2), sortino=round(float(r.mean() / (bas + 1e-9) * 365 ** .5), 2),
                mois=int((np.diff(mois) > 0).sum()), nmois=len(mois) - 1)


def bilan(s):
    E, note = s.S["E"], s.notes()
    b = dict(t=int(s.t // 1000) + 3600, depart=int(s.depart // 1000), n=int(N), nes=int(s.nes), chefs=CHEFS,
             valeurs=[round(float(v), 2) for v in s.chefs()], fige=round(float(E[fam == FIGES].mean()), 2),
             btc=round(float(CAPITAL * s.btc / s.btc0), 2) if s.btc0 else 100, familles=[], hist=s.hist,
             mesures={n: mesures(s.hist, 1 + k) for k, n in enumerate(CHEFS + ["Figés", "Bitcoin"])})
    for f in range(8):
        e = E[fam == f]
        nt = note[fam == f]
        b["familles"].append(dict(nom=FAM[f], desc=DESC[f], n=len(e), med=round(float(np.median(e)), 2),
                                  tous=round(CAPITAL * (float(e.sum()) + s.sorti[f]) / max(s.mis[f], 1), 2),
                                  max=round(float(e.max()), 2), gagnants=round(float((e > CAPITAL).mean()), 4),
                                  ruines=round(float((e <= 5).mean()), 4), x10=int((e >= 1000).sum()), x1000=int((e >= 100000).sum()),
                                  forts=round(float((nt > 2).mean()), 4)))
    reel = np.flatnonzero(fam < REELLES)
    b["top"] = [fiche(s, i, note) for i in reel[np.argsort(-E[reel], kind="stable")][:20]]
    b["equipes"] = [[dict(fiche(s, i, note), part=round(float(s.part[c, i]), 2)) for i in np.argsort(-s.part[c], kind="stable")[:40] if s.part[c, i] > 0]
                    for c in range(3)]
    return b
