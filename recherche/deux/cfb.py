import pandas as pd,numpy as np,json
P='/home/claude/chasse/donnees/prets/'
r=pd.read_parquet(P+'resultats_us_2024-27.parquet');print(r.lg.value_counts().to_dict())
x=pd.read_parquet(P+'instantanes5min_ncaaf_2025-26.parquet');x=x[x.avant]
r=r[r.lg.astype(str).str.contains('ncaaf|cfb|college-football')].copy()
G=x.drop_duplicates('match_id')[['match_id','debut','dom','ext']].astype({'dom':str,'ext':str})
r['j']=(r.debut_r-pd.Timedelta(hours=9)).dt.date;G['j']=(G.debut-pd.Timedelta(hours=9)).dt.date
m=G.merge(r[['dom','ext','j','sdom','sext']],on=['dom','ext','j'],how='left');print('matchs',len(G),'avec score',m.sdom.notna().sum(),'jour max score',r.debut_r.max())
inv=G.merge(r.rename(columns={'dom':'ext','ext':'dom'})[['dom','ext','j','sdom','sext']],on=['dom','ext','j']);print('inverses',len(inv))
print('non trouves',m[m.sdom.isna()][['debut','dom','ext']].sample(12,random_state=1).to_string())
m=m[m.sdom.notna()].drop_duplicates('match_id').set_index('match_id');m['tot']=m.sdom+m.sext;m.to_pickle('m.pkl')
x['match_id']=x.match_id.astype(str);x['livre']=x.livre.astype(str);x['marche']=x.marche.astype(str);x['issue']=x.issue.astype(str)
v=x[['match_id','livre','vu']].drop_duplicates();t=x[x.marche=='totals'][['match_id','livre','issue','ligne','prix_us','vu']]
t['c']=np.where(t.prix_us>0,1+t.prix_us/100,1+100/t.prix_us.abs());print(t.issue.value_counts().to_dict());print('ecart mediane entre 2 changements (min)',v.sort_values('vu').groupby(['match_id','livre']).vu.diff().median())
t=t[t.match_id.isin(m.index)];v=v[v.match_id.isin(m.index)];t.to_pickle('t.pkl');v.to_pickle('v.pkl')
