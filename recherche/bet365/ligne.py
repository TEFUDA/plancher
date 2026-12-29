import pandas as pd,numpy as np,sys
def go(f,c1,c2,r1,r2,nom):
    m=pd.read_pickle('m.pkl');x=pd.read_parquet(f,columns=['match_id','bookmaker','ts_utc','line',c1,c2,'suspended',r1,r2]);G={'Win':1.,'Lose':-1.,'Push':0.,'Win Half':.5,'Lose Half':-.5,'Half Win':.5,'Half Lose':-.5}
    print('\n=====',nom,len(x),x[r1].value_counts().head(8).to_dict(),'suspendu',x.suspended.mean().round(3))
    t=pd.to_datetime(x.ts_utc,utc=True).dt.tz_localize(None).values.astype('datetime64[s]').astype('int64');i=x.match_id.map(pd.Series(range(len(m)),m.match_id)).values;ok=np.isfinite(i);av=np.full(len(x),-1.);av[ok]=(m.ko.values[i[ok].astype(int)]-t[ok])/60
    o=x[[c1,c2]].values.astype('float32');s=(1/o).sum(1);k=ok&(av>0)&(o>1).all(1)&(s>.98)&(s<1.2)&(x.suspended.fillna(0).values==0);b=x.bookmaker.map({'Bet365':0,'Pinnacle':1,'SBOBET':2,'Singbet':3}).values
    g=np.stack([x[r1].map(G).values,x[r2].map(G).values],1).astype('float32');z=pd.DataFrame(dict(m=i,av=av,b=b,li=x.line.values))[k];o,g=o[k],g[k];del x;q=np.lexsort((z.b.values,-z.av.values,z.m.values));M,AV,B,LI=z.m.values[q].astype(int),z.av.values[q],z.b.values[q],z.li.values[q];O,G_=o[q],g[q];P=(1/O)/(1/O).sum(1,keepdims=True)
    cut=np.flatnonzero(np.diff(np.r_[-1,M]));fin=np.r_[cut[1:],len(M)];R=[]
    for a,f_ in zip(cut,fin):
        b,av,o,p,l,g=B[a:f_],AV[a:f_],O[a:f_],P[a:f_],LI[a:f_],G_[a:f_];n=f_-a;ix=[np.maximum.accumulate(np.where(b==k,np.arange(n),-1)) for k in range(4)];J=ix[0]
        if J[-1]<0:continue
        pf=np.stack([np.where(((ix[k]>=0)&(l[ix[k]]==l[J])&(J>=0))[:,None],p[ix[k]],np.nan) for k in(1,2,3)]);nb=np.isfinite(pf[:,:,0]).sum(0);base=(nb>=2)&(J>=0)&(av<=4320)&(av>=2)&np.r_[av[1:]!=av[:-1],True]
        if not base.any():continue
        moy=np.nansum(pf,0)/np.maximum(nb,1)[:,None];mi=np.min(np.where(np.isfinite(pf),pf,9),0);c=o[J]
        for s in(0,1):
            e=c[:,s]*moy[:,s]-1
            for t in(.01,.02,.03,.05):
                w=np.flatnonzero(base&(e>t)&(c[:,s]*mi[:,s]>1)&(e<.3))
                if not len(w):continue
                h=w[0];mu=np.flatnonzero((np.arange(n)>h)&((c[:,s]<c[h,s]*.995)|(l[J]!=l[J[h]])));R.append((M[a],s,t,av[h],c[h,s],moy[h,s],av[h]-av[mu[0]] if len(mu) else av[h],g[J[h],s]))
    d=pd.DataFrame(R,columns='m s t av c p dur g'.split());d['an']=pd.to_datetime(m.kickoff_utc).dt.year.values[d.m];d['y']=np.where(d.g>0,d.g*(d.c-1),d.g);d=d[d.g.notna()]
    for t in(.01,.02,.03,.05):
        y=d[d.t==t].sort_values(['m','av'],ascending=[True,False]).drop_duplicates('m')
        if len(y)<80:continue
        print(f'  Bet365 > {t:.0%} {len(y):6} {100*y.y.mean():+6.2f} % ± {196*y.y.std()/len(y)**.5:4.2f} | durée médiane {y.dur.median():.0f} min, encore là 5 min {100*(y.dur>5).mean():.0f} % | encore là 5 min : {100*y.y[y.dur>5].mean():+.2f} % ± {196*y.y[y.dur>5].std()/max(1,(y.dur>5).sum())**.5:.2f} | '+' '.join(f'{int(a)%100}:{100*v.y.mean():+.0f}({len(v)})' for a,v in y.groupby('an')))
go('odds_ou.parquet','over_odds','under_odds','over_result','under_result','TOTAUX')
go('odds_ah.parquet','home_odds','away_odds','home_result','away_result','HANDICAPS')
