# Football coupé au 23/07/2025 : après cette date, les cotes Pinnacle de la source ne sont plus fiables.
"""Prépare les matchs de 6 sports : prix réel, cote française reconstituée (marge 8,5 %), juste prix, résultat."""
import warnings;warnings.filterwarnings('ignore')
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
from foot2 import *;import json
def francais(p,m=1.085):
    """Cote à marge m, répartie comme le font les bookmakers : plus lourde sur les outsiders (méthode puissance inverse)."""
    lo=np.full(len(p),.3);hi=np.ones(len(p));q=np.where(p>0,p,0)
    for _ in range(40):
        k=(lo+hi)/2;g=np.where(q>0,np.maximum(q,1e-12)**k[:,None],0).sum(1)>m;lo=np.where(g,k,lo);hi=np.where(g,hi,k)
    return np.where(q>0,1/np.maximum(q,1e-12)**k[:,None],0)
def ecrire(nom,date,sais,prix,p,win):
    """prix, p, win : (n,3) ; colonne 1 = nul (0 si le sport n'en a pas)"""
    o=np.lexsort((pd.to_datetime(date).values,np.asarray(sais)));fr=francais(p);fr=np.where(fr>1.01,fr,0)
    A=np.c_[np.asarray(sais)[o],prix[o],fr[o],p[o],win[o]].astype('float32');A.tofile(f'/home/claude/evo/{nom}.bin');print(nom,len(A),int(A[0,0]),int(A[-1,0]))
a=pd.read_pickle('/tmp/mince.pkl');a=a[a.date<'2025-07-23'].reset_index(drop=True)  ;num=lambda c:pd.to_numeric(a[c],errors='coerce')
P=np.c_[num('PSH'),num('PSD'),num('PSA')].astype(float);m=(1/P).sum(1);ok=(P>1).all(1)&(m>1)&(m<1.1);O=np.zeros((len(a),3))
for b in BK:
    if b+'H' in a:
        o=np.c_[tuple(num(b+x) for x in'HDA')].astype(float);mm=(1/o).sum(1);g=(o>1).all(1)&(mm>.99)&(mm<1.2);O[g]=np.maximum(O[g],o[g])
i=ok&(O>1).all(1);p=dv(P[i]);y=a.FTR.values[i];ecrire('Soccer',a.date[i],a.saison[i],O[i],p,np.c_[y=='H',y=='D',y=='A'])
t=tennis();t=t[(t.PSW>1)&(t.PSL>1)] if 'PSW' in t else t
for c in('PSW','PSL'):t[c]=pd.to_numeric(t[c],errors='coerce')
m=1/t.PSW+1/t.PSL;t=t[(m>1)&(m<1.08)].reset_index(drop=True);W=np.zeros((len(t),2))
for k in('B365','CB','EX','LB','UB','SJ'):
    o=np.c_[t[k+'W'],t[k+'L']].astype(float);s=(1/o).sum(1);g=(o>1).all(1)&(s>.99)&(s<1.2);W[g]=np.maximum(W[g],o[g])
g=(W>1).all(1);t=t[g].reset_index(drop=True);W=W[g];p=dv(np.c_[t.PSW,t.PSL].astype(float));s=(t.Winner.astype(str)<t.Loser.astype(str)).values
z=lambda M:np.where(s[:,None],M,M[:,::-1]);W=z(W);p=z(p);win=np.where(s[:,None],[[1,0]],[[0,1]]);e=np.zeros(len(t));T3=lambda M:np.c_[M[:,0],e,M[:,1]]
ecrire('Tennis',t.date,t.season,T3(W),T3(p),T3(win))
for sp,nom in(('nba','Basketball'),('nfl','American Football'),('nhl','Ice Hockey'),('mlb','Baseball')):
    d=us(sp);d=d[d.close_h.notna()].reset_index(drop=True);O=np.c_[d.close_h,d.close_a];p=dv(O);e=np.zeros(len(d));T3=lambda M:np.c_[M[:,0],e,M[:,1]]
    ecrire(nom,d.date,d.season,T3(O),T3(p),T3(np.c_[d.y,1-d.y]))

A=np.fromfile('/home/claude/evo/Soccer.bin','float32').reshape(-1,13);p=A[:,7:10];f=A[:,4:7];w=A[:,10:13];j=p.argmax(1);i=np.arange(len(p))
for lo,hi in((.5,.6),(.6,.7),(.7,.8),(.8,1)):
    k=(p[i,j]>lo)&(p[i,j]<=hi);o=f[i,j][k];g=w[i,j][k];print('favoris foot',lo,int(k.sum()),'réussite',round(100*g.mean(),1),'cote',round(o.mean(),2),'rendement',round(100*(g*o-1).mean(),1))
