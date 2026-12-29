# R1 rejouee sur les cotes horodatees de 11 livres, 2015 a mars 2020 : jouable ou pas, et combien de temps ? Marche en avant.
import sys;sys.path.insert(0,'/home/claude/chasse/combat')
from variables import *;import unicodedata,re,warnings;warnings.filterwarnings('ignore')
s=pd.read_parquet('../donnees/prets/mma_ufc_series_temps_multilivres_2007-20.parquet');s=s[s.betsite!='meanodds']
k=lambda n:re.sub('[^a-z]','',unicodedata.normalize('NFKD',str(n)).encode('ascii','ignore').decode().lower())
d=charge('ufc_train.pkl');X=variables(d);sd=X.std();cl=lambda p:np.clip(p,.03,.97);LO=lg(cl(d.PO.values));LC=lg(cl(d.PC.values));Z=(X/sd).values;an=d.an.values
e=s.groupby(['event_id','combattant'],observed=True).ts.max().reset_index();e['k']=e.combattant.map(k);d['k']=d.name.map(k)
j=d[(an>=2014)&(an<=2020)][['fight','id','opp','k','date','an','y','M','PC','PO','O']].merge(e,on='k');j=j[(j.date-j.ts).dt.days.between(-2,6)].drop_duplicates(['fight','id'])
S={(a,b):g for (a,b),g in s[s.event_id.isin(j.event_id)].sort_values('ts').groupby(['event_id','combattant'],observed=True)}
idx={(f,i):n for n,(f,i) in enumerate(zip(d.fight,d.id))};J={(r.fight,r.id):r for r in j.itertuples()}
COEF={}
for z in range(2015,2021):
    tr=an<z;A=np.column_stack([LO,Z])[tr];COEF[z]=np.linalg.solve(A.T@A+20*np.eye(A.shape[1]),A.T@(LC-LO)[tr])
H=[0,1/6,1,6,24,72,168];R=[]
for (f,i),r in J.items():
    if i>r.opp or (f,r.opp) not in J:continue
    q=J[f,r.opp];A=S[r.event_id,r.combattant];B=S[q.event_id,q.combattant];P={}
    for b in set(A.betsite)&set(B.betsite):
        a,c=A[A.betsite==b],B[B.betsite==b];t=pd.concat([a.set_index('ts').d.groupby(level=0).last(),c.set_index('ts').d.groupby(level=0).last()],axis=1).ffill().dropna()
        if len(t):P[b]=(t.index.values,t.iloc[:,0].values,t.iloc[:,1].values)
    if not P:continue
    T0=min(v[0][0] for v in P.values());Tf=max(v[0][-1] for v in P.values());n=idx[f,i]
    def photo(T):
        o={}
        for b,(t,a,c) in P.items():
            g=np.searchsorted(t,T,'right')-1
            if g>=0 and .99<1/a[g]+1/c[g]<1.15:o[b]=(a[g],c[g])
        return o
    fin=photo(Tf);pf=np.median([(1/a)/(1/a+1/c) for a,c in fin.values()]) if fin else np.nan
    ouv=sorted(P,key=lambda b:P[b][0][0]);T3=P[ouv[2]][0][0] if len(ouv)>2 else None
    for nom,T in [(h,T0+np.timedelta64(int(h*60),'m')) for h in H]+[('3 livres',T3),('veille',Tf-np.timedelta64(24,'h')),('fin',Tf)]:
        if T is None or T>Tf or T<T0:continue
        o=photo(T)
        if not o:continue
        p0=np.median([(1/a)/(1/a+1/c) for a,c in o.values()]);l=lg(cl(p0));co=COEF.get(r.an)
        base=dict(f=f,an=r.an,nom=nom,p0=p0,pf=pf,n=n,nb=len(o),a=max(v[0] for v in o.values()),c=max(v[1] for v in o.values()),y=r.y,av=(Tf-T)/np.timedelta64(1,'h'),PO=r.PO,PC=r.PC,la=max(o,key=lambda b:o[b][0]),lc=max(o,key=lambda b:o[b][1]))
        if co is not None:base['l1']=l+co[0]*l+Z[n]@co[1:]
        # duree : la meilleure cote de chaque cote, combien de temps reste-t-elle prenable chez un livre quelconque
        for cc,(ii,best) in dict(a=(1,base['a']),c=(2,base['c'])).items():
            fi=T
            for b,v in P.items():
                g=np.searchsorted(v[0],T,'right')-1
                if g>=0 and v[ii][g]>=best*.98:
                    u=g
                    while u<len(v[0]) and v[ii][u]>=best*.98:u+=1
                    fi=max(fi,v[0][u] if u<len(v[0]) else Tf)
            base['v'+cc]=(fi-T)/np.timedelta64(1,'h')
        R.append(base)
R=pd.DataFrame(R);R.to_pickle('/home/claude/deux/R.pkl');pd.to_pickle((Z,list(X),sd),'/home/claude/deux/Z.pkl')
print('combats',R.f.nunique(),'heures entre ouverture et fin, mediane',R[R.nom==0].av.median())
