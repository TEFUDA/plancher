import numpy as np,pandas as pd,lightgbm as lgb,warnings,sys;warnings.filterwarnings('ignore')
for sp in('Soccer','Tennis','Basketball','American Football','Ice Hockey','Baseball'):
    d=pd.read_pickle(f'../{sp}.pkl');O=d.O.values;cat=[c for c in d.attrs['cat']];X=d.drop(columns=['S','O','Y']);S=d.S.values;an=np.unique(S);g=np.random.default_rng(5)
    base=np.where(np.isfinite(d.proba.values),d.proba.values,1/O) if sp in('Soccer','Tennis') else np.where(d.type.values==0,d.proba.values,.5);base=np.clip(np.nan_to_num(base,nan=.5),.01,.99);lb=np.log(base/(1-base))
    for nom,win in(('RÉEL',d.Y.values>0),('HASARD',g.random(len(d))<1/O)):
        y=np.where(win,O-1,-1.) if nom!='RÉEL' else d.Y.values;P=np.full(len(d),np.nan)
        for q in an[4:]:
            tr=(S<q)&(d.Y.values!=0);te=S==q
            m=lgb.train(dict(objective='binary',learning_rate=.02,num_leaves=15,min_data_in_leaf=400,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbosity=-1,num_threads=2,seed=1),lgb.Dataset(X[tr],win[tr].astype(int),init_score=lb[tr]),300)
            P[te]=1/(1+np.exp(-(m.predict(X[te],raw_score=True)+lb[te])))
        k=np.isfinite(P);ev=P*O-1;L=[]
        for s in(0,.02,.04,.07,.1):
            z=k&(ev>s)&(ev<.4);n=z.sum()
            if n>=150:L.append(f'>{s:.0%}: {100*y[z].mean():+.1f} % ± {196*y[z].std()/n**.5:.1f} ({n})')
        ll=lambda p:-np.mean(np.where(win[k],np.log(p[k]),np.log(1-p[k])));print(f'{sp:18}{nom:7} précision marché {ll(base):.4f} modèle {ll(P):.4f} | '+' | '.join(L),flush=True)
        if nom=='RÉEL':imp=pd.Series(m.feature_importance('gain'),X.columns).sort_values(ascending=False);print('      règles les plus utiles :',', '.join(imp.index[:7]))
