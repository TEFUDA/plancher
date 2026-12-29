import pandas as pd,numpy as np,sys,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/btb');from prep_f import power
P='/home/claude/chasse/donnees/prets/'
def dv(a,b):
    a,b=np.asarray(a,float),np.asarray(b,float);O=np.c_[a,b,np.full(len(a),1e9)];s=1/a+1/b;k=(a>1)&(b>1)&(s>.985)&(s<1.2);R=np.full((len(a),2),np.nan);R[k]=power(O[k])[:,:2];return R
def L(nom,y,an=None,v=None):
    if len(y)<80:return print(f'  {nom:50} {len(y)} : trop peu')
    print(f'  {nom:50} {len(y):6} {100*y.mean():+6.2f} % ± {196*y.std()/len(y)**.5:4.2f}'+(f' | clôture {100*np.nanmean(v):+.2f} %' if v is not None else '')+(' | '+' '.join(f'{int(q)%100}:{100*y[an==q].mean():+.0f}({(an==q).sum()})' for q in np.unique(an)) if an is not None else ''),flush=True)
def matrice(x,cle,livre,a,b,g):
    x=x.drop_duplicates([cle,livre]);M=x[cle].unique();B=x[livre].value_counts().index.tolist();i=pd.Series(range(len(M)),M)[x[cle]].values;j=pd.Series(range(len(B)),B)[x[livre]].values
    C=np.full((len(M),len(B),2),np.nan);C[i,j,0]=x[a];C[i,j,1]=x[b];F=np.full(C.shape,np.nan);F[i,j]=dv(x[a],x[b]);C[np.isnan(F)]=np.nan;return M,B,C,F,i
def regle(C,F,G,an,B,ip,t,nmin=3,VC=None,seul=None,q=1.,hors=()):
    n,b,_=C.shape;ok=np.isfinite(F[:,:,0]);S=np.nansum(F,1);N=ok.sum(1)
    R=[]
    for j in range(b):
        if j==ip or B[j] in hors or (seul is not None and B[j]!=seul):continue
        o=[k for k in range(b) if k!=j];med=np.nanmedian(F[:,o],1);nb=ok[:,o].sum(1);e=C[:,j]*med-1
        ref=e if ip is None else np.minimum(e,C[:,j]*F[:,ip]-1)
        for s in(0,1):
            k=np.flatnonzero((nb>=nmin)&(C[:,j,s]>=1.2)&(C[:,j,s]<=2.5)&(ref[:,s]>t)&(e[:,s]<.3));R.append(pd.DataFrame(dict(m=k,s=s,j=j,c=C[k,j,s]*q,e=ref[k,s],v=np.nan if VC is None else C[k,j,s]*q*VC[k,s]-1)))
    R=pd.concat(R).sort_values(['m','e'],ascending=[True,False]).drop_duplicates('m');w=G[R.m,R.s];return np.where(w,R.c-1,-1.),an[R.m],R
print('=== A. 11 livres nommés, ATP, 2008-2019')
x=pd.read_parquet(P+'tennis_multilivres_2008-19.parquet');x=x[x.gagne1.notna()&x.marge.between(1,1.15)&(x.retirement!='t')];x['cle']=x.start_date.astype(str)+x.tournament+'|'+x[['team1','team2']].min(axis=1)+'|'+x[['team1','team2']].max(axis=1)
sw=(x.team1>x.team2).values;x['a'],x['b'],x['g']=np.where(sw,x.d2,x.d1),np.where(sw,x.d1,x.d2),np.where(sw,1-x.gagne1,x.gagne1)
M,B,C,F,i=matrice(x,'cle','book_name','a','b','g');z=x.drop_duplicates('cle').set_index('cle').loc[M];g=z.g.values==1;G=np.c_[g,~g];an=pd.to_datetime(z.start_date).dt.year.values;ip=B.index('Pinnacle Sports');h=('OddsPortal',);print(len(M),'matchs',B)
for t in(.01,.02,.04):y,a,R=regle(C,F,G,an,B,ip,t,hors=h);L(f'règle, > {t:.0%}, confirmée par Pinnacle',y,a)
for t in(.02,):y,a,R=regle(C,F,G,an,B,None,t,hors=h);L(f'règle, > {t:.0%}, sans Pinnacle',y,a)
y,a,R=regle(C,F,G,an,B,ip,.02,hors=h,q=.98);L('règle > 2 %, cote 2 % plus basse',y)
for b in B:
    if b not in('Pinnacle Sports','OddsPortal'):y,a,R=regle(C,F,G,an,B,ip,.02,seul=b,hors=h);L('   '+b,y)
print('\n=== B. 7 livres anonymes, 2009-2015, ouverture et clôture')
x=pd.read_parquet(P+'tennis_anonyme_7livres_2009-15.parquet');x=x[x.odds_winner_open.gt(1)&x.odds_winner_close.gt(1)];rng=np.random.default_rng(0);u=x.match_uid.unique();fl=pd.Series(rng.random(len(u))<.5,u)[x.match_uid].values
for k in('open','close'):x['a_'+k]=np.where(fl,x[f'odds_winner_{k}'],x[f'odds_loser_{k}']);x['b_'+k]=np.where(fl,x[f'odds_loser_{k}'],x[f'odds_winner_{k}'])
x['g']=fl;MC,B,CC,FC,_=matrice(x,'match_uid','book','a_close','b_close','g');MO,BO,CO,FO,_=matrice(x,'match_uid','book','a_open','b_open','g');z=x.drop_duplicates('match_uid').set_index('match_uid').loc[MC];G=np.c_[z.g.values,~z.g.values.astype(bool)].astype(bool);an=z.year.values;VC=np.nanmean(FC,1);assert B==BO
print(len(MC),'matchs ; marge clôture par livre',{b:round(100*(np.nanmean((1/CC[:,k]).sum(1))-1),1) for k,b in enumerate(B)})
for nm,C,F in(('ouverture',CO,FO),('clôture',CC,FC)):
    for t in(.01,.02,.04):y,a,R=regle(C,F,G,an,B,None,t,VC=VC);L(f'{nm}, > {t:.0%} sur les autres',y,a,R.v)
    for b in B:y,a,R=regle(C,F,G,an,B,None,.02,seul=b,VC=VC);L('   livre '+b,y,None,R.v)
print('\n=== B bis. la vraie règle : livre C pris comme référence, jamais joué')
ic=B.index('C')
for nm,C,F in(('ouverture (heures non synchronisées)',CO,FO),('clôture',CC,FC)):
    VP=FC[:,ic]
    for t in(.01,.02,.04):y,a,R=regle(C,F,G,an,B,ic,t,VC=VP);L(f'{nm[:26]}, > {t:.0%}',y,a,R.v)
print('livre C joué contre les autres, à l’ouverture : gain par marge');y,a,R=regle(CO,FO,G,an,B,None,.02,seul='C',VC=FC[:,ic]);L('C, > 2 %',y,a,R.v)
