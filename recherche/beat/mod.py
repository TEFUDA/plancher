import pandas as pd,numpy as np,lightgbm as lgb,warnings;warnings.filterwarnings('ignore')
T=pd.read_pickle('T.pkl');T=T[T.pf.notna()&T.med.notna()].reset_index(drop=True);NL=['Interwetten','bwin','bet-at-home','Unibet','Stan James','Expekt','10Bet','William Hill','bet365','Pinnacle','DOXXbet','Betsafe','Betway','888sport','Ladbrokes','Betclic','Sportingbet','myBet','Betsson','188BET','Jetbull','Paddy Power','Tipico','Coral','SBOBET','BetVictor','12BET','Titanbet','youwin','ComeOn','Betadonis','Betfair']
T['ev']=T.cote*T.med-1;w=T.w.values;mo=T.d.dt.strftime('%Y-%m').values;print(len(T),'lignes',T.match.nunique(),'matchs',T.d.min(),T.d.max())
def L(nom,k,c=None,un=True):
    c=T.cote.values if c is None else c;j=np.flatnonzero(k&np.isfinite(c)&(c>1))
    if un and len(j):         # un seul pari par match : le premier déclenché
        x=pd.DataFrame(dict(j=j,m=T.match.values[j],h=T.h.values[j],e=-T.ev.values[j])).sort_values(['m','h','e']).drop_duplicates('m');j=x.j.values
    if len(j)<80:return print(f'  {nom:50} {len(j)} paris : trop peu')
    y=np.where(w[j],c[j]-1,-1.);v=c[j]*T.pf.values[j]-1;q=mo[j];r=T.reste.values[j];print(f'  {nom:50} {len(j):6} {100*y.mean():+6.2f} % ± {196*y.std()/len(j)**.5:4.2f} | avance clôture {100*np.nanmean(v):+5.2f} % | encore là 1 h après {100*np.mean(r>=c[j]*.995):3.0f} % | '+' '.join(f'{100*y[np.isin(q,z)].mean():+.0f}' for z in np.array_split(np.unique(q),5)))
F=(T.cote.between(1.2,2.5)&(T.ev<.3)).values;sharp=T.livre.isin([9,24,19,26]).values;ps=(T.cote*T.ps-1).values
print('\n1. Règle fixée (favori en retard), selon l’heure');
for h in sorted(T.h.unique()):L(f'{71-h:2} h avant, écart > 2 %',F&(T.ev>.02).values&(T.h==h).values)
print('\n2. Première occasion dans les 48 h, un pari par match')
for t in(.01,.02,.04,.06,.1):L(f'écart > {t:.0%}',F&(T.ev>t).values);L(f'   même chose, confirmé par les 4 bookmakers pointus',F&(T.ev>t).values&(ps>t)&~sharp)
print('\n3. En France')
for nm in('unibet','betclic','bwin'):
    c=T[nm].values;e=c*T.med.values-1
    for t in(0,.02,.04):L(f'{nm}, écart > {t:.0%}, cote 1,2-2,5',(e>t)&(e<.3)&(c>=1.2)&(c<=2.5),c)
cf=np.nanmax(T[['unibet','betclic','bwin']].values,1);e=cf*T.med.values-1
for t in(0,.02,.04):L(f'meilleure des trois, écart > {t:.0%}',(e>t)&(e<.3)&(cf>=1.2)&(cf<=2.5),cf)
print('\n4. Modèle qui prévoit le mouvement : appris avant le 1er juillet 2016, jugé après')
X=pd.DataFrame(dict(h=T.h,i=T.i,med=T.med,ev=T.ev,dps=T.ps-T.med,dpm=T.p-T.med,sd=T.sd,nb=T.nb,nul=T.nul,fav=T.fav,tete=T.cote/T.second,sharp=sharp.astype(float),livre=T.livre.astype('category')));
for k in(1,3,6,12,24):X[f'c{k}']=T[f'c{k}'];X[f's{k}']=T[f's{k}']
X['pays']=T.lg.astype(str).str.split(':').str[0].astype('category')
y=(T.pf-T.med).values;tr=(T.d<'2016-06-28').values;te=(T.d>='2016-07-01').values;P={}
rng=np.random.default_rng(0);g=np.flatnonzero(tr);par=dict(objective='huber',alpha=.05,learning_rate=.05,num_leaves=63,min_data_in_leaf=1500,feature_fraction=.6,bagging_fraction=.6,bagging_freq=1,lambda_l2=20,verbosity=-1,num_threads=2)
m=lgb.train(par,lgb.Dataset(X.iloc[g],y[g]),350);pr=np.full(len(T),np.nan);pr[te]=m.predict(X[te]);print('  lien mouvement prévu / réel :',round(np.corrcoef(pr[te],y[te])[0,1],3));print('  ce qui compte :',[a for a,_ in sorted(zip(X.columns,m.feature_importance('gain')),key=lambda z:-z[1])[:8]])
evp=(T.med.values+pr)*T.cote.values-1
print('  -- règle fixe sur la même période');
for t in(.02,.04,.06):L(f'règle, écart > {t:.0%}',te&F&(T.ev>t).values)
print('  -- modèle')
for t in(.0,.02,.04,.06,.08):L(f'modèle, gain prévu > {t:.0%}, toutes cotes < 8',te&(evp>t)&(T.ev<.3).values);L(f'modèle, gain prévu > {t:.0%}, cote 1,2-2,5',te&(evp>t)&F)
for t in(.02,.04):L(f'modèle, > {t:.0%}, 1,2-2,5, cote encore là 1 h après',te&(evp>t)&F&(T.reste>=T.cote*.995).values)
for nm in('unibet','betclic','bwin'):
    c=T[nm].values;e=(T.med.values+pr)*c-1
    for t in(0,.02,.04):L(f'modèle chez {nm}, gain prévu > {t:.0%}',te&(e>t)&(e<.3)&(c>=1.2)&(c<=2.5),c)
print('\n5. Par bookmaker en retard (écart > 2 %, favoris)')
for b in T.livre[F&(T.ev>.02)].value_counts().index[:20]:L(NL[b],F&(T.ev>.02).values&(T.livre==b).values)
T.assign(evp=evp)[te].to_pickle('Tm.pkl')
