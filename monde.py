"""Arène mondiale, en PAPIER : actions, pays, devises, matières premières, obligations. Un robot = un marché x une technique.

Chaque technique combine un ou deux signaux (« et »), en achat, en vente ou dans les deux sens.
Décision à la clôture du jour t, exécution à l'ouverture du jour t+1, frais et financement compris, tout en dollars.
python3 monde.py repetition | python3 monde.py
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json, sys, time, warnings, datetime as D
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ici = os.path.dirname(os.path.abspath(__file__))
F = lambda n: os.path.join(ici, n)

# zone : (frais par ordre, financement annuel achat, financement annuel vente, marchés)
ZONES = {
"Matières premières": (.0006, .0, .02, "GLD SLV PPLT PALL CPER USO BNO UNG CORN WEAT SOYB CANE DBA DBB DBC DBE UGA URA LIT GDX SLX WOOD MOO XME COPX REMX"),
"Devises": (.0002, .015, .015, "EURUSD=X GBPUSD=X USDJPY=X USDCHF=X AUDUSD=X NZDUSD=X USDCAD=X EURGBP=X EURJPY=X EURCHF=X GBPJPY=X AUDJPY=X EURAUD=X EURCAD=X EURNZD=X GBPAUD=X GBPCAD=X GBPCHF=X AUDCAD=X AUDNZD=X CADJPY=X CHFJPY=X NZDJPY=X EURSEK=X EURNOK=X USDSEK=X USDNOK=X USDDKK=X USDSGD=X USDCNY=X"),
"Devises exotiques": (.0010, .0, .0, "USDMXN=X USDZAR=X USDBRL=X USDINR=X USDPLN=X USDHUF=X USDCZK=X USDTHB=X USDIDR=X USDPHP=X USDKRW=X USDTWD=X USDCLP=X USDCOP=X USDILS=X USDTRY=X EURPLN=X EURHUF=X EURCZK=X EURTRY=X USDMYR=X USDKES=X USDPEN=X"),
"Indices et obligations": (.0004, .0, .02, "SPY QQQ DIA IWM MDY VTI XLF XLK XLE XLV XLI XLP XLY XLU XLB XLRE XBI SMH KRE ITB VNQ TLT IEF SHY LQD HYG EMB TIP BNDX MUB VGK FEZ EWG EWQ EWU EWI EWP EWL EWN EWD EWK EWO EWJ EWA EWC EWH EWS"),
"Pays exotiques": (.0010, .0, .04, "EEM EWZ EWW EZA TUR INDA EPI EIDO THD EPHE EWM VNM EWT EWY FXI MCHI ASHR KSA UAE QAT EPOL GREK ARGT ECH EPU COLO EIS NGE EGPT AFK FM ILF KWT PAK ENZL EDEN EFNL NORW"),
"Grandes sociétés US": (.0005, .0, .02, "AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO JPM LLY V UNH XOM MA COST WMT HD PG NFLX JNJ ABBV BAC CRM ORCL CVX MRK KO AMD PEP CSCO ACN LIN TMO MCD ADBE ABT IBM GE CAT WFC PM TXN QCOM INTU VZ DIS AMGN NOW ISRG NEE PFE RTX SPGI T LOW UBER HON GS UNP BKNG AXP PGR SYK MS BLK COP ETN VRTX BA C TJX LMT PLD ADP MDT REGN BSX MMC CB DE ADI SBUX MU PANW GILD AMT INTC BMY SO UPS MO KLAC LRCX DUK ICE CI ANET SHW NKE EQIX CME MCO ZTS CDNS SNPS CL WM TT FCX EOG MMM ITW GD TGT FDX EMR PYPL MAR USB F GM CVS SLB OXY DAL UAL CCL MRNA EBAY EA"),
"Sociétés moyennes US": (.0012, .0, .04, "CROX DECK WSM TOL PHM RH ETSY DKS BBY KSS M GPS AEO ANF URBN BOOT CAKE DRI TXRH WEN PZZA WING CHDN BYD PENN MGM WYNN CZR HAS MAT POOL WHR LEG TPR RL PVH COLM SKX FL ULTA ELF CLX SAM TAP CPB HRL SJM FLO LANC THS SFM CASY BJ MUR APA DVN MRO HP RIG SM MTDR CLF X AA STLD RS CMC ATI OLN CC HUN AXTA RPM SEE BERY SON GEF TKR LECO GGG NDSN AOS WSO TTC AGCO OSK R JBHT SAIA KNX ALK JBLU HA AAL LYFT GRUB YELP ZG DBX BOX PTC FFIV NTAP JNPR CIEN LITE COHR ENPH SEDG FSLR RUN PLUG ON WOLF MPWR SWKS QRVO"),
"Petites sociétés US": (.0035, .0, .08, "GPRO FIZZ PLAB AXTI SMTC UCTT ICHR COHU FORM VECO NVTS AMSC BLDP FCEL CLNE GEVO REI TALO WTI AMPY EGY VTLE NOG CRK BTU AMR HCC METC ARCH SXC UEC UUUU DNN CDE HL EXK SVM GATO USAS SILV FSM AG PAAS GSAT IRDM VSAT INSG CLFD AAOI INFN EXTR HLIT DGII CMBM NTGR KOSS IRBT SONO HEAR VUZI KOPN MVIS LPTH EMKR OPK NVAX INO OCGN SRNE VXRT GERI ZIOP IOVA EDIT NTLA CRSP BEAM SRPT AMRN CPRX HRTX MNKD DVAX ARWR IONS EXEL HALO LGND TGTX SAGE ACAD PTCT CLOV SENS GME AMC BB NOK EXPR KODK WKHS GOGO SPCE NKLA FUBO SKLZ CURI PRPL GRPN QUOT CARS EVRI AGS CNTY BLMN DENN RRGB JACK BJRI NATH ARKO SPWH BGFV CATO GCO ZUMZ TLYS SCVL HZO MCFT MBUU ONEW FOXF HBAN VLY FNB"),
"Europe": (.0010, .0, .03, "MC.PA OR.PA TTE.PA SAN.PA AIR.PA SU.PA AI.PA BNP.PA CS.PA RMS.PA KER.PA SAF.PA DG.PA EL.PA BN.PA RI.PA ACA.PA GLE.PA ORA.PA VIE.PA ENGI.PA CAP.PA RNO.PA STLAP.PA ML.PA LR.PA PUB.PA HO.PA SGO.PA STMPA.PA CA.PA VIV.PA AC.PA AF.PA UBI.PA FRVIA.PA FR.PA OPM.PA PVL.PA TRI.PA SOI.PA NEX.PA RCO.PA BIC.PA BB.PA DBV.PA GNFT.PA NANO.PA SAP.DE SIE.DE ALV.DE DTE.DE MBG.DE BMW.DE VOW3.DE BAS.DE BAYN.DE ADS.DE IFX.DE MUV2.DE DBK.DE CBK.DE RWE.DE EOAN.DE HEN3.DE LHA.DE CON.DE ZAL.DE PUM.DE TKA.DE EVT.DE SZG.DE HSBA.L AZN.L SHEL.L BP.L ULVR.L RIO.L GSK.L DGE.L BATS.L GLEN.L AAL.L LLOY.L BARC.L VOD.L TSCO.L RR.L BA.L NG.L IAG.L EZJ.L JD.L OCDO.L BOO.L ASC.L NESN.SW ROG.SW NOVN.SW UBSG.SW ZURN.SW ABBN.SW ASML.AS INGA.AS PHIA.AS AD.AS HEIA.AS ADYEN.AS MT.AS ENEL.MI ENI.MI ISP.MI UCG.MI RACE.MI STLAM.MI TIT.MI SAN.MC BBVA.MC ITX.MC IBE.MC TEF.MC REP.MC VOLV-B.ST ERIC-B.ST HM-B.ST SAND.ST NOVO-B.CO MAERSK-B.CO VWS.CO EQNR.OL MOWI.OL NHY.OL NOKIA.HE UPM.HE NESTE.HE ABI.BR KBC.BR SOLB.BR EDP.LS GALP.LS PKO.WA PKN.WA CDR.WA KGH.WA CEZ.PR OTP.BD MOL.BD OPAP.AT ETE.AT EBS.VI OMV.VI"),
"Asie et Océanie": (.0012, .0, .04, "7203.T 6758.T 9984.T 8306.T 6861.T 9432.T 7974.T 8035.T 6501.T 7267.T 9983.T 4063.T 6902.T 7751.T 6752.T 7201.T 5401.T 8058.T 9101.T 0700.HK 9988.HK 0005.HK 1299.HK 0941.HK 0388.HK 2318.HK 3690.HK 1211.HK 0883.HK 0857.HK 0386.HK 2020.HK 0027.HK 600519.SS 601318.SS 600036.SS 601899.SS 000858.SZ 000333.SZ 002594.SZ 005930.KS 000660.KS 005380.KS 035420.KS 051910.KS 006400.KS 068270.KS 2330.TW 2317.TW 2454.TW 2303.TW 2603.TW 2882.TW BHP.AX CBA.AX CSL.AX NAB.AX WBC.AX FMG.AX RIO.AX WES.AX WOW.AX PLS.AX QAN.AX D05.SI O39.SI U11.SI C6L.SI AIR.NZ FPH.NZ"),
"Actions exotiques": (.0025, .0, .10, "PETR4.SA VALE3.SA ITUB4.SA BBDC4.SA ABEV3.SA BBAS3.SA MGLU3.SA WEGE3.SA GGBR4.SA CSNA3.SA USIM5.SA RENT3.SA WALMEX.MX FEMSAUBD.MX CEMEXCPO.MX GFNORTEO.MX BIMBOA.MX ALFAA.MX SQM-B.SN FALABELLA.SN COPEC.SN RELIANCE.NS TCS.NS HDFCBANK.NS INFY.NS ICICIBANK.NS SBIN.NS ITC.NS TATASTEEL.NS TATAPOWER.NS ADANIENT.NS YESBANK.NS SUZLON.NS IDEA.NS NPN.JO SOL.JO MTN.JO SBK.JO FSR.JO AGL.JO IMP.JO SSW.JO GFI.JO HAR.JO THYAO.IS GARAN.IS AKBNK.IS EREGL.IS TUPRS.IS KCHOL.IS SISE.IS ASELS.IS PGSUS.IS BBCA.JK BBRI.JK TLKM.JK ASII.JK ANTM.JK GOTO.JK 1155.KL 1295.KL 5347.KL 7113.KL PTT.BK AOT.BK CPALL.BK KBANK.BK DELTA.BK BDO.PS SM.PS ALI.PS JFC.PS TEL.PS COMI.CA HRHO.CA SWDY.CA TMGH.CA 1120.SR 2222.SR 2010.SR 7010.SR 1180.SR TEVA.TA LUMI.TA POLI.TA NICE.TA GGAL.BA YPFD.BA PAMP.BA QNBK.QA IQCD.QA"),
"Cryptos": (.0010, .0, .11, "BTC-USD ETH-USD BNB-USD XRP-USD ADA-USD DOGE-USD LTC-USD LINK-USD BCH-USD XLM-USD TRX-USD ETC-USD XMR-USD DASH-USD ZEC-USD"),
}
# écart de taux payé par an quand on garde des dollars ou des euros contre une monnaie à taux élevé (ordre de grandeur, jamais encaissé dans l'autre sens)
PORTAGE = dict(MXN=.08, ZAR=.07, BRL=.10, INR=.05, PLN=.05, HUF=.07, CZK=.04, THB=.02, IDR=.05, PHP=.05, KRW=.03, TWD=.02, CLP=.06, COP=.09, ILS=.03, TRY=.40, MYR=.03, KES=.11, PEN=.05)
MONNAIE = dict(PA="EUR", DE="EUR", AS="EUR", MI="EUR", MC="EUR", HE="EUR", BR="EUR", LS="EUR", AT="EUR", VI="EUR", L="GBP", SW="CHF", ST="SEK", CO="DKK", OL="NOK", WA="PLN", PR="CZK", BD="HUF",
               T="JPY", HK="HKD", SS="CNY", SZ="CNY", KS="KRW", TW="TWD", AX="AUD", SI="SGD", NZ="NZD", SA="BRL", MX="MXN", SN="CLP", NS="INR", JO="ZAR", IS="TRY", JK="IDR", KL="MYR", BK="THB",
               PS="PHP", CA="EGP", SR="SAR", TA="ILS", BA="ARS", QA="QAR")
MARCHES = {s: z for z, v in ZONES.items() for s in v[3].split()}
NZ, NOMZ = len(ZONES), list(ZONES)
PASSE, MODES = 756, ["achat et vente", "achat seul", "vente seule"]
EQUIPES = ["Monde régulier", "Monde fou", "Monde témoin"]


def telecharger():
    import yfinance as yf
    fx = [f"{m}=X" for m in sorted(set(MONNAIE.values()))]
    L, out = list(MARCHES) + fx, {}
    for k in range(0, len(L), 100):
        for essai in range(3):
            try:
                d = yf.download(L[k:k + 100], period="12y", auto_adjust=True, progress=False, group_by="ticker", threads=4)
                break
            except Exception as e:
                print("reprise", e); time.sleep(20)
        else:
            continue
        for s in L[k:k + 100]:
            if s in d.columns.get_level_values(0):
                x = d[s][["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Open", "High", "Low", "Close"])
                x.index = pd.DatetimeIndex(x.index).tz_localize(None).normalize()
                x = x[~x.index.duplicated()]
                out[s] = x[x.index <= pd.Timestamp(D.datetime.now(D.timezone.utc).date())]
        time.sleep(2)
    manque = [s for s in L if s not in out or len(out[s]) < 900]       # ratés passagers : deuxième essai, un par un
    if manque:
        try:
            d = yf.download(manque, period="12y", auto_adjust=True, progress=False, group_by="ticker", threads=False)
            for s in manque:
                if s in d.columns.get_level_values(0):
                    x = d[s][["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Open", "High", "Low", "Close"])
                    x.index = pd.DatetimeIndex(x.index).tz_localize(None).normalize()
                    out[s] = x[~x.index.duplicated() & (x.index <= pd.Timestamp(D.datetime.now(D.timezone.utc).date()))]
        except Exception as e:
            print("deuxième essai raté", e)
    prix = {}
    for s in MARCHES:
        x = out.get(s)
        if x is None or len(x) < 900 or (pd.Timestamp.now() - x.index[-1]).days > 12:
            continue
        x = x[(x[["Open", "High", "Low", "Close"]] > 0).all(axis=1)]
        m = x.Close.rolling(11, center=True, min_periods=3).median()          # points aberrants de la source
        x = x[(x.Close / m).between(.34, 3) & (x.Open / m).between(.34, 3)]
        suf = s.rsplit(".", 1)[-1] if "." in s else None
        taux = out.get(f"{MONNAIE.get(suf)}=X") if suf else None               # tout est ramené en dollars
        if suf and (taux is None or not len(taux)):
            continue
        f = (1 / taux.Close.reindex(x.index.union(taux.index)).ffill().reindex(x.index)).to_numpy() if suf else np.ones(len(x))
        ok = np.isfinite(f)
        x, f = x[ok], f[ok]
        if len(x) >= 900:
            prix[s] = (x.index.to_numpy("datetime64[D]"), *[x[c].to_numpy(float) * f for c in ("Open", "High", "Low", "Close")], np.nan_to_num(x.Volume.to_numpy(float)))
    return prix


# ---------------------------------------------------------------- signaux
def signaux(O, Hi, B, C, V, dates):
    """Renvoie les noms, et deux matrices 0/1 : A[t, i] = le signal i veut acheter, K[t, i] = il veut vendre."""
    S = pd.Series; c, h, b, v = S(C), S(Hi), S(B), S(V)
    n, a, k = [], [], []

    def sens(nom, x):                                       # signal directionnel : signe de x
        x = np.nan_to_num(np.asarray(x, float)); n.append(nom); a.append(x > 0); k.append(x < 0)

    def filtre(nom, x):                                     # simple permission, dans les deux sens
        x = np.asarray(x, bool); n.append(nom); a.append(x); k.append(x)
    r = c.pct_change()
    U = np.ones(len(C)); sens("toujours", U)
    for f, s in ((5, 20), (10, 50), (20, 50), (20, 100), (50, 100), (50, 200), (100, 200)):
        sens(f"moyennes {f}/{s}", (c.rolling(f).mean() / c.rolling(s).mean() - 1))
    for f, s in ((3, 10), (8, 21), (12, 26), (20, 60)):
        sens(f"moyennes exp. {f}/{s}", (c.ewm(span=f).mean() / c.ewm(span=s).mean() - 1).where(c.expanding().count() > 3 * s))
    for L in (10, 20, 50, 100, 200):
        sens(f"prix/moyenne {L}", c / c.rolling(L).mean() - 1)
    for L in (5, 10, 21, 42, 63, 126, 252):
        sens(f"élan {L} j", c.pct_change(L))
    sens("élan 12 mois sauf le dernier", c.shift(21) / c.shift(252) - 1)
    for L in (10, 20, 55, 100, 250):
        x = np.where(C > h.rolling(L).max().shift(1), 1., np.where(C < b.rolling(L).min().shift(1), -1., np.nan))
        sens(f"cassure {L} j", S(x).ffill())
    d = c.diff()
    for L in (2, 5, 14, 28):
        g, p = d.clip(lower=0).ewm(alpha=1 / L).mean(), (-d.clip(upper=0)).ewm(alpha=1 / L).mean()
        rsi = 100 * g / (g + p + 1e-12)
        for u in ((10, 25) if L < 10 else (20, 30, 40)):
            sens(f"RSI {L} extrême {u}", (rsi < u) * 1. - (rsi > 100 - u) * 1.)
        sens(f"RSI {L} tendance", rsi - 50)
    for L in (10, 20, 50):
        z = (c - c.rolling(L).mean()) / (c.rolling(L).std() + 1e-12)
        for u in (1, 2):
            sens(f"Bollinger {L} retour {u}", (z < -u) * 1. - (z > u) * 1.)
            sens(f"Bollinger {L} cassure {u}", (z > u) * 1. - (z < -u) * 1.)
    for L in (5, 14, 30):
        st = (c - b.rolling(L).min()) / (h.rolling(L).max() - b.rolling(L).min() + 1e-12)
        sens(f"stochastique {L}", (st < .2) * 1. - (st > .8) * 1.)
    for f, s, g in ((12, 26, 9), (5, 35, 5), (24, 52, 18)):
        m = c.ewm(span=f).mean() - c.ewm(span=s).mean()
        sens(f"MACD {f}/{s}", (m - m.ewm(span=g).mean()).where(c.expanding().count() > 3 * s))
    vj = r.rolling(20).std()
    for L in (1, 2, 3, 5):
        q = c.pct_change(L) / (vj.shift(1) * L ** .5 + 1e-9)
        for u in (0, 1.5):
            sens(f"rebond {L} j" + (" fort" if u else ""), (q < -u) * 1. - (q > u) * 1.)
    sens("bougie du jour", C - O); sens("clôture dans la bougie", (C - B) / (Hi - B + 1e-12) - .5)
    for L in (10, 60):
        w = r.rolling(L).std(); m = w.rolling(252).median()
        filtre(f"marché calme {L}", w < m); filtre(f"marché agité {L}", w > m)
    for L in (5, 20):
        w = v.rolling(L).mean(); m = v.rolling(120).mean()
        filtre(f"volume fort {L}", w > 1.2 * m); filtre(f"volume faible {L}", w < .8 * m)
    for L in (10, 40):
        e = (c.diff(L).abs() / (c.diff().abs().rolling(L).sum() + 1e-12))
        filtre(f"mouvement net {L}", e > .4); filtre(f"mouvement haché {L}", e < .15)
    filtre("près du plus haut 1 an", c > .95 * h.rolling(252).max()); filtre("loin du plus haut 1 an", c < .75 * h.rolling(252).max())
    m200 = c.rolling(200).mean(); filtre("au-dessus moyenne 200", c > m200); filtre("sous moyenne 200", c < m200)
    j = pd.DatetimeIndex(dates)
    for q, nom in enumerate(("lundi", "mardi", "mercredi", "jeudi", "vendredi")):
        filtre(f"décidé le {nom}", j.dayofweek == q)
    filtre("tournant du mois", (j.day >= 27) | (j.day <= 3)); filtre("novembre à avril", (j.month >= 11) | (j.month <= 4)); filtre("mai à octobre", (j.month >= 5) & (j.month <= 10))
    A, K = np.array(a, np.float32).T.copy(order="C"), np.array(k, np.float32).T.copy(order="C")
    A[:252], K[:252] = 0, 0
    return n, A, K


def rendements(O, C):
    """r[t] : gain d'une position décidée à la clôture t, prise à l'ouverture t+1, jusqu'à l'ouverture t+2."""
    r = np.zeros(len(O))
    r[:-2] = O[2:] / O[1:-1] - 1
    r[-2] = C[-1] / O[-1] - 1
    return np.clip(r, -.5, .5).astype(np.float32)


def matrices(A, K, r, cout, fa, fv):
    """Pour toutes les paires de signaux d'un coup : somme des gains nets et des carrés, dans les 3 modes."""
    out = []
    for M, s, f in ((A, 1, fa), (K, -1, fv)):
        n, x = M.T @ M, M * r[:, None]
        g, q = s * (x.T @ M), (x * r[:, None]).T @ M
        W = M[1:] * M[:-1]
        tour = 2 * (n - W.T @ W)
        out.append((g - cout * tour - f / 252 * n, q, tour))
    (g1, q1, t1), (g2, q2, t2) = out
    return np.stack([g1 + g2, g1, g2]), np.stack([q1 + q2, q1, q2]), np.stack([t1 + t2, t1, t2])


def serie(A, K, r, i, j, m, d, f, cout, fa, fv):
    """Gains nets jour par jour d'un robot entre d et f ; l'entrée et la sortie finale sont payées."""
    a, k = A[d:f, i] * A[d:f, j], K[d:f, i] * K[d:f, j]
    p = (a if m < 2 else 0) - (k if m != 1 else 0) * np.ones(f - d)
    t = np.abs(np.diff(np.r_[0, p]))
    if f - d:
        t[-1] += abs(p[-1])
    return p * r[d:f] - cout * t - np.maximum(p, 0) * fa / 252 - np.maximum(-p, 0) * fv / 252


def frais(s):
    z = MARCHES[s]; cout, fa, fv, _ = ZONES[z]
    if z == "Devises exotiques":
        fa, fv = PORTAGE.get(s[3:6], .05) + .01, .01
    return cout, fa, fv


def notes(A, K, r, d, f, ct):
    g, q, t = matrices(A[d:f], K[d:f], r[d:f], *ct)
    n = f - d; m = g / n
    t_ = m / np.sqrt(np.maximum(q / n - m * m, 1e-10)) * n ** .5
    haut = np.triu(np.ones(g.shape[1:], bool))
    ok = haut & (t >= 20)                                   # au moins dix allers-retours, sinon c'est juste « acheter et garder »
    return g, np.where(ok, t_, -np.inf), np.where(ok, m, -np.inf)


def choix(s, note, gain, rng):
    """Les candidats d'un marché : le plus régulier, le plus gros gain, et un tirage au sort."""
    ok = np.flatnonzero(np.isfinite(note).ravel())
    if not len(ok):
        return None
    f = lambda x: tuple(int(v) for v in np.unravel_index(x, note.shape))
    return [(float(note.ravel()[u]), float(gain.ravel()[u]), f(u)) for u in (int(note.argmax()), int(gain.argmax()), int(rng.choice(ok)))]


def etudier(a):
    """Un marché, toute son histoire : chaque mois, on choisit sur les 3 ans passés puis on regarde le mois suivant."""
    s, (dt, O, Hi, B, C, V), mois = a
    noms, A, K = signaux(O, Hi, B, C, V, dt)
    r, ct, rng = rendements(O, C), frais(s), np.random.default_rng(sum(map(ord, s)))
    S = A.shape[1]
    tech, nb, cand, pop = np.zeros((2, 3, S, S)), np.zeros(2), {}, []
    haut = np.triu(np.ones((S, S), bool))
    for q in range(len(mois) - 1):
        i, f = np.searchsorted(dt, [mois[q], mois[q + 1]])  # premier jour du mois
        i, f = i - 1, min(f - 1, len(dt) - 1)               # dernière clôture connue avant le mois
        if i - 2 - PASSE < 252 or f <= i:
            continue
        g, note, gain = notes(A, K, r, i - 1 - PASSE, i - 1, ct)
        c = choix(s, note, gain, rng)
        if c is None:
            continue
        cand[q] = [(x[0], x[1], x[2], dt[i + 1:f + 1], serie(A, K, r, *x[2][1:], x[2][0], i, f, *ct)) for x in c] + [(0, 0, None, dt[i + 1:f + 1], r[i:f])]
        g2, _, _ = matrices(A[i:f], K[i:f], r[i:f], *ct)
        moitie = 0 if mois[q] < np.datetime64("2023-01-01") else 1
        tech[moitie] += g2; nb[moitie] += 1
        v = np.isfinite(note)
        lim = np.partition(note[v], -max(1, v.sum() // 100))[-max(1, v.sum() // 100)]
        pop.append((q, float(g2[v].mean()), float(g2[v & (note >= lim)].mean()), float(r[i:f].sum())))
    return s, noms, tech.astype(np.float32), nb, cand, pop


def equipe(cands, levier=1.):
    """Moyenne quotidienne des robots choisis, à parts égales."""
    if not cands:
        return {}
    j = pd.concat([pd.Series(x[4], index=x[3]) for x in cands]).groupby(level=0).sum() / len(cands) * levier
    return j


def selection(L, q):
    """L = {marché: candidats}. Trois équipes mondiales, et une par zone."""
    pos = [(c[0], s) for s, c in L.items() if c[0][0] > 0]
    reg = sorted(pos, key=lambda x: -x[0][0])
    fou = sorted([(c[1], s) for s, c in L.items() if c[1][1] > 0], key=lambda x: -x[0][1])[:10]
    tem = [(c[2], s) for s, c in L.items()]
    rng = np.random.default_rng(q)
    tem = [tem[i] for i in rng.permutation(len(tem))[:50]]
    out = {"Monde régulier": reg[:50], "Monde fou": fou, "Monde témoin": tem}
    if all(len(c) > 3 for c in L.values()):                  # références, dans la répétition seulement
        out["Tout garder"], out["S&P 500 gardé"] = [(c[3], s) for s, c in L.items()], [(c[3], s) for s, c in L.items() if s == "SPY"]
    for z in NOMZ:
        out[z] = [x for x in reg if MARCHES[x[1]] == z][:10]
    return out


def composer(j):
    e = 100 * np.cumprod(np.maximum(1 + j.sort_index(), 0))
    return e


def nom_tech(noms, m, i, j):
    if noms[i] == "toujours":                                # « toujours acheter » et X = X en achat seul
        return "acheter et garder" if i == j else f"{noms[j]} ({MODES[1]})"
    n = noms[i] if i == j else f"{noms[i]} + {noms[j]}"
    return n + ("" if m == 0 else f" ({MODES[m]})")


def resume(e):
    r = e.pct_change().dropna()
    ans = max((e.index[-1] - e.index[0]) / np.timedelta64(365, "D"), .1)
    return dict(fin=round(float(e.iloc[-1]), 2), an=round(float((max(e.iloc[-1], .01) / 100) ** (1 / ans) - 1), 4), chute=round(float((1 - e / e.cummax()).max()), 3),
                sharpe=round(float(r.mean() / (r.std() + 1e-12) * 252 ** .5), 2))


def repetition(prix):
    t0 = time.time(); fin = np.datetime64(D.datetime.now(D.timezone.utc).date()) + 1
    mois = [np.datetime64(x, "D") for x in pd.date_range("2018-12-01", str(fin), freq="MS").strftime("%Y-%m-%d")] + [fin]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        res = list(ex.map(etudier, [(s, p, mois) for s, p in prix.items()], chunksize=4))
    noms = res[0][1]; S = len(noms); print("marchés", len(res), "signaux", S, "robots", len(res) * S * (S + 1) // 2 * 3, round(time.time() - t0), "s", flush=True)
    js = {}
    for q in range(len(mois) - 1):
        L = {s: c[q] for s, _, _, _, c, _ in res if q in c}
        for n, x in selection(L, q).items():
            if x:
                js.setdefault(n, []).append(equipe([a for a, _ in x], 5. if n == "Monde fou" else 1.))
    eq = {n: composer(pd.concat(v).groupby(level=0).sum()) for n, v in js.items()}
    P = pd.DataFrame([x for r in res for x in r[5]], columns=["q", "tous", "top", "garder"]).groupby("q").mean()
    # techniques : classées sur 2018-2022, vérifiées sur 2023-2026
    T, nb = sum(r[2].astype(float) for r in res), sum(r[3] for r in res)
    T = T / nb[:, None, None, None] * 12
    haut = np.broadcast_to(np.triu(np.ones((S, S), bool)), T[0].shape)
    ordre = [np.unravel_index(u, T[0].shape) for u in np.argsort(-np.where(haut, T[0], -9).ravel())[:2000]]
    tops = [dict(nom=nom_tech(noms, *map(int, u)), avant=round(float(T[0][u]), 4), apres=round(float(T[1][u]), 4)) for u in ordre]
    v0, v1 = T[0][haut], T[1][haut]
    gagn = np.minimum(T[0], T[1]); stables = [np.unravel_index(u, gagn.shape) for u in np.argsort(-np.where(haut, gagn, -9).ravel())[:200]]
    ref = T[:, 1, 0, 0]
    def uniques(L):
        vus = set(); return [x for x in L if not (x["nom"] in vus or vus.add(x["nom"]))][:15]
    o = dict(marches=len(res), signaux=S, techniques=int(haut.sum()), robots=int(len(res) * haut.sum()), debut="2018-12-01", equipes={n: resume(e) for n, e in eq.items()},
             courbes={n: [[int(d.astype("datetime64[s]").astype(int)), round(float(x), 2)] for d, x in zip(e.index.to_numpy("datetime64[D]")[::10], e.to_numpy()[::10])] for n, e in eq.items() if n in EQUIPES},
             population=dict(tous=round(float(P.tous.mean() * 12), 4), top=round(float(P.top.mean() * 12), 4), garder=round(float(P.garder.mean() * 12), 4)),
             techniques_avant=uniques(tops), techniques_stables=uniques([dict(nom=nom_tech(noms, *map(int, u)), avant=round(float(T[0][u]), 4), apres=round(float(T[1][u]), 4)) for u in stables]),
             toujours=[round(float(x), 4) for x in ref], correlation=round(float(np.corrcoef(v0, v1)[0, 1]), 3),
             bat_garder=round(float(((T[0][haut] > ref[0]) & (T[1][haut] > ref[1])).mean()), 5), zones={z: sum(MARCHES[r[0]] == z for r in res) for z in NOMZ})
    json.dump(o, open(F("monde_rep.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    for k in ("robots", "equipes", "population", "techniques_avant", "techniques_stables", "toujours", "correlation", "bat_garder", "zones"):
        print(k, o[k])


# ---------------------------------------------------------------- en direct
def direct_un(a):
    s, (dt, O, Hi, B, C, V), depart, picks, choisir = a
    noms, A, K = signaux(O, Hi, B, C, V, dt); r, ct = rendements(O, C), frais(s)
    o = dict(s=s, noms=noms)
    if choisir:
        i = len(dt) - 1
        _, note, gain = notes(A, K, r, i - 1 - PASSE, i - 1, ct)
        o["choix"] = choix(s, note, gain, np.random.default_rng(sum(map(ord, s + str(choisir)))))
    o["series"] = {}
    for mois, d, f, m, i, j in picks:                       # une équipe garde ses robots jusqu'au choix suivant
        x, y = np.searchsorted(dt, np.datetime64(d), "right") - 1, (np.searchsorted(dt, np.datetime64(f), "right") - 1 if f else len(dt) - 1)
        if y > x >= 0:
            o["series"][f"{mois}|{m}|{i}|{j}"] = (dt[x + 1:y + 1], serie(A, K, r, i, j, m, x, y, *ct))
    x = np.searchsorted(dt, np.datetime64(depart), "right") - 1
    if len(dt) - 1 > x >= 0:
        g, _, t = matrices(A[x:-1], K[x:-1], r[x:-1], *ct)
        h = np.triu(np.ones(g.shape[1:], bool)) & (t > 0) | (np.triu(np.ones(g.shape[1:], bool)) & (np.abs(g) > 0))
        v = g[h]; o["n"], o["gagnants"], o["somme"] = int(np.triu(np.ones(g.shape[1:])).sum() * 3), int((v > 0).sum()), float(v.sum())
        u = np.argsort(-np.where(h, g, -9).ravel())[:3]
        o["top"] = [(float(g.ravel()[k]), nom_tech(noms, *map(int, np.unravel_index(k, g.shape)))) for k in u]
    return o


def direct(prix):
    auj = str(D.datetime.now(D.timezone.utc).date())
    p = json.load(open(F("monde_equipes.json"))) if os.path.exists(F("monde_equipes.json")) else dict(depart=auj, choix=[])
    cle = auj[:7]
    choisir = auj if not p["choix"] or p["choix"][-1]["mois"] != cle and p["choix"][-1]["jour"] < auj else None
    par = {}
    for k, c in enumerate(p["choix"]):
        fin = p["choix"][k + 1]["jour"] if k + 1 < len(p["choix"]) else (auj if choisir else None)
        for L in c["equipes"].values():
            for s, m, i, j in L:
                par.setdefault(s, set()).add((k, c["jour"], fin, m, i, j))
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        res = {o["s"]: o for o in ex.map(direct_un, [(s, x, p["depart"], sorted(par.get(s, ()), key=str), choisir) for s, x in prix.items()], chunksize=4)}
    noms = next(iter(res.values()))["noms"]
    if choisir:
        sel = selection({s: o["choix"] for s, o in res.items() if o.get("choix")}, int(auj.replace("-", "")))
        p["choix"].append(dict(mois=cle, jour=auj, signaux=len(noms), equipes={n: [(s, *c[2]) for c, s in L] for n, L in sel.items()}))
        json.dump(p, open(F("monde_equipes.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    eq = {}
    for k, c in enumerate(p["choix"]):
        for n, L in c["equipes"].items():
            v = [res[s]["series"][f"{k}|{m}|{i}|{j}"] for s, m, i, j in L if s in res and f"{k}|{m}|{i}|{j}" in res[s]["series"]]
            if v:
                eq.setdefault(n, []).append(pd.concat([pd.Series(y, index=x) for x, y in v]).groupby(level=0).sum() / len(L) * (5 if n == "Monde fou" else 1))
    eq = {n: composer(pd.concat(v).groupby(level=0).sum()) for n, v in eq.items()}
    n = sum(o.get("n", 0) for o in res.values())
    top = sorted(((g, s, t) for s, o in res.items() for g, t in o.get("top", [])), reverse=True)
    vus, tops = set(), []
    for g, s, t in top:
        if s not in vus:
            vus.add(s); tops.append(dict(marche=s, zone=MARCHES[s], tech=t, E=round(100 * (1 + g), 2)))
    S = len(noms); dern = p["choix"][-1]["equipes"]
    val = lambda q: round(float(eq[q].iloc[-1]), 2) if q in eq else 100.
    o = dict(t=int(time.time()), depart=int(np.datetime64(p["depart"], "s").astype(int)), marches=len(res), techniques=S * (S + 1) // 2 * 3, robots=len(res) * S * (S + 1) // 2 * 3,
             gagnants=sum(o.get("gagnants", 0) for o in res.values()), comptes=n, moyenne=round(100 * (1 + sum(o.get("somme", 0) for o in res.values()) / n), 3) if n else 100,
             equipes={q: val(q) for q in EQUIPES + NOMZ}, hist=[], top=tops[:20], choisis={q: [dict(marche=s, tech=nom_tech(noms, m, i, j)) for s, m, i, j in dern.get(q, [])[:10]] for q in EQUIPES[:2]})
    if eq:
        t = pd.DataFrame({q: eq[q] for q in EQUIPES if q in eq}).ffill().fillna(100)
        o["hist"] = [[int(np.datetime64(d, "s").astype(int)), *[round(float(x), 2) for x in l]] for d, l in zip(t.index, t.to_numpy())]
    json.dump(o, open(F("monde.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    open(F("monde_jour.txt"), "w").write(auj)
    print("monde", {k: o[k] for k in ("marches", "robots", "moyenne", "equipes")}, "top", tops[:3])


if __name__ == "__main__":
    P = telecharger()
    print("marchés utilisables", len(P), "absents", [s for s in MARCHES if s not in P], flush=True)
    if len(P) < 300:
        sys.exit("source mondiale incomplète, on réessaiera au prochain passage")
    if sys.argv[1:2] == ["repetition"]:
        repetition(P)
    direct(P)
    for module, f in (("sceptique", "direct"), ("radar", "passer"), ("vague", "passer"), ("these", "passer")):        # suivis quotidiens, une fois leurs examens faits
        try:
            if os.path.exists(F(module + "_etat.json")):
                getattr(__import__(module), f)(P)
        except Exception as e:
            import traceback; traceback.print_exc()
