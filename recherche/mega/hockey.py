import numpy as np,pandas as pd,sys;sys.path.insert(0,'..');exec(open('../base.py').read())
d=us('nhl');d=d[d.close_h.notna()];q=d.close_over_under_odds;t=d.home_final+d.away_final;L=d.close_over_under;ok=(q.abs()>=100)&L.between(4,9);d,q,t,L=d[ok],q[ok],t[ok],L[ok];o=np.where(q>0,1+q/100,1-100/q)
print(len(d),'cote over',pd.Series(o).describe().round(2).to_dict())
over=np.where(t>L,o-1,np.where(t==L,0,-1));print('over réel %.1f%%'%(100*over.mean()))
for a,b in((1,1.7),(1.7,1.8),(1.8,1.87),(1.87,1.93),(1.93,2),(2,2.1),(2.1,2.3),(2.3,9)):
    k=(o>a)&(o<=b);w=t[k]!=L[k]
    if k.sum()>50:print(f'cote over {a}-{b}: {k.sum()} | implicite sans marge {100*(1/o[k]/1.045).mean():.0f} % | over réel {100*(t[k][w]>L[k][w]).mean():.0f} % | rendement over {100*over[k].mean():+.1f} % | under reconstruit {100*np.where(t[k]<L[k],1/np.maximum(.05,1.045-1/o[k])-1,np.where(t[k]==L[k],0,-1)).mean():+.1f} %')
print(d.groupby('season').apply(lambda g:pd.Series(dict(n=len(g),over=round(100*((g.home_final+g.away_final)>g.close_over_under).mean(),1),odd=g.close_over_under_odds.abs().median()))).T)
import lightgbm as lgb
d=pd.read_pickle('../Ice Hockey.pkl');O=d.O.values;X=d.drop(columns=['S','O','Y']);S=d.S.values;an=np.unique(S);Y=d.Y.values
for nom,ty in(('vainqueur seul',[0]),('totaux seuls',[2,3])):
    z=d.type.isin(ty).values;base=np.where(d.type==0,d.proba,np.where(d.type==2,1/O/1.045,1/O/1.045)) .clip(.01,.99);lb=np.log(base/(1-base));P=np.full(len(d),np.nan)
    for q in an[4:]:
        tr=(S<q)&(Y!=0)&z;te=(S==q)&z;m=lgb.train(dict(objective='binary',learning_rate=.02,num_leaves=15,min_data_in_leaf=400,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbosity=-1,seed=1),lgb.Dataset(X[tr],(Y[tr]>0).astype(int),init_score=lb[tr]),300);P[te]=1/(1+np.exp(-(m.predict(X[te],raw_score=True)+lb[te])))
    ev=P*O-1
    for s in(0,.02,.04,.07):
        k=np.isfinite(P)&(ev>s)&(ev<.4)
        if k.sum()>100:print(nom,f'>{s:.0%}',f'{100*Y[k].mean():+.1f} % ± {196*Y[k].std()/k.sum()**.5:.1f} ({k.sum()})',{int(q):round(100*Y[k&(S==q)].mean(),1) for q in an[4:] if (k&(S==q)).sum()>30})
