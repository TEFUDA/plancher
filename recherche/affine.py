"""Un modèle plus fin que « écart à Pinnacle » ? Réglage 2012-2020, vérification 2021-2025. + rythme réel du capital."""
import warnings;warnings.filterwarnings('ignore')
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
from foot2 import *;import moteur as M
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import HistGradientBoostingRegressor
A=pd.read_pickle('/tmp/A.pkl').reset_index(drop=True)
# consensus des AUTRES bookmakers : probabilité implicite normalisée par la marge du bookmaker sur le match
A['q']=1/A.o;A['m']=A.groupby(['match','book']).q.transform('sum');A['pn']=A.q/A.m
g=A.groupby(['match','issue']).pn;A['nb']=g.transform('count');A['cons']=(g.transform('sum')-A.pn)/(A.nb-1)
A['ev_c']=A.cons*A.o-1
one=lambda r,c='ev':r.sort_values(c,ascending=False).drop_duplicates('match')
D=A[(A.ev>-.03)&(A.ev<=.10)&(A.o<=5)&(A.nb>=3)&A.clv.notna()].copy()
tr,te=D[D.saison<=2020],D[D.saison>=2021]
F1=['ev'];F2=['ev','ev_c'];F3=['ev','ev_c','p','m','nb','issue']
mods={'écart Pinnacle seul':(LinearRegression(),F1),'+ consensus':(LinearRegression(),F2),'arbres, tout':(HistGradientBoostingRegressor(max_iter=200,learning_rate=.05,min_samples_leaf=400,random_state=0),F3)}
for n,(m,F) in mods.items():
    m.fit(tr[F],tr.clv);te['s_'+n]=m.predict(te[F]);r2=1-((te.clv-te['s_'+n])**2).mean()/((te.clv-tr.clv.mean())**2).mean()
    if hasattr(m,'coef_'):print(n,m.coef_.round(3),round(m.intercept_,4))
    print(n,'R2 vérif',round(r2,4))
base=one(te[(te.ev>.01)&(te.o<=3)]);print('REGLE ACTUELLE',fmt(S(base)))
for n in mods:
    c=te[te.o<=3]
    for k in(len(base),len(base)//2):
        z=one(c,'s_'+n).nlargest(k,'s_'+n);print(f'  {n:22} {k} meilleurs',fmt(S(z)))
for lo in(-.05,0,.01):
    z=one(te[(te.ev>.01)&(te.o<=3)&(te.ev_c>lo)]);print('  écart ET consensus >',lo,fmt(S(z)))
z=one(te[(te.ev>.01)&(te.o<=3)&(te.ev_c<=0)]);print('  consensus contre',fmt(S(z)))
# ---- rythme du capital sur la vérification
R=json.load(open('/home/claude/plancher/app/docs/historique.json'))['rejeu']
for k,r in R.items():
    c=pd.DataFrame(r['courbe'][1:],columns=['d','b']);c['d']=pd.to_datetime(c.d);s=c.set_index('d').b;o={}
    for nom,f in(('jours','D'),('semaines','W'),('mois','ME')):
        x=s.resample(f).last().dropna();x=pd.concat([pd.Series([50.],index=[s.index[0]-pd.Timedelta(days=40)]),x]);d=x.diff().dropna();o[nom]=(len(d),round(100*(d>0).mean()))
    # perte la plus longue sous un sommet
    pk=s.cummax();sous=(s<pk);t0=None;mx=0
    for t,u in sous.items():
        if u and t0 is None:t0=t
        if not u and t0 is not None:mx=max(mx,(t-t0).days);t0=None
    if t0 is not None:mx=max(mx,(s.index[-1]-t0).days)
    print(k,o,'plus long passage sous un sommet (jours)',mx,'fin',r['fin'])
b=base;print('taux de réussite',round(100*b.win.mean(),1),'cote moy',round(b.o.mean(),2));w=b.sort_values('date').win.values;m=c=0
for x in w:c=0 if x else c+1;m=max(m,c)
print('pire série perdante',m)
