import numpy as np,pandas as pd,subprocess,sys,json,time
sp,K=sys.argv[1],int(sys.argv[2]);d=pd.read_pickle(sp+'.pkl');cat=d.attrs['cat'];an=np.sort(d.S.unique());coupe=an[int(np.ceil(len(an)*.65))];na=int((d.S<coupe).sum());n=len(d);W=(n+63)//64
C=[];B=[];F=[]
def aj(nom,m,f):
    m=np.asarray(m);k=m[:na].sum()
    if k<150 or k>.97*na:return
    b=np.zeros(W*64,'uint8');b[:n]=m;B.append(np.packbits(b,bitorder='little').view('uint64'));C.append(nom);F.append(f)
col=[c for c in d if c not in('S','O','Y')]
for f,c in enumerate(col):
    x=d[c].values.astype(float)
    if c in cat:
        for v in np.unique(x[np.isfinite(x)]): aj((c,'=',float(v),0),x==v,f)
        continue
    q=np.unique(np.round(np.nanquantile(x[:na],np.linspace(.02,.98,25)),4))
    for v in q: aj((c,'>=',float(v),0),x>=v,f);aj((c,'<=',float(v),0),x<=v,f)
    q=q[::2]
    for i in range(len(q)):
        for j in range(i+1,min(i+5,len(q))): aj((c,'entre',float(q[i]),float(q[j])),(x>=q[i])&(x<=q[j]),f)
np.array(B).tofile('bits.bin');np.array(F,'int32').tofile('fam.bin');g=np.random.default_rng(7);O=d.O.values;Y=np.c_[d.Y.values,*[np.where(g.random(n)<1/O,O-1,-1) for _ in range(3)]].astype('float32');Y.tofile('y.bin')
t=time.time();mini=400 if n>30000 else 250;r=subprocess.run(['./cherche',str(n),str(na),str(len(C)),str(K),str(mini)],capture_output=True,text=True);v=list(map(int,r.stdout.split()));T=np.fromfile('top.bin').reshape(-1,11)
print(f'\n=== {sp} : {len(C)} conditions sur {len(col)} paramètres, {v[0]:,} règles, {v[1]:,} avec assez de paris, {time.time()-t:.0f} s ; réglage {an[0]:.0f}-{coupe-1:.0f}, vérification {coupe:.0f}-{an[-1]:.0f}')
out={}
for z in range(4):
    U=T[T[:,0]==z];U=U[np.argsort(-U[:,1])];vu=set();L=[]
    for u in U:
        k=(int(u[7]),round(u[8],5));
        if k in vu:continue
        vu.add(k);L.append(u)
    L=np.array(L);t1000=L[:1000];pond=lambda q:100*(q[:,10]*q[:,9]).sum()/q[:,9].sum()
    print(('RÉEL    ' if z==0 else 'HASARD %d'%z),f'gagnantes en réglage {100*v[2+2*z]/v[1]:.1f} % | score > 3 : {v[3+2*z]:,} | meilleur score {L[0,1]:.1f} | 100 meilleures {100*L[:100,8].mean():+.1f} % puis {pond(L[:100]):+.1f} % | 1000 meilleures puis {pond(t1000):+.1f} %, encore gagnantes {100*(t1000[:,10]>0).mean():.0f} %')
    if z==0: out=L
ID=out[:1000,2:7].astype(int);from collections import Counter
c=Counter();
for l in ID:
    for k in {C[i][0]+(' '+C[i][1] if C[i][1]!='entre' else ' entre') for i in l if i>=0}:c[k]+=1
print('paramètres les plus présents dans les 1000 meilleures :',c.most_common(14))
def dit(l):return ' ET '.join(f'{C[i][0]} {C[i][1]} {C[i][2]:g}'+(f' et {C[i][3]:g}' if C[i][1]=='entre' else '') for i in l if i>=0)
for u in out[:6]: print(f'  score {u[1]:.1f} | {int(u[7])} paris {100*u[8]:+.1f} % | vérif {int(u[9])} paris {100*u[10]:+.1f} % |',dit(u[2:7].astype(int)))
# effet de chaque condition seule, réglage puis vérification
S=[]
y=d.Y.values
json.dump({'C':C,'top':out[:3000].tolist(),'coupe':float(coupe),'stats':v},open(sp+'.json','w'))
