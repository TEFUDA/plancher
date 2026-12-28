import warnings;warnings.filterwarnings('ignore')
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
from foot2 import *;import moteur as M
A=pd.read_pickle('/tmp/A.pkl')
one=lambda r:r.sort_values('ev',ascending=False).drop_duplicates('match')   # un pari par match, comme le moteur
tr,te=A[A.saison<=2020],A[A.saison>=2021]
G=[(e,c) for e in(.01,.02,.03,.05) for c in(2,2.5,3,4,5,99)]
print('REGLAGE 2012-2020 -> VERIFICATION 2021-2025')
for e,c in G:
    f=lambda r:one(r[(r.ev>e)&(r.ev<=.1)&(r.o<=c)]);print(e,c,fmt(S(f(tr))),'|',fmt(S(f(te))))
x=tr[(tr.ev>.02)&(tr.ev<=.1)&(tr.o<=3)].dropna(subset=['clv']);y=te[(te.ev>.02)&(te.ev<=.1)&(te.o<=3)].dropna(subset=['clv'])
for n,z in(('train',x),('test',y)):z=one(z);print('beta',n,(z.ev*z.clv).sum()/(z.ev**2).sum(),(z.ev**2).mean(),len(z))
# calibration de Pinnacle par sport
d=pd.read_csv('/home/claude/minmaxxxer/pinnacle-historical-odds/data/pinnacle_closing_odds_2024_25.csv');print(d.groupby('sport').agg(n=('league','size'),ligues=('league','nunique')))
for sp,q in d.groupby('sport'):
    h=q[q.result.eq('home').values|True];cols=['home','draw','away'] if q.close_draw.notna().any() else ['home','away'];out={}
    for w in('open','close'):
        O=q[[f'{w}_{c}' for c in cols]].values.astype(float);ok=(O>1).all(1)&((1/O).sum(1)>1);P=dv(O[ok]);W=np.c_[[(q.result.values[ok]==c) for c in cols]].T
        out[w]=round(float(-np.log(np.clip((P*W).sum(1),1e-9,1)).mean()),4)
        if w=='close':
            lo=P<.2;hi=P>.6;out['outsiders']=(round(P[lo].mean(),3),round(W[lo].mean(),3),int(lo.sum()));out['favoris']=(round(P[hi].mean(),3),round(W[hi].mean(),3),int(hi.sum()))
    print(sp,out)
