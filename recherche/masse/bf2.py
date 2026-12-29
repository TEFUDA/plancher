import pandas as pd,numpy as np,lightgbm as lgb,sys,warnings;warnings.filterwarnings('ignore')
COM=.07;rng=np.random.default_rng(1)
def L(nom,y,k,an):
    n=k.sum()
    if n<200:return print(f'  {nom:46} {n} paris : trop peu')
    print(f'  {nom:46} {n:8} paris {100*y[k].mean():+6.2f} % ± {196*y[k].std()/n**.5:4.2f} | '+' '.join(f'{q%100}:{100*y[k&(an==q)].mean():+.1f}' for q in np.unique(an[k])),flush=True)
for kind in sys.argv[1:]:
    x=pd.read_pickle(kind+'.pkl');x=x[x.WIN_RESULT.isin(['WINNER','LOSER'])&(x.WIN_BSP>1)];g=x.groupby('WIN_MARKET_ID');x['n']=g.WIN_BSP.transform('size');x['w']=(x.WIN_RESULT=='WINNER');x['s']=(1/x.WIN_BSP).groupby(x.WIN_MARKET_ID).transform('sum');x['nw']=x.groupby('WIN_MARKET_ID').w.transform('sum')
    x=x[(x.nw==1)&(x.s>.9)&(x.s<1.15)&(x.n>=4)].copy();b,l=x.BEST_AVAIL_BACK_AT_SCHEDULED_OFF,x.BEST_AVAIL_LAY_AT_SCHEDULED_OFF
    o=x.WIN_BSP.values.astype(float);w=x.w.values;an=x.an.values
    back=np.where(w,(o-1)*(1-COM),-1.);lay=np.where(w,-1.,(1-COM)/(o-1))     # lay rapporté au risque pris
    print(f'\n===== {kind} : {len(x)} partants, {x.WIN_MARKET_ID.nunique()} courses ; somme des chances {100*x.s.mean():.1f} %')
    for lo,hi in((1,2),(2,4),(4,8),(8,20),(20,50),(50,1001)):
        k=(o>=lo)&(o<hi);L(f'acheter cote {lo}-{hi}',back,k,an);L(f'vendre  cote {lo}-{hi}',lay,k,an)
    mid=np.sqrt(b*l);imp=1/mid;f=pd.DataFrame(dict(imp=imp,logo=np.log(mid),spread=np.log(l/b),tab=pd.to_numeric(x.TAB_NUMBER,errors='coerce'),n=x.n,dist=pd.to_numeric(x.DISTANCE,errors='coerce'),etat=x.STATE_CODE.astype('category').cat.codes))
    d=pd.to_datetime(x.SCHEDULED_RACE_TIME,errors='coerce',format='mixed');f['h']=d.dt.hour
    f['rang']=f.imp.groupby(x.WIN_MARKET_ID).rank(ascending=False);f['fav']=f.imp.groupby(x.WIN_MARKET_ID).transform('max');f['som']=f.imp.groupby(x.WIN_MARKET_ID).transform('sum');f['norm']=f.imp/f.som
    ok=(b>1).values&(l>=b).values&f.som.between(.85,1.2).values;f=f.astype('float32')
    for mode in('réel','hasard'):
        ww=w if mode=='réel' else rng.random(len(w))<1/o/x.s.values
        r=np.where(ww,o,0.)-1;pr=np.full(len(o),np.nan)
        cap=ok&(o<30)
        for q in range(2022,2027):
            a=np.flatnonzero(cap&(an<q));
            if len(a)>900000:a=np.sort(rng.choice(a,900000,replace=False))
            t=cap&(an==q);m=lgb.train(dict(objective='l2',learning_rate=.05,num_leaves=31,min_data_in_leaf=2000,feature_fraction=.7,bagging_fraction=.6,bagging_freq=1,lambda_l2=200,verbosity=-1,num_threads=2),lgb.Dataset(f.iloc[a],np.clip(r[a],-1,29),weight=1/o[a]),150);pr[t]=m.predict(f[t])
        v=np.isfinite(pr);yb=np.where(ww,(o-1)*(1-COM),-1.);yl=np.where(ww,-1.,(1-COM)/(o-1));print(f'  -- modèle ({mode}), jugé 2022-2026, {v.sum()} partants')
        for th in(.03,.06,.1):L(f'{mode} : acheter si avantage prévu > {th:.0%}',yb,v&(pr>th),an);L(f'{mode} : vendre si désavantage prévu > {th:.0%}',yl,v&(pr<-th)&(o<15),an)
