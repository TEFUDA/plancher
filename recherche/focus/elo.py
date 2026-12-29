import pandas as pd,numpy as np,lightgbm as lgb,warnings;warnings.filterwarnings('ignore')
from collections import defaultdict
x=pd.read_parquet('/home/claude/chasse/donnees/prets/tennis_ouv_clot_2021-26.parquet');x['d']=pd.to_datetime(x.date);x=x[x.gagne1.notna()&x.joueur1_id.notna()&x.joueur2_id.notna()].sort_values('d').reset_index(drop=True);print('joueur 1 gagne',round(x.gagne1.mean(),3))
E=defaultdict(lambda:1500.);ES=defaultdict(lambda:1500.);N=defaultdict(int);D=defaultdict(list);W=defaultdict(list);H=defaultdict(int);R=np.zeros((len(x),17),'float32');jour=None;att=[]
def maj():
    for a,b,g,s in att:
        for T,ka,kb in((E,a,b),(ES,(a,s),(b,s))):
            p=1/(1+10**((T[kb]-T[ka])/400));k=250/(N[a]+5)**.4;k2=250/(N[b]+5)**.4;T[ka]+=k*(g-p);T[kb]-=k2*(g-p)
        N[a]+=1;N[b]+=1;D[a].append(jour);D[b].append(jour);W[a].append(g);W[b].append(1-g);H[a,b]+=1 if g else -1
    att.clear()
for i,r in enumerate(x[['d','joueur1_id','joueur2_id','gagne1','surface']].itertuples(index=False)):
    j=r.d.floor('D')
    if j!=jour:
        if jour is not None:maj()
        jour=j
    a,b,s=r.joueur1_id,r.joueur2_id,r.surface;f=[E[a]-E[b],ES[a,s]-ES[b,s],N[a],N[b]]
    for q in(a,b):
        L=D[q];f+=[min(120,(j-L[-1]).days) if L else 120,sum((j-t).days<=3 for t in L[-6:]),sum((j-t).days<=14 for t in L[-15:]),np.mean(W[q][-10:]) if L else .5]
    f+=[H[a,b]-H[b,a],E[a],E[b],0,0];R[i]=f[:17];att.append((a,b,r.gagne1,s))
F=pd.DataFrame(R,columns='elo elos na nb ra t3a t14a fa rb t3b t14b fb h2h ea eb z1 z2'.split());y=x
import sys;sys.path.insert(0,"/home/claude/btb");from prep_f import power
def dv(a,b):
    O=np.c_[a,b,np.full(len(a),1e9)];s=1/a+1/b;k=(a>1)&(b>1)&(s>1)&(s<1.12);P=np.full((len(a),2),np.nan);P[k]=power(O[k])[:,:2];return P
c=lambda n:pd.to_numeric(x[n],errors='coerce').values.astype(float)
O=np.c_[c('cote1_ouverture'),c('cote2_ouverture')];C=np.c_[c('cote1_cloture'),c('cote2_cloture')];po,pc=dv(*O.T),dv(*C.T);lo=lambda p:np.log(p/(1-p));sg=lambda z:1/(1+np.exp(-z))
F['lpo']=lo(po[:,0]);F['cat']=x.categorie.astype('category').cat.codes;F['wta']=(x.genre=='wta').astype(int);F['surf']=x.surface.astype('category').cat.codes;F['marge']=(1/O).sum(1);F['ecart']=F.elo/174-F.lpo;an=x.d.dt.year.values;g=x.gagne1.values;ok=np.isfinite(F.lpo.values)
cible=lo(pc[:,0])-lo(po[:,0]);RES=[]
for q in(2024,2025,2026):
    tr=ok&np.isfinite(cible)&(an<q)&(an>=2022);te=ok&(an==q);pr=np.zeros(te.sum())
    # symétrie : on apprend dans les deux sens
    def ret(Z):
        Z=Z.copy();a='elo elos h2h lpo ecart'.split();Z[a]=-Z[a]
        for u,v in(('na','nb'),('ra','rb'),('t3a','t3b'),('t14a','t14b'),('fa','fb'),('ea','eb')):Z[[u,v]]=Z[[v,u]].values
        return Z
    X=pd.concat([F[tr],ret(F[tr])]);Y=np.r_[cible[tr],-cible[tr]];m=lgb.train(dict(objective='huber',alpha=.3,learning_rate=.05,num_leaves=31,min_data_in_leaf=500,feature_fraction=.7,bagging_fraction=.6,bagging_freq=1,lambda_l2=20,verbosity=-1,num_threads=2,seed=1),lgb.Dataset(X,np.clip(Y,-1,1)),250);d=(m.predict(F[te])-m.predict(ret(F[te])))/2
    P=sg(F.lpo.values[te]+d);RES.append(pd.DataFrame(dict(an=q,p=P,po=po[te,0],pc=pc[te,0],o1=O[te,0],o2=O[te,1],c1=C[te,0],c2=C[te,1],g=g[te],cat=x.categorie.values[te])));v=np.isfinite(pc[te,0]);print(q,'lien mouvement prévu/réel',round(np.corrcoef(d[v],cible[te][v])[0,1],3))
r=pd.concat(RES);print([a for a,_ in sorted(zip(X.columns,m.feature_importance('gain')),key=lambda z:-z[1])[:8]])
def T(nom,k,cl=False):
    s1=r.p*r.o1-1;s2=(1-r.p)*r.o2-1;s=np.where(s1>s2,1,0);e=np.maximum(s1,s2);o=np.where(s==1,r.c1 if cl else r.o1,r.c2 if cl else r.o2);k=k(e)&np.isfinite(o)&(o>1);w=np.where(s==1,r.g==1,r.g==0);y=np.where(w,o-1,-1.)[k];pcs=np.where(s==1,r.pc,1-r.pc)[k];v=o[k]*pcs-1;a=r.an.values[k]
    if len(y)<80:return print(f'  {nom:44} {len(y)}')
    print(f'  {nom:44} {len(y):6} {100*y.mean():+6.2f} % ± {196*y.std()/len(y)**.5:4.2f} | clôture {100*np.nanmean(v):+.2f} % | '+' '.join(f'{q}:{100*y[a==q].mean():+.1f}' for q in np.unique(a)))
for t in(0,.02,.04,.06):T(f'cote d’ouverture, gain prévu > {t:.0%}',lambda e:e>t);T(f'  même pari pris à la clôture',lambda e:e>t,True)
for cat in('Challenger','ITF','Main tour','Grand Chelem'):T(f'{cat}, > 2 %',lambda e:(e>.02)&(r.cat==cat).values)
r.to_pickle('elo.pkl')
