"""Le vent : tendance de fond du marché, taux de la Fed, argent injecté. Trois votes, règles fixées d'avance.
Chaque donnée n'est utilisée qu'après sa date de publication (délai ajouté)."""
import io, time, urllib.request, datetime as D
import numpy as np, pandas as pd


def fred(code):
    for k in range(4):
        try:
            r = urllib.request.Request(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}", headers={"User-Agent": "arene-papier/1.0"})
            x = pd.read_csv(io.BytesIO(urllib.request.urlopen(r, timeout=60).read()), index_col=0, parse_dates=True, na_values=".").iloc[:, 0].dropna()
            return x.astype(float)
        except Exception as e:
            print("FRED", code, type(e).__name__, e); time.sleep(10 * (k + 1))
    return None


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


def liquidite():
    """Argent réellement disponible : bilan de la Fed, moins le compte du Trésor, moins l'argent garé à la Fed. Variation sur 13 semaines."""
    b, t, r = fred("WALCL"), fred("WTREGEN"), fred("RRPONTSYD")
    if b is None or t is None or r is None:
        return None
    r = r.reindex(r.index.union(b.index)).ffill().reindex(b.index).fillna(0) * 1000
    t = t.reindex(t.index.union(b.index)).ffill().reindex(b.index)
    return (b - t - r).diff(13).dropna()


def actuel(spy):
    taux, liq = fred("DFF"), liquidite()
    return None if taux is None or liq is None else votes(spy, taux, liq, 3)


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
