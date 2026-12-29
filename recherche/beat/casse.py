import numpy as np,pandas as pd,lightgbm as lgb,warnings;warnings.filterwarnings('ignore')
T=pd.read_pickle('T.pkl');T=T[T.pf.notna()&T.med.notna()].reset_index(drop=True);T['ev']=T.cote*T.med-1
# fraîcheur : depuis combien d'heures ce bookmaker a-t-il changé une de ses 3 cotes ? et changera-t-il encore avant le match ?
fr=np.full(len(T),np.nan);av=np.full(len(T),np.nan);duree=np.full(len(T),np.nan)
cand=((T.ev>0)&(T.ev<.3)).values
for n,off in(('odds_series',0),('odds_series_b',10**6)):
    A=np.load(n+'.npy',mmap_mode='r');j=np.flatnonzero(cand&(T.serie==n).values);r=T.match.values[j]-off;b=T.livre.values[j];h=T.h.values[j].astype(int);o=np.argsort(r)
    for z in np.array_split(o,max(1,len(o)//40000)):
        S=np.array(A[r[z],b[z]],dtype='float32');D=np.zeros((len(z),72),bool);D[:,1:]=(np.abs(np.diff(S,axis=2))>.004).any(1);t=np.arange(72);H=h[z][:,None]
        pas=np.where(D&(t<=H),t,-99).max(1);fut=np.where(D&(t>H),t,999).min(1);fr[j[z]]=np.where(pas<0,99,h[z]-pas);av[j[z]]=fut<=71;duree[j[z]]=np.where(fut<=71,fut-h[z],np.nan)
T['frais'],T['bouge'],T['duree']=fr,av,duree;w=T.w.values
F=(T.cote.between(1.2,2.5)&(T.ev<.3)).values;ps=(T.cote*T.ps-1).values;sharp=T.livre.isin([9,24,19,26]).values;R=F&(T.ev>.02).values&(ps>.02)&~sharp
def L(nom,k,g=w,c=None,dbl=True):
    c=T.cote.values if c is None else c;j=np.flatnonzero(k);x=pd.DataFrame(dict(j=j,m=T.match.values[j],h=T.h.values[j],e=-T.ev.values[j])).sort_values(['m','h','e']).drop_duplicates('m');j=x.j.values
    if len(j)<80:return print(f'  {nom:58} {len(j)} : trop peu')
    y=np.where(g[j],c[j]-1,-1.);print(f'  {nom:58} {len(j):6} {100*y.mean():+6.2f} % ± {196*y.std()/len(j)**.5:4.2f} | clôture {100*np.nanmean(c[j]*T.pf.values[j]-1):+5.2f} %')
print('Règle de base : favori 1,2-2,5, écart > 2 % sur la moyenne ET sur les 4 pointus');L('tout',R)
print('A. cotes figées ?');
for a,b in((0,0),(1,2),(3,6),(7,12),(13,24),(25,98),(99,99)):L(f'bookmaker a bougé il y a {a}-{b} h' if a<99 else 'bookmaker jamais bougé (figé ?)',R&(T.frais>=a).values&(T.frais<=b).values)
L('il bougera encore avant le match (donc bien vivant)',R&(T.bouge==1).values);L('il ne bougera plus',R&(T.bouge==0).values)
k=R&(T.bouge==1).values;print('   durée médiane avant correction :',np.nanmedian(T.duree[k]),'h ; corrigé en 1 h :',round(100*np.mean(T.duree[k]<=1)),'% ; en 3 h :',round(100*np.mean(T.duree[k]<=3)),'%')
print('B. match déjà commencé ? loin du coup d’envoi, vivant');
for h in(23,35,47,53,59,63):L(f'{71-h} h avant, bougé depuis moins de 24 h',R&(T.h==h).values&(T.frais<=24).values)
print('C. cote moins bonne que prévu');
for q in(.99,.98,.97,.95):L(f'cote obtenue {100*(1-q):.0f} % plus basse',R,c=1+(T.cote.values-1)*1.0 if q==1 else T.cote.values*q)
L('2e meilleure cote du marché au lieu de la 1re',R,c=T.second.values)
print('D. hasard : résultats tirés au sort avec le juste prix (100 mondes)');rng=np.random.default_rng(3);j=np.flatnonzero(R);x=pd.DataFrame(dict(j=j,m=T.match.values[j],h=T.h.values[j],e=-T.ev.values[j])).sort_values(['m','h','e']).drop_duplicates('m').j.values
print('   si les cotes moyennes disaient vrai, gain moyen attendu',round(100*(T.cote.values[x]*T.med.values[x]-1).mean(),2),'%')
v=[100*np.where(rng.random(len(x))<1/T.cote.values[x]/1.0,T.cote.values[x]-1,-1).mean() for _ in range(1000)];print('   si la cote était juste : meilleur monde sur 1000 :',round(max(v),2),'%')
print('E. par grandeur de championnat et par issue');n=T.groupby('lg').match.nunique();big=T.lg.map(n).values
top=T.lg.astype(str).str.contains('England: Premier|Spain: Primera Division$|Germany: Bundesliga$|Italy: Serie A|France: Ligue 1').values
L('5 grands championnats',R&top);L('les autres',R&~top)
for i,z in enumerate(('domicile','nul','extérieur')):L(z,R&(T.i==i).values)
print('F. modèle simplifié (sans pays, sans nom du bookmaker, sans historique) : utilisable en direct dès ce soir')
X=pd.DataFrame(dict(h=T.h,med=T.med,ev=T.ev,dps=T.ps-T.med,dpm=T.p-T.med,sd=T.sd,nb=T.nb,nul=T.nul,fav=T.fav,tete=T.cote/T.second));y=(T.pf-T.med).values;tr=(T.d<'2016-06-28').values&(T.cote<5).values;te=(T.d>='2016-07-01').values
m=lgb.train(dict(objective='huber',alpha=.05,learning_rate=.05,num_leaves=31,min_data_in_leaf=3000,feature_fraction=.7,bagging_fraction=.6,bagging_freq=1,lambda_l2=50,verbosity=-1,num_threads=2),lgb.Dataset(X[tr],y[tr]),120);pr=np.zeros(len(T));pr[te]=m.predict(X[te]);evp=(T.med.values+pr)*T.cote.values-1
for t in(0,.02,.04,.06):L(f'simple, gain prévu > {t:.0%}',te&F&(evp>t)&~sharp)
for t in(.02,.04):L(f'règle de base, écart > {t:.0%}, même période',te&F&(T.ev>t).values&(ps>t)&~sharp)
print('G. pays (favoris, règle de base)');q=T.lg.astype(str).str.split(':').str[0].values
for p in pd.Series(q[R]).value_counts().index[:14]:L(p,R&(q==p))
m.save_model('simple.txt')
