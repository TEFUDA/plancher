import warnings;warnings.filterwarnings('ignore')
import sys,os;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
import numpy as np,pandas as pd;from collections import defaultdict,deque
from foot2 import dv,us,tennis
nan=np.nan
def sauver(nom,R,cat):
    d=pd.DataFrame(R);d=d[(d.O>1.01)&d.Y.notna()].sort_values('S',kind='stable').reset_index(drop=True);d.attrs['cat']=cat;d.to_pickle(f'/home/claude/mega/{nom}.pkl');print(nom,len(d),'paris possibles',d.shape[1]-3,'paramètres',int(d.S.min()),int(d.S.max()),'rendement moyen %.1f%%'%(100*d.Y.mean()),flush=True)
moy=lambda q:np.mean(q) if len(q)>=3 else nan
class Eq:
    def __init__(s): s.r=deque(maxlen=10);s.dif=deque(maxlen=10);s.pour=deque(maxlen=10);s.contre=deque(maxlen=10);s.x=defaultdict(lambda:deque(maxlen=8));s.d=None;s.st=0;s.n=0;s.v=0;s.dates=deque(maxlen=12);s.lieu={0:deque(maxlen=8),1:deque(maxlen=8)}
    def maj(s,d,g,pf,pa,lieu,**k):
        s.r.append(g);s.dif.append(pf-pa);s.pour.append(pf);s.contre.append(pa);s.d=d;s.st=(max(s.st,0)+1 if g>.6 else min(s.st,0)-1 if g<.4 else 0);s.n+=1;s.v+=g;s.dates.append(d);s.lieu[lieu].append(g)
        for a,b in k.items():
            if b==b:s.x[a].append(b)
def commun(a,b,d,lieu):
    """a : équipe jouée, b : adversaire. Uniquement ce qui est connu avant le match."""
    j=lambda e:min(14,(d-e.d).days) if e.d is not None else nan;dn=lambda e,n:sum((d-t).days<=n for t in e.dates)
    return dict(forme=moy(a.r)-moy(b.r),forme3=(np.mean(list(a.r)[-3:])-np.mean(list(b.r)[-3:])) if len(a.r)>=3 and len(b.r)>=3 else nan,ecart10=moy(a.dif)-moy(b.dif),bilan=a.v/a.n-b.v/b.n if a.n>5 and b.n>5 else nan,serie=a.st,serie_adv=b.st,repos=j(a),repos_adv=j(b),repos_dif=j(a)-j(b),charge=dn(a,7)-dn(b,7),lieu=moy(a.lieu[lieu])-moy(b.lieu[1-lieu]),dernier=a.dif[-1] if a.dif else nan,dernier_adv=b.dif[-1] if b.dif else nan,joues=a.n)
