import pandas as pd,numpy as np,sys,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/btb');from prep_f import power
x=pd.read_pickle('ufc.pkl');o=pd.read_parquet('/home/claude/chasse/donnees/prets/mma_ufc_ouv_clot_multilivres.parquet').drop_duplicates('bout_id')
dv=lambda a,b:(lambda P:P)(power(np.c_[a,b,np.full(len(a),1e9)])[:,:2]);R=[];G={k:g for k,g in x.groupby(['evenement','combattant'])};nb_=0
for r in o.itertuples():
    a,b=G.get((r.evenement,r.c1)),G.get((r.evenement,r.c2))
    if a is None or b is None or r.gagne1!=r.gagne1:continue
    fin=pd.Timestamp(r.date)+pd.Timedelta(hours=12);z=pd.concat([a.assign(i=0),b.assign(i=1)]);z=z[(z.ts<fin)&(z.ts>fin-pd.Timedelta(days=30))&(z.d>1)].sort_values('ts')
    B=z.betsite.unique()
    if len(B)<5:continue
    nb_+=1;T=z.ts.dt.floor('5min').unique();ti=pd.Series(range(len(T)),T)[z.ts.dt.floor('5min')].values;bi=pd.Series(range(len(B)),B)[z.betsite].values;C=np.full((len(T),len(B),2),np.nan);C[ti,bi,z.i.values]=z.d.values
    ix=np.where(np.isfinite(C),np.arange(len(T))[:,None,None],-1);ix=np.maximum.accumulate(ix,0);C=np.where(ix>=0,np.take_along_axis(C,np.maximum(ix,0),0),np.nan);age=np.arange(len(T))[:,None]-ix.max(2)
    s=C.reshape(-1,2);k=np.isfinite(s).all(1);F=np.full(s.shape,np.nan);m=(1/s[k]).sum(1);g=np.flatnonzero(k)[(m>.99)&(m<1.15)];F[g]=dv(s[g,0],s[g,1]) if len(g) else F[g];F=F.reshape(C.shape);tt=pd.DatetimeIndex(T);pin=list(B).index('Pinnacle') if 'Pinnacle' in B else None
    for mode in('règle','Pinnacle seul'):
        best=None
        for j in range(len(B)):
            if B[j]=='Pinnacle':continue
            oo=[u for u in range(len(B)) if u!=j];med=np.nanmedian(F[:,oo],1);n=np.isfinite(F[:,oo,0]).sum(1);e=C[:,j]*med-1
            if pin is None:continue
            ep=C[:,j]*F[:,pin]-1;w=(ep>.02)&np.isfinite(F[:,j])&(ep<.2)&(C[:,j]>=1.2)&(C[:,j]<=2.5)
            if mode=='règle':w&=(e>.02)&(n>=4)[:,None]
            for q,i in zip(*np.nonzero(w)):
                if best is None or q<best[0]:best=(q,j,i,ep[q,i])
                break
        if best is None:continue
        q,j,i,e=best;c=C[q,j,i];ap=np.flatnonzero(C[q:,j,i]<c*.99);t0=tt[q];dur=((tt[q+ap[0]] if len(ap) else fin)-t0).total_seconds()/3600;u=np.flatnonzero(tt<=t0+pd.Timedelta(minutes=30))[-1];pf=np.nanmedian(F[-1,:,i]);win=(r.gagne1==1)==(i==0)
        R.append((mode,B[j],(fin-t0).total_seconds()/3600,c,e,dur,C[u,j,i],pf,F[-1,pin,i],win,pd.Timestamp(r.date).year))
d=pd.DataFrame(R,columns='mode livre h c e dur c30 pf pp w an'.split());d.to_pickle('ufcr.pkl');print('combats utilisables',nb_)
def L(n,k,col='c'):
    z=d[k];y=np.where(z.w,z[col]-1,-1.);v=z[col]*z.pp-1
    if len(z)<40:return print(' ',n,len(z))
    print(f'  {n:34} {len(z):5} {100*y.mean():+6.2f} % ± {196*y.std()/len(z)**.5:4.1f} | clôture Pinnacle {100*np.nanmean(v):+.2f} % ± {196*np.nanstd(v)/len(z)**.5:.2f} | durée méd. {z.dur.median():.1f} h | '+' '.join(f'{a%100}:{100*y[z.an==a].mean():+.0f}({(z.an==a).sum()})' for a in np.unique(z.an)))
for m in('règle','Pinnacle seul'):
    k=d['mode']==m;L(m,k);L('  30 min plus tard',k,'c30');[L(f'  {a}-{b} h avant',k&(d.h>=a)&(d.h<b)) for a,b in((0,24),(24,168),(168,721))];L('  2015-2020',k&(d.an>=2015));[L('  '+b,k&(d.livre==b)) for b in d.livre.value_counts().index[:8]]
