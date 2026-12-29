import pandas as pd,numpy as np,sys,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/btb');from prep_f import power
a=pd.read_parquet('/home/claude/chasse/donnees/prets/afl_player_props_multilivres_2026.parquet')
for c in a.columns:
    if str(a[c].dtype)=='category':a[c]=a[c].astype(str)
print(len(a),list(a.columns));print(a.iloc[0].to_dict())
low={c.lower():c for c in a.columns};f=lambda *n:next(low[k] for k in n if k in low)
E,BK,MK,PL,OU,PR,PT,SN=f('event_id'),f('bookmaker'),f('market'),f('player'),f('outcome_name'),f('price'),f('point'),f('snapshot_utc');ST=f('commence_time')
print(a[MK].value_counts().head(12).to_dict(),a[OU].value_counts().head(6).to_dict(),a[BK].value_counts().to_dict(),a[SN].nunique(),a[E].nunique())
a=a[a[OU].isin(['Over','Under'])];a['s']=(a[OU]=='Under').astype(int);a['sn']=pd.to_datetime(a[SN].str.slice(0,15).str.replace('_',''),format='%Y%m%d%H%M%S',utc=True);a[PR]=a[PR].astype(float);a['st']=pd.to_datetime(a[ST],utc=True,errors='coerce');a=a[a.sn<a.st]
W=a.pivot_table(index=[E,MK,PL,PT,'sn','st'],columns=['s',BK],values=PR,aggfunc='first');B=W[0].columns.intersection(W[1].columns).tolist() if 1 in W.columns.get_level_values(0) else [];print('lignes avec plus et moins',len(W),B)
if not B:sys.exit()
A=np.stack([W[0][B].values,W[1][B].values],2).astype(float);s=A.reshape(-1,2);k=np.isfinite(s).all(1);m=(1/np.where(k[:,None],s,1)).sum(1);g=np.flatnonzero(k&(m>.98)&(m<1.25));F=np.full(s.shape,np.nan);F[g]=power(np.c_[s[g],np.full(len(g),1e9)])[:,:2];F=F.reshape(A.shape);A[~np.isfinite(F)]=np.nan;I=W.index.to_frame(index=False);I.columns=['ev','mk','pl','pt','sn','st'];n=np.isfinite(F[:,:,0]).sum(1);print('livres par ligne',pd.Series(n).value_counts().sort_index().to_dict(),'marge',round(100*(np.nanmean((1/A).sum(2)[np.isfinite(A).all(2)])-1),1))
T=np.nanmedian(F,1);I['r']=range(len(I));der=I.sort_values('sn').groupby(['ev','mk','pl','pt']).r.last();R=[]
for mini in(2,3):
    R=[]
    for j,b in enumerate(B):
        o=[u for u in range(len(B)) if u!=j];med=np.nanmedian(F[:,o],1);nb=np.isfinite(F[:,o,0]).sum(1);e=A[:,j]*med-1
        for s_ in(0,1):w=np.flatnonzero((e[:,s_]>.02)&(e[:,s_]<.3)&(nb>=mini)&(A[:,j,s_]>=1.2)&(A[:,j,s_]<=2.5));R.append(pd.DataFrame(dict(r=w,b=b,s=s_,c=A[w,j,s_],e=e[w,s_])))
    R=pd.concat(R).merge(I,on='r').sort_values(['sn','e'],ascending=[True,False]).drop_duplicates(['ev','mk','pl']);l=der.reindex(pd.MultiIndex.from_frame(R[['ev','mk','pl','pt']])).values;R['pf']=[T[int(q)][s] if q!=r else np.nan for q,s,r in zip(l,R.s,R.r)];v=(R.c*R.pf-1).dropna();cl=v.groupby(R.loc[v.index,'ev']).mean()
    print(f'au moins {mini} autres livres :',len(R),'occasions sur',R.ev.nunique(),'matchs ; avance au dernier relevé',round(100*v.mean(),2),'% ±',round(196*cl.std()/max(1,len(cl))**.5,2),f'({len(v)})');print(R.groupby('b').size().to_dict(),R.groupby('mk').size().sort_values(ascending=False).head(6).to_dict())
