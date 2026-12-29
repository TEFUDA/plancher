import numpy as np,pandas as pd,subprocess,sys,json,time,warnings;warnings.filterwarnings('ignore')
mode=sys.argv[1];K=int(sys.argv[2]);src='Soccer' if mode=='foot' else 'Tennis';D=pd.read_pickle(src+'.pkl');cat=D.attrs['cat'];an=np.sort(D.S.unique());coupe=an[int(np.ceil(len(an)*.65))];J=json.load(open(src+'.json'));C0=J['C'];top0=np.array(J['top'])[:1000]
def m1(d,c):
    x=d[c[0]].values.astype(float);return x==c[2] if c[1]=='=' else x>=c[2] if c[1]=='>=' else x<=c[2] if c[1]=='<=' else (x>=c[2])&(x<=c[3])
if mode=='foot':
    a=pd.read_pickle('/tmp/mince.pkl');a=a[(a.date<'2025-07-23')&(a.date>='2010-07-01')];codes=sorted(a.ligue.unique());nom={'E0':'Premier League','E1':'Championship','E2':'League One','E3':'League Two','EC':'National League','SC0':'Écosse 1','SC1':'Écosse 2','SC2':'Écosse 3','SC3':'Écosse 4','D1':'Bundesliga','D2':'Bundesliga 2','I1':'Serie A','I2':'Serie B','SP1':'Liga','SP2':'Liga 2','F1':'Ligue 1','F2':'Ligue 2','N1':'Pays-Bas','B1':'Belgique','P1':'Portugal','T1':'Turquie','G1':'Grèce'}
    G=[(nom.get(codes[i],codes[i]),D.ligue==i) for i in range(len(codes))]
else:
    G=[('surface %d'%v,D.surface==v) for v in sorted(D.surface.unique())]+[('catégorie %d'%v,D.serie_tournoi==v) for v in sorted(D.serie_tournoi.unique())]+[('tour %d'%v,D.tour==v) for v in sorted(D.tour.unique())]
res=[];tt=0
for nm,g in G:
    d=D[g].reset_index(drop=True);n=len(d);na=int((d.S<coupe).sum())
    if n<3000 or n-na<700:continue
    W=(n+63)//64;C=[];B=[];F=[]
    def aj(c,m,f):
        k=m[:na].sum()
        if k<60 or k>.97*na:return
        b=np.zeros(W*64,'uint8');b[:n]=m;B.append(np.packbits(b,bitorder='little').view('uint64'));C.append(c);F.append(f)
    for f,c in enumerate([c for c in d if c not in('S','O','Y','ligue','division')]):
        x=d[c].values.astype(float)
        if c in cat:
            for v in np.unique(x[np.isfinite(x)]):aj((c,'=',float(v),0),x==v,f)
            continue
        if not np.isfinite(x[:na]).any():continue
        q=np.unique(np.round(np.nanquantile(x[:na],np.linspace(.03,.97,16)),4))
        for v in q:aj((c,'>=',float(v),0),x>=v,f);aj((c,'<=',float(v),0),x<=v,f)
        q=q[::2]
        for i in range(len(q)):
            for j in range(i+1,min(i+4,len(q))):aj((c,'entre',float(q[i]),float(q[j])),(x>=q[i])&(x<=q[j]),f)
    np.array(B).tofile('bits.bin');np.array(F,'int32').tofile('fam.bin');r=np.random.default_rng(11);O=d.O.values;np.c_[d.Y.values,*[np.where(r.random(n)<1/O,O-1,-1) for _ in range(3)]].astype('float32').tofile('y.bin')
    v=list(map(int,subprocess.run(['./cherche',str(n),str(na),str(len(C)),str(K),'150'],capture_output=True,text=True).stdout.split()));T=np.fromfile('top.bin').reshape(-1,11);tt+=v[0];L=[nm,n//(3 if mode=='foot' else 2)]
    for z in range(4):
        U=T[T[:,0]==z];U=U[np.argsort(-U[:,1])];_,ix=np.unique(np.round(U[:,7:9],5),axis=0,return_index=True);U=U[np.sort(ix)][:500];L.append((100*(U[:,10]*U[:,9]).sum()/U[:,9].sum(),100*(U[:,10]>0).mean(),U[0]))
    M=[m1(d,c) for c in C0];Y=d.Y.values;te=d.S.values>=coupe;s=w=pg=ng=0
    for u in top0:
        k=te.copy()
        for i in u[2:7].astype(int):
            if i>=0:k&=M[i]
        kn=k.sum()
        if kn>=10:s+=Y[k].sum();w+=kn;pg+=Y[k].mean()>0;ng+=1
    e=(d.ecart>.01)&(d.ecart<.15)&(d.O.between(1.2,2.5))&((d.rang==0) if mode=='foot' else (d.favori==1));L.append((100*s/max(1,w),100*pg/max(1,ng),w/1000));pe=[(100*Y[e&q].mean(),int((e&q).sum())) for q in(~te,te)];L.append(pe)
    b=L[2][2];regle=' ET '.join(f'{C[i][0]} {C[i][1]} {C[i][2]:g}'+(f' et {C[i][3]:g}' if C[i][1]=='entre' else '') for i in b[2:7].astype(int) if i>=0)
    print(f'{nm:16} {L[1]:6} matchs | règles PROPRES puis {L[2][0]:+5.1f} % ({L[2][1]:.0f} % gagnantes) | hasard {np.mean([L[k][0] for k in(3,4,5)]):+5.1f} % | règles GLOBALES {L[6][0]:+5.1f} % ({L[6][1]:.0f} %) | profil favori avant {pe[0][0]:+5.1f} % ({pe[0][1]}) après {pe[1][0]:+5.1f} % ({pe[1][1]}) | n°1 : {100*b[8]:+.0f} % sur {b[7]:.0f} puis {100*b[10]:+.0f} % sur {b[9]:.0f} : {regle}',flush=True)
    res.append([nm,L[1],L[2][0],L[2][1],np.mean([L[k][0] for k in(3,4,5)]),L[6][0],L[6][1],pe[0][0],pe[0][1],pe[1][0],pe[1][1]])
r=pd.DataFrame(res,columns='nom matchs propre propre_g hasard global global_g av av_n ap ap_n'.split());r.to_json(f'ligues_{mode}.json');print(f'TOTAL {tt:,} règles x 4 mondes | moyenne propres {r.propre.mean():+.2f} % hasard {r.hasard.mean():+.2f} % globales {r["global"].mean():+.2f} % | profil avant/après corrélation {np.corrcoef(r.av,r.ap)[0,1]:.2f}');print('TERMINE')
