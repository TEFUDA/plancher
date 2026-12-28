"""Football : modèle multi-paramètres, apprentissage sur les saisons passées, paris sur la suivante."""
import warnings;warnings.filterwarnings('ignore')
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
from foot2 import *;import time
from sklearn.ensemble import HistGradientBoostingClassifier as GB
from sklearn.linear_model import LogisticRegression
a=pd.read_pickle('/tmp/mince.pkl');K=['date','saison','ligue','HomeTeam','AwayTeam','FTR','FTHG','FTAG','HS','AS','HST','AST','HC','AC','HR','AR','PSCH','PSCD','PSCA','PSH','PSD','PSA']+[b+x for b in BK for x in'HDA'];a=a[[c for c in K if c in a]][a.saison>=2004].sort_values('date',kind='stable').reset_index(drop=True)
num=lambda c:pd.to_numeric(a[c],errors='coerce') if c in a else pd.Series(np.nan,index=a.index)
a['y']=a.FTR.map({'H':0,'D':1,'A':2}).astype(int)
S_=dict(bp=('FTHG','FTAG'),ti=('HS','AS'),tc=('HST','AST'),co=('HC','AC'),ro=('HR','AR'))
rows=[]
for dom in(1,0):
    d=pd.DataFrame(dict(i=a.index,eq=a.ligue.str[:3]+a[('HomeTeam' if dom else 'AwayTeam')].astype(str),date=a.date,dom=dom,pts=np.where(a.y==1,1,np.where((a.y==0)==bool(dom),3,0))))
    for k,(h,w) in S_.items():
        H,W=num(h),num(w);d[k+'_p']=H if dom else W;d[k+'_c']=W if dom else H
    rows.append(d)
L=pd.concat(rows).sort_values(['date','i'],kind='stable').reset_index(drop=True);cols=['pts']+[k+s for k in S_ for s in('_p','_c')]
def roule(V,gr,n,mini=3):
    """Moyenne des n matchs PRECEDENTS de chaque équipe (jamais le match en cours)."""
    o=np.argsort(gr,kind='stable');g=gr[o];v=V[o].astype(float);k=~np.isnan(v);cs=np.r_[np.zeros((1,v.shape[1])),np.cumsum(np.where(k,v,0),0)];cn=np.r_[np.zeros((1,v.shape[1])),np.cumsum(k,0)]
    deb=np.r_[True,g[1:]!=g[:-1]];st=np.maximum.accumulate(np.where(deb,np.arange(len(g)),0));i=np.arange(len(g));j=np.maximum(st,i-n);N=cn[i]-cn[j];r=np.where(N>=mini,(cs[i]-cs[j])/np.maximum(N,1),np.nan)
    out=np.empty_like(r);out[o]=r;return out
eq=pd.factorize(L['eq'])[0];V=L[cols].values.astype(float);F=pd.DataFrame(index=L.index)
for n in(5,20):
    r=roule(V,eq,n)
    for k,c in enumerate(cols):F[f'{c}{n}']=r[:,k]
F['lieu10']=roule(L[['pts']].values,eq*2+L.dom.values,10)[:,0]
o=np.argsort(eq,kind='stable');dj=(L.date.values.astype('datetime64[D]').astype(float))[o];d_=np.r_[np.nan,np.diff(dj)];d_[np.r_[True,eq[o][1:]!=eq[o][:-1]]]=np.nan;x_=np.empty(len(o));x_[o]=np.minimum(d_,30);F['repos']=x_
F['i']=L.i.values;F['dom']=L.dom.values
h=F[F.dom==1].set_index('i').drop(columns='dom').add_prefix('h_');w=F[F.dom==0].set_index('i').drop(columns='dom').add_prefix('a_')
h=h.astype('float32');w=w.astype('float32');del F,L;X=h.join(w);X=X.loc[a.index]
for c in list(h.columns):X['d'+c[1:]]=X[c]-X['a'+c[1:]]
# Elo avec écart de buts
R={};E=np.zeros(len(a));gd=(num('FTHG')-num('FTAG')).fillna(0).values;hh=(a.ligue.str[:3]+a.HomeTeam.astype(str)).values;ww=(a.ligue.str[:3]+a.AwayTeam.astype(str)).values
for i in range(len(a)):
    x=R.get(hh[i],1500)-R.get(ww[i],1500);E[i]=x;p=1/(1+10**(-(x+65)/400));s=1 if gd[i]>0 else .5 if gd[i]==0 else 0;k=18*np.log(abs(gd[i])+1.7)
    R[hh[i]]=R.get(hh[i],1500)+k*(s-p);R[ww[i]]=R.get(ww[i],1500)-k*(s-p)
X['elo']=E;X['ligue']=a.ligue.astype('category').cat.codes;X['mois']=a.date.dt.month
def juste(cols):
    if not all(c in a for c in cols):return np.full((len(a),3),np.nan)
    O=np.c_[tuple(num(c) for c in cols)].astype(float);m=(1/O).sum(1);ok=(O>1).all(1)&(m>1)&(m<1.2);f=np.full(O.shape,np.nan);f[ok]=dv(O[ok]);return f
P=juste(['PSH','PSD','PSA']);B=juste(['B365H','B365D','B365A']);PC=juste(['PSCH','PSCD','PSCA'])
MK=np.where(np.isnan(P),B,P);ok=~np.isnan(MK).any(1);lm=np.log(np.clip(MK,1e-6,1));XM=X.copy()
XM['m1']=lm[:,0]-lm[:,1];XM['m2']=lm[:,2]-lm[:,1]
O=np.full((len(a),3),0.)
for b in BK:
    if b+'H' in a:
        o=np.c_[tuple(num(b+x) for x in'HDA')].astype(float);mm=(1/o).sum(1);g=(o>1).all(1)&(mm>.99)&(mm<1.2);O[g]=np.maximum(O[g],o[g])
y=a.y.values;s=a.saison.values;res={k:np.full((len(a),3),np.nan) for k in('sans cotes','avec cotes','regression avec cotes')}
print('mem',__import__('resource').getrusage(0).ru_maxrss//1024,flush=True);print('paramètres',XM.shape[1],'matchs',len(a));t0=time.time()
key=['delo'] if 'delo' in X else ['elo']
rf=['m1','m2','elo','d_pts20','d_tc_p20','d_tc_c20','d_ti_p20','d_ti_c20','d_bp_p5','d_bp_c5','d_lieu10','d_repos'];Z=XM[rf].fillna(0);Z=(Z-Z.mean())/Z.std()
for q in range(2014,2026):
    tr=ok&(s<q);te=ok&(s==q)
    kw=dict(max_iter=130,learning_rate=.04,min_samples_leaf=300,max_leaf_nodes=15,l2_regularization=10,random_state=0)
    res['sans cotes'][te]=GB(**kw).fit(X[tr],y[tr]).predict_proba(X[te]);res['avec cotes'][te]=GB(**kw).fit(XM[tr],y[tr]).predict_proba(XM[te])
    res['regression avec cotes'][te]=LogisticRegression(C=.1,max_iter=300).fit(Z[tr],y[tr]).predict_proba(Z[te])
print('temps',round(time.time()-t0))
T=ok&(s>=2014)&~np.isnan(P).any(1);ix=np.where(T)[0];LL=lambda p:-np.log(np.clip(p[ix,y[ix]],1e-9,1)).mean()
print('matchs testés',len(ix));out={'matchs':len(ix),'params':XM.shape[1],'ll':{}}
for n,p in(('Marché (Pinnacle)',MK),('Marché à la clôture',np.where(np.isnan(PC),MK,PC)),*res.items()):
    out['ll'][n]=(round(LL(p),4),round(100*(p[ix].argmax(1)==y[ix]).mean(),1));print(n,out['ll'][n])
fr=lambda m:1/(MK*(1+m))                      # cote d'un bookmaker à marge m, marge répartie en proportion
def paris(p,O,seuil,cmax=99):
    e=p*O-1;e[O>cmax]=-9;j=e[ix].argmax(1);v=e[ix,j];k=v>seuil;i=ix[k];j=j[k];g=y[i]==j;o=O[i,j];r=np.where(g,o-1,-1)
    return (len(r),round(100*g.mean(),1),round(100*r.mean(),1),round(196*r.std()/max(1,len(r))**.5,1)) if len(r)>20 else (len(r),)
for n,p in res.items():
    for no,Q in(('meilleure cote étrangère',O.copy()),('cote type Betclic (8,5 %)',fr(.085)),('cote type Winamax (11,5 %)',fr(.115))):
        for se in(.02,.05,.10):print(f'{n:22} {no:28} écart>{se}',paris(p,Q,se),'cote<=3',paris(p,Q,se,3));out[f'{n}|{no}|{se}']=paris(p,Q,se)
print('REUSSITE ELEVEE : favoris, cote type Betclic');out['fav']=[]
p=MK[ix].max(1);j=MK[ix].argmax(1);g=y[ix]==j;o=fr(.085)[ix,j]
for lo,hi in((.4,.5),(.5,.6),(.6,.7),(.7,.8),(.8,1)):
    k=(p>=lo)&(p<hi);r=np.where(g[k],o[k]-1,-1);z=(lo,int(k.sum()),round(100*g[k].mean(),1),round(o[k].mean(),2),round(100*r.mean(),1));out['fav'].append(z);print('  ',z)
json.dump(out,open('/tmp/complet.json','w'),default=float)
