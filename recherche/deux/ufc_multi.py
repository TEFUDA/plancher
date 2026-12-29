# R1 aux ouvertures de plusieurs livres (FightOdds), 2015-2024, coefficients appris seulement sur les annees d'avant
import sys,re,unicodedata,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/chasse/combat')
from variables import *
k=lambda n:re.sub('[^a-z]','',unicodedata.normalize('NFKD',str(n)).encode('ascii','ignore').decode().lower())
d=charge('/home/claude/chasse/combat/ufc_train.pkl');X=variables(d);sd=X.std();cl=lambda p:np.clip(p,.03,.97);LO=lg(cl(d.PO.values));LC=lg(cl(d.PC.values));Z=(X/sd).values;an=d.an.values
x=pd.read_parquet('/home/claude/chasse/donnees/prets/mma_ufc_ouv_clot_multilivres.parquet');x['date']=pd.to_datetime(x.date);x['k1']=x.c1.map(k);x['k2']=x.c2.map(k)
D={}
for n,(a,b,t) in enumerate(zip(d.name.map(k),d.o_name.map(k),d.date)):D[a,b,t.year]=D.get((a,b,t.year),[])+[(t,n)]
def R(col):
    B=[];T=[]
    for (bo),g in x.groupby('bout_id'):
        r=g.iloc[0];c=[n for t,n in D.get((r.k1,r.k2,r.date.year),[]) if abs((t-r.date).days)<=3]
        if not c or r.date.year<2015:continue
        n=c[0];a,b=g[f'd1_{col}'].values,g[f'd2_{col}'].values;m=1/a+1/b;q=(m>.99)&(m<1.15);
        if q.sum()<3:continue
        liv=g.livre.values[q];a,b=a[q],b[q];p0=np.median((1/a)/(1/a+1/b));A=np.column_stack([LO,Z])[an<r.date.year]
        if r.date.year not in C:C[r.date.year]=np.linalg.solve(A.T@A+20*np.eye(A.shape[1]),A.T@(LC-LO)[an<r.date.year])
        co=C[r.date.year];l=lg(cl(p0));p=1/(1+np.exp(-(l+co[0]*l+Z[n]@co[1:])));a2,b2=g.d1_current.values,g.d2_current.values;w=(1/a2)/(1/a2+1/b2);pf=np.nanmedian(w)
        for s,pp,o,y,f,q0 in((1,p,a.max(),d.y.values[n],pf,p0),(0,1-p,b.max(),1-d.y.values[n],1-pf,1-p0)):
            e=dict(an=r.date.year,o=o,g=o-1 if y==1 else -1.,av=o*f-1,q=q0,e=pp*o-1);T.append(e)
            if pp*o>1.02:B.append(e)
    return pd.DataFrame(B),pd.DataFrame(T)
C={}
def li(n,b):print(f'{n:26} {len(b):5} {100*b.g.mean():+6.1f} ± {196*b.g.std()/len(b)**.5:4.1f} | avance {100*b.av.mean():+5.1f} ± {196*b.av.std()/len(b)**.5:3.1f} | cote {b.o.mean():.2f}')
for col in('open','current'):
    b,t=R(col);print('==',col);li('modele',b);li('temoin, tout',t);kk=lambda z:np.digitize(z.q,np.arange(0,1.01,.05));print('  temoin meme cote',round(100*pd.Series(kk(b)).map(t.groupby(kk(t)).g.mean()).mean(),1))
    li('  outsiders',b[b.q<.5]);li('  favoris',b[b.q>=.5]);li('  2020-24 (apres les series)',b[b.an>=2020]);li('  gain annonce >5 %',b[b.e>.05])
    for z in sorted(b.an.unique()):li('  '+str(z),b[b.an==z])
