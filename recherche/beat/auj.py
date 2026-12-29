import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
from prep_f import power
a=pd.read_pickle('/tmp/mince.pkl');a=a[a.FTHG.notna()].sort_values('date').reset_index(drop=True);N=lambda c:pd.to_numeric(a[c],errors='coerce').values.astype(float) if c in a else np.full(len(a),np.nan)
print(len(a),a.date.min(),a.date.max(),[c for c in a.columns if c.endswith('H') and len(c)<=6])
BK=[b for b in('B365','BW','IW','WH','VC','LB','GB','SB','SJ','BF','1XB','BV','CL','BMGM','BFD','BS') if b+'H' in a and b+'D' in a and b+'A' in a];X=np.stack([np.c_[N(b+'H'),N(b+'D'),N(b+'A')] for b in BK],1);mm=(1/X).sum(2);X[~((mm>.99)&(mm<1.2))]=np.nan
def dv(O):
    k=np.isfinite(O).all(1)&(O>1).all(1);R=np.full(O.shape,np.nan);R[k]=power(O[k]);return R
F=dv(X.reshape(-1,3)).reshape(X.shape);PS=np.c_[N('PSH'),N('PSD'),N('PSA')];m=(1/PS).sum(1);PS[~((m>1)&(m<1.1))]=np.nan;P=dv(PS);PC=dv(np.c_[N('PSCH'),N('PSCD'),N('PSCA')]);AV=dv(np.c_[N('AvgH'),N('AvgD'),N('AvgA')])
G=np.c_[a.FTHG>a.FTAG,a.FTHG==a.FTAG,a.FTHG<a.FTAG];an=pd.to_datetime(a.date).dt.year.values
def L(nom,C,ref,t,conf=None):
    e=C*ref-1;k=(C>=1.2)&(C<=2.5)&(e>t)&(e<.3)
    if conf is not None:k&=C*conf-1>t
    r,c=np.nonzero(k);y=np.where(G[r,c],C[r,c]-1,-1.);v=C[r,c]*PC[r,c]-1;q=an[r]
    if len(y)<60:return print(f'  {nom:44} {len(y)}')
    print(f'  {nom:44} {len(y):6} {100*y.mean():+5.1f} % ± {196*y.std()/len(y)**.5:4.1f} | clôture Pinnacle {100*np.nanmean(v):+5.1f} % | '+' '.join(f'{z%100}:{100*y[q==z].mean():+.0f}({(q==z).sum()})' for z in np.unique(q)))
nb=np.isfinite(F[:,:,0]).sum(1)
def autres(b):
    f=F.copy();f[:,b]=np.nan;m=np.nanmean(f,1);m[np.isfinite(f[:,:,0]).sum(1)<3]=np.nan;return m
print('meilleure cote parmi les bookmakers nommés');B=np.nanmax(X,1);bi=np.nanargmax(np.where(np.isfinite(X),X,0),1);rf=np.full(B.shape,np.nan)
for b in range(len(BK)):f=autres(b);k=bi==b;rf[k]=f[k]
for t in(.01,.02,.04):L(f'écart sur les autres > {t:.0%}',B,rf,t);L(f'  confirmé par Pinnacle',B,rf,t,P);L('  Pinnacle seul',B,P,t)
M=np.c_[N('MaxH'),N('MaxD'),N('MaxA')];
print('meilleure cote de tout le marché (Max)')
for t in(.02,.04):L(f'écart sur la moyenne > {t:.0%}',M,AV,t);L('  confirmé par Pinnacle',M,AV,t,P)
print('par bookmaker, confirmé par Pinnacle, > 2 %')
for b,z in enumerate(BK):L(z,X[:,b],autres(b),.02,P)
