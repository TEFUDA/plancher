import sys;sys.path.insert(0,'/home/claude/plancher/recherche')
from foot import *
K=['HomeTeam','AwayTeam','FTR','Date']+['FTHG','FTAG','HS','AS','HST','AST','HC','AC','HR','AR','PSCH','PSCD','PSCA','PSH','PSD','PSA']+[b+x for b in BK for x in'HDA'];L=[]
for f in sorted(glob.glob(F+'*/season-*.csv')):
    s=int(f[-8:-6])
    if not 4<=s<=50:continue
    t=open(f,'rb').read().decode('utf-8-sig','replace');d=pd.read_csv(io.StringIO(t),on_bad_lines='skip',low_memory=False,usecols=lambda c:str(c).strip().lstrip('ï»¿') in K);d.columns=[str(c).strip().lstrip('ï»¿') for c in d]
    for c in d.columns:
        if c not in K[:4]:d[c]=pd.to_numeric(d[c],errors='coerce').astype('float32')
    d['saison']=2000+s;d['ligue']=os.path.basename(os.path.dirname(f));L.append(d.dropna(subset=['HomeTeam','FTR']))
a=pd.concat(L,ignore_index=True);a['date']=pd.to_datetime(a.Date,dayfirst=True,format='mixed',errors='coerce')
a=a[a.date.notna()&a.FTR.isin(list('HDA'))].drop_duplicates(['date','ligue','HomeTeam','AwayTeam']).drop(columns='Date');a.to_pickle('/tmp/mince.pkl');print(a.shape,a.memory_usage(deep=True).sum()/1e6)
