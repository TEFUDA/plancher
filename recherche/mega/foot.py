from base import *
a=pd.read_pickle('/tmp/mince.pkl');a=a[(a.date<'2025-07-23')&(a.date>='2010-07-01')].sort_values('date',kind='stable').reset_index(drop=True);N=lambda c:pd.to_numeric(a[c],errors='coerce').values.astype(float)
PS=np.c_[N('PSH'),N('PSD'),N('PSA')];m=(1/PS).sum(1);ok=(PS>1).all(1)&(m>1)&(m<1.1);BK=['B365','BW','IW','WH','VC','LB','GB','SB','SJ','BF','1XB','BV','CL','BMGM'];X=np.stack([np.c_[N(b+'H'),N(b+'D'),N(b+'A')] for b in BK],1);mm=(1/X).sum(2);X[~((mm>.99)&(mm<1.2))]=nan
P=np.full(PS.shape,nan);P[ok]=dv(PS[ok]);O=np.nanmax(X,1);med=np.nanmedian(1/X/(1/X).sum(2)[:,:,None],1);dis=np.nanstd(1/X,1);nb=np.isfinite(X[:,:,0]).sum(1)
hg,ag,hs,aw,ht,at,hc,ac,hr,ar=[N(c) for c in('FTHG','FTAG','HS','AS','HST','AST','HC','AC','HR','AR')];E=defaultdict(Eq);elo=defaultdict(lambda:1500.);face={};R=[];lig={l:i for i,l in enumerate(sorted(a.ligue.unique()))}
for i,(h,w,l,s,d) in enumerate(zip(a.HomeTeam,a.AwayTeam,a.ligue,a.saison,a.date)):
    A,B=E[l[:-1],h],E[l[:-1],w];x=(elo[h]-elo[w]+65)/400;pe=1/(1+10**-x);f=(h,w)
    if ok[i] and nb[i]>=2:
        c=(commun(A,B,d,0),commun(B,A,d,1));buts=(moy(A.pour)+moy(A.contre)+moy(B.pour)+moy(B.contre))/2
        for k in range(3):
            q=c[0] if k<2 else c[1];g=-1 if k==2 else 1;U,V=(A,B) if k<2 else (B,A);sb=lambda n:moy(U.x[n])-moy(V.x[n]);p=P[i,k]
            R.append(dict(S=float(s),O=O[i,k],Y=float((hg[i]>ag[i],hg[i]==ag[i],hg[i]<ag[i])[k])*O[i,k]-1,cote=O[i,k],ecart=p*O[i,k]-1,proba=p,issue=k,rang=int((P[i]>p).sum()),moyenne=med[i,k]-p,retard=int((X[i,:,k]*p>1.01).sum()),desaccord=dis[i,k],bookmakers=nb[i],marge=m[i]-1,elo=(pe if k==0 else 1-pe if k==2 else nan)-(p+P[i,1]/2 if k!=1 else 0),elo_dif=g*(elo[h]-elo[w]),nul_proba=P[i,1],tirs=sb('t'),cadres=sb('c'),corners=sb('k'),rouges=sb('r'),buts=buts,face=g*face.get(f,nan),mois=d.month,jour=d.weekday(),ligue=lig[l],division=int(l[-1]) if l[-1].isdigit() else 0,**q))
    if hg[i]==hg[i] and ag[i]==ag[i]:
        y=1. if hg[i]>ag[i] else .5 if hg[i]==ag[i] else 0.;A.maj(d,y,hg[i],ag[i],0,t=hs[i]-aw[i],c=ht[i]-at[i],k=hc[i]-ac[i],r=hr[i]);B.maj(d,1-y,ag[i],hg[i],1,t=aw[i]-hs[i],c=at[i]-ht[i],k=ac[i]-hc[i],r=ar[i]);z=20*(y-pe);elo[h]+=z;elo[w]-=z;face[f]=hg[i]-ag[i];face[w,h]=ag[i]-hg[i]
sauver('Soccer',R,['issue','rang','ligue','division','jour','mois'])
