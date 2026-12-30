"""Débusqueur de memecoins à très forte hausse, en PAPIER. Aucun portefeuille, aucun ordre réel.

Une fois par jour, on inscrit des jetons déjà nés mais encore petits, sur quatre réseaux, avec tous leurs traits du moment.
On ne supprime jamais un perdant. Chaque méthode achète un ticket de 1 € par jour ; le témoin tire au sort dans la même liste.
"""
import json, os, time, datetime as D
import numpy as np
import memes as M

ici = os.path.dirname(os.path.abspath(__file__))
ETAT, DATA = os.path.join(ici, "fusees_etat.json"), os.path.join(ici, "fusees.json")
RESEAUX = ["solana", "base", "eth", "bsc"]
TAXE, PRIORITE = .0125, dict(solana=.05, base=.03, bsc=.10, eth=1.0)     # frais de réseau par ordre, en euros
EXCLUS = {"USDC", "USDT", "DAI", "USDE", "USDS", "WETH", "CBBTC", "WBTC", "WBNB", "SOL", "WSOL", "ETH", "BNB", "STETH", "WSTETH", "JITOSOL", "MSOL", "CBETH", "RETH", "PYUSD", "FDUSD", "USD1", "EURC", "BTCB", "JUPSOL", "WEETH"}
T = ["age", "liq", "fdv", "vol", "acheteurs", "vendeurs", "h1", "h24"]
METHODES = {                                              # nom : (description, filtre, note à maximiser)
    "Survivant": ("vivant depuis plus de 30 jours", lambda x: x["age"] >= 30, lambda x: x["liq"] / x["fdv"]),
    "Foule": ("le plus d'acheteurs différents pour sa taille", lambda x: x["acheteurs"] >= 100, lambda x: x["acheteurs"] / x["fdv"] ** .5),
    "Réserve solide": ("grosse réserve par rapport à sa valeur", lambda x: x["vol"] >= 5000, lambda x: x["liq"] / x["fdv"]),
    "Oublié": ("effondré mais encore échangé", lambda x: x["h24"] <= -.2 and x["acheteurs"] >= 50, lambda x: x["vol"] / x["liq"]),
    "Départ de feu": ("hausse du jour portée par des acheteurs", lambda x: .3 <= x["h24"] <= 3 and x["acheteurs"] > 1.1 * x["vendeurs"], lambda x: x["acheteurs"]),
    "Minuscule": ("la plus petite valeur possible", lambda x: x["liq"] >= 15000, lambda x: -x["fdv"]),
    "Hasard": ("tiré au sort (témoin)", lambda x: True, None),
}
PAR_JOUR, SUIVIS = 60, 5                                   # inscrits par jour ; paquets de 30 prix relus à chaque passage


def lire(reseau, chemin):
    api, M.API = M.API, f"https://api.geckoterminal.com/api/v2/networks/{reseau}/"
    try:
        return M.lire(chemin)
    finally:
        M.API = api


def traits(x, t):
    a = x["attributes"]; n = lambda v: float(v or 0)
    ne = D.datetime.fromisoformat(a["pool_created_at"].replace("Z", "+00:00")).timestamp()
    h = (a.get("transactions") or {}).get("h24") or {}; c = a.get("price_change_percentage") or {}
    return dict(a=a["address"], nom=(a.get("name") or "?")[:30], jeton=x["relationships"]["base_token"]["data"]["id"], prix=n(a.get("base_token_price_usd")),
                age=round((t - ne) / 86400, 2), liq=n(a.get("reserve_in_usd")), fdv=n(a.get("fdv_usd")), vol=n((a.get("volume_usd") or {}).get("h24")),
                acheteurs=int(n(h.get("buyers"))), vendeurs=int(n(h.get("sellers"))), h1=n(c.get("h1")) / 100, h24=n(c.get("h24")) / 100)


def admissible(x):
    s, _, face = x["nom"].upper().partition(" / ")         # face à SOL, ETH ou BNB : écarte les actions copiées et les dollars numériques
    s = s.strip()
    return (face.split(" ")[0] in ("SOL", "WETH", "ETH", "WBNB", "BNB") and s not in EXCLUS and "USD" not in s and x["prix"] > 0 and 2 <= x["age"] <= 400 and 3e4 <= x["fdv"] <= 5e6
            and x["liq"] >= 1e4 and x["liq"] <= .6 * x["fdv"] and x["vol"] >= 1000)


def valeur(k, prix, liq):
    """Ce qu'on toucherait vraiment en vendant tout le ticket maintenant : rien si la réserve a disparu."""
    if liq < 1000 or prix <= 0:
        return 0.
    v = k["parts"] * prix
    return max(v / (1 + v / (liq / 2)) * (1 - TAXE), 0.)


def inscrire(e, t, lire=lire):
    vus, neufs = {k["jeton"] for k in e["jetons"]}, {}
    for r in RESEAUX:
        for c in ["trending_pools?page=1", "trending_pools?page=2", "trending_pools?page=3"] + [f"pools?page={p}&sort=h24_tx_count_desc" for p in range(1, 9)]:
            for x in (lire(r, c) or {}).get("data", []):
                try:
                    q = traits(x, t)
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue
                if admissible(q) and q["jeton"] not in vus:
                    neufs.setdefault(q["jeton"], dict(q, r=r))
    L = list(neufs.values()); rng = np.random.default_rng(t // 86400); choix = {}
    for n, (_, f, note) in METHODES.items():
        ok = [x for x in L if f(x)]
        if ok:
            choix.setdefault((ok[int(rng.integers(len(ok)))] if note is None else max(ok, key=note))["jeton"], []).append(n)
    reste = [L[i] for i in rng.permutation(len(L)) if L[i]["jeton"] not in choix][:max(0, PAR_JOUR - len(choix))]
    for x in [neufs[j] for j in choix] + reste:
        g = PRIORITE[x["r"]]
        x.update(t=t, vu=t, par=choix.get(x["jeton"], []), prix0=x["prix"], parts=(1 - TAXE) / (1 + 1 / (x["liq"] / 2)) / x["prix"], frais=g, x=1., haut=1., encaisse=0., reste=1., liq1=x["liq"], mort=0)
        e["jetons"].append(x)
    e["jour"] = t // 86400
    print("fusées : candidats", len(L), "inscrits", len(choix) + len(reste), "tickets", {n: neufs[j]["nom"] for j, m in choix.items() for n in m})


def suivre(e, t, lire=lire):
    """Relit d'abord les prix les plus anciens. Vente par paliers : la moitié à x10, la moitié du reste à x100, puis à x1000."""
    vivants = sorted([k for k in e["jetons"] if not k["mort"] and k["t"] < t], key=lambda k: k["vu"])[:30 * SUIVIS]
    for r in RESEAUX:
        G = [k for k in vivants if k["r"] == r]
        for i in range(0, len(G), 30):
            j = lire(r, "pools/multi/" + ",".join(k["a"] for k in G[i:i + 30]))
            if j is None:
                continue
            P = {x["attributes"]["address"]: x["attributes"] for x in j.get("data", [])}
            for k in G[i:i + 30]:
                a = P.get(k["a"]); k["vu"] = t
                if a is None:
                    k["absent"] = k.get("absent", 0) + 1
                    if k["absent"] >= 5:
                        k["mort"], k["x"], k["liq1"] = 1, 0., 0.
                    continue
                k["absent"], k["liq1"] = 0, float(a.get("reserve_in_usd") or 0)
                v = valeur(k, float(a.get("base_token_price_usd") or 0), k["liq1"]); k["x"] = round(v, 5)
                if v < .03:
                    k["bas"] = k.get("bas", 0) + 1
                    k["mort"] = int(k["bas"] >= 5)           # confirmé cinq fois avant de le déclarer mort
                    continue
                k["bas"] = 0; k["haut"] = max(k["haut"], k["x"])
                for p, seuil in enumerate((10, 100, 1000)):
                    if v >= seuil and k.get("palier", 0) <= p:
                        k["encaisse"] = round(k["encaisse"] + k["reste"] / 2 * v - k["frais"], 4); k["reste"] /= 2; k["palier"] = p + 1


def bilan(e, t):
    J = e["jetons"]
    gain = lambda k: k["encaisse"] + k["reste"] * k["x"] - (k["frais"] if k["reste"] * k["x"] > k["frais"] else k["reste"] * k["x"])
    lig = lambda n, d, L: dict(nom=n, desc=d, tickets=len(L), mise=round(sum(1 + k["frais"] for k in L), 2), valeur=round(sum(gain(k) for k in L), 2), morts=sum(k["mort"] for k in L),
                               x10=sum(k["haut"] >= 10 for k in L), x100=sum(k["haut"] >= 100 for k in L), x1000=sum(k["haut"] >= 1000 for k in L), record=round(max([k["haut"] for k in L], default=0), 1))
    top = sorted(J, key=lambda k: -k["haut"])[:15]
    return dict(t=t, depart=e["depart"], n=len(J), methodes=[lig(n, m[0], [k for k in J if n in k["par"]]) for n, m in METHODES.items()] + [lig("Tous les inscrits", "la population entière", J)],
                jour=[dict(nom=k["nom"], r=k["r"], par=k["par"], age=round(k["age"]), fdv=round(k["fdv"]), liq=round(k["liq"]), x=round(k["x"], 2)) for k in J if k["par"]][-14:][::-1],
                top=[dict(nom=k["nom"], r=k["r"], par=k["par"], haut=round(k["haut"], 2), x=round(k["x"], 2), age=round(k["age"]), fdv=round(k["fdv"]), t=k["t"]) for k in top if k["haut"] > 1.2])


if __name__ == "__main__":
    t = int(time.time())
    e = json.load(open(ETAT)) if os.path.exists(ETAT) else dict(depart=t, jour=0, jetons=[])
    suivre(e, t)
    if e["jour"] != t // 86400:
        inscrire(e, t)
    json.dump(e, open(ETAT, "w"), ensure_ascii=False, separators=(",", ":")); json.dump(bilan(e, t), open(DATA, "w"), ensure_ascii=False, separators=(",", ":"))
    print("fusées suivies", len(e["jetons"]), "mortes", sum(k["mort"] for k in e["jetons"]))
