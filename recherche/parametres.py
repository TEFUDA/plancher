import numpy as np,pandas as pd,os
NOM=["Soccer","Tennis"]
def ligne(t,y,s):
    n=len(y); 
    if n<300: return
    m=y.mean()*100;e=196*y.std()/n**.5;med=np.median(s);a=y[s<=med].mean()*100;b=y[s>med].mean()*100
    print(f"   {t:34} {n:7} paris  {m:+6.1f} % ± {e:4.1f} | début {a:+6.1f} fin {b:+6.1f} {'***' if abs(m)>1.6*e else '*' if abs(m)>e else ''}")
for sp in NOM:
    A=np.fromfile(f'/home/claude/evo/{sp}.bin','float32').reshape(-1,13).astype(float);S=np.repeat(A[:,0],3);O=A[:,1:4].ravel();P=A[:,7:10].ravel();W=A[:,10:13].ravel();I=np.tile([0,1,2],len(A));fav=(A[:,7:10]==A[:,7:10].max(1)[:,None]).ravel()
    k=(O>1.01)&(P>0);S,O,P,W,I,fav=[x[k] for x in(S,O,P,W,I,fav)];Y=W*O-1;ev=P*O-1;print(sp,len(A),'matchs',int(S.min()),int(S.max()))
    print('  1. ÉCART AU JUSTE PRIX');[ligne(f'{lo:+.0%} à {hi:+.0%}',Y[g:=(ev>lo)&(ev<=hi)],S[g]) for lo,hi in((-.3,-.1),(-.1,-.05),(-.05,-.02),(-.02,0),(0,.01),(.01,.02),(.02,.04),(.04,.07),(.07,.15))]
    v=(ev>.02)&(ev<.15);print('  2. COTE (écart > 2 %)');[ligne(f'{lo} à {hi}',Y[g:=v&(O>lo)&(O<=hi)],S[g]) for lo,hi in((1,1.5),(1.5,2),(2,2.5),(2.5,3),(3,4),(4,6),(6,12),(12,99))]
    print('  3. ISSUE (écart > 2 %)');[ligne(t,Y[g:=v&c],S[g]) for t,c in(('domicile',I==0),('nul',I==1),('extérieur',I==2),('favori',fav),('non favori',~fav))]
    print('  4. SANS regarder l’écart');[ligne(t,Y[c],S[c]) for t,c in(('favori',fav),('non favori',~fav),('domicile',I==0),('extérieur',I==2),('gros favori > 70 %',P>.7))]
