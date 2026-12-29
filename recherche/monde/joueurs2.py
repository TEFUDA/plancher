import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
a=pd.read_parquet('/home/claude/chasse/donnees/prets/afl_player_props_multilivres_2026.parquet',columns=['event_id','commence_time','bookmaker','market','player','price','point','snapshot_utc'])
for c in a.columns:a[c]=a[c].astype(str)
a=a[a.market=='player_disposals_over'];a['c']=a.price.astype(float);a['sn']=pd.to_datetime(a.snapshot_utc.str.slice(0,15).str.replace('_',''),format='%Y%m%d%H%M%S',utc=True);a=a[a.sn<pd.to_datetime(a.commence_time,utc=True)]
W=a.pivot_table(index=['event_id','player','point','sn'],columns='bookmaker',values='c',aggfunc='first');A=W.values;I=W.index.to_frame(index=False);n=np.isfinite(A).sum(1);med=np.nanmedian(A,1);I['r']=range(len(I));l=I.sort_values('sn').groupby(['event_id','player','point']).r.last();R=[]
for j,b in enumerate(W.columns):
    o=np.delete(A,j,1);nb=np.isfinite(o).sum(1);md=np.where(nb>=4,np.nanmedian(o,1),np.nan);e=A[:,j]/md-1;w=np.flatnonzero((e>.08)&(e<.4)&(A[:,j]>=1.2)&(A[:,j]<=2.5));R.append(pd.DataFrame(dict(r=w,b=b,c=A[w,j],e=e[w],md=md[w])))
R=pd.concat(R).merge(I,on='r').sort_values(['sn','e'],ascending=[True,False]).drop_duplicates(['event_id','player']).reset_index(drop=True);q=l.reindex(pd.MultiIndex.from_frame(R[['event_id','player','point']])).values.astype(int);f=np.where(q!=R.r.values,med[q],np.nan);ok=np.isfinite(f)
print('matchs',I.event_id.nunique(),'lignes',len(I),'livres médians',np.median(n));print('cotes > 8 % au-dessus des autres :',len(R),'; par match',round(len(R)/I.event_id.nunique(),1),'; suivies plus tard',ok.sum());print('au départ',round(100*(R.c[ok]/R.md[ok]-1).mean(),1),'% ; face à la médiane finale',round(100*(R.c.values[ok]/f[ok]-1).mean(),1),'%');print(R.b.value_counts().to_dict())
