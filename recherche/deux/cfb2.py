import pandas as pd,numpy as np,json
L=json.load(open('/home/claude/chasse/usa/loi_ncaaf_total.json'));w=np.array(L['w']);sg=L['sigma'];N=np.arange(len(w))
MU=np.arange(20,100.01,.1);Q=w*np.exp(-(N-MU[:,None])**2/2/sg**2);Q/=Q.sum(1,keepdims=True);CS=np.cumsum(Q,1)
def pw(i,l):
    f=int(np.floor(l));eq=Q[i,f] if l==f else 0*Q[i,0];up=1-CS[i,f];return up,eq
_c={}
def grille(l):
    if l not in _c:
        up,eq=pw(np.arange(len(MU)),l);_c[l]=(up,eq)
    return _c[l]
def mu(l,o,u):
    p=(1/o)/(1/o+1/u);up,eq=grille(l);return MU[np.argmin(np.abs(up/(1-eq)-p))]
m=pd.read_pickle('m.pkl');t=pd.read_pickle('t.pkl').sort_values('vu');v=pd.read_pickle('v.pkl')
V={k:g.values for k,g in v.sort_values('vu').groupby(['match_id','livre']).vu}
S={}
for (i,b),g in t.groupby(['match_id','livre']):
    p=g.groupby(['vu','issue']).last()[['ligne','c']].unstack().ffill().dropna()
    p=p[p['ligne','Over']==p['ligne','Under']]
    S.setdefault(i,{})[b]=(p.index.values,p['ligne','Over'].values.astype(float),p['c','Over'].values,p['c','Under'].values)
GR={'lowvig':'bol','betonlineag':'bol'}
def photo(i,T,frais=24):
    R={}
    for b,(tt,l,o,u) in S[i].items():
        j=np.searchsorted(tt,T,'right')-1
        if j<0:continue
        vv=V[i,b];jj=np.searchsorted(vv,T,'right')-1
        if (T-vv[jj])>np.timedelta64(frais,'h'):continue
        mg=1/o[j]+1/u[j]-1
        if not 0<=mg<=.09:continue
        R[b]=(l[j],o[j],u[j],mu(l[j],o[j],u[j]))
    return R
def cand(R,seul=None):
    best=None
    for b,(l,o,u,_) in R.items():
        G={}
        for q,x in R.items():
            if GR.get(q,q)!=GR.get(b,b):G.setdefault(GR.get(q,q),[]).append(x[3])
        if len(G)<5:continue
        med=np.median([np.mean(z) for z in G.values()]);k=int(np.clip(round((med-20)/.1),0,len(MU)-1));up,eq=pw(k,l)
        for s,(p,c) in enumerate(((up,o),(1-up-eq,u))):
            e=p*c+eq-1
            if .02<=e<.12 and (best is None or e>best[0]):best=(e,b,s,l,c)
    return best
def val(R,b,s,l,c):
    G=[x[3] for q,x in R.items() if GR.get(q,q)!=GR.get(b,b)]
    if len(G)<4:return np.nan
    k=int(np.clip(round((np.median(G)-20)/.1),0,len(MU)-1));up,eq=pw(k,l);return (up if s==0 else 1-up-eq)*c+eq-1
h=lambda x:np.timedelta64(int(x*60),'m')
B=[];nb=[]
for i,r in m.iterrows():
    if i not in S:continue
    K=np.datetime64(r.debut.tz_convert('UTC').tz_localize(None)) if 0 else r.debut.to_datetime64()
    fin=photo(i,K-h(.05));nb.append(len(photo(i,K-h(1/6))))
    def joue(n,T):
        R=photo(i,T);c=cand(R)
        if c is None:return False
        e,b,s,l,o=c;z=(r.tot-l)*(1 if s==0 else -1);g=o-1 if z>0 else 0. if z==0 else -1.
        R5=photo(i,T+h(5.1/60));x=R5.get(b);tient=x is not None and x[0]==l and x[1+s]>=o-1e-9
        # duree de vie de la cote
        tt,ll,oo,uu=S[i][b];j=np.searchsorted(tt,T,'right')-1;cc=oo if s==0 else uu;jj=j
        while jj<len(tt) and ll[jj]==l and cc[jj]>=o-1e-9:jj+=1
        vie=((tt[jj] if jj<len(tt) else K)-T)/np.timedelta64(1,'m');dep=(T-tt[j])/np.timedelta64(1,'m')
        B.append(dict(n=n,i=i,an=2025 if r.debut<pd.Timestamp('2026-06-01',tz='UTC') else 2026,e=e,b=b,s=s,l=l,o=o,g=g,tient=tient,vie=vie,dep=dep,av=val(fin,b,s,l,o),h=(K-T)/np.timedelta64(1,'h')));return True
    for n,a in(('PRINCIPALE 10 min',1/6),('1 h',1),('6 h',6),('24 h',24)):joue(n,K-h(a))
    for q in range(24*12,1,-1):
        if joue('1er declenchement 24 h',K-h(q/12)):break
B=pd.DataFrame(B);B.to_pickle('B.pkl');print('livres par match',np.mean(nb),'matchs',len(nb))
def li(n,y,g=None):
    g=y.g if g is None else g
    if len(y)<15:return
    print(f'{n:34} {len(y):5} {100*g.mean():+6.1f} ± {196*g.std()/len(g)**.5:4.1f} | avance {100*y.av.mean():+5.1f} ± {196*y.av.std()/y.av.notna().sum()**.5:3.1f} | ecart annonce {100*y.e.mean():.1f} cote {y.o.mean():.2f} vie med {y.vie.median():.0f} min')
for n,y in B.groupby('n',sort=False):
    li(n,y);li('   cote -2 %',y,np.where(y.g>0,y.g-.02*y.o,y.g) if 0 else y.g-(y.g>0)*.02*y.o);li('   encore la 5 min apres',y[y.tient])
    for a in(2025,2026):li(f'   {a}',y[y.an==a])
    for s in(0,1):li('   '+('plus','moins')[s],y[y.s==s])
y=B[B.n=='1er declenchement 24 h']
for b,z in y.groupby('b'):li('  '+b,z)
for a,c in((.02,.03),(.03,.05),(.05,.12)):li(f'  ecart {a}-{c}',y[y.e.between(a,c)])
