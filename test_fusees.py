"""Débusqueur : réserve vidée = zéro, paliers de vente exacts, perdants conservés."""
import fusees as F, json, datetime as D
T0 = 1_800_000_000; NOW = [T0]; prix = {}
def faux(r, c):
    if c.startswith("pools/multi"):
        return dict(data=[dict(attributes=dict(address=a, base_token_price_usd=str(prix[a][0]), reserve_in_usd=str(prix[a][1]))) for a in c.split("/")[-1].split(",") if a in prix])
    L = []
    for i in range(20):
        a = f"{r}{c}{i}".replace("/", "").replace(",", ""); prix[a] = [1e-6, 4e4]
        L.append(dict(attributes=dict(address=a, name=f"M{i} / SOL", pool_created_at=D.datetime.fromtimestamp(T0 - 86400 * (3 + 5 * i), D.timezone.utc).strftime("%FT%TZ"), base_token_price_usd="0.000001", reserve_in_usd="40000",
                 fdv_usd=str(2e5 + i * 1e4), transactions=dict(h24=dict(buyers=150 + i, sellers=100)), volume_usd=dict(h24="20000"), price_change_percentage=dict(h1="1", h24=str(-60 + 10 * i))), relationships=dict(base_token=dict(data=dict(id=a)))))
    return dict(data=L)
e = dict(depart=T0, jour=0, jetons=[]); F.inscrire(e, T0, faux); assert len(e["jetons"]) == F.PAR_JOUR
for n in F.METHODES: assert any(n in k["par"] for k in e["jetons"]), n
A, B, C = e["jetons"][:3]
prix[A["a"]] = [1e-2, 0.002]                    # prix x10 000 mais réserve vidée
prix[B["a"]] = [1.2e-5, 4e5]                    # vrai x12
for k in range(1, 7): F.suivre(e, T0 + 3600 * k, faux)
assert A["mort"] and A["haut"] == 1; assert 11 < B["haut"] < 12 and abs(B["reste"] - .5) < 1e-9 and 5 < B["encaisse"] < 6, B
prix[B["a"]] = [1e-9, 4e5]; F.suivre(e, T0 + 90000, faux); b = F.bilan(e, T0 + 90000); json.dumps(b, allow_nan=False)
assert b["methodes"][-1]["tickets"] == F.PAR_JOUR and b["methodes"][-1]["x10"] == 1; print(b["methodes"][0]); print("fusées ok")
