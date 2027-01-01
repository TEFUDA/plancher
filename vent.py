"""Le vent : tendance de fond du marché, taux de la Fed, argent injecté. Trois votes, règles fixées d'avance.
Chaque donnée n'est utilisée qu'après sa date de publication (délai ajouté)."""
import json, time, urllib.request
import numpy as np, pandas as pd


def dbnomics(code):
    """Données officielles de la Fed, par la base publique DBnomics."""
    for k in range(3):
        try:
            r = urllib.request.Request(f"https://api.db.nomics.world/v22/series/FED/{code}?observations=1", headers={"User-Agent": "arene-papier/1.0"})
            d = json.load(urllib.request.urlopen(r, timeout=40))["series"]["docs"][0]
            return pd.to_numeric(pd.Series(d["value"], index=pd.to_datetime(d["period_start_day"])), errors="coerce").dropna()
        except Exception as e:
            print("DBnomics", code, type(e).__name__, e, flush=True); time.sleep(5 * (k + 1))
    return None


def taux3mois():
    """Taux américain à 3 mois, qui suit de très près celui de la Fed. Quotidien depuis 1960."""
    import yfinance as yf
    x = yf.download("^IRX", start="1960-01-01", progress=False)["Close"]; x = x.iloc[:, 0] if getattr(x, "ndim", 1) > 1 else x
    x.index = pd.DatetimeIndex(x.index).tz_localize(None); x = x.dropna()
    return x if len(x) > 5000 else None


def sur(x, jours, delai):
    """Dernière valeur connue à chaque date, délai de publication compris."""
    x = x.copy(); x.index = x.index + pd.Timedelta(days=delai)
    return x.reindex(x.index.union(jours)).ffill().reindex(jours)


def votes(cours, taux, argent, delai_argent):
    """cours : clôtures du S&P 500. Renvoie le vent (+1 porteur, -1 contraire, 0 neutre) et le détail."""
    j = cours.index
    t = np.sign(cours / cours.rolling(200).mean() - 1).fillna(0)
    f = sur(taux.rolling(20).mean().dropna(), j, 2); df = f - f.shift(126); f_ = pd.Series(np.where(df > .1, -1, np.where(df < -.1, 1, 0)), j).where(df.notna(), 0)
    a = sur(argent, j, delai_argent); m = np.sign(a).fillna(0)
    s = t + f_ + m
    return pd.DataFrame(dict(tendance=t, taux=f_, argent=m, vent=np.sign(s)))


def actuel(spy):
    """Argent injecté : variation sur 13 semaines des réserves des banques à la Fed, c'est-à-dire ce qui reste vraiment disponible."""
    taux, res = taux3mois(), dbnomics("H41/RESH4R_N.WW")
    return None if taux is None or res is None or len(res) < 300 else votes(spy, taux, res.diff(13).dropna(), 9)


def bilan(r, f):
    """r : gains quotidiens ; f : taux sans risque quotidien."""
    c = (1 + r).cumprod(); ans = len(r) / 252
    return dict(fois=round(float(c.iloc[-1]), 1), an=round(float(c.iloc[-1] ** (1 / ans) - 1), 4), chute=round(float((1 - c / c.cummax()).max()), 4), sharpe=round(float((r - f).mean() / r.std() * 252 ** .5), 2))


def siecle(cours, taux, m2):
    """L'indice américain depuis 1960 : rester investi, ou suivre le vent, avec ou sans levier. Dividendes estimés à 2,5 % par an."""
    croissance = (m2 / m2.shift(12) - 1); argent = (croissance - croissance.shift(6)).dropna()
    V = votes(cours, taux, argent, 60); V = V[V.index >= "1961-01-01"]; c = cours.reindex(V.index)
    g = (c.pct_change() + .025 / 252).shift(-2).dropna(); V = V.reindex(g.index)   # décision à la clôture t, gain de t+1 à t+2
    f = (sur(taux, g.index, 2) / 100 / 252).fillna(0)
    def jouer(p, L):
        p = p.astype(float); cout = p.diff().abs().fillna(p.iloc[0]) * L * .0005
        return p * (L * g - (L - 1) * (f + .01 / 252) - (.009 / 252 if L > 1 else 0)) + (1 - p) * f - cout
    un = pd.Series(1., g.index); vent, tend = (V.vent > 0), (V.tendance > 0)
    M = {"Garder l'indice": jouer(un, 1), "Suivre la tendance": jouer(tend, 1), "Suivre le vent": jouer(vent, 1), "Garder l'indice, levier 2": jouer(un, 2), "Tendance, levier 2": jouer(tend, 2), "Vent, levier 2": jouer(vent, 2), "Tendance, levier 3": jouer(tend, 3)}
    per = {"tout": ("1961", "2100"), "1961-1982": ("1961", "1982"), "1983-2004": ("1983", "2004"), "2005-2026": ("2005", "2100")}
    o = {n: {p: bilan(r[a:b], f[a:b]) for p, (a, b) in per.items()} for n, r in M.items()}
    for n in o:
        o[n]["investi"] = round(float((un if n.startswith("Garder") else tend if "endance" in n else vent).mean()), 3)
    return o
