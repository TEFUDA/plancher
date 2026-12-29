import pandas as pd,numpy as np
R=pd.read_pickle('/home/claude/deux/R.pkl');R=R[(R.an>=2015)&R.y.notna()&R.pf.notna()].copy();s=lambda x:1/(1+np.exp(-x));R['p']=s(R.l1)
def paris(z,t=1.02,q=1.):
    a=z.p*z.a*q>t;c=(1-z.p)*z.c*q>t
    A=z[a].assign(o=z.a*q,g=np.where(z.y==1,z.a*q-1,-1)[a] if 0 else 0,av2=z.pf*z.a*q-1,vie=z.va,liv=z.la,s=1);C=z[c].assign(o=z.c*q,av2=(1-z.pf)*z.c*q-1,vie=z.vc,liv=z.lc,s=0)
    B=pd.concat([A,C]);B['g']=np.where(B.y==B.s,B.o-1,-1.);return B
def li(n,b):
    if len(b)<20:return
    print(f'{n:30} {len(b):5} {100*b.g.mean():+6.1f} ± {196*b.g.std()/len(b)**.5:4.1f} | avance {100*b.av2.mean():+5.1f} ± {196*b.av2.std()/len(b)**.5:3.1f} | cote {b.o.mean():.2f} tient {b.vie.median():.1f} h, >10 min {100*(b.vie>1/6).mean():.0f} %')
for n,z in R.groupby('nom',sort=False):
    b=paris(z);li(str(n)+' h' if not isinstance(n,str) else n,b)
    if n in(0,1,24,'3 livres'):li('   cote -2 %',paris(z,q=.98));li('   >=3 livres',b[b.nb>=3]);[li(f'   {a}',b[b.an==a]) for a in range(2015,2020)]
    li('   controle : tous a la meilleure',paris(z.assign(p=.5),t=0))
