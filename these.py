"""Thèse : existe-t-il une méthode de Sharpe 1 ou plus, accessible à un particulier ? PAPIER uniquement.

Six sources de gain décrites par la recherche AVANT ce test, règles reprises telles quelles, aucun réglage :
 1. Tendance crypto : Zarattini, Pagani, Barbon (mars 2025). Achat seul, 9 canaux de Donchian, les 20 cryptos les plus échangées, mortes comprises.
 2. Portage crypto : Schmeling, Schrimpf, Todorov (2023). Achat au comptant, vente du contrat perpétuel, on touche le « funding ».
 3. Tendance tous marchés : Moskowitz, Ooi, Pedersen (2012) ; Hurst et al. (2017). Élan 1, 3 et 12 mois, achat et vente.
 4. Élan entre fonds : les 5 meilleurs fonds sur 6 mois, s'ils montent. Mensuel.
 5. Tendance du S&P 500 : moyenne 200 jours.
 6. Achat des creux : RSI 2 jours sous 10 au-dessus de la moyenne 200, sur les grands indices.
"""
import io, json, os, sys, time, urllib.request, urllib.error, zipfile, datetime as D
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import monde as W, etapes as E

F = lambda n: os.path.join(os.path.dirname(os.path.abspath(__file__)), n)
CANAUX = (5, 10, 20, 30, 60, 90, 150, 250, 360)
PUBLI = "2025-04-01"                                      # premier mois après la publication de l'étude sur la tendance crypto
PERIODES = {"tout": (None, None), "2018-2021": ("2018", "2021"), "2022 à mars 2025": ("2022", "2025-03-31"), "depuis avril 2025": (PUBLI, None)}
STABLES = set("USDC BUSD TUSD USDP PAX USDS FDUSD DAI UST USTC SUSD EUR GBP AUD TRY BRL RUB BIDR IDRT BVND UAH NGN AEUR EURI XUSD USD1 BFUSD USDE PAXG XAUT WBTC WBETH BNSOL RLUSD U".split())


def http(u, brut=False):
    for k in range(5):
        try:
            r = urllib.request.urlopen(u, timeout=40).read(); return r if brut else json.loads(r)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            time.sleep(4 * (k + 1))
        except Exception:
            time.sleep(3 * (k + 1))
    return None


def cryptos(debut="2017-08-01"):
    """Toutes les cryptos cotées un jour contre USDT sur Binance, y compris celles retirées depuis."""
    S = [s["baseAsset"] for s in http("https://data-api.binance.vision/api/v3/exchangeInfo?permissions=SPOT&showPermissionSets=false")["symbols"] if s["quoteAsset"] == "USDT"]
    S = [s for s in S if s not in STABLES and not (len(s) > 4 and s.endswith(("UP", "DOWN", "BULL", "BEAR"))) and s.isascii()]
    fin = pd.Timestamp(D.datetime.now(D.timezone.utc).date())

    def un(s):
        L, d = [], int(pd.Timestamp(debut).timestamp() * 1000)
        while True:
            x = http(f"https://data-api.binance.vision/api/v3/klines?symbol={s}USDT&interval=1d&limit=1000&startTime={d}")
            if not x:
                break
            L += x; d = x[-1][0] + 86400000
            if len(x) < 1000:
                break
        if len(L) < 30:
            return s, None
        a = np.array([[float(k[1]), float(k[4]), float(k[7])] for k in L]); return s, pd.DataFrame(a, index=pd.to_datetime([k[0] for k in L], unit="ms"), columns=["O", "C", "V"])
    with ThreadPoolExecutor(8) as ex:
        R = {s: x for s, x in ex.map(un, S) if x is not None}
    f = lambda c: pd.DataFrame({s: x[c] for s, x in R.items()}).sort_index().loc[: fin - pd.Timedelta(days=1)]
    return f("O"), f("C"), f("V")


def tendance_crypto(O, C, V, fois=1):
    """Décision à la clôture, ordre à l'ouverture suivante. 0,2 % par ordre, frais et glissement."""
    T, n = C.shape; c = C.to_numpy(); S = np.zeros((T, n))
    for L in CANAUX:
        haut, bas = C.rolling(L).max().to_numpy(), C.rolling(L).min().to_numpy(); milieu = (haut + bas) / 2
        pos, stop = np.zeros(n, bool), np.zeros(n)
        for t in range(T):
            ok = np.isfinite(haut[t]); entre = ok & ~pos & (c[t] >= haut[t])
            stop = np.where(entre, milieu[t], np.where(pos & ok, np.maximum(stop, milieu[t]), stop))
            sort = pos & (~np.isfinite(c[t]) | (c[t] <= stop)); pos = (pos | entre) & ~sort; S[t] += pos / len(CANAUX)
    vol = C.pct_change(fill_method=None).rolling(90, min_periods=60).std().to_numpy() * 365 ** .5
    liq = V.rolling(30, min_periods=30).median(); mois = liq.index.to_period("M"); rang = liq.groupby(mois).transform("first").rank(axis=1, ascending=False).to_numpy()
    w = np.where((rang <= 20) & np.isfinite(vol), S * np.minimum(.25 / np.maximum(vol, .05), 2) / 20, 0.)
    w = w / np.maximum(w.sum(1, keepdims=True), 1)        # jamais plus que le capital : pas d'emprunt
    return gains(O, C, w, .002 * fois)


def gains(O, C, w, cout, financement=0.):
    """w[t] décidé à la clôture t, appliqué de l'ouverture t+1 à l'ouverture t+2."""
    o = O.to_numpy(); r = np.full(o.shape, 0.); r[:-2] = o[2:] / o[1:-1] - 1
    mort = ~np.isfinite(r)
    r[mort] = 0; r = np.clip(r, -.95, 3)
    fini = np.zeros_like(r, bool); fini[:-2] = np.isfinite(o[1:-1]) & ~np.isfinite(o[2:]); r[fini] = -.5   # retirée de la cote en portefeuille : on perd la moitié
    v = np.nan_to_num(w); t = np.abs(np.diff(v, axis=0, prepend=v[:1] * 0)).sum(1)
    g = (v * r).sum(1) - t * cout - np.maximum(-v, 0).sum(1) * financement / 252
    return pd.Series(g[:-2], index=O.index[1:-1])


def portage():
    """Bitcoin et Ether : comptant acheté, perpétuel vendu, à parts égales. Entrée quand le funding des 7 derniers jours paie plus de 5 % par an."""
    base = "https://data.binance.vision/data/futures/um/monthly/"; fin = pd.Period(D.date.today(), "M"); R = {}

    def zip_(u):
        b = http(u, True)
        if b is None:
            return None
        z = zipfile.ZipFile(io.BytesIO(b)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False); return x[pd.to_numeric(x[0], errors="coerce").notna()].astype(float, errors="ignore")
    for s in ("BTCUSDT", "ETHUSDT"):
        M = [str(m) for m in pd.period_range("2020-01", fin, freq="M")]
        with ThreadPoolExecutor(6) as ex:
            fu = [x for x in ex.map(lambda m: zip_(f"{base}fundingRate/{s}/{s}-fundingRate-{m}.zip"), M) if x is not None]
            pe = [x for x in ex.map(lambda m: zip_(f"{base}klines/{s}/1d/{s}-1d-{m}.zip"), M) if x is not None]
        if len(fu) < 24 or len(pe) < 24:
            print("portage : données manquantes", s, len(fu), len(pe)); return None
        fu, pe = pd.concat(fu), pd.concat(pe); j = lambda x: pd.to_datetime(pd.to_numeric(x), unit="ms").dt.normalize()
        f = pd.to_numeric(fu[2]).groupby(j(fu[0]).to_numpy()).sum(); p = pd.Series(pd.to_numeric(pe[4]).to_numpy(), index=j(pe[0]).to_numpy())
        R[s] = (f, p)
    return R


def portage_gains(R, C, fois=1):
    if R is None:
        return None
    o = []
    for s, (f, p) in R.items():
        c = C[s[:3]].reindex(p.index); base = (c.pct_change() - p.pct_change()).clip(-.05, .05)
        dedans = (f.rolling(7).mean() * 365 > .05).shift(1, fill_value=False).reindex(p.index, fill_value=False).astype(float)
        g = dedans * (f.reindex(p.index).fillna(0) + base.fillna(0)) - dedans.diff().abs().fillna(0) * 2 * .0008 * fois
        o.append(g / 2)                                     # la moitié du capital au comptant, l'autre en garantie
    return pd.concat(o, axis=1).mean(axis=1).dropna()


def classiques(prix, fois=1):
    Z = ("Matières premières", "Devises", "Indices et obligations", "Pays exotiques"); L = [s for s in prix if W.MARCHES[s] in Z]
    j = pd.DatetimeIndex(prix["SPY"][0]); f = lambda k: pd.DataFrame({s: pd.Series(prix[s][k], index=pd.DatetimeIndex(prix[s][0])) for s in L}).reindex(j).ffill(limit=5)
    O, C = f(1), f(4); r = C.pct_change(fill_method=None); vol = r.rolling(60, min_periods=50).std() * 252 ** .5; cout = np.mean([W.frais(s)[0] for s in L]) * fois; o = {}
    sem = (j.dayofweek == 4); mois = np.r_[j.month[1:] != j.month[:-1], False]
    tenir = lambda w, quand: w.where(pd.Series(quand, index=j), np.nan, axis=0).ffill().fillna(0)
    s = sum(np.sign(C / C.shift(k) - 1) for k in (21, 63, 252)) / 3; w = (s * .10 / vol.clip(lower=.02)).fillna(0) / len(L); brut = (w.abs().sum(axis=1)).clip(lower=1e-9)
    cible = (w * 3).div((3 * brut).clip(lower=3) / 3, axis=0)   # diversifié sur ~130 marchés : on autorise jusqu'à 3 fois le capital
    o["Tendance tous marchés"] = gains(O, C, tenir(cible, sem).to_numpy(), cout, .02)
    F_ = [s for s in L if W.MARCHES[s] != "Devises"]; e = (C[F_] / C[F_].shift(126) - 1); rg = e.rank(axis=1, ascending=False); w = ((rg <= 5) & (e > 0)).astype(float) / 5
    o["Élan entre fonds"] = gains(O[F_], C[F_], tenir(w, mois).to_numpy(), cout)
    w = (C[["SPY"]] > C[["SPY"]].rolling(200).mean()).astype(float); o["Tendance du S&P 500"] = gains(O[["SPY"]], C[["SPY"]], w.to_numpy(), .0004 * fois)
    I = [s for s in ("SPY", "QQQ", "IWM", "DIA", "VGK", "EWJ", "EEM") if s in L]; d = C[I].diff(); a = d.clip(lower=0).ewm(alpha=.5).mean(); b = (-d.clip(upper=0)).ewm(alpha=.5).mean(); rsi = 100 * a / (a + b + 1e-12)
    bas, haut = ((rsi < 10) & (C[I] > C[I].rolling(200).mean())), rsi > 70; w = bas.astype(float).where(bas | haut, np.nan).ffill().fillna(0) / len(I)
    o["Achat des creux"] = gains(O[I], C[I], w.to_numpy(), .0004 * fois)
    return o


def sharpe(x, rf=.0):
    return float((x.mean() - rf) / (x.std() + 1e-12) * np.sqrt(len(x) / max((x.index[-1] - x.index[0]).days / 365.25, .1))) if len(x) > 40 else None


def mesure(x):
    o = {}
    for n, (a, b) in PERIODES.items():
        y = x.loc[a:b]
        if len(y) > 40:
            e = (1 + y).cumprod(); ans = max((y.index[-1] - y.index[0]).days / 365.25, .1)
            o[n] = dict(sharpe=round(sharpe(y), 2), an=round(float(e.iloc[-1] ** (1 / ans) - 1), 4), chute=round(float((1 - e / e.cummax()).max()), 4))
    return o


def combiner(D_):
    """Chaque source reçoit le même risque, d'après son agitation des 90 jours précédents. Vise 10 % d'agitation, sans jamais regarder devant."""
    X = pd.DataFrame(D_).sort_index(); X = X.loc["2018-01-01":]; v = X.rolling(90, min_periods=60).std().shift(1); ok = v.notna() & X.notna() & (v > 1e-6)
    w = (1 / v.clip(lower=1e-4)).where(ok, 0); Y = (X.fillna(0) * w).sum(axis=1) / ok.sum(axis=1).clip(lower=1)
    k = Y.rolling(90, min_periods=60).std().shift(1); z = (Y * .10 / 365 ** .5 / k).replace([np.inf, -np.inf], np.nan).dropna()
    return z


def chances(x, moitie, risque, ans, depart=100., n=4000, bloc=20):
    """Avenir simulé en rejouant des blocs de 20 jours tirés du passé. `moitie` : on ne garde que cette part du gain moyen, car les méthodes publiées s'usent."""
    y = x.to_numpy(); y = (y - y.mean() * (1 - moitie)) * risque / .10; r = np.random.default_rng(7); T = int(ans * 365 / bloc); cap = np.full(n, depart); ok = np.zeros(n, bool); bas = cap.copy(); haut = cap.copy(); pire = np.zeros(n)
    c = np.array([np.prod(np.maximum(1 + y[i:i + bloc] - .02 * max(risque / .10 - 1, 0) / 365, 0)) for i in range(len(y) - bloc)])
    for _ in range(T):
        cap = cap * c[r.integers(0, len(c), n)]; haut = np.maximum(haut, cap); pire = np.maximum(pire, 1 - cap / haut); ok |= cap >= 1e6
    return dict(chance=round(float(ok.mean()), 4), median=round(float(np.median(cap)), 0), chute=round(float(np.median(pire)), 3))


def tout(prix, fois=1, cache={}):
    if not cache:
        t = time.time(); cache["c"] = cryptos(); print("thèse : cryptos", cache["c"][1].shape, "dont éteintes", int(cache["c"][1].iloc[-1].isna().sum()), round(time.time() - t), "s", flush=True)
        cache["p"] = portage()
    O, C, V = cache["c"]; d = {"Tendance crypto": tendance_crypto(O, C, V, fois)}; p = portage_gains(cache["p"], C, fois)
    if p is not None:
        d["Portage crypto"] = p
    d.update(classiques(prix, fois)); return d


def passer(prix, examen=False):
    if not examen and not os.path.exists(F("these_etat.json")):
        return
    d = tout(prix); z = combiner(d)
    if examen:
        d2 = tout(prix, 2); z2 = combiner(d2); X = pd.DataFrame(d).loc["2018":]; ps = X.resample("W").sum().corr()
        e = dict(depart=str(D.datetime.now(D.timezone.utc).date()), sources={n: mesure(x.loc["2018":]) for n, x in d.items()}, doubles={n: mesure(x.loc["2018":]).get("tout") for n, x in d2.items()}, ensemble=mesure(z), ensemble_double=mesure(z2),
                 correlation=round(float(ps.where(~np.eye(len(ps), dtype=bool)).stack().mean()), 2), cryptos=int(tout.__defaults__[1]["c"][1].shape[1]), eteintes=int(tout.__defaults__[1]["c"][1].iloc[-1].isna().sum()), chances=[])
        for part, nom in ((1., "comme dans le passé"), (.5, "gain divisé par deux"), (.25, "gain divisé par quatre")):
            for risque in (.10, .30, .60):
                e["chances"].append(dict(hypothese=nom, risque=risque, **{f"{a}": chances(z, part, risque, a) for a in (10, 20, 30)}))
        json.dump(e, open(F("these_etat.json"), "w"), ensure_ascii=False, separators=(",", ":"))
        print("thèse : corrélation moyenne", e["correlation"])
        for n in d:
            print("thèse", n, e["sources"][n], "| frais doublés", e["doubles"][n])
        print("thèse ENSEMBLE", e["ensemble"], "| frais doublés", e["ensemble_double"])
        for c in e["chances"]:
            print("thèse", c)
    e = json.load(open(F("these_etat.json"))); dep = e["depart"]
    vif = {n: round(float(100 * (1 + x.loc[dep:]).prod()), 2) for n, x in {**d, "Ensemble": z}.items()}; h = 100 * (1 + z.loc[dep:]).cumprod()
    json.dump(dict(e, t=int(time.time()), direct=vif, hist=[[int(a.timestamp()), round(float(b), 2)] for a, b in h.items()]), open(F("these.json"), "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    print("thèse en direct", vif)


if __name__ == "__main__":
    P = W.telecharger()
    if len(P) < 300 or "SPY" not in P:
        sys.exit("source mondiale incomplète")
    passer(P, True)
