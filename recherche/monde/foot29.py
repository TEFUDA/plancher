import pandas as pd,numpy as np,sys,re,unicodedata,glob,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/btb');from prep_f import power
x=pd.read_parquet('/home/claude/chasse/donnees/prets/foot_series_temps_2016-18.parquet')
for c in('compet','match','issue'):x[c]=x[c].astype(str)
x['deb']=pd.to_datetime(x.debut,errors='coerce');tz=x.releve.astype(str).str.extract(r'GMT([+-]\d+)')[0].astype(float);x['r']=pd.to_datetime(x.releve.astype(str).str[:19],errors='coerce')-pd.to_timedelta(tz.fillna(0),unit='h');print(len(x),x.compet.nunique(),tz.value_counts().to_dict(),x.cote.describe().round(2).to_dict())
x=x[x.compet.str.contains('winner')&x.deb.notna()&x.r.notna()&(x.cote>1)];g0=np.random.default_rng(0)
nn=lambda s:set(re.findall('[a-z0-9]+',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()))-{'fc','cf','sc','ac','de','club','city','united'}
f=glob.glob('/home/claude/chasse/donnees/brut/trang*/data/match_result.csv')[0];r=pd.read_csv(f);RS={}
for q in r.itertuples():RS.setdefault((str(q.date),str(q.time)[:5]),[]).append((nn(str(q.home)),nn(str(q.away)),q.HG,q.AG))
x['j']=x.deb.dt.date;u=x.groupby(['match','j']).deb.transform('max');x=x[x.deb==u];x=x.sort_values('r').drop_duplicates(['match','j','r','issue','livre_no']);x['compet']=x.groupby(['match','j']).compet.transform('first')
R=[];nm=tr=0
for (cp,mt,db),g in x.groupby(['compet','match','deb'],sort=False):
    if '-v-' not in mt:continue
    h,a=mt.split('-v-');h,a=nn(h),nn(a);I=g.issue.unique();im={}
    for i in I:
        s=nn(i);im[i]=2 if s=={'draw'} else 0 if len(s&h)>len(s&a) else 1 if len(s&a)>len(s&h) else None
    if sorted(str(v) for v in im.values())!=['0','1','2']:continue
    g=g[g.r<g.deb-pd.Timedelta(hours=1)]
    if g.livre_no.nunique()<8:continue
    T=np.sort(g.r.dt.floor('h').unique());B=g.livre_no.unique();C=np.full((len(T),len(B),3),np.nan);g=g.sort_values('r');C[np.searchsorted(T,g.r.dt.floor('h').values),pd.Series(range(len(B)),B)[g.livre_no].values,g.issue.map(im).values.astype(int)]=g.cote.values
    ix=np.maximum.accumulate(np.where(np.isfinite(C),np.arange(len(T))[:,None,None],-1),0);C=np.where(ix>=0,np.take_along_axis(C,np.maximum(ix,0),0),np.nan);s=C.reshape(-1,3);k=np.isfinite(s).all(1);m=(1/np.where(k[:,None],s,1)).sum(1);q=np.flatnonzero(k&(m>.98)&(m<1.25));F=np.full(s.shape,np.nan)
    if not len(q):continue
    F[q]=power(s[q]);F=F.reshape(C.shape);nm+=1;best=None
    for j in range(len(B)):
        o=[u for u in range(len(B)) if u!=j];med=np.nanmedian(F[:,o],1);n=np.isfinite(F[:,o,0]).sum(1);e=C[:,j]*med-1;w=(e>.02)&(e<.3)&(C[:,j]>=1.2)&(C[:,j]<=2.5)&np.isfinite(F[:,j])&(n>=7)[:,None]
        for t,i in zip(*np.nonzero(w)):
            if best is None or t<best[0] or t==best[0] and e[t,i]>best[3]:best=(t,j,i,e[t,i])
            break
    sc=next(((u,v) for hh,aa,u,v in RS.get((db.strftime('%Y-%m-%d'),db.strftime('%H:%M')),[]) if hh&h and aa&a),None);tr+=sc is not None
    if best is None:continue
    t,j,i,e=best;c=C[t,j,i];ap=np.flatnonzero(C[t:,j,i]<c*.99);t2=T[t+ap[0]] if len(ap) else np.datetime64(db);y=np.nan
    if sc:y=c-1 if (0 if sc[0]>sc[1] else 2 if sc[0]==sc[1] else 1)==i else -1.
    c1=C[min(t+1,len(T)-1),j,i];R.append((cp.split('/')[1],B[j],(np.datetime64(db)-T[t])/np.timedelta64(1,'h'),c,e,(t2-T[t])/np.timedelta64(1,'h'),np.nanmedian(F[-1,:,i]),c1,y,db.year))
d=pd.DataFrame(R,columns='lg livre h c e dur pf c1 y an'.split());d.to_pickle('foot29.pkl');print('matchs',nm,'résultats trouvés',tr)
def L(n,k,col='c'):
    z=d[k];v=(z[col]*z.pf-1).dropna();w=z.y.notna();y=np.where(z.y[w]>0,z[col][w]-1,-1.)
    if len(z)<40:return
    print(f'  {n:34} {len(z):5} | rendement {100*y.mean():+6.2f} % ± {196*y.std()/max(1,len(y))**.5:4.1f} ({len(y)}) | clôture {100*v.mean():+.2f} % ± {196*v.std()/len(v)**.5:.2f} | durée méd. {z.dur.median():.0f} h')
T_=d.c>0;L('règle, première occasion',T_);L('  cote au relevé suivant (~4 h)',T_,'c1');L('  encore là au relevé suivant',d.c1>=d.c*.99,'c1')
for a,b in((.02,.04),(.04,.07),(.07,.3)):L(f'écart {a:.0%}-{b:.0%}',(d.e>=a)&(d.e<b))
for a,b in((0,12),(12,48),(48,168),(168,9999)):L(f'{a}-{b} h avant',(d.h>=a)&(d.h<b))
[L('livre n° '+str(b),d.livre==b) for b in d.livre.value_counts().index[:12]];[L(b,d.lg==b) for b in d.lg.value_counts().index[:14]]
