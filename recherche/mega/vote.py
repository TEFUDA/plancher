import numpy as np,pandas as pd,subprocess,json,warnings;warnings.filterwarnings('ignore')
def go(sp,col,K):
    D=pd.read_pickle(f'../{sp}.pkl');cat=D.attrs['cat'];D=D[(D.ecart>-.03)&(D.ecart<.15)].reset_index(drop=True);an=np.sort(D.S.unique());cp=an[int(np.ceil(len(an)*.65))];n=len(D);na=int((D.S<cp).sum());W=(n+63)//64;C=[];B=[];F=[];M=[]
    def aj(c,m,f):
        k=m[:na].sum()
        if k<150 or k>.97*na:return
        b=np.zeros(W*64,'uint8');b[:n]=m;B.append(np.packbits(b,bitorder='little').view('uint64'));C.append(c);F.append(f);M.append(m)
    for f,c in enumerate(col):
        x=D[c].values.astype(float)
        if c in cat:
            for v in np.unique(x[np.isfinite(x)]):aj((c,'=',float(v)),x==v,f)
            continue
        for v in np.unique(np.round(np.nanquantile(x[:na],np.linspace(.02,.98,30)),4)):aj((c,'>=',float(v)),x>=v,f);aj((c,'<=',float(v)),x<=v,f)
    np.array(B).tofile('bits.bin');np.array(F,'int32').tofile('fam.bin');r=np.random.default_rng(3);O=D.O.values;Y=np.c_[D.Y.values,*[np.where(r.random(n)<1/O,O-1,-1) for _ in range(3)]].astype('float32');Y.tofile('y.bin')
    print('\n==',sp,n,'lignes',len(C),'conditions',subprocess.run(['./cherche',str(n),str(na),str(len(C)),str(K),'400'],capture_output=True,text=True).stdout.split()[:2]);T=np.fromfile('top.bin').reshape(-1,11);te=np.arange(n)>=na;sv={}
    for z in(0,1,2):
        U=T[T[:,0]==z];U=U[np.argsort(-U[:,1])];_,ix=np.unique(np.round(U[:,7:9],5),axis=0,return_index=True);U=U[np.sort(ix)][:1000];V=np.zeros(n)
        for u in U:
            k=np.ones(n,bool)
            for i in u[2:7].astype(int):
                if i>=0:k&=M[i]
            V+=k
        V/=len(U);y=Y[:,z];print('RÉEL' if z==0 else 'HASARD','| règles gardées',len(U),'| vote -> vérification')
        for s in(.05,.1,.2,.3,.4,.5):
            k=te&(V>=s);a=~te&(V>=s)
            if k.sum()>=80:print(f'   au moins {s:.0%} des règles : réglage {100*y[a].mean():+5.1f} % ({a.sum()}) | vérif {100*y[k].mean():+5.1f} % ± {196*y[k].std()/k.sum()**.5:.1f} ({k.sum()} paris, cote {O[k].mean():.2f}, réussite {100*(y[k]>0).mean():.0f} %)',end='');print(' par saison',{int(q):round(100*y[k&(D.S.values==q)].mean(),1) for q in an if q>=cp} if z==0 else '')
        if z==0:
            from collections import Counter
            c=Counter((C[i][0],C[i][1]) for u in U for i in u[2:7].astype(int) if i>=0);print('   présents',c.most_common(8));med={k:round(float(np.median([C[i][2] for u in U for i in u[2:7].astype(int) if i>=0 and (C[i][0],C[i][1])==k])),3) for k,_ in c.most_common(8)};print('   seuil médian',med);json.dump([[C[i] for i in u[2:7].astype(int) if i>=0] for u in U],open(sp+'_regles.json','w'))
L=['ecart','cote','proba','rang','moyenne','desaccord','marge','nul_proba']
go('Soccer',L,3000000)
go('Tennis',['ecart','cote','proba','moyenne','desaccord','marge'],3000000)
