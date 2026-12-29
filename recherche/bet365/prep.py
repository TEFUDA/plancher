import pandas as pd,numpy as np,gc
m=pd.read_parquet('matches.parquet');m['ko']=pd.to_datetime(m.kickoff_utc,utc=True).dt.tz_localize(None).values.astype('datetime64[s]').astype('int64');m=m[m.ft_home.notna()].reset_index(drop=True)
x=pd.read_parquet('odds_1x2.parquet',columns=['match_id','bookmaker','ts_utc','home','draw','away']);x['t']=pd.to_datetime(x.ts_utc,utc=True).dt.tz_localize(None).values.astype('datetime64[s]').astype('int64');del x['ts_utc'];x['b']=x.bookmaker.map({'Bet365':0,'Pinnacle':1,'SBOBET':2,'Singbet':3}).astype('int8');del x['bookmaker']
i=pd.Series(range(len(m)),m.match_id);x['m']=x.match_id.map(i);x=x[x.m.notna()];x['m']=x.m.astype('int32');del x['match_id'];x['av']=(m.ko.values[x.m.values]-x.t.values)/60;x=x[x.av>0].sort_values(['m','t','b'],kind='stable')
O=x[['home','draw','away']].values.astype('float32');s=(1/O).sum(1);ok=(O>1).all(1)&(s>.98)&(s<1.2);x,O=x[ok],O[ok]
P=np.empty(O.shape,'float32')
for a in range(0,len(O),500000):
    o=O[a:a+500000].astype(float);lo=np.full(len(o),.5);hi=np.full(len(o),2.5)
    for _ in range(26):k=(lo+hi)/2;g=((1/o)**k[:,None]).sum(1)>1;lo=np.where(g,k,lo);hi=np.where(g,hi,k)
    P[a:a+500000]=(1/o)**k[:,None]
np.savez('ev.npz',m=x.m.values,b=x.b.values,av=x.av.values.astype('float32'),O=O,P=P);m.to_pickle('m.pkl');print(len(x),len(m))
d=pd.DataFrame(dict(b=x.b.values,av=x.av.values,m=x.m.values,an=pd.to_datetime(m.kickoff_utc).dt.year.values[x.m.values]));l=d.groupby(['m','b']).agg(av=('av','min'),an=('an','first')).reset_index();print('dernière mise à jour avant le match, médiane en heures');print((l.pivot_table(index='an',columns='b',values='av',aggfunc='median')/60).round(1).to_string())
