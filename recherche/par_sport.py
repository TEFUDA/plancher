import numpy as np,itertools
exec(open('/tmp/fact.py').read().split('for sp in NOM')[0])
def charge(sp):
    A=np.fromfile(f'/home/claude/evo/{sp}.bin','float32').reshape(-1,13).astype(float);S=np.repeat(A[:,0],3);O=A[:,1:4].ravel();P=A[:,7:10].ravel();W=A[:,10:13].ravel();I=np.tile([0,1,2],len(A));fav=(A[:,7:10]==A[:,7:10].max(1)[:,None]).ravel();k=(O>1.01)&(P>0);return [x[k] for x in(S,O,P*O-1,W*O-1,I,fav)]
G=list(itertools.product((0,.01,.02,.03),((1.01,1.5),(1.2,1.8),(1.2,2.2),(1.2,2.5),(1.5,2.5),(1.5,3),(2,3.5)),('fav','dom','ext','tout')))
def masque(d,g):
    S,O,E,Y,I,F=d;e,(a,b),c=g;return (E>e)&(E<.15)&(O>a)&(O<=b)&(F if c=='fav' else I==0 if c=='dom' else I==2 if c=='ext' else True)
for sp in('Soccer','Tennis'):
    d=charge(sp);S,Y=d[0],d[3];M=[masque(d,g) for g in G];an=np.unique(S);y=[];s=[];ch=[]
    for q in an[4:]:
        av=[(Y[m&(S<q)].mean()/(Y[m&(S<q)].std()/max(1,(m&(S<q)).sum())**.5) if (m&(S<q)).sum()>=300 else -9) for m in M];b=int(np.argmax(av));z=M[b]&(S==q);y+=list(Y[z]);s+=[q]*int(z.sum());ch.append(G[b])
    print(sp);ligne('optimisé, jugé sur la saison suivante',np.array(y),np.array(s));g0=M[G.index((.01,(1.2,2.5),'fav'))]&(S>=an[4]);ligne('profil commun, mêmes saisons',Y[g0],S[g0]);print('   réglages choisis',ch)
    t=[(Y[m].mean()/(Y[m].std()/m.sum()**.5),round(100*Y[m].mean(),1),int(m.sum()),g) for m,g in zip(M,G) if m.sum()>=500];print('   sur tout l’historique',sorted(t,key=lambda z:-z[0])[:4])
print('\nSPORTS US : une seule cote par match dans l’historique, donc aucun écart mesurable ; effet du type de pari seul')
for sp in('Basketball','American Football','Ice Hockey','Baseball'):
    S,O,E,Y,I,F=charge(sp);print(sp,int(S.min()),int(S.max()),'marge moyenne %.1f%%'%(-100*E.mean()))
    for t,c in(('favori',F),('outsider',~F),('favori à domicile',F&(I==0)),('favori à l’extérieur',F&(I==2)),('outsider à domicile',~F&(I==0)),('outsider à l’extérieur',~F&(I==2)),('cote 1.2 à 1.5',(O>1.2)&(O<=1.5)),('cote 1.5 à 2',(O>1.5)&(O<=2)),('cote 2 à 3',(O>2)&(O<=3)),('cote > 3',O>3)): ligne(t,Y[c],S[c])
